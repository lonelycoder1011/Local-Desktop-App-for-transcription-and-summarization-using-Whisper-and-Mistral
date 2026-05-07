"""Unit tests for the FileUtils class.

This module contains comprehensive tests for:
- File type detection and validation
- File operations and management
- Directory management
- File size and format checks
"""

import unittest
from unittest.mock import Mock, patch
from pathlib import Path
import tempfile
import os

from src.utils.file_utils import FileUtils


class TestFileUtils(unittest.TestCase):
    """Test cases for FileUtils class."""
    
    def setUp(self):
        """Set up test fixtures before each test method."""
        self.temp_dir = Path(tempfile.mkdtemp())
        
        # Create test files
        self.test_audio_file = self.temp_dir / "test_audio.wav"
        self.test_audio_file.touch()
        
        self.test_doc_file = self.temp_dir / "test_document.pdf"
        self.test_doc_file.touch()
        
        self.test_image_file = self.temp_dir / "test_image.png"
        self.test_image_file.touch()
    
    def tearDown(self):
        """Clean up test fixtures after each test method."""
        # Clean up temp files
        for file in self.temp_dir.glob("*"):
            file.unlink()
        self.temp_dir.rmdir()
    
    def test_get_file_type(self):
        """Test file type detection."""
        # Test with extension
        file_type = FileUtils.get_file_type(Path("test.wav"))
        self.assertEqual(file_type, ".wav")
        
        # Test without extension
        file_type = FileUtils.get_file_type(Path("test"))
        self.assertIsNone(file_type)
    
    def test_is_audio_file(self):
        """Test audio file detection."""
        # Test audio files
        self.assertTrue(FileUtils.is_audio_file(Path("test.wav")))
        self.assertTrue(FileUtils.is_audio_file(Path("test.mp3")))
        self.assertTrue(FileUtils.is_audio_file(Path("test.m4a")))
        self.assertTrue(FileUtils.is_audio_file(Path("test.flac")))
        
        # Test non-audio files
        self.assertFalse(FileUtils.is_audio_file(Path("test.pdf")))
        self.assertFalse(FileUtils.is_audio_file(Path("test.txt")))
    
    def test_is_document_file(self):
        """Test document file detection."""
        # Test document files
        self.assertTrue(FileUtils.is_document_file(Path("test.pdf")))
        self.assertTrue(FileUtils.is_document_file(Path("test.docx")))
        self.assertTrue(FileUtils.is_document_file(Path("test.txt")))
        
        # Test non-document files
        self.assertFalse(FileUtils.is_document_file(Path("test.wav")))
        self.assertFalse(FileUtils.is_document_file(Path("test.png")))
    
    def test_is_image_file(self):
        """Test image file detection."""
        # Test image files
        self.assertTrue(FileUtils.is_image_file(Path("test.png")))
        self.assertTrue(FileUtils.is_image_file(Path("test.jpg")))
        self.assertTrue(FileUtils.is_image_file(Path("test.jpeg")))
        
        # Test non-image files
        self.assertFalse(FileUtils.is_image_file(Path("test.pdf")))
        self.assertFalse(FileUtils.is_image_file(Path("test.wav")))
    
    def test_get_file_size(self):
        """Test file size retrieval."""
        # Test existing file
        size = FileUtils.get_file_size(self.test_audio_file)
        self.assertIsInstance(size, int)
        self.assertGreaterEqual(size, 0)
        
        # Test non-existing file
        size = FileUtils.get_file_size(Path("nonexistent.txt"))
        self.assertEqual(size, 0)
    
    def test_ensure_directory_exists(self):
        """Test directory creation."""
        new_dir = self.temp_dir / "new_directory"
        
        # Directory should not exist initially
        self.assertFalse(new_dir.exists())
        
        # Create directory
        result = FileUtils.ensure_directory_exists(new_dir)
        self.assertTrue(result)
        self.assertTrue(new_dir.exists())
        
        # Test with existing directory
        result = FileUtils.ensure_directory_exists(new_dir)
        self.assertTrue(result)
    
    def test_safe_delete_file(self):
        """Test safe file deletion."""
        # Create a test file
        test_file = self.temp_dir / "delete_me.txt"
        test_file.write_text("test content")
        
        # File should exist
        self.assertTrue(test_file.exists())
        
        # Delete file
        result = FileUtils.safe_delete_file(test_file)
        self.assertTrue(result)
        self.assertFalse(test_file.exists())
        
        # Test deleting non-existing file
        result = FileUtils.safe_delete_file(test_file)
        self.assertTrue(result)  # Should still return True
    
    def test_case_insensitive_extensions(self):
        """Test case-insensitive file extension handling."""
        # Test uppercase extensions
        self.assertTrue(FileUtils.is_audio_file(Path("test.WAV")))
        self.assertTrue(FileUtils.is_document_file(Path("test.PDF")))
        self.assertTrue(FileUtils.is_image_file(Path("test.PNG")))
        
        # Test mixed case extensions
        self.assertTrue(FileUtils.is_audio_file(Path("test.Mp3")))
        self.assertTrue(FileUtils.is_document_file(Path("test.DocX")))


if __name__ == "__main__":
    unittest.main()
