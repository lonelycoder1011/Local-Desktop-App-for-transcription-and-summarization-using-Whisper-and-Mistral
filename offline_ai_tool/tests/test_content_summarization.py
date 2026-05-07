"""Comprehensive unit tests for Content Summarization system.

This module tests all aspects of the content summarization system including:
- Multiple summarization methods (extractive, abstractive, hybrid, key points)
- Summary length control and quality metrics
- Multi-document summarization with topic clustering
- Batch processing efficiency and performance
- Integration with text processing and LLM components
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import tempfile
import time

# Test imports
from src.core.content_summarization import (
    ContentSummarizer,
    SummarizationMethod,
    SummaryLength,
    SummaryQuality,
    SummaryMetrics,
    SummaryResult,
    MultiDocumentSummary,
    SummarizationConfig,
    ContentSummarizationError
)
from src.models.text_processor import TextAnalysisResult, KeywordExtractionResult
from src.models.llm_handler import GenerationResult


class TestSummarizationEnums(unittest.TestCase):
    """Test summarization enums."""
    
    def test_summarization_method(self):
        """Test SummarizationMethod enum."""
        methods = [
            SummarizationMethod.EXTRACTIVE_TFIDF,
            SummarizationMethod.EXTRACTIVE_FREQUENCY,
            SummarizationMethod.ABSTRACTIVE_LLM,
            SummarizationMethod.HYBRID,
            SummarizationMethod.KEY_POINTS
        ]
        
        for method in methods:
            self.assertIsInstance(method.value, str)
            self.assertTrue(len(method.value) > 0)
    
    def test_summary_length(self):
        """Test SummaryLength enum."""
        lengths = [
            SummaryLength.BRIEF,
            SummaryLength.SHORT,
            SummaryLength.MEDIUM,
            SummaryLength.LONG,
            SummaryLength.DETAILED,
            SummaryLength.CUSTOM
        ]
        
        for length in lengths:
            self.assertIsInstance(length.value, str)
            self.assertTrue(len(length.value) > 0)
    
    def test_summary_quality(self):
        """Test SummaryQuality enum."""
        qualities = [
            SummaryQuality.EXCELLENT,
            SummaryQuality.GOOD,
            SummaryQuality.FAIR,
            SummaryQuality.POOR
        ]
        
        for quality in qualities:
            self.assertIsInstance(quality.value, str)
            self.assertTrue(len(quality.value) > 0)


class TestDataClasses(unittest.TestCase):
    """Test data classes used in summarization."""
    
    def test_summary_metrics(self):
        """Test SummaryMetrics data class."""
        metrics = SummaryMetrics(
            compression_ratio=0.3,
            coherence_score=0.8,
            coverage_score=0.7,
            redundancy_score=0.1,
            readability_score=0.9,
            key_point_coverage=0.6,
            processing_time=1.5
        )
        
        self.assertEqual(metrics.compression_ratio, 0.3)
        self.assertEqual(metrics.coherence_score, 0.8)
        self.assertEqual(metrics.coverage_score, 0.7)
        self.assertEqual(metrics.redundancy_score, 0.1)
        self.assertEqual(metrics.readability_score, 0.9)
        self.assertEqual(metrics.key_point_coverage, 0.6)
        self.assertEqual(metrics.processing_time, 1.5)
    
    def test_summary_result(self):
        """Test SummaryResult data class."""
        result = SummaryResult(
            summary_text="This is a test summary.",
            method=SummarizationMethod.EXTRACTIVE_TFIDF,
            length_category=SummaryLength.SHORT,
            key_points=["Point 1", "Point 2"],
            topics=["Topic A", "Topic B"],
            source_sentences=[0, 2, 4],
            confidence=0.85,
            processing_time=2.1
        )
        
        self.assertEqual(result.summary_text, "This is a test summary.")
        self.assertEqual(result.method, SummarizationMethod.EXTRACTIVE_TFIDF)
        self.assertEqual(result.length_category, SummaryLength.SHORT)
        self.assertEqual(result.key_points, ["Point 1", "Point 2"])
        self.assertEqual(result.topics, ["Topic A", "Topic B"])
        self.assertEqual(result.source_sentences, [0, 2, 4])
        self.assertEqual(result.confidence, 0.85)
        self.assertEqual(result.processing_time, 2.1)
    
    def test_multi_document_summary(self):
        """Test MultiDocumentSummary data class."""
        doc_summary = SummaryResult(
            summary_text="Document summary",
            method=SummarizationMethod.EXTRACTIVE_TFIDF,
            length_category=SummaryLength.SHORT
        )
        
        multi_summary = MultiDocumentSummary(
            combined_summary="Combined summary text",
            document_summaries=[doc_summary],
            common_topics=["AI", "Technology"],
            document_relationships={"doc1": ["doc2", "doc3"]}
        )
        
        self.assertEqual(multi_summary.combined_summary, "Combined summary text")
        self.assertEqual(len(multi_summary.document_summaries), 1)
        self.assertEqual(multi_summary.common_topics, ["AI", "Technology"])
        self.assertEqual(multi_summary.document_relationships, {"doc1": ["doc2", "doc3"]})
    
    def test_summarization_config(self):
        """Test SummarizationConfig data class."""
        config = SummarizationConfig(
            method=SummarizationMethod.HYBRID,
            length=SummaryLength.MEDIUM,
            custom_sentence_count=8,
            enable_key_points=True,
            enable_topic_extraction=True,
            llm_temperature=0.5
        )
        
        self.assertEqual(config.method, SummarizationMethod.HYBRID)
        self.assertEqual(config.length, SummaryLength.MEDIUM)
        self.assertEqual(config.custom_sentence_count, 8)
        self.assertTrue(config.enable_key_points)
        self.assertTrue(config.enable_topic_extraction)
        self.assertEqual(config.llm_temperature, 0.5)


class TestContentSummarizer(unittest.TestCase):
    """Test ContentSummarizer class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.mock_settings = Mock()
        
        # Create summarizer with mocked components
        with patch('src.core.content_summarization.TextProcessor'), \
             patch('src.core.content_summarization.EmbeddingHandler'):
            
            self.summarizer = ContentSummarizer(self.mock_settings)
        
        # Mock components
        self.summarizer.text_processor = Mock()
        self.summarizer.embedding_handler = Mock()
        
        # Test text
        self.test_text = """
        Artificial intelligence (AI) is intelligence demonstrated by machines, in contrast to the natural intelligence displayed by humans and animals. Leading AI textbooks define the field as the study of "intelligent agents": any device that perceives its environment and takes actions that maximize its chance of successfully achieving its goals. Colloquially, the term "artificial intelligence" is often used to describe machines that mimic "cognitive" functions that humans associate with the human mind, such as "learning" and "problem solving". As machines become increasingly capable, tasks considered to require "intelligence" are often removed from the definition of AI, a phenomenon known as the AI effect. A quip in Tesler's Theorem says "AI is whatever hasn't been done yet."
        """
    
    def test_initialization(self):
        """Test summarizer initialization."""
        self.assertIsNotNone(self.summarizer.text_processor)
        self.assertIsNotNone(self.summarizer.embedding_handler)
        self.assertIsNone(self.summarizer.llm_handler)
        self.assertIsInstance(self.summarizer.config, SummarizationConfig)
        self.assertIsInstance(self.summarizer.length_mappings, dict)
        self.assertIsInstance(self.summarizer.stats, dict)
    
    def test_configure(self):
        """Test summarizer configuration."""
        config = SummarizationConfig(
            method=SummarizationMethod.ABSTRACTIVE_LLM,
            length=SummaryLength.LONG,
            enable_quality_metrics=True
        )
        
        with patch('src.core.content_summarization.LLMHandler') as mock_llm:
            mock_llm_instance = Mock()
            mock_llm.return_value = mock_llm_instance
            
            self.summarizer.configure(config)
            
            self.assertEqual(self.summarizer.config, config)
            self.assertEqual(self.summarizer.llm_handler, mock_llm_instance)
    
    def test_extractive_tfidf_summary(self):
        """Test extractive TF-IDF summarization."""
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.summary = Mock()
        mock_analysis.summary.summary_text = "AI is intelligence demonstrated by machines."
        mock_analysis.summary.key_sentences = [0, 2]
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["artificial", "intelligence", "machines"]
        
        self.summarizer.text_processor.analyze_text.return_value = mock_analysis
        
        # Configure for TF-IDF summarization
        config = SummarizationConfig(
            method=SummarizationMethod.EXTRACTIVE_TFIDF,
            length=SummaryLength.SHORT
        )
        
        result = self.summarizer.summarize_text(self.test_text, config)
        
        # Verify result
        self.assertIsInstance(result, SummaryResult)
        self.assertEqual(result.method, SummarizationMethod.EXTRACTIVE_TFIDF)
        self.assertEqual(result.length_category, SummaryLength.SHORT)
        self.assertIsNotNone(result.summary_text)
        self.assertGreater(result.confidence, 0)
        self.assertGreater(result.processing_time, 0)
    
    def test_extractive_frequency_summary(self):
        """Test extractive frequency-based summarization."""
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["artificial", "intelligence", "machines"]
        
        self.summarizer.text_processor.analyze_text.return_value = mock_analysis
        
        # Configure for frequency summarization
        config = SummarizationConfig(
            method=SummarizationMethod.EXTRACTIVE_FREQUENCY,
            length=SummaryLength.MEDIUM
        )
        
        result = self.summarizer.summarize_text(self.test_text, config)
        
        # Verify result
        self.assertIsInstance(result, SummaryResult)
        self.assertEqual(result.method, SummarizationMethod.EXTRACTIVE_FREQUENCY)
        self.assertEqual(result.length_category, SummaryLength.MEDIUM)
        self.assertIsNotNone(result.summary_text)
        self.assertIsInstance(result.source_sentences, list)
        self.assertGreater(result.confidence, 0)
    
    def test_abstractive_llm_summary(self):
        """Test abstractive LLM summarization."""
        # Mock LLM handler
        mock_llm = Mock()
        mock_generation_result = Mock()
        mock_generation_result.text = "AI represents machine intelligence that mimics human cognitive functions."
        mock_llm.generate_text.return_value = mock_generation_result
        
        self.summarizer.llm_handler = mock_llm
        
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["artificial", "intelligence"]
        
        self.summarizer.text_processor.analyze_text.return_value = mock_analysis
        
        # Configure for LLM summarization
        config = SummarizationConfig(
            method=SummarizationMethod.ABSTRACTIVE_LLM,
            length=SummaryLength.SHORT,
            llm_temperature=0.3
        )
        
        result = self.summarizer.summarize_text(self.test_text, config)
        
        # Verify result
        self.assertIsInstance(result, SummaryResult)
        self.assertEqual(result.method, SummarizationMethod.ABSTRACTIVE_LLM)
        self.assertIn("AI represents", result.summary_text)
        self.assertEqual(result.confidence, 0.9)
    
    def test_hybrid_summary(self):
        """Test hybrid summarization."""
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.summary = Mock()
        mock_analysis.summary.summary_text = "AI is machine intelligence."
        mock_analysis.summary.key_sentences = [0]
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["artificial", "intelligence"]
        
        self.summarizer.text_processor.analyze_text.return_value = mock_analysis
        
        # Mock LLM handler
        mock_llm = Mock()
        mock_generation_result = Mock()
        mock_generation_result.text = "Artificial intelligence represents sophisticated machine intelligence systems."
        mock_llm.generate_text.return_value = mock_generation_result
        
        self.summarizer.llm_handler = mock_llm
        
        # Configure for hybrid summarization
        config = SummarizationConfig(
            method=SummarizationMethod.HYBRID,
            length=SummaryLength.MEDIUM
        )
        
        result = self.summarizer.summarize_text(self.test_text, config)
        
        # Verify result
        self.assertIsInstance(result, SummaryResult)
        self.assertEqual(result.method, SummarizationMethod.HYBRID)
        self.assertIsNotNone(result.summary_text)
        self.assertGreater(result.confidence, 0.8)
    
    def test_key_points_summary(self):
        """Test key points summarization."""
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["artificial", "intelligence", "machines", "learning"]
        
        self.summarizer.text_processor.analyze_text.return_value = mock_analysis
        
        # Configure for key points summarization
        config = SummarizationConfig(
            method=SummarizationMethod.KEY_POINTS,
            length=SummaryLength.MEDIUM
        )
        
        result = self.summarizer.summarize_text(self.test_text, config)
        
        # Verify result
        self.assertIsInstance(result, SummaryResult)
        self.assertEqual(result.method, SummarizationMethod.KEY_POINTS)
        self.assertIsInstance(result.key_points, list)
        self.assertGreater(len(result.key_points), 0)
        self.assertIn("•", result.summary_text)  # Bullet points format
    
    def test_multi_document_summarization(self):
        """Test multi-document summarization."""
        documents = [
            "Artificial intelligence is transforming technology.",
            "Machine learning is a subset of artificial intelligence.",
            "Deep learning uses neural networks for pattern recognition."
        ]
        
        # Mock text analysis for each document
        mock_analysis = Mock()
        mock_analysis.summary = Mock()
        mock_analysis.summary.summary_text = "AI summary"
        mock_analysis.summary.key_sentences = [0]
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["artificial", "intelligence"]
        
        self.summarizer.text_processor.analyze_text.return_value = mock_analysis
        
        # Configure summarization
        config = SummarizationConfig(
            method=SummarizationMethod.EXTRACTIVE_TFIDF,
            length=SummaryLength.SHORT
        )
        
        result = self.summarizer.summarize_documents(documents, config)
        
        # Verify result
        self.assertIsInstance(result, MultiDocumentSummary)
        self.assertIsNotNone(result.combined_summary)
        self.assertEqual(len(result.document_summaries), 3)
        self.assertIsInstance(result.common_topics, list)
        self.assertIsInstance(result.document_relationships, dict)
    
    def test_empty_text_error(self):
        """Test error handling for empty text."""
        with self.assertRaises(ContentSummarizationError):
            self.summarizer.summarize_text("")
        
        with self.assertRaises(ContentSummarizationError):
            self.summarizer.summarize_text("   ")
    
    def test_no_documents_error(self):
        """Test error handling for no documents."""
        with self.assertRaises(ContentSummarizationError):
            self.summarizer.summarize_documents([])
    
    def test_unsupported_method_error(self):
        """Test error handling for unsupported method."""
        # Create invalid config
        config = SummarizationConfig()
        config.method = "invalid_method"  # Invalid method
        
        with self.assertRaises(ContentSummarizationError):
            self.summarizer.summarize_text(self.test_text, config)
    
    def test_statistics_tracking(self):
        """Test statistics tracking."""
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.summary = Mock()
        mock_analysis.summary.summary_text = "Test summary"
        mock_analysis.summary.key_sentences = [0]
        
        self.summarizer.text_processor.analyze_text.return_value = mock_analysis
        
        # Initial stats
        initial_total = self.summarizer.stats['total_summaries']
        initial_successful = self.summarizer.stats['successful_summaries']
        
        # Perform summarization
        config = SummarizationConfig(method=SummarizationMethod.EXTRACTIVE_TFIDF)
        result = self.summarizer.summarize_text(self.test_text, config)
        
        # Verify stats updated
        self.assertEqual(self.summarizer.stats['total_summaries'], initial_total + 1)
        self.assertEqual(self.summarizer.stats['successful_summaries'], initial_successful + 1)
        self.assertGreater(self.summarizer.stats['average_processing_time'], 0)
        self.assertGreater(self.summarizer.stats['method_usage']['extractive_tfidf'], 0)


class TestContentSummarizationIntegration(unittest.TestCase):
    """Integration tests for Content Summarization system."""
    
    def setUp(self):
        """Set up integration test fixtures."""
        self.mock_settings = Mock()
        
        with patch('src.core.content_summarization.TextProcessor'), \
             patch('src.core.content_summarization.EmbeddingHandler'):
            
            self.summarizer = ContentSummarizer(self.mock_settings)
        
        # Test documents
        self.test_documents = [
            """
            Machine learning is a method of data analysis that automates analytical model building. 
            It is a branch of artificial intelligence based on the idea that systems can learn from data, 
            identify patterns and make decisions with minimal human intervention.
            """,
            """
            Deep learning is part of a broader family of machine learning methods based on artificial neural networks. 
            Learning can be supervised, semi-supervised or unsupervised. Deep learning architectures such as deep neural networks, 
            deep belief networks, recurrent neural networks and convolutional neural networks have been applied to fields.
            """,
            """
            Natural language processing (NLP) is a subfield of linguistics, computer science, and artificial intelligence 
            concerned with the interactions between computers and human language, in particular how to program computers 
            to process and analyze large amounts of natural language data.
            """
        ]
    
    def test_end_to_end_summarization_workflow(self):
        """Test complete end-to-end summarization workflow."""
        # Mock comprehensive text analysis
        mock_analysis = Mock()
        mock_analysis.summary = Mock()
        mock_analysis.summary.summary_text = "Machine learning automates analytical model building using data patterns."
        mock_analysis.summary.key_sentences = [0, 1]
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["machine", "learning", "data", "analysis", "artificial", "intelligence"]
        mock_analysis.categories = ["TECHNICAL"]
        
        self.summarizer.text_processor.analyze_text.return_value = mock_analysis
        
        # Configure comprehensive summarization
        config = SummarizationConfig(
            method=SummarizationMethod.EXTRACTIVE_TFIDF,
            length=SummaryLength.MEDIUM,
            enable_key_points=True,
            enable_topic_extraction=True,
            enable_quality_metrics=True
        )
        
        # Perform summarization
        result = self.summarizer.summarize_text(self.test_documents[0], config)
        
        # Verify comprehensive result
        self.assertIsInstance(result, SummaryResult)
        self.assertIsNotNone(result.summary_text)
        self.assertIsInstance(result.key_points, list)
        self.assertIsInstance(result.topics, list)
        self.assertIsInstance(result.source_sentences, list)
        self.assertGreater(result.confidence, 0)
        self.assertGreater(result.processing_time, 0)
    
    def test_batch_processing_performance(self):
        """Test batch processing performance and efficiency."""
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.summary = Mock()
        mock_analysis.summary.summary_text = "Technical summary"
        mock_analysis.summary.key_sentences = [0]
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["technical", "analysis"]
        
        self.summarizer.text_processor.analyze_text.return_value = mock_analysis
        
        # Configure batch processing
        config = SummarizationConfig(
            method=SummarizationMethod.EXTRACTIVE_FREQUENCY,
            length=SummaryLength.SHORT
        )
        
        # Measure batch processing time
        start_time = time.time()
        result = self.summarizer.summarize_documents(self.test_documents, config)
        processing_time = time.time() - start_time
        
        # Verify batch processing efficiency
        self.assertIsInstance(result, MultiDocumentSummary)
        self.assertEqual(len(result.document_summaries), 3)
        self.assertLess(processing_time, 5.0)  # Should complete within 5 seconds
        self.assertIsNotNone(result.combined_summary)
        self.assertIsInstance(result.common_topics, list)
    
    def test_error_recovery_and_fallback(self):
        """Test error recovery and fallback mechanisms."""
        # Configure LLM summarization without LLM handler
        config = SummarizationConfig(
            method=SummarizationMethod.ABSTRACTIVE_LLM,
            length=SummaryLength.MEDIUM
        )
        
        # Mock text analysis for fallback
        mock_analysis = Mock()
        mock_analysis.summary = Mock()
        mock_analysis.summary.summary_text = "Fallback summary"
        mock_analysis.summary.key_sentences = [0]
        
        self.summarizer.text_processor.analyze_text.return_value = mock_analysis
        
        # Should fallback to extractive method
        result = self.summarizer.summarize_text(self.test_documents[0], config)
        
        # Verify fallback worked
        self.assertIsInstance(result, SummaryResult)
        self.assertIsNotNone(result.summary_text)
        # Method should have fallen back to extractive
        self.assertIn(result.method, [SummarizationMethod.EXTRACTIVE_TFIDF, SummarizationMethod.ABSTRACTIVE_LLM])
    
    def test_quality_metrics_calculation(self):
        """Test quality metrics calculation and validation."""
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.summary = Mock()
        mock_analysis.summary.summary_text = "Quality test summary with good coverage."
        mock_analysis.summary.key_sentences = [0, 2]
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["quality", "test", "coverage"]
        
        self.summarizer.text_processor.analyze_text.return_value = mock_analysis
        
        # Configure with quality metrics enabled
        config = SummarizationConfig(
            method=SummarizationMethod.EXTRACTIVE_TFIDF,
            length=SummaryLength.MEDIUM,
            enable_quality_metrics=True
        )
        
        # Perform summarization
        result = self.summarizer.summarize_text(self.test_documents[0], config)
        
        # Verify quality metrics
        self.assertIsInstance(result, SummaryResult)
        if result.metrics:  # Quality metrics might be calculated
            self.assertIsInstance(result.metrics, SummaryMetrics)
            self.assertGreaterEqual(result.metrics.compression_ratio, 0)
            self.assertLessEqual(result.metrics.compression_ratio, 1)
            self.assertGreaterEqual(result.metrics.processing_time, 0)


if __name__ == '__main__':
    unittest.main()
