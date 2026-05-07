"""Comprehensive unit tests for utility functions.

This module tests:
- File operations with various formats
- Audio processing edge cases  
- Validation logic
- Error handling scenarios
"""

import unittest
import tempfile
import numpy as np
from pathlib import Path
import shutil
import wave
import struct

# Import utility modules
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.file_utils import FileUtils, FileOperationError
from src.utils.audio_utils import AudioUtils, AudioProcessingError
from src.utils.validation import Validation, ValidationResult, ValidationError


class TestFileUtils(unittest.TestCase):
    """Test cases for FileUtils class."""
    
    def setUp(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        # Create test files
        self.test_audio = self.temp_path / "test.wav"
        self.test_doc = self.temp_path / "test.pdf"
        self.test_image = self.temp_path / "test.png"
        
        # Create dummy files
        self.test_audio.write_bytes(b"RIFF....WAVE")
        self.test_doc.write_bytes(b"%PDF-1.4")
        self.test_image.write_bytes(b"\x89PNG\r\n\x1a\n")
        
    def tearDown(self):
        """Clean up test environment."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_file_type_detection(self):
        """Test file type detection."""
        self.assertEqual(FileUtils.get_file_type(self.test_audio), 'audio')
        self.assertEqual(FileUtils.get_file_type(self.test_doc), 'document')
        self.assertEqual(FileUtils.get_file_type(self.test_image), 'image')
        
    def test_file_operations(self):
        """Test safe file operations."""
        source = self.temp_path / "source.txt"
        dest = self.temp_path / "dest.txt"
        
        source.write_text("test content")
        
        # Test copy
        self.assertTrue(FileUtils.safe_copy_file(source, dest))
        self.assertTrue(dest.exists())
        self.assertEqual(dest.read_text(), "test content")
        
        # Test move
        moved = self.temp_path / "moved.txt"
        self.assertTrue(FileUtils.safe_move_file(dest, moved))
        self.assertTrue(moved.exists())
        self.assertFalse(dest.exists())


class TestAudioUtils(unittest.TestCase):
    """Test cases for AudioUtils class."""
    
    def setUp(self):
        """Set up test environment."""
        self.sample_rate = 16000
        self.duration = 1.0
        self.test_audio = AudioUtils.generate_test_tone(440, self.duration, self.sample_rate)
        
    def test_audio_normalization(self):
        """Test audio normalization."""
        # Create audio with different levels
        loud_audio = self.test_audio * 2.0
        normalized = AudioUtils.normalize_audio(loud_audio)
        
        self.assertLessEqual(np.max(np.abs(normalized)), 0.95)
        
    def test_audio_resampling(self):
        """Test audio resampling."""
        original_sr = 44100
        target_sr = 16000
        
        resampled = AudioUtils.resample_audio(self.test_audio, original_sr, target_sr)
        expected_length = int(len(self.test_audio) * target_sr / original_sr)
        
        self.assertAlmostEqual(len(resampled), expected_length, delta=1)
        
    def test_mono_conversion(self):
        """Test stereo to mono conversion."""
        # Create stereo audio
        stereo = np.column_stack([self.test_audio, self.test_audio * 0.5])
        mono = AudioUtils.convert_to_mono(stereo, method='average')
        
        self.assertEqual(len(mono.shape), 1)
        self.assertEqual(len(mono), len(self.test_audio))
        
    def test_silence_detection(self):
        """Test silence detection."""
        # Create audio with silence
        silence = np.zeros(1000)
        audio_with_silence = np.concatenate([silence, self.test_audio, silence])
        
        start_silence, end_silence = AudioUtils.detect_silence(
            audio_with_silence, sample_rate=self.sample_rate
        )
        
        self.assertGreater(start_silence, 0)
        self.assertGreater(end_silence, 0)


class TestValidation(unittest.TestCase):
    """Test cases for Validation class."""
    
    def setUp(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        # Create test file
        self.test_file = self.temp_path / "test.txt"
        self.test_file.write_text("test content")
        
    def tearDown(self):
        """Clean up test environment."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
        
    def test_file_validation(self):
        """Test file path validation."""
        result = Validation.validate_file_path(self.test_file)
        self.assertTrue(result.is_valid)
        self.assertIn('size_bytes', result.details)
        
        # Test non-existent file
        result = Validation.validate_file_path(self.temp_path / "nonexistent.txt")
        self.assertFalse(result.is_valid)
        
    def test_text_validation(self):
        """Test text input validation."""
        # Valid text
        result = Validation.validate_text_input("Hello world", min_length=5, max_length=50)
        self.assertTrue(result.is_valid)
        
        # Too short
        result = Validation.validate_text_input("Hi", min_length=5)
        self.assertFalse(result.is_valid)
        
        # Too long
        result = Validation.validate_text_input("x" * 100, max_length=50)
        self.assertFalse(result.is_valid)
        
    def test_numeric_validation(self):
        """Test numeric input validation."""
        # Valid integer
        result = Validation.validate_numeric_input("42", min_value=0, max_value=100, data_type=int)
        self.assertTrue(result.is_valid)
        self.assertEqual(result.details['converted_value'], 42)
        
        # Invalid conversion
        result = Validation.validate_numeric_input("abc", data_type=int)
        self.assertFalse(result.is_valid)
        
        # Out of range
        result = Validation.validate_numeric_input(150, min_value=0, max_value=100)
        self.assertFalse(result.is_valid)


if __name__ == '__main__':
    unittest.main()
