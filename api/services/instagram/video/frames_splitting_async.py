import os
import cv2
import time
from lib.scraping.instagram import get_instagram_reel, get_instagram_shortcode
from models.video.frames_splitting import VideoFramesSplittingComparatorModel
from auth.supabase import init_supabase

class InstagramVideoFramesSplittingAsyncAPI:
  """
  API Controller for async video frames comparison.

  This class fetches the videos corresponding to each shortcode1 in urls1 only once and then,
  for each shortcode2 in urls2, fetches its video and compares it with every video1 in urls1.
  The results (including optional metadata) are stored in the `results` attribute and
  inserted into the Supabase `ai-results` table.
  """
  def __init__(self, job_id: str, urls1: list, urls2: list, frames_number=8, logs=False, metadata=False):
    start_time = time.time()
    self.logs = logs
    self.metadata_enabled = metadata
    self.metadata = {"logs": []} if metadata else {}
    self.job_id = job_id
    self.supabase = init_supabase()

    self.shortcode1_list = [get_instagram_shortcode(url) for url in urls1]
    self.shortcode2_list = [get_instagram_shortcode(url) for url in urls2]

    if not self.shortcode1_list or any(not s for s in self.shortcode1_list):
      self._log("Invalid URL or shortcode for one or more video 1")
      raise ValueError("Invalid URL or shortcode for one or more video 1")

    if not self.shortcode2_list or any(not s for s in self.shortcode2_list):
      self._log("Invalid URL or shortcode for one or more video 2")
      raise ValueError("Invalid URL or shortcode for one or more video 2")

    # Calculate total permutations and update the job in Supabase
    self.total_permutations = len(self.shortcode1_list) * len(self.shortcode2_list)
    self.permutations_processed = 0
    self._update_ai_job({"permutations_processed": self.permutations_processed})

    self.videos1 = {}
    for shortcode1 in self.shortcode1_list:
      video1 = get_instagram_reel(shortcode1)
      if not video1:
        self._log(f"Failed to fetch video for shortcode1: {shortcode1}")
        self._store_error_in_supabase(shortcode1)
        continue
      self._log(f"Fetched video1 for shortcode: {shortcode1}")
      self.videos1[shortcode1] = video1

    self.model = VideoFramesSplittingComparatorModel(log_errors=logs)
    self.model_name = self.model.model_name
    self._log("Initialized VideoFramesSplittingComparatorModel")

    self.results = []
    for s1, video1 in self.videos1.items():
      for s2 in self.shortcode2_list:
        try:
          start_comparison = time.time()
          result = {
            "monitored": s1,
            "watched": s2,
            "job_id": self.job_id
          }
          
          video2 = get_instagram_reel(s2)
          if not video2:
            self._log(f"Failed to fetch video for shortcode2: {s2}")
            self._store_error_in_supabase(s2)
            continue

          similarity = self.model.compare_videos(video1, video2, frames_number)
          result["similarity"] = similarity

          if metadata:
            video1_metadata = self._extract_video_metadata(video1)
            video2_metadata = self._extract_video_metadata(video2)
            result["metadata"] = {
              "model": self.model_name,
              "variant": "frames_splitting",
              "video1": {
                "duration": video1_metadata[0],
                "frames": video1_metadata[1],
                "resolution": video1_metadata[2]
              },
              "video2": {
                "duration": video2_metadata[0],
                "frames": video2_metadata[1],
                "resolution": video2_metadata[2]
              },
            }

          end_comparison = time.time()
          result["processed_in_secs"] = round(end_comparison - start_comparison)

          self._store_result_in_supabase(result)
          self.results.append(result)
        except Exception as e:
          self._log(f"Error comparing videos: {e}")
          continue

    end_time = time.time()
    self.time_to_response = round(end_time - start_time, 2)
    self._log(f"Job {self.job_id} processing completed in {self.time_to_response} seconds")

    # Mark job as finished
    self._update_ai_job({
      "state": "DONE",
      "finished_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
      "finished_in": self.time_to_response,
    })

  def _log(self, message: str):
    if self.logs:
      if self.metadata_enabled:
        self.metadata.setdefault("logs", []).append(message)
      else:
        print(f"[LOG] {message}")

  def _extract_video_metadata(self, video_content: bytes):
    if not video_content:
      return None, None, None
    try:
      temp_dir = "tmp"
      os.makedirs(temp_dir, exist_ok=True)
      video_file = os.path.join(temp_dir, "temp_video.mp4")
      with open(video_file, "wb") as f:
        f.write(video_content)
      cap = cv2.VideoCapture(video_file)
      if not cap.isOpened():
        return None, None, None
      fps = cap.get(cv2.CAP_PROP_FPS)
      total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
      duration = total_frames / fps if fps > 0 else None
      width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
      height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
      resolution = (width, height)
      cap.release()
      os.remove(video_file)
      return duration, total_frames, resolution
    except Exception as e:
      self._log(f"Error extracting video metadata: {e}")
      return None, None, None

  def _store_result_in_supabase(self, result: dict):
    try:
      data = {
        "job_id": result["job_id"],
        "monitored": result["monitored"],
        "watched": result["watched"],
        "similarity": result.get("similarity"),
        "processed_in_secs": result["processed_in_secs"],
      }
      if "metadata" in result:
        data["metadata"] = result["metadata"]

      response = self.supabase.table("ai_results").insert(data).execute()
      self._log(f"Stored result in Supabase: {response}")

      self.permutations_processed += 1
      self._update_ai_job({"permutations_processed": self.permutations_processed})
    except Exception as e:
      self._log(f"Error storing result in Supabase: {e}")

  def _store_error_in_supabase(self, shortcode: str):
    try:
      data = {
        "job_id": self.job_id,
        "video_code": shortcode
      }
      response = self.supabase.table("ai_errors").insert(data).execute()
      self._log(f"Stored error in Supabase: {response}")

      self.permutations_processed += 1
      self._update_ai_job({"permutations_processed": self.permutations_processed})
    except Exception as e:
      self._log(f"Error storing error in Supabase: {e}")

  def _update_ai_job(self, updates: dict):
    """Update ai_jobs table with job progress."""
    try:
      response = self.supabase.table("ai_jobs").update(updates).eq("id", self.job_id).execute()
      self._log(f"Updated ai_jobs: {updates}")
    except Exception as e:
      self._log(f"Error updating ai_jobs: {e}")
