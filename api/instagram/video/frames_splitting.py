import os
import time
import cv2
from lib.scraping.instagram2 import get_instagram_reel, get_instagram_shortcode
from models.video.frames_splitting import VideoFramesSplittingComparatorModel


class InstagramVideoFramesSplittingAPI:
    """
    API Controller for VideoFramesComparator model.
    """
    def __init__(self, url1: str, url2: str, frames_number=8, logs=False, metadata=True):
        """
        Initializes the InstagramVideoComparator class with Timesformer.
        Args:
            url1 (str): The URL or shortcode of the first Instagram video.
            url2 (str): The URL or shortcode of the second Instagram video.
            frames_number (int, optional): Number of frames to extract. Defaults to 8.
            logs (bool, optional): Whether to log metadata. Defaults to False.
            metadata (bool, optional): Whether to store logs/metadata. Defaults to True.
        """
        start_time = time.time()
        self.metadata = {"logs": []} if metadata else {}
        self.logs = logs
        self.metadata_enabled = metadata
        # Extract shortcodes
        self.shortcode1 = get_instagram_shortcode(url1)
        self.shortcode2 = get_instagram_shortcode(url2)
        # Validate shortcodes
        self._validate_shortcodes()
        # Fetch video content
        self.video1 = get_instagram_reel(self.shortcode1)
        self.video2 = get_instagram_reel(self.shortcode2)
        # Log video fetch status
        self._log_video_fetch()
        
        # Extract metadata
        self.video1_duration, self.video1_frames, self.video1_resolution = self._extract_video_metadata(self.video1)
        self.video2_duration, self.video2_frames, self.video2_resolution = self._extract_video_metadata(self.video2)
        
        # Compute frame indices
        self.frames_indices1 = self._compute_frame_indices(self.video1_duration, self.video1_frames, frames_number)
        self.frames_indices2 = self._compute_frame_indices(self.video2_duration, self.video2_frames, frames_number)
        
        # Initialize model
        self.model = VideoFramesSplittingComparatorModel(log_errors=logs)
        self.model_name = self.model.model_name
        self._log_model_initialization()
        
        # Perform video comparison
        self.prediction = self.model.compare_videos(self.video1, self.video2, frames_number)
        self._log_prediction()
        
        end_time = time.time()
        self.time_to_response = end_time - start_time
        
        # Extract and store metadata only if metadata=True
        if metadata:
            self._store_metadata(frames_number)

    def _log_model_initialization(self):
        """
        Logs the model initialization status.
        """
        if self.logs:
            if self.model:
                self._log("Initialized VideoFramesSplitting model")
            else:
                self._log("Failed to initialize VideoFramesSplitting model")

    def _log_prediction(self):
        """
        Logs the prediction result.
        """
        if self.logs:
            if self.prediction:
                self._log(f"Got prediction: {self.prediction}")
            else:
                self._log("Failed to get prediction from model")


    def _compute_frame_indices(self, duration, total_frames, frames_number):
        """
        Computes evenly spaced frame indices based on video duration and frame count.
        """
        if not duration or not total_frames or frames_number <= 0:
            return []
        step = total_frames / frames_number
        return [int(i * step) for i in range(frames_number)]

    def _validate_shortcodes(self):
        """
        Validates the extracted shortcodes.
        """
        if not self.shortcode1:
            if self.logs:
                self._log("Video 1: Invalid URL or shortcode")
            raise ValueError("Invalid URL or shortcode for video 1")
        if not self.shortcode2:
            if self.logs:
                self._log("Video 2: Invalid URL or shortcode")
            raise ValueError("Invalid URL or shortcode for video 2")

    def _log_video_fetch(self):
        """
        Logs the video fetch status.
        """
        if self.logs:
            self._log(f"Fetched video1: {len(self.video1) if self.video1 else 0} bytes")
            self._log(f"Fetched video2: {len(self.video2) if self.video2 else 0} bytes")

    def _extract_video_metadata(self, video_content):
        """
        Extracts video duration, frame count, and resolution.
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
            resolution = (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
            cap.release()
            os.remove(video_file)
            return duration, total_frames, resolution
        except Exception as e:
            self._log(f"Error extracting video metadata: {e}")
            return None, None, None

    def _store_metadata(self, frames_number):
        """
        Stores additional metadata.
        """
        if not self.metadata_enabled:
            return
        self.metadata.update({
            "video1_duration": round(self.video1_duration, 2),
            "video2_duration": round(self.video2_duration, 2),
            "video1_frames": self.video1_frames,
            "video2_frames": self.video2_frames,
            "frames_indices_video1": self.frames_indices1,
            "frames_indices_video2": self.frames_indices2,
            "frames_number": frames_number,
            "model": self.model_name,
            "time_to_response_seconds": round(self.time_to_response, 2),
            "prediction": round(self.prediction / 100, 4) if self.prediction else None
        })

    def _log(self, message):
        """
        Logs a message if logging is enabled.
        """
        if self.logs:
            if self.metadata_enabled:
                self.metadata["logs"].append(message)
            else:
                print(f"[LOG] {message}")
