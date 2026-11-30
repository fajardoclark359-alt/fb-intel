from celery import Celery
import os

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "fb_intel",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["app.tasks.collection_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,
    beat_schedule={
        "collect-all-pages-every-30min": {
            "task": "app.tasks.collection_tasks.collect_all_pages_for_user",
            "schedule": 1800.0,  # 30 minutes
        },
    },
)