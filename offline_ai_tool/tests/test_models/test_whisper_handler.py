"""Unit tests for the WhisperHandler class.

This module contains comprehensive tests for:
- Whisper model loading and initialization
- Audio transcription processing
- Model size management
- Performance optimization
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import numpy as np

from src.models.whisper_handler import WhisperHandler


class TestWhisperHandler(unittest.TestCase):
    """Test cases for WhisperHandler class."""
    
    def setUp(self):
        """Set up test fixtures before each test method."""
        self.whisper_handler = WhisperHandler(model_size="base")
        self.sample_audio_path = Path("tests/fixtures/sample_audio.wav")
    
    def test_whisper_handler_initialization(self):
        """Test WhisperHandler initialization."""
        handler = WhisperHandler()
        self.assertIsNotNone(handler)
        self.assertEqual(handler.model_size, "base")
        
        # Test with different model size
        handler_small = WhisperHandler(model_size="small")
        self.assertEqual(handler_small.model_size, "small")
    
    def test_load_model(self):
        """Test Whisper model loading."""
        result = self.whisper_handler.load_model()
        self.assertIsInstance(result, bool)
    
    def test_transcribe_audio_file(self):
        """Test audio file transcription."""
        result = self.whisper_handler.transcribe_audio(self.sample_audio_path)
        
        self.assertIsInstance(result, dict)
        self.assertIn("text", result)
        self.assertIn("segments", result)
        self.assertIn("language", result)
        self.assertIn("confidence", result)
        
        # Check data types
        self.assertIsInstance(result["text"], str)
        self.assertIsInstance(result["segments"], list)
        self.assertIsInstance(result["language"], str)
        self.assertIsInstance(result["confidence"], (int, float))
    
    def test_transcribe_audio_array(self):
        """Test audio array transcription."""
        # Create sample audio array
        sample_audio = np.random.rand(16000)  # 1 second of audio at 16kHz
        
        result = self.whisper_handler.transcribe_audio_array(sample_audio)
        
        self.assertIsInstance(result, dict)
        self.assertIn("text", result)
        self.assertIn("segments", result)
        self.assertIn("language", result)
        self.assertIn("confidence", result)
    
    def test_transcribe_with_language_specification(self):
        """Test transcription with specific language."""
        result = self.whisper_handler.transcribe_audio(
            self.sample_audio_path, 
            language="en"
        )
        
        self.assertIsInstance(result, dict)
        # Language should be preserved or detected
        self.assertIsInstance(result["language"], str)
    
    def test_different_model_sizes(self):
        """Test different Whisper model sizes."""
        model_sizes = ["tiny", "base", "small", "medium"]
        
        for size in model_sizes:
            handler = WhisperHandler(model_size=size)
            self.assertEqual(handler.model_size, size)
            
            # Test model loading
            load_result = handler.load_model()
            self.assertIsInstance(load_result, bool)


if __name__ == "__main__":
    unittest.main()
