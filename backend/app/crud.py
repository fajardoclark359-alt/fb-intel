from typing import Optional
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, or_, and_, desc
from . import models, schemas
import bcrypt
from datetime import datetime, timedelta
import uuid


def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()


def create_user(db: Session, user: schemas.UserCreate):
    hashed = bcrypt.hashpw(user.password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    db_user = models.User(email=user.email, hashed_password=hashed)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def authenticate_user(db: Session, email: str, password: str):
    user = get_user_by_email(db, email)
    if not user:
        return False
    if not bcrypt.checkpw(password.encode("utf-8"), user.hashed_password.encode("utf-8")):
        return False
    return user


def update_user_password(db: Session, user: models.User, new_password: str):
    user.hashed_password = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_pages(db: Session, user_id: int):
    return db.query(models.FBPage).filter(models.FBPage.user_id == user_id).all()


def get_page(db: Session, page_id: int, user_id: int):
    return (
        db.query(models.FBPage)
        .filter(models.FBPage.id == page_id, models.FBPage.user_id == user_id)
        .first()
    )


def create_page(db: Session, user_id: int, page: schemas.FBPageCreate):
    db_page = models.FBPage(
        user_id=user_id,
        fb_page_id=page.fb_page_id,
        page_name=page.page_name,
        page_access_token=page.page_access_token,
        token_expires_at=page.token_expires_at,
    )
    db.add(db_page)
    db.commit()
    db.refresh(db_page)
    return db_page


def update_page_token(db: Session, page: models.FBPage, token: str, expires_at: Optional[datetime] = None):
    page.page_access_token = token
    page.token_expires_at = expires_at
    db.commit()
    db.refresh(page)
    return page


def get_posts(
    db: Session,
    user_id: int,
    params: schemas.PostSearchParams,
):
    query = (
        db.query(models.FBPost)
        .join(models.FBPage)
        .filter(models.FBPage.user_id == user_id)
    )

    if params.query:
        search = f"%{params.query}%"
        query = query.filter(
            or_(
                models.FBPost.message.ilike(search),
                models.FBPost.fb_post_id.ilike(search),
            )
        )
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
        query.order_by(desc(models.FBPost.created_time))
        .offset(params.offset)
        .limit(params.limit)
        .all()
    )

    # attach page_name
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
    return total, results


def create_post(db: Session, page_id: int, post_data: dict):
    existing = (
        db.query(models.FBPost)
        .filter(models.FBPost.fb_post_id == post_data["fb_post_id"])
        .first()
    )
    if existing:
        # update metrics
        existing.like_count = post_data.get("like_count", existing.like_count)
        existing.share_count = post_data.get("share_count", existing.share_count)
        existing.comment_count = post_data.get("comment_count", existing.comment_count)
        existing.reaction_count = post_data.get("reaction_count", existing.reaction_count)
        db.commit()
        return existing, False

    db_post = models.FBPost(
        fb_post_id=post_data["fb_post_id"],
        page_id=page_id,
        message=post_data.get("message"),
        created_time=post_data.get("created_time"),
        like_count=post_data.get("like_count", 0),
        share_count=post_data.get("share_count", 0),
        comment_count=post_data.get("comment_count", 0),
        reaction_count=post_data.get("reaction_count", 0),
        post_url=post_data.get("post_url"),
        sentiment=post_data.get("sentiment", "neutral"),
        language=post_data.get("language", "en"),
        raw_json=post_data.get("raw_json"),
    )
    db.add(db_post)
    db.commit()
    db.refresh(db_post)
    return db_post, True


def get_dashboard_stats(db: Session, user_id: int):
    total_posts = db.query(models.FBPost).join(models.FBPage).filter(models.FBPage.user_id == user_id).count()
    total_pages = db.query(models.FBPage).filter(models.FBPage.user_id == user_id, models.FBPage.is_active == True).count()

    # avg engagement (like+share+comment per post)
    avg_eng = (
        db.query(
            func.avg(models.FBPost.like_count + models.FBPost.share_count + models.FBPost.comment_count)
        )
        .join(models.FBPage)
        .filter(models.FBPage.user_id == user_id)
        .scalar()
    ) or 0.0

    # posts today
    today = datetime.utcnow().date()
    posts_today = (
        db.query(models.FBPost)
        .join(models.FBPage)
        .filter(models.FBPage.user_id == user_id, func.date(models.FBPost.created_time) == today)
        .count()
    )

    # sentiment breakdown
    sentiment_rows = (
        db.query(models.FBPost.sentiment, func.count(models.FBPost.id))
        .join(models.FBPage)
        .filter(models.FBPage.user_id == user_id)
        .group_by(models.FBPost.sentiment)
        .all()
    )
    sentiment_breakdown = {s: c for s, c in sentiment_rows}

    # top pages by post count
    top_pages = (
        db.query(models.FBPage.page_name, func.count(models.FBPost.id).label("cnt"))
        .join(models.FBPost)
        .filter(models.FBPage.user_id == user_id)
        .group_by(models.FBPage.id, models.FBPage.page_name)
        .order_by(desc("cnt"))
        .limit(5)
        .all()
    )
    top_pages_list = [{"page_name": name, "post_count": cnt} for name, cnt in top_pages]

    return schemas.DashboardStats(
        total_posts=total_posts,
        total_pages=total_pages,
        avg_engagement=round(float(avg_eng), 2),
        posts_today=posts_today,
        sentiment_breakdown=sentiment_breakdown,
        top_pages=top_pages_list,
    )


# ---- Saved Searches ----
def create_saved_search(db: Session, user_id: int, search: schemas.SavedSearchCreate):
    db_search = models.SavedSearch(
        user_id=user_id,
        name=search.name,
        query=search.query,
        date_from=search.date_from,
        date_to=search.date_to,
        pages=search.pages,
    )
    db.add(db_search)
    db.commit()
    db.refresh(db_search)
    return db_search


def get_saved_searches(db: Session, user_id: int):
    return db.query(models.SavedSearch).filter(models.SavedSearch.user_id == user_id).all()


def delete_saved_search(db: Session, search_id: int, user_id: int):
    obj = (
        db.query(models.SavedSearch)
        .filter(models.SavedSearch.id == search_id, models.SavedSearch.user_id == user_id)
        .first()
    )
    if obj:
        db.delete(obj)
        db.commit()
        return True
    return False


# ---- Export Jobs ----
def create_export_job(db: Session, user_id: int, fmt: str):
    job = models.ExportJob(user_id=user_id, format=fmt, status="pending")
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def update_export_job(db: Session, job_id: int, status: str, file_url: Optional[str] = None):
    job = db.query(models.ExportJob).filter(models.ExportJob.id == job_id).first()
    if job:
        job.status = status
        if file_url:
            job.file_url = file_url
        db.commit()
        db.refresh(job)
    return job


# ---- Alert CRUD ----
def get_alerts(db: Session, user_id: int, limit: int = 50, offset: int = 0):
    return (
        db.query(models.Alert)
        .join(models.SavedSearch)
        .filter(models.SavedSearch.user_id == user_id)
        .order_by(models.Alert.sent_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


def create_alert(db: Session, saved_search_id: int, fb_post_id: str, delivery_method: str = "webhook"):
    alert = models.Alert(
        saved_search_id=saved_search_id,
        fb_post_id=fb_post_id,
        delivery_method=delivery_method,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


# ---- Webhook Endpoint CRUD ----
def create_webhook_endpoint(db: Session, user_id: int, endpoint: schemas.WebhookEndpointCreate):
    wh = models.WebhookEndpoint(
        user_id=user_id,
        url=endpoint.url,
        secret=endpoint.secret,
    )
    db.add(wh)
    db.commit()
    db.refresh(wh)
    return wh


def get_webhook_endpoints(db: Session, user_id: int):
    return db.query(models.WebhookEndpoint).filter(
        models.WebhookEndpoint.user_id == user_id
    ).all()


def delete_webhook_endpoint(db: Session, endpoint_id: int, user_id: int):
    obj = (
        db.query(models.WebhookEndpoint)
        .filter(models.WebhookEndpoint.id == endpoint_id, models.WebhookEndpoint.user_id == user_id)
        .first()
    )
    if obj:
        db.delete(obj)
        db.commit()
        return True
    return False