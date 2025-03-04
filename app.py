import os
import time
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from fastapi.openapi.docs import get_swagger_ui_html
from api.instagram.reel_video_comparator import InstagramReelVideoComparatorAPI
from api.instagram.reel_audio_comparator import InstagramReelAudioComparatorAPI
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
    logging.FileHandler(f"{os.path.expanduser('~')}/oriane-ai-server-dev.log"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

logger.info("FastAPI application is starting...")

# Load environment variables from .env file
load_dotenv()

# Configuration from environment variables
API_TITLE = os.getenv("API_TITLE", "Oriane AI Server")
API_VERSION = os.getenv("API_VERSION", "v.0.1")
API_MESSAGE = os.getenv("API_MESSAGE", f"{API_TITLE}. Go to /docs or https://oriane.xyz")
API_LOGS = os.getenv("API_LOGS", "True").lower() == "true"
API_HOST = os.getenv("HOST", "127.0.0.1")
API_PORT = int(os.getenv("PORT", 8080))
API_USERNAME = os.getenv("API_USERNAME")
API_PASSWORD = os.getenv("API_PASSWORD")

# Basic Authentication
security = HTTPBasic()

# Initialize FastAPI app
app = FastAPI(docs_url=None, redoc_url=None, title=API_TITLE)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Custom Swagger UI
@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    """Custom Swagger UI"""
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title=API_TITLE,
        swagger_favicon_url="/static/favicon.png",
    )

# Root endpoint
@app.get("/", include_in_schema=False)
async def read_root():
    """
    Root endpoint for the API.
    Returns:
      dict: A welcome message.
    """
    return {"message": API_MESSAGE}

# Verify Basic Authentication
def verify_credentials(credentials: HTTPBasicCredentials = Depends(security)):
    """
    Verifies the provided credentials against the API's credentials.
    - Args:
      credentials (HTTPBasicCredentials): The provided credentials.
    - Returns:
        bool: True if the credentials are valid, otherwise False.
    """
    correct_username = credentials.username == API_USERNAME
    correct_password = credentials.password == API_PASSWORD
    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username

# Video comparison endpoint
@app.get("/instagram/reels-video-comparator", tags=["Instagram Models"])
async def reels_video_comparator(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    url1_or_shortcode1: str = Query(...),
    url2_or_shortcode2: str = Query(...),
    start_frame: int = Query(0, description="The start frame for video comparison."),
    end_frame: int = Query(32, description="The end frame for video comparison."),
    metadata: bool = Query(True, description="Whether to output metadata.")
):
    """
    \nCompare two Instagram reels videos and return their similarity percentage and video's metadata.
    \nArgs:
        \n- credentials (HTTPBasicCredentials): The provided basic authentication credentials.
        \n- url1_or_shortcode1 (str): The video/reel URL or the reel ShortCode.
        \n- url2_or_shortcode2 (str): The video/reel URL or the reel ShortCode.
        \n- start_frame (int, optional): The start frame for video comparison. Defaults to 0.
        \n- end_frame (int, optional): The end frame for video comparison. Defaults to 32.
        \n- metadata (bool, optional): Whether to output metadata. Defaults to True.
    \nReturns:
        \n- JSON: A dictionary containing the similarity percentage and metadata (if enabled).
    \nRaises:
        \n- HTTPException: If the input URLs or shortcodes are invalid.
    """
    try:
        api = InstagramReelVideoComparatorAPI(
            url1_or_shortcode1, url2_or_shortcode2, start_frame, end_frame, logs=API_LOGS, metadata=metadata
        )
        similarity = api.prediction
        response = {"similarity_percentage": similarity}
        if metadata:
            response["metadata"] = api.metadata
        if similarity == None:
            raise HTTPException(status_code=400, detail="Failed to fetch one or both videos.")
        return response
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Audio comparison endpoint
@app.get("/instagram/reels-audio-comparator", tags=["Instagram Models"])
async def reels_audio_comparator(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    url1_or_shortcode1: str = Query(...),
    url2_or_shortcode2: str = Query(...),
    start_frame: int = Query(0, description="The start frame for audio comparison."),
    end_frame: int = Query(32, description="The end frame for audio comparison."),
    metadata: bool = Query(True, description="Whether to output metadata.")
):
    """
    \nCompare two Instagram reels audio and return their similarity percentage and audio's metadata.
    \nArgs:
        \n- credentials (HTTPBasicCredentials): The provided basic authentication credentials.
        \n- url1_or_shortcode1 (str): The video/reel URL or the reel ShortCode.
        \n- url2_or_shortcode2 (str): The video/reel URL or the reel ShortCode.
        \n- start_frame (int, optional): The start frame for audio comparison. Defaults to 0.
        \n- end_frame (int, optional): The end frame for audio comparison. Defaults to 32.
        \n- metadata (bool, optional): Whether to output metadata. Defaults to True.
    \nReturns:
        \n- JSON: A dictionary containing the similarity percentage and metadata (if enabled).
    \nRaises:
        \n- HTTPException: If the input URLs or shortcodes are invalid or an error occurs.
    """
    try:
        api = InstagramReelAudioComparatorAPI(
            url1_or_shortcode1, url2_or_shortcode2, start_frame, end_frame, logs=API_LOGS, metadata=metadata
        )
        similarity = api.prediction
        response = {"similarity_percentage": similarity}
        if metadata:
            response["metadata"] = api.metadata
        if similarity == None:
            raise HTTPException(status_code=400, detail="Failed to fetch or process one or both videos.")
        return response
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Multi-model comparison endpoint
@app.get("/instagram/reels-comparator", tags=["Multi Models"])
async def reels_comparator(
    credentials: HTTPBasicCredentials = Depends(verify_credentials),
    url1_or_shortcode1: str = Query(...),
    url2_or_shortcode2: str = Query(...),
    start_frame: int = Query(0, description="The start frame for video and audio comparison."),
    end_frame: int = Query(32, description="The end frame for video and audio comparison."),
    models_config: str = Query(
        '[{"video": true, "percentage": 50}, {"audio": true, "percentage": 50}]',
        description="Configuration for video and audio models. Example: [{'video': true, 'percentage': 50}, {'audio': true, 'percentage': 50}]"
    ),
    metadata: bool = Query(True, description="Whether to output metadata.")
):
    """
    \nCompare two Instagram reels using both video and audio models but download both reels once and return their similarity percentages and metadata.
    \nArgs:
        \n- credentials (HTTPBasicCredentials): The provided basic authentication credentials.
        \n- url1_or_shortcode1 (str): The video/reel URL or the reel ShortCode.
        \n- url2_or_shortcode2 (str): The video/reel URL or the reel ShortCode.
        \n- start_frame (int, optional): The start frame for video and audio comparison. Defaults to 0.
        \n- end_frame (int, optional): The end frame for video and audio comparison. Defaults to 32.
        \n- models_config (str, optional): Configuration for video and audio models. Defaults to '[{"video": true, "percentage": 50}, {"audio": true, "percentage": 50}]'.
        \n- metadata (bool, optional): Whether to output metadata. Defaults to True.
    \nReturns:
        \n- JSON: A dictionary containing the similarity percentages, weighted average, and metadata (if enabled).
    \nRaises:
        \n- HTTPException: If the input URLs or shortcodes are invalid or an error occurs.
    """
    try:
        start_time = time.time()
        import json
        models_config = json.loads(models_config)
        if not isinstance(models_config, list):
            raise ValueError("models_config must be a list of dictionaries.")
        video_config = next((model for model in models_config if model.get("video")), None)
        audio_config = next((model for model in models_config if model.get("audio")), None)
        if not video_config and not audio_config:
            raise ValueError("At least one model (video or audio) must be enabled in models_config.")
        video_similarity, video_metadata = None, {}
        if video_config and video_config.get("video"):
            video_api = InstagramReelVideoComparatorAPI(
                url1_or_shortcode1, url2_or_shortcode2, start_frame, end_frame, logs=API_LOGS, metadata=metadata
            )
            video_similarity = video_api.prediction
            if metadata:
                video_metadata = video_api.metadata
        audio_similarity, audio_metadata = None, {}
        if audio_config and audio_config.get("audio"):
            audio_api = InstagramReelAudioComparatorAPI(
                url1_or_shortcode1, url2_or_shortcode2, start_frame, end_frame, logs=API_LOGS, metadata=metadata
            )
            audio_similarity = audio_api.prediction
            if metadata:
                audio_metadata = audio_api.metadata
        video_percentage = video_config.get("percentage", 0) if video_config else 0
        audio_percentage = audio_config.get("percentage", 0) if audio_config else 0
        if video_similarity is not None and audio_similarity is not None:
            reels_similarity = (video_similarity * video_percentage + audio_similarity * audio_percentage) / 100
        elif video_similarity is not None:
            reels_similarity = video_similarity
        elif audio_similarity is not None:
            reels_similarity = audio_similarity
        else:
            reels_similarity = None
        end_time = time.time()
        time_to_response = round(end_time - start_time, 2)
        response = {
            "total_similarity": round(reels_similarity, 2),
            "video_similarity": round(video_similarity, 2) if video_similarity is not None else None,
            "audio_similarity": round(audio_similarity, 2) if audio_similarity is not None else None,
            "video_model_percentage": video_percentage,
            "audio_model_percentage": audio_percentage,
            "time_to_response_seconds": time_to_response
        }
        if metadata:
            response["metadata"] = {
                "video": video_metadata,
                "audio": audio_metadata,
            }
        if reels_similarity == None:
            raise HTTPException(status_code=400, detail="Failed to fetch or process one or both videos.")
        return response
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="An unexpected error occurred")


def run_app(host: str, port: int):
    uvicorn.run(app, host=host, port=port)

if __name__ == "__main__":
    run_app(host=API_HOST, port=API_PORT)
