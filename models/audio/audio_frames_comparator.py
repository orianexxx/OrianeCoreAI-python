import io
import torch
import librosa
import numpy as np
from transformers import Wav2Vec2Model, Wav2Vec2FeatureExtractor
from sklearn.metrics.pairwise import cosine_similarity
import warnings
import logging

# Suppress warnings
warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=FutureWarning)

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AudioFramesComparatorModel:
    """
    Class for comparing audio files using Wav2Vec2.
    """

    def __init__(self, model="facebook/wav2vec2-base", log_errors=True, threshold=0.5):
        """
        Initializes the AudioFramesComparatorModel class with Wav2Vec2.
        Args:
            model (str): The pre-trained Wav2Vec2 model to use. Defaults to "facebook/wav2vec2-base".
            log_errors (bool): Whether to log errors. Defaults to True.
            threshold (float): The minimum similarity score to consider as a match. Defaults to 0.5.
        """
        self.model_name = model
        self.model = Wav2Vec2Model.from_pretrained(model)
        self.processor = Wav2Vec2FeatureExtractor.from_pretrained(model)
        self.log_errors = log_errors
        self.threshold = threshold

    def log(self, message):
        """Logs a message if logging is enabled."""
        if self.log_errors:
            logger.info(f"[LOG] {message}")

    def extract_audio_segment(self, audio_content, start_time, end_time, sample_rate=16000):
        """
        Extract an audio segment from the specified time range (start_time to end_time).
        Args:
            audio_content (bytes): The audio content as bytes.
            start_time (float): The start time for audio extraction in seconds.
            end_time (float): The end time for audio extraction in seconds.
            sample_rate (int, optional): The sample rate of the audio. Defaults to 16000.
        Returns:
            np.ndarray: The extracted audio segment as a numpy array if successful, otherwise None.
        """
        try:
            start_time = float(start_time)
            end_time = float(end_time)
            self.log(f"Audio content size: {len(audio_content)} bytes")
            # Load audio from bytes using io.BytesIO
            try:
                audio, sr = librosa.load(io.BytesIO(audio_content), sr=sample_rate, res_type='kaiser_fast')
            except Exception as e:
                self.log(f"Error loading audio with librosa: {e}")
                return None
            total_duration = librosa.get_duration(y=audio, sr=sr)
            self.log(f"Total duration of audio: {total_duration} seconds")
            if total_duration == 0:
                self.log("Audio has no duration.")
                return None
            start_time = max(0, start_time)
            end_time = min(total_duration, end_time)
            if start_time >= end_time:
                self.log(f"Invalid time range: start_time={start_time}, end_time={end_time}")
                return None
            start_sample = int(start_time * sr)
            end_sample = int(end_time * sr)
            audio_segment = audio[start_sample:end_sample]
            # Check if the audio segment is empty using .size
            if audio_segment.size == 0:
                self.log("Extracted audio segment is empty.")
                return None
            return audio_segment
        except Exception as e:
            self.log(f"Error extracting audio segment: {e}")
            return None

    def get_audio_embedding(self, audio, start_time=0, end_time=10):
        """
        Generate an audio embedding using Wav2Vec2.
        Args:
            audio (bytes): The audio content as bytes.
            start_time (float, optional): The start time for audio extraction in seconds. Defaults to 0.
            end_time (float, optional): The end time for audio extraction in seconds. Defaults to 10.
        Returns:
            np.ndarray: The audio embedding if successful, otherwise None.
        """
        audio_segment = self.extract_audio_segment(audio, start_time, end_time)
        if not audio_segment or audio_segment.size < 16000:  # At least 1 second of audio
            self.log("Insufficient audio for embedding generation.")
            return None
        try:
            inputs = self.processor(audio_segment, sampling_rate=16000, return_tensors="pt")
            with torch.no_grad():
                embeddings = self.model(**inputs).last_hidden_state
            return embeddings.mean(dim=1).squeeze(0).numpy()
        except Exception as e:
            self.log(f"Error generating audio embedding: {e}")
            return None
        
    def get_audio_embedding(self, audio_segment, sample_rate=16000):
        """Generate embedding directly from a numpy array."""
        try:
            inputs = self.processor(audio_segment, sampling_rate=sample_rate, return_tensors="pt")
            with torch.no_grad():
                outputs = self.model(**inputs)
            return outputs.last_hidden_state.mean(dim=1).squeeze().numpy()
        except Exception as e:
            self.log(f"Embedding error: {e}")
            return None

    def compare_audios(self, audio1_segment, audio2_segment):
        """
        Compare two audio segments and calculate their similarity percentage.
        Args:
            audio1_segment (np.ndarray): The first audio segment as a numpy array.
            audio2_segment (np.ndarray): The second audio segment as a numpy array.
        Returns:
            float: The similarity percentage between 0.0 and 100.0, or -1.0 if invalid.
        """
        # Check for None or empty arrays
        if audio1_segment is None or audio2_segment is None:
            self.log("One or both audio segments are None.")
            return -1.0
        if audio1_segment.size == 0 or audio2_segment.size == 0:
            self.log("One or both audio segments are empty.")
            return -1.0
        # Generate embeddings
        embedding1 = self.get_audio_embedding(audio1_segment)
        embedding2 = self.get_audio_embedding(audio2_segment)
        # Validate embeddings
        if embedding1 is None or embedding2 is None:
            self.log("Failed to generate embeddings.")
            return 0.0
        # Calculate similarity
        try:
            # Reshape embeddings for cosine similarity
            embedding1 = embedding1.reshape(1, -1) if embedding1.ndim == 1 else embedding1
            embedding2 = embedding2.reshape(1, -1) if embedding2.ndim == 1 else embedding2
            similarity = cosine_similarity(embedding1, embedding2)[0][0]
            similarity = max(0.0, min(similarity, 1.0))  # Clamp between 0 and 1
            if similarity < self.threshold:
                return 0.0
            return round(similarity * 100, 2)
        except Exception as e:
            self.log(f"Error calculating similarity: {e}")
            return 0.0
