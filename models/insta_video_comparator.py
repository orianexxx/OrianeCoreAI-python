import os
import requests
import torch
import cv2
import numpy as np
from transformers import CLIPModel, CLIPProcessor
from sklearn.metrics.pairwise import cosine_similarity
from instaloader import Instaloader, Post


class InstagramVideoComparator:
    def __init__(self):
        """
        Initializes the InstagramVideoComparator class.
        Loads the CLIP model, processor, and Instaloader instance.
        """
        self.model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32")
        self.processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
        self.loader = Instaloader()

    def get_video_content(self, shortcode):
        """
        Fetch the video content for a given Instagram shortcode.
        Args:
          shortcode (str): The Instagram post shortcode.
        Returns:
          bytes: The video content if successful, otherwise None.
        """
        try:
            post = Post.from_shortcode(self.loader.context, shortcode)
            if not post.is_video:
                return None
            video_url = post.video_url
            if not video_url:
                return None
            response = requests.get(video_url)
            if response.status_code == 200:
                return response.content
            else:
                return None
        except Exception as e:
            return None

    def extract_frames(self, video_content, num_frames=5):
        """
        Extract frames from a video.
        Args:
          video_content (bytes): The video content as bytes.
          num_frames (int): Number of frames to extract. Default is 5.
        Returns:
          list: A list of frames (as numpy arrays) if successful, otherwise None.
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
                frame = cv2.resize(frame, (224, 224))
                frames.append(frame)
            cap.release()
            os.remove(video_file)
            return frames
        except Exception as e:
            return None

    def get_video_embedding(self, video_content):
        """
        Generate an embedding for a video using the CLIP model.
        Args:
          video_content (bytes): The video content as bytes.
        Returns:
          np.ndarray: The video embedding if successful, otherwise None.
        """
        frames = self.extract_frames(video_content)
        if not frames:
            return None
        inputs = self.processor(images=frames, return_tensors="pt", padding=True)
        with torch.no_grad():
            embeddings = self.model.get_image_features(**inputs)
        return embeddings.mean(dim=0).numpy()

    def compare_videos(self, url1, url2):
        """
        Compare two Instagram videos and calculate their similarity percentage.
        Args:
          url1 (str): The URL of the first Instagram video.
          url2 (str): The URL of the second Instagram video.
        Returns:
          float: The similarity percentage between the two videos (0.0 to 100.0).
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
        similarity_percentage = round(float(similarity * 100), 2)
        return similarity_percentage

    def get_shortcode(self, url):
        """
        Fetch the shortcode from an Instagram URL.
        Args:
          url (str): The Instagram URL or shortcode.
        Returns:
          str: The shortcode extracted from the URL or shortcode directly.
        """
        if "http" in url:
            if "instagram.com" not in url or "reel" not in url:
                return None
            parts = url.split("/")
            if len(parts) >= 2:
                return parts[-2]
            else:
                return None
        else:
            return url
