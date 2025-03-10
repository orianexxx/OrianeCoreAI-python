from fastapi import APIRouter, HTTPException, Query, Depends, Body
from fastapi.security import HTTPBasicCredentials
from pydantic import BaseModel
from auth.basic import verify_credentials
from api.instagram.video.frames_window import InstagramVideoFramesWindowAPI
from api.instagram.video.frames_window_bulk import InstagramVideoFramesWindowBulkAPI
from api.instagram.video.frames_window_async import InstagramVideoFramesWindowAsyncAPI
from api.instagram.video.frames_splitting import InstagramVideoFramesSplittingAPI
from api.instagram.video.frames_splitting_bulk import InstagramVideoFramesSplittingBulkAPI
from api.instagram.video.frames_splitting_async import InstagramVideoFramesSplittingAsyncAPI

CONTROLLER_NAME = "Instagram Video Models"

router = APIRouter()

@router.get("/instagram/video/frames_window", tags=[CONTROLLER_NAME])
async def get_instagram_video_frames_window(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    shortcode1: str = Query(...),
    shortcode2: str = Query(...),
    start_frame: int = Query(0, description="The start frame for video comparison."),
    end_frame: int = Query(32, description="The end frame for video comparison."),
    metadata: bool = Query(True, description="Whether to output metadata.")
):
    """
    Compare two Instagram reels videos and return their similarity percentage and video's metadata.
    """
    try:
        api = InstagramVideoFramesWindowAPI(
            shortcode1, shortcode2, start_frame, end_frame, logs=True, metadata=metadata
        )
        similarity = api.prediction
        response = {"similarity_percentage": similarity}
        if metadata:
            response["metadata"] = api.metadata
        if similarity is None:
            raise HTTPException(status_code=400, detail="Failed to fetch one or both videos.")
        return response
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/instagram/video/frames_window/bulk", tags=[CONTROLLER_NAME])
async def post_instagram_video_frames_window_bulk(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    shortcode1: str = Query(..., description="Shortcode or URL for the base video"),
    shortcode2_list: list[str] = Body(..., embed=True, description="Array of shortcodes or URLs for the videos to compare"),
    frames_number: int = Query(8, description="Number of frames to split the videos into"),
    metadata: bool = Query(True, description="Whether to output metadata")
):
    """
    Bulk compare one Instagram video (shortcode1) with multiple videos (shortcode2_list).
    
    - Fetches the video for shortcode1 once.
    - Iterates over the provided list of shortcode2, fetching each video and comparing it with video1.
    - Returns an array of comparison results.
    """
    try:
        api = InstagramVideoFramesWindowBulkAPI(
            url1=shortcode1,
            urls2=shortcode2_list,
            frames_number=frames_number,
            logs=True,
            metadata=metadata
        )
        return {"results": api.results, "time_to_response": api.time_to_response}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/instagram/video/frames_splitting", tags=[CONTROLLER_NAME])
async def get_instagram_video_frames_splitting(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    shortcode1: str = Query(...),
    shortcode2: str = Query(...),
    frames_number: int = Query(8, description="Number of frames to split the videos into"),
    metadata: bool = Query(True, description="Whether to output metadata.")
):
    """
    Compare two Instagram reels videos and return their similarity percentage and video's metadata.
    """
    try:
        api = InstagramVideoFramesSplittingAPI(
            shortcode1, shortcode2, frames_number, logs=True, metadata=metadata
        )
        similarity = api.prediction
        response = {"similarity_percentage": similarity}
        if metadata:
            response["metadata"] = api.metadata
        if similarity is None:
            raise HTTPException(status_code=400, detail="Failed to fetch one or both videos.")
        return response
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/instagram/video/frames_splitting/bulk", tags=[CONTROLLER_NAME])
async def post_instagram_video_frames_splitting_bulk(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    shortcode1: str = Query(..., description="Shortcode or URL for the base video"),
    shortcode2_list: list[str] = Body(..., embed=True, description="Array of shortcodes or URLs for the videos to compare"),
    frames_number: int = Query(8, description="Number of frames to split the videos into"),
    metadata: bool = Query(True, description="Whether to output metadata")
):
    """
    Bulk compare one Instagram video (shortcode1) with multiple videos (shortcode2_list).
    
    - Fetches the video for shortcode1 once.
    - Iterates over the provided list of shortcode2, fetching each video and comparing it with video1.
    - Returns an array of comparison results.
    """
    try:
        api = InstagramVideoFramesSplittingBulkAPI(
            url1=shortcode1,
            urls2=shortcode2_list,
            frames_number=frames_number,
            logs=True,
            metadata=metadata
        )
        return {"results": api.results, "time_to_response": api.time_to_response}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class FramesSplittingParams(BaseModel):
    split_frames: int = 8

class FramesWindowParams(BaseModel):
    start_frame: int = 0
    end_frame: int = 32

class Params(BaseModel):
    frames_splitting: FramesSplittingParams | None = None
    frames_window: FramesWindowParams | None = None

@router.post("/instagram/video/frames_splitting/async", tags=[CONTROLLER_NAME])
async def post_instagram_video_frames_splitting_async(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    job_id: str = Query(..., description="Unique job ID for the request"),
    variant: str = Query(..., description="The variant of the model to use ('frames_splitting' or 'frames_window')"),
    shortcode1_list: list[str] = Body(..., embed=True, description="Array of shortcodes 1 or URLs for the videos to compare"),
    shortcode2_list: list[str] = Body(..., embed=True, description="Array of shortcodes 2 or URLs for the videos to compare"),
    params: Params = Body(..., description="Configuration parameters for the selected model"),
    metadata: bool = Query(True, description="Whether to include metadata in the response")
):
    """
    Bulk compare Instagram videos.

    - Fetches each video in `shortcode1_list` once.
    - Iterates over `shortcode2_list`, fetching each video and comparing it with each video in `shortcode1_list`.
    - Stores results in the Supabase `ai-results` table using the provided `job_id`.
    - Returns an array of comparison results.

    **Variants:**
    - `frames_splitting`: Requires `params.frames_splitting.split_frames`.
    - `frames_window`: Requires `params.frames_window.start_frame` and `params.frames_window.end_frame`.
    """
    try:
        if variant == "frames_splitting":
            if not params.frames_splitting:
                raise HTTPException(status_code=400, detail="Missing required params.frames_splitting object.")
            api = InstagramVideoFramesSplittingAsyncAPI(
                job_id=job_id,
                urls1=shortcode1_list,
                urls2=shortcode2_list,
                frames_number=params.frames_splitting.split_frames,
                logs=True,
                metadata=metadata
            )
        elif variant == "frames_window":
            if not params.frames_window:
                raise HTTPException(status_code=400, detail="Missing required params.frames_window object.")
            api = InstagramVideoFramesWindowAsyncAPI(
                job_id=job_id,
                urls1=shortcode1_list,
                urls2=shortcode2_list,
                start_frame=params.frames_window.start_frame,
                end_frame=params.frames_window.end_frame,
                logs=True,
                metadata=metadata
            )
        else:
            raise HTTPException(status_code=400, detail="Invalid variant. Choose 'frames_splitting' or 'frames_window'.")
        return {
            "job_id": job_id,
            "variant": variant,
            "results": api.results,
            "time_to_response": api.time_to_response
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
