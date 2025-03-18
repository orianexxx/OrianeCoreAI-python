import os
import cv2
import time
import concurrent.futures
from lib.scraping.instagram import get_instagram_reel, get_instagram_shortcode
from models.video.frames_splitting import VideoFramesSplittingComparatorModel
from auth.supabase import init_supabase
from lib.logs import log

class InstagramVideoFramesSplittingAsyncAPI:
    """
    API Controller for asynchronous video frames comparison.
    
    For each protected (monitored) Instagram reel, the API:
      - Fetches the video (one at a time).
      - Iterates through the watched (public) reels in blocks (e.g. 10 at a time).
      - Compares the protected video with each watched video using a frames splitting comparator.
      - Stores the result (or any errors) in Supabase.
    
    This design is optimized for memory and speed when processing thousands of protected videos
    against hundreds of thousands of watched videos.
    """
    
    def __init__(self, job_id: str, urls_protected: list, urls_watched: list, 
                 frames_number=8, watched_block_size=10, logs=False, metadata=False):
        # Initialization: validate URLs and setup Supabase and logging.
        self.job_id = job_id
        self.logs = logs
        self.metadata_enabled = metadata
        self.metadata = {"logs": []} if metadata else {}
        self.frames_number = frames_number
        self.watched_block_size = watched_block_size
        self.supabase = init_supabase()

        # Convert URLs to Instagram shortcodes.
        self.protected_shortcodes = [get_instagram_shortcode(url) for url in urls_protected]
        self.watched_shortcodes = [get_instagram_shortcode(url) for url in urls_watched]

        if not self.protected_shortcodes or any(not s for s in self.protected_shortcodes):
            self._log("Invalid URL or shortcode for one or more protected video")
            raise ValueError("Invalid URL or shortcode for one or more protected video")
        if not self.watched_shortcodes or any(not s for s in self.watched_shortcodes):
            self._log("Invalid URL or shortcode for one or more watched video")
            raise ValueError("Invalid URL or shortcode for one or more watched video")

        # Calculate total comparisons and update job progress.
        self.total_permutations = len(self.protected_shortcodes) * len(self.watched_shortcodes)
        self.permutations_processed = 0
        self._update_ai_job({"permutations_processed": self.permutations_processed})

        # Initialize the video comparison model.
        self.model = VideoFramesSplittingComparatorModel(log_errors=logs)
        self.model_name = self.model.model_name
        self._log("Initialized VideoFramesSplittingComparatorModel")

        self.results = []
        self.time_to_response = None

    def run(self):
        """Main processing method to compare protected videos with watched videos."""
        start_time = time.time()
        
        # Process each protected video (one at a time).
        for p_shortcode in self.protected_shortcodes:
            self._log(f"Processing protected video for shortcode: {p_shortcode}")
            protected_video = get_instagram_reel(p_shortcode)
            if not protected_video:
                self._log(f"Failed to fetch protected video for shortcode: {p_shortcode}")
                self._store_error_in_supabase(p_shortcode)
                continue

            # Process watched videos in blocks.
            for block in self._chunked(self.watched_shortcodes, self.watched_block_size):
                # Fetch block of watched videos concurrently.
                watched_videos = self._fetch_videos_block(block)
                # Compare the protected video with each watched video in the block.
                for w_shortcode in block:
                    start_comparison = time.time()
                    result = {
                        "monitored": p_shortcode,
                        "watched": w_shortcode,
                        "job_id": self.job_id,
                    }
                    
                    watched_video = watched_videos.get(w_shortcode)
                    if not watched_video:
                        self._log(f"Failed to fetch watched video for shortcode: {w_shortcode}")
                        self._store_error_in_supabase(w_shortcode)
                        self._increment_progress()
                        continue

                    try:
                        similarity = self.model.compare_videos(protected_video, watched_video, self.frames_number)
                        result["similarity"] = similarity
                        
                        if self.metadata_enabled:
                            video1_metadata = self._extract_video_metadata(protected_video)
                            video2_metadata = self._extract_video_metadata(watched_video)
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
                        result["processed_in_secs"] = round(end_comparison - start_comparison, 2)
                        
                        self._store_result_in_supabase(result)
                        self.results.append(result)
                    except Exception as e:
                        self._log(f"Error comparing protected {p_shortcode} with watched {w_shortcode}: {e}")
                    finally:
                        self._increment_progress()
        
        end_time = time.time()
        self.time_to_response = round(end_time - start_time, 2)
        self._log(f"Job {self.job_id} completed in {self.time_to_response} seconds")
        self._update_ai_job({
            "state": "DONE",
            "finished_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            "finished_in": self.time_to_response,
        })

    @staticmethod
    def _chunked(seq, chunk_size):
        """Yield successive chunk-sized blocks from seq."""
        for i in range(0, len(seq), chunk_size):
            yield seq[i:i + chunk_size]

    def _fetch_videos_block(self, shortcodes: list) -> dict:
        """
        Fetch watched videos concurrently for a block of shortcodes.
        Returns a dictionary mapping each shortcode to its video content (or None if failed).
        """
        videos = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(shortcodes)) as executor:
            future_to_shortcode = {
                executor.submit(get_instagram_reel, shortcode): shortcode for shortcode in shortcodes
            }
            for future in concurrent.futures.as_completed(future_to_shortcode):
                shortcode = future_to_shortcode[future]
                try:
                    videos[shortcode] = future.result()
                except Exception as e:
                    self._log(f"Error fetching watched video {shortcode}: {e}")
                    videos[shortcode] = None
        return videos

    def _extract_video_metadata(self, video_content: bytes):
        """Extract video metadata: duration, total frames, and resolution."""
        if not video_content:
            return None, None, None
        try:
            temp_dir = "tmp"
            os.makedirs(temp_dir, exist_ok=True)
            video_file = os.path.join(temp_dir, f"temp_video_{int(time.time()*1000)}.mp4")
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
            self._log(f"Stored error in Supabase for shortcode {shortcode}: {response}")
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

    def _increment_progress(self):
        """Increment the count of processed comparisons and update progress."""
        self.permutations_processed += 1
