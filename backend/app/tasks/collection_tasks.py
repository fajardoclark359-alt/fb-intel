from app.celery_app import celery_app
from app.database import SessionLocal
from app import crud, collector
from app.models import User, FBPage
import logging

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3)
def collect_all_pages_for_user(self):
    """
    Scheduled task: collect new posts for all active Pages across all users.
    Runs every 30 minutes via Celery Beat.
    """
    db = SessionLocal()
    try:
        users = db.query(User).filter(User.is_active == True).all()
        total_collected = 0
        results = []

        for user in users:
            pages = (
                db.query(FBPage)
                .filter(FBPage.user_id == user.id, FBPage.is_active == True)
                .all()
            )
            for page in pages:
                try:
                    n = collector.collect_posts_for_page(db, page)
                    total_collected += n
                    results.append({
                        "user_id": user.id,
                        "page_id": page.id,
                        "page_name": page.page_name,
                        "collected": n,
                    })
                except Exception as e:
                    logger.error(
                        f"Collection failed for user {user.id}, page {page.id}: {e}"
                    )
                    results.append({
                        "user_id": user.id,
                        "page_id": page.id,
                        "page_name": page.page_name,
                        "error": str(e),
                    })

        logger.info(
            f"Scheduled collection complete: {total_collected} new posts across {len(users)} users"
        )
        return {"total_collected": total_collected, "results": results}
    finally:
        db.close()


@celery_app.task(bind=True, max_retries=3)
def collect_page_posts_task(self, page_id: int, user_id: int):
    """
    On-demand task: collect posts for a specific Page.
    """
    db = SessionLocal()
    try:
        page = crud.get_page(db, page_id, user_id)
        if not page or not page.is_active:
            return {"status": "error", "message": "Page not found or inactive"}

        n = collector.collect_posts_for_page(db, page)
        return {
            "status": "success",
            "page_id": page_id,
            "page_name": page.page_name,
            "collected": n,
        }
    except Exception as e:
        logger.error(f"Collection task failed: {e}")
        raise self.retry(exc=e, countdown=60)
    finally:
        db.close()