from typing import List
from fastapi import APIRouter, HTTPException, Query, Depends, Body
from fastapi.security import HTTPBasicCredentials
from auth.basic import verify_credentials
from api.services.instagram.utilities.video_analyzer import InstagramVideoAnalyzerAPI

CONTROLLER_NAME = "Instagram Video Utilities"

router = APIRouter()

@router.get("/instagram/utilities/video_analyzer", tags=[CONTROLLER_NAME])
async def get_instagram_video_analyzer(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    shortcodes: list[str] = Query(..., description="List of Instagram reel shortcodes or URLs."),
    metadata: bool = Query(True, description="Whether to output metadata.")
):
    """
    Analyze multiple Instagram reels videos.
    
    Args:
        shortcodes (list[str]): List of Instagram URLs or shortcodes.
        metadata (bool): Whether to include metadata.

    Returns:
        JSON response with fetch status and metadata (if enabled).
    """
    try:
        # Initialize API for fetching videos and metadata
        api = InstagramVideoAnalyzerAPI(shortcodes, metadata=metadata, logs=True)
        
        response = {"data": api.results}
        
        if metadata:
            response["metadata"] = api.metadata

        return response

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/instagram/utilities/video_analyzer/bulk", tags=[CONTROLLER_NAME])
async def get_instagram_video_analyzer_bulk(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    shortcodes: List[str] = Body(..., description="List of Instagram reel shortcodes or URLs."),
    metadata: bool = Query(True, description="Whether to output metadata.")
):
    """
    Analyze multiple Instagram reels videos.

    Args:
        shortcodes (List[str]): List of Instagram URLs or shortcodes.
        metadata (bool): Whether to include metadata.

    Returns:
        JSON response with fetch status and metadata (if enabled).
    """
    try:
        if not shortcodes:
            raise HTTPException(status_code=400, detail="Shortcodes list cannot be empty.")

        # Initialize API for fetching videos and metadata
        api = InstagramVideoAnalyzerAPI(shortcodes, metadata=metadata, logs=True)
        
        response = {"results": api.results}
        
        if metadata:
            response["metadata"] = api.metadata

        return response

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
