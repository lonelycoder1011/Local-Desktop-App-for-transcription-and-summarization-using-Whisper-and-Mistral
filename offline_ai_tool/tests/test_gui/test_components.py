"""Unit tests for GUI components.

This module contains comprehensive tests for:
- AudioRecorder widget functionality
- FileBrowser widget functionality  
- ResultViewer widget functionality
- Widget initialization and interactions
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import tkinter as tk
from pathlib import Path

# Import GUI components
from src.gui.components.audio_recorder import AudioRecorder
from src.gui.components.file_browser import FileBrowser
from src.gui.components.result_viewer import ResultViewer


class TestGUIComponents(unittest.TestCase):
    """Test cases for GUI components."""
    
    def setUp(self):
        """Set up test fixtures before each test method."""
        # Create a root window for testing
        self.root = tk.Tk()
        self.root.withdraw()  # Hide the window during testing
    
    def tearDown(self):
        """Clean up test fixtures after each test method."""
        self.root.destroy()
    
    def test_audio_recorder_initialization(self):
        """Test AudioRecorder widget initialization."""
        recorder = AudioRecorder(self.root)
        self.assertIsNotNone(recorder)
        self.assertEqual(recorder.parent, self.root)
        self.assertFalse(recorder.is_recording)
    
    def test_audio_recorder_widget_creation(self):
        """Test AudioRecorder widget creation."""
        recorder = AudioRecorder(self.root)
        widget = recorder.create_widget()
        
        self.assertIsNotNone(widget)
        self.assertEqual(recorder.frame, widget)
    
    def test_audio_recorder_recording_controls(self):
        """Test AudioRecorder recording controls."""
        recorder = AudioRecorder(self.root)
        
        # Test start recording
        result = recorder.start_recording()
        self.assertIsInstance(result, bool)
        self.assertTrue(recorder.is_recording)
        
        # Test stop recording
        result = recorder.stop_recording()
        self.assertIsInstance(result, bool)
        self.assertFalse(recorder.is_recording)
    
    def test_audio_recorder_audio_level(self):
        """Test AudioRecorder audio level monitoring."""
        recorder = AudioRecorder(self.root)
        level = recorder.get_audio_level()
        
        self.assertIsInstance(level, float)
        self.assertGreaterEqual(level, 0.0)
        self.assertLessEqual(level, 1.0)
    
    def test_file_browser_initialization(self):
        """Test FileBrowser widget initialization."""
        browser = FileBrowser(self.root)
        self.assertIsNotNone(browser)
        self.assertEqual(browser.parent, self.root)
        self.assertEqual(len(browser.selected_files), 0)
    
    def test_file_browser_widget_creation(self):
        """Test FileBrowser widget creation."""
        browser = FileBrowser(self.root)
        widget = browser.create_widget()
        
        self.assertIsNotNone(widget)
        self.assertEqual(browser.frame, widget)
    
    @patch('tkinter.filedialog.askopenfilenames')
    def test_file_browser_file_selection(self, mock_dialog):
        """Test FileBrowser file selection."""
        # Mock file dialog return
        mock_files = ["/path/to/file1.wav", "/path/to/file2.pdf"]
        mock_dialog.return_value = mock_files
        
        browser = FileBrowser(self.root)
        selected_files = browser.browse_files()
        
        self.assertIsInstance(selected_files, list)
        self.assertEqual(len(selected_files), 2)
        self.assertIsInstance(selected_files[0], Path)
    
    def test_file_browser_selection_management(self):
        """Test FileBrowser selection management."""
        browser = FileBrowser(self.root)
        
        # Test getting selected files (initially empty)
        files = browser.get_selected_files()
        self.assertEqual(len(files), 0)
        
        # Test clearing selection
        browser.clear_selection()
        self.assertEqual(len(browser.selected_files), 0)
    
    def test_result_viewer_initialization(self):
        """Test ResultViewer widget initialization."""
        viewer = ResultViewer(self.root)
        self.assertIsNotNone(viewer)
        self.assertEqual(viewer.parent, self.root)
    
    def test_result_viewer_widget_creation(self):
        """Test ResultViewer widget creation."""
        viewer = ResultViewer(self.root)
        widget = viewer.create_widget()
        
        self.assertIsNotNone(widget)
        self.assertEqual(viewer.frame, widget)
        self.assertIsNotNone(viewer.text_widget)
    
    def test_result_viewer_text_operations(self):
        """Test ResultViewer text operations."""
        viewer = ResultViewer(self.root)
        viewer.create_widget()
        
        test_text = "This is a test text for the result viewer."
        
        # Test displaying text
        viewer.display_text(test_text)
        displayed_text = viewer.get_text().strip()
        self.assertEqual(displayed_text, test_text)
        
        # Test clearing content
        viewer.clear_content()
        cleared_text = viewer.get_text().strip()
        self.assertEqual(cleared_text, "")
    
    def test_result_viewer_highlighting(self):
        """Test ResultViewer text highlighting."""
        viewer = ResultViewer(self.root)
        viewer.create_widget()
        
        # Set some text
        test_text = "This is a sample text with keywords to highlight."
        viewer.display_text(test_text)
        
        # Test highlighting (placeholder implementation)
        viewer.highlight_text("sample")
        # This test verifies the method exists and doesn't crash
        self.assertTrue(True)
    
    def test_widget_parent_child_relationships(self):
        """Test proper parent-child relationships in widgets."""
        # Test AudioRecorder
        recorder = AudioRecorder(self.root)
        self.assertEqual(recorder.parent, self.root)
        
        # Test FileBrowser
        browser = FileBrowser(self.root)
        self.assertEqual(browser.parent, self.root)
        
        # Test ResultViewer
        viewer = ResultViewer(self.root)
        self.assertEqual(viewer.parent, self.root)


if __name__ == "__main__":
    # Run tests with minimal GUI interaction
    unittest.main()
