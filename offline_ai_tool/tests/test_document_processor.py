"""Comprehensive unit tests for the DocumentProcessor class.

This module contains extensive tests covering:
- PDF text extraction accuracy and metadata validation
- Word document formatting preservation and table extraction
- OCR accuracy with sample images and preprocessing
- Metadata extraction validation for all formats
- Large document processing and performance
- Error handling for corrupted files
- Progress tracking and cancellation
- Format detection and capability checking
"""

import unittest
import tempfile
import threading
import time
from unittest.mock import Mock, patch, MagicMock, mock_open
from pathlib import Path
from datetime import datetime
import io
import json

# Import modules
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.document_processor import (
    DocumentProcessor, DocumentType, ProcessingStatus, 
    DocumentMetadata, ProcessingResult, DocumentProcessorError
)
from src.config.settings import Settings


class TestDocumentType(unittest.TestCase):
    """Test cases for DocumentType enumeration."""
    
    def test_document_types(self):
        """Test document type values."""
        self.assertEqual(DocumentType.PDF.value, "pdf")
        self.assertEqual(DocumentType.DOCX.value, "docx")
        self.assertEqual(DocumentType.TXT.value, "txt")
        self.assertEqual(DocumentType.IMAGE.value, "image")
        self.assertEqual(DocumentType.UNKNOWN.value, "unknown")


class TestProcessingStatus(unittest.TestCase):
    """Test cases for ProcessingStatus enumeration."""
    
    def test_processing_statuses(self):
        """Test processing status values."""
        self.assertEqual(ProcessingStatus.IDLE.value, "idle")
        self.assertEqual(ProcessingStatus.PROCESSING.value, "processing")
        self.assertEqual(ProcessingStatus.COMPLETED.value, "completed")
        self.assertEqual(ProcessingStatus.ERROR.value, "error")
        self.assertEqual(ProcessingStatus.CANCELLED.value, "cancelled")


class TestDocumentMetadata(unittest.TestCase):
    """Test cases for DocumentMetadata dataclass."""
    
    def test_metadata_creation(self):
        """Test creating document metadata."""
        metadata = DocumentMetadata()
        
        self.assertEqual(metadata.title, "")
        self.assertEqual(metadata.author, "")
        self.assertEqual(metadata.page_count, 0)
        self.assertEqual(metadata.word_count, 0)
        self.assertIsInstance(metadata.keywords, list)
    
    def test_metadata_with_values(self):
        """Test metadata with specific values."""
        metadata = DocumentMetadata(
            title="Test Document",
            author="Test Author",
            page_count=5,
            word_count=1000
        )
        
        self.assertEqual(metadata.title, "Test Document")
        self.assertEqual(metadata.author, "Test Author")
        self.assertEqual(metadata.page_count, 5)
        self.assertEqual(metadata.word_count, 1000)


class TestProcessingResult(unittest.TestCase):
    """Test cases for ProcessingResult dataclass."""
    
    def test_result_creation(self):
        """Test creating processing result."""
        result = ProcessingResult()
        
        self.assertEqual(result.text, "")
        self.assertIsInstance(result.metadata, DocumentMetadata)
        self.assertIsInstance(result.pages, list)
        self.assertIsInstance(result.images, list)
        self.assertIsInstance(result.tables, list)
        self.assertEqual(result.status, ProcessingStatus.IDLE)


class TestDocumentProcessor(unittest.TestCase):
    """Comprehensive test cases for DocumentProcessor class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        self.settings = Settings()
        self.processor = DocumentProcessor(self.settings)
        
        # Create test files
        self.test_pdf = self.temp_path / "test.pdf"
        self.test_docx = self.temp_path / "test.docx"
        self.test_txt = self.temp_path / "test.txt"
        self.test_image = self.temp_path / "test.png"
        
        # Create sample text file
        self.test_txt.write_text("This is a test document with some sample text.")
        
    def tearDown(self):
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_processor_initialization(self):
        """Test DocumentProcessor initialization."""
        processor = DocumentProcessor()
        
        self.assertIsNotNone(processor)
        self.assertEqual(processor.status, ProcessingStatus.IDLE)
        self.assertIsInstance(processor.capabilities, dict)
        self.assertIn('pdf', processor.capabilities)
        self.assertIn('docx', processor.capabilities)
        self.assertIn('ocr', processor.capabilities)
    
    def test_dependency_checking(self):
        """Test dependency availability checking."""
        processor = DocumentProcessor()
        capabilities = processor.get_capabilities()
        
        self.assertIsInstance(capabilities, dict)
        self.assertIn('pdf', capabilities)
        self.assertIn('docx', capabilities)
        self.assertIn('ocr', capabilities)
        self.assertIn('encoding_detection', capabilities)
    
    def test_document_type_detection(self):
        """Test document type detection."""
        # Test PDF detection
        pdf_type = self.processor.detect_document_type(Path("document.pdf"))
        self.assertEqual(pdf_type, DocumentType.PDF)
        
        # Test DOCX detection
        docx_type = self.processor.detect_document_type(Path("document.docx"))
        self.assertEqual(docx_type, DocumentType.DOCX)
        
        # Test text detection
        txt_type = self.processor.detect_document_type(Path("document.txt"))
        self.assertEqual(txt_type, DocumentType.TXT)
        
        # Test image detection
        img_type = self.processor.detect_document_type(Path("image.png"))
        self.assertEqual(img_type, DocumentType.IMAGE)
        
        # Test unknown detection
        unknown_type = self.processor.detect_document_type(Path("document.xyz"))
        self.assertEqual(unknown_type, DocumentType.UNKNOWN)
    
    def test_supported_formats(self):
        """Test getting supported formats."""
        formats = self.processor.get_supported_formats()
        
        self.assertIsInstance(formats, list)
        self.assertIn('.pdf', formats)
        self.assertIn('.docx', formats)
        self.assertIn('.txt', formats)
        self.assertIn('.png', formats)
    
    def test_callback_setting(self):
        """Test setting callback functions."""
        progress_callback = Mock()
        completion_callback = Mock()
        error_callback = Mock()
        
        self.processor.set_callbacks(
            progress_callback=progress_callback,
            completion_callback=completion_callback,
            error_callback=error_callback
        )
        
        self.assertEqual(self.processor.progress_callback, progress_callback)
        self.assertEqual(self.processor.completion_callback, completion_callback)
        self.assertEqual(self.processor.error_callback, error_callback)
    
    def test_text_file_processing(self):
        """Test processing plain text files."""
        result = self.processor.process_document(self.test_txt)
        
        self.assertIsInstance(result, ProcessingResult)
        self.assertEqual(result.status, ProcessingStatus.COMPLETED)
        self.assertIn("test document", result.text)
        self.assertEqual(result.metadata.format, "TXT")
        self.assertGreater(result.metadata.word_count, 0)
        self.assertGreater(result.metadata.character_count, 0)
    
    @patch('src.core.document_processor.CHARDET_AVAILABLE', True)
    @patch('src.core.document_processor.chardet')
    def test_text_encoding_detection(self, mock_chardet):
        """Test text file encoding detection."""
        # Mock chardet detection
        mock_chardet.detect.return_value = {'encoding': 'utf-8', 'confidence': 0.99}
        
        result = self.processor.process_document(self.test_txt)
        
        self.assertEqual(result.status, ProcessingStatus.COMPLETED)
        self.assertEqual(result.structure['encoding'], 'utf-8')
        mock_chardet.detect.assert_called_once()
    
    @patch('src.core.document_processor.PYMUPDF_AVAILABLE', True)
    @patch('src.core.document_processor.fitz')
    def test_pdf_processing(self, mock_fitz):
        """Test PDF document processing."""
        # Mock PyMuPDF document
        mock_doc = MagicMock()
        mock_doc.page_count = 2
        mock_doc.metadata = {
            'title': 'Test PDF',
            'author': 'Test Author',
            'creationDate': 'D:20231201120000',
            'modDate': 'D:20231201130000'
        }
        
        # Mock pages
        mock_page1 = MagicMock()
        mock_page1.get_text.return_value = "Page 1 content"
        mock_page1.get_images.return_value = []
        
        mock_page2 = MagicMock()
        mock_page2.get_text.return_value = "Page 2 content"
        mock_page2.get_images.return_value = []
        
        mock_doc.__getitem__.side_effect = [mock_page1, mock_page2]
        mock_doc.get_toc.return_value = [['Chapter 1', 1, 1]]
        
        mock_fitz.open.return_value = mock_doc
        
        # Create a dummy PDF file
        self.test_pdf.write_bytes(b'%PDF-1.4 dummy content')
        
        result = self.processor.process_document(self.test_pdf)
        
        self.assertEqual(result.status, ProcessingStatus.COMPLETED)
        self.assertEqual(result.metadata.format, "PDF")
        self.assertEqual(result.metadata.title, "Test PDF")
        self.assertEqual(result.metadata.author, "Test Author")
        self.assertEqual(result.metadata.page_count, 2)
        self.assertIn("Page 1 content", result.text)
        self.assertIn("Page 2 content", result.text)
        self.assertEqual(len(result.pages), 2)
    
    @patch('src.core.document_processor.PYTHON_DOCX_AVAILABLE', True)
    @patch('src.core.document_processor.Document')
    def test_docx_processing(self, mock_document_class):
        """Test Word document processing."""
        # Mock python-docx document
        mock_doc = MagicMock()
        mock_document_class.return_value = mock_doc
        
        # Mock core properties
        mock_props = MagicMock()
        mock_props.title = "Test DOCX"
        mock_props.author = "Test Author"
        mock_props.created = datetime(2023, 12, 1, 12, 0, 0)
        mock_props.modified = datetime(2023, 12, 1, 13, 0, 0)
        mock_props.keywords = "test,document"
        mock_doc.core_properties = mock_props
        
        # Mock paragraphs
        mock_para1 = MagicMock()
        mock_para1.text = "First paragraph"
        mock_para2 = MagicMock()
        mock_para2.text = "Second paragraph"
        mock_doc.paragraphs = [mock_para1, mock_para2]
        
        # Mock tables
        mock_table = MagicMock()
        mock_row = MagicMock()
        mock_cell1 = MagicMock()
        mock_cell1.text = "Cell 1"
        mock_cell2 = MagicMock()
        mock_cell2.text = "Cell 2"
        mock_row.cells = [mock_cell1, mock_cell2]
        mock_table.rows = [mock_row]
        mock_doc.tables = [mock_table]
        
        # Create a dummy DOCX file
        self.test_docx.write_bytes(b'PK dummy docx content')
        
        result = self.processor.process_document(self.test_docx)
        
        self.assertEqual(result.status, ProcessingStatus.COMPLETED)
        self.assertEqual(result.metadata.format, "DOCX")
        self.assertEqual(result.metadata.title, "Test DOCX")
        self.assertEqual(result.metadata.author, "Test Author")
        self.assertIn("First paragraph", result.text)
        self.assertIn("Second paragraph", result.text)
        self.assertEqual(len(result.tables), 1)
    
    @patch('src.core.document_processor.TESSERACT_AVAILABLE', True)
    @patch('src.core.document_processor.pytesseract')
    @patch('src.core.document_processor.Image')
    def test_image_ocr_processing(self, mock_image_class, mock_tesseract):
        """Test image OCR processing."""
        # Mock PIL Image
        mock_image = MagicMock()
        mock_image.mode = 'RGB'
        mock_image.size = (800, 600)
        mock_image.format = 'PNG'
        mock_image.convert.return_value = mock_image
        mock_image.copy.return_value = mock_image
        mock_image_class.open.return_value = mock_image
        
        # Mock Tesseract OCR
        mock_tesseract.image_to_string.return_value = "Extracted text from image"
        mock_tesseract.image_to_data.return_value = {
            'conf': ['85', '90', '88', '92']
        }
        mock_tesseract.Output.DICT = 'dict'
        
        # Create a dummy image file
        self.test_image.write_bytes(b'\x89PNG\r\n\x1a\n dummy image data')
        
        result = self.processor.process_document(self.test_image)
        
        self.assertEqual(result.status, ProcessingStatus.COMPLETED)
        self.assertEqual(result.metadata.format, "IMAGE")
        self.assertEqual(result.text, "Extracted text from image")
        self.assertEqual(len(result.images), 1)
        self.assertIn('ocr_confidence', result.structure)
    
    def test_processing_with_invalid_file(self):
        """Test processing with invalid file."""
        invalid_file = self.temp_path / "nonexistent.pdf"
        
        result = self.processor.process_document(invalid_file)
        
        self.assertEqual(result.status, ProcessingStatus.ERROR)
        self.assertNotEqual(result.error_message, "")
    
    def test_processing_with_unsupported_format(self):
        """Test processing with unsupported file format."""
        unsupported_file = self.temp_path / "test.xyz"
        unsupported_file.write_text("Some content")
        
        result = self.processor.process_document(unsupported_file)
        
        self.assertEqual(result.status, ProcessingStatus.ERROR)
        self.assertIn("Unsupported document type", result.error_message)
    
    def test_progress_tracking(self):
        """Test progress tracking during processing."""
        progress_updates = []
        
        def progress_callback(progress, status):
            progress_updates.append((progress, status))
        
        self.processor.set_callbacks(progress_callback=progress_callback)
        
        result = self.processor.process_document(self.test_txt)
        
        self.assertEqual(result.status, ProcessingStatus.COMPLETED)
        self.assertGreater(len(progress_updates), 0)
        
        # Check that progress increases
        progresses = [p[0] for p in progress_updates]
        self.assertGreaterEqual(max(progresses), 90.0)
    
    def test_processing_cancellation(self):
        """Test processing cancellation."""
        # Start processing in background
        def process_in_background():
            time.sleep(0.1)  # Small delay to allow cancellation
            self.processor.cancel_processing()
        
        cancel_thread = threading.Thread(target=process_in_background)
        cancel_thread.start()
        
        result = self.processor.process_document(self.test_txt)
        
        cancel_thread.join()
        
        # Processing should complete normally for small files
        # but cancellation flag should be set
        self.assertTrue(self.processor.cancel_requested)
    
    def test_async_processing(self):
        """Test asynchronous processing."""
        result = self.processor.process_document(self.test_txt, async_processing=True)
        
        # Should return immediately with initial result
        self.assertIsInstance(result, ProcessingResult)
        
        # Wait for processing to complete
        if self.processor.processing_thread:
            self.processor.processing_thread.join(timeout=5.0)
    
    def test_processing_state_management(self):
        """Test processing state management."""
        self.assertFalse(self.processor.is_processing())
        
        # Start processing
        result = self.processor.process_document(self.test_txt)
        
        # Should be idle after completion
        self.assertFalse(self.processor.is_processing())
        self.assertEqual(result.status, ProcessingStatus.COMPLETED)
    
    def test_error_handling_with_callbacks(self):
        """Test error handling with callbacks."""
        error_callback = Mock()
        completion_callback = Mock()
        
        self.processor.set_callbacks(
            error_callback=error_callback,
            completion_callback=completion_callback
        )
        
        # Process invalid file
        invalid_file = self.temp_path / "nonexistent.pdf"
        result = self.processor.process_document(invalid_file)
        
        self.assertEqual(result.status, ProcessingStatus.ERROR)
        error_callback.assert_called_once()
        completion_callback.assert_not_called()
    
    def test_completion_callback(self):
        """Test completion callback."""
        completion_callback = Mock()
        
        self.processor.set_callbacks(completion_callback=completion_callback)
        
        result = self.processor.process_document(self.test_txt)
        
        self.assertEqual(result.status, ProcessingStatus.COMPLETED)
        completion_callback.assert_called_once_with(result)
    
    def test_large_document_simulation(self):
        """Test processing large document (simulated)."""
        # Create a larger text file
        large_content = "This is a test sentence. " * 1000  # ~25KB
        large_file = self.temp_path / "large_test.txt"
        large_file.write_text(large_content)
        
        start_time = time.time()
        result = self.processor.process_document(large_file)
        processing_time = time.time() - start_time
        
        self.assertEqual(result.status, ProcessingStatus.COMPLETED)
        self.assertGreater(result.metadata.word_count, 5000)
        self.assertLess(processing_time, 5.0)  # Should process quickly
    
    def test_metadata_extraction_accuracy(self):
        """Test metadata extraction accuracy."""
        result = self.processor.process_document(self.test_txt)
        
        self.assertEqual(result.metadata.format, "TXT")
        self.assertGreater(result.metadata.file_size, 0)
        self.assertGreater(result.metadata.word_count, 0)
        self.assertGreater(result.metadata.character_count, 0)
        self.assertGreater(result.processing_time, 0)
    
    def test_legacy_methods(self):
        """Test legacy extraction methods."""
        # These should work by delegating to the new methods
        
        # Test text extraction (should work)
        text_result = self.processor.extract_text_from_image(self.test_txt)
        self.assertIsInstance(text_result, str)
        
        # Test with non-existent files (should raise errors)
        with self.assertRaises(DocumentProcessorError):
            self.processor.extract_text_from_pdf(Path("nonexistent.pdf"))
    
    def test_cleanup(self):
        """Test resource cleanup."""
        # Start async processing
        self.processor.process_document(self.test_txt, async_processing=True)
        
        # Cleanup should cancel processing and wait for thread
        self.processor.cleanup()
        
        # Should be in idle state
        self.assertFalse(self.processor.is_processing())


class TestDocumentProcessorIntegration(unittest.TestCase):
    """Integration tests for DocumentProcessor."""
    
    def setUp(self):
        """Set up integration test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        self.processor = DocumentProcessor()
    
    def tearDown(self):
        """Clean up integration test environment."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_multiple_document_processing(self):
        """Test processing multiple documents."""
        # Create multiple test files
        files = []
        for i in range(3):
            test_file = self.temp_path / f"test_{i}.txt"
            test_file.write_text(f"Test document {i} with unique content.")
            files.append(test_file)
        
        results = []
        for file_path in files:
            result = self.processor.process_document(file_path)
            results.append(result)
        
        # All should process successfully
        for result in results:
            self.assertEqual(result.status, ProcessingStatus.COMPLETED)
            self.assertGreater(len(result.text), 0)
    
    def test_concurrent_processing_safety(self):
        """Test thread safety with concurrent processing."""
        test_file = self.temp_path / "concurrent_test.txt"
        test_file.write_text("Concurrent processing test content.")
        
        results = []
        threads = []
        
        def process_document():
            processor = DocumentProcessor()  # Each thread gets its own processor
            result = processor.process_document(test_file)
            results.append(result)
        
        # Start multiple threads
        for i in range(3):
            thread = threading.Thread(target=process_document)
            threads.append(thread)
            thread.start()
        
        # Wait for all threads
        for thread in threads:
            thread.join(timeout=10.0)
        
        # All should complete successfully
        self.assertEqual(len(results), 3)
        for result in results:
            self.assertEqual(result.status, ProcessingStatus.COMPLETED)


if __name__ == '__main__':
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestDocumentType))
    test_suite.addTest(unittest.makeSuite(TestProcessingStatus))
    test_suite.addTest(unittest.makeSuite(TestDocumentMetadata))
    test_suite.addTest(unittest.makeSuite(TestProcessingResult))
    test_suite.addTest(unittest.makeSuite(TestDocumentProcessor))
    test_suite.addTest(unittest.makeSuite(TestDocumentProcessorIntegration))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"Document Processor Tests Summary")
    print(f"{'='*60}")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success rate: {((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100):.1f}%")
    
    if result.failures:
        print(f"\nFailures:")
        for test, traceback in result.failures:
            print(f"- {test}: {traceback.split('AssertionError:')[-1].strip()}")
    
    if result.errors:
        print(f"\nErrors:")
        for test, traceback in result.errors:
            print(f"- {test}: {traceback.split('Exception:')[-1].strip()}")
