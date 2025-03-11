from celery import Celery

celery_app = Celery(
    "tasks",
    broker="redis://localhost:6379/0",  # Ensure Redis is running
    backend="redis://localhost:6379/0"
)

@celery_app.task(name="run_instagram_job")
def run_instagram_job(job_id, shortcode1_list, shortcode2_list, variant, params, metadata):
    """
    Simulates a long-running Instagram job.
    """
    import time
    time.sleep(10)  # Simulate processing delay
    return {
        "job_id": job_id,
        "shortcode1_list": shortcode1_list,
        "shortcode2_list": shortcode2_list,
        "variant": variant,
        "params": params,
        "metadata": metadata,
        "status": "completed"
    }
