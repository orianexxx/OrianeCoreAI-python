import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.openapi.docs import get_swagger_ui_html
from api.instagram.reel_comparator import InstagramReelComparatorAPI


API_TITLE = "Oriane AI Server"
API_VERSION = "v.0.0.1"
API_MESSAGE = f"{API_TITLE}. Go to /docs or https://oriane.xyz"
LOGS = True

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
    """
    Root endpoint for the API.
    Returns:
      dict: A welcome message.
    """
    return {"message": API_MESSAGE}


@app.post("/instagram/reel-comparator", tags=["Video Models"])
async def reel_comparator(
    url1_or_shortcode1: str, url2_or_shortcode2: str, start_frame=0, end_frame=32, metadata=True
):
    """
    \nCompare two Instagram videos and return their similarity percentage.
    \nArgs:
        \n- url1_or_shortcode1 (str): The video/reel URL or the reel ShortCode.
        \n- url2_or_shortcode2 (str): The video/reel URL or the reel ShortCode.
        \n- start_frame (int, optional): The start frame for video comparison. Defaults to 0.
        \n- end_frame (int, optional): The end frame for video comparison. Defaults to 32.
        \n- metadata (bool, optional): Whether to output metadata. Defaults to True.
    \nReturns:
      \n- JSON: A dictionary containing the similarity percentage.
    \nRaises:
      \n- HTTPException: If the input URLs or shortcodes are invalid.
    """
    try:
        model = InstagramReelComparatorAPI(
            url1_or_shortcode1, url2_or_shortcode2, start_frame, end_frame, LOGS, metadata
        )
        similarity = model.prediction
        response = {
            "similarity_percentage": model.prediction,
            "metadata": model.metadata
        }
        if similarity == -1.0:
            raise HTTPException(
                status_code=400, detail="Failed to fetch one or both videos."
            )
        return response
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="An unexpected error occurred")


def run_app(host: str, port: int):
    uvicorn.run(app, host=host, port=port)

if __name__ == "__main__":
    run_app(host="localhost", port=8080)
