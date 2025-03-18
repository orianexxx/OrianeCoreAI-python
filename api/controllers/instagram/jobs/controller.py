from fastapi import APIRouter, HTTPException, Query, Depends, Body, BackgroundTasks
from fastapi.security import HTTPBasicCredentials
from pydantic import BaseModel
from auth.basic import verify_credentials
from api.tasks import run_job
from lib.logs import log

CONTROLLER_NAME = "Instagram Jobs"
router = APIRouter()

class FramesSplittingParams(BaseModel):
    split_frames: int = 8

class FramesWindowParams(BaseModel):
    start_frame: int = 0
    end_frame: int = 32

class Params(BaseModel):
    model: str
    variant: str
    frames_splitting: FramesSplittingParams | None = None
    frames_window: FramesWindowParams | None = None

@router.post("/instagram/jobs/async", tags=[CONTROLLER_NAME])
async def post_instagram_video_models_async(
    background_tasks: BackgroundTasks,
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    job_id: str = Query(..., description="Unique job ID for the request"),
    shortcode1_list: list[str] = Body(..., embed=True, description="Array of shortcodes 1"),
    shortcode2_list: list[str] = Body(..., embed=True, description="Array of shortcodes 2"),
    params: Params = Body(..., description="Configuration parameters for the selected model"),
    metadata: bool = Query(True, description="Include metadata in the response")
):
    """
    Enqueue an asynchronous Instagram job for video frames comparison.

    The endpoint validates the incoming parameters and enqueues the job to be processed
    in the background.
    """
    try:
        log(f"Received Job ID: {job_id}", level='info')
        log(f"Shortcode1 List: {shortcode1_list}", level='info')
        log(f"Shortcode2 List: {shortcode2_list}", level='info')
        log(f"Params: {params.model_dump()}", level='info')
        log(f"Metadata: {metadata}", level='info')

        # Validate required parameters
        if not params.model:
            raise HTTPException(status_code=400, detail="Missing required 'model' parameter.")

        if params.variant not in ["frames_splitting", "frames_window"]:
            raise HTTPException(
                status_code=400,
                detail="Invalid variant. Choose 'frames_splitting' or 'frames_window'."
            )

        if params.variant == "frames_splitting" and not params.frames_splitting:
            raise HTTPException(
                status_code=400,
                detail="Parameter 'frames_splitting' must be provided when variant is 'frames_splitting'."
            )

        if params.variant == "frames_window" and not params.frames_window:
            raise HTTPException(
                status_code=400,
                detail="Parameter 'frames_window' must be provided when variant is 'frames_window'."
            )

        # Enqueue the background task for processing the Instagram job.
        background_tasks.add_task(
            run_job.run_instagram_job,
            job_id,
            shortcode1_list,
            shortcode2_list,
            params.variant,
            params.model_dump(),
            metadata
        )
        log(f"Job {job_id} queued as background task.", level='info')

        return {
            "job_id": job_id,
            "message": "Job queued successfully. Check logs for task progress."
        }

    except ValueError as ve:
        log(f"ValueError: {ve}", level='error')
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as ex:
        log(f"Unhandled Exception: {ex}", level='error')
        raise HTTPException(status_code=500, detail=str(ex))
