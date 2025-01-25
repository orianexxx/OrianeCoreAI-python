import os
import requests
import torch
import cv2
import numpy as np
from transformers import TimesformerModel, TimesformerProcessor
from sklearn.metrics.pairwise import cosine_similarity
from instaloader import Instaloader, Post


class InstagramVideoComparator:
    def __init__(self):
        """
        Initializes the InstagramVideoComparator class with Timesformer.
        """
        self.model = TimesformerModel.from_pretrained(
            "facebook/timesformer-base-finetuned-k400"
        )
        self.processor = TimesformerProcessor.from_pretrained(
            "facebook/timesformer-base-finetuned-k400"
        )
        self.loader = Instaloader()

    def get_video_content(self, shortcode):
        """
        Fetch the video content for a given Instagram shortcode.
        """
        try:
            post = Post.from_shortcode(self.loader.context, shortcode)
            if not post.is_video:
                return None
            video_url = post.video_url
            response = requests.get(video_url)
            return response.content if response.status_code == 200 else None
        except Exception:
            return None

    def extract_frames(self, video_content, num_frames=8):
        """
        Extract evenly spaced frames from the video.
        """
        try:
            video_file = "temp_video.mp4"
            with open(video_file, "wb") as f:
                f.write(video_content)
            cap = cv2.VideoCapture(video_file)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            frames = []
            for i in range(num_frames):
                cap.set(cv2.CAP_PROP_POS_FRAMES, i * total_frames // num_frames)
                ret, frame = cap.read()
                if not ret:
                    break
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                frames.append(frame)
            cap.release()
            os.remove(video_file)
            return frames
        except Exception:
            return None

    def get_video_embedding(self, video_content):
        """
        Generate a video embedding using Timesformer.
        """
        frames = self.extract_frames(video_content)
        if not frames or len(frames) < 8:
            return None
        inputs = self.processor(video=frames, return_tensors="pt", padding=True)
        with torch.no_grad():
            embeddings = self.model(**inputs).last_hidden_state
        return embeddings.mean(dim=1).squeeze(0).numpy()

    def compare_videos(self, url1, url2):
        """
        Compare two Instagram videos and calculate their similarity percentage.
        """
        shortcode1 = self.get_shortcode(url1)
        shortcode2 = self.get_shortcode(url2)
        video1 = self.get_video_content(shortcode1)
        video2 = self.get_video_content(shortcode2)
        if not video1 or not video2:
            return -1.0
        embedding1 = self.get_video_embedding(video1)
        embedding2 = self.get_video_embedding(video2)
        if embedding1 is None or embedding2 is None:
            return 0.0
        similarity = cosine_similarity([embedding1], [embedding2])[0][0]
        return round(similarity * 100, 2)

    def get_shortcode(self, url):
        """
        Extract the shortcode from an Instagram URL.
        """
        if "http" in url and "instagram.com" in url:
            parts = url.split("/")
            return parts[-2] if len(parts) >= 2 else None
        return url
