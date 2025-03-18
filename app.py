import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.openapi.docs import get_swagger_ui_html
from env import API_TITLE, API_MESSAGE, API_HOST, API_PORT, DEBUG
from lib.logs import setup_logging

setup_logging(debug=DEBUG, store_logs=False, keep_history=False, milliseconds=False)

app = FastAPI(docs_url=None, redoc_url=None, title=API_TITLE)

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title=API_TITLE,
        swagger_favicon_url="/static/favicon.png",
    )

@app.get("/", include_in_schema=False)
async def read_root():
    return {"message": API_MESSAGE}

from api.controllers.instagram.jobs.controller import router as instagram_jobs_controller
from api.controllers.instagram.video.controller import router as instagram_video_router
from api.controllers.instagram.utilities.controller import router as instagram_utilities_router

app.include_router(instagram_jobs_controller)
app.include_router(instagram_video_router)
app.include_router(instagram_utilities_router)

def run_app(host: str, port: int):
    uvicorn.run(app, host=host, port=port)

if __name__ == "__main__":
    run_app(host=API_HOST, port=API_PORT)
