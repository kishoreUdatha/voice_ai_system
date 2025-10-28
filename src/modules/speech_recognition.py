"""
Speech Recognition Module
Handles voice input and transcription using OpenAI Whisper
"""

import whisper
import sounddevice as sd
import soundfile as sf
import numpy as np
import tempfile
import os
from pathlib import Path
from typing import Optional
from .config_loader import get_config


class SpeechRecognizer:
    """Handles speech-to-text conversion using OpenAI Whisper"""

    def __init__(self, model_size: str = None):
        """
        Initialize the speech recognizer

        Args:
            model_size: Whisper model size (tiny, base, small, medium, large)
        """
        config = get_config()
        self.model_size = model_size or config.get('openai.whisper_model', 'base')
        self.sample_rate = config.get('speech.sample_rate', 16000)
        self.channels = config.get('speech.channels', 1)
        self.duration = config.get('speech.duration', 5)
        self.language = config.get('speech.language', 'en')

        print(f"Loading Whisper model '{self.model_size}'...")
        try:
            self.model = whisper.load_model(self.model_size)
            print(f"Whisper model '{self.model_size}' loaded successfully!")
        except Exception as e:
            print(f"Error loading Whisper model: {e}")
            self.model = None

    def record_audio(self, duration: int = None) -> np.ndarray:
        """
        Record audio from microphone

        Args:
            duration: Recording duration in seconds

        Returns:
            Audio data as numpy array
        """
        duration = duration or self.duration

        print(f"Recording for {duration} seconds... Speak now!")

        try:
            audio_data = sd.rec(
                int(duration * self.sample_rate),
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype='float32'
            )
            sd.wait()  # Wait until recording is finished
            print("Recording complete!")
            return audio_data

        except Exception as e:
            print(f"Error recording audio: {e}")
            return None

    def transcribe_audio(self, audio_data: np.ndarray = None, audio_file: str = None) -> Optional[str]:
        """
        Transcribe audio to text using Whisper

        Args:
            audio_data: Audio data as numpy array
            audio_file: Path to audio file (alternative to audio_data)

        Returns:
            Transcribed text or None if error
        """
        import time

        if self.model is None:
            print("Whisper model not loaded!")
            return None

        try:
            total_start = time.time()

            # Load audio data from file if provided
            if audio_file is not None and audio_data is None:
                load_start = time.time()
                audio_data, sr = sf.read(audio_file)
                load_time = time.time() - load_start
                print(f"[TIMING] Audio load: {load_time:.3f}s")

                # Resample if needed
                if sr != self.sample_rate:
                    resample_start = time.time()
                    ratio = self.sample_rate / sr
                    new_length = int(len(audio_data) * ratio)
                    audio_data = np.interp(
                        np.linspace(0, len(audio_data), new_length),
                        np.arange(len(audio_data)),
                        audio_data
                    ).astype(np.float32)
                    resample_time = time.time() - resample_start
                    print(f"[TIMING] Resample: {resample_time:.3f}s")

                # Convert to mono if stereo
                if len(audio_data.shape) > 1:
                    mono_start = time.time()
                    audio_data = audio_data.mean(axis=1)
                    mono_time = time.time() - mono_start
                    print(f"[TIMING] Mono conversion: {mono_time:.3f}s")

            if audio_data is None:
                print("No audio data provided!")
                return None

            # Ensure audio is float32
            audio_data = audio_data.astype(np.float32)

            # Normalize audio to [-1, 1] range
            if audio_data.max() > 1.0 or audio_data.min() < -1.0:
                audio_data = audio_data / np.abs(audio_data).max()

            audio_duration = len(audio_data)/self.sample_rate
            print(f"Audio: {len(audio_data)} samples, {audio_duration:.2f}s")

            # Transcribe directly from numpy array (no file needed!)
            transcribe_start = time.time()
            result = self.model.transcribe(
                audio_data,
                language=self.language,
                fp16=False  # Use FP32 for better compatibility
            )
            transcribe_time = time.time() - transcribe_start

            transcribed_text = result['text'].strip()
            total_time = time.time() - total_start

            print(f"[TIMING] Whisper transcribe: {transcribe_time:.3f}s")
            print(f"[TIMING] Total: {total_time:.3f}s (model: {self.model_size})")
            print(f"[TIMING] Realtime factor: {audio_duration/transcribe_time:.2f}x")
            print(f"Result: '{transcribed_text}'")

            return transcribed_text

        except Exception as e:
            print(f"Error transcribing audio: {e}")
            import traceback
            traceback.print_exc()
            return None

    def listen_and_transcribe(self, duration: int = None) -> Optional[str]:
        """
        Record audio and transcribe in one step

        Args:
            duration: Recording duration in seconds

        Returns:
            Transcribed text or None if error
        """
        audio_data = self.record_audio(duration)

        if audio_data is None:
            return None

        return self.transcribe_audio(audio_data)

    def transcribe_file(self, file_path: str) -> Optional[str]:
        """
        Transcribe an existing audio file

        Args:
            file_path: Path to audio file

        Returns:
            Transcribed text or None if error
        """
        if not os.path.exists(file_path):
            print(f"Audio file not found: {file_path}")
            return None

        # Use the main transcribe_audio method which now handles file loading
        return self.transcribe_audio(audio_file=file_path)


def test_speech_recognition():
    """Test the speech recognition module"""
    recognizer = SpeechRecognizer()

    print("\n=== Speech Recognition Test ===")
    print("You will be asked to speak a command...")

    text = recognizer.listen_and_transcribe(duration=5)

    if text:
        print(f"\n✓ Successfully transcribed: '{text}'")
    else:
        print("\n✗ Transcription failed")


if __name__ == "__main__":
    test_speech_recognition()
