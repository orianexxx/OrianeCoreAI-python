import os
import cv2
import time
import asyncio
import tempfile
import logging
from lib.scraping.instagram import get_instagram_reel, get_instagram_shortcode
from models.video.frames_splitting import VideoFramesSplittingComparatorModel
from auth.supabase import init_supabase

# Configure logging
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

class InstagramVideoFramesSplittingAsyncAPI:
    """
    Async API Controller for video frames comparison between Instagram reels.
    
    This class processes videos in blocks to avoid loading all videos in memory at once.
    It fetches blocks of videos concurrently from two sets of URLs, compares them using a
    frames-splitting comparator model, and stores the results (with optional metadata) in
    the Supabase `ai_results` table. Errors are logged and stored in the `ai_errors` table.
    """

    def __init__(self, job_id: str, urls1: list, urls2: list, frames_number: int = 8, 
                 block_size: int = 50, logs: bool = False, metadata: bool = False):
        self.job_id = job_id
        self.urls1 = urls1
        self.urls2 = urls2
        self.frames_number = frames_number
        self.block_size = block_size
        self.logs = logs
        self.metadata_enabled = metadata
        self.metadata = {"logs": []} if metadata else {}
        self.supabase = init_supabase()
        self.model = VideoFramesSplittingComparatorModel(log_errors=logs)
        self.model_name = self.model.model_name
        self.results = []
        self.permutations_processed = 0
        self.time_to_response = None

        # Parse shortcodes from the provided URLs.
        self.shortcode1_list = [get_instagram_shortcode(url) for url in urls1]
        self.shortcode2_list = [get_instagram_shortcode(url) for url in urls2]

        if not self.shortcode1_list or any(not s for s in self.shortcode1_list):
            self._log("Invalid URL or shortcode for one or more video 1")
            raise ValueError("Invalid URL or shortcode for one or more video 1")

        if not self.shortcode2_list or any(not s for s in self.shortcode2_list):
            self._log("Invalid URL or shortcode for one or more video 2")
            raise ValueError("Invalid URL or shortcode for one or more video 2")

        self.total_permutations = len(self.shortcode1_list) * len(self.shortcode2_list)
        self._update_ai_job({"permutations_processed": self.permutations_processed})

    def _chunks(self, data: list, block_size: int):
        """Yield successive chunks from data of size block_size."""
        for i in range(0, len(data), block_size):
            yield data[i: i + block_size]

    async def run(self) -> None:
        """
        Main entry point to run the entire job. Videos are fetched and comparisons are executed block by block.
        """
        start_time = time.time()
        # Process shortcodes in blocks
        for shortcode1_block in self._chunks(self.shortcode1_list, self.block_size):
            videos1 = await self._fetch_videos(shortcode1_block, video_type="video1")
            for shortcode2_block in self._chunks(self.shortcode2_list, self.block_size):
                videos2 = await self._fetch_videos(shortcode2_block, video_type="video2")
                compare_tasks = []
                for s1, video1 in videos1.items():
                    for s2, video2 in videos2.items():
                        compare_tasks.append(self._compare_and_store(s1, video1, s2, video2))
                await asyncio.gather(*compare_tasks)
                # Optionally free block memory
                del videos2
            del videos1

        self.time_to_response = round(time.time() - start_time, 2)
        self._log(f"Job {self.job_id} processing completed in {self.time_to_response} seconds")
        self._update_ai_job({
            "state": "DONE",
            "finished_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            "finished_in": self.time_to_response,
        })

    async def _fetch_videos(self, shortcodes: list, video_type: str) -> dict:
        """
        Fetch videos concurrently for a block of shortcodes.
        """
        videos = {}
        loop = asyncio.get_event_loop()
        tasks = []
        for shortcode in shortcodes:
            tasks.append(loop.run_in_executor(None, get_instagram_reel, shortcode))
        results = await asyncio.gather(*tasks)
        for shortcode, video in zip(shortcodes, results):
            if not video:
                self._log(f"Failed to fetch {video_type} for shortcode: {shortcode}")
                self._store_error_in_supabase(shortcode)
            else:
                video_size = len(video) if hasattr(video, "__len__") else "unknown"
                self._log(f"Fetched {video_type} for shortcode: {shortcode} (size: {video_size} bytes)")
                videos[shortcode] = video
        self._log(f"Total {video_type} fetched: {len(videos)} out of {len(shortcodes)}")
        return videos

    async def _compare_and_store(self, s1: str, video1: bytes, s2: str, video2: bytes) -> None:
        """
        Compare a pair of videos and store the result in Supabase.
        """
        try:
            start_comparison = time.time()
            if not video2:
                self._log(f"Video for shortcode2: {s2} not available, skipping comparison")
                return

            loop = asyncio.get_event_loop()
            # Offload the CPU-bound comparison to a thread pool using the default executor
            similarity = await loop.run_in_executor(None, self.model.compare_videos, video1, video2, self.frames_number)
            result = {
                "monitored": s1,
                "watched": s2,
                "job_id": self.job_id,
                "similarity": similarity,
            }
            if self.metadata_enabled:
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

            await self._store_result_in_supabase(result)
            self.results.append(result)
        except Exception as e:
            self._log(f"Error comparing videos: {e}")

    def _extract_video_metadata(self, video_content: bytes):
        """
        Extract metadata such as duration, frame count, and resolution from a video.
        """
        if not video_content:
            return None, None, None
        try:
            with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp_file:
                tmp_file.write(video_content)
                video_file = tmp_file.name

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

    async def _store_result_in_supabase(self, result: dict) -> None:
        """
        Insert the comparison result into the Supabase ai_results table.
        """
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

            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, lambda: self.supabase.table("ai_results").insert(data).execute())
            self._log(f"Stored result in Supabase: {data}")
            self.permutations_processed += 1
            self._update_ai_job({"permutations_processed": self.permutations_processed})
        except Exception as e:
            self._log(f"Error storing result in Supabase: {e}")

    def _store_error_in_supabase(self, shortcode: str) -> None:
        """
        Store an error for a video that could not be fetched.
        """
        try:
            data = {
                "job_id": self.job_id,
                "video_code": shortcode
            }
            self.supabase.table("ai_errors").insert(data).execute()
            self._log(f"Stored error in Supabase for shortcode: {shortcode}")
            self.permutations_processed += 1
            self._update_ai_job({"permutations_processed": self.permutations_processed})
        except Exception as e:
            self._log(f"Error storing error in Supabase: {e}")

    def _update_ai_job(self, updates: dict) -> None:
        """
        Update the ai_jobs table with job progress.
        """
        try:
            self.supabase.table("ai_jobs").update(updates).eq("id", self.job_id).execute()
            self._log(f"Updated ai_jobs: {updates}")
        except Exception as e:
            self._log(f"Error updating ai_jobs: {e}")

    def _log(self, message: str) -> None:
        """
        Log a message using either the logging module or by appending it to metadata.
        """
        if self.logs:
            if self.metadata_enabled:
                self.metadata.setdefault("logs", []).append(message)
            else:
                logger.info(message)
