import os
import time
import cv2
from lib.scraping.instagram2 import get_instagram_reel, get_instagram_shortcode


class InstagramVideoAnalyzerAPI:
    """
    API Controller for analyzing Instagram reels.
    """

    def __init__(self, urls_or_shortcodes, metadata=True, logs=False):
        """
        Initializes the InstagramVideoAnalyzerAPI.

        Args:
            urls_or_shortcodes (list): List of Instagram reel URLs or shortcodes.
            metadata (bool, optional): Whether to fetch and return video metadata. Defaults to True.
            logs (bool, optional): Whether to enable logging. Defaults to False.
        """
        start_time = time.time()
        self.metadata_enabled = metadata
        self.logs = logs
        self.results = []
        self.metadata = [] if metadata else None

        # Clean input: Extract unique shortcodes
        unique_shortcodes = self._get_unique_shortcodes(urls_or_shortcodes)

        # Process each video
        for shortcode in unique_shortcodes:
            video_content = get_instagram_reel(shortcode)

            if video_content:
                result_entry = {"shortcode": shortcode, "fetched": True}

                if metadata:
                    video_metadata = self._extract_video_metadata(video_content)
                    if video_metadata:
                        result_entry["metadata"] = video_metadata
                        self.metadata.append(video_metadata)

                self.results.append(result_entry)
            else:
                self._log(f"Failed to fetch video for shortcode: {shortcode}")
                self.results.append({"shortcode": shortcode, "fetched": False})

        self.time_to_response = round(time.time() - start_time, 2)

        if metadata:
            self.metadata.append({"time_to_response_seconds": self.time_to_response})

    def _get_unique_shortcodes(self, urls_or_shortcodes):
        """
        Extracts unique shortcodes from a list of URLs or shortcodes.

        Args:
            urls_or_shortcodes (list): List of Instagram URLs or shortcodes.

        Returns:
            set: A set of unique shortcodes.
        """
        shortcodes = set()

        for item in urls_or_shortcodes:
            shortcode = get_instagram_shortcode(item)
            if shortcode:
                shortcodes.add(shortcode)
            else:
                self._log(f"Invalid URL or shortcode ignored: {item}")

        return shortcodes

    def _extract_video_metadata(self, video_content):
        """
        Extracts video duration, frame count, and resolution.

        Args:
            video_content (bytes): The downloaded video content.

        Returns:
            dict: Video metadata including duration, total frames, and resolution.
        """
        try:
            video_file = "tmp/temp_video.mp4"
            with open(video_file, "wb") as f:
                f.write(video_content)

            cap = cv2.VideoCapture(video_file)
            if not cap.isOpened():
                return None

            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = total_frames / fps if fps > 0 else None
            resolution = (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
            cap.release()
            os.remove(video_file)

            return {
                "duration": round(duration, 2) if duration else None,
                "frames": total_frames,
                "resolution": resolution
            }
        except Exception as e:
            self._log(f"Error extracting video metadata: {e}")
            return None

    def _log(self, message):
        """
        Logs a message if logging is enabled.
        """
        if self.logs:
            print(f"[LOG] {message}")
