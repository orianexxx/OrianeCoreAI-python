
import os
import cv2
from lib.scraping.instagram import get_instagram_reel, get_instagram_shortcode
from models.video_frames_comparator import VideoFramesComparatorModel


class InstagramReelComparatorAPI:
    """
    API Controller for InstagramReelComparator Model.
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
        self.metadata = {"logs": []} if metadata else {}

        # Extract shortcodes
        self.shortcode1 = get_instagram_shortcode(url1)
        self.shortcode2 = get_instagram_shortcode(url2)

        # Validate shortcodes
        self._validate_shortcodes(logs)

        # Fetch video content
        self.video1 = get_instagram_reel(self.shortcode1)
        self.video2 = get_instagram_reel(self.shortcode2)

        # Extract video metadata
        self.video1_size = len(self.video1) if self.video1 else None
        self.video2_size = len(self.video2) if self.video2 else None
        self.video1_duration, self.video1_frames = self._extract_video_metadata(self.video1)
        self.video2_duration, self.video2_frames = self._extract_video_metadata(self.video2)

        self._log_video_fetch(logs)

        # Initialize model
        self.model = VideoFramesComparatorModel()
        self._log_model_initialization(logs)

        # Perform video comparison
        self.prediction = self.model.compare_videos(self.video1, self.video2, start_frame, end_frame)
        self._log_prediction(logs)

        # Store additional metadata
        if metadata:
            self._store_metadata(start_frame, end_frame)

    def _validate_shortcodes(self, logs):
        """
        Validates the extracted shortcodes.
        """
        if not self.shortcode1:
            if logs:
                self.metadata["logs"].append("Video 1: Invalid URL or shortcode")
            raise ValueError("Invalid URL or shortcode for video 1")

        if not self.shortcode2:
            if logs:
                self.metadata["logs"].append("Video 2: Invalid URL or shortcode")
            raise ValueError("Invalid URL or shortcode for video 2")

    def _log_video_fetch(self, logs):
        """
        Logs the video fetch status.
        """
        if logs:
            if self.video1:
                self.metadata["logs"].append(f"Fetched video1 content size: {self.video1_size} bytes")
            else:
                self.metadata["logs"].append(f"Failed to fetch video1 content for shortcode: {self.shortcode1}")

            if self.video2:
                self.metadata["logs"].append(f"Fetched video2 content size: {self.video2_size} bytes")
            else:
                self.metadata["logs"].append(f"Failed to fetch video2 content for shortcode: {self.shortcode2}")

    def _log_model_initialization(self, logs):
        """
        Logs the model initialization status.
        """
        if logs:
            if self.model:
                self.metadata["logs"].append("Initialized VideoFramesComparatorModel model")
            else:
                self.metadata["logs"].append("Failed to initialize VideoFramesComparatorModel model")

    def _log_prediction(self, logs):
        """
        Logs the prediction result.
        """
        if logs:
            if self.prediction:
                self.metadata["logs"].append(f"Got prediction: {self.prediction}")
            else:
                self.metadata["logs"].append("Failed to get prediction from model")

    def _store_metadata(self, start_frame, end_frame):
        """
        Stores additional metadata.
        """
        self.metadata.update({
            "video1_size_in_bytes": self.video1_size,
            "video2_size_in_bytes": self.video2_size,
            "video1_size_in_mb": round(self.video1_size / (1024 * 1024), 2) if self.video1_size else None,
            "video2_size_in_mb": round(self.video2_size / (1024 * 1024), 2) if self.video2_size else None,
            "video1_duration_in_secs":round(self.video1_duration, 2),
            "video2_duration_in_secs": round(self.video2_duration, 2),
            "video1_frames": self.video1_frames,
            "video2_frames": self.video2_frames,
            "_start_frame": int(start_frame),
            "_end_frame": int(end_frame),
            "prediction": round(self.prediction / 100, 2) if self.prediction else None
        })

    def _extract_video_metadata(self, video_content):
        """
        Extracts video duration (in seconds) and total frame count using OpenCV.
        Args:
            video_content (bytes): The video content as bytes.
        Returns:
            tuple: A tuple containing the duration (in seconds) and total frame count.
        """
        if not video_content:
            return None, None

        try:
            # Save video content to a temporary file
            video_file = "temp_video.mp4"
            with open(video_file, "wb") as f:
                f.write(video_content)

            # Open video file using OpenCV
            cap = cv2.VideoCapture(video_file)
            if not cap.isOpened():
                return None, None

            # Extract duration and frame count
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = total_frames / fps if fps > 0 else None

            cap.release()
            os.remove(video_file)
            return duration, total_frames
        except Exception as e:
            if "logs" in self.metadata:
                self.metadata["logs"].append(f"Error extracting video metadata: {e}")
            return None, None
