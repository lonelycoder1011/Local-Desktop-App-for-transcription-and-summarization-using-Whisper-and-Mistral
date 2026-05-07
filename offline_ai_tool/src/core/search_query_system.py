"""Advanced search and query system with natural language processing.

This module provides comprehensive search capabilities including:
- Natural language query processing and understanding
- Semantic search using vector embeddings
- Keyword-based traditional search
- Hybrid search combining multiple methods
- Advanced result ranking and filtering
- Query expansion and suggestion system
"""

import logging
import time
import re
import threading
from typing import List, Dict, Any, Optional, Union, Tuple, Set
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import json
from collections import defaultdict, Counter
import math

# Project imports
from src.models.embedding_handler import EmbeddingHandler, EmbeddingResult
from src.core.vector_store import VectorStore, SearchResult, DocumentMetadata
from src.core.text_processor import TextProcessor, TextAnalysisResult
from src.models.llm_handler import LLMHandler, GenerationConfig
from config.settings import Settings

logger = logging.getLogger(__name__)


class SearchType(Enum):
    """Types of search methods available."""
    SEMANTIC = "semantic"
    KEYWORD = "keyword"
    HYBRID = "hybrid"
    FUZZY = "fuzzy"
    EXACT = "exact"


class QueryType(Enum):
    """Types of queries based on intent."""
    FACTUAL = "factual"
    CONCEPTUAL = "conceptual"
    PROCEDURAL = "procedural"
    COMPARATIVE = "comparative"
    EXPLORATORY = "exploratory"


class SortOrder(Enum):
    """Sort order for search results."""
    RELEVANCE = "relevance"
    DATE = "date"
    TITLE = "title"
    SIZE = "size"
    QUALITY = "quality"


@dataclass
class QueryContext:
    """Context information for search queries."""
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    previous_queries: List[str] = field(default_factory=list)
    filters: Dict[str, Any] = field(default_factory=dict)
    preferences: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SearchQuery:
    """Structured representation of a search query."""
    original_query: str
    processed_query: str
    query_type: QueryType
    search_type: SearchType
    keywords: List[str] = field(default_factory=list)
    entities: List[str] = field(default_factory=list)
    filters: Dict[str, Any] = field(default_factory=dict)
    operators: Dict[str, Any] = field(default_factory=dict)
    expanded_terms: List[str] = field(default_factory=list)
    confidence: float = 1.0


@dataclass
class SearchResultItem:
    """Individual search result with enhanced metadata."""
    document_id: str
    title: str
    content: str
    source: str
    relevance_score: float
    search_type: SearchType
    highlights: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    snippet: str = ""
    rank: int = 0


@dataclass
class SearchResults:
    """Complete search results with metadata."""
    query: SearchQuery
    results: List[SearchResultItem]
    total_results: int
    search_time: float
    facets: Dict[str, Dict[str, int]] = field(default_factory=dict)
    suggestions: List[str] = field(default_factory=list)
    query_expansion: List[str] = field(default_factory=list)


class SearchQuerySystemError(Exception):
    """Custom exception for search system errors."""
    pass


class QueryProcessor:
    """Natural language query processing and understanding."""
    
    def __init__(self, text_processor: TextProcessor, llm_handler: Optional[LLMHandler] = None):
        """Initialize query processor.
        
        Args:
            text_processor: Text processor for NLP analysis
            llm_handler: Optional LLM handler for query understanding
        """
        self.text_processor = text_processor
        self.llm_handler = llm_handler
        
        # Query patterns and operators
        self.operators = {
            'AND': r'\b(?:and|&|\+)\b',
            'OR': r'\b(?:or|\|)\b',
            'NOT': r'\b(?:not|-|!)\b',
            'PHRASE': r'"([^"]*)"',
            'WILDCARD': r'\*|\?',
            'FIELD': r'(\w+):([^\s]+)',
            'RANGE': r'\[([^\]]+)\s+TO\s+([^\]]+)\]'
        }
        
        # Query type indicators
        self.query_indicators = {
            QueryType.FACTUAL: ['what', 'who', 'when', 'where', 'which', 'how many'],
            QueryType.CONCEPTUAL: ['why', 'how', 'explain', 'describe', 'concept'],
            QueryType.PROCEDURAL: ['how to', 'steps', 'process', 'procedure', 'guide'],
            QueryType.COMPARATIVE: ['compare', 'versus', 'vs', 'difference', 'better'],
            QueryType.EXPLORATORY: ['find', 'search', 'look for', 'discover', 'explore']
        }
    
    def process_query(self, query: str, context: Optional[QueryContext] = None) -> SearchQuery:
        """Process and analyze a search query.
        
        Args:
            query: Raw search query string
            context: Optional query context
            
        Returns:
            Processed SearchQuery object
        """
        try:
            # Clean and normalize query
            processed_query = self._clean_query(query)
            
            # Extract operators and special syntax
            operators = self._extract_operators(processed_query)
            
            # Remove operators from query for analysis
            clean_query = self._remove_operators(processed_query)
            
            # Analyze query with text processor
            analysis = self._analyze_query_text(clean_query)
            
            # Determine query type
            query_type = self._classify_query_type(clean_query)
            
            # Determine search type
            search_type = self._determine_search_type(query, operators)
            
            # Extract keywords and entities
            keywords = self._extract_keywords(analysis, clean_query)
            entities = self._extract_entities(analysis)
            
            # Extract filters from operators
            filters = self._extract_filters(operators, context)
            
            # Expand query terms
            expanded_terms = self._expand_query_terms(keywords, context)
            
            return SearchQuery(
                original_query=query,
                processed_query=processed_query,
                query_type=query_type,
                search_type=search_type,
                keywords=keywords,
                entities=entities,
                filters=filters,
                operators=operators,
                expanded_terms=expanded_terms,
                confidence=self._calculate_confidence(analysis)
            )
            
        except Exception as e:
            logger.error(f"Error processing query '{query}': {e}")
            # Return basic query on error
            return SearchQuery(
                original_query=query,
                processed_query=query.strip(),
                query_type=QueryType.EXPLORATORY,
                search_type=SearchType.HYBRID,
                keywords=query.split(),
                confidence=0.5
            )
    
    def _clean_query(self, query: str) -> str:
        """Clean and normalize query string."""
        # Remove extra whitespace
        query = re.sub(r'\s+', ' ', query.strip())
        
        # Handle common typos and variations
        query = re.sub(r'\b(?:whats|what\'s)\b', 'what is', query, flags=re.IGNORECASE)
        query = re.sub(r'\b(?:hows|how\'s)\b', 'how is', query, flags=re.IGNORECASE)
        
        return query
    
    def _extract_operators(self, query: str) -> Dict[str, Any]:
        """Extract search operators from query."""
        operators = {}
        
        for op_name, pattern in self.operators.items():
            matches = re.findall(pattern, query, re.IGNORECASE)
            if matches:
                operators[op_name] = matches
        
        return operators
    
    def _remove_operators(self, query: str) -> str:
        """Remove operators from query for text analysis."""
        clean_query = query
        
        # Remove operator patterns but keep the content
        for pattern in self.operators.values():
            clean_query = re.sub(pattern, ' ', clean_query, flags=re.IGNORECASE)
        
        # Clean up extra spaces
        clean_query = re.sub(r'\s+', ' ', clean_query.strip())
        
        return clean_query
    
    def _analyze_query_text(self, query: str) -> Optional[TextAnalysisResult]:
        """Analyze query text using text processor."""
        try:
            return self.text_processor.analyze_text(query)
        except Exception as e:
            logger.warning(f"Text analysis failed for query: {e}")
            return None
    
    def _classify_query_type(self, query: str) -> QueryType:
        """Classify the type of query based on content."""
        query_lower = query.lower()
        
        # Check for query type indicators
        for query_type, indicators in self.query_indicators.items():
            for indicator in indicators:
                if indicator in query_lower:
                    return query_type
        
        # Default to exploratory
        return QueryType.EXPLORATORY
    
    def _determine_search_type(self, query: str, operators: Dict[str, Any]) -> SearchType:
        """Determine the best search type for the query."""
        # Check for exact phrase queries
        if 'PHRASE' in operators:
            return SearchType.EXACT
        
        # Check for complex boolean queries
        if any(op in operators for op in ['AND', 'OR', 'NOT']):
            return SearchType.KEYWORD
        
        # Check for wildcards or fuzzy search indicators
        if 'WILDCARD' in operators or any(word in query.lower() for word in ['similar', 'like', 'related']):
            return SearchType.FUZZY
        
        # Default to hybrid search
        return SearchType.HYBRID
    
    def _extract_keywords(self, analysis: Optional[TextAnalysisResult], query: str) -> List[str]:
        """Extract keywords from query analysis."""
        keywords = []
        
        if analysis and analysis.keywords:
            keywords.extend([kw.lower() for kw in analysis.keywords.keywords])
        
        # Fallback to simple word extraction
        if not keywords:
            # Remove common stop words
            stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were'}
            words = [word.lower().strip('.,!?;:') for word in query.split()]
            keywords = [word for word in words if word not in stop_words and len(word) > 2]
        
        return list(set(keywords))  # Remove duplicates
    
    def _extract_entities(self, analysis: Optional[TextAnalysisResult]) -> List[str]:
        """Extract named entities from query analysis."""
        if analysis and analysis.entities:
            return [entity.lower() for entity in analysis.entities]
        return []
    
    def _extract_filters(self, operators: Dict[str, Any], context: Optional[QueryContext]) -> Dict[str, Any]:
        """Extract filters from operators and context."""
        filters = {}
        
        # Extract field filters (e.g., "title:python")
        if 'FIELD' in operators:
            for field, value in operators['FIELD']:
                filters[field] = value
        
        # Extract range filters
        if 'RANGE' in operators:
            for start, end in operators['RANGE']:
                filters['range'] = {'start': start, 'end': end}
        
        # Add context filters
        if context and context.filters:
            filters.update(context.filters)
        
        return filters
    
    def _expand_query_terms(self, keywords: List[str], context: Optional[QueryContext]) -> List[str]:
        """Expand query terms with synonyms and related terms."""
        expanded = []
        
        # Simple synonym expansion (could be enhanced with a proper thesaurus)
        synonyms = {
            'ai': ['artificial intelligence', 'machine learning', 'ml'],
            'python': ['programming', 'coding', 'development'],
            'document': ['file', 'text', 'paper'],
            'search': ['find', 'lookup', 'query'],
            'analysis': ['examination', 'study', 'review']
        }
        
        for keyword in keywords:
            if keyword in synonyms:
                expanded.extend(synonyms[keyword])
        
        return list(set(expanded))
    
    def _calculate_confidence(self, analysis: Optional[TextAnalysisResult]) -> float:
        """Calculate confidence score for query processing."""
        if not analysis:
            return 0.5
        
        confidence = 0.7  # Base confidence
        
        # Increase confidence if we have good language detection
        if analysis.language and analysis.language.confidence > 0.8:
            confidence += 0.1
        
        # Increase confidence if we have keywords
        if analysis.keywords and len(analysis.keywords.keywords) > 0:
            confidence += 0.1
        
        # Increase confidence if we have entities
        if analysis.entities and len(analysis.entities) > 0:
            confidence += 0.1
        
        return min(confidence, 1.0)


class SearchQuerySystem:
    """Advanced search and query system with multiple search methods."""
    
    def __init__(self, settings: Optional[Settings] = None):
        """Initialize the search query system.
        
        Args:
            settings: Settings instance for configuration
        """
        self.settings = settings or Settings()
        
        # Initialize components
        self.embedding_handler = EmbeddingHandler()
        self.vector_store = VectorStore(
            embedding_handler=self.embedding_handler
        )
        self.text_processor = TextProcessor(self.settings)
        self.llm_handler = None  # Optional LLM integration
        
        # Initialize query processor
        self.query_processor = QueryProcessor(
            text_processor=self.text_processor,
            llm_handler=self.llm_handler
        )
        
        # Search configuration
        self.max_results = 50
        self.default_similarity_threshold = 0.7
        self.snippet_length = 200
        
        # Query history and suggestions
        self.query_history = []
        self.suggestion_cache = {}
        
        # Statistics
        self.stats = {
            'total_searches': 0,
            'successful_searches': 0,
            'average_search_time': 0.0,
            'query_types': defaultdict(int),
            'search_types': defaultdict(int)
        }
        
        # Thread safety
        self.lock = threading.RLock()
        
        logger.info("SearchQuerySystem initialized")
    
    def search(self, query: str, context: Optional[QueryContext] = None,
               max_results: Optional[int] = None, sort_order: SortOrder = SortOrder.RELEVANCE) -> SearchResults:
        """Perform comprehensive search with multiple methods.
        
        Args:
            query: Search query string
            context: Optional query context
            max_results: Maximum number of results to return
            sort_order: Sort order for results
            
        Returns:
            SearchResults with ranked and filtered results
        """
        start_time = time.time()
        max_results = max_results or self.max_results
        
        try:
            with self.lock:
                self.stats['total_searches'] += 1
            
            # Process query
            processed_query = self.query_processor.process_query(query, context)
            
            # Track query type
            with self.lock:
                self.stats['query_types'][processed_query.query_type.value] += 1
                self.stats['search_types'][processed_query.search_type.value] += 1
            
            # Perform search based on query type
            results = []
            
            if processed_query.search_type == SearchType.SEMANTIC:
                results = self._semantic_search(processed_query, max_results)
            elif processed_query.search_type == SearchType.KEYWORD:
                results = self._keyword_search(processed_query, max_results)
            elif processed_query.search_type == SearchType.EXACT:
                results = self._exact_search(processed_query, max_results)
            elif processed_query.search_type == SearchType.FUZZY:
                results = self._fuzzy_search(processed_query, max_results)
            else:  # HYBRID
                results = self._hybrid_search(processed_query, max_results)
            
            # Apply filters
            results = self._apply_filters(results, processed_query.filters)
            
            # Sort results
            results = self._sort_results(results, sort_order)
            
            # Generate snippets and highlights
            results = self._enhance_results(results, processed_query)
            
            # Generate facets
            facets = self._generate_facets(results)
            
            # Generate suggestions
            suggestions = self._generate_suggestions(processed_query, results)
            
            # Calculate search time
            search_time = time.time() - start_time
            
            # Update statistics
            with self.lock:
                self.stats['successful_searches'] += 1
                self.stats['average_search_time'] = (
                    (self.stats['average_search_time'] * (self.stats['successful_searches'] - 1) + search_time) /
                    self.stats['successful_searches']
                )
            
            # Store query in history
            self._add_to_history(query, len(results))
            
            return SearchResults(
                query=processed_query,
                results=results[:max_results],
                total_results=len(results),
                search_time=search_time,
                facets=facets,
                suggestions=suggestions,
                query_expansion=processed_query.expanded_terms
            )
            
        except Exception as e:
            logger.error(f"Search failed for query '{query}': {e}")
            return SearchResults(
                query=SearchQuery(
                    original_query=query,
                    processed_query=query,
                    query_type=QueryType.EXPLORATORY,
                    search_type=SearchType.HYBRID
                ),
                results=[],
                total_results=0,
                search_time=time.time() - start_time,
                suggestions=[f"Try: {suggestion}" for suggestion in self._get_popular_queries()[:3]]
            )
    
    def _semantic_search(self, query: SearchQuery, max_results: int) -> List[SearchResultItem]:
        """Perform semantic search using embeddings."""
        try:
            # Generate query embedding
            embedding_result = self.embedding_handler.encode_texts([query.processed_query])
            if not embedding_result.embeddings:
                return []
            
            query_embedding = embedding_result.embeddings[0]
            
            # Search vector store
            vector_results = self.vector_store.search_by_embedding(
                query_embedding=query_embedding,
                k=max_results * 2,  # Get more results for filtering
                similarity_threshold=self.default_similarity_threshold
            )
            
            # Convert to SearchResultItem
            results = []
            for i, result in enumerate(vector_results):
                item = SearchResultItem(
                    document_id=result.metadata.custom_fields.get('document_id', f'doc_{i}'),
                    title=result.metadata.title or 'Untitled',
                    content=result.metadata.content or '',
                    source=result.metadata.source or '',
                    relevance_score=result.similarity_score,
                    search_type=SearchType.SEMANTIC,
                    metadata=result.metadata.custom_fields or {},
                    rank=i + 1
                )
                results.append(item)
            
            return results
            
        except Exception as e:
            logger.error(f"Semantic search failed: {e}")
            return []
    
    def _keyword_search(self, query: SearchQuery, max_results: int) -> List[SearchResultItem]:
        """Perform keyword-based search."""
        try:
            # Use vector store metadata search as keyword search
            filter_metadata = {}
            
            # Create search terms from keywords
            search_terms = query.keywords + query.entities
            
            # Search using text matching (simplified implementation)
            # In a full implementation, this would use a proper text search index
            all_results = self.vector_store.get_all_documents()
            
            results = []
            for doc in all_results:
                score = self._calculate_keyword_score(search_terms, doc)
                if score > 0:
                    item = SearchResultItem(
                        document_id=doc.metadata.custom_fields.get('document_id', 'unknown'),
                        title=doc.metadata.title or 'Untitled',
                        content=doc.metadata.content or '',
                        source=doc.metadata.source or '',
                        relevance_score=score,
                        search_type=SearchType.KEYWORD,
                        metadata=doc.metadata.custom_fields or {}
                    )
                    results.append(item)
            
            # Sort by relevance score
            results.sort(key=lambda x: x.relevance_score, reverse=True)
            
            # Assign ranks
            for i, result in enumerate(results):
                result.rank = i + 1
            
            return results[:max_results]
            
        except Exception as e:
            logger.error(f"Keyword search failed: {e}")
            return []
    
    def _exact_search(self, query: SearchQuery, max_results: int) -> List[SearchResultItem]:
        """Perform exact phrase search."""
        try:
            # Extract phrases from operators
            phrases = query.operators.get('PHRASE', [query.processed_query])
            
            all_results = self.vector_store.get_all_documents()
            results = []
            
            for doc in all_results:
                content = (doc.metadata.content or '').lower()
                title = (doc.metadata.title or '').lower()
                
                score = 0
                for phrase in phrases:
                    phrase_lower = phrase.lower()
                    if phrase_lower in content:
                        score += 1.0
                    if phrase_lower in title:
                        score += 2.0  # Title matches are more important
                
                if score > 0:
                    item = SearchResultItem(
                        document_id=doc.metadata.custom_fields.get('document_id', 'unknown'),
                        title=doc.metadata.title or 'Untitled',
                        content=doc.metadata.content or '',
                        source=doc.metadata.source or '',
                        relevance_score=score,
                        search_type=SearchType.EXACT,
                        metadata=doc.metadata.custom_fields or {}
                    )
                    results.append(item)
            
            # Sort by relevance score
            results.sort(key=lambda x: x.relevance_score, reverse=True)
            
            # Assign ranks
            for i, result in enumerate(results):
                result.rank = i + 1
            
            return results[:max_results]
            
        except Exception as e:
            logger.error(f"Exact search failed: {e}")
            return []
    
    def _fuzzy_search(self, query: SearchQuery, max_results: int) -> List[SearchResultItem]:
        """Perform fuzzy search with approximate matching."""
        try:
            # For fuzzy search, we'll use a combination of keyword matching with lower thresholds
            # and semantic search with relaxed similarity requirements
            
            # Get semantic results with lower threshold
            semantic_results = self._semantic_search(query, max_results // 2)
            
            # Modify similarity threshold for fuzzy matching
            original_threshold = self.default_similarity_threshold
            self.default_similarity_threshold = 0.5  # Lower threshold for fuzzy
            
            # Get keyword results
            keyword_results = self._keyword_search(query, max_results // 2)
            
            # Restore original threshold
            self.default_similarity_threshold = original_threshold
            
            # Combine and deduplicate results
            all_results = semantic_results + keyword_results
            seen_ids = set()
            unique_results = []
            
            for result in all_results:
                if result.document_id not in seen_ids:
                    result.search_type = SearchType.FUZZY
                    unique_results.append(result)
                    seen_ids.add(result.document_id)
            
            # Sort by relevance
            unique_results.sort(key=lambda x: x.relevance_score, reverse=True)
            
            # Assign ranks
            for i, result in enumerate(unique_results):
                result.rank = i + 1
            
            return unique_results[:max_results]
            
        except Exception as e:
            logger.error(f"Fuzzy search failed: {e}")
            return []
    
    def _hybrid_search(self, query: SearchQuery, max_results: int) -> List[SearchResultItem]:
        """Perform hybrid search combining multiple methods."""
        try:
            # Get results from different search methods
            semantic_results = self._semantic_search(query, max_results)
            keyword_results = self._keyword_search(query, max_results)
            
            # Combine results with weighted scoring
            combined_results = {}
            
            # Add semantic results with weight
            for result in semantic_results:
                doc_id = result.document_id
                if doc_id not in combined_results:
                    combined_results[doc_id] = result
                    combined_results[doc_id].relevance_score *= 0.7  # Semantic weight
                else:
                    # Boost score if found in multiple methods
                    combined_results[doc_id].relevance_score += result.relevance_score * 0.7
            
            # Add keyword results with weight
            for result in keyword_results:
                doc_id = result.document_id
                if doc_id not in combined_results:
                    combined_results[doc_id] = result
                    combined_results[doc_id].relevance_score *= 0.3  # Keyword weight
                else:
                    # Boost score if found in multiple methods
                    combined_results[doc_id].relevance_score += result.relevance_score * 0.3
            
            # Convert to list and sort
            final_results = list(combined_results.values())
            final_results.sort(key=lambda x: x.relevance_score, reverse=True)
            
            # Update search type and ranks
            for i, result in enumerate(final_results):
                result.search_type = SearchType.HYBRID
                result.rank = i + 1
            
            return final_results[:max_results]
            
        except Exception as e:
            logger.error(f"Hybrid search failed: {e}")
            return []
    
    def _calculate_keyword_score(self, search_terms: List[str], doc) -> float:
        """Calculate keyword matching score for a document."""
        if not search_terms:
            return 0.0
        
        content = (doc.metadata.content or '').lower()
        title = (doc.metadata.title or '').lower()
        
        score = 0.0
        total_terms = len(search_terms)
        
        for term in search_terms:
            term_lower = term.lower()
            
            # Count occurrences in content
            content_count = content.count(term_lower)
            if content_count > 0:
                score += min(content_count * 0.1, 1.0)  # Cap at 1.0 per term
            
            # Count occurrences in title (weighted higher)
            title_count = title.count(term_lower)
            if title_count > 0:
                score += min(title_count * 0.5, 2.0)  # Cap at 2.0 per term
        
        # Normalize by number of terms
        return score / total_terms if total_terms > 0 else 0.0
    
    def _apply_filters(self, results: List[SearchResultItem], filters: Dict[str, Any]) -> List[SearchResultItem]:
        """Apply filters to search results."""
        if not filters:
            return results
        
        filtered_results = []
        
        for result in results:
            include = True
            
            # Apply metadata filters
            for filter_key, filter_value in filters.items():
                if filter_key in result.metadata:
                    if result.metadata[filter_key] != filter_value:
                        include = False
                        break
                elif filter_key == 'category' and 'category' in result.metadata:
                    if result.metadata['category'] != filter_value:
                        include = False
                        break
            
            if include:
                filtered_results.append(result)
        
        return filtered_results
    
    def _sort_results(self, results: List[SearchResultItem], sort_order: SortOrder) -> List[SearchResultItem]:
        """Sort search results by specified order."""
        if sort_order == SortOrder.RELEVANCE:
            return sorted(results, key=lambda x: x.relevance_score, reverse=True)
        elif sort_order == SortOrder.TITLE:
            return sorted(results, key=lambda x: x.title.lower())
        elif sort_order == SortOrder.DATE:
            return sorted(results, key=lambda x: x.metadata.get('date', ''), reverse=True)
        elif sort_order == SortOrder.SIZE:
            return sorted(results, key=lambda x: x.metadata.get('file_size', 0), reverse=True)
        elif sort_order == SortOrder.QUALITY:
            return sorted(results, key=lambda x: x.metadata.get('quality_score', 0), reverse=True)
        else:
            return results
    
    def _enhance_results(self, results: List[SearchResultItem], query: SearchQuery) -> List[SearchResultItem]:
        """Enhance results with snippets and highlights."""
        for result in results:
            # Generate snippet
            result.snippet = self._generate_snippet(result.content, query.keywords)
            
            # Generate highlights
            result.highlights = self._generate_highlights(result.content, query.keywords)
        
        return results
    
    def _generate_snippet(self, content: str, keywords: List[str]) -> str:
        """Generate a snippet from content highlighting keywords."""
        if not content or not keywords:
            return content[:self.snippet_length] + "..." if len(content) > self.snippet_length else content
        
        # Find the best position for snippet based on keyword density
        best_pos = 0
        best_score = 0
        
        for i in range(0, len(content) - self.snippet_length, 50):
            snippet_text = content[i:i + self.snippet_length].lower()
            score = sum(snippet_text.count(kw.lower()) for kw in keywords)
            
            if score > best_score:
                best_score = score
                best_pos = i
        
        snippet = content[best_pos:best_pos + self.snippet_length]
        if best_pos > 0:
            snippet = "..." + snippet
        if best_pos + self.snippet_length < len(content):
            snippet = snippet + "..."
        
        return snippet
    
    def _generate_highlights(self, content: str, keywords: List[str]) -> List[str]:
        """Generate highlighted text segments."""
        highlights = []
        content_lower = content.lower()
        
        for keyword in keywords:
            keyword_lower = keyword.lower()
            start = 0
            
            while True:
                pos = content_lower.find(keyword_lower, start)
                if pos == -1:
                    break
                
                # Extract context around the keyword
                context_start = max(0, pos - 50)
                context_end = min(len(content), pos + len(keyword) + 50)
                context = content[context_start:context_end]
                
                # Highlight the keyword
                highlighted = context.replace(
                    content[pos:pos + len(keyword)],
                    f"<mark>{content[pos:pos + len(keyword)]}</mark>"
                )
                
                highlights.append(highlighted)
                start = pos + 1
        
        return highlights[:5]  # Limit to 5 highlights
    
    def _generate_facets(self, results: List[SearchResultItem]) -> Dict[str, Dict[str, int]]:
        """Generate facets for search results."""
        facets = defaultdict(lambda: defaultdict(int))
        
        for result in results:
            # Category facet
            category = result.metadata.get('category', 'Other')
            facets['category'][category] += 1
            
            # Source facet
            source = Path(result.source).suffix.lower() if result.source else 'unknown'
            facets['file_type'][source] += 1
            
            # Quality facet
            quality = result.metadata.get('quality_score', 0)
            if quality >= 0.8:
                facets['quality']['High'] += 1
            elif quality >= 0.6:
                facets['quality']['Medium'] += 1
            else:
                facets['quality']['Low'] += 1
        
        return dict(facets)
    
    def _generate_suggestions(self, query: SearchQuery, results: List[SearchResultItem]) -> List[str]:
        """Generate search suggestions based on query and results."""
        suggestions = []
        
        # If no results, suggest popular queries
        if not results:
            suggestions.extend(self._get_popular_queries()[:3])
        
        # Suggest query expansions
        if query.expanded_terms:
            for term in query.expanded_terms[:2]:
                suggestions.append(f"{query.original_query} {term}")
        
        # Suggest related terms from results
        if results:
            # Extract common terms from result titles
            title_words = []
            for result in results[:5]:  # Top 5 results
                title_words.extend(result.title.lower().split())
            
            # Find most common words
            word_counts = Counter(title_words)
            common_words = [word for word, count in word_counts.most_common(3) if len(word) > 3]
            
            for word in common_words:
                if word not in query.keywords:
                    suggestions.append(f"{query.original_query} {word}")
        
        return suggestions[:5]  # Limit to 5 suggestions
    
    def _add_to_history(self, query: str, result_count: int):
        """Add query to search history."""
        with self.lock:
            self.query_history.append({
                'query': query,
                'timestamp': time.time(),
                'result_count': result_count
            })
            
            # Keep only last 100 queries
            if len(self.query_history) > 100:
                self.query_history = self.query_history[-100:]
    
    def _get_popular_queries(self) -> List[str]:
        """Get popular queries from history."""
        if not self.query_history:
            return ['python programming', 'machine learning', 'data analysis']
        
        # Count query frequency
        query_counts = Counter(item['query'] for item in self.query_history)
        return [query for query, count in query_counts.most_common(10)]
    
    def semantic_search(self, query: str, max_results: int = 10) -> SearchResults:
        """Public wrapper for semantic search."""
        return self.search(query, max_results=max_results)
    
    def keyword_search(self, query: str, max_results: int = 10) -> SearchResults:
        """Public wrapper for keyword search."""
        return self.search(query, max_results=max_results)
    
    def hybrid_search(self, query: str, max_results: int = 10) -> SearchResults:
        """Public wrapper for hybrid search."""
        return self.search(query, max_results=max_results)

    def get_search_stats(self) -> Dict[str, Any]:
        """Get search statistics."""
        with self.lock:
            return self.stats.copy()
    
    def get_query_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get recent query history."""
        with self.lock:
            return self.query_history[-limit:] if self.query_history else []
    
    def clear_history(self):
        """Clear query history."""
        with self.lock:
            self.query_history.clear()
            self.suggestion_cache.clear()
