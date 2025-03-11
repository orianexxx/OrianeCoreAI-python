from celery import Celery

celery_app = Celery(
    "instagram_tasks",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0"
)

@celery_app.task
def test_task():
    return "Celery is working!"
