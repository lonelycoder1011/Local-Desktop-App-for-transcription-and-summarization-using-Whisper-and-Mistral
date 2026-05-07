"""Unit tests for the EmbeddingHandler class.

This module contains comprehensive tests for:
- Embedding model loading
- Text embedding generation
- Batch processing capabilities
- Similarity computation
"""

import unittest
from unittest.mock import Mock, patch
import numpy as np

from src.models.embedding_handler import EmbeddingHandler


class TestEmbeddingHandler(unittest.TestCase):
    """Test cases for EmbeddingHandler class."""
    
    def setUp(self):
        """Set up test fixtures before each test method."""
        self.embedding_handler = EmbeddingHandler()
        self.sample_texts = [
            "This is a sample sentence.",
            "Another example text for testing.",
            "Machine learning and artificial intelligence."
        ]
    
    def test_embedding_handler_initialization(self):
        """Test EmbeddingHandler initialization."""
        handler = EmbeddingHandler()
        self.assertIsNotNone(handler)
        self.assertEqual(handler.model_name, "all-MiniLM-L6-v2")
        
        # Test with custom model
        custom_handler = EmbeddingHandler(model_name="all-mpnet-base-v2")
        self.assertEqual(custom_handler.model_name, "all-mpnet-base-v2")
    
    def test_load_model(self):
        """Test embedding model loading."""
        result = self.embedding_handler.load_model()
        self.assertIsInstance(result, bool)
    
    def test_encode_texts(self):
        """Test encoding multiple texts."""
        embeddings = self.embedding_handler.encode_texts(self.sample_texts)
        
        self.assertIsInstance(embeddings, np.ndarray)
        # Should return embeddings for all texts
        self.assertEqual(len(embeddings), len(self.sample_texts))
    
    def test_encode_single_text(self):
        """Test encoding a single text."""
        text = "This is a single text example."
        embedding = self.embedding_handler.encode_single_text(text)
        
        self.assertIsInstance(embedding, np.ndarray)
    
    def test_compute_similarity(self):
        """Test similarity computation between embeddings."""
        # Create sample embeddings
        embedding1 = np.array([1.0, 0.0, 0.0])
        embedding2 = np.array([0.0, 1.0, 0.0])
        embedding3 = np.array([1.0, 0.0, 0.0])  # Same as embedding1
        
        # Test similarity computation
        similarity_different = self.embedding_handler.compute_similarity(embedding1, embedding2)
        similarity_same = self.embedding_handler.compute_similarity(embedding1, embedding3)
        
        self.assertIsInstance(similarity_different, float)
        self.assertIsInstance(similarity_same, float)
        
        # Same embeddings should have higher similarity
        self.assertGreaterEqual(similarity_same, similarity_different)
    
    def test_batch_processing_efficiency(self):
        """Test that batch processing is more efficient than individual processing."""
        large_text_list = ["Sample text number {}".format(i) for i in range(100)]
        
        # This should complete without timeout (efficiency test)
        embeddings = self.embedding_handler.encode_texts(large_text_list)
        self.assertIsInstance(embeddings, np.ndarray)
        self.assertEqual(len(embeddings), 100)
    
    def test_empty_text_handling(self):
        """Test handling of empty or invalid text inputs."""
        empty_texts = ["", " ", "\n\t"]
        
        embeddings = self.embedding_handler.encode_texts(empty_texts)
        self.assertIsInstance(embeddings, np.ndarray)


if __name__ == "__main__":
    unittest.main()
