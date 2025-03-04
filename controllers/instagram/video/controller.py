from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi.security import HTTPBasicCredentials
from auth.basic import verify_credentials
from api.instagram.video.frames_window import InstagramVideoFramesWindowAPI
from api.instagram.video.frames_splitting import InstagramVideoFramesSplittingAPI

CONTROLLER_NAME = "Instagram Video Models"

router = APIRouter()

@router.get("/instagram/video/frames_window", tags=[CONTROLLER_NAME])
async def instagram_video_frames_window(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    url1_or_shortcode1: str = Query(...),
    url2_or_shortcode2: str = Query(...),
    start_frame: int = Query(0, description="The start frame for video comparison."),
    end_frame: int = Query(32, description="The end frame for video comparison."),
    metadata: bool = Query(True, description="Whether to output metadata.")
):
    """
    Compare two Instagram reels videos and return their similarity percentage and video's metadata.
    """
    try:
        api = InstagramVideoFramesWindowAPI(
            url1_or_shortcode1, url2_or_shortcode2, start_frame, end_frame, logs=True, metadata=metadata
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
    

@router.get("/instagram/video/frames_splitting", tags=[CONTROLLER_NAME])
async def instagram_video_frames_window(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    shortcode1: str = Query(...),
    shortcode2: str = Query(...),
    frames_number: int = Query(8, description="The start frame for video comparison."),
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
