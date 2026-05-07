"""Unit tests for the AudioUtils class.

This module contains comprehensive tests for:
- Audio format validation
- Audio preprocessing functions
- Sample rate and channel handling
- Audio normalization and resampling
"""

import unittest
from unittest.mock import Mock, patch
import numpy as np
from pathlib import Path

from src.utils.audio_utils import AudioUtils


class TestAudioUtils(unittest.TestCase):
    """Test cases for AudioUtils class."""
    
    def setUp(self):
        """Set up test fixtures before each test method."""
        # Create sample audio data
        self.sample_audio_mono = np.random.rand(16000) * 0.5  # 1 second mono
        self.sample_audio_stereo = np.random.rand(16000, 2) * 0.5  # 1 second stereo
        self.sample_audio_path = Path("test_audio.wav")
    
    def test_validate_audio_format(self):
        """Test audio format validation."""
        # Test supported formats
        self.assertTrue(AudioUtils.validate_audio_format(Path("test.wav")))
        self.assertTrue(AudioUtils.validate_audio_format(Path("test.mp3")))
        self.assertTrue(AudioUtils.validate_audio_format(Path("test.m4a")))
        self.assertTrue(AudioUtils.validate_audio_format(Path("test.flac")))
        
        # Test unsupported formats
        self.assertFalse(AudioUtils.validate_audio_format(Path("test.txt")))
        self.assertFalse(AudioUtils.validate_audio_format(Path("test.pdf")))
        
        # Test case insensitive
        self.assertTrue(AudioUtils.validate_audio_format(Path("test.WAV")))
        self.assertTrue(AudioUtils.validate_audio_format(Path("test.Mp3")))
    
    def test_get_audio_info(self):
        """Test audio file information extraction."""
        info = AudioUtils.get_audio_info(self.sample_audio_path)
        
        self.assertIsInstance(info, dict)
        self.assertIn("duration", info)
        self.assertIn("sample_rate", info)
        self.assertIn("channels", info)
        self.assertIn("format", info)
        
        # Check data types
        self.assertIsInstance(info["duration"], (int, float))
        self.assertIsInstance(info["sample_rate"], int)
        self.assertIsInstance(info["channels"], int)
        self.assertIsInstance(info["format"], str)
    
    def test_normalize_audio(self):
        """Test audio normalization."""
        # Test with normal audio
        normalized = AudioUtils.normalize_audio(self.sample_audio_mono)
        
        self.assertIsInstance(normalized, np.ndarray)
        self.assertEqual(len(normalized), len(self.sample_audio_mono))
        
        # Check that values are in [-1, 1] range
        self.assertLessEqual(np.max(np.abs(normalized)), 1.0)
        
        # Test with empty array
        empty_audio = np.array([])
        normalized_empty = AudioUtils.normalize_audio(empty_audio)
        self.assertEqual(len(normalized_empty), 0)
        
        # Test with zero audio
        zero_audio = np.zeros(1000)
        normalized_zero = AudioUtils.normalize_audio(zero_audio)
        self.assertTrue(np.allclose(normalized_zero, zero_audio))
    
    def test_resample_audio(self):
        """Test audio resampling."""
        original_sr = 44100
        target_sr = 16000
        
        resampled = AudioUtils.resample_audio(
            self.sample_audio_mono, 
            original_sr, 
            target_sr
        )
        
        self.assertIsInstance(resampled, np.ndarray)
        # Note: Actual resampling implementation would change array length
        # This is a placeholder test
    
    def test_convert_to_mono(self):
        """Test stereo to mono conversion."""
        # Test with stereo audio
        mono = AudioUtils.convert_to_mono(self.sample_audio_stereo)
        
        self.assertIsInstance(mono, np.ndarray)
        self.assertEqual(len(mono.shape), 1)  # Should be 1D
        self.assertEqual(len(mono), len(self.sample_audio_stereo))
        
        # Test with already mono audio
        mono_from_mono = AudioUtils.convert_to_mono(self.sample_audio_mono)
        self.assertTrue(np.array_equal(mono_from_mono, self.sample_audio_mono))
    
    def test_detect_silence(self):
        """Test silence detection."""
        # Create audio with silence at beginning and end
        audio_with_silence = np.concatenate([
            np.zeros(1000),  # Silence at start
            np.random.rand(8000) * 0.5,  # Audio in middle
            np.zeros(1000)   # Silence at end
        ])
        
        start_silence, end_silence = AudioUtils.detect_silence(
            audio_with_silence, 
            threshold=0.01
        )
        
        self.assertIsInstance(start_silence, float)
        self.assertIsInstance(end_silence, float)
        self.assertGreaterEqual(start_silence, 0.0)
        self.assertGreaterEqual(end_silence, 0.0)
    
    def test_audio_processing_pipeline(self):
        """Test complete audio processing pipeline."""
        # Start with stereo audio
        stereo_audio = np.random.rand(16000, 2)
        
        # Convert to mono
        mono_audio = AudioUtils.convert_to_mono(stereo_audio)
        
        # Normalize
        normalized_audio = AudioUtils.normalize_audio(mono_audio)
        
        # Check final result
        self.assertEqual(len(normalized_audio.shape), 1)  # Mono
        self.assertLessEqual(np.max(np.abs(normalized_audio)), 1.0)  # Normalized


if __name__ == "__main__":
    unittest.main()
