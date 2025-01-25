<<<<<<< HEAD
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.openapi.docs import get_swagger_ui_html
from models.insta_video_comparator import InstagramVideoComparator
=======
import os
from dotenv import load_dotenv
from app import run_app
>>>>>>> main

load_dotenv()

<<<<<<< HEAD
API_TITLE = "Oriane AI Server"

app = FastAPI(docs_url=None, redoc_url=None, title=API_TITLE)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    """
    Customized Swagger UI endpoint.
    Returns:
      str: The HTML content of the Swagger UI.
    """
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title=API_TITLE,
        swagger_favicon_url="/static/favicon.png",
    )


@app.get("/", include_in_schema=False)
def read_root():
    """
    Root endpoint for the API.
    Returns:
      dict: A welcome message.
    """
    return {"message": "Welcome to Oriane's AI server"}


@app.post("/instagram/video-comparator", tags=["Models"])
def video_comparator(url1: str, url2: str):
    """
    Compare two Instagram videos and return their similarity percentage.
    Args:
      request (VideoComparisonRequest): The request containing the two video URLs or shortcodes.
    Returns:
      dict: A dictionary containing the similarity percentage.
    Raises:
      HTTPException: If the input URLs or shortcodes are invalid.
    """
    comparator = InstagramVideoComparator()
    similarity = comparator.compare_videos(url1, url2)
    if similarity == -1.0:
        raise HTTPException(
            status_code=400, detail="Failed to fetch one or both videos."
        )
    return {"similarity_percentage": similarity}
=======
PORT = os.environ.get('PORT', 8080)
USERNAME = os.getenv("BASIC_AUTH_USERNAME")
PASSWORD = os.getenv("BASIC_AUTH_PASSWORD")
>>>>>>> main

if not USERNAME or not PASSWORD:
    raise RuntimeError("BASIC_AUTH_USERNAME or BASIC_AUTH_PASSWORD not set in .env file")

if __name__ == "__main__":
    run_app(host="127.0.0.1", port=int(PORT))
