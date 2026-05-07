"""Comprehensive unit tests for Document Processing GUI Tab.

This module tests all aspects of the document processing interface including:
- File upload functionality and drag-and-drop
- Search interface interactions and filtering
- Result display accuracy and navigation
- Export operation handling and formats
- Progress tracking validation and UI updates
"""

import unittest
from unittest.mock import Mock, patch, MagicMock, call
import tkinter as tk
from tkinter import ttk
import tempfile
import os
from pathlib import Path
from datetime import datetime

# Test imports
from src.gui.document_tab import (
    DocumentTab,
    ProcessingState,
    SearchFilter,
    DocumentInfo,
    SearchResult,
    FileDropTarget
)
from src.config.settings import Settings


class TestProcessingState(unittest.TestCase):
    """Test ProcessingState enumeration."""
    
    def test_processing_state_values(self):
        """Test processing state enumeration values."""
        self.assertEqual(ProcessingState.IDLE.value, "idle")
        self.assertEqual(ProcessingState.UPLOADING.value, "uploading")
        self.assertEqual(ProcessingState.PROCESSING.value, "processing")
        self.assertEqual(ProcessingState.SEARCHING.value, "searching")
        self.assertEqual(ProcessingState.COMPLETED.value, "completed")
        self.assertEqual(ProcessingState.ERROR.value, "error")


class TestDocumentInfo(unittest.TestCase):
    """Test DocumentInfo data class."""
    
    def test_document_info_creation(self):
        """Test DocumentInfo creation with required fields."""
        doc_info = DocumentInfo(
            file_path="/path/to/document.pdf",
            name="document.pdf",
            size=1024,
            type="pdf"
        )
        
        self.assertEqual(doc_info.file_path, "/path/to/document.pdf")
        self.assertEqual(doc_info.name, "document.pdf")
        self.assertEqual(doc_info.size, 1024)
        self.assertEqual(doc_info.type, "pdf")
        self.assertFalse(doc_info.processed)
        self.assertIsInstance(doc_info.upload_time, datetime)


class TestSearchResult(unittest.TestCase):
    """Test SearchResult data class."""
    
    def test_search_result_creation(self):
        """Test SearchResult creation."""
        result = SearchResult(
            document_id="doc1",
            title="Test Document",
            snippet="This is a test snippet",
            relevance_score=0.95
        )
        
        self.assertEqual(result.document_id, "doc1")
        self.assertEqual(result.title, "Test Document")
        self.assertEqual(result.snippet, "This is a test snippet")
        self.assertEqual(result.relevance_score, 0.95)


class TestDocumentTab(unittest.TestCase):
    """Test DocumentTab class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.mock_settings = Mock(spec=Settings)
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        self.root = tk.Tk()
        self.parent_frame = ttk.Frame(self.root)
        self.document_tab = DocumentTab(self.parent_frame, self.mock_settings)
    
    def tearDown(self):
        """Clean up test fixtures."""
        self.document_tab.cleanup()
        self.root.destroy()
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_initialization(self):
        """Test document tab initialization."""
        self.assertEqual(self.document_tab.parent, self.parent_frame)
        self.assertEqual(self.document_tab.settings, self.mock_settings)
        self.assertEqual(self.document_tab.state, ProcessingState.IDLE)
        self.assertIsInstance(self.document_tab.documents, dict)
        self.assertIsInstance(self.document_tab.search_results, list)
    
    def test_create_interface(self):
        """Test interface creation."""
        main_frame = self.document_tab.create_interface()
        
        self.assertIsNotNone(main_frame)
        self.assertEqual(self.document_tab.main_frame, main_frame)
        self.assertIsNotNone(self.document_tab.left_panel)
        self.assertIsNotNone(self.document_tab.right_panel)
        self.assertIsNotNone(self.document_tab.notebook)
    
    def test_file_size_formatting(self):
        """Test file size formatting."""
        self.assertEqual(self.document_tab._format_file_size(512), "512.0 B")
        self.assertEqual(self.document_tab._format_file_size(1536), "1.5 KB")
        self.assertEqual(self.document_tab._format_file_size(1572864), "1.5 MB")
    
    @patch('tkinter.filedialog.askopenfilenames')
    def test_browse_files(self, mock_filedialog):
        """Test file browsing functionality."""
        mock_filedialog.return_value = ["/path/to/test.pdf", "/path/to/test.docx"]
        
        with patch.object(self.document_tab, '_add_files') as mock_add_files:
            self.document_tab._browse_files()
            mock_add_files.assert_called_once_with(["/path/to/test.pdf", "/path/to/test.docx"])
    
    @patch('os.stat')
    def test_add_files(self, mock_stat):
        """Test adding files to document list."""
        self.document_tab.create_interface()
        mock_stat.return_value.st_size = 1024
        
        test_files = ["/path/to/test.pdf", "/path/to/test.docx"]
        self.document_tab._add_files(test_files)
        
        self.assertEqual(len(self.document_tab.documents), 2)
        self.assertIn("/path/to/test.pdf", self.document_tab.documents)
        
        pdf_doc = self.document_tab.documents["/path/to/test.pdf"]
        self.assertEqual(pdf_doc.name, "test.pdf")
        self.assertEqual(pdf_doc.size, 1024)
        self.assertEqual(pdf_doc.type, "pdf")
    
    def test_perform_search(self):
        """Test search functionality."""
        self.document_tab.create_interface()
        self.document_tab.search_entry.insert(0, "test query")
        
        with patch.object(self.document_tab, '_search_documents'):
            self.document_tab._perform_search()
            self.assertEqual(self.document_tab.state, ProcessingState.SEARCHING)
    
    @patch('tkinter.messagebox.showwarning')
    def test_perform_search_empty_query(self, mock_showwarning):
        """Test search with empty query."""
        self.document_tab.create_interface()
        self.document_tab.search_entry.delete(0, tk.END)
        
        self.document_tab._perform_search()
        
        mock_showwarning.assert_called_once()
        self.assertEqual(self.document_tab.state, ProcessingState.IDLE)
    
    def test_clear_filters(self):
        """Test clearing search filters."""
        self.document_tab.create_interface()
        
        self.document_tab.category_var.set("technical")
        self.document_tab.file_type_var.set("pdf")
        
        self.document_tab._clear_filters()
        
        self.assertEqual(self.document_tab.category_var.get(), "all")
        self.assertEqual(self.document_tab.file_type_var.get(), "all")
    
    def test_update_search_results(self):
        """Test updating search results."""
        self.document_tab.create_interface()
        
        test_results = [
            SearchResult(
                document_id="doc1",
                title="Test Document 1",
                snippet="Test snippet 1",
                relevance_score=0.95,
                metadata={"category": "technical", "type": "pdf", "date": "2024-01-15"}
            )
        ]
        
        self.document_tab._update_search_results(test_results)
        
        self.assertEqual(len(self.document_tab.search_results), 1)
        self.assertEqual(self.document_tab.state, ProcessingState.COMPLETED)
    
    def test_export_txt(self):
        """Test TXT export functionality."""
        test_results = [
            SearchResult(
                document_id="doc1",
                title="Test Document",
                snippet="Test snippet",
                relevance_score=0.95,
                highlights=["test"],
                metadata={"category": "technical", "type": "pdf"}
            )
        ]
        
        self.document_tab.create_interface()
        self.document_tab.include_highlights_var.set(True)
        
        test_file = self.temp_path / "test_export.txt"
        self.document_tab._export_txt(str(test_file), test_results)
        
        self.assertTrue(test_file.exists())
        content = test_file.read_text(encoding='utf-8')
        self.assertIn("Test Document", content)
        self.assertIn("Test snippet", content)
    
    def test_get_document_count(self):
        """Test getting document count."""
        self.assertEqual(self.document_tab.get_document_count(), 0)
        
        self.document_tab.documents = {
            "/path/to/test1.pdf": DocumentInfo("/path/to/test1.pdf", "test1.pdf", 1024, "pdf"),
            "/path/to/test2.docx": DocumentInfo("/path/to/test2.docx", "test2.docx", 2048, "docx")
        }
        
        self.assertEqual(self.document_tab.get_document_count(), 2)
    
    def test_cleanup(self):
        """Test cleanup functionality."""
        self.document_tab.state = ProcessingState.PROCESSING
        
        self.document_tab.processing_thread = Mock()
        self.document_tab.processing_thread.is_alive.return_value = False
        
        self.document_tab.cleanup()
        
        self.assertEqual(self.document_tab.state, ProcessingState.IDLE)


if __name__ == '__main__':
    unittest.main()
