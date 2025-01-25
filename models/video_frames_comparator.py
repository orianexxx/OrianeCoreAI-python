import os
import torch
import cv2
from transformers import TimesformerModel, VideoMAEImageProcessor
from sklearn.metrics.pairwise import cosine_similarity

class VideoFramesComparatorModel:
    """
    Class for comparing Instagram videos using Timesformer.
    """

    def __init__(
        self, model="facebook/timesformer-base-finetuned-k400", log_errors=True
    ):
        """
        Initializes the InstagramVideoComparator class with Timesformer.
        """
        self.model = TimesformerModel.from_pretrained(model)
        self.processor = VideoMAEImageProcessor.from_pretrained(model)  # Use VideoMAEImageProcessor
        self.log_errors = log_errors

    def log(self, message):
        """Logs a message if logging is enabled."""
        if self.log_errors:
            print(f"[LOG] {message}")

    def extract_frames(self, video_content, start_frame, end_frame):
        """
        Extract frames from the specified range (start_frame to end_frame).
        """
        try:
            # Ensure start_frame and end_frame are integers
            start_frame = int(start_frame)
            end_frame = int(end_frame)

            # Log the size of the video content
            self.log(f"Video content size: {len(video_content)} bytes")

            # Write video content to a temporary file
            video_file = "temp_video.mp4"
            with open(video_file, "wb") as f:
                f.write(video_content)

            # Open the video file with OpenCV
            cap = cv2.VideoCapture(video_file)
            if not cap.isOpened():
                self.log("Failed to open video for frame extraction.")
                os.remove(video_file)
                return None

            # Get total frames in the video
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            self.log(f"Total frames in video: {total_frames}")

            if total_frames == 0:
                self.log("Video has no frames.")
                cap.release()
                os.remove(video_file)
                return None

            # Ensure valid frame range
            start_frame = max(0, start_frame)
            end_frame = min(total_frames, end_frame)
            if start_frame >= end_frame:
                self.log(f"Invalid frame range: start_frame={start_frame}, end_frame={end_frame}")
                cap.release()
                os.remove(video_file)
                return None

            # Extract frames
            frames = []
            for frame_idx in range(start_frame, end_frame):
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
                ret, frame = cap.read()
                if not ret:
                    self.log(f"Failed to read frame at index {frame_idx}.")
                    break
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                frames.append(frame)

            cap.release()
            os.remove(video_file)
            return frames if len(frames) > 0 else None
        except Exception as e:
            self.log(f"Error extracting frames: {e}")
            return None

    def get_video_embedding(self, video, start_frame=0, end_frame=32):
        """
        Generate a video embedding using Timesformer.
        """
        frames = self.extract_frames(video, start_frame, end_frame)
        if not frames or len(frames) < 8:
            self.log("Insufficient frames for embedding generation.")
            return None

        try:
            # Resize frames to the expected input dimensions (e.g., 224x224)
            resized_frames = [cv2.resize(frame, (224, 224)) for frame in frames]

            # Process frames with the feature extractor
            inputs = self.processor(images=resized_frames, return_tensors="pt")  # Use 'images' argument
            with torch.no_grad():
                embeddings = self.model(**inputs).last_hidden_state

            # Return the mean embedding
            return embeddings.mean(dim=1).squeeze(0).numpy()
        except Exception as e:
            self.log(f"Error generating video embedding: {e}")
            return None

    def compare_videos(self, video1, video2, start_frame=0, end_frame=32):
        """
        Compare two Instagram videos and calculate their similarity percentage.
        """
        if not video1 or not video2:
            self.log("Invalid shortcodes extracted from URLs.")
            return -1.0

        embedding1 = self.get_video_embedding(video1, start_frame, end_frame)
        embedding2 = self.get_video_embedding(video2, start_frame, end_frame)

        if embedding1 is None or embedding2 is None:
            self.log("Failed to generate embeddings for one or both videos.")
            return 0.0

        # Log the embeddings for debugging
        self.log(f"Embedding 1: {embedding1}")
        self.log(f"Embedding 2: {embedding2}")

        # Calculate cosine similarity
        similarity = cosine_similarity([embedding1], [embedding2])[0][0]

        # Convert numpy.float32 to native Python float
        similarity = float(similarity)

        # Round to 2 decimal places
        return round(similarity * 100, 2)
