import os
import torch
import cv2
import numpy as np
from transformers import TimesformerModel, VideoMAEImageProcessor
from sklearn.metrics.pairwise import cosine_similarity

class VideoFramesSplittingComparatorModel:
    """
    Class for comparing Instagram videos using Timesformer with evenly spaced frame selection.
    """
    
    def __init__(self, model="facebook/timesformer-base-finetuned-k400", log_errors=True):
        """
        Initializes the VideoFramesSplittingComparatorModel with Timesformer.
        """
        self.model_name = model
        self.model = TimesformerModel.from_pretrained(model)
        self.processor = VideoMAEImageProcessor.from_pretrained(model)
        self.log_errors = log_errors
    
    def log(self, message):
        """Logs a message if logging is enabled."""
        if self.log_errors:
            print(f"[LOG] {message}")

    def extract_evenly_spaced_frames(self, video_content, num_frames):
        """
        Extracts `num_frames` evenly spaced frames from the video.
        """
        try:
            video_file = "tmp/temp_video.mp4"
            os.makedirs("tmp", exist_ok=True)
            with open(video_file, "wb") as f:
                f.write(video_content)
            
            cap = cv2.VideoCapture(video_file)
            if not cap.isOpened():
                self.log("Failed to open video.")
                os.remove(video_file)
                return None
            
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            self.log(f"Total frames in video: {total_frames}")
            
            if total_frames == 0 or num_frames <= 0:
                self.log("Video has no frames or invalid frame count requested.")
                cap.release()
                os.remove(video_file)
                return None
            
            # Determine evenly spaced frame indices
            frame_indices = np.linspace(0, total_frames - 1, num_frames, dtype=int)
            self.log(f"Selected frame indices: {frame_indices}")
            
            frames = []
            for frame_idx in frame_indices:
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
                ret, frame = cap.read()
                if not ret:
                    self.log(f"Failed to read frame at index {frame_idx}.")
                    continue
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                frames.append(frame)
            
            cap.release()
            os.remove(video_file)
            return frames if len(frames) > 0 else None
        except Exception as e:
            self.log(f"Error extracting frames: {e}")
            return None
    
    def get_video_embedding(self, video, num_frames=8):
        """
        Generate a video embedding using Timesformer.
        """
        frames = self.extract_evenly_spaced_frames(video, num_frames)
        if not frames or len(frames) < 8:
            self.log("Insufficient frames for embedding generation.")
            return None
        
        try:
            resized_frames = [cv2.resize(frame, (224, 224)) for frame in frames]
            inputs = self.processor(images=resized_frames, return_tensors="pt")
            with torch.no_grad():
                embeddings = self.model(**inputs).last_hidden_state
            return embeddings.mean(dim=1).squeeze(0).numpy()
        except Exception as e:
            self.log(f"Error generating video embedding: {e}")
            return None
    
    def compare_videos(self, video1, video2, num_frames=8):
        """
        Compare two Instagram videos and calculate their similarity percentage.
        """
        if not video1 or not video2:
            self.log("Invalid video inputs.")
            return None
        
        embedding1 = self.get_video_embedding(video1, num_frames)
        embedding2 = self.get_video_embedding(video2, num_frames)
        
        if embedding1 is None or embedding2 is None:
            self.log("Failed to generate embeddings for one or both videos.")
            return 0.0
        
        self.log(f"Embedding 1: {embedding1}")
        self.log(f"Embedding 2: {embedding2}")
        
        similarity = cosine_similarity([embedding1], [embedding2])[0][0]
        return round(float(similarity) * 100, 2)
