"""Comprehensive unit tests for Document Analysis Pipeline.

This module tests all aspects of the document analysis pipeline including:
- Single document processing
- Batch processing with parallel execution
- Pipeline stage execution and error handling
- Configuration management and callbacks
- Statistics tracking and result export
- Integration with all processing components
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import tempfile
import json
from pathlib import Path
from dataclasses import dataclass
import time

# Test imports
from src.core.document_analysis_pipeline import (
    DocumentAnalysisPipeline,
    DocumentAnalysisResult,
    BatchProcessingResult,
    PipelineConfig,
    PipelineStage,
    ProcessingStatus,
    DocumentAnalysisPipelineError
)
from src.models.document_processor import ProcessingResult, DocumentType
from src.models.text_processor import TextAnalysisResult, ContentCategory, TextQuality
from src.models.embedding_handler import EmbeddingResult
from src.core.vector_store import DocumentMetadata
from src.models.llm_handler import GenerationResult


class TestPipelineStage(unittest.TestCase):
    """Test PipelineStage enum."""
    
    def test_pipeline_stages(self):
        """Test pipeline stage enumeration."""
        stages = [
            PipelineStage.INGESTION,
            PipelineStage.PARSING,
            PipelineStage.TEXT_ANALYSIS,
            PipelineStage.EMBEDDING,
            PipelineStage.CATEGORIZATION,
            PipelineStage.QUALITY_ASSESSMENT,
            PipelineStage.VECTORIZATION,
            PipelineStage.RELATIONSHIP_DETECTION,
            PipelineStage.METADATA_ENRICHMENT,
            PipelineStage.COMPLETED,
            PipelineStage.ERROR
        ]
        
        for stage in stages:
            self.assertIsInstance(stage.value, str)
            self.assertTrue(len(stage.value) > 0)


class TestProcessingStatus(unittest.TestCase):
    """Test ProcessingStatus enum."""
    
    def test_processing_statuses(self):
        """Test processing status enumeration."""
        statuses = [
            ProcessingStatus.PENDING,
            ProcessingStatus.PROCESSING,
            ProcessingStatus.COMPLETED,
            ProcessingStatus.FAILED,
            ProcessingStatus.SKIPPED
        ]
        
        for status in statuses:
            self.assertIsInstance(status.value, str)
            self.assertTrue(len(status.value) > 0)


class TestDataClasses(unittest.TestCase):
    """Test data classes used in pipeline."""
    
    def test_document_analysis_result(self):
        """Test DocumentAnalysisResult data class."""
        result = DocumentAnalysisResult(
            document_id="test_doc_123",
            file_path="/path/to/test.pdf"
        )
        
        self.assertEqual(result.document_id, "test_doc_123")
        self.assertEqual(result.file_path, "/path/to/test.pdf")
        self.assertIsNone(result.processing_result)
        self.assertIsNone(result.text_analysis)
        self.assertIsNone(result.embedding_result)
        self.assertIsNone(result.category)
        self.assertEqual(result.quality_score, 0.0)
        self.assertEqual(result.relationships, [])
        self.assertEqual(result.metadata, {})
        self.assertEqual(result.processing_time, 0.0)
        self.assertEqual(result.status, ProcessingStatus.PENDING)
        self.assertEqual(result.error_message, "")
        self.assertEqual(result.stage_completed, PipelineStage.INGESTION)
    
    def test_batch_processing_result(self):
        """Test BatchProcessingResult data class."""
        result = BatchProcessingResult()
        
        self.assertEqual(result.total_documents, 0)
        self.assertEqual(result.successful_documents, 0)
        self.assertEqual(result.failed_documents, 0)
        self.assertEqual(result.skipped_documents, 0)
        self.assertEqual(result.total_processing_time, 0.0)
        self.assertEqual(result.average_processing_time, 0.0)
        self.assertEqual(result.results, [])
        self.assertEqual(result.error_summary, {})
    
    def test_pipeline_config(self):
        """Test PipelineConfig data class."""
        config = PipelineConfig()
        
        self.assertTrue(config.enable_text_analysis)
        self.assertTrue(config.enable_embedding)
        self.assertTrue(config.enable_categorization)
        self.assertTrue(config.enable_quality_assessment)
        self.assertTrue(config.enable_vectorization)
        self.assertTrue(config.enable_relationship_detection)
        self.assertFalse(config.enable_llm_enhancement)
        self.assertEqual(config.max_workers, 4)
        self.assertEqual(config.chunk_size, 1000)
        self.assertEqual(config.similarity_threshold, 0.8)
        self.assertEqual(config.batch_size, 10)
        self.assertEqual(config.timeout_seconds, 300)


class TestDocumentAnalysisPipeline(unittest.TestCase):
    """Test DocumentAnalysisPipeline class."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Mock settings
        self.mock_settings = Mock()
        
        # Create pipeline with mocked components
        with patch('src.core.document_analysis_pipeline.DocumentProcessor'), \
             patch('src.core.document_analysis_pipeline.TextProcessor'), \
             patch('src.core.document_analysis_pipeline.EmbeddingHandler'), \
             patch('src.core.document_analysis_pipeline.VectorStore'):
            
            self.pipeline = DocumentAnalysisPipeline(self.mock_settings)
        
        # Mock components
        self.pipeline.document_processor = Mock()
        self.pipeline.text_processor = Mock()
        self.pipeline.embedding_handler = Mock()
        self.pipeline.vector_store = Mock()
        
        # Create test file
        self.test_file = tempfile.NamedTemporaryFile(delete=False, suffix='.txt')
        self.test_file.write(b"Test document content for analysis.")
        self.test_file.close()
        self.test_file_path = Path(self.test_file.name)
    
    def tearDown(self):
        """Clean up test fixtures."""
        if self.test_file_path.exists():
            self.test_file_path.unlink()
    
    def test_initialization(self):
        """Test pipeline initialization."""
        self.assertIsNotNone(self.pipeline.document_processor)
        self.assertIsNotNone(self.pipeline.text_processor)
        self.assertIsNotNone(self.pipeline.embedding_handler)
        self.assertIsNotNone(self.pipeline.vector_store)
        self.assertIsNone(self.pipeline.llm_handler)
        self.assertIsInstance(self.pipeline.config, PipelineConfig)
        self.assertFalse(self.pipeline.is_processing)
        self.assertEqual(self.pipeline.processed_documents, {})
    
    def test_configure(self):
        """Test pipeline configuration."""
        config = PipelineConfig(
            enable_text_analysis=False,
            enable_llm_enhancement=True,
            max_workers=8
        )
        
        with patch('src.core.document_analysis_pipeline.LLMHandler') as mock_llm:
            mock_llm_instance = Mock()
            mock_llm.return_value = mock_llm_instance
            
            self.pipeline.configure(config)
            
            self.assertEqual(self.pipeline.config, config)
            self.assertEqual(self.pipeline.llm_handler, mock_llm_instance)
    
    def test_set_callbacks(self):
        """Test callback setting."""
        progress_callback = Mock()
        completion_callback = Mock()
        error_callback = Mock()
        
        self.pipeline.set_callbacks(
            progress_callback=progress_callback,
            completion_callback=completion_callback,
            error_callback=error_callback
        )
        
        self.assertEqual(self.pipeline.progress_callback, progress_callback)
        self.assertEqual(self.pipeline.completion_callback, completion_callback)
        self.assertEqual(self.pipeline.error_callback, error_callback)
    
    @patch('src.core.document_analysis_pipeline.ValidationUtils.validate_file_path')
    def test_process_document_success(self, mock_validate):
        """Test successful single document processing."""
        mock_validate.return_value = True
        
        # Mock processing results
        processing_result = ProcessingResult(
            text="Test document content",
            metadata={'title': 'Test Document', 'word_count': 3},
            document_type=DocumentType.TEXT,
            success=True
        )
        
        text_analysis = TextAnalysisResult(
            language=Mock(language='en', confidence=0.95),
            keywords=Mock(keywords=['test', 'document']),
            entities=[],
            categories=[ContentCategory.TECHNICAL],
            quality=TextQuality.GOOD
        )
        
        embedding_result = EmbeddingResult(
            embeddings=[[0.1, 0.2, 0.3]],
            model_name='test-model',
            processing_time=0.1
        )
        
        self.pipeline.document_processor.process_document.return_value = processing_result
        self.pipeline.text_processor.analyze_text.return_value = text_analysis
        self.pipeline.embedding_handler.encode_texts.return_value = embedding_result
        self.pipeline.vector_store.add_document_with_embedding.return_value = "doc_123"
        self.pipeline.vector_store.search_by_embedding.return_value = []
        
        # Process document
        result = self.pipeline.process_document(self.test_file_path)
        
        # Verify result
        self.assertEqual(result.status, ProcessingStatus.COMPLETED)
        self.assertEqual(result.stage_completed, PipelineStage.COMPLETED)
        self.assertIsNotNone(result.processing_result)
        self.assertIsNotNone(result.text_analysis)
        self.assertIsNotNone(result.embedding_result)
        self.assertEqual(result.category, ContentCategory.TECHNICAL)
        self.assertGreater(result.quality_score, 0)
        self.assertIsInstance(result.metadata, dict)
        self.assertGreater(result.processing_time, 0)
    
    @patch('src.core.document_analysis_pipeline.ValidationUtils.validate_file_path')
    def test_process_document_failure(self, mock_validate):
        """Test document processing failure."""
        mock_validate.return_value = True
        
        # Mock processing failure
        self.pipeline.document_processor.process_document.side_effect = Exception("Processing failed")
        
        # Process document
        result = self.pipeline.process_document(self.test_file_path)
        
        # Verify failure
        self.assertEqual(result.status, ProcessingStatus.FAILED)
        self.assertEqual(result.stage_completed, PipelineStage.ERROR)
        self.assertIn("Processing failed", result.error_message)
    
    def test_process_batch_success(self):
        """Test successful batch processing."""
        # Create multiple test files
        test_files = []
        for i in range(3):
            test_file = tempfile.NamedTemporaryFile(delete=False, suffix=f'_test_{i}.txt')
            test_file.write(f"Test document {i} content".encode())
            test_file.close()
            test_files.append(Path(test_file.name))
        
        try:
            # Mock successful processing for all documents
            with patch.object(self.pipeline, 'process_document') as mock_process:
                mock_results = []
                for i, file_path in enumerate(test_files):
                    result = DocumentAnalysisResult(
                        document_id=f"doc_{i}",
                        file_path=str(file_path),
                        status=ProcessingStatus.COMPLETED,
                        processing_time=0.1
                    )
                    mock_results.append(result)
                
                mock_process.side_effect = mock_results
                
                # Process batch
                batch_result = self.pipeline.process_batch(test_files)
                
                # Verify batch result
                self.assertEqual(batch_result.total_documents, 3)
                self.assertEqual(batch_result.successful_documents, 3)
                self.assertEqual(batch_result.failed_documents, 0)
                self.assertEqual(len(batch_result.results), 3)
                self.assertGreater(batch_result.total_processing_time, 0)
        
        finally:
            # Clean up test files
            for test_file in test_files:
                if test_file.exists():
                    test_file.unlink()
    
    def test_process_batch_with_failures(self):
        """Test batch processing with some failures."""
        test_files = [self.test_file_path, self.test_file_path]
        
        # Mock mixed results
        with patch.object(self.pipeline, 'process_document') as mock_process:
            success_result = DocumentAnalysisResult(
                document_id="doc_success",
                file_path=str(self.test_file_path),
                status=ProcessingStatus.COMPLETED
            )
            
            failure_result = DocumentAnalysisResult(
                document_id="doc_failure",
                file_path=str(self.test_file_path),
                status=ProcessingStatus.FAILED,
                error_message="Test failure"
            )
            
            mock_process.side_effect = [success_result, failure_result]
            
            # Process batch
            batch_result = self.pipeline.process_batch(test_files)
            
            # Verify mixed results
            self.assertEqual(batch_result.total_documents, 2)
            self.assertEqual(batch_result.successful_documents, 1)
            self.assertEqual(batch_result.failed_documents, 1)
    
    def test_process_batch_already_processing(self):
        """Test batch processing when already processing."""
        self.pipeline.is_processing = True
        
        with self.assertRaises(DocumentAnalysisPipelineError):
            self.pipeline.process_batch([self.test_file_path])
    
    def test_generate_document_id(self):
        """Test document ID generation."""
        doc_id = self.pipeline._generate_document_id(self.test_file_path)
        
        self.assertIsInstance(doc_id, str)
        self.assertEqual(len(doc_id), 16)  # MD5 hash truncated to 16 chars
        
        # Same file should generate same ID
        doc_id2 = self.pipeline._generate_document_id(self.test_file_path)
        self.assertEqual(doc_id, doc_id2)
    
    def test_get_processed_document(self):
        """Test retrieving processed document."""
        # Add a processed document
        result = DocumentAnalysisResult(
            document_id="test_doc",
            file_path=str(self.test_file_path)
        )
        self.pipeline.processed_documents["test_doc"] = result
        
        # Retrieve document
        retrieved = self.pipeline.get_processed_document("test_doc")
        self.assertEqual(retrieved, result)
        
        # Non-existent document
        non_existent = self.pipeline.get_processed_document("non_existent")
        self.assertIsNone(non_existent)
    
    def test_get_processing_stats(self):
        """Test processing statistics retrieval."""
        stats = self.pipeline.get_processing_stats()
        
        self.assertIsInstance(stats, dict)
        self.assertIn('total_processed', stats)
        self.assertIn('successful_processed', stats)
        self.assertIn('failed_processed', stats)
        self.assertIn('total_processing_time', stats)
        self.assertIn('average_processing_time', stats)
    
    def test_get_capabilities(self):
        """Test capabilities reporting."""
        capabilities = self.pipeline.get_capabilities()
        
        self.assertIsInstance(capabilities, dict)
        self.assertTrue(capabilities['document_parsing'])
        self.assertTrue(capabilities['batch_processing'])
        self.assertTrue(capabilities['parallel_processing'])
        self.assertFalse(capabilities['llm_enhancement'])  # No LLM handler
    
    def test_clear_processed_documents(self):
        """Test clearing processed documents."""
        # Add some processed documents
        result = DocumentAnalysisResult(
            document_id="test_doc",
            file_path=str(self.test_file_path)
        )
        self.pipeline.processed_documents["test_doc"] = result
        self.pipeline.stats['total_processed'] = 1
        
        # Clear documents
        self.pipeline.clear_processed_documents()
        
        # Verify cleared
        self.assertEqual(len(self.pipeline.processed_documents), 0)
        self.assertEqual(self.pipeline.stats['total_processed'], 0)
    
    def test_export_results_json(self):
        """Test exporting results to JSON."""
        # Add some test data
        result = DocumentAnalysisResult(
            document_id="test_doc",
            file_path=str(self.test_file_path),
            status=ProcessingStatus.COMPLETED,
            category=ContentCategory.TECHNICAL,
            quality_score=0.8,
            metadata={'test': 'data'}
        )
        self.pipeline.processed_documents["test_doc"] = result
        self.pipeline.stats['total_processed'] = 1
        
        # Export to temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as temp_file:
            temp_path = Path(temp_file.name)
        
        try:
            success = self.pipeline.export_results(temp_path, format='json')
            self.assertTrue(success)
            
            # Verify exported data
            with open(temp_path, 'r', encoding='utf-8') as f:
                exported_data = json.load(f)
            
            self.assertIn('stats', exported_data)
            self.assertIn('processed_documents', exported_data)
            self.assertIn('test_doc', exported_data['processed_documents'])
            
        finally:
            if temp_path.exists():
                temp_path.unlink()


class TestDocumentAnalysisPipelineIntegration(unittest.TestCase):
    """Integration tests for Document Analysis Pipeline."""
    
    def setUp(self):
        """Set up integration test fixtures."""
        self.mock_settings = Mock()
        
        # Create pipeline with real component structure but mocked internals
        with patch('src.core.document_analysis_pipeline.DocumentProcessor'), \
             patch('src.core.document_analysis_pipeline.TextProcessor'), \
             patch('src.core.document_analysis_pipeline.EmbeddingHandler'), \
             patch('src.core.document_analysis_pipeline.VectorStore'):
            
            self.pipeline = DocumentAnalysisPipeline(self.mock_settings)
        
        # Create test document
        self.test_content = "This is a comprehensive test document for analysis. It contains multiple sentences and technical content."
        self.test_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt', encoding='utf-8')
        self.test_file.write(self.test_content)
        self.test_file.close()
        self.test_file_path = Path(self.test_file.name)
    
    def tearDown(self):
        """Clean up integration test fixtures."""
        if self.test_file_path.exists():
            self.test_file_path.unlink()
    
    @patch('src.core.document_analysis_pipeline.ValidationUtils.validate_file_path')
    def test_end_to_end_document_processing(self, mock_validate):
        """Test complete end-to-end document processing workflow."""
        mock_validate.return_value = True
        
        # Mock all component responses
        processing_result = ProcessingResult(
            text=self.test_content,
            metadata={
                'title': 'Test Document',
                'file_size': len(self.test_content),
                'word_count': len(self.test_content.split()),
                'character_count': len(self.test_content)
            },
            document_type=DocumentType.TEXT,
            success=True
        )
        
        text_analysis = TextAnalysisResult(
            language=Mock(language='en', confidence=0.95),
            keywords=Mock(keywords=['test', 'document', 'analysis']),
            entities=['test', 'document'],
            categories=[ContentCategory.TECHNICAL],
            quality=TextQuality.GOOD
        )
        
        embedding_result = EmbeddingResult(
            embeddings=[[0.1, 0.2, 0.3, 0.4, 0.5]],
            model_name='test-embedding-model',
            processing_time=0.05
        )
        
        # Configure mocks
        self.pipeline.document_processor.process_document.return_value = processing_result
        self.pipeline.text_processor.analyze_text.return_value = text_analysis
        self.pipeline.embedding_handler.encode_texts.return_value = embedding_result
        self.pipeline.vector_store.add_document_with_embedding.return_value = "vector_doc_123"
        self.pipeline.vector_store.search_by_embedding.return_value = []
        
        # Configure pipeline for full processing
        config = PipelineConfig(
            enable_text_analysis=True,
            enable_embedding=True,
            enable_categorization=True,
            enable_quality_assessment=True,
            enable_vectorization=True,
            enable_relationship_detection=True,
            enable_llm_enhancement=False
        )
        self.pipeline.configure(config)
        
        # Process document
        result = self.pipeline.process_document(self.test_file_path)
        
        # Verify complete processing
        self.assertEqual(result.status, ProcessingStatus.COMPLETED)
        self.assertEqual(result.stage_completed, PipelineStage.COMPLETED)
        
        # Verify all stages completed
        self.assertIsNotNone(result.processing_result)
        self.assertIsNotNone(result.text_analysis)
        self.assertIsNotNone(result.embedding_result)
        self.assertEqual(result.category, ContentCategory.TECHNICAL)
        self.assertGreater(result.quality_score, 0)
        self.assertIsInstance(result.metadata, dict)
        
        # Verify metadata enrichment
        self.assertIn('document_id', result.metadata)
        self.assertIn('file_path', result.metadata)
        self.assertIn('processing_time', result.metadata)
        self.assertIn('quality_score', result.metadata)
        self.assertIn('category', result.metadata)
        self.assertIn('language', result.metadata)
        self.assertIn('embedding_model', result.metadata)
        
        # Verify component calls
        self.pipeline.document_processor.process_document.assert_called_once()
        self.pipeline.text_processor.analyze_text.assert_called_once()
        self.pipeline.embedding_handler.encode_texts.assert_called_once()
        self.pipeline.vector_store.add_document_with_embedding.assert_called_once()
    
    def test_batch_processing_with_callbacks(self):
        """Test batch processing with progress and completion callbacks."""
        # Create multiple test files
        test_files = []
        for i in range(3):
            test_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix=f'_test_{i}.txt', encoding='utf-8')
            test_file.write(f"Test document {i} content for batch processing.")
            test_file.close()
            test_files.append(Path(test_file.name))
        
        try:
            # Set up callbacks
            progress_calls = []
            completion_calls = []
            
            def progress_callback(progress, result):
                progress_calls.append((progress, result.document_id))
            
            def completion_callback(batch_result):
                completion_calls.append(batch_result)
            
            self.pipeline.set_callbacks(
                progress_callback=progress_callback,
                completion_callback=completion_callback
            )
            
            # Mock successful processing
            with patch.object(self.pipeline, 'process_document') as mock_process:
                mock_results = []
                for i, file_path in enumerate(test_files):
                    result = DocumentAnalysisResult(
                        document_id=f"batch_doc_{i}",
                        file_path=str(file_path),
                        status=ProcessingStatus.COMPLETED,
                        processing_time=0.1,
                        category=ContentCategory.TECHNICAL,
                        quality_score=0.8
                    )
                    mock_results.append(result)
                
                mock_process.side_effect = mock_results
                
                # Process batch
                batch_result = self.pipeline.process_batch(test_files)
                
                # Verify batch processing
                self.assertEqual(batch_result.total_documents, 3)
                self.assertEqual(batch_result.successful_documents, 3)
                self.assertEqual(batch_result.failed_documents, 0)
                
                # Verify callbacks were called
                self.assertEqual(len(progress_calls), 3)
                self.assertEqual(len(completion_calls), 1)
                
                # Verify progress callback data
                for i, (progress, doc_id) in enumerate(progress_calls):
                    expected_progress = (i + 1) / 3 * 100
                    self.assertEqual(progress, expected_progress)
                    self.assertEqual(doc_id, f"batch_doc_{i}")
                
                # Verify completion callback data
                completed_batch = completion_calls[0]
                self.assertEqual(completed_batch.total_documents, 3)
                self.assertEqual(completed_batch.successful_documents, 3)
        
        finally:
            # Clean up test files
            for test_file in test_files:
                if test_file.exists():
                    test_file.unlink()
    
    def test_error_recovery_and_partial_processing(self):
        """Test error recovery and partial processing capabilities."""
        # Configure pipeline to continue on errors
        config = PipelineConfig(
            enable_text_analysis=True,
            enable_embedding=True,
            enable_categorization=True,
            enable_quality_assessment=True,
            enable_vectorization=False,  # Disable to test partial processing
            enable_relationship_detection=False
        )
        self.pipeline.configure(config)
        
        # Mock partial failure scenario
        processing_result = ProcessingResult(
            text=self.test_content,
            metadata={'title': 'Test Document'},
            document_type=DocumentType.TEXT,
            success=True
        )
        
        # Text analysis fails, but processing continues
        self.pipeline.document_processor.process_document.return_value = processing_result
        self.pipeline.text_processor.analyze_text.side_effect = Exception("Text analysis failed")
        self.pipeline.embedding_handler.encode_texts.return_value = EmbeddingResult(
            embeddings=[[0.1, 0.2, 0.3]],
            model_name='test-model',
            processing_time=0.1
        )
        
        with patch('src.core.document_analysis_pipeline.ValidationUtils.validate_file_path', return_value=True):
            # Process document
            result = self.pipeline.process_document(self.test_file_path)
            
            # Should complete despite text analysis failure
            self.assertEqual(result.status, ProcessingStatus.COMPLETED)
            self.assertIsNotNone(result.processing_result)
            self.assertIsNone(result.text_analysis)  # Failed stage
            self.assertIsNotNone(result.embedding_result)  # Subsequent stage succeeded
            self.assertEqual(result.category, ContentCategory.OTHER)  # Fallback category


if __name__ == '__main__':
    unittest.main()
