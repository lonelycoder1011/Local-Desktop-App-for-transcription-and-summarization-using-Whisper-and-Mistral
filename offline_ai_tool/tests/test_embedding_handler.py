"""Comprehensive unit tests for the EmbeddingHandler class.

This module contains extensive tests covering:
- Embedding generation accuracy with multiple models
- Batch processing efficiency and optimization
- Similarity computation validation with multiple metrics
- Memory usage optimization and caching mechanisms
- Model loading performance and switching capabilities
- Error handling and fallback mechanisms
- Cache management and cleanup operations
- Chunked document processing for large texts
"""

import unittest
import tempfile
import time
import threading
import shutil
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import numpy as np

# Import modules
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models.embedding_handler import (
    EmbeddingHandler, EmbeddingModelType, SimilarityMetric,
    EmbeddingResult, SimilarityResult, ModelInfo, EmbeddingCache,
    EmbeddingHandlerError
)
from src.config.settings import Settings


class TestEmbeddingModelType(unittest.TestCase):
    """Test cases for EmbeddingModelType enumeration."""
    
    def test_model_types(self):
        """Test embedding model type values."""
        self.assertEqual(EmbeddingModelType.MINI_LM.value, "all-MiniLM-L6-v2")
        self.assertEqual(EmbeddingModelType.MINI_LM_L12.value, "all-MiniLM-L12-v2")
        self.assertEqual(EmbeddingModelType.MPNET_BASE.value, "all-mpnet-base-v2")
        self.assertEqual(EmbeddingModelType.DISTILBERT_BASE.value, "all-distilbert-base-v1")


class TestSimilarityMetric(unittest.TestCase):
    """Test cases for SimilarityMetric enumeration."""
    
    def test_similarity_metrics(self):
        """Test similarity metric values."""
        self.assertEqual(SimilarityMetric.COSINE.value, "cosine")
        self.assertEqual(SimilarityMetric.DOT_PRODUCT.value, "dot_product")
        self.assertEqual(SimilarityMetric.EUCLIDEAN.value, "euclidean")
        self.assertEqual(SimilarityMetric.MANHATTAN.value, "manhattan")


class TestDataClasses(unittest.TestCase):
    """Test cases for data classes."""
    
    def test_embedding_result_creation(self):
        """Test EmbeddingResult dataclass creation."""
        embeddings = np.array([[1, 2, 3], [4, 5, 6]])
        result = EmbeddingResult(
            embeddings=embeddings,
            processing_time=1.5,
            model_used="test-model",
            embedding_dimension=3,
            cache_hit=True,
            batch_size=2
        )
        
        self.assertTrue(np.array_equal(result.embeddings, embeddings))
        self.assertEqual(result.processing_time, 1.5)
        self.assertEqual(result.model_used, "test-model")
        self.assertEqual(result.embedding_dimension, 3)
        self.assertTrue(result.cache_hit)
        self.assertEqual(result.batch_size, 2)
    
    def test_similarity_result_creation(self):
        """Test SimilarityResult dataclass creation."""
        result = SimilarityResult(
            similarity_score=0.85,
            metric_used="cosine",
            processing_time=0.1,
            embedding_dimensions=(384, 384)
        )
        
        self.assertEqual(result.similarity_score, 0.85)
        self.assertEqual(result.metric_used, "cosine")
        self.assertEqual(result.processing_time, 0.1)
        self.assertEqual(result.embedding_dimensions, (384, 384))
    
    def test_model_info_creation(self):
        """Test ModelInfo dataclass creation."""
        info = ModelInfo(
            name="test-model",
            dimension=384,
            max_seq_length=512,
            model_size_mb=50.0,
            load_time=2.3,
            is_loaded=True
        )
        
        self.assertEqual(info.name, "test-model")
        self.assertEqual(info.dimension, 384)
        self.assertEqual(info.max_seq_length, 512)
        self.assertEqual(info.model_size_mb, 50.0)
        self.assertEqual(info.load_time, 2.3)
        self.assertTrue(info.is_loaded)


class TestEmbeddingHandler(unittest.TestCase):
    """Comprehensive test cases for EmbeddingHandler class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        self.settings = Settings()
        
        # Create handler with temporary cache directory
        self.handler = EmbeddingHandler(
            model_name="all-MiniLM-L6-v2",
            settings=self.settings,
            cache_enabled=True
        )
        self.handler.cache.cache_dir = self.temp_path / "cache"
        self.handler.cache.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Test data
        self.sample_texts = [
            "This is a test sentence for embedding generation.",
            "Another example text with different content.",
            "Machine learning and artificial intelligence are fascinating topics."
        ]
        
        self.sample_embeddings = np.array([
            [0.1, 0.2, 0.3, 0.4],
            [0.5, 0.6, 0.7, 0.8],
            [0.9, 0.1, 0.2, 0.3]
        ])
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_handler_initialization(self):
        """Test EmbeddingHandler initialization."""
        handler = EmbeddingHandler()
        
        self.assertIsNotNone(handler)
        self.assertEqual(handler.model_name, "all-MiniLM-L6-v2")
        self.assertIsNone(handler.model)
        self.assertIsNone(handler.model_info)
        self.assertTrue(handler.cache.enabled)
        self.assertEqual(handler.default_batch_size, 32)
        self.assertEqual(handler.max_batch_size, 128)
    
    def test_initialization_with_settings(self):
        """Test initialization with custom settings."""
        settings = Settings()
        handler = EmbeddingHandler(
            model_name="custom-model",
            settings=settings,
            cache_enabled=False
        )
        
        self.assertEqual(handler.settings, settings)
        self.assertEqual(handler.model_name, "custom-model")
        self.assertFalse(handler.cache.enabled)
    
    @patch('src.models.embedding_handler.SENTENCE_TRANSFORMERS_AVAILABLE', False)
    def test_load_model_without_sentence_transformers(self):
        """Test model loading without Sentence Transformers."""
        handler = EmbeddingHandler()
        
        with self.assertRaises(EmbeddingHandlerError):
            handler.load_model()
    
    @patch('src.models.embedding_handler.SENTENCE_TRANSFORMERS_AVAILABLE', True)
    @patch('src.models.embedding_handler.SentenceTransformer')
    def test_load_model_success(self, mock_sentence_transformer):
        """Test successful model loading."""
        # Mock SentenceTransformer
        mock_model = MagicMock()
        mock_model.get_sentence_embedding_dimension.return_value = 384
        mock_model.max_seq_length = 512
        mock_sentence_transformer.return_value = mock_model
        
        handler = EmbeddingHandler()
        result = handler.load_model("test-model")
        
        self.assertTrue(result)
        self.assertEqual(handler.model, mock_model)
        self.assertIsNotNone(handler.model_info)
        self.assertEqual(handler.model_info.name, "test-model")
        self.assertEqual(handler.model_info.dimension, 384)
        self.assertEqual(handler.model_info.max_seq_length, 512)
        self.assertTrue(handler.model_info.is_loaded)
    
    @patch('src.models.embedding_handler.SENTENCE_TRANSFORMERS_AVAILABLE', True)
    @patch('src.models.embedding_handler.SentenceTransformer')
    def test_load_model_failure(self, mock_sentence_transformer):
        """Test model loading failure."""
        mock_sentence_transformer.side_effect = Exception("Model not found")
        
        handler = EmbeddingHandler()
        
        with self.assertRaises(EmbeddingHandlerError):
            handler.load_model("invalid-model")
    
    @patch('src.models.embedding_handler.SENTENCE_TRANSFORMERS_AVAILABLE', True)
    @patch('src.models.embedding_handler.SentenceTransformer')
    def test_switch_model(self, mock_sentence_transformer):
        """Test model switching functionality."""
        # Mock SentenceTransformer
        mock_model = MagicMock()
        mock_model.get_sentence_embedding_dimension.return_value = 768
        mock_model.max_seq_length = 384
        mock_sentence_transformer.return_value = mock_model
        
        handler = EmbeddingHandler()
        handler.model = MagicMock()  # Set initial model
        
        result = handler.switch_model("new-model")
        
        self.assertTrue(result)
        self.assertEqual(handler.model_name, "new-model")
    
    @patch('src.models.embedding_handler.SENTENCE_TRANSFORMERS_AVAILABLE', True)
    @patch('src.models.embedding_handler.SentenceTransformer')
    def test_encode_texts_basic(self, mock_sentence_transformer):
        """Test basic text encoding functionality."""
        # Mock model and encoding
        mock_model = MagicMock()
        mock_model.encode.return_value = self.sample_embeddings
        mock_sentence_transformer.return_value = mock_model
        
        handler = EmbeddingHandler()
        handler.model = mock_model
        handler.model_name = "test-model"
        
        result = handler.encode_texts(self.sample_texts)
        
        self.assertIsInstance(result, EmbeddingResult)
        self.assertTrue(np.array_equal(result.embeddings, self.sample_embeddings))
        self.assertEqual(result.model_used, "test-model")
        self.assertEqual(result.embedding_dimension, 4)
        self.assertFalse(result.cache_hit)
        self.assertEqual(result.batch_size, 3)
    
    def test_encode_texts_empty_input(self):
        """Test encoding with empty input."""
        result = self.handler.encode_texts([])
        
        self.assertIsInstance(result, EmbeddingResult)
        self.assertEqual(result.embeddings.size, 0)
    
    @patch('src.models.embedding_handler.SENTENCE_TRANSFORMERS_AVAILABLE', True)
    @patch('src.models.embedding_handler.SentenceTransformer')
    def test_encode_texts_with_caching(self, mock_sentence_transformer):
        """Test text encoding with caching."""
        # Mock model
        mock_model = MagicMock()
        mock_model.encode.return_value = self.sample_embeddings
        mock_sentence_transformer.return_value = mock_model
        
        handler = EmbeddingHandler(cache_enabled=True)
        handler.model = mock_model
        handler.model_name = "test-model"
        handler.cache.cache_dir = self.temp_path / "cache"
        handler.cache.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # First call - should cache
        result1 = handler.encode_texts(self.sample_texts)
        self.assertFalse(result1.cache_hit)
        
        # Second call - should hit cache
        result2 = handler.encode_texts(self.sample_texts)
        self.assertTrue(result2.cache_hit)
    
    @patch('src.models.embedding_handler.SENTENCE_TRANSFORMERS_AVAILABLE', True)
    @patch('src.models.embedding_handler.SentenceTransformer')
    def test_encode_single_text(self, mock_sentence_transformer):
        """Test single text encoding."""
        mock_model = MagicMock()
        mock_model.encode.return_value = np.array([[0.1, 0.2, 0.3, 0.4]])
        mock_sentence_transformer.return_value = mock_model
        
        handler = EmbeddingHandler()
        handler.model = mock_model
        
        result = handler.encode_single_text("Test text")
        
        self.assertIsInstance(result, EmbeddingResult)
        self.assertEqual(result.embeddings.shape[0], 1)
        self.assertEqual(result.batch_size, 1)
    
    def test_encode_single_text_empty(self):
        """Test single text encoding with empty input."""
        result = self.handler.encode_single_text("")
        
        self.assertEqual(result.embeddings.size, 0)
    
    @patch('src.models.embedding_handler.SENTENCE_TRANSFORMERS_AVAILABLE', True)
    @patch('src.models.embedding_handler.SentenceTransformer')
    def test_encode_documents_chunked(self, mock_sentence_transformer):
        """Test chunked document encoding."""
        mock_model = MagicMock()
        mock_model.encode.return_value = np.array([[0.1, 0.2], [0.3, 0.4]])
        mock_sentence_transformer.return_value = mock_model
        
        handler = EmbeddingHandler()
        handler.model = mock_model
        
        # Large document that will be chunked
        large_document = "This is a test. " * 100  # Repeat to make it large
        documents = [large_document]
        
        results = handler.encode_documents_chunked(documents, chunk_size=50, overlap=10)
        
        self.assertEqual(len(results), 1)
        self.assertIsInstance(results[0], EmbeddingResult)
        self.assertGreater(results[0].batch_size, 1)  # Should have multiple chunks
    
    def test_compute_similarity_cosine(self):
        """Test cosine similarity computation."""
        vec1 = np.array([1, 0, 0])
        vec2 = np.array([0, 1, 0])
        
        result = self.handler.compute_similarity(vec1, vec2, SimilarityMetric.COSINE)
        
        self.assertIsInstance(result, SimilarityResult)
        self.assertEqual(result.metric_used, "cosine")
        self.assertAlmostEqual(result.similarity_score, 0.0, places=5)  # Orthogonal vectors
    
    def test_compute_similarity_dot_product(self):
        """Test dot product similarity computation."""
        vec1 = np.array([1, 2, 3])
        vec2 = np.array([4, 5, 6])
        
        result = self.handler.compute_similarity(vec1, vec2, SimilarityMetric.DOT_PRODUCT)
        
        self.assertIsInstance(result, SimilarityResult)
        self.assertEqual(result.metric_used, "dot_product")
        self.assertEqual(result.similarity_score, 32.0)  # 1*4 + 2*5 + 3*6 = 32
    
    def test_compute_similarity_euclidean(self):
        """Test Euclidean similarity computation."""
        vec1 = np.array([1, 1])
        vec2 = np.array([1, 1])
        
        result = self.handler.compute_similarity(vec1, vec2, SimilarityMetric.EUCLIDEAN)
        
        self.assertIsInstance(result, SimilarityResult)
        self.assertEqual(result.metric_used, "euclidean")
        self.assertEqual(result.similarity_score, 1.0)  # Identical vectors
    
    def test_compute_similarity_manhattan(self):
        """Test Manhattan similarity computation."""
        vec1 = np.array([1, 1])
        vec2 = np.array([2, 2])
        
        result = self.handler.compute_similarity(vec1, vec2, SimilarityMetric.MANHATTAN)
        
        self.assertIsInstance(result, SimilarityResult)
        self.assertEqual(result.metric_used, "manhattan")
        self.assertAlmostEqual(result.similarity_score, 1.0/3.0, places=5)  # 1/(1+2)
    
    def test_compute_similarity_empty_vectors(self):
        """Test similarity computation with empty vectors."""
        vec1 = np.array([])
        vec2 = np.array([1, 2, 3])
        
        result = self.handler.compute_similarity(vec1, vec2)
        
        self.assertEqual(result.similarity_score, 0.0)
    
    def test_compute_similarity_matrix(self):
        """Test similarity matrix computation."""
        embeddings = np.array([[1, 0], [0, 1], [1, 1]])
        
        matrix = self.handler.compute_similarity_matrix(embeddings)
        
        self.assertEqual(matrix.shape, (3, 3))
        # Diagonal should be 1.0
        self.assertEqual(matrix[0, 0], 1.0)
        self.assertEqual(matrix[1, 1], 1.0)
        self.assertEqual(matrix[2, 2], 1.0)
        # Matrix should be symmetric
        self.assertEqual(matrix[0, 1], matrix[1, 0])
    
    def test_find_most_similar(self):
        """Test finding most similar embeddings."""
        query = np.array([1, 0])
        candidates = np.array([[1, 0], [0, 1], [1, 1], [-1, 0]])
        
        results = self.handler.find_most_similar(query, candidates, top_k=2)
        
        self.assertEqual(len(results), 2)
        # First result should be identical vector (index 0)
        self.assertEqual(results[0][0], 0)
        self.assertAlmostEqual(results[0][1], 1.0, places=5)
    
    def test_cache_key_generation(self):
        """Test cache key generation."""
        texts = ["text1", "text2"]
        model_name = "test-model"
        
        key1 = self.handler._generate_cache_key(texts, model_name)
        key2 = self.handler._generate_cache_key(texts, model_name)
        key3 = self.handler._generate_cache_key(["different"], model_name)
        
        # Same inputs should produce same key
        self.assertEqual(key1, key2)
        # Different inputs should produce different keys
        self.assertNotEqual(key1, key3)
    
    def test_text_chunking(self):
        """Test text chunking functionality."""
        text = "This is a long text that needs to be split into smaller chunks for processing."
        chunks = self.handler._split_text_into_chunks(text, chunk_size=20, overlap=5)
        
        self.assertGreater(len(chunks), 1)
        # Check that chunks have reasonable length
        for chunk in chunks:
            self.assertLessEqual(len(chunk), 25)  # Allow some flexibility for word boundaries
    
    def test_text_chunking_edge_cases(self):
        """Test text chunking edge cases."""
        # Empty text
        chunks = self.handler._split_text_into_chunks("", 10, 2)
        self.assertEqual(len(chunks), 0)
        
        # Text shorter than chunk size
        short_text = "Short"
        chunks = self.handler._split_text_into_chunks(short_text, 100, 10)
        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0], short_text)
    
    def test_cosine_similarity_fallback(self):
        """Test fallback cosine similarity implementation."""
        vec1 = np.array([1, 0])
        vec2 = np.array([0, 1])
        
        similarity = self.handler._cosine_similarity_fallback(vec1, vec2)
        
        self.assertAlmostEqual(similarity, 0.0, places=5)
    
    def test_cosine_similarity_fallback_zero_vectors(self):
        """Test fallback cosine similarity with zero vectors."""
        vec1 = np.array([0, 0])
        vec2 = np.array([1, 1])
        
        similarity = self.handler._cosine_similarity_fallback(vec1, vec2)
        
        self.assertEqual(similarity, 0.0)
    
    def test_get_model_info(self):
        """Test getting model information."""
        # No model loaded
        info = self.handler.get_model_info()
        self.assertIsNone(info)
        
        # Mock loaded model
        self.handler.model_info = ModelInfo(
            name="test-model",
            dimension=384,
            max_seq_length=512,
            is_loaded=True
        )
        
        info = self.handler.get_model_info()
        self.assertIsNotNone(info)
        self.assertEqual(info.name, "test-model")
    
    def test_get_available_models(self):
        """Test getting available models."""
        models = self.handler.get_available_models()
        
        self.assertIsInstance(models, dict)
        self.assertIn("all-MiniLM-L6-v2", models)
        self.assertIn("all-mpnet-base-v2", models)
    
    def test_get_stats(self):
        """Test getting performance statistics."""
        stats = self.handler.get_stats()
        
        self.assertIsInstance(stats, dict)
        self.assertIn('total_embeddings_generated', stats)
        self.assertIn('total_processing_time', stats)
        self.assertIn('cache_hit_rate', stats)
    
    def test_get_cache_info(self):
        """Test getting cache information."""
        cache_info = self.handler.get_cache_info()
        
        self.assertIsInstance(cache_info, dict)
        self.assertIn('enabled', cache_info)
        self.assertIn('cache_dir', cache_info)
        self.assertIn('max_size_mb', cache_info)
        self.assertIn('hit_rate', cache_info)
    
    def test_clear_cache(self):
        """Test cache clearing functionality."""
        # Create some cache files
        cache_file = self.handler.cache.cache_dir / "test_cache.pkl"
        cache_file.write_text("test data")
        
        self.handler.cache.cache_hits = 5
        self.handler.cache.cache_misses = 3
        
        self.handler.clear_cache()
        
        self.assertFalse(cache_file.exists())
        self.assertEqual(self.handler.cache.cache_hits, 0)
        self.assertEqual(self.handler.cache.cache_misses, 0)
    
    def test_get_capabilities(self):
        """Test getting processing capabilities."""
        capabilities = self.handler.get_capabilities()
        
        self.assertIsInstance(capabilities, dict)
        self.assertIn('sentence_transformers_available', capabilities)
        self.assertIn('sklearn_available', capabilities)
        self.assertIn('model_loaded', capabilities)
        self.assertIn('caching_enabled', capabilities)
        self.assertTrue(capabilities['batch_processing'])
        self.assertTrue(capabilities['chunked_processing'])
    
    def test_cleanup(self):
        """Test resource cleanup."""
        self.handler.model = MagicMock()
        self.handler.model_info = ModelInfo("test", 384, 512)
        
        self.handler.cleanup()
        
        self.assertIsNone(self.handler.model)
        self.assertIsNone(self.handler.model_info)
    
    def test_performance_with_large_batch(self):
        """Test performance with large batch processing."""
        # Create a large batch of texts
        large_batch = [f"Test text number {i}" for i in range(100)]
        
        # Mock the model to avoid actual processing
        with patch('src.models.embedding_handler.SENTENCE_TRANSFORMERS_AVAILABLE', True):
            with patch('src.models.embedding_handler.SentenceTransformer') as mock_st:
                mock_model = MagicMock()
                mock_model.encode.return_value = np.random.rand(100, 384)
                mock_st.return_value = mock_model
                
                handler = EmbeddingHandler()
                handler.model = mock_model
                
                start_time = time.time()
                result = handler.encode_texts(large_batch, batch_size=32)
                processing_time = time.time() - start_time
                
                self.assertIsInstance(result, EmbeddingResult)
                self.assertEqual(result.embeddings.shape[0], 100)
                self.assertLess(processing_time, 5.0)  # Should be reasonably fast
    
    def test_concurrent_processing_safety(self):
        """Test thread safety with concurrent processing."""
        results = []
        
        def process_texts():
            with patch('src.models.embedding_handler.SENTENCE_TRANSFORMERS_AVAILABLE', True):
                with patch('src.models.embedding_handler.SentenceTransformer') as mock_st:
                    mock_model = MagicMock()
                    mock_model.encode.return_value = np.random.rand(3, 384)
                    mock_st.return_value = mock_model
                    
                    handler = EmbeddingHandler()
                    handler.model = mock_model
                    
                    result = handler.encode_texts(self.sample_texts)
                    results.append(result)
        
        # Start multiple threads
        threads = []
        for i in range(3):
            thread = threading.Thread(target=process_texts)
            threads.append(thread)
            thread.start()
        
        # Wait for all threads
        for thread in threads:
            thread.join(timeout=10.0)
        
        # All should complete successfully
        self.assertEqual(len(results), 3)
        for result in results:
            self.assertIsInstance(result, EmbeddingResult)


class TestEmbeddingHandlerIntegration(unittest.TestCase):
    """Integration tests for EmbeddingHandler."""
    
    def setUp(self):
        """Set up integration test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
    
    def tearDown(self):
        """Clean up integration test environment."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch('src.models.embedding_handler.SENTENCE_TRANSFORMERS_AVAILABLE', True)
    @patch('src.models.embedding_handler.SentenceTransformer')
    def test_end_to_end_workflow(self, mock_sentence_transformer):
        """Test end-to-end embedding workflow."""
        # Mock model
        mock_model = MagicMock()
        mock_model.get_sentence_embedding_dimension.return_value = 384
        mock_model.max_seq_length = 512
        mock_model.encode.return_value = np.random.rand(3, 384)
        mock_sentence_transformer.return_value = mock_model
        
        # Create handler
        handler = EmbeddingHandler(cache_enabled=True)
        handler.cache.cache_dir = self.temp_path / "cache"
        
        # Load model
        success = handler.load_model()
        self.assertTrue(success)
        
        # Generate embeddings
        texts = ["Text 1", "Text 2", "Text 3"]
        result = handler.encode_texts(texts)
        
        self.assertIsInstance(result, EmbeddingResult)
        self.assertEqual(result.embeddings.shape, (3, 384))
        
        # Compute similarities
        similarity = handler.compute_similarity(
            result.embeddings[0], 
            result.embeddings[1]
        )
        self.assertIsInstance(similarity, SimilarityResult)
        
        # Find most similar
        most_similar = handler.find_most_similar(
            result.embeddings[0], 
            result.embeddings[1:], 
            top_k=1
        )
        self.assertEqual(len(most_similar), 1)
        
        # Get statistics
        stats = handler.get_stats()
        self.assertGreater(stats['total_embeddings_generated'], 0)


if __name__ == '__main__':
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestEmbeddingModelType))
    test_suite.addTest(unittest.makeSuite(TestSimilarityMetric))
    test_suite.addTest(unittest.makeSuite(TestDataClasses))
    test_suite.addTest(unittest.makeSuite(TestEmbeddingHandler))
    test_suite.addTest(unittest.makeSuite(TestEmbeddingHandlerIntegration))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"Embedding Handler Tests Summary")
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
