"""Unit tests for File Browser Component.

This module contains comprehensive tests for the FileBrowser widget including:
- File browsing functionality and navigation
- Filter application accuracy and sorting
- Preview generation and thumbnail creation
- Selection handling and batch operations
- Metadata display validation and settings persistence
"""

import unittest
from unittest.mock import Mock, patch, MagicMock, call
import tkinter as tk
from tkinter import ttk
import tempfile
import json
from pathlib import Path
import os
import sys

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from gui.components.file_browser import FileBrowser, SortOption, FileType


class TestSortOption(unittest.TestCase):
    """Test SortOption enum."""
    
    def test_sort_option_values(self):
        """Test sort option enum values."""
        self.assertEqual(SortOption.NAME.value, "name")
        self.assertEqual(SortOption.SIZE.value, "size")
        self.assertEqual(SortOption.DATE.value, "date")
        self.assertEqual(SortOption.TYPE.value, "type")


class TestFileType(unittest.TestCase):
    """Test FileType enum."""
    
    def test_file_type_values(self):
        """Test file type enum values."""
        self.assertEqual(FileType.DOCUMENT.value, "document")
        self.assertEqual(FileType.IMAGE.value, "image")
        self.assertEqual(FileType.AUDIO.value, "audio")
        self.assertEqual(FileType.VIDEO.value, "video")
        self.assertEqual(FileType.ARCHIVE.value, "archive")
        self.assertEqual(FileType.OTHER.value, "other")


class TestFileBrowser(unittest.TestCase):
    """Test FileBrowser widget functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()  # Hide window during tests
        
        # Create temporary directory for test files
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        # Create test files
        self.test_files = []
        for name, content in [
            ("test.txt", "Test content"),
            ("document.pdf", "PDF content"),
            ("image.png", "PNG content"),
            ("audio.mp3", "MP3 content"),
            ("archive.zip", "ZIP content"),
        ]:
            file_path = self.temp_path / name
            file_path.write_text(content)
            self.test_files.append(file_path)
        
        # Create test subdirectory
        self.sub_dir = self.temp_path / "subdir"
        self.sub_dir.mkdir()
        (self.sub_dir / "nested.txt").write_text("Nested content")
        
        # Create settings file path
        self.settings_path = self.temp_path / "test_settings.json"
        
        # Create file browser instance
        self.file_browser = FileBrowser(self.root, str(self.settings_path))
    
    def tearDown(self):
        """Clean up test fixtures."""
        try:
            # Cleanup file browser
            if hasattr(self.file_browser, 'cleanup'):
                self.file_browser.cleanup()
            
            # Remove temporary files
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
            
            # Destroy root window
            self.root.destroy()
        except Exception:
            pass
    
    def test_initialization(self):
        """Test file browser initialization."""
        self.assertIsNotNone(self.file_browser.parent)
        self.assertEqual(self.file_browser.settings_path, str(self.settings_path))
        self.assertIsInstance(self.file_browser.current_directory, Path)
        self.assertEqual(self.file_browser.selected_files, [])
        self.assertEqual(self.file_browser.file_filter, "")
        self.assertEqual(self.file_browser.sort_option, SortOption.NAME)
        self.assertFalse(self.file_browser.sort_reverse)
        self.assertFalse(self.file_browser.show_hidden)
    
    def test_create_widget(self):
        """Test widget creation."""
        frame = self.file_browser.create_widget()
        
        self.assertIsInstance(frame, ttk.Frame)
        self.assertIsNotNone(self.file_browser.tree)
        self.assertIsNotNone(self.file_browser.preview_frame)
        self.assertIsNotNone(self.file_browser.status_frame)
    
    def test_file_type_detection(self):
        """Test file type detection."""
        test_cases = [
            (Path("test.pdf"), FileType.DOCUMENT),
            (Path("image.png"), FileType.IMAGE),
            (Path("audio.mp3"), FileType.AUDIO),
            (Path("video.mp4"), FileType.VIDEO),
            (Path("archive.zip"), FileType.ARCHIVE),
            (Path("unknown.xyz"), FileType.OTHER),
        ]
        
        for file_path, expected_type in test_cases:
            result = self.file_browser._get_file_type(file_path)
            self.assertEqual(result, expected_type)
    
    def test_format_size(self):
        """Test file size formatting."""
        test_cases = [
            (0, "0.0 B"),
            (512, "512.0 B"),
            (1024, "1.0 KB"),
            (1536, "1.5 KB"),
            (1048576, "1.0 MB"),
            (1073741824, "1.0 GB"),
        ]
        
        for size, expected in test_cases:
            result = self.file_browser._format_size(size)
            self.assertEqual(result, expected)
    
    def test_sort_items(self):
        """Test file sorting functionality."""
        # Create test items
        items = self.test_files.copy()
        
        # Test name sorting
        self.file_browser.sort_option = SortOption.NAME
        self.file_browser.sort_reverse = False
        sorted_items = self.file_browser._sort_items(items)
        names = [item.name for item in sorted_items]
        self.assertEqual(names, sorted(names))
        
        # Test reverse name sorting
        self.file_browser.sort_reverse = True
        sorted_items = self.file_browser._sort_items(items)
        names = [item.name for item in sorted_items]
        self.assertEqual(names, sorted(names, reverse=True))
    
    def test_directory_navigation(self):
        """Test directory navigation."""
        # Set test directory
        self.file_browser.set_directory(self.temp_path)
        self.assertEqual(self.file_browser.current_directory, self.temp_path)
        
        # Test navigation to subdirectory
        self.file_browser.set_directory(self.sub_dir)
        self.assertEqual(self.file_browser.current_directory, self.sub_dir)
        
        # Test getting current directory
        current = self.file_browser.get_current_directory()
        self.assertEqual(current, self.sub_dir)
    
    def test_file_selection(self):
        """Test file selection functionality."""
        # Test initial state
        self.assertEqual(self.file_browser.get_selected_files(), [])
        
        # Test selection
        test_file = self.test_files[0]
        self.file_browser.selected_files = [test_file]
        selected = self.file_browser.get_selected_files()
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0], test_file)
        
        # Test clear selection
        self.file_browser.clear_selection()
        self.assertEqual(self.file_browser.get_selected_files(), [])
    
    def test_file_filtering(self):
        """Test file filtering functionality."""
        # Test setting filter
        self.file_browser.set_filter("test")
        self.assertEqual(self.file_browser.file_filter, "test")
        
        # Test filter clearing
        self.file_browser.set_filter("")
        self.assertEqual(self.file_browser.file_filter, "")
    
    def test_recent_files(self):
        """Test recent files functionality."""
        # Test initial state
        recent = self.file_browser.get_recent_files()
        self.assertEqual(len(recent), 0)
        
        # Test adding to recent
        test_file = self.test_files[0]
        self.file_browser._add_to_recent(test_file)
        recent = self.file_browser.get_recent_files()
        self.assertEqual(len(recent), 1)
        self.assertEqual(recent[0], test_file)
    
    def test_favorite_locations(self):
        """Test favorite locations functionality."""
        # Test initial state
        favorites = self.file_browser.get_favorite_locations()
        self.assertEqual(len(favorites), 0)
        
        # Test adding favorite
        self.file_browser.add_favorite_location(self.temp_path)
        favorites = self.file_browser.get_favorite_locations()
        self.assertEqual(len(favorites), 1)
        self.assertEqual(favorites[0], self.temp_path)
        
        # Test removing favorite
        self.file_browser.remove_favorite_location(self.temp_path)
        favorites = self.file_browser.get_favorite_locations()
        self.assertEqual(len(favorites), 0)
    
    def test_settings_persistence(self):
        """Test settings saving and loading."""
        # Modify settings
        self.file_browser.show_hidden = True
        self.file_browser.sort_option = SortOption.SIZE
        self.file_browser.sort_reverse = True
        self.file_browser.recent_files = [str(self.test_files[0])]
        self.file_browser.favorite_locations = [str(self.temp_path)]
        
        # Save settings
        self.file_browser._save_settings()
        
        # Verify settings file exists
        self.assertTrue(self.settings_path.exists())
        
        # Create new instance and verify settings loaded
        new_browser = FileBrowser(self.root, str(self.settings_path))
        self.assertTrue(new_browser.show_hidden)
        self.assertEqual(new_browser.sort_option, SortOption.SIZE)
        self.assertTrue(new_browser.sort_reverse)
        self.assertEqual(len(new_browser.recent_files), 1)
        self.assertEqual(len(new_browser.favorite_locations), 1)
    
    @patch('tkinter.filedialog.askopenfilenames')
    def test_browse_files_dialog(self, mock_dialog):
        """Test file browser dialog."""
        # Mock dialog return
        mock_files = [str(f) for f in self.test_files[:2]]
        mock_dialog.return_value = mock_files
        
        # Test browse files
        result = self.file_browser.browse_files()
        
        # Verify results
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0], self.test_files[0])
        self.assertEqual(result[1], self.test_files[1])
        
        # Verify dialog was called
        mock_dialog.assert_called_once()
    
    @patch('tkinter.filedialog.askdirectory')
    def test_browse_folder_dialog(self, mock_dialog):
        """Test folder browser dialog."""
        # Mock dialog return
        mock_dialog.return_value = str(self.temp_path)
        
        # Test browse folder
        result = self.file_browser.browse_folder()
        
        # Verify results
        self.assertEqual(result, self.temp_path)
        self.assertEqual(self.file_browser.current_directory, self.temp_path)
        
        # Verify dialog was called
        mock_dialog.assert_called_once()
    
    def test_callbacks(self):
        """Test callback functionality."""
        # Test selection callback
        selection_callback = Mock()
        self.file_browser.set_selection_callback(selection_callback)
        self.assertEqual(self.file_browser.selection_callback, selection_callback)
        
        # Test preview callback
        preview_callback = Mock()
        self.file_browser.set_preview_callback(preview_callback)
        self.assertEqual(self.file_browser.preview_callback, preview_callback)
    
    def test_refresh_functionality(self):
        """Test refresh functionality."""
        # Create widget first
        self.file_browser.create_widget()
        
        # Set directory and refresh
        self.file_browser.set_directory(self.temp_path)
        
        # Test refresh method
        self.file_browser.refresh()
        
        # Verify current directory unchanged
        self.assertEqual(self.file_browser.current_directory, self.temp_path)
    
    def test_cleanup(self):
        """Test cleanup functionality."""
        # Add some data
        self.file_browser.thumbnail_cache["test"] = "thumbnail"
        self.file_browser.recent_files = [str(self.test_files[0])]
        
        # Test cleanup
        self.file_browser.cleanup()
        
        # Verify cache cleared
        self.assertEqual(len(self.file_browser.thumbnail_cache), 0)


class TestFileBrowserIntegration(unittest.TestCase):
    """Integration tests for FileBrowser component."""
    
    def setUp(self):
        """Set up integration test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()
        
        # Create temporary test environment
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        # Create test file structure
        self.test_structure = {
            "documents": ["report.pdf", "notes.txt", "presentation.pptx"],
            "images": ["photo1.jpg", "photo2.png", "diagram.svg"],
            "media": ["song.mp3", "video.mp4"],
            "archives": ["backup.zip", "data.tar.gz"]
        }
        
        for folder, files in self.test_structure.items():
            folder_path = self.temp_path / folder
            folder_path.mkdir()
            for file_name in files:
                (folder_path / file_name).write_text(f"Content of {file_name}")
        
        self.file_browser = FileBrowser(self.root)
    
    def tearDown(self):
        """Clean up integration test fixtures."""
        try:
            self.file_browser.cleanup()
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
            self.root.destroy()
        except Exception:
            pass
    
    def test_full_workflow(self):
        """Test complete file browser workflow."""
        # Create widget
        widget = self.file_browser.create_widget()
        self.assertIsNotNone(widget)
        
        # Navigate to test directory
        self.file_browser.set_directory(self.temp_path)
        
        # Apply filter
        self.file_browser.set_filter("doc")
        
        # Change sort order
        self.file_browser.sort_option = SortOption.SIZE
        self.file_browser.refresh()
        
        # Add to favorites
        self.file_browser.add_favorite_location(self.temp_path)
        favorites = self.file_browser.get_favorite_locations()
        self.assertIn(self.temp_path, favorites)
        
        # Test navigation to subdirectory
        documents_dir = self.temp_path / "documents"
        self.file_browser.set_directory(documents_dir)
        self.assertEqual(self.file_browser.current_directory, documents_dir)
    
    def test_file_type_categorization(self):
        """Test file type categorization across directory structure."""
        self.file_browser.set_directory(self.temp_path)
        
        # Test document detection
        pdf_file = self.temp_path / "documents" / "report.pdf"
        file_type = self.file_browser._get_file_type(pdf_file)
        self.assertEqual(file_type, FileType.DOCUMENT)
        
        # Test image detection
        jpg_file = self.temp_path / "images" / "photo1.jpg"
        file_type = self.file_browser._get_file_type(jpg_file)
        self.assertEqual(file_type, FileType.IMAGE)
        
        # Test audio detection
        mp3_file = self.temp_path / "media" / "song.mp3"
        file_type = self.file_browser._get_file_type(mp3_file)
        self.assertEqual(file_type, FileType.AUDIO)
        
        # Test archive detection
        zip_file = self.temp_path / "archives" / "backup.zip"
        file_type = self.file_browser._get_file_type(zip_file)
        self.assertEqual(file_type, FileType.ARCHIVE)
    
    def test_error_handling(self):
        """Test error handling in various scenarios."""
        # Test invalid directory
        invalid_path = Path("/nonexistent/directory")
        self.file_browser.set_directory(invalid_path)
        # Should not change current directory
        self.assertNotEqual(self.file_browser.current_directory, invalid_path)
        
        # Test with non-existent settings file
        non_existent_settings = "/tmp/nonexistent_settings.json"
        browser = FileBrowser(self.root, non_existent_settings)
        # Should use defaults without crashing
        self.assertEqual(browser.sort_option, SortOption.NAME)


if __name__ == '__main__':
    # Run tests
    unittest.main(verbosity=2)
