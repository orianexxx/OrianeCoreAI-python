# app.py

import os
import time
import uvicorn
import logging
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.openapi.docs import get_swagger_ui_html
from env import API_TITLE, API_VERSION, API_MESSAGE, API_HOST, API_PORT

# Init FastAPI app
app = FastAPI(docs_url=None, redoc_url=None, title=API_TITLE)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Custom Swagger UI
@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title=API_TITLE,
        swagger_favicon_url="/static/favicon.png",
    )

# Root endpoint
@app.get("/", include_in_schema=False)
async def read_root():
    return {"message": API_MESSAGE}

# Load API controllers
from controllers.instagram.jobs.controller import router as instagram_jobs_controller
from controllers.instagram.video.controller import router as instagram_video_router
from controllers.instagram.utilities.controller import router as instagram_utilities_router

app.include_router(instagram_jobs_controller)
app.include_router(instagram_video_router)
app.include_router(instagram_utilities_router)

def run_app(host: str, port: int):
    uvicorn.run(app, host=host, port=port)

if __name__ == "__main__":
    run_app(host=API_HOST, port=API_PORT)
