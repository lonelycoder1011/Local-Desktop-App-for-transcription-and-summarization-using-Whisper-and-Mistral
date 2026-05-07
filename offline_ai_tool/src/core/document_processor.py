"""Comprehensive document processing system for various file formats.

This module provides the DocumentProcessor class with advanced features:
- PDF processing using PyMuPDF with text extraction and metadata
- Word document processing using python-docx with formatting preservation
- Plain text file processing with encoding detection
- Image OCR using Tesseract with preprocessing
- Automatic format detection and unified interface
- Progress tracking for large documents
- Error handling for corrupted files
- Document structure preservation
"""

import logging
import mimetypes
import re
from typing import Optional, Dict, Any, List, Callable, Union
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
import threading
import time

# Third-party imports
try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False
    logging.warning("PyMuPDF not available. PDF processing will be limited.")

try:
    from docx import Document
    from docx.document import Document as DocumentType
    PYTHON_DOCX_AVAILABLE = True
except ImportError:
    PYTHON_DOCX_AVAILABLE = False
    logging.warning("python-docx not available. Word document processing will be limited.")

try:
    import pytesseract
    from PIL import Image, ImageEnhance, ImageFilter
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False
    logging.warning("Tesseract/PIL not available. OCR processing will be limited.")

try:
    import chardet
    CHARDET_AVAILABLE = True
except ImportError:
    CHARDET_AVAILABLE = False
    logging.warning("chardet not available. Encoding detection will be limited.")

# Project imports
from config.settings import Settings
from src.utils.validation import Validation, ValidationResult

logger = logging.getLogger(__name__)


class DocumentType(Enum):
    """Supported document types."""
    PDF = "pdf"
    DOCX = "docx"
    DOC = "doc"
    TXT = "txt"
    RTF = "rtf"
    IMAGE = "image"
    UNKNOWN = "unknown"


class ProcessingStatus(Enum):
    """Document processing status."""
    IDLE = "idle"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"
    CANCELLED = "cancelled"


@dataclass
class DocumentMetadata:
    """Container for document metadata."""
    title: str = ""
    author: str = ""
    subject: str = ""
    creator: str = ""
    producer: str = ""
    creation_date: Optional[datetime] = None
    modification_date: Optional[datetime] = None
    page_count: int = 0
    word_count: int = 0
    character_count: int = 0
    file_size: int = 0
    format: str = ""
    language: str = ""
    keywords: List[str] = field(default_factory=list)


@dataclass
class ProcessingResult:
    """Container for document processing results."""
    text: str = ""
    metadata: DocumentMetadata = field(default_factory=DocumentMetadata)
    pages: List[str] = field(default_factory=list)
    images: List[Dict[str, Any]] = field(default_factory=list)
    tables: List[Dict[str, Any]] = field(default_factory=list)
    structure: Dict[str, Any] = field(default_factory=dict)
    processing_time: float = 0.0
    status: ProcessingStatus = ProcessingStatus.IDLE
    error_message: str = ""


class DocumentProcessorError(Exception):
    """Custom exception for document processing errors."""
    pass


class DocumentProcessor:
    """Comprehensive document processing class for various file formats."""
    
    # Supported file extensions
    SUPPORTED_EXTENSIONS = {
        '.pdf': DocumentType.PDF,
        '.docx': DocumentType.DOCX,
        '.doc': DocumentType.DOC,
        '.txt': DocumentType.TXT,
        '.rtf': DocumentType.RTF,
        '.png': DocumentType.IMAGE,
        '.jpg': DocumentType.IMAGE,
        '.jpeg': DocumentType.IMAGE,
        '.tiff': DocumentType.IMAGE,
        '.tif': DocumentType.IMAGE,
        '.bmp': DocumentType.IMAGE,
        '.gif': DocumentType.IMAGE
    }
    
    def __init__(self, settings: Optional[Settings] = None):
        """Initialize the document processor.
        
        Args:
            settings: Settings instance for configuration
        """
        self.settings = settings or Settings()
        
        # Processing state
        self.status = ProcessingStatus.IDLE
        self.current_file = None
        self.progress = 0.0
        self.cancel_requested = False
        
        # Callbacks
        self.progress_callback: Optional[Callable[[float, str], None]] = None
        self.completion_callback: Optional[Callable[[ProcessingResult], None]] = None
        self.error_callback: Optional[Callable[[Exception], None]] = None
        
        # Threading
        self.processing_thread = None
        self.lock = threading.Lock()
        
        # Check dependencies
        self._check_dependencies()
        
        logger.info("DocumentProcessor initialized")
    
    def _check_dependencies(self):
        """Check availability of optional dependencies."""
        self.capabilities = {
            'pdf': PYMUPDF_AVAILABLE,
            'docx': PYTHON_DOCX_AVAILABLE,
            'ocr': TESSERACT_AVAILABLE,
            'encoding_detection': CHARDET_AVAILABLE
        }
        
        missing_deps = [k for k, v in self.capabilities.items() if not v]
        if missing_deps:
            logger.warning(f"Missing optional dependencies: {missing_deps}")
    
    def set_callbacks(self, 
                     progress_callback: Optional[Callable[[float, str], None]] = None,
                     completion_callback: Optional[Callable[[ProcessingResult], None]] = None,
                     error_callback: Optional[Callable[[Exception], None]] = None):
        """Set callback functions for processing events.
        
        Args:
            progress_callback: Called with progress updates (progress, status)
            completion_callback: Called when processing completes
            error_callback: Called when errors occur
        """
        self.progress_callback = progress_callback
        self.completion_callback = completion_callback
        self.error_callback = error_callback
    
    def detect_document_type(self, file_path: Path) -> DocumentType:
        """Detect document type from file extension and content.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Detected document type
        """
        try:
            # Check file extension first
            extension = file_path.suffix.lower()
            if extension in self.SUPPORTED_EXTENSIONS:
                return self.SUPPORTED_EXTENSIONS[extension]
            
            # Try MIME type detection
            mime_type, _ = mimetypes.guess_type(str(file_path))
            if mime_type:
                if mime_type == 'application/pdf':
                    return DocumentType.PDF
                elif mime_type in ['application/vnd.openxmlformats-officedocument.wordprocessingml.document']:
                    return DocumentType.DOCX
                elif mime_type == 'application/msword':
                    return DocumentType.DOC
                elif mime_type.startswith('text/'):
                    return DocumentType.TXT
                elif mime_type.startswith('image/'):
                    return DocumentType.IMAGE
            
            # Default to unknown
            return DocumentType.UNKNOWN
            
        except Exception as e:
            logger.error(f"Error detecting document type: {e}")
            return DocumentType.UNKNOWN
    
    def process_document(self, file_path: Path, 
                        async_processing: bool = False) -> ProcessingResult:
        """Process a document and extract text content.
        
        Args:
            file_path: Path to the document file
            async_processing: Whether to process asynchronously
            
        Returns:
            Processing result with extracted text and metadata
        """
        if async_processing:
            return self._process_document_async(file_path)
        else:
            return self._process_document_sync(file_path)
    
    def _process_document_sync(self, file_path: Path) -> ProcessingResult:
        """Process document synchronously.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Processing result
        """
        # Ensure file_path is a Path object
        if isinstance(file_path, str):
            file_path = Path(file_path)
            
        start_time = time.time()
        result = ProcessingResult()
        
        try:
            with self.lock:
                self.status = ProcessingStatus.PROCESSING
                self.current_file = file_path
                self.progress = 0.0
                self.cancel_requested = False
            
            # Validate file
            validation_result = Validation.validate_file_path(file_path)
            if not validation_result.is_valid:
                raise DocumentProcessorError(f"Invalid file: {validation_result.message}")
            
            # Update progress
            self._update_progress(10.0, "Detecting document type")
            
            # Detect document type
            doc_type = self.detect_document_type(file_path)
            if doc_type == DocumentType.UNKNOWN:
                raise DocumentProcessorError(f"Unsupported document type: {file_path.suffix}")
            
            # Update progress
            self._update_progress(20.0, f"Processing {doc_type.value} document")
            
            # Process based on type
            if doc_type == DocumentType.PDF:
                result = self._process_pdf(file_path)
            elif doc_type == DocumentType.DOCX:
                result = self._process_docx(file_path)
            elif doc_type == DocumentType.TXT:
                result = self._process_text(file_path)
            elif doc_type == DocumentType.IMAGE:
                result = self._process_image(file_path)
            else:
                raise DocumentProcessorError(f"Processing not implemented for {doc_type.value}")
            
            # Calculate processing time
            result.processing_time = time.time() - start_time
            result.status = ProcessingStatus.COMPLETED
            
            # Update progress
            self._update_progress(100.0, "Processing completed")
            
            # Call completion callback
            if self.completion_callback:
                self.completion_callback(result)
            
            logger.info(f"Document processed successfully: {file_path.name}")
            
        except Exception as e:
            result.status = ProcessingStatus.ERROR
            result.error_message = str(e)
            result.processing_time = time.time() - start_time
            
            logger.error(f"Error processing document {file_path}: {e}")
            
            # Call error callback
            if self.error_callback:
                self.error_callback(e)
        
        finally:
            with self.lock:
                self.status = ProcessingStatus.IDLE
                self.current_file = None
                self.progress = 0.0
        
        return result
    
    def _process_document_async(self, file_path: Path) -> ProcessingResult:
        """Process document asynchronously.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Processing result (will be updated asynchronously)
        """
        result = ProcessingResult()
        
        def process_thread():
            nonlocal result
            result = self._process_document_sync(file_path)
        
        self.processing_thread = threading.Thread(target=process_thread, daemon=True)
        self.processing_thread.start()
        
        return result
    
    def _update_progress(self, progress: float, status: str):
        """Update processing progress.
        
        Args:
            progress: Progress percentage (0-100)
            status: Status message
        """
        with self.lock:
            self.progress = progress
        
        if self.progress_callback:
            self.progress_callback(progress, status)
    
    def cancel_processing(self):
        """Cancel current processing operation."""
        with self.lock:
            self.cancel_requested = True
        
        logger.info("Processing cancellation requested")
    
    def is_processing(self) -> bool:
        """Check if currently processing a document.
        
        Returns:
            True if processing, False otherwise
        """
        with self.lock:
            return self.status == ProcessingStatus.PROCESSING
    
    def _process_pdf(self, file_path: Path) -> ProcessingResult:
        """Process PDF document using PyMuPDF.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Processing result with extracted text and metadata
        """
        if not PYMUPDF_AVAILABLE:
            raise DocumentProcessorError("PyMuPDF not available for PDF processing")
        
        result = ProcessingResult()
        
        try:
            # Open PDF document
            doc = fitz.open(str(file_path))
            
            # Extract metadata
            metadata = DocumentMetadata()
            pdf_metadata = doc.metadata
            
            metadata.title = pdf_metadata.get('title', '')
            metadata.author = pdf_metadata.get('author', '')
            metadata.subject = pdf_metadata.get('subject', '')
            metadata.creator = pdf_metadata.get('creator', '')
            metadata.producer = pdf_metadata.get('producer', '')
            metadata.page_count = doc.page_count
            metadata.file_size = file_path.stat().st_size
            metadata.format = "PDF"
            
            # Parse creation and modification dates
            try:
                if pdf_metadata.get('creationDate'):
                    # PyMuPDF date format: "D:YYYYMMDDHHmmSSOHH'mm'"
                    date_str = pdf_metadata['creationDate']
                    if date_str.startswith('D:'):
                        date_str = date_str[2:16]  # Extract YYYYMMDDHHMMSS
                        metadata.creation_date = datetime.strptime(date_str, '%Y%m%d%H%M%S')
                
                if pdf_metadata.get('modDate'):
                    date_str = pdf_metadata['modDate']
                    if date_str.startswith('D:'):
                        date_str = date_str[2:16]
                        metadata.modification_date = datetime.strptime(date_str, '%Y%m%d%H%M%S')
            except Exception as e:
                logger.warning(f"Error parsing PDF dates: {e}")
            
            # Extract text page by page
            pages_text = []
            combined_text = ""
            
            for page_num in range(doc.page_count):
                if self.cancel_requested:
                    break
                
                # Update progress
                progress = 30.0 + (page_num / doc.page_count) * 60.0
                self._update_progress(progress, f"Processing page {page_num + 1}/{doc.page_count}")
                
                page = doc[page_num]
                page_text = page.get_text()
                pages_text.append(page_text)
                combined_text += page_text + "\n"
                
                # Extract images from page
                image_list = page.get_images()
                for img_index, img in enumerate(image_list):
                    try:
                        xref = img[0]
                        pix = fitz.Pixmap(doc, xref)
                        if pix.n - pix.alpha < 4:  # GRAY or RGB
                            result.images.append({
                                'page': page_num + 1,
                                'index': img_index,
                                'width': pix.width,
                                'height': pix.height,
                                'colorspace': pix.colorspace.name if pix.colorspace else 'unknown'
                            })
                        pix = None  # Free memory
                    except Exception as e:
                        logger.warning(f"Error extracting image from page {page_num + 1}: {e}")
            
            # Calculate text statistics
            metadata.word_count = len(combined_text.split())
            metadata.character_count = len(combined_text)
            
            # Set result data
            result.text = combined_text.strip()
            result.pages = pages_text
            result.metadata = metadata
            
            # Extract document structure
            try:
                toc = doc.get_toc()
                if toc:
                    result.structure = {'table_of_contents': toc}
            except Exception as e:
                logger.warning(f"Error extracting PDF structure: {e}")
            
            doc.close()
            
            self._update_progress(90.0, "PDF processing completed")
            
        except Exception as e:
            raise DocumentProcessorError(f"Error processing PDF: {e}")
        
        return result
    
    def _process_docx(self, file_path: Path) -> ProcessingResult:
        """Process Word document using python-docx.
        
        Args:
            file_path: Path to the DOCX file
            
        Returns:
            Processing result with extracted text and metadata
        """
        if not PYTHON_DOCX_AVAILABLE:
            raise DocumentProcessorError("python-docx not available for DOCX processing")
        
        result = ProcessingResult()
        
        try:
            # Open document
            doc = Document(str(file_path))
            
            # Extract metadata
            metadata = DocumentMetadata()
            core_props = doc.core_properties
            
            metadata.title = core_props.title or ''
            metadata.author = core_props.author or ''
            metadata.subject = core_props.subject or ''
            metadata.creator = getattr(core_props, 'creator', '') or ''
            metadata.creation_date = core_props.created
            metadata.modification_date = core_props.modified
            metadata.file_size = file_path.stat().st_size
            metadata.format = "DOCX"
            
            if core_props.keywords:
                metadata.keywords = core_props.keywords.split(',')
            
            # Extract text from paragraphs
            self._update_progress(40.0, "Extracting text from paragraphs")
            
            paragraphs_text = []
            combined_text = ""
            
            for i, paragraph in enumerate(doc.paragraphs):
                if self.cancel_requested:
                    break
                
                if i % 10 == 0:  # Update progress every 10 paragraphs
                    progress = 40.0 + (i / len(doc.paragraphs)) * 30.0
                    self._update_progress(progress, f"Processing paragraph {i + 1}/{len(doc.paragraphs)}")
                
                para_text = paragraph.text
                paragraphs_text.append(para_text)
                combined_text += para_text + "\n"
            
            # Extract text from tables
            self._update_progress(70.0, "Extracting text from tables")
            
            for table_idx, table in enumerate(doc.tables):
                if self.cancel_requested:
                    break
                
                table_data = []
                table_text = ""
                
                for row in table.rows:
                    row_data = []
                    for cell in row.cells:
                        cell_text = cell.text.strip()
                        row_data.append(cell_text)
                        table_text += cell_text + "\t"
                    table_data.append(row_data)
                    table_text += "\n"
                
                result.tables.append({
                    'index': table_idx,
                    'data': table_data,
                    'text': table_text.strip()
                })
                
                combined_text += table_text + "\n"
            
            # Calculate text statistics
            metadata.word_count = len(combined_text.split())
            metadata.character_count = len(combined_text)
            
            # Set result data
            result.text = combined_text.strip()
            result.pages = paragraphs_text  # Use paragraphs as "pages"
            result.metadata = metadata
            
            # Document structure
            result.structure = {
                'paragraphs_count': len(doc.paragraphs),
                'tables_count': len(doc.tables)
            }
            
            self._update_progress(90.0, "DOCX processing completed")
            
        except Exception as e:
            raise DocumentProcessorError(f"Error processing DOCX: {e}")
        
        return result
    
    def _process_text(self, file_path: Path) -> ProcessingResult:
        """Process plain text file with encoding detection.
        
        Args:
            file_path: Path to the text file
            
        Returns:
            Processing result with extracted text and metadata
        """
        result = ProcessingResult()
        
        try:
            # Detect encoding
            encoding = 'utf-8'  # Default encoding
            
            if CHARDET_AVAILABLE:
                self._update_progress(30.0, "Detecting file encoding")
                
                with open(file_path, 'rb') as f:
                    raw_data = f.read()
                    detection_result = chardet.detect(raw_data)
                    if detection_result['encoding']:
                        encoding = detection_result['encoding']
                        logger.info(f"Detected encoding: {encoding} (confidence: {detection_result['confidence']})")
            
            # Read text file
            self._update_progress(50.0, "Reading text content")
            
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    text_content = f.read()
            except UnicodeDecodeError:
                # Fallback to utf-8 with error handling
                logger.warning(f"Failed to decode with {encoding}, falling back to utf-8")
                with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                    text_content = f.read()
                encoding = 'utf-8'
            
            # Extract metadata
            metadata = DocumentMetadata()
            metadata.file_size = file_path.stat().st_size
            metadata.format = "TXT"
            metadata.word_count = len(text_content.split())
            metadata.character_count = len(text_content)
            
            # Try to detect language (simple heuristic)
            if text_content:
                # Basic language detection based on common words
                english_words = ['the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by']
                text_lower = text_content.lower()
                english_count = sum(1 for word in english_words if word in text_lower)
                if english_count >= 3:
                    metadata.language = 'en'
            
            # Split into lines as "pages"
            lines = text_content.split('\n')
            
            # Set result data
            result.text = text_content
            result.pages = lines
            result.metadata = metadata
            result.structure = {
                'lines_count': len(lines),
                'encoding': encoding
            }
            
            self._update_progress(90.0, "Text processing completed")
            
        except Exception as e:
            raise DocumentProcessorError(f"Error processing text file: {e}")
        
        return result
    
    def _process_image(self, file_path: Path) -> ProcessingResult:
        """Process image file using OCR (Tesseract).
        
        Args:
            file_path: Path to the image file
            
        Returns:
            Processing result with extracted text and metadata
        """
        if not TESSERACT_AVAILABLE:
            raise DocumentProcessorError("Tesseract/PIL not available for OCR processing")
        
        result = ProcessingResult()
        
        try:
            # Open and preprocess image
            self._update_progress(30.0, "Loading and preprocessing image")
            
            original_image = Image.open(file_path)
            
            # Convert to RGB if necessary
            if original_image.mode != 'RGB':
                image = original_image.convert('RGB')
            else:
                image = original_image.copy()
            
            # Image preprocessing for better OCR
            image = self._preprocess_image_for_ocr(image)
            
            # Extract metadata
            metadata = DocumentMetadata()
            metadata.file_size = file_path.stat().st_size
            metadata.format = "IMAGE"
            
            # Get image info
            width, height = original_image.size
            result.images.append({
                'width': width,
                'height': height,
                'mode': original_image.mode,
                'format': original_image.format
            })
            
            # Perform OCR
            self._update_progress(60.0, "Performing OCR text extraction")
            
            # Configure Tesseract
            custom_config = r'--oem 3 --psm 6'  # Use LSTM OCR Engine Mode with uniform text block
            
            try:
                # Extract text
                extracted_text = pytesseract.image_to_string(image, config=custom_config)
                
                # Get detailed OCR data
                ocr_data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT, config=custom_config)
                
                # Calculate confidence
                confidences = [int(conf) for conf in ocr_data['conf'] if int(conf) > 0]
                avg_confidence = sum(confidences) / len(confidences) if confidences else 0
                
                logger.info(f"OCR completed with average confidence: {avg_confidence:.1f}%")
                
            except Exception as e:
                logger.error(f"OCR processing failed: {e}")
                extracted_text = ""
                avg_confidence = 0
            
            # Calculate text statistics
            metadata.word_count = len(extracted_text.split())
            metadata.character_count = len(extracted_text)
            
            # Try to detect language
            if extracted_text:
                english_words = ['the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by']
                text_lower = extracted_text.lower()
                english_count = sum(1 for word in english_words if word in text_lower)
                if english_count >= 2:
                    metadata.language = 'en'
            
            # Set result data
            result.text = extracted_text.strip()
            result.pages = [extracted_text]  # Single "page" for image
            result.metadata = metadata
            result.structure = {
                'image_dimensions': f"{width}x{height}",
                'ocr_confidence': avg_confidence,
                'preprocessing_applied': True
            }
            
            self._update_progress(90.0, "Image OCR processing completed")
            
        except Exception as e:
            raise DocumentProcessorError(f"Error processing image: {e}")
        
        return result
    
    def _preprocess_image_for_ocr(self, image: Image.Image) -> Image.Image:
        """Preprocess image to improve OCR accuracy.
        
        Args:
            image: PIL Image object
            
        Returns:
            Preprocessed image
        """
        try:
            # Convert to grayscale
            if image.mode != 'L':
                image = image.convert('L')
            
            # Enhance contrast
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(1.5)
            
            # Enhance sharpness
            enhancer = ImageEnhance.Sharpness(image)
            image = enhancer.enhance(2.0)
            
            # Apply slight blur to reduce noise
            image = image.filter(ImageFilter.MedianFilter(size=3))
            
            # Scale up small images
            width, height = image.size
            if width < 300 or height < 300:
                scale_factor = max(300 / width, 300 / height)
                new_width = int(width * scale_factor)
                new_height = int(height * scale_factor)
                image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            return image
            
        except Exception as e:
            logger.warning(f"Error preprocessing image: {e}")
            return image
    
    # Utility methods
    def get_supported_formats(self) -> List[str]:
        """Get list of supported document formats.
        
        Returns:
            List of supported file extensions
        """
        return list(self.SUPPORTED_EXTENSIONS.keys())
    
    def get_capabilities(self) -> Dict[str, bool]:
        """Get current processing capabilities.
        
        Returns:
            Dictionary of capability flags
        """
        return self.capabilities.copy()
    
    def extract_text_from_pdf(self, file_path: Path) -> str:
        """Extract text from PDF document (legacy method).
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            Extracted text content
        """
        result = self._process_pdf(file_path)
        return result.text
    
    def extract_text_from_docx(self, file_path: Path) -> str:
        """Extract text from Word document (legacy method).
        
        Args:
            file_path: Path to the Word document
            
        Returns:
            Extracted text content
        """
        result = self._process_docx(file_path)
        return result.text
    
    def extract_text_from_image(self, file_path: Path) -> str:
        """Extract text from image using OCR (legacy method).
        
        Args:
            file_path: Path to the image file
            
        Returns:
            Extracted text content
        """
        result = self._process_image(file_path)
        return result.text
    
    def cleanup(self):
        """Clean up resources and stop any running processes."""
        try:
            # Cancel any running processing
            self.cancel_processing()
            
            # Wait for processing thread to finish
            if self.processing_thread and self.processing_thread.is_alive():
                self.processing_thread.join(timeout=5.0)
            
            logger.info("DocumentProcessor cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during DocumentProcessor cleanup: {e}")
    
    def __del__(self):
        """Destructor."""
        try:
            self.cleanup()
        except Exception:
            pass
    
    # Public API methods for GUI integration
    def process_pdf(self, file_path: Union[str, Path]) -> ProcessingResult:
        """Process PDF document (public API).
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            ProcessingResult with extracted text and metadata
        """
        return self._process_pdf(Path(file_path))
    
    def process_docx(self, file_path: Union[str, Path]) -> ProcessingResult:
        """Process Word document (public API).
        
        Args:
            file_path: Path to DOCX file
            
        Returns:
            ProcessingResult with extracted text and metadata
        """
        return self._process_docx(Path(file_path))
    
    def process_image_ocr(self, file_path: Union[str, Path]) -> ProcessingResult:
        """Process image with OCR (public API).
        
        Args:
            file_path: Path to image file
            
        Returns:
            ProcessingResult with OCR extracted text and metadata
        """
        return self._process_image(Path(file_path))
    
    def extract_text(self, file_path: Union[str, Path]) -> str:
        """Extract text from any supported document format.
        
        This is a convenience method that automatically detects the document type
        and extracts text using the appropriate method.
        
        Args:
            file_path: Path to document file
            
        Returns:
            Extracted text as string
        """
        result = self.process_document(Path(file_path))
        return result.text if result.success else ""
    
    def batch_process(self, file_paths: List[Union[str, Path]], 
                     progress_callback: Optional[Callable[[int, int, str], None]] = None) -> List[ProcessingResult]:
        """Process multiple documents in batch.
        
        Args:
            file_paths: List of file paths to process
            progress_callback: Optional callback(current, total, filename)
            
        Returns:
            List of ProcessingResult objects
        """
        results = []
        total = len(file_paths)
        
        for idx, file_path in enumerate(file_paths, 1):
            file_path = Path(file_path)
            
            if progress_callback:
                progress_callback(idx, total, file_path.name)
            
            try:
                result = self.process_document(file_path)
                results.append(result)
            except Exception as e:
                logger.error(f"Error processing {file_path}: {e}")
                result = ProcessingResult()
                result.success = False
                result.error_message = str(e)
                results.append(result)
        
        return results
