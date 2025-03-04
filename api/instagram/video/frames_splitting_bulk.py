import os
import cv2
import time
from lib.scraping.instagram import get_instagram_reel, get_instagram_shortcode
from models.video.frames_splitting import VideoFramesSplittingComparatorModel

class InstagramVideoFramesSplittingBulkAPI:
    """
    API Controller for bulk video frames comparison.
    
    This class fetches the video corresponding to shortcode1 only once and then,
    for each shortcode2 in the provided list, fetches its video and compares it with video1.
    The results (including optional metadata) are stored in the `results` attribute.
    """
    def __init__(self, url1: str, urls2: list, frames_number=8, logs=False, metadata=True):
        start_time = time.time()
        self.logs = logs
        self.metadata_enabled = metadata
        self.metadata = {"logs": []} if metadata else {}
        
        # Extract and validate shortcode for video1
        self.shortcode1 = get_instagram_shortcode(url1)
        if not self.shortcode1:
            self._log("Invalid shortcode for video1")
            raise ValueError("Invalid URL or shortcode for video 1")
        
        # Extract and validate shortcodes for video2 list
        self.shortcode2_list = [get_instagram_shortcode(url) for url in urls2]
        if not self.shortcode2_list or any(not s for s in self.shortcode2_list):
            self._log("One or more shortcodes for video2 are invalid")
            raise ValueError("Invalid URL or shortcode for one or more video 2")
        
        # Fetch video1 once
        self.video1 = get_instagram_reel(self.shortcode1)
        if not self.video1:
            self._log(f"Failed to fetch video for shortcode1: {self.shortcode1}")
            raise ValueError(f"Failed to fetch video for shortcode: {self.shortcode1}")
        self._log(f"Fetched video1 for shortcode: {self.shortcode1}")
        
        # Initialize the comparator model
        self.model = VideoFramesSplittingComparatorModel(log_errors=logs)
        self.model_name = self.model.model_name
        self._log("Initialized VideoFramesSplittingComparatorModel")
        
        # Process each video2
        self.results = []
        for s2 in self.shortcode2_list:
            result = {"shortcode2": s2}
            video2 = get_instagram_reel(s2)
            if not video2:
                self._log(f"Failed to fetch video for shortcode2: {s2}")
                result["similarity_percentage"] = None
                result["error"] = f"Failed to fetch video for shortcode: {s2}"
            else:
                similarity = self.model.compare_videos(self.video1, video2, frames_number)
                result["similarity_percentage"] = similarity
                if metadata:
                    video1_metadata = self._extract_video_metadata(self.video1)
                    video2_metadata = self._extract_video_metadata(video2)
                    result["metadata"] = {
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
                        "model": self.model_name,
                    }
            self.results.append(result)
        
        end_time = time.time()
        self.time_to_response = round(end_time - start_time, 2)
        self._log(f"Bulk processing completed in {self.time_to_response} seconds")
    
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
