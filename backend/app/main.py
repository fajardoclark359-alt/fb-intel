import os
import logging
import time as time_module
import requests
from fastapi import FastAPI, Depends, HTTPException, status, Query
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, RedirectResponse
from fastapi.requests import Request
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional, List
from datetime import datetime, timedelta, timezone

from . import models, schemas, crud, auth, collector, search as search_mod, export
from .database import engine, get_db
from .celery_app import celery_app
from .tasks.collection_tasks import collect_page_posts_task, collect_all_pages_for_user
from . import oauth, alerts as alerts_mod
from .auth import create_access_token, verify_token, SECRET_KEY, ALGORITHM
from jose import jwt

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="FB-Intel: Facebook OSINT Dashboard", version="1.0.0")

# Audit logger: records every API request for production hardening / compliance
audit_logger = logging.getLogger("fbintel.audit")
audit_logger.setLevel(logging.INFO)
if not audit_logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
    )
    audit_logger.addHandler(_handler)


@app.middleware("http")
async def audit_log_middleware(request: Request, call_next):
    start = time_module.time()
    response = await call_next(request)
    duration_ms = int((time_module.time() - start) * 1000)
    client = request.client.host if request.client else "unknown"
    audit_logger.info(
        f"{request.method} {request.url.path} "
        f"status={response.status_code} duration_ms={duration_ms} client={client}"
    )
    return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")


@app.get("/health")
def health(db: Session = Depends(get_db)):
    """Health-check endpoint for load balancers / uptime monitoring.

    Checks that the API is up and that the database is reachable.
    """
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    status_payload = {
        "status": "ok" if db_ok else "degraded",
        "service": "fb-intel",
        "database": "connected" if db_ok else "disconnected",
    }
    return status_payload


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    token_data = verify_token(token)
    if token_data is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = crud.get_user_by_email(db, token_data.email)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


# ---------- Auth ----------

@app.post("/auth/register", response_model=schemas.UserOut)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    if crud.get_user_by_email(db, user.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    return crud.create_user(db, user)


@app.post("/auth/token", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = crud.authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=400, detail="Incorrect email or password")
    access_token = create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}


@app.get("/auth/me", response_model=schemas.UserOut)
def me(current_user: models.User = Depends(get_current_user)):
    return current_user


@app.post("/auth/change-password")
def change_password(
    pw: schemas.PasswordChange,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Change the authenticated user's password."""
    if not crud.authenticate_user(db, current_user.email, pw.current_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    crud.update_user_password(db, current_user, pw.new_password)
    return {"status": "ok", "message": "Password updated"}


# ---------- Facebook OAuth ----------

@app.get("/auth/facebook/login")
def facebook_login(state: Optional[str] = None):
    """Redirect user to Facebook OAuth authorization page."""
    if not oauth.FACEBOOK_APP_ID:
        raise HTTPException(status_code=500, detail="FACEBOOK_APP_ID not configured")
    url = oauth.get_facebook_login_url(state=state or "")
    return RedirectResponse(url=url)


@app.get("/auth/facebook/callback")
def facebook_callback(
    code: Optional[str] = None,
    error: Optional[str] = None,
    state: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Handle Facebook OAuth callback and create/link user account."""
    if error:
        raise HTTPException(status_code=400, detail=f"Facebook OAuth error: {error}")
    if not code:
        raise HTTPException(status_code=400, detail="No authorization code provided")

    # Exchange code for short-lived token
    token_data = oauth.exchange_code_for_token(code)
    short_lived_token = token_data.get("access_token")

    # Extend to long-lived (60 days)
    long_lived = oauth.exchange_short_lived_token(short_lived_token)
    user_access_token = long_lived.get("access_token")
    expires_in = long_lived.get("expires_in", 5184000)  # default 60 days in seconds
    token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)

    # Get user info from Facebook
    me_resp = requests.get(
        f"{oauth.GRAPH_BASE}/me",
        params={"access_token": user_access_token, "fields": "id,name,email"},
        timeout=30,
    )
    if not me_resp.ok:
        raise HTTPException(status_code=400, detail="Failed to fetch Facebook user info")
    fb_user = me_resp.json()
    fb_email = fb_user.get("email") or f"{fb_user.get('id')}@facebook.local"

    # Create or get local user
    user = crud.get_user_by_email(db, fb_email)
    if not user:
        user = crud.create_user(
            db, schemas.UserCreate(email=fb_email, password="oauth_facebook")
        )

    # Create FB-Intel JWT session
    access_token = oauth.create_jwt_for_user(user)

    # Get user's Pages and store them
    pages = oauth.get_user_pages(user_access_token)
    for page_data in pages:
        page_id = page_data.get("id")
        page_name = page_data.get("name", "Unknown Page")
        page_token = page_data.get("access_token")

        # Check if page already connected for this user
        existing = None
        for p in crud.get_pages(db, user.id):
            if p.fb_page_id == page_id:
                existing = p
                break

        if existing:
            crud.update_page_token(existing, page_token, token_expires_at)
        else:
            crud.create_page(
                db,
                user.id,
                schemas.FBPageCreate(
                    fb_page_id=page_id,
                    page_name=page_name,
                    page_access_token=page_token,
                    token_expires_at=token_expires_at,
                ),
            )

    # Redirect to frontend with JWT token
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
    return RedirectResponse(url=f"{frontend_url}/oauth-success?token={access_token}")


@app.get("/auth/facebook/url")
def get_facebook_oauth_url(state: Optional[str] = None):
    """Return Facebook OAuth URL for frontend to redirect user."""
    if not oauth.FACEBOOK_APP_ID:
        raise HTTPException(status_code=500, detail="FACEBOOK_APP_ID not configured")
    url = oauth.get_facebook_login_url(state=state or "")
    return {"auth_url": url}


# ---------- Pages ----------

@app.get("/pages", response_model=List[schemas.FBPageOut])
def list_pages(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return crud.get_pages(db, current_user.id)


@app.post("/pages", response_model=schemas.FBPageOut)
def add_page(page: schemas.FBPageCreate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    return crud.create_page(db, current_user.id, page)


@app.delete("/pages/{page_id}")
def remove_page(page_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    page = crud.get_page(db, page_id, current_user.id)
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    db.delete(page)
    db.commit()
    return {"status": "deleted"}


@app.get("/pages/{page_id}/token-status")
def page_token_status(
    page_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Return expiration info for a connected Page's access token."""
    page = crud.get_page(db, page_id, current_user.id)
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    expires_at = page.token_expires_at
    now = datetime.now(timezone.utc)
    days_remaining = None
    if expires_at:
        # make expires_at timezone-aware for consistent comparison
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        delta = expires_at - now
        days_remaining = round(delta.total_seconds() / 86400, 1)
    return {
        "page_id": page.id,
        "fb_page_id": page.fb_page_id,
        "page_name": page.page_name,
        "token_expires_at": expires_at.isoformat() if expires_at else None,
        "days_remaining": days_remaining,
        "expired": bool(expires_at and expires_at <= now),
        "is_active": page.is_active,
        "last_collected_at": page.last_collected_at.isoformat() if page.last_collected_at else None,
    }


# ---------- Collection ----------

@app.post("/collect", response_model=schemas.CollectionResponse)
def collect(
    req: schemas.CollectionRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    page = crud.get_page(db, req.page_id, current_user.id)
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    if not page.is_active:
        raise HTTPException(status_code=400, detail="Page is inactive")

    try:
        new_count = collector.collect_posts_for_page(db, page)
        return schemas.CollectionResponse(
            status="success",
            posts_collected=new_count,
            message=f"Collected {new_count} new post(s) from {page.page_name}",
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.post("/collect/all")
def collect_all(
    db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)
):
    pages = crud.get_pages(db, current_user.id)
    total = 0
    results = []
    for page in pages:
        if not page.is_active:
            continue
        try:
            n = collector.collect_posts_for_page(db, page)
            total += n
            results.append({"page": page.page_name, "collected": n})
        except Exception as e:
            results.append({"page": page.page_name, "error": str(e)})
    return {"status": "completed", "total_collected": total, "results": results}


# ---------- Celery Background Tasks ----------

@app.post("/collect/task/{page_id}")
def collect_page_task(
    page_id: int,
    db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)
):
    """Trigger async collection for a single Page via Celery."""
    page = crud.get_page(db, page_id, current_user.id)
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    task = collect_page_posts_task.delay(page_id, current_user.id)
    return {"status": "queued", "task_id": task.id}


@app.post("/collect/task/all")
def collect_all_task(
    db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)
):
    """Trigger async collection for all Pages via Celery Beat."""
    task = collect_all_pages_for_user.delay()
    return {"status": "queued", "task_id": task.id}


@app.get("/collect/task/{task_id}")
def get_task_status(task_id: str):
    """Check status of a Celery task."""
    result = celery_app.AsyncResult(task_id)
    return {
        "task_id": task_id,
        "status": result.status,
        "result": result.result if result.ready() else None,
    }


# ---------- Search ----------

@app.get("/search", response_model=dict)
def search_posts(
    q: Optional[str] = Query(None, description="Keyword or boolean search (supports AND, OR, NOT, quotes)"),
    page_id: Optional[int] = Query(None),
    sentiment: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    params = schemas.PostSearchParams(
        query=q,
        page_id=page_id,
        sentiment=sentiment,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )

    # Build base query
    query = (
        db.query(models.FBPost)
        .join(models.FBPage)
        .filter(models.FBPage.user_id == current_user.id)
    )

    # Apply boolean search filter
    if params.query:
        try:
            from .boolean_search import parse_boolean_query, node_to_sqlalchemy
            ast = parse_boolean_query(params.query)
            if ast:
                bool_filter = node_to_sqlalchemy(ast)
                if bool_filter is not None:
                    query = query.filter(bool_filter)
        except Exception:
            # Fallback to simple ILIKE if boolean parsing fails
            search = f"%{params.query}%"
            query = query.filter(models.FBPost.message.ilike(search))

    # Apply other filters
    if params.page_id:
        query = query.filter(models.FBPost.page_id == params.page_id)
    if params.sentiment:
        query = query.filter(models.FBPost.sentiment == params.sentiment)
    if params.date_from:
        query = query.filter(models.FBPost.created_time >= params.date_from)
    if params.date_to:
        query = query.filter(models.FBPost.created_time <= params.date_to)

    total = query.count()
    posts = (
        query.order_by(models.FBPost.created_time.desc())
        .offset(params.offset)
        .limit(params.limit)
        .all()
    )

    # Attach page_name
    results = []
    for p in posts:
        results.append({
            "id": p.id,
            "fb_post_id": p.fb_post_id,
            "page_id": p.page_id,
            "page_name": p.page.page_name,
            "message": p.message,
            "created_time": p.created_time,
            "like_count": p.like_count,
            "share_count": p.share_count,
            "comment_count": p.comment_count,
            "reaction_count": p.reaction_count,
            "post_url": p.post_url,
            "sentiment": p.sentiment,
            "language": p.language,
            "collected_at": p.collected_at,
        })
    return {"total": total, "limit": limit, "offset": offset, "results": results}


@app.get("/search/explain")
def explain_boolean_search(
    q: str = Query(..., description="Boolean query to explain"),
):
    """Return a human-readable explanation of a boolean query."""
    from .boolean_search import parse_boolean_query, explain_query
    ast = parse_boolean_query(q)
    return {"query": q, "explanation": explain_query(ast)}


# ---------- Dashboard ----------

@app.get("/dashboard/stats", response_model=schemas.DashboardStats)
def dashboard_stats(
    db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)
):
    return crud.get_dashboard_stats(db, current_user.id)


@app.get("/dashboard/volume")
def volume_chart(
    days: int = Query(30, le=365),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    from sqlalchemy import func
    from datetime import datetime, timedelta

    start = datetime.utcnow() - timedelta(days=days)
    rows = (
        db.query(func.date(models.FBPost.created_time).label("day"), func.count(models.FBPost.id).label("cnt"))
        .join(models.FBPage)
        .filter(models.FBPage.user_id == current_user.id, models.FBPost.created_time >= start)
        .group_by(func.date(models.FBPost.created_time))
        .order_by(func.date(models.FBPost.created_time))
        .all()
    )
    return [{"day": str(r.day), "count": r.cnt} for r in rows]


# ---------- Saved Searches ----------

@app.get("/saved-searches", response_model=List[schemas.SavedSearchOut])
def list_saved_searches(
    db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)
):
    return crud.get_saved_searches(db, current_user.id)


@app.post("/saved-searches", response_model=schemas.SavedSearchOut)
def create_saved_search(
    search: schemas.SavedSearchCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    return crud.create_saved_search(db, current_user.id, search)


@app.delete("/saved-searches/{search_id}")
def delete_saved_search(
    search_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    ok = crud.delete_saved_search(db, search_id, current_user.id)
    if not ok:
        raise HTTPException(status_code=404, detail="Saved search not found")
    return {"status": "deleted"}


# ---------- Alerts ----------

@app.get("/alerts", response_model=List[schemas.AlertOut])
def list_alerts(
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)
):
    alerts = crud.get_alerts(db, current_user.id, limit=limit, offset=offset)
    return alerts


@app.post("/alerts/check")
def check_alerts(
    db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)
):
    """Manually check recent posts against saved searches for alerts."""
    # Get posts from last 24 hours
    from datetime import timedelta
    since = datetime.utcnow() - timedelta(hours=24)
    recent_posts = (
        db.query(models.FBPost)
        .join(models.FBPage)
        .filter(models.FBPage.user_id == current_user.id, models.FBPost.created_time >= since)
        .all()
    )
    post_dicts = [
        {
            "fb_post_id": p.fb_post_id,
            "message": p.message,
        }
        for p in recent_posts
    ]
    triggered = alerts_mod.check_saved_search_alerts(db, current_user.id, post_dicts)
    return {"alerts_triggered": len(triggered), "alerts": triggered}


# ---------- Webhook Endpoints ----------

@app.get("/webhooks", response_model=List[schemas.WebhookEndpointOut])
def list_webhooks(
    db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)
):
    return crud.get_webhook_endpoints(db, current_user.id)


@app.post("/webhooks", response_model=schemas.WebhookEndpointOut)
def create_webhook(
    endpoint: schemas.WebhookEndpointCreate,
    db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)
):
    return crud.create_webhook_endpoint(db, current_user.id, endpoint)


@app.delete("/webhooks/{endpoint_id}")
def delete_webhook(
    endpoint_id: int,
    db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)
):
    ok = crud.delete_webhook_endpoint(db, endpoint_id, current_user.id)
    if not ok:
        raise HTTPException(status_code=404, detail="Webhook not found")
    return {"status": "deleted"}


# ---------- Export ----------

@app.get("/export/csv")
def export_csv(
    q: Optional[str] = Query(None),
    page_id: Optional[int] = Query(None),
    sentiment: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    params = schemas.PostSearchParams(
        query=q, page_id=page_id, sentiment=sentiment,
        date_from=date_from, date_to=date_to, limit=10000, offset=0,
    )
    total, results = crud.get_posts(db, current_user.id, params)
    csv_content = export.export_posts_csv(results)

    return StreamingResponse(
        iter([csv_content]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="fb_posts_{datetime.utcnow().strftime("%Y%m%d")}.csv"'},
    )


@app.get("/export/pdf")
def export_pdf(
    q: Optional[str] = Query(None),
    page_id: Optional[int] = Query(None),
    sentiment: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    params = schemas.PostSearchParams(
        query=q, page_id=page_id, sentiment=sentiment,
        date_from=date_from, date_to=date_to, limit=10000, offset=0,
    )
    total, results = crud.get_posts(db, current_user.id, params)
    pdf_bytes = export.export_posts_pdf(results, title="FB-Intel Facebook Posts Report")

    return StreamingResponse(
        iter([pdf_bytes]),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="fb_report_{datetime.utcnow().strftime("%Y%m%d")}.pdf"'},
    )