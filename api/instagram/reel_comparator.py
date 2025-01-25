from lib.scraping.instagram import get_instagram_reel, get_instagram_shortcode
from models.video_frames_comparator import VideoFramesComparatorModel


class InstagramReelComparator:
    """
    API Endpont for InstagramReelComparator.
    """
    def __init__(self, url1: str, url2: str, start_frame=0, end_frame=32, logs=False):
        """
        Initializes the InstagramVideoComparator class with Timesformer.
        Args:
            url1 (str): The URL or shortcode of the first Instagram video.
            url2 (str): The URL or shortcode of the second Instagram video.
            start_frame (int, optional): The start frame for video comparison. Defaults to 0.
            end_frame (int, optional): The end frame for video comparison. Defaults to 32.
        """
        self.shortcode1 = get_instagram_shortcode(url1)
        self.shortcode2 = get_instagram_shortcode(url2)
        if logs:
            if not self.shortcode1:
                print(f"Video 1: {self.shortcode1} wrong url")
                return
            if not self.shortcode2:
                print(f"Video 2: {self.shortcode2} wrong url")
                return
        self.video1 = get_instagram_reel(self.shortcode1)
        self.video2 = get_instagram_reel(self.shortcode2)
        if logs:
            if not self.video1:
                print(f"Video 1: {self.shortcode1} failed to fetch video content")
                return
            print(f"Fetched video1 content correctly for {self.shortcode1}")
            if not self.video2:
                print(f"Video 2: {self.shortcode2} failed to fetch video content")
                return
            print(f"Fetched video2 content correctly for {self.shortcode2}")
        self.model = VideoFramesComparatorModel()
        if logs:
            if not self.model:
                print("Failed to initialize VideoFramesComparatorModel model")
                return
            print("Initialized VideoFramesComparatorModel model")
        self.prediction = self.model.compare_videos(
            self.video1, self.video2, start_frame, end_frame
        )
        if logs:
            if not self.prediction:
                print("Failed to get prediction from VideoFramesComparatorModel model")
                return
            print(f"Got prediction {self.prediction}")
