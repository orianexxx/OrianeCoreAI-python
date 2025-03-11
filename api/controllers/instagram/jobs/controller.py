from fastapi import APIRouter, HTTPException, Query, Depends, Body, BackgroundTasks
from fastapi.security import HTTPBasicCredentials
from pydantic import BaseModel
from auth.basic import verify_credentials
from api.tasks import tasks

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
    try:
        # Debugging: Log received payload
        print(f"Received Job ID: {job_id}")
        print(f"Shortcode1 List: {shortcode1_list}")
        print(f"Shortcode2 List: {shortcode2_list}")
        print(f"Params: {params.model_dump()}")
        print(f"Metadata: {metadata}")

        if not params.model:
            raise HTTPException(status_code=400, detail="Missing required params.model object.")
        
        if params.variant not in ["frames_splitting", "frames_window"]:
            raise HTTPException(status_code=400, detail="Invalid variant. Choose 'frames_splitting' or 'frames_window'.")
        
        if params.variant == "frames_splitting" and not params.frames_splitting:
            raise HTTPException(status_code=400, detail="frames_splitting must be provided when variant is 'frames_splitting'.")
        
        if params.variant == "frames_window" and not params.frames_window:
            raise HTTPException(status_code=400, detail="frames_window must be provided when variant is 'frames_window'.")

        # Schedule the long-running job to run in the background
        background_tasks.add_task(
            tasks.run_instagram_job,
            job_id,
            shortcode1_list,
            shortcode2_list,
            params.variant,
            params.model_dump(),
            metadata
        )
        
        print(f"Job {job_id} queued as background task.")

        return {
            "job_id": job_id,
            "message": "Job queued successfully. Check logs for task progress."
        }

    except ValueError as e:
        print("ValueError:", str(e))
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        print("Unhandled Exception:", str(e))
        raise HTTPException(status_code=500, detail=str(e))
