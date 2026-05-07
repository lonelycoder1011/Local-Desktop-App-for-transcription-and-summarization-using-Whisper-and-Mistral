"""Comprehensive document analysis pipeline integrating all processing components.

This module provides advanced document analysis capabilities including:
- Multi-format document ingestion and processing
- Automatic content extraction and analysis
- Document metadata management and enrichment
- Batch processing with progress tracking
- Content categorization and quality assessment
- Document relationship detection
- Error recovery and processing validation
"""

import logging
import time
import threading
from typing import List, Dict, Any, Optional, Callable, Union, Tuple
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib

# Project imports
from ..models.document_processor import DocumentProcessor, DocumentType, ProcessingResult
from ..models.text_processor import TextProcessor, TextAnalysisResult, ContentCategory
from ..models.embedding_handler import EmbeddingHandler, EmbeddingResult
from ..core.vector_store import VectorStore, IndexType, DocumentMetadata
from ..models.llm_handler import LLMHandler, GenerationConfig
from ..config.settings import Settings
from ..utils.validation import Validation

logger = logging.getLogger(__name__)


class PipelineStage(Enum):
    """Document analysis pipeline stages."""
    INGESTION = "ingestion"
    PARSING = "parsing"
    TEXT_ANALYSIS = "text_analysis"
    EMBEDDING = "embedding"
    CATEGORIZATION = "categorization"
    QUALITY_ASSESSMENT = "quality_assessment"
    VECTORIZATION = "vectorization"
    RELATIONSHIP_DETECTION = "relationship_detection"
    METADATA_ENRICHMENT = "metadata_enrichment"
    COMPLETED = "completed"
    ERROR = "error"


class ProcessingStatus(Enum):
    """Processing status for documents."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class DocumentAnalysisResult:
    """Container for complete document analysis results."""
    document_id: str
    file_path: str
    processing_result: Optional[ProcessingResult] = None
    text_analysis: Optional[TextAnalysisResult] = None
    embedding_result: Optional[EmbeddingResult] = None
    category: Optional[ContentCategory] = None
    quality_score: float = 0.0
    relationships: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    processing_time: float = 0.0
    status: ProcessingStatus = ProcessingStatus.PENDING
    error_message: str = ""
    stage_completed: PipelineStage = PipelineStage.INGESTION


@dataclass
class BatchProcessingResult:
    """Container for batch processing results."""
    total_documents: int = 0
    successful_documents: int = 0
    failed_documents: int = 0
    skipped_documents: int = 0
    total_processing_time: float = 0.0
    average_processing_time: float = 0.0
    results: List[DocumentAnalysisResult] = field(default_factory=list)
    error_summary: Dict[str, int] = field(default_factory=dict)


@dataclass
class PipelineConfig:
    """Configuration for document analysis pipeline."""
    enable_text_analysis: bool = True
    enable_embedding: bool = True
    enable_categorization: bool = True
    enable_quality_assessment: bool = True
    enable_vectorization: bool = True
    enable_relationship_detection: bool = True
    enable_llm_enhancement: bool = False
    max_workers: int = 4
    chunk_size: int = 1000
    similarity_threshold: float = 0.8
    batch_size: int = 10
    timeout_seconds: int = 300


class DocumentAnalysisPipelineError(Exception):
    """Custom exception for document analysis pipeline errors."""
    pass


class DocumentAnalysisPipeline:
    """Comprehensive document analysis pipeline."""
    
    def __init__(self, settings: Optional[Settings] = None):
        """Initialize the document analysis pipeline.
        
        Args:
            settings: Settings instance for configuration
        """
        self.settings = settings or Settings()
        
        # Initialize components
        self.document_processor = DocumentProcessor(self.settings)
        self.text_processor = TextProcessor(self.settings)
        self.embedding_handler = EmbeddingHandler()
        self.vector_store = VectorStore(
            embedding_handler=self.embedding_handler,
            index_type=IndexType.HNSW
        )
        self.llm_handler = None  # Optional LLM integration
        
        # Pipeline configuration
        self.config = PipelineConfig()
        
        # Processing state
        self.is_processing = False
        self.current_batch = None
        self.processed_documents = {}
        
        # Statistics
        self.stats = {
            'total_processed': 0,
            'successful_processed': 0,
            'failed_processed': 0,
            'total_processing_time': 0.0,
            'average_processing_time': 0.0
        }
        
        # Thread safety
        self.lock = threading.RLock()
        
        # Callbacks
        self.progress_callback: Optional[Callable] = None
        self.completion_callback: Optional[Callable] = None
        self.error_callback: Optional[Callable] = None
        
        logger.info("DocumentAnalysisPipeline initialized")
    
    def configure(self, config: PipelineConfig):
        """Configure the pipeline settings.
        
        Args:
            config: Pipeline configuration
        """
        self.config = config
        
        # Initialize LLM handler if enabled
        if config.enable_llm_enhancement and not self.llm_handler:
            try:
                self.llm_handler = LLMHandler(settings=self.settings)
                logger.info("LLM handler initialized for pipeline enhancement")
            except Exception as e:
                logger.warning(f"Failed to initialize LLM handler: {e}")
                self.config.enable_llm_enhancement = False
    
    def set_callbacks(self, progress_callback: Optional[Callable] = None,
                     completion_callback: Optional[Callable] = None,
                     error_callback: Optional[Callable] = None):
        """Set callback functions for pipeline events.
        
        Args:
            progress_callback: Called with progress updates
            completion_callback: Called when processing completes
            error_callback: Called when errors occur
        """
        self.progress_callback = progress_callback
        self.completion_callback = completion_callback
        self.error_callback = error_callback
    
    def process_document(self, file_path: Union[str, Path]) -> DocumentAnalysisResult:
        """Process a single document through the complete analysis pipeline.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            DocumentAnalysisResult with complete analysis
        """
        file_path = Path(file_path)
        document_id = self._generate_document_id(file_path)
        
        result = DocumentAnalysisResult(
            document_id=document_id,
            file_path=str(file_path)
        )
        
        start_time = time.time()
        
        try:
            with self.lock:
                result.status = ProcessingStatus.PROCESSING
            
            # Stage 1: Document Ingestion and Parsing
            result = self._stage_document_parsing(result)
            if result.status == ProcessingStatus.FAILED:
                return result
            
            # Stage 2: Text Analysis
            if self.config.enable_text_analysis:
                result = self._stage_text_analysis(result)
                if result.status == ProcessingStatus.FAILED:
                    return result
            
            # Stage 3: Embedding Generation
            if self.config.enable_embedding:
                result = self._stage_embedding_generation(result)
                if result.status == ProcessingStatus.FAILED:
                    return result
            
            # Stage 4: Content Categorization
            if self.config.enable_categorization:
                result = self._stage_categorization(result)
            
            # Stage 5: Quality Assessment
            if self.config.enable_quality_assessment:
                result = self._stage_quality_assessment(result)
            
            # Stage 6: Vectorization
            if self.config.enable_vectorization and result.embedding_result:
                result = self._stage_vectorization(result)
            
            # Stage 7: Relationship Detection
            if self.config.enable_relationship_detection:
                result = self._stage_relationship_detection(result)
            
            # Stage 8: Metadata Enrichment
            result = self._stage_metadata_enrichment(result)
            
            # Stage 9: LLM Enhancement (optional)
            if self.config.enable_llm_enhancement and self.llm_handler:
                result = self._stage_llm_enhancement(result)
            
            result.status = ProcessingStatus.COMPLETED
            result.stage_completed = PipelineStage.COMPLETED
            
        except Exception as e:
            result.status = ProcessingStatus.FAILED
            result.error_message = str(e)
            result.stage_completed = PipelineStage.ERROR
            logger.error(f"Error processing document {file_path}: {e}")
            
            if self.error_callback:
                self.error_callback(result)
        
        finally:
            result.processing_time = time.time() - start_time
            
            # Update statistics
            with self.lock:
                self.stats['total_processed'] += 1
                if result.status == ProcessingStatus.COMPLETED:
                    self.stats['successful_processed'] += 1
                else:
                    self.stats['failed_processed'] += 1
                
                self.stats['total_processing_time'] += result.processing_time
                self.stats['average_processing_time'] = (
                    self.stats['total_processing_time'] / self.stats['total_processed']
                )
                
                self.processed_documents[document_id] = result
        
        return result
    
    def process_batch(self, file_paths: List[Union[str, Path]]) -> BatchProcessingResult:
        """Process multiple documents in batch with parallel processing.
        
        Args:
            file_paths: List of document file paths
            
        Returns:
            BatchProcessingResult with batch processing summary
        """
        if self.is_processing:
            raise DocumentAnalysisPipelineError("Pipeline is already processing documents")
        
        try:
            with self.lock:
                self.is_processing = True
            
            batch_result = BatchProcessingResult(total_documents=len(file_paths))
            start_time = time.time()
            
            # Process documents in parallel
            with ThreadPoolExecutor(max_workers=self.config.max_workers) as executor:
                # Submit all tasks
                future_to_path = {
                    executor.submit(self.process_document, path): path 
                    for path in file_paths
                }
                
                # Collect results as they complete
                for i, future in enumerate(as_completed(future_to_path)):
                    try:
                        result = future.result(timeout=self.config.timeout_seconds)
                        batch_result.results.append(result)
                        
                        # Update batch statistics
                        if result.status == ProcessingStatus.COMPLETED:
                            batch_result.successful_documents += 1
                        elif result.status == ProcessingStatus.FAILED:
                            batch_result.failed_documents += 1
                            # Track error types
                            error_type = type(result.error_message).__name__ if result.error_message else "Unknown"
                            batch_result.error_summary[error_type] = batch_result.error_summary.get(error_type, 0) + 1
                        else:
                            batch_result.skipped_documents += 1
                        
                        # Progress callback
                        if self.progress_callback:
                            progress = (i + 1) / len(file_paths) * 100
                            self.progress_callback(progress, result)
                            
                    except Exception as e:
                        path = future_to_path[future]
                        logger.error(f"Error processing {path}: {e}")
                        
                        # Create failed result
                        failed_result = DocumentAnalysisResult(
                            document_id=self._generate_document_id(Path(path)),
                            file_path=str(path),
                            status=ProcessingStatus.FAILED,
                            error_message=str(e)
                        )
                        batch_result.results.append(failed_result)
                        batch_result.failed_documents += 1
            
            # Calculate batch statistics
            batch_result.total_processing_time = time.time() - start_time
            if batch_result.total_documents > 0:
                batch_result.average_processing_time = (
                    batch_result.total_processing_time / batch_result.total_documents
                )
            
            # Store current batch
            self.current_batch = batch_result
            
            # Completion callback
            if self.completion_callback:
                self.completion_callback(batch_result)
            
            logger.info(f"Batch processing completed: {batch_result.successful_documents}/{batch_result.total_documents} successful")
            
            return batch_result
            
        finally:
            with self.lock:
                self.is_processing = False
    
    def _stage_document_parsing(self, result: DocumentAnalysisResult) -> DocumentAnalysisResult:
        """Stage 1: Document parsing and content extraction.
        
        Args:
            result: Document analysis result to update
            
        Returns:
            Updated DocumentAnalysisResult
        """
        try:
            result.stage_completed = PipelineStage.PARSING
            
            # Validate file exists and is readable
            file_path = Path(result.file_path)
            if not Validation.validate_file_path(file_path).is_valid:
                raise DocumentAnalysisPipelineError(f"Invalid file path: {file_path}")
            
            # Process document
            processing_result = self.document_processor.process_document(file_path)
            result.processing_result = processing_result
            
            logger.debug(f"Document parsing completed for {result.document_id}")
            return result
            
        except Exception as e:
            result.status = ProcessingStatus.FAILED
            result.error_message = f"Document parsing failed: {str(e)}"
            logger.error(f"Document parsing failed for {result.document_id}: {e}")
            return result
    
    def _stage_text_analysis(self, result: DocumentAnalysisResult) -> DocumentAnalysisResult:
        """Stage 2: Text analysis and NLP processing.
        
        Args:
            result: Document analysis result to update
            
        Returns:
            Updated DocumentAnalysisResult
        """
        try:
            result.stage_completed = PipelineStage.TEXT_ANALYSIS
            
            if not result.processing_result or not result.processing_result.text:
                raise DocumentAnalysisPipelineError("No text content available for analysis")
            
            # Perform comprehensive text analysis
            text_analysis = self.text_processor.analyze_text(result.processing_result.text)
            result.text_analysis = text_analysis
            
            logger.debug(f"Text analysis completed for {result.document_id}")
            return result
            
        except Exception as e:
            result.status = ProcessingStatus.FAILED
            result.error_message = f"Text analysis failed: {str(e)}"
            logger.error(f"Text analysis failed for {result.document_id}: {e}")
            return result
    
    def _stage_embedding_generation(self, result: DocumentAnalysisResult) -> DocumentAnalysisResult:
        """Stage 3: Generate embeddings for document content.
        
        Args:
            result: Document analysis result to update
            
        Returns:
            Updated DocumentAnalysisResult
        """
        try:
            result.stage_completed = PipelineStage.EMBEDDING
            
            if not result.processing_result or not result.processing_result.text:
                raise DocumentAnalysisPipelineError("No text content available for embedding")
            
            # Generate embeddings
            if len(result.processing_result.text) > self.config.chunk_size:
                # Use chunked processing for large documents
                embedding_result = self.embedding_handler.encode_documents_chunked(
                    [result.processing_result.text],
                    chunk_size=self.config.chunk_size,
                    overlap=100
                )
                result.embedding_result = embedding_result
            else:
                # Direct embedding for smaller documents
                embedding_result = self.embedding_handler.encode_texts([result.processing_result.text])
                result.embedding_result = embedding_result
            
            logger.debug(f"Embedding generation completed for {result.document_id}")
            return result
            
        except Exception as e:
            result.status = ProcessingStatus.FAILED
            result.error_message = f"Embedding generation failed: {str(e)}"
            logger.error(f"Embedding generation failed for {result.document_id}: {e}")
            return result
    
    def _stage_categorization(self, result: DocumentAnalysisResult) -> DocumentAnalysisResult:
        """Stage 4: Content categorization.
        
        Args:
            result: Document analysis result to update
            
        Returns:
            Updated DocumentAnalysisResult
        """
        try:
            result.stage_completed = PipelineStage.CATEGORIZATION
            
            if result.text_analysis and result.text_analysis.categories:
                # Use text analysis categories
                result.category = result.text_analysis.categories[0] if result.text_analysis.categories else ContentCategory.OTHER
            else:
                # Fallback categorization
                result.category = ContentCategory.OTHER
            
            logger.debug(f"Categorization completed for {result.document_id}: {result.category}")
            return result
            
        except Exception as e:
            logger.warning(f"Categorization failed for {result.document_id}: {e}")
            result.category = ContentCategory.OTHER
            return result
    
    def _stage_quality_assessment(self, result: DocumentAnalysisResult) -> DocumentAnalysisResult:
        """Stage 5: Document quality assessment.
        
        Args:
            result: Document analysis result to update
            
        Returns:
            Updated DocumentAnalysisResult
        """
        try:
            result.stage_completed = PipelineStage.QUALITY_ASSESSMENT
            
            if result.text_analysis and result.text_analysis.quality:
                # Use text analysis quality score
                quality_mapping = {
                    "EXCELLENT": 0.9,
                    "GOOD": 0.7,
                    "FAIR": 0.5,
                    "POOR": 0.3
                }
                result.quality_score = quality_mapping.get(result.text_analysis.quality.name, 0.5)
            else:
                # Basic quality assessment based on content length and structure
                if result.processing_result and result.processing_result.text:
                    text_length = len(result.processing_result.text)
                    if text_length > 1000:
                        result.quality_score = 0.8
                    elif text_length > 500:
                        result.quality_score = 0.6
                    else:
                        result.quality_score = 0.4
                else:
                    result.quality_score = 0.2
            
            logger.debug(f"Quality assessment completed for {result.document_id}: {result.quality_score}")
            return result
            
        except Exception as e:
            logger.warning(f"Quality assessment failed for {result.document_id}: {e}")
            result.quality_score = 0.5  # Default quality score
            return result
    
    def _stage_vectorization(self, result: DocumentAnalysisResult) -> DocumentAnalysisResult:
        """Stage 6: Add document to vector store.
        
        Args:
            result: Document analysis result to update
            
        Returns:
            Updated DocumentAnalysisResult
        """
        try:
            result.stage_completed = PipelineStage.VECTORIZATION
            
            if not result.embedding_result or not result.embedding_result.embeddings:
                logger.warning(f"No embeddings available for vectorization: {result.document_id}")
                return result
            
            # Prepare metadata for vector store
            metadata = DocumentMetadata(
                title=result.processing_result.metadata.get('title', '') if result.processing_result else '',
                content=result.processing_result.text[:500] if result.processing_result else '',  # First 500 chars
                source=result.file_path,
                category=result.category.value if result.category else 'other',
                tags=[result.category.value] if result.category else [],
                custom_fields={
                    'quality_score': result.quality_score,
                    'document_id': result.document_id,
                    'processing_time': result.processing_time
                }
            )
            
            # Add to vector store
            if hasattr(result.embedding_result, 'embeddings') and len(result.embedding_result.embeddings) > 0:
                # Use first embedding for single document
                embedding = result.embedding_result.embeddings[0]
                doc_id = self.vector_store.add_document_with_embedding(
                    text=result.processing_result.text if result.processing_result else '',
                    embedding=embedding,
                    metadata=metadata,
                    document_id=result.document_id
                )
                logger.debug(f"Document added to vector store: {doc_id}")
            
            logger.debug(f"Vectorization completed for {result.document_id}")
            return result
            
        except Exception as e:
            logger.warning(f"Vectorization failed for {result.document_id}: {e}")
            return result
    
    def _stage_relationship_detection(self, result: DocumentAnalysisResult) -> DocumentAnalysisResult:
        """Stage 7: Detect relationships with other documents.
        
        Args:
            result: Document analysis result to update
            
        Returns:
            Updated DocumentAnalysisResult
        """
        try:
            result.stage_completed = PipelineStage.RELATIONSHIP_DETECTION
            
            if not result.embedding_result or not result.embedding_result.embeddings:
                logger.debug(f"No embeddings for relationship detection: {result.document_id}")
                return result
            
            # Search for similar documents in vector store
            try:
                embedding = result.embedding_result.embeddings[0]
                similar_docs = self.vector_store.search_by_embedding(
                    query_embedding=embedding,
                    k=5,
                    similarity_threshold=self.config.similarity_threshold
                )
                
                # Extract document IDs of similar documents
                result.relationships = [
                    doc.metadata.custom_fields.get('document_id', '')
                    for doc in similar_docs
                    if doc.metadata.custom_fields.get('document_id') != result.document_id
                ]
                
                logger.debug(f"Found {len(result.relationships)} related documents for {result.document_id}")
                
            except Exception as e:
                logger.debug(f"Vector store search failed for relationship detection: {e}")
            
            return result
            
        except Exception as e:
            logger.warning(f"Relationship detection failed for {result.document_id}: {e}")
            return result
    
    def _stage_metadata_enrichment(self, result: DocumentAnalysisResult) -> DocumentAnalysisResult:
        """Stage 8: Enrich document metadata.
        
        Args:
            result: Document analysis result to update
            
        Returns:
            Updated DocumentAnalysisResult
        """
        try:
            result.stage_completed = PipelineStage.METADATA_ENRICHMENT
            
            # Compile comprehensive metadata
            metadata = {
                'document_id': result.document_id,
                'file_path': result.file_path,
                'processing_time': result.processing_time,
                'quality_score': result.quality_score,
                'category': result.category.value if result.category else 'other',
                'relationships_count': len(result.relationships),
                'stage_completed': result.stage_completed.value
            }
            
            # Add processing result metadata
            if result.processing_result:
                metadata.update({
                    'file_size': result.processing_result.metadata.get('file_size', 0),
                    'page_count': result.processing_result.metadata.get('page_count', 0),
                    'word_count': result.processing_result.metadata.get('word_count', 0),
                    'character_count': result.processing_result.metadata.get('character_count', 0)
                })
            
            # Add text analysis metadata
            if result.text_analysis:
                metadata.update({
                    'language': result.text_analysis.language.language if result.text_analysis.language else 'unknown',
                    'language_confidence': result.text_analysis.language.confidence if result.text_analysis.language else 0.0,
                    'keywords_count': len(result.text_analysis.keywords.keywords) if result.text_analysis.keywords else 0,
                    'entities_count': len(result.text_analysis.entities) if result.text_analysis.entities else 0
                })
            
            # Add embedding metadata
            if result.embedding_result:
                metadata.update({
                    'embedding_model': result.embedding_result.model_name,
                    'embedding_dimensions': len(result.embedding_result.embeddings[0]) if result.embedding_result.embeddings else 0,
                    'embedding_processing_time': result.embedding_result.processing_time
                })
            
            result.metadata = metadata
            
            logger.debug(f"Metadata enrichment completed for {result.document_id}")
            return result
            
        except Exception as e:
            logger.warning(f"Metadata enrichment failed for {result.document_id}: {e}")
            return result
    
    def _stage_llm_enhancement(self, result: DocumentAnalysisResult) -> DocumentAnalysisResult:
        """Stage 9: LLM-based enhancement (optional).
        
        Args:
            result: Document analysis result to update
            
        Returns:
            Updated DocumentAnalysisResult
        """
        try:
            if not self.llm_handler or not result.processing_result:
                return result
            
            # Generate document summary using LLM
            try:
                summary_result = self.llm_handler.summarize_text(
                    result.processing_result.text,
                    config=GenerationConfig(max_tokens=150, temperature=0.3)
                )
                result.metadata['llm_summary'] = summary_result.text
                
                # Generate keywords using LLM
                keywords_prompt = f"Extract 5-10 key topics from this text:\n\n{result.processing_result.text[:1000]}..."
                keywords_result = self.llm_handler.generate_text(
                    keywords_prompt,
                    config=GenerationConfig(max_tokens=50, temperature=0.2)
                )
                result.metadata['llm_keywords'] = keywords_result.text
                
                logger.debug(f"LLM enhancement completed for {result.document_id}")
                
            except Exception as e:
                logger.warning(f"LLM enhancement failed for {result.document_id}: {e}")
            
            return result
            
        except Exception as e:
            logger.warning(f"LLM enhancement stage failed for {result.document_id}: {e}")
            return result
    
    def _generate_document_id(self, file_path: Path) -> str:
        """Generate unique document ID based on file path and content.
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Unique document ID
        """
        # Create hash from file path and modification time
        path_str = str(file_path.absolute())
        try:
            mtime = file_path.stat().st_mtime
            content = f"{path_str}_{mtime}"
        except:
            content = path_str
        
        return hashlib.md5(content.encode()).hexdigest()[:16]
    
    def get_processed_document(self, document_id: str) -> Optional[DocumentAnalysisResult]:
        """Get processed document by ID.
        
        Args:
            document_id: Document ID to retrieve
            
        Returns:
            DocumentAnalysisResult if found, None otherwise
        """
        with self.lock:
            return self.processed_documents.get(document_id)
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get processing statistics.
        
        Returns:
            Dictionary of processing statistics
        """
        with self.lock:
            return self.stats.copy()
    
    def get_capabilities(self) -> Dict[str, bool]:
        """Get pipeline capabilities.
        
        Returns:
            Dictionary of capability flags
        """
        return {
            'document_parsing': True,
            'text_analysis': self.config.enable_text_analysis,
            'embedding_generation': self.config.enable_embedding,
            'categorization': self.config.enable_categorization,
            'quality_assessment': self.config.enable_quality_assessment,
            'vectorization': self.config.enable_vectorization,
            'relationship_detection': self.config.enable_relationship_detection,
            'llm_enhancement': self.config.enable_llm_enhancement and self.llm_handler is not None,
            'batch_processing': True,
            'parallel_processing': True
        }
    
    def clear_processed_documents(self):
        """Clear processed documents cache."""
        with self.lock:
            self.processed_documents.clear()
            self.stats = {
                'total_processed': 0,
                'successful_processed': 0,
                'failed_processed': 0,
                'total_processing_time': 0.0,
                'average_processing_time': 0.0
            }
    
    def export_results(self, output_path: Union[str, Path], 
                      format: str = 'json') -> bool:
        """Export processing results to file.
        
        Args:
            output_path: Output file path
            format: Export format ('json', 'csv')
            
        Returns:
            True if export successful
        """
        try:
            output_path = Path(output_path)
            
            if format.lower() == 'json':
                # Export as JSON
                export_data = {
                    'stats': self.stats,
                    'current_batch': self.current_batch.__dict__ if self.current_batch else None,
                    'processed_documents': {
                        doc_id: {
                            'document_id': result.document_id,
                            'file_path': result.file_path,
                            'status': result.status.value,
                            'category': result.category.value if result.category else None,
                            'quality_score': result.quality_score,
                            'processing_time': result.processing_time,
                            'relationships_count': len(result.relationships),
                            'metadata': result.metadata,
                            'error_message': result.error_message
                        }
                        for doc_id, result in self.processed_documents.items()
                    }
                }
                
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Results exported to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to export results: {e}")
            return False
