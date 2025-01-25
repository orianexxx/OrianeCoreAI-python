import os
import requests
import torch
import cv2
from instaloader import Instaloader, Post


def get_instagram_loader():
    """
    Create an Instaloader instance.
    Returns:
        Instaloader: An Instaloader instance.
    """
    return Instaloader()


def get_video_content(loader, shortcode):
    """
    Fetch the video content for a given Instagram shortcode.
    Args:
        shortcode (str): The Instagram post shortcode.
    Returns:
        bytes: The video content if successful, otherwise None.
    """
    try:
        post = Post.from_shortcode(loader.context, shortcode)
        if not post.is_video:
            return None
        video_url = post.video_url
        if not video_url:
            return None
        response = requests.get(video_url)
        if response.status_code == 200:
            return response.content
        return None
    except Exception as e:
        print("Error", e)
        return None


def extract_frames(video_content, num_frames=5):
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
        print("Error", e)
        return None


def get_video_embedding(model, video_content):
    """
    Generate an embedding for a video using the CLIP model.
    Args:
        video_content (bytes): The video content as bytes.
    Returns:
        np.ndarray: The video embedding if successful, otherwise None.
    """
    frames = extract_frames(video_content)
    if not frames:
        return None
    inputs = self.processor(images=frames, return_tensors="pt", padding=True)
    with torch.no_grad():
        embeddings = self.model.get_image_features(**inputs)
    return embeddings.mean(dim=0).numpy()
