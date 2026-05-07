"""Comprehensive unit tests for Document Classification system.

This module tests all aspects of the document classification system including:
- Multiple classification methods (keyword, embedding, LLM, rule-based, hybrid, topic modeling)
- Category management and custom category creation
- Rule-based classification with pattern matching
- Bulk classification and performance optimization
- Integration with text processing and embedding components
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import tempfile
import time

# Test imports
from src.core.document_classification import (
    DocumentClassifier,
    ClassificationMethod,
    ConfidenceLevel,
    CategoryType,
    DocumentCategory,
    ClassificationRule,
    ClassificationResult,
    BulkClassificationResult,
    TopicCluster,
    DocumentClassificationError
)
from src.models.text_processor import TextAnalysisResult, KeywordExtractionResult
from src.models.embedding_handler import EmbeddingResult, SimilarityResult
from src.models.llm_handler import GenerationResult


class TestClassificationEnums(unittest.TestCase):
    """Test classification enums."""
    
    def test_classification_method(self):
        """Test ClassificationMethod enum."""
        methods = [
            ClassificationMethod.KEYWORD_BASED,
            ClassificationMethod.EMBEDDING_SIMILARITY,
            ClassificationMethod.LLM_POWERED,
            ClassificationMethod.RULE_BASED,
            ClassificationMethod.HYBRID,
            ClassificationMethod.TOPIC_MODELING
        ]
        
        for method in methods:
            self.assertIsInstance(method.value, str)
            self.assertTrue(len(method.value) > 0)
    
    def test_confidence_level(self):
        """Test ConfidenceLevel enum."""
        levels = [
            ConfidenceLevel.VERY_HIGH,
            ConfidenceLevel.HIGH,
            ConfidenceLevel.MEDIUM,
            ConfidenceLevel.LOW,
            ConfidenceLevel.VERY_LOW
        ]
        
        for level in levels:
            self.assertIsInstance(level.value, str)
            self.assertTrue(len(level.value) > 0)
    
    def test_category_type(self):
        """Test CategoryType enum."""
        types = [
            CategoryType.PREDEFINED,
            CategoryType.CUSTOM,
            CategoryType.AUTO_GENERATED
        ]
        
        for cat_type in types:
            self.assertIsInstance(cat_type.value, str)
            self.assertTrue(len(cat_type.value) > 0)


class TestDataClasses(unittest.TestCase):
    """Test data classes used in classification."""
    
    def test_classification_rule(self):
        """Test ClassificationRule data class."""
        rule = ClassificationRule(
            rule_id="test_rule",
            name="Test Rule",
            description="A test classification rule",
            keywords=["test", "example"],
            patterns=[r"\btest\b"],
            category="technical",
            confidence_weight=1.5,
            enabled=True
        )
        
        self.assertEqual(rule.rule_id, "test_rule")
        self.assertEqual(rule.name, "Test Rule")
        self.assertEqual(rule.description, "A test classification rule")
        self.assertEqual(rule.keywords, ["test", "example"])
        self.assertEqual(rule.patterns, [r"\btest\b"])
        self.assertEqual(rule.category, "technical")
        self.assertEqual(rule.confidence_weight, 1.5)
        self.assertTrue(rule.enabled)
    
    def test_document_category(self):
        """Test DocumentCategory data class."""
        category = DocumentCategory(
            category_id="tech",
            name="Technical",
            description="Technical documents",
            category_type=CategoryType.PREDEFINED,
            keywords=["api", "documentation"],
            confidence_threshold=0.7,
            color="#2196F3"
        )
        
        self.assertEqual(category.category_id, "tech")
        self.assertEqual(category.name, "Technical")
        self.assertEqual(category.description, "Technical documents")
        self.assertEqual(category.category_type, CategoryType.PREDEFINED)
        self.assertEqual(category.keywords, ["api", "documentation"])
        self.assertEqual(category.confidence_threshold, 0.7)
        self.assertEqual(category.color, "#2196F3")
    
    def test_classification_result(self):
        """Test ClassificationResult data class."""
        result = ClassificationResult(
            document_id="doc_123",
            predicted_category="technical",
            confidence=0.85,
            confidence_level=ConfidenceLevel.HIGH,
            method_used=ClassificationMethod.HYBRID,
            alternative_categories=[("business", 0.6), ("academic", 0.4)],
            tags=["api", "guide"],
            topics=["programming", "documentation"],
            keywords=["function", "parameter", "return"],
            processing_time=0.15
        )
        
        self.assertEqual(result.document_id, "doc_123")
        self.assertEqual(result.predicted_category, "technical")
        self.assertEqual(result.confidence, 0.85)
        self.assertEqual(result.confidence_level, ConfidenceLevel.HIGH)
        self.assertEqual(result.method_used, ClassificationMethod.HYBRID)
        self.assertEqual(result.alternative_categories, [("business", 0.6), ("academic", 0.4)])
        self.assertEqual(result.tags, ["api", "guide"])
        self.assertEqual(result.topics, ["programming", "documentation"])
        self.assertEqual(result.keywords, ["function", "parameter", "return"])
        self.assertEqual(result.processing_time, 0.15)
    
    def test_bulk_classification_result(self):
        """Test BulkClassificationResult data class."""
        individual_result = ClassificationResult(
            document_id="doc_1",
            predicted_category="technical",
            confidence=0.8,
            confidence_level=ConfidenceLevel.HIGH,
            method_used=ClassificationMethod.KEYWORD_BASED
        )
        
        bulk_result = BulkClassificationResult(
            total_documents=10,
            successful_classifications=8,
            failed_classifications=2,
            processing_time=5.2,
            results=[individual_result],
            error_details={"doc_9": "Invalid format", "doc_10": "Empty content"},
            statistics={"average_confidence": 0.75, "success_rate": 0.8}
        )
        
        self.assertEqual(bulk_result.total_documents, 10)
        self.assertEqual(bulk_result.successful_classifications, 8)
        self.assertEqual(bulk_result.failed_classifications, 2)
        self.assertEqual(bulk_result.processing_time, 5.2)
        self.assertEqual(len(bulk_result.results), 1)
        self.assertEqual(bulk_result.error_details, {"doc_9": "Invalid format", "doc_10": "Empty content"})
        self.assertEqual(bulk_result.statistics, {"average_confidence": 0.75, "success_rate": 0.8})


class TestDocumentClassifier(unittest.TestCase):
    """Test DocumentClassifier class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.mock_settings = Mock()
        
        # Create classifier with mocked components
        with patch('src.core.document_classification.TextProcessor'), \
             patch('src.core.document_classification.EmbeddingHandler'):
            
            self.classifier = DocumentClassifier(self.mock_settings)
        
        # Mock components
        self.classifier.text_processor = Mock()
        self.classifier.embedding_handler = Mock()
        
        # Test documents
        self.technical_doc = """
        This API documentation describes the REST endpoints for user authentication.
        The authenticate function takes username and password parameters and returns
        a JWT token for subsequent API calls. See the technical specification for details.
        """
        
        self.business_doc = """
        Our quarterly business report shows strong revenue growth of 15% year-over-year.
        The marketing strategy has been successful in expanding our customer base.
        We recommend increasing the budget for digital advertising campaigns.
        """
        
        self.academic_doc = """
        This research paper analyzes the effectiveness of machine learning algorithms
        in natural language processing tasks. Our study compares various models
        and presents statistical analysis of their performance on benchmark datasets.
        """
    
    def test_initialization(self):
        """Test classifier initialization."""
        self.assertIsNotNone(self.classifier.text_processor)
        self.assertIsNotNone(self.classifier.embedding_handler)
        self.assertIsInstance(self.classifier.categories, dict)
        self.assertIsInstance(self.classifier.rules, dict)
        self.assertIsInstance(self.classifier.stats, dict)
        
        # Check predefined categories
        self.assertIn('technical', self.classifier.categories)
        self.assertIn('business', self.classifier.categories)
        self.assertIn('academic', self.classifier.categories)
    
    def test_keyword_based_classification(self):
        """Test keyword-based classification."""
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["api", "documentation", "function"]
        
        self.classifier.text_processor.analyze_text.return_value = mock_analysis
        
        # Classify technical document
        result = self.classifier.classify_document(
            self.technical_doc, 
            "tech_doc_1", 
            ClassificationMethod.KEYWORD_BASED
        )
        
        # Verify result
        self.assertIsInstance(result, ClassificationResult)
        self.assertEqual(result.document_id, "tech_doc_1")
        self.assertEqual(result.method_used, ClassificationMethod.KEYWORD_BASED)
        self.assertGreater(result.confidence, 0)
        self.assertIsInstance(result.confidence_level, ConfidenceLevel)
        self.assertIsInstance(result.alternative_categories, list)
    
    def test_embedding_similarity_classification(self):
        """Test embedding similarity classification."""
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["business", "revenue", "growth"]
        
        self.classifier.text_processor.analyze_text.return_value = mock_analysis
        
        # Mock embedding generation
        mock_doc_embedding = Mock()
        mock_doc_embedding.embeddings = [[0.1, 0.2, 0.3, 0.4, 0.5]]
        
        mock_cat_embedding = Mock()
        mock_cat_embedding.embeddings = [[0.2, 0.3, 0.4, 0.5, 0.6]]
        
        mock_similarity = Mock()
        mock_similarity.similarity_score = 0.8
        
        self.classifier.embedding_handler.encode_single_text.side_effect = [
            mock_doc_embedding, mock_cat_embedding, mock_cat_embedding, 
            mock_cat_embedding, mock_cat_embedding, mock_cat_embedding, mock_cat_embedding
        ]
        self.classifier.embedding_handler.compute_similarity.return_value = mock_similarity
        
        # Classify business document
        result = self.classifier.classify_document(
            self.business_doc,
            "business_doc_1",
            ClassificationMethod.EMBEDDING_SIMILARITY
        )
        
        # Verify result
        self.assertIsInstance(result, ClassificationResult)
        self.assertEqual(result.method_used, ClassificationMethod.EMBEDDING_SIMILARITY)
        self.assertGreater(result.confidence, 0)
        self.assertIsInstance(result.keywords, list)
    
    def test_llm_powered_classification(self):
        """Test LLM-powered classification."""
        # Mock LLM handler
        mock_llm = Mock()
        mock_generation_result = Mock()
        mock_generation_result.text = "Category: academic\nConfidence: 0.9"
        mock_llm.generate_text.return_value = mock_generation_result
        
        self.classifier.llm_handler = mock_llm
        
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["research", "analysis", "study"]
        
        self.classifier.text_processor.analyze_text.return_value = mock_analysis
        
        # Classify academic document
        result = self.classifier.classify_document(
            self.academic_doc,
            "academic_doc_1",
            ClassificationMethod.LLM_POWERED
        )
        
        # Verify result
        self.assertIsInstance(result, ClassificationResult)
        self.assertEqual(result.method_used, ClassificationMethod.LLM_POWERED)
        self.assertEqual(result.predicted_category, "academic")
        self.assertEqual(result.confidence, 0.9)
    
    def test_rule_based_classification(self):
        """Test rule-based classification."""
        # Add a test rule
        test_rule = ClassificationRule(
            rule_id="api_rule",
            name="API Documentation Rule",
            description="Identifies API documentation",
            keywords=["api", "endpoint", "authentication"],
            patterns=[r"\bAPI\b", r"\bendpoint\b"],
            category="technical",
            confidence_weight=2.0,
            enabled=True
        )
        
        self.classifier.rules["api_rule"] = test_rule
        
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["api", "authentication", "endpoint"]
        
        self.classifier.text_processor.analyze_text.return_value = mock_analysis
        
        # Classify document that matches rule
        result = self.classifier.classify_document(
            self.technical_doc,
            "rule_doc_1",
            ClassificationMethod.RULE_BASED
        )
        
        # Verify result
        self.assertIsInstance(result, ClassificationResult)
        self.assertEqual(result.method_used, ClassificationMethod.RULE_BASED)
        self.assertEqual(result.predicted_category, "technical")
        self.assertIn('matching_rules', result.metadata)
    
    def test_hybrid_classification(self):
        """Test hybrid classification combining multiple methods."""
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["business", "report", "revenue"]
        
        self.classifier.text_processor.analyze_text.return_value = mock_analysis
        
        # Mock embedding for embedding similarity method
        mock_embedding = Mock()
        mock_embedding.embeddings = [[0.1, 0.2, 0.3]]
        mock_similarity = Mock()
        mock_similarity.similarity_score = 0.7
        
        self.classifier.embedding_handler.encode_single_text.return_value = mock_embedding
        self.classifier.embedding_handler.compute_similarity.return_value = mock_similarity
        
        # Classify using hybrid method
        result = self.classifier.classify_document(
            self.business_doc,
            "hybrid_doc_1",
            ClassificationMethod.HYBRID
        )
        
        # Verify result
        self.assertIsInstance(result, ClassificationResult)
        self.assertEqual(result.method_used, ClassificationMethod.HYBRID)
        self.assertGreater(result.confidence, 0)
        self.assertIsInstance(result.alternative_categories, list)
    
    def test_topic_modeling_classification(self):
        """Test topic modeling classification."""
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["machine", "learning", "algorithm"]
        
        self.classifier.text_processor.analyze_text.return_value = mock_analysis
        
        # Classify using topic modeling
        result = self.classifier.classify_document(
            self.academic_doc,
            "topic_doc_1",
            ClassificationMethod.TOPIC_MODELING
        )
        
        # Verify result
        self.assertIsInstance(result, ClassificationResult)
        self.assertEqual(result.method_used, ClassificationMethod.TOPIC_MODELING)
        self.assertIsInstance(result.keywords, list)
        self.assertGreater(len(result.keywords), 0)
    
    def test_bulk_classification(self):
        """Test bulk document classification."""
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["test", "document"]
        
        self.classifier.text_processor.analyze_text.return_value = mock_analysis
        
        # Prepare test documents
        documents = [
            (self.technical_doc, "doc_1"),
            (self.business_doc, "doc_2"),
            (self.academic_doc, "doc_3")
        ]
        
        # Perform bulk classification
        result = self.classifier.classify_bulk(documents, ClassificationMethod.KEYWORD_BASED)
        
        # Verify result
        self.assertIsInstance(result, BulkClassificationResult)
        self.assertEqual(result.total_documents, 3)
        self.assertGreaterEqual(result.successful_classifications, 0)
        self.assertEqual(len(result.results), result.successful_classifications)
        self.assertIsInstance(result.statistics, dict)
    
    def test_confidence_level_conversion(self):
        """Test confidence level conversion."""
        self.assertEqual(self.classifier._get_confidence_level(0.95), ConfidenceLevel.VERY_HIGH)
        self.assertEqual(self.classifier._get_confidence_level(0.8), ConfidenceLevel.HIGH)
        self.assertEqual(self.classifier._get_confidence_level(0.6), ConfidenceLevel.MEDIUM)
        self.assertEqual(self.classifier._get_confidence_level(0.4), ConfidenceLevel.LOW)
        self.assertEqual(self.classifier._get_confidence_level(0.2), ConfidenceLevel.VERY_LOW)
    
    def test_empty_text_error(self):
        """Test error handling for empty text."""
        with self.assertRaises(DocumentClassificationError):
            self.classifier.classify_document("")
        
        with self.assertRaises(DocumentClassificationError):
            self.classifier.classify_document("   ")
    
    def test_no_documents_error(self):
        """Test error handling for no documents in bulk classification."""
        with self.assertRaises(DocumentClassificationError):
            self.classifier.classify_bulk([])
    
    def test_statistics_tracking(self):
        """Test statistics tracking."""
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["test"]
        
        self.classifier.text_processor.analyze_text.return_value = mock_analysis
        
        # Initial stats
        initial_total = self.classifier.stats['total_classifications']
        initial_successful = self.classifier.stats['successful_classifications']
        
        # Perform classification
        result = self.classifier.classify_document(
            self.technical_doc, 
            "stats_doc_1", 
            ClassificationMethod.KEYWORD_BASED
        )
        
        # Verify stats updated
        self.assertEqual(self.classifier.stats['total_classifications'], initial_total + 1)
        self.assertEqual(self.classifier.stats['successful_classifications'], initial_successful + 1)
        self.assertGreater(self.classifier.stats['average_processing_time'], 0)
        self.assertGreater(self.classifier.stats['method_usage']['keyword_based'], 0)


class TestDocumentClassificationIntegration(unittest.TestCase):
    """Integration tests for Document Classification system."""
    
    def setUp(self):
        """Set up integration test fixtures."""
        self.mock_settings = Mock()
        
        with patch('src.core.document_classification.TextProcessor'), \
             patch('src.core.document_classification.EmbeddingHandler'):
            
            self.classifier = DocumentClassifier(self.mock_settings)
        
        # Test documents with clear category indicators
        self.test_documents = [
            ("This is a technical API documentation with endpoints and authentication methods.", "tech_1"),
            ("Our business quarterly report shows revenue growth and market expansion.", "business_1"),
            ("This research paper analyzes machine learning algorithms and statistical methods.", "academic_1"),
            ("Legal contract terms and conditions with clauses and agreements.", "legal_1"),
            ("Financial statement with budget analysis and accounting procedures.", "financial_1"),
            ("Personal diary entry with thoughts and daily activities.", "personal_1")
        ]
    
    def test_end_to_end_classification_workflow(self):
        """Test complete end-to-end classification workflow."""
        # Mock comprehensive text analysis
        mock_analysis = Mock()
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["technical", "api", "documentation", "endpoint"]
        mock_analysis.categories = ["TECHNICAL"]
        
        self.classifier.text_processor.analyze_text.return_value = mock_analysis
        
        # Perform classification
        result = self.classifier.classify_document(
            self.test_documents[0][0], 
            self.test_documents[0][1], 
            ClassificationMethod.KEYWORD_BASED
        )
        
        # Verify comprehensive result
        self.assertIsInstance(result, ClassificationResult)
        self.assertIsNotNone(result.predicted_category)
        self.assertIsInstance(result.keywords, list)
        self.assertIsInstance(result.alternative_categories, list)
        self.assertGreater(result.confidence, 0)
        self.assertGreater(result.processing_time, 0)
        self.assertIsInstance(result.confidence_level, ConfidenceLevel)
    
    def test_batch_processing_performance(self):
        """Test batch processing performance and efficiency."""
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["test", "document"]
        
        self.classifier.text_processor.analyze_text.return_value = mock_analysis
        
        # Measure batch processing time
        start_time = time.time()
        result = self.classifier.classify_bulk(self.test_documents, ClassificationMethod.KEYWORD_BASED)
        processing_time = time.time() - start_time
        
        # Verify batch processing efficiency
        self.assertIsInstance(result, BulkClassificationResult)
        self.assertEqual(result.total_documents, 6)
        self.assertLess(processing_time, 5.0)  # Should complete within 5 seconds
        self.assertGreaterEqual(result.successful_classifications, 0)
        self.assertIsInstance(result.statistics, dict)
    
    def test_error_recovery_and_fallback(self):
        """Test error recovery and fallback mechanisms."""
        # Mock text analysis that fails
        self.classifier.text_processor.analyze_text.side_effect = Exception("Analysis failed")
        
        # Should still work with fallback mechanisms
        result = self.classifier.classify_document(
            self.test_documents[0][0],
            self.test_documents[0][1],
            ClassificationMethod.KEYWORD_BASED
        )
        
        # Verify fallback worked
        self.assertIsInstance(result, ClassificationResult)
        self.assertIsNotNone(result.predicted_category)
    
    def test_category_consistency(self):
        """Test consistency of category predictions."""
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ["consistent", "test"]
        
        self.classifier.text_processor.analyze_text.return_value = mock_analysis
        
        # Classify same document multiple times
        results = []
        test_text = "This is a consistent technical documentation example."
        
        for i in range(5):
            result = self.classifier.classify_document(
                test_text, 
                f"consistency_test_{i}", 
                ClassificationMethod.KEYWORD_BASED
            )
            results.append(result.predicted_category)
        
        # Should have consistent results (allowing for some variation)
        most_common_category = max(set(results), key=results.count)
        consistency_rate = results.count(most_common_category) / len(results)
        self.assertGreaterEqual(consistency_rate, 0.6)  # At least 60% consistency


if __name__ == '__main__':
    unittest.main()
