import os
import cv2
import time
from lib.scraping.instagram import get_instagram_reel, get_instagram_shortcode
from models.video.frames_window import VideoFramesWindowComparatorModel


class InstagramVideoFramesWindowAPI:
    """
    API Controller for VideoFramesComparator model.
    """
    def __init__(self, url1: str, url2: str, start_frame=0, end_frame=32, logs=False, metadata=True):
        """
        Initializes the InstagramVideoComparator class with Timesformer.
        Args:
            url1 (str): The URL or shortcode of the first Instagram video.
            url2 (str): The URL or shortcode of the second Instagram video.
            start_frame (int, optional): The start frame for video comparison. Defaults to 0.
            end_frame (int, optional): The end frame for video comparison. Defaults to 32.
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
        # Initialize model
        self.model = VideoFramesWindowComparatorModel(log_errors=logs)
        self.model_name = self.model.model_name
        self._log_model_initialization()
        # Perform video comparison
        self.prediction = self.model.compare_videos(self.video1, self.video2, start_frame, end_frame)
        self._log_prediction()
        end_time = time.time()
        self.time_to_response = end_time - start_time
        # Extract and store metadata only if metadata=True
        if metadata:
            self._extract_and_store_metadata(start_frame, end_frame)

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
            if self.video1:
                self._log(f"Fetched video1 content size: {len(self.video1) if self.video1 else 0} bytes")
            else:
                self._log(f"Failed to fetch video1 content for shortcode: {self.shortcode1}")

            if self.video2:
                self._log(f"Fetched video2 content size: {len(self.video2) if self.video2 else 0} bytes")
            else:
                self._log(f"Failed to fetch video2 content for shortcode: {self.shortcode2}")

    def _log_model_initialization(self):
        """
        Logs the model initialization status.
        """
        if self.logs:
            if self.model:
                self._log("Initialized VideoFramesComparatorModel model")
            else:
                self._log("Failed to initialize VideoFramesComparatorModel model")

    def _log_prediction(self):
        """
        Logs the prediction result.
        """
        if self.logs:
            if self.prediction:
                self._log(f"Got prediction: {self.prediction}")
            else:
                self._log("Failed to get prediction from model")

    def _extract_and_store_metadata(self, start_frame, end_frame):
        """
        Extracts and stores video metadata if metadata=True.
        """
        # Extract video metadata
        self.video1_size = len(self.video1) if self.video1 else None
        self.video2_size = len(self.video2) if self.video2 else None
        self.video1_duration, self.video1_frames, self.video1_resolution = self._extract_video_metadata(self.video1)
        self.video2_duration, self.video2_frames, self.video2_resolution = self._extract_video_metadata(self.video2)
        # Determine video quality
        self.video1_quality = self._get_video_quality(self.video1_resolution)
        self.video2_quality = self._get_video_quality(self.video2_resolution)
        # Store metadata
        self._store_metadata(start_frame, end_frame)

    def _store_metadata(self, start_frame, end_frame):
        """
        Stores additional metadata.
        """
        if not self.metadata_enabled:
            return
        self.metadata.update({
            "video1_size_in_bytes": self.video1_size,
            "video2_size_in_bytes": self.video2_size,
            "video1_size_in_mb": round(self.video1_size / (1024 * 1024), 2) if self.video1_size else None,
            "video2_size_in_mb": round(self.video2_size / (1024 * 1024), 2) if self.video2_size else None,
            "video1_resolution": self.video1_resolution,
            "video2_resolution": self.video2_resolution,
            "video1_quality": self.video1_quality,
            "video2_quality": self.video2_quality,
            "video1_duration_in_secs": round(self.video1_duration, 2),
            "video2_duration_in_secs": round(self.video2_duration, 2),
            "video1_frames": self.video1_frames,
            "video2_frames": self.video2_frames,
            "model": self.model_name,
            "variant": "frames_window",
            "_start_frame": int(start_frame),
            "_end_frame": int(end_frame),
            "prediction": round(self.prediction / 100, 4) if self.prediction else None,
            "time_to_response_seconds": round(self.time_to_response, 2)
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

    def _extract_video_metadata(self, video_content):
        """
        Extracts video duration (in seconds), total frame count, and resolution using OpenCV.
        Args:
            video_content (bytes): The video content as bytes.
        Returns:
            tuple: A tuple containing the duration (in seconds), total frame count, and resolution (width, height).
        """
        if not video_content:
            return None, None, None
        try:
            # Save video content to a temporary file
            video_file = "tmp/temp_video.mp4"
            with open(video_file, "wb") as f:
                f.write(video_content)
            # Open video file using OpenCV
            cap = cv2.VideoCapture(video_file)
            if not cap.isOpened():
                return None, None, None
            # Extract duration, frame count, and resolution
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
        Args:
            resolution (tuple): Video resolution as (width, height).
        Returns:
            str: The quality of the video (e.g., Full HD, HD, SD, Low).
        """
        if not resolution:
            return "Unknown"
        height, width = resolution
        if width >= 1920 and height >= 1080:
            return "Full HD"
        elif width >= 1280 and height >= 720:
            return "HD"
        elif width >= 854 and height >= 480:
            return "SD"
        else:
            return "Low"
