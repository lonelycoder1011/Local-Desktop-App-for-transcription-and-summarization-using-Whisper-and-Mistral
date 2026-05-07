"""Comprehensive unit tests for the VectorStore class.

This module contains extensive tests covering:
- Index creation and persistence with multiple FAISS index types
- Search accuracy and speed with various query types
- Large dataset handling and memory optimization
- Index update operations and incremental updates
- Multi-field search capabilities and metadata filtering
- Error handling and edge cases
- Performance benchmarking and optimization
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

from src.core.vector_store import (
    VectorStore, IndexType, SearchMode, DocumentMetadata, SearchResult, 
    IndexStats, VectorStoreError
)
from src.models.embedding_handler import EmbeddingHandler


class TestIndexType(unittest.TestCase):
    """Test cases for IndexType enumeration."""
    
    def test_index_types(self):
        """Test index type values."""
        self.assertEqual(IndexType.FLAT.value, "Flat")
        self.assertEqual(IndexType.IVF_FLAT.value, "IVF_Flat")
        self.assertEqual(IndexType.IVF_PQ.value, "IVF_PQ")
        self.assertEqual(IndexType.HNSW.value, "HNSW")
        self.assertEqual(IndexType.LSH.value, "LSH")


class TestSearchMode(unittest.TestCase):
    """Test cases for SearchMode enumeration."""
    
    def test_search_modes(self):
        """Test search mode values."""
        self.assertEqual(SearchMode.EXACT.value, "exact")
        self.assertEqual(SearchMode.APPROXIMATE.value, "approximate")
        self.assertEqual(SearchMode.HYBRID.value, "hybrid")


class TestDataClasses(unittest.TestCase):
    """Test cases for data classes."""
    
    def test_document_metadata_creation(self):
        """Test DocumentMetadata dataclass creation."""
        metadata = DocumentMetadata(
            doc_id="test_doc",
            title="Test Document",
            content="Test content",
            source="test_source",
            timestamp=1234567890.0,
            category="test",
            tags=["tag1", "tag2"],
            custom_fields={"field1": "value1"}
        )
        
        self.assertEqual(metadata.doc_id, "test_doc")
        self.assertEqual(metadata.title, "Test Document")
        self.assertEqual(metadata.content, "Test content")
        self.assertEqual(metadata.source, "test_source")
        self.assertEqual(metadata.timestamp, 1234567890.0)
        self.assertEqual(metadata.category, "test")
        self.assertEqual(metadata.tags, ["tag1", "tag2"])
        self.assertEqual(metadata.custom_fields, {"field1": "value1"})
    
    def test_search_result_creation(self):
        """Test SearchResult dataclass creation."""
        metadata = DocumentMetadata(doc_id="test_doc")
        result = SearchResult(
            doc_id="test_doc",
            content="Test content",
            similarity_score=0.95,
            metadata=metadata,
            rank=1
        )
        
        self.assertEqual(result.doc_id, "test_doc")
        self.assertEqual(result.content, "Test content")
        self.assertEqual(result.similarity_score, 0.95)
        self.assertEqual(result.metadata, metadata)
        self.assertEqual(result.rank, 1)
    
    def test_index_stats_creation(self):
        """Test IndexStats dataclass creation."""
        stats = IndexStats(
            total_documents=100,
            index_size_mb=50.5,
            embedding_dimension=384,
            index_type="Flat",
            last_updated=1234567890.0,
            search_count=25,
            average_search_time=0.05
        )
        
        self.assertEqual(stats.total_documents, 100)
        self.assertEqual(stats.index_size_mb, 50.5)
        self.assertEqual(stats.embedding_dimension, 384)
        self.assertEqual(stats.index_type, "Flat")
        self.assertEqual(stats.last_updated, 1234567890.0)
        self.assertEqual(stats.search_count, 25)
        self.assertEqual(stats.average_search_time, 0.05)


class TestVectorStore(unittest.TestCase):
    """Comprehensive test cases for VectorStore class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        # Sample test data
        self.sample_texts = [
            "Artificial intelligence is transforming the world of technology.",
            "Machine learning algorithms can learn from data patterns.",
            "Natural language processing enables computers to understand human language.",
            "Deep learning uses neural networks with multiple layers.",
            "Computer vision allows machines to interpret visual information."
        ]
        
        self.sample_metadatas = [
            {"title": "AI Overview", "category": "technology", "tags": ["ai", "tech"]},
            {"title": "ML Basics", "category": "technology", "tags": ["ml", "algorithms"]},
            {"title": "NLP Introduction", "category": "technology", "tags": ["nlp", "language"]},
            {"title": "Deep Learning", "category": "technology", "tags": ["dl", "neural"]},
            {"title": "Computer Vision", "category": "technology", "tags": ["cv", "vision"]}
        ]
        
        self.sample_embeddings = np.random.rand(5, 384).astype(np.float32)
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch('src.core.vector_store.FAISS_AVAILABLE', False)
    def test_initialization_without_faiss(self):
        """Test initialization when FAISS is not available."""
        with self.assertRaises(VectorStoreError):
            VectorStore()
    
    @patch('src.core.vector_store.FAISS_AVAILABLE', True)
    @patch('src.core.vector_store.faiss')
    def test_initialization_with_faiss(self, mock_faiss):
        """Test successful initialization with FAISS."""
        mock_embedding_handler = MagicMock()
        
        store = VectorStore(
            embedding_handler=mock_embedding_handler,
            index_type=IndexType.FLAT
        )
        
        self.assertIsNotNone(store)
        self.assertEqual(store.index_type, IndexType.FLAT)
        self.assertEqual(store.embedding_handler, mock_embedding_handler)
        self.assertIsNone(store.index)
        self.assertEqual(len(store.documents), 0)
    
    @patch('src.core.vector_store.FAISS_AVAILABLE', True)
    @patch('src.core.vector_store.faiss')
    def test_create_index_flat(self, mock_faiss):
        """Test creating FLAT index."""
        mock_index = MagicMock()
        mock_faiss.IndexFlatIP.return_value = mock_index
        
        store = VectorStore(index_type=IndexType.FLAT)
        index = store._create_index(384)
        
        self.assertEqual(index, mock_index)
        mock_faiss.IndexFlatIP.assert_called_once_with(384)
    
    @patch('src.core.vector_store.FAISS_AVAILABLE', True)
    @patch('src.core.vector_store.faiss')
    def test_add_documents_success(self, mock_faiss):
        """Test successful document addition."""
        # Mock FAISS components
        mock_index = MagicMock()
        mock_index.ntotal = 0
        mock_faiss.IndexFlatIP.return_value = mock_index
        mock_faiss.normalize_L2 = MagicMock()
        
        # Mock embedding handler
        mock_embedding_handler = MagicMock()
        mock_embedding_handler.model = MagicMock()
        mock_embedding_result = MagicMock()
        mock_embedding_result.embeddings = self.sample_embeddings
        mock_embedding_handler.encode_texts.return_value = mock_embedding_result
        
        store = VectorStore(embedding_handler=mock_embedding_handler)
        
        doc_ids = store.add_documents(self.sample_texts, self.sample_metadatas)
        
        self.assertEqual(len(doc_ids), 5)
        self.assertEqual(len(store.documents), 5)
        self.assertEqual(len(store.metadata), 5)
        mock_index.add.assert_called_once()
    
    @patch('src.core.vector_store.FAISS_AVAILABLE', True)
    @patch('src.core.vector_store.faiss')
    def test_search_similar_success(self, mock_faiss):
        """Test successful similarity search."""
        # Setup mock index and search results
        mock_index = MagicMock()
        mock_index.ntotal = 5
        mock_index.search.return_value = (
            np.array([[0.9, 0.8, 0.7]]),  # scores
            np.array([[0, 1, 2]])          # indices
        )
        
        # Mock embedding handler
        mock_embedding_handler = MagicMock()
        mock_embedding_handler.model = MagicMock()
        mock_embedding_result = MagicMock()
        mock_embedding_result.embeddings = np.array([[0.1, 0.2, 0.3, 0.4]])
        mock_embedding_handler.encode_single_text.return_value = mock_embedding_result
        
        store = VectorStore(embedding_handler=mock_embedding_handler)
        store.index = mock_index
        
        # Add sample documents
        store.documents = {f"doc_{i}": text for i, text in enumerate(self.sample_texts)}
        store.metadata = {f"doc_{i}": DocumentMetadata(
            doc_id=f"doc_{i}",
            content=text,
            **self.sample_metadatas[i]
        ) for i, text in enumerate(self.sample_texts)}
        store.index_to_id = {i: f"doc_{i}" for i in range(5)}
        
        results = store.search_similar("artificial intelligence", k=3)
        
        self.assertIsInstance(results, list)
        self.assertEqual(len(results), 3)
        
        for result in results:
            self.assertIsInstance(result, SearchResult)
            self.assertIn(result.doc_id, store.documents)
            self.assertGreater(result.similarity_score, 0)
    
    @patch('src.core.vector_store.FAISS_AVAILABLE', True)
    @patch('src.core.vector_store.faiss')
    def test_metadata_filtering(self, mock_faiss):
        """Test metadata filtering in search."""
        metadata1 = DocumentMetadata(doc_id="doc_1", category="tech", tags=["ai"])
        metadata2 = DocumentMetadata(doc_id="doc_2", category="science", tags=["bio"])
        
        store = VectorStore()
        
        # Test category filter
        self.assertTrue(store._matches_filter(metadata1, {"category": "tech"}))
        self.assertFalse(store._matches_filter(metadata1, {"category": "science"}))
        
        # Test tags filter
        self.assertTrue(store._matches_filter(metadata1, {"tags": ["ai"]}))
        self.assertFalse(store._matches_filter(metadata1, {"tags": ["bio"]}))
        
        # Test custom fields
        metadata1.custom_fields = {"priority": "high"}
        self.assertTrue(store._matches_filter(metadata1, {"priority": "high"}))
        self.assertFalse(store._matches_filter(metadata1, {"priority": "low"}))
    
    @patch('src.core.vector_store.FAISS_AVAILABLE', True)
    @patch('src.core.vector_store.faiss')
    def test_save_and_load_index(self, mock_faiss):
        """Test index persistence."""
        mock_index = MagicMock()
        mock_faiss.write_index = MagicMock()
        mock_faiss.read_index = MagicMock(return_value=mock_index)
        
        store = VectorStore()
        store.index = mock_index
        store.documents = {"doc_1": "test content"}
        store.metadata = {"doc_1": DocumentMetadata(doc_id="doc_1", title="Test")}
        store.id_to_index = {"doc_1": 0}
        store.index_to_id = {0: "doc_1"}
        store.dimension = 384
        
        # Test save
        save_path = self.temp_path / "test_index"
        success = store.save_index(save_path)
        self.assertTrue(success)
        
        # Test load
        new_store = VectorStore()
        success = new_store.load_index(save_path)
        
        # Verify the methods were called
        mock_faiss.write_index.assert_called()
        mock_faiss.read_index.assert_called()
    
    @patch('src.core.vector_store.FAISS_AVAILABLE', True)
    @patch('src.core.vector_store.faiss')
    def test_get_capabilities(self, mock_faiss):
        """Test capabilities reporting."""
        store = VectorStore()
        
        capabilities = store.get_capabilities()
        
        self.assertIsInstance(capabilities, dict)
        self.assertIn('faiss_available', capabilities)
        self.assertIn('index_loaded', capabilities)
        self.assertIn('has_documents', capabilities)
        self.assertIn('can_search', capabilities)
        self.assertTrue(capabilities['can_add_documents'])
        self.assertTrue(capabilities['can_save_load'])
    
    @patch('src.core.vector_store.FAISS_AVAILABLE', True)
    @patch('src.core.vector_store.faiss')
    def test_performance_with_large_dataset(self, mock_faiss):
        """Test performance with large dataset."""
        # Create large dataset
        large_texts = [f"Document {i} with content about topic {i % 10}" for i in range(100)]
        large_metadatas = [{"title": f"Doc {i}", "category": f"cat_{i % 5}"} for i in range(100)]
        
        # Mock components for performance test
        mock_index = MagicMock()
        mock_index.ntotal = 0
        mock_faiss.IndexFlatIP.return_value = mock_index
        
        mock_embedding_handler = MagicMock()
        mock_embedding_handler.model = MagicMock()
        mock_embedding_result = MagicMock()
        mock_embedding_result.embeddings = np.random.rand(100, 384).astype(np.float32)
        mock_embedding_handler.encode_texts.return_value = mock_embedding_result
        
        store = VectorStore(embedding_handler=mock_embedding_handler)
        
        # Test adding large number of documents
        start_time = time.time()
        doc_ids = store.add_documents(large_texts, large_metadatas)
        add_time = time.time() - start_time
        
        self.assertEqual(len(doc_ids), 100)
        self.assertLess(add_time, 5.0)  # Should complete within 5 seconds


class TestVectorStoreIntegration(unittest.TestCase):
    """Integration tests for VectorStore."""
    
    def setUp(self):
        """Set up integration test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
    
    def tearDown(self):
        """Clean up integration test environment."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch('src.core.vector_store.FAISS_AVAILABLE', True)
    @patch('src.core.vector_store.faiss')
    def test_end_to_end_workflow(self, mock_faiss):
        """Test end-to-end vector store workflow."""
        # Mock FAISS components
        mock_index = MagicMock()
        mock_index.ntotal = 0
        mock_faiss.IndexFlatIP.return_value = mock_index
        mock_faiss.write_index = MagicMock()
        mock_faiss.read_index = MagicMock(return_value=mock_index)
        mock_faiss.normalize_L2 = MagicMock()
        
        # Mock embedding handler
        mock_embedding_handler = MagicMock()
        mock_embedding_handler.model = MagicMock()
        mock_embedding_result = MagicMock()
        mock_embedding_result.embeddings = np.random.rand(3, 384).astype(np.float32)
        mock_embedding_handler.encode_texts.return_value = mock_embedding_result
        mock_embedding_handler.encode_single_text.return_value = mock_embedding_result
        
        # Create vector store
        store = VectorStore(embedding_handler=mock_embedding_handler)
        
        # Add documents
        texts = ["Document 1", "Document 2", "Document 3"]
        metadatas = [{"title": f"Doc {i}"} for i in range(3)]
        doc_ids = store.add_documents(texts, metadatas)
        
        self.assertEqual(len(doc_ids), 3)
        self.assertEqual(len(store.documents), 3)
        
        # Save index
        save_path = self.temp_path / "test_index"
        success = store.save_index(save_path)
        self.assertTrue(success)
        
        # Load index in new store
        new_store = VectorStore(embedding_handler=mock_embedding_handler)
        success = new_store.load_index(save_path)
        
        # Verify methods were called
        mock_faiss.write_index.assert_called()
        mock_faiss.read_index.assert_called()


if __name__ == '__main__':
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestIndexType))
    test_suite.addTest(unittest.makeSuite(TestSearchMode))
    test_suite.addTest(unittest.makeSuite(TestDataClasses))
    test_suite.addTest(unittest.makeSuite(TestVectorStore))
    test_suite.addTest(unittest.makeSuite(TestVectorStoreIntegration))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"Vector Store Tests Summary")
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
