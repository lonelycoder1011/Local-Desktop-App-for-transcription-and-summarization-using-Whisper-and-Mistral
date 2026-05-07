"""Unit tests for Results Viewer Component.

This module contains comprehensive tests for the ResultViewer widget including:
- Rich text display and content management
- Advanced search and highlighting functionality
- Find and replace operations with regex support
- Content editing capabilities and view modes
- Export functionality and file operations
- Syntax highlighting and content type detection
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

from gui.components.result_viewer import (
    ResultViewer, ContentType, HighlightType, ViewMode
)


class TestContentType(unittest.TestCase):
    """Test ContentType enum."""
    
    def test_content_type_values(self):
        """Test content type enum values."""
        self.assertEqual(ContentType.PLAIN_TEXT.value, "text")
        self.assertEqual(ContentType.JSON.value, "json")
        self.assertEqual(ContentType.XML.value, "xml")
        self.assertEqual(ContentType.HTML.value, "html")
        self.assertEqual(ContentType.MARKDOWN.value, "markdown")
        self.assertEqual(ContentType.PYTHON.value, "python")
        self.assertEqual(ContentType.JAVASCRIPT.value, "javascript")
        self.assertEqual(ContentType.CSS.value, "css")
        self.assertEqual(ContentType.SQL.value, "sql")
        self.assertEqual(ContentType.LOG.value, "log")


class TestHighlightType(unittest.TestCase):
    """Test HighlightType enum."""
    
    def test_highlight_type_values(self):
        """Test highlight type enum values."""
        self.assertEqual(HighlightType.SEARCH_MATCH.value, "search_match")
        self.assertEqual(HighlightType.KEYWORD.value, "keyword")
        self.assertEqual(HighlightType.ERROR.value, "error")
        self.assertEqual(HighlightType.WARNING.value, "warning")
        self.assertEqual(HighlightType.INFO.value, "info")
        self.assertEqual(HighlightType.SUCCESS.value, "success")


class TestViewMode(unittest.TestCase):
    """Test ViewMode enum."""
    
    def test_view_mode_values(self):
        """Test view mode enum values."""
        self.assertEqual(ViewMode.EDIT.value, "edit")
        self.assertEqual(ViewMode.READ_ONLY.value, "read_only")
        self.assertEqual(ViewMode.PREVIEW.value, "preview")
        self.assertEqual(ViewMode.COMPARISON.value, "comparison")


class TestResultViewer(unittest.TestCase):
    """Test ResultViewer widget functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()  # Hide window during tests
        
        # Create temporary directory for test files
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        # Create test files
        self.test_files = {
            "test.txt": "This is a test file with some content.\nSecond line here.",
            "test.json": '{"key": "value", "number": 42}',
            "test.html": "<html><body><h1>Test</h1></body></html>",
            "test.py": "def hello():\n    print('Hello, World!')"
        }
        
        for filename, content in self.test_files.items():
            file_path = self.temp_path / filename
            file_path.write_text(content, encoding='utf-8')
        
        # Create result viewer instance
        self.result_viewer = ResultViewer(self.root)
    
    def tearDown(self):
        """Clean up test fixtures."""
        try:
            # Cleanup result viewer
            if hasattr(self.result_viewer, 'cleanup'):
                self.result_viewer.cleanup()
            
            # Remove temporary files
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
            
            # Destroy root window
            self.root.destroy()
        except Exception:
            pass
    
    def test_initialization(self):
        """Test result viewer initialization."""
        self.assertIsNotNone(self.result_viewer.parent)
        self.assertEqual(self.result_viewer.content_type, ContentType.PLAIN_TEXT)
        self.assertEqual(self.result_viewer.view_mode, ViewMode.EDIT)
        self.assertEqual(self.result_viewer.current_content, "")
        self.assertEqual(self.result_viewer.original_content, "")
        self.assertFalse(self.result_viewer.is_modified)
        self.assertIsNone(self.result_viewer.current_file_path)
        self.assertEqual(self.result_viewer.search_term, "")
        self.assertEqual(self.result_viewer.search_matches, [])
        self.assertEqual(self.result_viewer.current_match_index, -1)
    
    def test_create_widget(self):
        """Test widget creation."""
        frame = self.result_viewer.create_widget()
        
        self.assertIsInstance(frame, ttk.Frame)
        self.assertIsNotNone(self.result_viewer.frame)
        self.assertIsNotNone(self.result_viewer.text_widget)
        self.assertIsNotNone(self.result_viewer.toolbar_frame)
        self.assertIsNotNone(self.result_viewer.status_frame)
        self.assertIsNotNone(self.result_viewer.find_frame)
    
    def test_display_content(self):
        """Test content display functionality."""
        self.result_viewer.create_widget()
        
        test_content = "This is test content for display."
        self.result_viewer.display_content(test_content)
        
        displayed_content = self.result_viewer.get_content()
        self.assertEqual(displayed_content, test_content)
        self.assertEqual(self.result_viewer.current_content, test_content)
        self.assertEqual(self.result_viewer.original_content, test_content)
        self.assertFalse(self.result_viewer.is_modified)
    
    def test_display_content_with_type(self):
        """Test content display with content type."""
        self.result_viewer.create_widget()
        
        json_content = '{"key": "value"}'
        self.result_viewer.display_content(json_content, ContentType.JSON)
        
        self.assertEqual(self.result_viewer.get_content(), json_content)
        self.assertEqual(self.result_viewer.content_type, ContentType.JSON)
    
    def test_clear_content(self):
        """Test content clearing."""
        self.result_viewer.create_widget()
        
        # Add some content first
        self.result_viewer.display_content("Test content")
        self.assertNotEqual(self.result_viewer.get_content(), "")
        
        # Clear content
        self.result_viewer.clear_content()
        self.assertEqual(self.result_viewer.get_content(), "")
        self.assertEqual(self.result_viewer.current_content, "")
        self.assertFalse(self.result_viewer.is_modified)
    
    def test_content_modification_tracking(self):
        """Test content modification tracking."""
        self.result_viewer.create_widget()
        
        # Initial state
        self.assertFalse(self.result_viewer.is_content_modified())
        
        # Display content
        original_content = "Original content"
        self.result_viewer.display_content(original_content)
        self.assertFalse(self.result_viewer.is_content_modified())
        
        # Modify content
        self.result_viewer.text_widget.insert(tk.END, " modified")
        self.result_viewer._on_content_change()
        self.assertTrue(self.result_viewer.is_content_modified())
    
    def test_highlight_text(self):
        """Test text highlighting functionality."""
        self.result_viewer.create_widget()
        
        content = "This is a test with multiple test words."
        self.result_viewer.display_content(content)
        
        # Highlight specific text
        self.result_viewer.highlight_text("test", HighlightType.KEYWORD)
        
        # Check that highlights were applied
        tags = self.result_viewer.text_widget.tag_names()
        self.assertIn(HighlightType.KEYWORD.value, tags)
    
    def test_remove_highlights(self):
        """Test highlight removal."""
        self.result_viewer.create_widget()
        
        content = "Test content with highlights"
        self.result_viewer.display_content(content)
        
        # Add highlights
        self.result_viewer.highlight_text("Test", HighlightType.KEYWORD)
        self.result_viewer.highlight_text("content", HighlightType.INFO)
        
        # Remove specific highlight type
        self.result_viewer.remove_highlights(HighlightType.KEYWORD)
        
        # Remove all highlights
        self.result_viewer.remove_highlights()
    
    def test_find_text(self):
        """Test text finding functionality."""
        self.result_viewer.create_widget()
        
        content = "This is a test. This test has multiple test words."
        self.result_viewer.display_content(content)
        
        # Find text
        matches = self.result_viewer.find_text("test")
        self.assertEqual(matches, 3)  # Should find 3 occurrences
        
        # Case sensitive search
        matches = self.result_viewer.find_text("Test", case_sensitive=True)
        self.assertEqual(matches, 0)  # Should find 0 occurrences (capital T)
        
        # Case insensitive search
        matches = self.result_viewer.find_text("TEST", case_sensitive=False)
        self.assertEqual(matches, 3)  # Should find 3 occurrences
    
    def test_find_text_regex(self):
        """Test regex text finding."""
        self.result_viewer.create_widget()
        
        content = "Email: test@example.com and user@domain.org"
        self.result_viewer.display_content(content)
        
        # Regex search for emails
        matches = self.result_viewer.find_text(r'\w+@\w+\.\w+', regex=True)
        self.assertEqual(matches, 2)  # Should find 2 email addresses
    
    def test_replace_text(self):
        """Test text replacement functionality."""
        self.result_viewer.create_widget()
        
        content = "This is a test. This test is good."
        self.result_viewer.display_content(content)
        
        # Replace single occurrence
        replaced = self.result_viewer.replace_text("test", "example", replace_all=False)
        self.assertEqual(replaced, 1)
        
        # Replace all occurrences
        self.result_viewer.display_content(content)  # Reset content
        replaced = self.result_viewer.replace_text("test", "example", replace_all=True)
        self.assertEqual(replaced, 2)
        
        # Verify replacement
        new_content = self.result_viewer.get_content()
        self.assertIn("example", new_content)
        self.assertNotIn("test", new_content)
    
    def test_view_mode_changes(self):
        """Test view mode changes."""
        self.result_viewer.create_widget()
        
        # Test edit mode (default)
        self.assertEqual(self.result_viewer.view_mode, ViewMode.EDIT)
        
        # Test read-only mode
        self.result_viewer.set_view_mode(ViewMode.READ_ONLY)
        self.assertEqual(self.result_viewer.view_mode, ViewMode.READ_ONLY)
        
        # Test preview mode
        self.result_viewer.set_view_mode(ViewMode.PREVIEW)
        self.assertEqual(self.result_viewer.view_mode, ViewMode.PREVIEW)
    
    def test_content_type_changes(self):
        """Test content type changes."""
        self.result_viewer.create_widget()
        
        # Test default type
        self.assertEqual(self.result_viewer.content_type, ContentType.PLAIN_TEXT)
        
        # Test JSON type
        self.result_viewer.set_content_type(ContentType.JSON)
        self.assertEqual(self.result_viewer.content_type, ContentType.JSON)
        
        # Test Python type
        self.result_viewer.set_content_type(ContentType.PYTHON)
        self.assertEqual(self.result_viewer.content_type, ContentType.PYTHON)
    
    def test_font_size_changes(self):
        """Test font size changes."""
        self.result_viewer.create_widget()
        
        # Test default font size
        self.assertEqual(self.result_viewer.current_font_size, 11)
        
        # Test valid font size change
        self.result_viewer.set_font_size(14)
        self.assertEqual(self.result_viewer.current_font_size, 14)
        
        # Test invalid font size (too small)
        self.result_viewer.set_font_size(5)
        self.assertEqual(self.result_viewer.current_font_size, 14)  # Should remain unchanged
        
        # Test invalid font size (too large)
        self.result_viewer.set_font_size(30)
        self.assertEqual(self.result_viewer.current_font_size, 14)  # Should remain unchanged
    
    def test_auto_detect_content_type(self):
        """Test automatic content type detection."""
        self.result_viewer.create_widget()
        
        test_cases = [
            ("test.json", ContentType.JSON),
            ("test.py", ContentType.PYTHON),
            ("test.html", ContentType.HTML),
            ("test.xml", ContentType.XML),
            ("test.md", ContentType.MARKDOWN),
            ("test.js", ContentType.JAVASCRIPT),
            ("test.css", ContentType.CSS),
            ("test.sql", ContentType.SQL),
            ("test.log", ContentType.LOG),
        ]
        
        for filename, expected_type in test_cases:
            self.result_viewer._auto_detect_content_type(filename)
            self.assertEqual(self.result_viewer.content_type, expected_type)
    
    @patch('tkinter.filedialog.askopenfilename')
    def test_open_file(self, mock_dialog):
        """Test file opening functionality."""
        self.result_viewer.create_widget()
        
        # Mock file dialog
        test_file = self.temp_path / "test.txt"
        mock_dialog.return_value = str(test_file)
        
        # Test opening file
        self.result_viewer._open_file()
        
        # Verify file was loaded
        self.assertEqual(self.result_viewer.get_content(), self.test_files["test.txt"])
        self.assertEqual(self.result_viewer.current_file_path, test_file)
        self.assertFalse(self.result_viewer.is_modified)
        
        # Verify dialog was called
        mock_dialog.assert_called_once()
    
    @patch('tkinter.filedialog.asksaveasfilename')
    def test_save_file_as(self, mock_dialog):
        """Test save file as functionality."""
        self.result_viewer.create_widget()
        
        # Set up content
        test_content = "Content to save"
        self.result_viewer.display_content(test_content)
        
        # Mock file dialog
        save_path = self.temp_path / "saved.txt"
        mock_dialog.return_value = str(save_path)
        
        # Test saving file
        self.result_viewer._save_file_as()
        
        # Verify file was saved
        self.assertTrue(save_path.exists())
        self.assertEqual(save_path.read_text(encoding='utf-8'), test_content)
        self.assertEqual(self.result_viewer.current_file_path, save_path)
        self.assertFalse(self.result_viewer.is_modified)
        
        # Verify dialog was called
        mock_dialog.assert_called_once()
    
    def test_callbacks(self):
        """Test callback functionality."""
        self.result_viewer.create_widget()
        
        # Test content changed callback
        content_callback = Mock()
        export_callback = Mock()
        
        self.result_viewer.set_callbacks(
            content_changed=content_callback,
            export=export_callback
        )
        
        # Trigger content change
        self.result_viewer.display_content("Test content")
        self.result_viewer.text_widget.insert(tk.END, " modified")
        self.result_viewer._on_content_change()
        
        # Verify callback was called
        content_callback.assert_called()
        
        # Test export callback
        self.result_viewer._export_content()
        export_callback.assert_called_once()
    
    def test_selection_operations(self):
        """Test text selection operations."""
        self.result_viewer.create_widget()
        
        content = "This is test content for selection."
        self.result_viewer.display_content(content)
        
        # Simulate text selection
        self.result_viewer.text_widget.tag_add(tk.SEL, "1.0", "1.4")  # Select "This"
        
        # Test getting selection (would normally work with actual selection)
        # Note: In unit tests, selection might not work as expected
        selection = self.result_viewer.get_selection()
        # Just verify the method doesn't crash
        self.assertIsInstance(selection, str)
    
    def test_undo_redo_operations(self):
        """Test undo and redo operations."""
        self.result_viewer.create_widget()
        
        # Add initial content
        self.result_viewer.display_content("Initial content")
        
        # Make a change
        self.result_viewer.text_widget.insert(tk.END, " modified")
        
        # Test undo
        self.result_viewer._undo()
        
        # Test redo
        self.result_viewer._redo()
        
        # Just verify methods don't crash
        # Actual undo/redo behavior depends on Tkinter's internal state
    
    def test_search_navigation(self):
        """Test search result navigation."""
        self.result_viewer.create_widget()
        
        content = "test one test two test three"
        self.result_viewer.display_content(content)
        
        # Perform search
        matches = self.result_viewer.find_text("test")
        self.assertEqual(matches, 3)
        
        # Test navigation
        self.assertEqual(self.result_viewer.current_match_index, 0)
        
        # Navigate to next match
        self.result_viewer._find_next()
        self.assertEqual(self.result_viewer.current_match_index, 1)
        
        # Navigate to previous match
        self.result_viewer._find_previous()
        self.assertEqual(self.result_viewer.current_match_index, 0)
    
    def test_cleanup(self):
        """Test cleanup functionality."""
        self.result_viewer.create_widget()
        
        # Add content and highlights
        self.result_viewer.display_content("Test content")
        self.result_viewer.highlight_text("Test", HighlightType.KEYWORD)
        self.result_viewer.find_text("content")
        
        # Test cleanup
        self.result_viewer.cleanup()
        
        # Verify state is reset
        self.assertEqual(self.result_viewer.get_content(), "")
        self.assertEqual(self.result_viewer.search_matches, [])
        self.assertEqual(self.result_viewer.current_match_index, -1)
        self.assertFalse(self.result_viewer.is_modified)


class TestResultViewerIntegration(unittest.TestCase):
    """Integration tests for ResultViewer component."""
    
    def setUp(self):
        """Set up integration test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()
        
        # Create temporary test environment
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        # Create test files with different content types
        self.test_files = {
            "sample.json": {
                "content": '{\n  "name": "test",\n  "value": 42,\n  "active": true\n}',
                "type": ContentType.JSON
            },
            "sample.py": {
                "content": 'def calculate(x, y):\n    """Calculate sum."""\n    return x + y\n\nresult = calculate(5, 3)',
                "type": ContentType.PYTHON
            },
            "sample.html": {
                "content": '<!DOCTYPE html>\n<html>\n<head>\n    <title>Test</title>\n</head>\n<body>\n    <h1>Hello World</h1>\n</body>\n</html>',
                "type": ContentType.HTML
            }
        }
        
        for filename, data in self.test_files.items():
            file_path = self.temp_path / filename
            file_path.write_text(data["content"], encoding='utf-8')
        
        self.result_viewer = ResultViewer(self.root)
    
    def tearDown(self):
        """Clean up integration test fixtures."""
        try:
            self.result_viewer.cleanup()
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
            self.root.destroy()
        except Exception:
            pass
    
    def test_full_workflow(self):
        """Test complete result viewer workflow."""
        # Create widget
        widget = self.result_viewer.create_widget()
        self.assertIsNotNone(widget)
        
        # Display content
        json_content = self.test_files["sample.json"]["content"]
        self.result_viewer.display_content(json_content, ContentType.JSON)
        
        # Verify content and type
        self.assertEqual(self.result_viewer.get_content(), json_content)
        self.assertEqual(self.result_viewer.content_type, ContentType.JSON)
        
        # Perform search
        matches = self.result_viewer.find_text("test")
        self.assertGreater(matches, 0)
        
        # Highlight keywords
        self.result_viewer.highlight_text("name", HighlightType.KEYWORD)
        self.result_viewer.highlight_text("value", HighlightType.INFO)
        
        # Change view mode
        self.result_viewer.set_view_mode(ViewMode.READ_ONLY)
        self.assertEqual(self.result_viewer.view_mode, ViewMode.READ_ONLY)
        
        # Change font size
        self.result_viewer.set_font_size(14)
        self.assertEqual(self.result_viewer.current_font_size, 14)
    
    def test_content_type_detection_workflow(self):
        """Test content type detection across different file types."""
        self.result_viewer.create_widget()
        
        for filename, data in self.test_files.items():
            # Auto-detect content type
            self.result_viewer._auto_detect_content_type(filename)
            
            # Verify correct type was detected
            self.assertEqual(self.result_viewer.content_type, data["type"])
            
            # Display content
            self.result_viewer.display_content(data["content"])
            
            # Verify content was loaded
            self.assertEqual(self.result_viewer.get_content(), data["content"])
    
    def test_search_and_replace_workflow(self):
        """Test search and replace workflow."""
        self.result_viewer.create_widget()
        
        # Use Python content for testing
        python_content = self.test_files["sample.py"]["content"]
        self.result_viewer.display_content(python_content)
        
        # Search for function names
        matches = self.result_viewer.find_text("calculate")
        self.assertEqual(matches, 2)  # Function definition and call
        
        # Replace function name
        replaced = self.result_viewer.replace_text("calculate", "compute", replace_all=True)
        self.assertEqual(replaced, 2)
        
        # Verify replacement
        new_content = self.result_viewer.get_content()
        self.assertIn("compute", new_content)
        self.assertNotIn("calculate", new_content)
        
        # Test regex search
        self.result_viewer.display_content(python_content)  # Reset
        matches = self.result_viewer.find_text(r'def \w+', regex=True)
        self.assertEqual(matches, 1)  # Should find function definition
    
    def test_error_handling(self):
        """Test error handling in various scenarios."""
        self.result_viewer.create_widget()
        
        # Test with invalid regex
        self.result_viewer.display_content("Test content")
        matches = self.result_viewer.find_text("[invalid", regex=True)
        # Should handle regex error gracefully
        self.assertEqual(matches, 0)
        
        # Test with empty content
        self.result_viewer.clear_content()
        matches = self.result_viewer.find_text("test")
        self.assertEqual(matches, 0)
        
        # Test operations on empty widget
        empty_viewer = ResultViewer(self.root)
        empty_viewer.highlight_text("test")  # Should not crash
        empty_viewer.clear_content()  # Should not crash
        content = empty_viewer.get_content()
        self.assertEqual(content, "")


if __name__ == '__main__':
    # Run tests
    unittest.main(verbosity=2)
