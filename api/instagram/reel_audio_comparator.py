import os
import cv2
import time
import librosa
from lib.scraping.instagram import get_instagram_reel, get_instagram_shortcode
from models.audio.audio_frames_comparator import AudioFramesComparatorModel


class InstagramReelAudioComparatorAPI:
    """
    API Controller for AudioFramesComparator model.
    """
    def __init__(
        self, url1: str, url2: str, start_frame=0, end_frame=32, 
        logs=False, metadata=True, sample_rate_hz=16000
    ):
        """
        Initializes the InstagramReelAudioComparatorAPI class.
        """
        start_time = time.time()
        self.sample_rate_frequency = sample_rate_hz
        self.start_frame = start_frame
        self.end_frame = end_frame
        self.metadata = {"logs": []} if metadata else {}
        self.logs = logs
        self.metadata_enabled = metadata
        # Extract shortcodes
        self.shortcode1 = get_instagram_shortcode(url1)
        self.shortcode2 = get_instagram_shortcode(url2)
        self._validate_shortcodes()
        # Fetch video content
        self.video1 = get_instagram_reel(self.shortcode1)
        self.video2 = get_instagram_reel(self.shortcode2)
        self._log_video_fetch()
        # Extract FPS from videos
        self.fps1 = self._extract_fps(self.video1)
        self.fps2 = self._extract_fps(self.video2)
        if self.fps1 is None or self.fps2 is None:
            raise ValueError("Failed to extract FPS from one or both videos.")
        # Calculate time segments
        self.start_time1 = round(self.start_frame / self.fps1, 2)
        self.end_time1 = round(self.end_frame / self.fps1, 2)
        self.start_time2 = round(self.start_frame / self.fps2, 2)
        self.end_time2 = round(self.end_frame / self.fps2, 2)
        # Initialize model
        self.model = AudioFramesComparatorModel(log_errors=logs)
        self.model_name = self.model.model_name
        self._log_model_initialization()
        # Extract audio with full duration tracking
        self.audio1, self.full_audio1_duration = self._extract_audio_from_video(
            self.video1, self.start_time1, self.end_time1
        )
        self.audio2, self.full_audio2_duration = self._extract_audio_from_video(
            self.video2, self.start_time2, self.end_time2
        )
        # Calculate prediction
        raw_prediction = self.model.compare_audios(self.audio1, self.audio2)
        self.prediction = round(float(raw_prediction), 2) if raw_prediction else None
        self._log_prediction()
        end_time = time.time()
        self.time_to_response = end_time - start_time
        if metadata:
            self._extract_and_store_metadata()

    def _extract_audio_from_video(self, video_content, start_time, end_time):
        """
        Extracts audio segment and returns it with full duration.
        Returns: (audio_segment, full_duration)
        """
        if not video_content:
            self._log("Video content is empty.")
            return None, None
        try:
            # Save to temporary file
            video_file = "tmp/temp_video.mp4"
            with open(video_file, "wb") as f:
                f.write(video_content)
            # Load full audio
            audio, sr = librosa.load(video_file, sr=self.sample_rate_frequency)
            os.remove(video_file)
            # Get full duration before extraction
            full_duration = round(librosa.get_duration(y=audio, sr=sr), 2)
            self._log(f"Full audio duration: {full_duration} seconds")
            # Extract segment
            start_sample = int(start_time * sr)
            end_sample = int(end_time * sr)
            audio_segment = audio[start_sample:end_sample]
            if audio_segment.size == 0:
                self._log("Empty audio segment extracted.")
                return None, full_duration
            return audio_segment, full_duration
        except Exception as e:
            self._log(f"Audio extraction error: {e}")
            return None, None

    def _extract_and_store_metadata(self):
        """Store metadata using full durations"""
        self.metadata.update({
            "_start_frame": self.start_frame,
            "_end_frame": self.end_frame,
            "start_time": self.start_time1,
            "end_time": self.end_time1,
            "full_audio1_duration": self.full_audio1_duration,
            "full_audio2_duration": self.full_audio2_duration,
            "model": self.model_name,
            "prediction": round(self.prediction / 100, 4) if self.prediction else None,
            "time_to_response_seconds": round(self.time_to_response, 2)
        })

    def _extract_fps(self, video_content):
        """
        Extracts the frame rate (FPS) from the video content.
        Args:
            video_content (bytes): The video content as bytes.
        Returns:
            float: The frame rate (FPS) of the video, or None if extraction fails.
        """
        try:
            # Save video content to a temporary file
            video_file = "tmp/temp_video.mp4"
            with open(video_file, "wb") as f:
                f.write(video_content)
            # Open the video file using OpenCV
            cap = cv2.VideoCapture(video_file)
            if not cap.isOpened():
                return None
            # Get the FPS
            fps = cap.get(cv2.CAP_PROP_FPS)
            cap.release()
            # Delete the temporary file
            os.remove(video_file)
            return fps
        except Exception as e:
            self._log(f"Error extracting FPS: {e}")
            return None
    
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
                self._log("Initialized AudioFramesComparatorModel model")
            else:
                self._log("Failed to initialize AudioFramesComparatorModel model")

    def _log_prediction(self):
        """
        Logs the prediction result.
        """
        if self.logs:
            if self.prediction:
                self._log(f"Got prediction: {self.prediction}")
            else:
                self._log("Failed to get prediction from model")

    
    def _store_metadata(self, start_time, end_time):
        """
        Stores additional metadata.
        """
        if not self.metadata_enabled:
            return
        self.metadata.update({
            "_start_frame": self.start_frame,
            "_end_frame": self.end_frame,
            "start_time": float(start_time),
            "end_time": float(end_time),
            "audio1_duration_in_secs": round(self.audio1_duration, 2) if self.audio1_duration else None,
            "audio2_duration_in_secs": round(self.audio2_duration, 2) if self.audio2_duration else None,
            "model": self.model_name,
            "prediction": round(self.prediction / 100, 4) if self.prediction else None
        })
    
    def _log(self, message):
        """
        Logs a message if logging is enabled.
        """
        if self.logs:
            # Always print the log to the console
            print(f"[LOG] {message}")
            if self.metadata_enabled:
                self.metadata["logs"].append(message)
