"""Comprehensive unit tests for Search and Query System.

This module tests all aspects of the search and query system including:
- Natural language query processing and understanding
- Multiple search methods (semantic, keyword, exact, fuzzy, hybrid)
- Search result ranking and filtering
- Query expansion and suggestion generation
- Performance and accuracy testing
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import time
from typing import List

# Test imports
from src.core.search_query_system import (
    SearchQuerySystem,
    QueryProcessor,
    SearchQuery,
    SearchResults,
    SearchResultItem,
    QueryContext,
    SearchType,
    QueryType,
    SortOrder,
    SearchQuerySystemError
)
from src.models.text_processor import TextAnalysisResult, TextQuality
from src.models.embedding_handler import EmbeddingResult
from src.core.vector_store import SearchResult, DocumentMetadata


class TestSearchType(unittest.TestCase):
    """Test SearchType enum."""
    
    def test_search_types(self):
        """Test search type enumeration."""
        types = [
            SearchType.SEMANTIC,
            SearchType.KEYWORD,
            SearchType.HYBRID,
            SearchType.FUZZY,
            SearchType.EXACT
        ]
        
        for search_type in types:
            self.assertIsInstance(search_type.value, str)
            self.assertTrue(len(search_type.value) > 0)


class TestQueryType(unittest.TestCase):
    """Test QueryType enum."""
    
    def test_query_types(self):
        """Test query type enumeration."""
        types = [
            QueryType.FACTUAL,
            QueryType.CONCEPTUAL,
            QueryType.PROCEDURAL,
            QueryType.COMPARATIVE,
            QueryType.EXPLORATORY
        ]
        
        for query_type in types:
            self.assertIsInstance(query_type.value, str)
            self.assertTrue(len(query_type.value) > 0)


class TestDataClasses(unittest.TestCase):
    """Test data classes used in search system."""
    
    def test_query_context(self):
        """Test QueryContext data class."""
        context = QueryContext(
            user_id="user123",
            session_id="session456",
            previous_queries=["test query"],
            filters={"category": "tech"},
            preferences={"language": "en"}
        )
        
        self.assertEqual(context.user_id, "user123")
        self.assertEqual(context.session_id, "session456")
        self.assertEqual(context.previous_queries, ["test query"])
        self.assertEqual(context.filters, {"category": "tech"})
        self.assertEqual(context.preferences, {"language": "en"})
    
    def test_search_query(self):
        """Test SearchQuery data class."""
        query = SearchQuery(
            original_query="test query",
            processed_query="test query",
            query_type=QueryType.EXPLORATORY,
            search_type=SearchType.HYBRID,
            keywords=["test", "query"],
            entities=["entity1"],
            confidence=0.8
        )
        
        self.assertEqual(query.original_query, "test query")
        self.assertEqual(query.processed_query, "test query")
        self.assertEqual(query.query_type, QueryType.EXPLORATORY)
        self.assertEqual(query.search_type, SearchType.HYBRID)
        self.assertEqual(query.keywords, ["test", "query"])
        self.assertEqual(query.entities, ["entity1"])
        self.assertEqual(query.confidence, 0.8)
    
    def test_search_result_item(self):
        """Test SearchResultItem data class."""
        item = SearchResultItem(
            document_id="doc123",
            title="Test Document",
            content="Test content",
            source="/path/to/doc.pdf",
            relevance_score=0.85,
            search_type=SearchType.SEMANTIC,
            snippet="Test snippet",
            rank=1
        )
        
        self.assertEqual(item.document_id, "doc123")
        self.assertEqual(item.title, "Test Document")
        self.assertEqual(item.content, "Test content")
        self.assertEqual(item.source, "/path/to/doc.pdf")
        self.assertEqual(item.relevance_score, 0.85)
        self.assertEqual(item.search_type, SearchType.SEMANTIC)
        self.assertEqual(item.snippet, "Test snippet")
        self.assertEqual(item.rank, 1)


class TestQueryProcessor(unittest.TestCase):
    """Test QueryProcessor class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.mock_text_processor = Mock()
        self.mock_llm_handler = Mock()
        self.processor = QueryProcessor(
            text_processor=self.mock_text_processor,
            llm_handler=self.mock_llm_handler
        )
    
    def test_initialization(self):
        """Test query processor initialization."""
        self.assertEqual(self.processor.text_processor, self.mock_text_processor)
        self.assertEqual(self.processor.llm_handler, self.mock_llm_handler)
        self.assertIsInstance(self.processor.operators, dict)
        self.assertIsInstance(self.processor.query_indicators, dict)
    
    def test_clean_query(self):
        """Test query cleaning."""
        # Test whitespace normalization
        cleaned = self.processor._clean_query("  test   query  ")
        self.assertEqual(cleaned, "test query")
        
        # Test contraction expansion
        cleaned = self.processor._clean_query("what's the answer")
        self.assertEqual(cleaned, "what is the answer")
        
        cleaned = self.processor._clean_query("how's it working")
        self.assertEqual(cleaned, "how is it working")
    
    def test_extract_operators(self):
        """Test operator extraction."""
        # Test AND operator
        operators = self.processor._extract_operators("python AND machine learning")
        self.assertIn('AND', operators)
        
        # Test phrase operator
        operators = self.processor._extract_operators('"exact phrase"')
        self.assertIn('PHRASE', operators)
        self.assertEqual(operators['PHRASE'], ['exact phrase'])
        
        # Test field operator
        operators = self.processor._extract_operators("title:python")
        self.assertIn('FIELD', operators)
    
    def test_classify_query_type(self):
        """Test query type classification."""
        # Test factual query
        query_type = self.processor._classify_query_type("what is machine learning")
        self.assertEqual(query_type, QueryType.FACTUAL)
        
        # Test procedural query
        query_type = self.processor._classify_query_type("how to install python")
        self.assertEqual(query_type, QueryType.PROCEDURAL)
        
        # Test comparative query
        query_type = self.processor._classify_query_type("compare python vs java")
        self.assertEqual(query_type, QueryType.COMPARATIVE)
        
        # Test exploratory query (default)
        query_type = self.processor._classify_query_type("random text")
        self.assertEqual(query_type, QueryType.EXPLORATORY)
    
    def test_determine_search_type(self):
        """Test search type determination."""
        # Test exact search for phrases
        search_type = self.processor._determine_search_type(
            '"exact phrase"', 
            {'PHRASE': ['exact phrase']}
        )
        self.assertEqual(search_type, SearchType.EXACT)
        
        # Test keyword search for boolean operators
        search_type = self.processor._determine_search_type(
            "python AND machine learning", 
            {'AND': ['AND']}
        )
        self.assertEqual(search_type, SearchType.KEYWORD)
        
        # Test fuzzy search for similarity indicators
        search_type = self.processor._determine_search_type(
            "find similar documents", 
            {}
        )
        self.assertEqual(search_type, SearchType.FUZZY)
        
        # Test hybrid search (default)
        search_type = self.processor._determine_search_type("python programming", {})
        self.assertEqual(search_type, SearchType.HYBRID)
    
    def test_extract_keywords(self):
        """Test keyword extraction."""
        # Mock text analysis result
        mock_analysis = Mock()
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ['python', 'programming', 'tutorial']
        
        keywords = self.processor._extract_keywords(mock_analysis, "python programming tutorial")
        self.assertEqual(set(keywords), {'python', 'programming', 'tutorial'})
        
        # Test fallback keyword extraction
        keywords = self.processor._extract_keywords(None, "python programming tutorial")
        self.assertIn('python', keywords)
        self.assertIn('programming', keywords)
        self.assertIn('tutorial', keywords)
        
        # Test stop word removal
        keywords = self.processor._extract_keywords(None, "the python programming tutorial")
        self.assertNotIn('the', keywords)
    
    def test_process_query_success(self):
        """Test successful query processing."""
        # Mock text analysis
        mock_analysis = Mock()
        mock_analysis.keywords = Mock()
        mock_analysis.keywords.keywords = ['python', 'programming']
        mock_analysis.entities = ['Python']
        mock_analysis.language = Mock()
        mock_analysis.language.confidence = 0.9
        
        self.mock_text_processor.analyze_text.return_value = mock_analysis
        
        # Process query
        result = self.processor.process_query("python programming tutorial")
        
        # Verify result
        self.assertIsInstance(result, SearchQuery)
        self.assertEqual(result.original_query, "python programming tutorial")
        self.assertIn('python', result.keywords)
        self.assertIn('programming', result.keywords)
        self.assertEqual(result.entities, ['python'])  # Lowercased
        self.assertGreater(result.confidence, 0.5)
    
    def test_process_query_error_handling(self):
        """Test query processing error handling."""
        # Mock text processor to raise exception
        self.mock_text_processor.analyze_text.side_effect = Exception("Analysis failed")
        
        # Process query
        result = self.processor.process_query("test query")
        
        # Should return basic query on error
        self.assertIsInstance(result, SearchQuery)
        self.assertEqual(result.original_query, "test query")
        self.assertEqual(result.confidence, 0.5)


class TestSearchQuerySystem(unittest.TestCase):
    """Test SearchQuerySystem class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.mock_settings = Mock()
        
        # Create search system with mocked components
        with patch('src.core.search_query_system.EmbeddingHandler'), \
             patch('src.core.search_query_system.VectorStore'), \
             patch('src.core.search_query_system.TextProcessor'):
            
            self.search_system = SearchQuerySystem(self.mock_settings)
        
        # Mock components
        self.search_system.embedding_handler = Mock()
        self.search_system.vector_store = Mock()
        self.search_system.text_processor = Mock()
        self.search_system.query_processor = Mock()
    
    def test_initialization(self):
        """Test search system initialization."""
        self.assertIsNotNone(self.search_system.embedding_handler)
        self.assertIsNotNone(self.search_system.vector_store)
        self.assertIsNotNone(self.search_system.text_processor)
        self.assertIsNotNone(self.search_system.query_processor)
        self.assertEqual(self.search_system.max_results, 50)
        self.assertEqual(self.search_system.query_history, [])
        self.assertIsInstance(self.search_system.stats, dict)
    
    def test_semantic_search(self):
        """Test semantic search functionality."""
        # Mock query
        mock_query = SearchQuery(
            original_query="machine learning",
            processed_query="machine learning",
            query_type=QueryType.CONCEPTUAL,
            search_type=SearchType.SEMANTIC,
            keywords=["machine", "learning"]
        )
        
        # Mock embedding result
        mock_embedding_result = EmbeddingResult(
            embeddings=[[0.1, 0.2, 0.3, 0.4, 0.5]],
            model_name="test-model",
            processing_time=0.1
        )
        self.search_system.embedding_handler.encode_texts.return_value = mock_embedding_result
        
        # Mock vector store results
        mock_metadata = DocumentMetadata(
            title="ML Tutorial",
            content="Machine learning tutorial content",
            source="/path/to/ml.pdf",
            custom_fields={'document_id': 'doc123'}
        )
        mock_vector_result = SearchResult(
            similarity_score=0.85,
            metadata=mock_metadata,
            rank=1
        )
        self.search_system.vector_store.search_by_embedding.return_value = [mock_vector_result]
        
        # Perform semantic search
        results = self.search_system._semantic_search(mock_query, 10)
        
        # Verify results
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].document_id, 'doc123')
        self.assertEqual(results[0].title, "ML Tutorial")
        self.assertEqual(results[0].relevance_score, 0.85)
        self.assertEqual(results[0].search_type, SearchType.SEMANTIC)
    
    def test_keyword_search(self):
        """Test keyword search functionality."""
        # Mock query
        mock_query = SearchQuery(
            original_query="python programming",
            processed_query="python programming",
            query_type=QueryType.EXPLORATORY,
            search_type=SearchType.KEYWORD,
            keywords=["python", "programming"]
        )
        
        # Mock vector store documents
        mock_metadata = DocumentMetadata(
            title="Python Programming Guide",
            content="This is a comprehensive python programming tutorial",
            source="/path/to/python.pdf",
            custom_fields={'document_id': 'doc456'}
        )
        mock_doc = Mock()
        mock_doc.metadata = mock_metadata
        
        self.search_system.vector_store.get_all_documents.return_value = [mock_doc]
        
        # Perform keyword search
        results = self.search_system._keyword_search(mock_query, 10)
        
        # Verify results
        self.assertGreater(len(results), 0)
        self.assertEqual(results[0].document_id, 'doc456')
        self.assertEqual(results[0].search_type, SearchType.KEYWORD)
        self.assertGreater(results[0].relevance_score, 0)
    
    def test_hybrid_search(self):
        """Test hybrid search combining multiple methods."""
        # Mock query
        mock_query = SearchQuery(
            original_query="artificial intelligence",
            processed_query="artificial intelligence",
            query_type=QueryType.CONCEPTUAL,
            search_type=SearchType.HYBRID,
            keywords=["artificial", "intelligence"]
        )
        
        # Mock semantic search results
        semantic_result = SearchResultItem(
            document_id="doc1",
            title="AI Overview",
            content="AI content",
            source="/ai.pdf",
            relevance_score=0.9,
            search_type=SearchType.SEMANTIC
        )
        
        # Mock keyword search results
        keyword_result = SearchResultItem(
            document_id="doc2",
            title="AI Tutorial",
            content="AI tutorial content",
            source="/tutorial.pdf",
            relevance_score=0.7,
            search_type=SearchType.KEYWORD
        )
        
        # Mock search methods
        with patch.object(self.search_system, '_semantic_search', return_value=[semantic_result]), \
             patch.object(self.search_system, '_keyword_search', return_value=[keyword_result]):
            
            results = self.search_system._hybrid_search(mock_query, 10)
            
            # Verify hybrid results
            self.assertEqual(len(results), 2)
            self.assertTrue(all(r.search_type == SearchType.HYBRID for r in results))
            # Results should be sorted by relevance
            self.assertGreaterEqual(results[0].relevance_score, results[1].relevance_score)
    
    def test_search_with_filters(self):
        """Test search with metadata filters."""
        # Mock query with filters
        mock_query = SearchQuery(
            original_query="python",
            processed_query="python",
            query_type=QueryType.EXPLORATORY,
            search_type=SearchType.HYBRID,
            keywords=["python"],
            filters={"category": "programming"}
        )
        
        # Mock search results
        matching_result = SearchResultItem(
            document_id="doc1",
            title="Python Guide",
            content="Python content",
            source="/python.pdf",
            relevance_score=0.8,
            search_type=SearchType.HYBRID,
            metadata={"category": "programming"}
        )
        
        non_matching_result = SearchResultItem(
            document_id="doc2",
            title="Java Guide",
            content="Java content",
            source="/java.pdf",
            relevance_score=0.7,
            search_type=SearchType.HYBRID,
            metadata={"category": "other"}
        )
        
        results = [matching_result, non_matching_result]
        filtered_results = self.search_system._apply_filters(results, mock_query.filters)
        
        # Should only return matching result
        self.assertEqual(len(filtered_results), 1)
        self.assertEqual(filtered_results[0].document_id, "doc1")
    
    def test_result_sorting(self):
        """Test search result sorting."""
        # Create test results
        results = [
            SearchResultItem("doc1", "B Title", "content", "/b.pdf", 0.7, SearchType.HYBRID, metadata={"date": "2023-01-01"}),
            SearchResultItem("doc2", "A Title", "content", "/a.pdf", 0.9, SearchType.HYBRID, metadata={"date": "2023-02-01"}),
            SearchResultItem("doc3", "C Title", "content", "/c.pdf", 0.8, SearchType.HYBRID, metadata={"date": "2022-12-01"})
        ]
        
        # Test relevance sorting (default)
        sorted_results = self.search_system._sort_results(results, SortOrder.RELEVANCE)
        self.assertEqual([r.relevance_score for r in sorted_results], [0.9, 0.8, 0.7])
        
        # Test title sorting
        sorted_results = self.search_system._sort_results(results, SortOrder.TITLE)
        self.assertEqual([r.title for r in sorted_results], ["A Title", "B Title", "C Title"])
        
        # Test date sorting
        sorted_results = self.search_system._sort_results(results, SortOrder.DATE)
        self.assertEqual([r.metadata["date"] for r in sorted_results], ["2023-02-01", "2023-01-01", "2022-12-01"])
    
    def test_snippet_generation(self):
        """Test snippet generation with keyword highlighting."""
        content = "This is a long document about machine learning and artificial intelligence. " * 10
        keywords = ["machine", "learning"]
        
        snippet = self.search_system._generate_snippet(content, keywords)
        
        # Should contain keywords and be limited in length
        self.assertLessEqual(len(snippet), self.search_system.snippet_length + 10)  # Allow for ellipsis
        self.assertTrue(any(kw in snippet.lower() for kw in keywords))
    
    def test_highlight_generation(self):
        """Test highlight generation."""
        content = "Python is a programming language. Python is easy to learn."
        keywords = ["python", "programming"]
        
        highlights = self.search_system._generate_highlights(content, keywords)
        
        # Should generate highlights for keywords
        self.assertGreater(len(highlights), 0)
        self.assertTrue(any("<mark>" in highlight for highlight in highlights))
    
    def test_facet_generation(self):
        """Test facet generation from results."""
        results = [
            SearchResultItem("doc1", "Title1", "content", "/file1.pdf", 0.8, SearchType.HYBRID, 
                           metadata={"category": "tech", "quality_score": 0.9}),
            SearchResultItem("doc2", "Title2", "content", "/file2.docx", 0.7, SearchType.HYBRID, 
                           metadata={"category": "tech", "quality_score": 0.6}),
            SearchResultItem("doc3", "Title3", "content", "/file3.txt", 0.6, SearchType.HYBRID, 
                           metadata={"category": "science", "quality_score": 0.8})
        ]
        
        facets = self.search_system._generate_facets(results)
        
        # Verify facets
        self.assertIn('category', facets)
        self.assertIn('file_type', facets)
        self.assertIn('quality', facets)
        
        self.assertEqual(facets['category']['tech'], 2)
        self.assertEqual(facets['category']['science'], 1)
        self.assertEqual(facets['file_type']['.pdf'], 1)
        self.assertEqual(facets['file_type']['.docx'], 1)
    
    def test_search_statistics(self):
        """Test search statistics tracking."""
        initial_stats = self.search_system.get_search_stats()
        self.assertEqual(initial_stats['total_searches'], 0)
        
        # Mock successful search
        mock_query = Mock()
        mock_query.query_type = QueryType.EXPLORATORY
        mock_query.search_type = SearchType.HYBRID
        
        self.search_system.query_processor.process_query.return_value = mock_query
        
        with patch.object(self.search_system, '_hybrid_search', return_value=[]), \
             patch.object(self.search_system, '_apply_filters', return_value=[]), \
             patch.object(self.search_system, '_sort_results', return_value=[]), \
             patch.object(self.search_system, '_enhance_results', return_value=[]), \
             patch.object(self.search_system, '_generate_facets', return_value={}), \
             patch.object(self.search_system, '_generate_suggestions', return_value=[]):
            
            self.search_system.search("test query")
        
        # Check updated statistics
        updated_stats = self.search_system.get_search_stats()
        self.assertEqual(updated_stats['total_searches'], 1)
        self.assertEqual(updated_stats['successful_searches'], 1)
    
    def test_query_history(self):
        """Test query history management."""
        # Initially empty
        history = self.search_system.get_query_history()
        self.assertEqual(len(history), 0)
        
        # Add queries to history
        self.search_system._add_to_history("query1", 5)
        self.search_system._add_to_history("query2", 3)
        
        # Check history
        history = self.search_system.get_query_history()
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]['query'], "query1")
        self.assertEqual(history[1]['query'], "query2")
        
        # Clear history
        self.search_system.clear_history()
        history = self.search_system.get_query_history()
        self.assertEqual(len(history), 0)


class TestSearchQuerySystemIntegration(unittest.TestCase):
    """Integration tests for SearchQuerySystem."""
    
    def setUp(self):
        """Set up integration test fixtures."""
        self.mock_settings = Mock()
        
        with patch('src.core.search_query_system.EmbeddingHandler'), \
             patch('src.core.search_query_system.VectorStore'), \
             patch('src.core.search_query_system.TextProcessor'):
            
            self.search_system = SearchQuerySystem(self.mock_settings)
    
    def test_end_to_end_search(self):
        """Test complete end-to-end search workflow."""
        # Mock all components for successful search
        mock_query = SearchQuery(
            original_query="python programming",
            processed_query="python programming",
            query_type=QueryType.EXPLORATORY,
            search_type=SearchType.HYBRID,
            keywords=["python", "programming"],
            expanded_terms=["coding", "development"]
        )
        
        mock_result = SearchResultItem(
            document_id="doc123",
            title="Python Programming Guide",
            content="Comprehensive guide to Python programming",
            source="/python_guide.pdf",
            relevance_score=0.85,
            search_type=SearchType.HYBRID,
            metadata={"category": "programming", "quality_score": 0.8}
        )
        
        # Configure mocks
        self.search_system.query_processor = Mock()
        self.search_system.query_processor.process_query.return_value = mock_query
        
        with patch.object(self.search_system, '_hybrid_search', return_value=[mock_result]):
            # Perform search
            results = self.search_system.search("python programming")
            
            # Verify complete results
            self.assertIsInstance(results, SearchResults)
            self.assertEqual(results.query, mock_query)
            self.assertEqual(len(results.results), 1)
            self.assertEqual(results.results[0].document_id, "doc123")
            self.assertGreater(results.search_time, 0)
            self.assertIsInstance(results.facets, dict)
            self.assertIsInstance(results.suggestions, list)
    
    def test_search_error_recovery(self):
        """Test search error recovery and fallback."""
        # Configure query processor to raise exception
        self.search_system.query_processor = Mock()
        self.search_system.query_processor.process_query.side_effect = Exception("Processing failed")
        
        # Search should not crash and return empty results
        results = self.search_system.search("test query")
        
        self.assertIsInstance(results, SearchResults)
        self.assertEqual(len(results.results), 0)
        self.assertEqual(results.total_results, 0)
        self.assertGreater(len(results.suggestions), 0)  # Should have fallback suggestions
    
    def test_performance_with_large_result_set(self):
        """Test performance with large result sets."""
        # Mock large result set
        large_results = []
        for i in range(1000):
            result = SearchResultItem(
                document_id=f"doc{i}",
                title=f"Document {i}",
                content=f"Content for document {i}",
                source=f"/doc{i}.pdf",
                relevance_score=0.8 - (i * 0.0001),  # Decreasing relevance
                search_type=SearchType.HYBRID
            )
            large_results.append(result)
        
        mock_query = SearchQuery(
            original_query="test",
            processed_query="test",
            query_type=QueryType.EXPLORATORY,
            search_type=SearchType.HYBRID,
            keywords=["test"]
        )
        
        self.search_system.query_processor = Mock()
        self.search_system.query_processor.process_query.return_value = mock_query
        
        with patch.object(self.search_system, '_hybrid_search', return_value=large_results):
            start_time = time.time()
            results = self.search_system.search("test", max_results=50)
            search_time = time.time() - start_time
            
            # Should handle large results efficiently
            self.assertLessEqual(len(results.results), 50)  # Respects max_results
            self.assertLess(search_time, 1.0)  # Should be fast
            self.assertEqual(results.total_results, 1000)  # Reports total


if __name__ == '__main__':
    unittest.main()
