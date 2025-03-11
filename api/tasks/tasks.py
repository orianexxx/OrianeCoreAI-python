import logging
from celery import Celery, shared_task
from api.services.instagram.video.frames_window_async import InstagramVideoFramesWindowAsyncAPI
from api.services.instagram.video.frames_splitting_async import InstagramVideoFramesSplittingAsyncAPI

logger = logging.getLogger(__name__)

celery_app = Celery(
    "instagram_tasks",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0"
)

@shared_task(bind=True)
def run_instagram_job(self, job_id, shortcode1_list, shortcode2_list, variant, params, metadata):
    logger.info(f"Starting Instagram job {job_id} with variant {variant}")
    try:
        if variant == "frames_splitting":
            api = InstagramVideoFramesSplittingAsyncAPI(
                job_id=job_id,
                urls1=shortcode1_list,
                urls2=shortcode2_list,
                frames_number=params.get("frames_splitting", {}).get("split_frames", 8),
                logs=True,
                metadata=metadata
            )
        elif variant == "frames_window":
            api = InstagramVideoFramesWindowAsyncAPI(
                job_id=job_id,
                urls1=shortcode1_list,
                urls2=shortcode2_list,
                start_frame=params.get("frames_window", {}).get("start_frame", 0),
                end_frame=params.get("frames_window", {}).get("end_frame", 32),
                logs=True,
                metadata=metadata
            )
        else:
            raise ValueError("Invalid variant")
        logger.info(f"Instagram job {job_id} completed successfully")
        return {"results": api.results, "time_to_response": api.time_to_response}
    except Exception as e:
        logger.exception(f"Error processing Instagram job {job_id}")
        raise e
