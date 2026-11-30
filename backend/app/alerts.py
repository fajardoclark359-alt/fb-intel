import requests
from typing import Optional, List, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from . import models, crud
from .schemas import SavedSearchOut


def check_saved_search_alerts(
    db: Session,
    user_id: int,
    new_posts: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Check new posts against the active saved searches of a single user.
    Returns list of alerts that were triggered.
    """
    alerts_triggered = []

    # Get all active saved searches for this user only
    saved_searches = (
        db.query(models.SavedSearch)
        .filter(models.SavedSearch.user_id == user_id, models.SavedSearch.is_active == True)
        .all()
    )

    if not saved_searches:
        return alerts_triggered

    for post in new_posts:
        post_message = (post.get("message") or "").lower()
        post_id = post.get("fb_post_id", "")

        for search in saved_searches:
            query = (search.query or "").strip()
            if not query:
                continue

            # Simple keyword matching (supports OR with comma)
            keywords = [k.strip().lower() for k in query.split(",") if k.strip()]
            matched = any(kw in post_message for kw in keywords)

            if matched:
                # Check if alert already exists for this post + search
                existing = (
                    db.query(models.Alert)
                    .filter(
                        models.Alert.saved_search_id == search.id,
                        models.Alert.fb_post_id == post_id,
                    )
                    .first()
                )
                if existing:
                    continue

                # Create alert
                alert = models.Alert(
                    saved_search_id=search.id,
                    fb_post_id=post_id,
                    delivery_method="webhook",
                )
                db.add(alert)
                db.commit()
                db.refresh(alert)

                alerts_triggered.append({
                    "alert_id": alert.id,
                    "saved_search_id": search.id,
                    "saved_search_name": search.name,
                    "fb_post_id": post_id,
                    "post_message": post.get("message", "")[:100],
                    "sent_at": alert.sent_at.isoformat() if alert.sent_at else None,
                })

    return alerts_triggered


def send_webhook_alert(webhook_url: str, payload: Dict[str, Any], secret: Optional[str] = None) -> bool:
    """Send an alert payload to a webhook URL."""
    try:
        headers = {"Content-Type": "application/json"}
        if secret:
            import hmac
            import hashlib
            import json
            body = json.dumps(payload, separators=(",", ":")).encode()
            signature = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
            headers["X-FBIntel-Signature"] = f"sha256={signature}"

        resp = requests.post(webhook_url, json=payload, headers=headers, timeout=15)
        return resp.status_code in (200, 201, 202, 204)
    except Exception:
        return False


# Scheduled task helper: process pending alerts
def process_pending_alerts(db: Session, webhook_endpoints: List[models.WebhookEndpoint]):
    """
    Send pending alerts via webhook.
    """
    pending = (
        db.query(models.Alert)
        .filter(models.Alert.delivery_method == "webhook")
        .all()
    )

    results = []
    for alert in pending:
        search = db.query(models.SavedSearch).filter(
            models.SavedSearch.id == alert.saved_search_id
        ).first()
        if not search:
            continue

        user = db.query(models.User).filter(
            models.User.id == search.user_id
        ).first()
        if not user:
            continue

        user_hooks = [w for w in webhook_endpoints if w.user_id == user.id and w.is_active]
        if not user_hooks:
            continue

        post = (
            db.query(models.FBPost)
            .filter(models.FBPost.fb_post_id == alert.fb_post_id)
            .first()
        )
        if not post:
            continue

        payload = {
            "alert_id": alert.id,
            "saved_search": {
                "id": search.id,
                "name": search.name,
                "query": search.query,
            },
            "post": {
                "fb_post_id": post.fb_post_id,
                "message": post.message,
                "created_time": post.created_time.isoformat() if post.created_time else None,
                "sentiment": post.sentiment,
                "like_count": post.like_count,
                "share_count": post.share_count,
                "comment_count": post.comment_count,
                "post_url": post.post_url,
            },
            "sent_at": alert.sent_at.isoformat() if alert.sent_at else None,
        }

        for hook in user_hooks:
            success = send_webhook_alert(hook.url, payload, hook.secret)
            results.append({
                "alert_id": alert.id,
                "webhook_url": hook.url,
                "sent": success,
            })

    return results