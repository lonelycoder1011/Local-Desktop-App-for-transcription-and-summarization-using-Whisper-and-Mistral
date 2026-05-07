"""Document Classification and Categorization System.

This module provides comprehensive document classification capabilities including:
- Content-based classification with multiple algorithms
- Topic modeling and clustering
- Category management with templates
- Automated tagging and confidence scoring
- Bulk classification and rule-based processing

The system integrates with existing components for advanced text analysis,
embedding generation, and LLM-powered classification.
"""

import logging
import threading
import time
from collections import defaultdict, Counter
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple, Any, Union
from datetime import datetime

# Standard library imports
import json
import re

# Project imports
from .text_processor import TextProcessor, TextAnalysisResult
from ..models.embedding_handler import EmbeddingHandler, SimilarityMetric
from ..models.llm_handler import LLMHandler, GenerationConfig
from .vector_store import VectorStore
from config.settings import Settings

# Configure logging
logger = logging.getLogger(__name__)


class ClassificationMethod(Enum):
    """Classification method enumeration."""
    KEYWORD_BASED = "keyword_based"
    EMBEDDING_SIMILARITY = "embedding_similarity"
    LLM_POWERED = "llm_powered"
    RULE_BASED = "rule_based"
    HYBRID = "hybrid"
    TOPIC_MODELING = "topic_modeling"


class ConfidenceLevel(Enum):
    """Classification confidence levels."""
    VERY_HIGH = "very_high"  # 0.9+
    HIGH = "high"           # 0.7-0.89
    MEDIUM = "medium"       # 0.5-0.69
    LOW = "low"            # 0.3-0.49
    VERY_LOW = "very_low"  # <0.3


class CategoryType(Enum):
    """Document category types."""
    PREDEFINED = "predefined"
    CUSTOM = "custom"
    AUTO_GENERATED = "auto_generated"


@dataclass
class ClassificationRule:
    """Rule for document classification."""
    rule_id: str
    name: str
    description: str
    keywords: List[str] = field(default_factory=list)
    patterns: List[str] = field(default_factory=list)
    category: str = ""
    confidence_weight: float = 1.0
    enabled: bool = True
    created_date: datetime = field(default_factory=datetime.now)


@dataclass
class DocumentCategory:
    """Document category definition."""
    category_id: str
    name: str
    description: str
    category_type: CategoryType
    keywords: List[str] = field(default_factory=list)
    parent_category: Optional[str] = None
    subcategories: List[str] = field(default_factory=list)
    rules: List[str] = field(default_factory=list)  # Rule IDs
    confidence_threshold: float = 0.5
    color: str = "#808080"  # Default gray
    created_date: datetime = field(default_factory=datetime.now)


@dataclass
class ClassificationResult:
    """Result of document classification."""
    document_id: str
    predicted_category: str
    confidence: float
    confidence_level: ConfidenceLevel
    method_used: ClassificationMethod
    alternative_categories: List[Tuple[str, float]] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    topics: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    processing_time: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TopicCluster:
    """Topic cluster from topic modeling."""
    cluster_id: str
    name: str
    keywords: List[str]
    documents: List[str]
    coherence_score: float
    size: int
    representative_docs: List[str] = field(default_factory=list)


@dataclass
class BulkClassificationResult:
    """Result of bulk classification operation."""
    total_documents: int
    successful_classifications: int
    failed_classifications: int
    processing_time: float
    results: List[ClassificationResult] = field(default_factory=list)
    error_details: Dict[str, str] = field(default_factory=dict)
    statistics: Dict[str, Any] = field(default_factory=dict)


class DocumentClassificationError(Exception):
    """Custom exception for document classification errors."""
    pass


class DocumentClassifier:
    """Advanced document classification and categorization system."""
    
    def __init__(self, settings: Optional[Settings] = None):
        """Initialize the document classification system.
        
        Args:
            settings: Settings instance for configuration
        """
        self.settings = settings or Settings()
        
        # Initialize components
        self.text_processor = TextProcessor(self.settings)
        self.embedding_handler = EmbeddingHandler()
        self.llm_handler = None  # Optional LLM integration
        self.vector_store = None  # Optional vector store for similarity
        
        # Classification data
        self.categories: Dict[str, DocumentCategory] = {}
        self.rules: Dict[str, ClassificationRule] = {}
        self.topic_clusters: Dict[str, TopicCluster] = {}
        
        # Predefined categories
        self._initialize_predefined_categories()
        
        # Statistics
        self.stats = {
            'total_classifications': 0,
            'successful_classifications': 0,
            'method_usage': defaultdict(int),
            'category_distribution': defaultdict(int),
            'average_processing_time': 0.0,
            'average_confidence': 0.0
        }
        
        # Thread safety
        self.lock = threading.RLock()
        
        logger.info("DocumentClassifier initialized")
    
    def _initialize_predefined_categories(self):
        """Initialize predefined document categories."""
        predefined_categories = [
            {
                'id': 'technical',
                'name': 'Technical Documentation',
                'description': 'Technical documents, manuals, specifications',
                'keywords': ['api', 'documentation', 'technical', 'manual', 'specification', 'guide', 'tutorial'],
                'color': '#2196F3'
            },
            {
                'id': 'business',
                'name': 'Business Documents',
                'description': 'Business reports, proposals, contracts',
                'keywords': ['business', 'report', 'proposal', 'contract', 'meeting', 'strategy', 'plan'],
                'color': '#4CAF50'
            },
            {
                'id': 'academic',
                'name': 'Academic Papers',
                'description': 'Research papers, academic articles, theses',
                'keywords': ['research', 'academic', 'paper', 'study', 'analysis', 'thesis', 'journal'],
                'color': '#FF9800'
            },
            {
                'id': 'legal',
                'name': 'Legal Documents',
                'description': 'Legal documents, contracts, policies',
                'keywords': ['legal', 'law', 'contract', 'policy', 'agreement', 'terms', 'clause'],
                'color': '#9C27B0'
            },
            {
                'id': 'financial',
                'name': 'Financial Documents',
                'description': 'Financial reports, statements, invoices',
                'keywords': ['financial', 'finance', 'budget', 'invoice', 'statement', 'accounting', 'revenue'],
                'color': '#F44336'
            },
            {
                'id': 'personal',
                'name': 'Personal Documents',
                'description': 'Personal notes, letters, diaries',
                'keywords': ['personal', 'note', 'letter', 'diary', 'journal', 'memo', 'reminder'],
                'color': '#607D8B'
            }
        ]
        
        for cat_data in predefined_categories:
            category = DocumentCategory(
                category_id=cat_data['id'],
                name=cat_data['name'],
                description=cat_data['description'],
                category_type=CategoryType.PREDEFINED,
                keywords=cat_data['keywords'],
                color=cat_data['color']
            )
            self.categories[cat_data['id']] = category
    
    def classify_document(self, text: str, document_id: str = None, 
                         method: ClassificationMethod = ClassificationMethod.HYBRID) -> ClassificationResult:
        """Classify a single document.
        
        Args:
            text: Document text to classify
            document_id: Optional document identifier
            method: Classification method to use
            
        Returns:
            ClassificationResult with classification details
        """
        if not text or not text.strip():
            raise DocumentClassificationError("Input text is empty")
        
        document_id = document_id or f"doc_{int(time.time())}"
        start_time = time.time()
        
        try:
            with self.lock:
                self.stats['total_classifications'] += 1
                self.stats['method_usage'][method.value] += 1
            
            # Analyze text first
            text_analysis = self._analyze_text(text)
            
            # Classify based on method
            if method == ClassificationMethod.KEYWORD_BASED:
                result = self._keyword_based_classification(text, text_analysis, document_id)
            elif method == ClassificationMethod.EMBEDDING_SIMILARITY:
                result = self._embedding_similarity_classification(text, text_analysis, document_id)
            elif method == ClassificationMethod.LLM_POWERED:
                result = self._llm_powered_classification(text, text_analysis, document_id)
            elif method == ClassificationMethod.RULE_BASED:
                result = self._rule_based_classification(text, text_analysis, document_id)
            elif method == ClassificationMethod.HYBRID:
                result = self._hybrid_classification(text, text_analysis, document_id)
            elif method == ClassificationMethod.TOPIC_MODELING:
                result = self._topic_modeling_classification(text, text_analysis, document_id)
            else:
                raise DocumentClassificationError(f"Unsupported classification method: {method}")
            
            # Calculate processing time and confidence level
            processing_time = time.time() - start_time
            result.processing_time = processing_time
            result.confidence_level = self._get_confidence_level(result.confidence)
            
            # Update statistics
            with self.lock:
                self.stats['successful_classifications'] += 1
                self.stats['category_distribution'][result.predicted_category] += 1
                self.stats['average_processing_time'] = (
                    (self.stats['average_processing_time'] * (self.stats['successful_classifications'] - 1) + processing_time) /
                    self.stats['successful_classifications']
                )
                self.stats['average_confidence'] = (
                    (self.stats['average_confidence'] * (self.stats['successful_classifications'] - 1) + result.confidence) /
                    self.stats['successful_classifications']
                )
            
            logger.debug(f"Document classified as '{result.predicted_category}' with confidence {result.confidence:.2f}")
            return result
            
        except Exception as e:
            logger.error(f"Classification failed for document {document_id}: {e}")
            raise DocumentClassificationError(f"Classification failed: {str(e)}")
    
    def classify_bulk(self, documents: List[Tuple[str, str]], 
                     method: ClassificationMethod = ClassificationMethod.HYBRID) -> BulkClassificationResult:
        """Classify multiple documents in bulk.
        
        Args:
            documents: List of (text, document_id) tuples
            method: Classification method to use
            
        Returns:
            BulkClassificationResult with batch results
        """
        if not documents:
            raise DocumentClassificationError("No documents provided")
        
        start_time = time.time()
        results = []
        errors = {}
        successful = 0
        
        for text, doc_id in documents:
            try:
                result = self.classify_document(text, doc_id, method)
                results.append(result)
                successful += 1
            except Exception as e:
                logger.warning(f"Failed to classify document {doc_id}: {e}")
                errors[doc_id] = str(e)
        
        processing_time = time.time() - start_time
        
        # Calculate statistics
        category_counts = defaultdict(int)
        confidence_sum = 0.0
        
        for result in results:
            category_counts[result.predicted_category] += 1
            confidence_sum += result.confidence
        
        avg_confidence = confidence_sum / len(results) if results else 0.0
        
        statistics = {
            'category_distribution': dict(category_counts),
            'average_confidence': avg_confidence,
            'success_rate': successful / len(documents) if documents else 0.0,
            'processing_rate': len(documents) / processing_time if processing_time > 0 else 0.0
        }
        
        return BulkClassificationResult(
            total_documents=len(documents),
            successful_classifications=successful,
            failed_classifications=len(documents) - successful,
            processing_time=processing_time,
            results=results,
            error_details=errors,
            statistics=statistics
        )
    
    def _analyze_text(self, text: str) -> Optional[Any]:
        """Analyze text using text processor.
        
        Args:
            text: Text to analyze
            
        Returns:
            TextAnalysisResult or None if analysis fails
        """
        try:
            return self.text_processor.analyze_text(text)
        except Exception as e:
            logger.warning(f"Text analysis failed: {e}")
            return None
    
    def _keyword_based_classification(self, text: str, analysis: Optional[Any], 
                                    document_id: str) -> ClassificationResult:
        """Classify document using keyword matching.
        
        Args:
            text: Document text
            analysis: Text analysis result
            document_id: Document identifier
            
        Returns:
            ClassificationResult
        """
        text_lower = text.lower()
        category_scores = defaultdict(float)
        
        # Score categories based on keyword matches
        for category_id, category in self.categories.items():
            score = 0.0
            matched_keywords = []
            
            for keyword in category.keywords:
                keyword_lower = keyword.lower()
                count = text_lower.count(keyword_lower)
                if count > 0:
                    # Weight by keyword frequency and length
                    weight = count * (len(keyword) / 10.0)
                    score += weight
                    matched_keywords.append(keyword)
            
            # Normalize by text length
            if len(text) > 0:
                score = score / (len(text) / 1000.0)  # Per 1000 characters
            
            category_scores[category_id] = score
        
        # Find best category
        if not category_scores:
            best_category = 'personal'  # Default fallback
            confidence = 0.1
        else:
            best_category = max(category_scores.items(), key=lambda x: x[1])[0]
            max_score = category_scores[best_category]
            total_score = sum(category_scores.values())
            confidence = max_score / total_score if total_score > 0 else 0.1
        
        # Get alternative categories
        sorted_categories = sorted(category_scores.items(), key=lambda x: x[1], reverse=True)
        alternatives = [(cat, score/total_score if total_score > 0 else 0) 
                       for cat, score in sorted_categories[1:4]]
        
        # Extract keywords from analysis
        keywords = []
        if analysis and hasattr(analysis, 'keywords') and analysis.keywords:
            keywords = analysis.keywords.keywords[:10]
        
        return ClassificationResult(
            document_id=document_id,
            predicted_category=best_category,
            confidence=min(confidence, 1.0),
            confidence_level=ConfidenceLevel.MEDIUM,  # Will be updated later
            method_used=ClassificationMethod.KEYWORD_BASED,
            alternative_categories=alternatives,
            keywords=keywords
        )
    
    def _embedding_similarity_classification(self, text: str, analysis: Optional[Any], 
                                           document_id: str) -> ClassificationResult:
        """Classify document using embedding similarity.
        
        Args:
            text: Document text
            analysis: Text analysis result
            document_id: Document identifier
            
        Returns:
            ClassificationResult
        """
        if not self.embedding_handler:
            logger.warning("Embedding handler not available, falling back to keyword method")
            return self._keyword_based_classification(text, analysis, document_id)
        
        try:
            # Generate embedding for the document
            doc_embedding = self.embedding_handler.encode_single_text(text)
            if not doc_embedding.embeddings:
                raise Exception("Failed to generate embedding")
            
            # Generate embeddings for category descriptions and keywords
            category_scores = {}
            
            for category_id, category in self.categories.items():
                # Create category text from description and keywords
                category_text = f"{category.description} {' '.join(category.keywords)}"
                
                try:
                    cat_embedding = self.embedding_handler.encode_single_text(category_text)
                    if cat_embedding.embeddings:
                        # Calculate similarity
                        similarity = self.embedding_handler.compute_similarity(
                            doc_embedding.embeddings[0],
                            cat_embedding.embeddings[0],
                            SimilarityMetric.COSINE
                        )
                        category_scores[category_id] = similarity.similarity_score
                except Exception as e:
                    logger.warning(f"Failed to compute similarity for category {category_id}: {e}")
                    category_scores[category_id] = 0.0
            
            # Find best category
            if not category_scores:
                return self._keyword_based_classification(text, analysis, document_id)
            
            best_category = max(category_scores.items(), key=lambda x: x[1])[0]
            confidence = category_scores[best_category]
            
            # Get alternative categories
            sorted_categories = sorted(category_scores.items(), key=lambda x: x[1], reverse=True)
            alternatives = [(cat, score) for cat, score in sorted_categories[1:4]]
            
            # Extract keywords and topics
            keywords = []
            topics = []
            if analysis:
                if hasattr(analysis, 'keywords') and analysis.keywords:
                    keywords = analysis.keywords.keywords[:10]
                if hasattr(analysis, 'categories'):
                    topics = analysis.categories[:5]
            
            return ClassificationResult(
                document_id=document_id,
                predicted_category=best_category,
                confidence=confidence,
                confidence_level=ConfidenceLevel.MEDIUM,  # Will be updated later
                method_used=ClassificationMethod.EMBEDDING_SIMILARITY,
                alternative_categories=alternatives,
                keywords=keywords,
                topics=topics
            )
            
        except Exception as e:
            logger.error(f"Embedding similarity classification failed: {e}")
            # Fallback to keyword method
            return self._keyword_based_classification(text, analysis, document_id)
    
    def _llm_powered_classification(self, text: str, analysis: Optional[Any], 
                                  document_id: str) -> ClassificationResult:
        """Classify document using LLM.
        
        Args:
            text: Document text
            analysis: Text analysis result
            document_id: Document identifier
            
        Returns:
            ClassificationResult
        """
        if not self.llm_handler:
            logger.warning("LLM handler not available, falling back to embedding method")
            return self._embedding_similarity_classification(text, analysis, document_id)
        
        try:
            # Prepare categories list for prompt
            categories_list = []
            for cat_id, category in self.categories.items():
                categories_list.append(f"- {cat_id}: {category.name} - {category.description}")
            
            categories_text = "\n".join(categories_list)
            
            # Create classification prompt
            prompt = f"""Classify the following document into one of these categories:

{categories_text}

Document text (first 1000 characters):
{text[:1000]}

Respond with only the category ID (e.g., "technical", "business", etc.) and confidence score (0.0-1.0) in this format:
Category: [category_id]
Confidence: [score]"""
            
            # Generate classification using LLM
            generation_config = GenerationConfig(
                temperature=0.1,  # Low temperature for consistent classification
                max_tokens=50
            )
            
            result = self.llm_handler.generate_text(prompt, generation_config)
            response = result.text.strip()
            
            # Parse LLM response
            category_match = re.search(r'Category:\s*(\w+)', response, re.IGNORECASE)
            confidence_match = re.search(r'Confidence:\s*([\d.]+)', response, re.IGNORECASE)
            
            if category_match:
                predicted_category = category_match.group(1).lower()
                if predicted_category not in self.categories:
                    predicted_category = 'personal'  # Fallback
            else:
                predicted_category = 'personal'  # Fallback
            
            if confidence_match:
                confidence = float(confidence_match.group(1))
                confidence = max(0.0, min(1.0, confidence))  # Clamp to [0,1]
            else:
                confidence = 0.5  # Default confidence
            
            # Extract keywords and topics
            keywords = []
            topics = []
            if analysis:
                if hasattr(analysis, 'keywords') and analysis.keywords:
                    keywords = analysis.keywords.keywords[:10]
                if hasattr(analysis, 'categories'):
                    topics = analysis.categories[:5]
            
            return ClassificationResult(
                document_id=document_id,
                predicted_category=predicted_category,
                confidence=confidence,
                confidence_level=ConfidenceLevel.MEDIUM,  # Will be updated later
                method_used=ClassificationMethod.LLM_POWERED,
                keywords=keywords,
                topics=topics
            )
            
        except Exception as e:
            logger.error(f"LLM classification failed: {e}")
            # Fallback to embedding method
            return self._embedding_similarity_classification(text, analysis, document_id)
    
    def _rule_based_classification(self, text: str, analysis: Optional[Any], 
                                 document_id: str) -> ClassificationResult:
        """Classify document using predefined rules."""
        text_lower = text.lower()
        rule_matches = []
        
        # Apply classification rules
        for rule_id, rule in self.rules.items():
            if not rule.enabled:
                continue
            
            match_score = 0.0
            
            # Check keyword matches
            for keyword in rule.keywords:
                if keyword.lower() in text_lower:
                    match_score += rule.confidence_weight
            
            # Check pattern matches
            for pattern in rule.patterns:
                try:
                    if re.search(pattern, text, re.IGNORECASE):
                        match_score += rule.confidence_weight * 2
                except re.error:
                    logger.warning(f"Invalid regex pattern in rule {rule_id}: {pattern}")
            
            if match_score > 0:
                rule_matches.append((rule.category, match_score, rule_id))
        
        # If no rules match, fall back to keyword classification
        if not rule_matches:
            return self._keyword_based_classification(text, analysis, document_id)
        
        # Find best matching rule
        best_match = max(rule_matches, key=lambda x: x[1])
        predicted_category = best_match[0]
        
        # Calculate confidence
        total_score = sum(match[1] for match in rule_matches)
        confidence = min(best_match[1] / total_score, 1.0) if total_score > 0 else 0.5
        
        # Get alternatives
        alternatives = [(match[0], match[1]/total_score) for match in rule_matches[1:4]]
        
        keywords = []
        if analysis and hasattr(analysis, 'keywords') and analysis.keywords:
            keywords = analysis.keywords.keywords[:10]
        
        return ClassificationResult(
            document_id=document_id,
            predicted_category=predicted_category,
            confidence=confidence,
            confidence_level=ConfidenceLevel.MEDIUM,
            method_used=ClassificationMethod.RULE_BASED,
            alternative_categories=alternatives,
            keywords=keywords,
            metadata={'matching_rules': [match[2] for match in rule_matches]}
        )
    
    def _hybrid_classification(self, text: str, analysis: Optional[Any], 
                             document_id: str) -> ClassificationResult:
        """Classify document using hybrid approach combining multiple methods."""
        results = []
        weights = {
            ClassificationMethod.KEYWORD_BASED: 0.3,
            ClassificationMethod.EMBEDDING_SIMILARITY: 0.4,
            ClassificationMethod.RULE_BASED: 0.3
        }
        
        # Get results from different methods
        try:
            keyword_result = self._keyword_based_classification(text, analysis, document_id)
            results.append((keyword_result, weights[ClassificationMethod.KEYWORD_BASED]))
        except Exception as e:
            logger.warning(f"Keyword classification failed in hybrid: {e}")
        
        try:
            embedding_result = self._embedding_similarity_classification(text, analysis, document_id)
            results.append((embedding_result, weights[ClassificationMethod.EMBEDDING_SIMILARITY]))
        except Exception as e:
            logger.warning(f"Embedding classification failed in hybrid: {e}")
        
        if self.rules:
            try:
                rule_result = self._rule_based_classification(text, analysis, document_id)
                results.append((rule_result, weights[ClassificationMethod.RULE_BASED]))
            except Exception as e:
                logger.warning(f"Rule-based classification failed in hybrid: {e}")
        
        if not results:
            # Fallback to keyword method
            return self._keyword_based_classification(text, analysis, document_id)
        
        # Combine results with weighted voting
        category_scores = defaultdict(float)
        all_keywords = set()
        all_topics = set()
        
        for result, weight in results:
            category_scores[result.predicted_category] += result.confidence * weight
            all_keywords.update(result.keywords)
            all_topics.update(result.topics)
        
        # Find best category
        best_category = max(category_scores.items(), key=lambda x: x[1])[0]
        confidence = category_scores[best_category]
        
        # Get alternatives
        sorted_categories = sorted(category_scores.items(), key=lambda x: x[1], reverse=True)
        alternatives = [(cat, score) for cat, score in sorted_categories[1:4]]
        
        return ClassificationResult(
            document_id=document_id,
            predicted_category=best_category,
            confidence=min(confidence, 1.0),
            confidence_level=ConfidenceLevel.MEDIUM,
            method_used=ClassificationMethod.HYBRID,
            alternative_categories=alternatives,
            keywords=list(all_keywords)[:10],
            topics=list(all_topics)[:5]
        )
    
    def _topic_modeling_classification(self, text: str, analysis: Optional[Any], 
                                     document_id: str) -> ClassificationResult:
        """Classify document using topic modeling approach."""
        # Simple topic modeling using keyword frequency
        words = text.lower().split()
        word_freq = Counter(words)
        
        # Remove common stop words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'}
        filtered_words = {word: freq for word, freq in word_freq.items() 
                         if word not in stop_words and len(word) > 2}
        
        # Get top keywords
        top_keywords = [word for word, freq in sorted(filtered_words.items(), 
                                                     key=lambda x: x[1], reverse=True)[:20]]
        
        # Score categories based on keyword overlap
        category_scores = defaultdict(float)
        for category_id, category in self.categories.items():
            overlap = len(set(top_keywords).intersection(set(category.keywords)))
            category_scores[category_id] = overlap / max(len(category.keywords), 1)
        
        # Find best category
        if not category_scores:
            best_category = 'personal'
            confidence = 0.1
        else:
            best_category = max(category_scores.items(), key=lambda x: x[1])[0]
            confidence = category_scores[best_category]
        
        # Get alternatives
        sorted_categories = sorted(category_scores.items(), key=lambda x: x[1], reverse=True)
        alternatives = [(cat, score) for cat, score in sorted_categories[1:4]]
        
        return ClassificationResult(
            document_id=document_id,
            predicted_category=best_category,
            confidence=confidence,
            confidence_level=ConfidenceLevel.MEDIUM,
            method_used=ClassificationMethod.TOPIC_MODELING,
            alternative_categories=alternatives,
            keywords=top_keywords[:10],
            topics=[best_category]
        )
    
    def _get_confidence_level(self, confidence: float) -> ConfidenceLevel:
        """Convert confidence score to confidence level."""
        if confidence >= 0.9:
            return ConfidenceLevel.VERY_HIGH
        elif confidence >= 0.7:
            return ConfidenceLevel.HIGH
        elif confidence >= 0.5:
            return ConfidenceLevel.MEDIUM
        elif confidence >= 0.3:
            return ConfidenceLevel.LOW
        else:
            return ConfidenceLevel.VERY_LOW
    
    # Category Management Methods
    def add_category(self, category: DocumentCategory) -> bool:
        """Add a new category."""
        try:
            with self.lock:
                self.categories[category.category_id] = category
            logger.info(f"Added category: {category.name}")
            return True
        except Exception as e:
            logger.error(f"Failed to add category: {e}")
            return False
    
    def remove_category(self, category_id: str) -> bool:
        """Remove a category."""
        try:
            with self.lock:
                if category_id in self.categories:
                    del self.categories[category_id]
                    logger.info(f"Removed category: {category_id}")
                    return True
                return False
        except Exception as e:
            logger.error(f"Failed to remove category: {e}")
            return False
    
    def get_categories(self) -> Dict[str, DocumentCategory]:
        """Get all categories."""
        with self.lock:
            return self.categories.copy()
    
    def add_rule(self, rule: ClassificationRule) -> bool:
        """Add a classification rule."""
        try:
            with self.lock:
                self.rules[rule.rule_id] = rule
            logger.info(f"Added rule: {rule.name}")
            return True
        except Exception as e:
            logger.error(f"Failed to add rule: {e}")
            return False
    
    def remove_rule(self, rule_id: str) -> bool:
        """Remove a classification rule."""
        try:
            with self.lock:
                if rule_id in self.rules:
                    del self.rules[rule_id]
                    logger.info(f"Removed rule: {rule_id}")
                    return True
                return False
        except Exception as e:
            logger.error(f"Failed to remove rule: {e}")
            return False
    
    def get_rules(self) -> Dict[str, ClassificationRule]:
        """Get all classification rules."""
        with self.lock:
            return self.rules.copy()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get classification statistics."""
        with self.lock:
            return self.stats.copy()
    
    def clear_stats(self):
        """Clear classification statistics."""
        with self.lock:
            self.stats = {
                'total_classifications': 0,
                'successful_classifications': 0,
                'method_usage': defaultdict(int),
                'category_distribution': defaultdict(int),
                'average_processing_time': 0.0,
                'average_confidence': 0.0
            }
    
    def export_categories(self, file_path: Path) -> bool:
        """Export categories to JSON file."""
        try:
            categories_data = {}
            for cat_id, category in self.categories.items():
                categories_data[cat_id] = {
                    'name': category.name,
                    'description': category.description,
                    'category_type': category.category_type.value,
                    'keywords': category.keywords,
                    'parent_category': category.parent_category,
                    'subcategories': category.subcategories,
                    'rules': category.rules,
                    'confidence_threshold': category.confidence_threshold,
                    'color': category.color,
                    'created_date': category.created_date.isoformat()
                }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(categories_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Categories exported to {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to export categories: {e}")
            return False
    
    def import_categories(self, file_path: Path) -> bool:
        """Import categories from JSON file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                categories_data = json.load(f)
            
            for cat_id, cat_data in categories_data.items():
                category = DocumentCategory(
                    category_id=cat_id,
                    name=cat_data['name'],
                    description=cat_data['description'],
                    category_type=CategoryType(cat_data['category_type']),
                    keywords=cat_data.get('keywords', []),
                    parent_category=cat_data.get('parent_category'),
                    subcategories=cat_data.get('subcategories', []),
                    rules=cat_data.get('rules', []),
                    confidence_threshold=cat_data.get('confidence_threshold', 0.5),
                    color=cat_data.get('color', '#808080'),
                    created_date=datetime.fromisoformat(cat_data['created_date'])
                )
                self.categories[cat_id] = category
            
            logger.info(f"Categories imported from {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to import categories: {e}")
            return False
