import os
import cv2
import time
from lib.scraping.instagram import get_instagram_reel, get_instagram_shortcode
from models.video.frames_window import VideoFramesWindowComparatorModel

class InstagramVideoFramesWindowBulkAPI:
    """
    API Controller for the VideoFramesWindowComparator model in bulk mode.
    
    This class fetches the video corresponding to url1 once and then, for each URL in urls2,
    fetches the video and compares it with video1.
    """
    def __init__(self, url1: str, urls2: list, start_frame=0, end_frame=32, logs=False, metadata=True):
        start_time = time.time()
        self.logs = logs
        self.metadata_enabled = metadata
        self.metadata = {"logs": []} if metadata else {}
        
        # Extract and validate shortcodes for video1 and list of video2
        self.shortcode1 = get_instagram_shortcode(url1)
        if not self.shortcode1:
            if self.logs:
                self._log("Video 1: Invalid URL or shortcode")
            raise ValueError("Invalid URL or shortcode for video 1")
        
        self.shortcode2_list = [get_instagram_shortcode(u) for u in urls2]
        if not self.shortcode2_list or any(not s for s in self.shortcode2_list):
            if self.logs:
                self._log("One or more Video 2 URLs are invalid")
            raise ValueError("Invalid URL or shortcode for one or more video 2")
        
        # Fetch video1 once
        self.video1 = get_instagram_reel(self.shortcode1)
        if not self.video1:
            if self.logs:
                self._log(f"Failed to fetch video1 for shortcode: {self.shortcode1}")
            raise ValueError(f"Failed to fetch video for shortcode: {self.shortcode1}")
        if self.logs:
            self._log(f"Fetched video1 for shortcode: {self.shortcode1} (size: {len(self.video1)} bytes)")
        
        # Precompute metadata for video1 if enabled
        if metadata:
            self.video1_size = len(self.video1)
            self.video1_metadata = self._extract_video_metadata(self.video1)
            self.video1_quality = self._get_video_quality(self.video1_metadata[2])
        
        # Initialize the model
        self.model = VideoFramesWindowComparatorModel(log_errors=logs)
        self.model_name = self.model.model_name
        if self.logs:
            if self.model:
                self._log("Initialized VideoFramesWindowComparatorModel")
            else:
                self._log("Failed to initialize VideoFramesWindowComparatorModel")
        
        # Process each video2
        self.results = []
        for s2 in self.shortcode2_list:
            result = {"shortcode2": s2}
            video2 = get_instagram_reel(s2)
            if not video2:
                if self.logs:
                    self._log(f"Failed to fetch video2 for shortcode: {s2}")
                result["similarity_percentage"] = None
                result["error"] = f"Failed to fetch video for shortcode: {s2}"
            else:
                similarity = self.model.compare_videos(self.video1, video2, start_frame, end_frame)
                result["similarity_percentage"] = similarity
                if self.logs:
                    if similarity is not None:
                        self._log(f"Comparison for shortcode2 {s2}: {similarity}")
                    else:
                        self._log(f"Failed to get prediction for shortcode2: {s2}")
                if metadata:
                    video2_size = len(video2)
                    video2_metadata = self._extract_video_metadata(video2)
                    video2_quality = self._get_video_quality(video2_metadata[2])
                    result["metadata"] = {
                        "video1": {
                            "size_in_bytes": self.video1_size,
                            "resolution": self.video1_metadata[2],
                            "quality": self.video1_quality,
                            "duration": self.video1_metadata[0],
                            "frames": self.video1_metadata[1]
                        },
                        "video2": {
                            "size_in_bytes": video2_size,
                            "resolution": video2_metadata[2],
                            "quality": video2_quality,
                            "duration": video2_metadata[0],
                            "frames": video2_metadata[1]
                        },
                        "model": self.model_name,
                        "variant": "frames_window",
                        "_start_frame": int(start_frame),
                        "_end_frame": int(end_frame),
                        "prediction": round(similarity / 100, 4) if similarity is not None else None,
                    }
            self.results.append(result)
        
        end_time = time.time()
        self.time_to_response = round(end_time - start_time, 2)
        if self.logs:
            self._log(f"Bulk processing completed in {self.time_to_response} seconds")
    
    def _log(self, message):
        if self.logs:
            if self.metadata_enabled:
                self.metadata.setdefault("logs", []).append(message)
            else:
                print(f"[LOG] {message}")
    
    def _extract_video_metadata(self, video_content):
        """
        Extracts video duration (in seconds), total frame count, and resolution using OpenCV.
        Returns a tuple: (duration, total_frames, (width, height))
        """
        if not video_content:
            return None, None, None
        try:
            video_file = "tmp/temp_video.mp4"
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
    
    def _get_video_quality(self, resolution):
        """
        Determines video quality based on resolution.
        Expects resolution as (width, height).
        """
        if not resolution:
            return "Unknown"
        width, height = resolution
        if width >= 1920 and height >= 1080:
            return "Full HD"
        elif width >= 1280 and height >= 720:
            return "HD"
        elif width >= 854 and height >= 480:
            return "SD"
        else:
            return "Low"
