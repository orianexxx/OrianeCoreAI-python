from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from models.insta_video_comparator import InstagramVideoComparator

app = FastAPI()

@app.get("/")
def read_root():
  '''
  Root endpoint for the API.
  Returns:
    dict: A welcome message.
  '''
  return {"message": "Welcome to Oriane's AI server"}

@app.post("/instagram/video-comparator")
def video_comparator(url1: str, url2: str):
  '''
  Compare two Instagram videos and return their similarity percentage.
  Args:
    request (VideoComparisonRequest): The request containing the two video URLs or shortcodes.
  Returns:
    dict: A dictionary containing the similarity percentage.
  Raises:
    HTTPException: If the input URLs or shortcodes are invalid.
  '''
  comparator = InstagramVideoComparator()
  similarity = comparator.compare_videos(url1, url2)
  if similarity == -1.0:
    raise HTTPException(status_code=400, detail="Failed to fetch one or both videos.")
  return {"similarity_percentage": similarity}


if __name__ == "__main__":
  import uvicorn
  uvicorn.run(app, host="0.0.0.0", port=8000)
