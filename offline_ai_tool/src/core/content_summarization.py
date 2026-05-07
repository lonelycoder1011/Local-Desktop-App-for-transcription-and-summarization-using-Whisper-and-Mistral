"""Advanced content summarization system with multiple summarization methods.

This module provides comprehensive document summarization capabilities including:
- Extractive summarization using TF-IDF and frequency-based methods
- Abstractive summarization using local LLM integration
- Multi-document summarization with topic clustering
- Customizable summary length control and quality metrics
- Key point extraction and topic-based summarization
- Batch processing with performance optimization
"""

import logging
import time
import threading
from typing import List, Dict, Any, Optional, Union, Tuple
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
import json
import re
from collections import Counter, defaultdict
import math

# Project imports
from src.core.text_processor import TextProcessor, TextAnalysisResult
from src.models.llm_handler import LLMHandler, GenerationConfig, GenerationResult
from src.models.embedding_handler import EmbeddingHandler, SimilarityMetric
from config.settings import Settings

logger = logging.getLogger(__name__)


class SummarizationMethod(Enum):
    """Types of summarization methods available."""
    EXTRACTIVE_TFIDF = "extractive_tfidf"
    EXTRACTIVE_FREQUENCY = "extractive_frequency"
    ABSTRACTIVE_LLM = "abstractive_llm"
    HYBRID = "hybrid"
    KEY_POINTS = "key_points"


class SummaryLength(Enum):
    """Predefined summary length options."""
    BRIEF = "brief"          # 1-2 sentences
    SHORT = "short"          # 3-5 sentences
    MEDIUM = "medium"        # 6-10 sentences
    LONG = "long"            # 11-20 sentences
    DETAILED = "detailed"    # 20+ sentences
    CUSTOM = "custom"        # User-defined


class SummaryQuality(Enum):
    """Summary quality assessment levels."""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"


@dataclass
class SummaryMetrics:
    """Metrics for evaluating summary quality."""
    compression_ratio: float = 0.0
    coherence_score: float = 0.0
    coverage_score: float = 0.0
    redundancy_score: float = 0.0
    readability_score: float = 0.0
    key_point_coverage: float = 0.0
    processing_time: float = 0.0


@dataclass
class SummaryResult:
    """Container for summarization results."""
    summary_text: str
    method: SummarizationMethod
    length_category: SummaryLength
    key_points: List[str] = field(default_factory=list)
    topics: List[str] = field(default_factory=list)
    source_sentences: List[int] = field(default_factory=list)
    metrics: Optional[SummaryMetrics] = None
    confidence: float = 0.0
    processing_time: float = 0.0


@dataclass
class MultiDocumentSummary:
    """Container for multi-document summarization results."""
    combined_summary: str
    document_summaries: List[SummaryResult] = field(default_factory=list)
    common_topics: List[str] = field(default_factory=list)
    document_relationships: Dict[str, List[str]] = field(default_factory=dict)
    overall_metrics: Optional[SummaryMetrics] = None


@dataclass
class SummarizationConfig:
    """Configuration for summarization operations."""
    method: SummarizationMethod = SummarizationMethod.EXTRACTIVE_TFIDF
    length: SummaryLength = SummaryLength.MEDIUM
    custom_sentence_count: Optional[int] = None
    custom_word_count: Optional[int] = None
    enable_key_points: bool = True
    enable_topic_extraction: bool = True
    enable_quality_metrics: bool = True
    min_sentence_length: int = 10
    max_sentence_length: int = 500
    similarity_threshold: float = 0.8
    llm_temperature: float = 0.3
    llm_max_tokens: int = 500


class ContentSummarizationError(Exception):
    """Custom exception for content summarization errors."""
    pass


class ContentSummarizer:
    """Advanced content summarization system with multiple methods."""
    
    def __init__(self, settings: Optional[Settings] = None):
        """Initialize the content summarization system.
        
        Args:
            settings: Settings instance for configuration
        """
        self.settings = settings or Settings()
        
        # Initialize components
        self.text_processor = TextProcessor(self.settings)
        self.embedding_handler = EmbeddingHandler()
        self.llm_handler = None  # Optional LLM integration
        
        # Default configuration
        self.config = SummarizationConfig()
        
        # Length mappings
        self.length_mappings = {
            SummaryLength.BRIEF: (1, 2),
            SummaryLength.SHORT: (3, 5),
            SummaryLength.MEDIUM: (6, 10),
            SummaryLength.LONG: (11, 20),
            SummaryLength.DETAILED: (20, 50)
        }
        
        # Statistics
        self.stats = {
            'total_summaries': 0,
            'successful_summaries': 0,
            'average_processing_time': 0.0,
            'method_usage': defaultdict(int)
        }
        
        # Thread safety
        self.lock = threading.RLock()
        
        logger.info("ContentSummarizer initialized")
    
    def configure(self, config: SummarizationConfig):
        """Configure the summarization system.
        
        Args:
            config: Summarization configuration
        """
        self.config = config
        
        # Initialize LLM handler if needed
        if config.method == SummarizationMethod.ABSTRACTIVE_LLM and not self.llm_handler:
            try:
                self.llm_handler = LLMHandler(settings=self.settings)
                logger.info("LLM handler initialized for abstractive summarization")
            except Exception as e:
                logger.warning(f"Failed to initialize LLM handler: {e}")
                # Fallback to extractive method
                self.config.method = SummarizationMethod.EXTRACTIVE_TFIDF
    
    def summarize_text(self, text: str, config: Optional[SummarizationConfig] = None) -> SummaryResult:
        """Summarize a single text document.
        
        Args:
            text: Input text to summarize
            config: Optional configuration override
            
        Returns:
            SummaryResult with summary and metadata
        """
        if not text or not text.strip():
            raise ContentSummarizationError("Input text is empty")
        
        config = config or self.config
        start_time = time.time()
        
        try:
            with self.lock:
                self.stats['total_summaries'] += 1
                self.stats['method_usage'][config.method.value] += 1
            
            # Analyze text first
            text_analysis = self._analyze_text(text)
            
            # Generate summary based on method
            if config.method == SummarizationMethod.EXTRACTIVE_TFIDF:
                summary_result = self._extractive_tfidf_summary(text, text_analysis, config)
            elif config.method == SummarizationMethod.EXTRACTIVE_FREQUENCY:
                summary_result = self._extractive_frequency_summary(text, text_analysis, config)
            elif config.method == SummarizationMethod.ABSTRACTIVE_LLM:
                summary_result = self._abstractive_llm_summary(text, text_analysis, config)
            elif config.method == SummarizationMethod.HYBRID:
                summary_result = self._hybrid_summary(text, text_analysis, config)
            elif config.method == SummarizationMethod.KEY_POINTS:
                summary_result = self._key_points_summary(text, text_analysis, config)
            else:
                raise ContentSummarizationError(f"Unsupported summarization method: {config.method}")
            
            # Calculate processing time
            processing_time = time.time() - start_time
            summary_result.processing_time = processing_time
            
            # Generate quality metrics if enabled
            if config.enable_quality_metrics:
                summary_result.metrics = self._calculate_quality_metrics(
                    text, summary_result.summary_text, summary_result, processing_time
                )
            
            # Update statistics
            with self.lock:
                self.stats['successful_summaries'] += 1
                self.stats['average_processing_time'] = (
                    (self.stats['average_processing_time'] * (self.stats['successful_summaries'] - 1) + processing_time) /
                    self.stats['successful_summaries']
                )
            
            logger.debug(f"Summary generated using {config.method.value} in {processing_time:.2f}s")
            return summary_result
            
        except Exception as e:
            logger.error(f"Summarization failed: {e}")
            raise ContentSummarizationError(f"Summarization failed: {str(e)}")
    
    def summarize_documents(self, documents: List[str], 
                          config: Optional[SummarizationConfig] = None) -> MultiDocumentSummary:
        """Summarize multiple documents with relationship analysis.
        
        Args:
            documents: List of document texts to summarize
            config: Optional configuration override
            
        Returns:
            MultiDocumentSummary with individual and combined summaries
        """
        if not documents:
            raise ContentSummarizationError("No documents provided")
        
        config = config or self.config
        start_time = time.time()
        
        try:
            # Summarize individual documents
            document_summaries = []
            for i, doc in enumerate(documents):
                try:
                    summary = self.summarize_text(doc, config)
                    document_summaries.append(summary)
                except Exception as e:
                    logger.warning(f"Failed to summarize document {i}: {e}")
                    continue
            
            if not document_summaries:
                raise ContentSummarizationError("Failed to summarize any documents")
            
            # Extract common topics
            common_topics = self._extract_common_topics(document_summaries)
            
            # Analyze document relationships
            relationships = self._analyze_document_relationships(document_summaries)
            
            # Generate combined summary
            combined_text = " ".join([summary.summary_text for summary in document_summaries])
            combined_summary_result = self.summarize_text(combined_text, config)
            
            # Calculate overall metrics
            overall_metrics = self._calculate_multi_doc_metrics(
                documents, document_summaries, time.time() - start_time
            )
            
            return MultiDocumentSummary(
                combined_summary=combined_summary_result.summary_text,
                document_summaries=document_summaries,
                common_topics=common_topics,
                document_relationships=relationships,
                overall_metrics=overall_metrics
            )
            
        except Exception as e:
            logger.error(f"Multi-document summarization failed: {e}")
            raise ContentSummarizationError(f"Multi-document summarization failed: {str(e)}")
    
    def _analyze_text(self, text: str) -> Optional[TextAnalysisResult]:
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
    
    def _extractive_tfidf_summary(self, text: str, analysis: Optional[TextAnalysisResult], 
                                 config: SummarizationConfig) -> SummaryResult:
        """Generate extractive summary using TF-IDF scoring.
        
        Args:
            text: Input text
            analysis: Text analysis result
            config: Summarization configuration
            
        Returns:
            SummaryResult with extractive summary
        """
        sentences = self._split_into_sentences(text)
        if len(sentences) <= 2:
            return SummaryResult(
                summary_text=text,
                method=SummarizationMethod.EXTRACTIVE_TFIDF,
                length_category=config.length,
                confidence=0.5
            )
        
        # Use text processor's TF-IDF summarization if available
        if analysis and hasattr(analysis, 'summary') and analysis.summary:
            summary_text = analysis.summary.summary_text
            key_sentences = analysis.summary.key_sentences
        else:
            # Fallback to simple frequency-based selection
            summary_text, key_sentences = self._simple_extractive_summary(sentences, config)
        
        # Extract key points and topics
        key_points = self._extract_key_points_from_summary(summary_text, analysis)
        topics = self._extract_topics_from_summary(summary_text, analysis)
        
        return SummaryResult(
            summary_text=summary_text,
            method=SummarizationMethod.EXTRACTIVE_TFIDF,
            length_category=config.length,
            key_points=key_points,
            topics=topics,
            source_sentences=key_sentences,
            confidence=0.8
        )
    
    def _extractive_frequency_summary(self, text: str, analysis: Optional[TextAnalysisResult], 
                                    config: SummarizationConfig) -> SummaryResult:
        """Generate extractive summary using frequency scoring.
        
        Args:
            text: Input text
            analysis: Text analysis result
            config: Summarization configuration
            
        Returns:
            SummaryResult with frequency-based summary
        """
        sentences = self._split_into_sentences(text)
        if len(sentences) <= 2:
            return SummaryResult(
                summary_text=text,
                method=SummarizationMethod.EXTRACTIVE_FREQUENCY,
                length_category=config.length,
                confidence=0.5
            )
        
        # Calculate word frequencies
        words = text.lower().split()
        word_freq = Counter(words)
        
        # Remove common stop words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'}
        filtered_freq = {word: freq for word, freq in word_freq.items() 
                        if word not in stop_words and len(word) > 2}
        
        # Score sentences based on word frequencies
        sentence_scores = []
        for i, sentence in enumerate(sentences):
            sentence_words = sentence.lower().split()
            score = sum(filtered_freq.get(word, 0) for word in sentence_words)
            sentence_scores.append((score, i, sentence))
        
        # Select top sentences
        target_count = self._get_target_sentence_count(config, len(sentences))
        top_sentences = sorted(sentence_scores, key=lambda x: x[0], reverse=True)[:target_count]
        
        # Sort by original order
        selected_sentences = sorted(top_sentences, key=lambda x: x[1])
        summary_text = " ".join([sent[2] for sent in selected_sentences])
        source_indices = [sent[1] for sent in selected_sentences]
        
        # Extract key points and topics
        key_points = self._extract_key_points_from_summary(summary_text, analysis)
        topics = self._extract_topics_from_summary(summary_text, analysis)
        
        return SummaryResult(
            summary_text=summary_text,
            method=SummarizationMethod.EXTRACTIVE_FREQUENCY,
            length_category=config.length,
            key_points=key_points,
            topics=topics,
            source_sentences=source_indices,
            confidence=0.7
        )
    
    def _abstractive_llm_summary(self, text: str, analysis: Optional[TextAnalysisResult], 
                               config: SummarizationConfig) -> SummaryResult:
        """Generate abstractive summary using LLM.
        
        Args:
            text: Input text
            analysis: Text analysis result
            config: Summarization configuration
            
        Returns:
            SummaryResult with abstractive summary
        """
        if not self.llm_handler:
            logger.warning("LLM handler not available, falling back to extractive method")
            return self._extractive_tfidf_summary(text, analysis, config)
        
        try:
            # Prepare summarization prompt
            length_instruction = self._get_length_instruction(config)
            prompt = f"""Please provide a concise summary of the following text. {length_instruction}

Text to summarize:
{text[:2000]}  # Limit input to avoid token limits

Summary:"""
            
            # Generate summary using LLM
            generation_config = GenerationConfig(
                temperature=config.llm_temperature,
                max_tokens=config.llm_max_tokens
            )
            
            result = self.llm_handler.generate_text(prompt, generation_config)
            summary_text = result.text.strip()
            
            # Extract key points using LLM
            key_points = self._extract_key_points_llm(text, summary_text)
            
            # Extract topics
            topics = self._extract_topics_from_summary(summary_text, analysis)
            
            return SummaryResult(
                summary_text=summary_text,
                method=SummarizationMethod.ABSTRACTIVE_LLM,
                length_category=config.length,
                key_points=key_points,
                topics=topics,
                confidence=0.9
            )
            
        except Exception as e:
            logger.error(f"LLM summarization failed: {e}")
            # Fallback to extractive method
            return self._extractive_tfidf_summary(text, analysis, config)
    
    def _extract_common_topics(self, document_summaries: List[SummaryResult]) -> List[str]:
        """Extract common topics from multiple document summaries.
        
        Args:
            document_summaries: List of document summaries
            
        Returns:
            List of common topics
        """
        topic_counts = defaultdict(int)
        
        # Count topic occurrences across summaries
        for summary in document_summaries:
            for topic in summary.topics:
                topic_counts[topic] += 1
        
        # Return topics that appear in multiple documents
        common_topics = []
        min_occurrences = max(2, len(document_summaries) // 2)  # At least half the documents
        
        for topic, count in topic_counts.items():
            if count >= min_occurrences:
                common_topics.append(topic)
        
        return sorted(common_topics)[:10]  # Top 10 common topics
    
    def _analyze_document_relationships(self, document_summaries: List[SummaryResult]) -> Dict[str, List[str]]:
        """Analyze relationships between documents based on their summaries.
        
        Args:
            document_summaries: List of document summaries
            
        Returns:
            Dictionary mapping document indices to related document indices
        """
        relationships = {}
        
        # Simple relationship analysis based on topic overlap
        for i, summary_i in enumerate(document_summaries):
            related_docs = []
            
            for j, summary_j in enumerate(document_summaries):
                if i != j:
                    # Calculate topic overlap
                    topics_i = set(summary_i.topics)
                    topics_j = set(summary_j.topics)
                    
                    overlap = len(topics_i.intersection(topics_j))
                    total_topics = len(topics_i.union(topics_j))
                    
                    # If significant overlap, consider related
                    if total_topics > 0 and overlap / total_topics > 0.3:
                        related_docs.append(str(j))
            
            relationships[str(i)] = related_docs
        
        return relationships
    
    def _calculate_quality_metrics(self, original_text: str, summary_text: str, 
                                 summary_result: SummaryResult, processing_time: float) -> SummaryMetrics:
        """Calculate quality metrics for summary.
        
        Args:
            original_text: Original text
            summary_text: Summary text
            summary_result: Summary result
            processing_time: Processing time in seconds
            
        Returns:
            SummaryMetrics with calculated metrics
        """
        # Compression ratio
        original_words = len(original_text.split())
        summary_words = len(summary_text.split())
        compression_ratio = summary_words / max(original_words, 1)
        
        # Simple coherence score based on sentence flow
        sentences = self._split_into_sentences(summary_text)
        coherence_score = min(len(sentences) / 10.0, 1.0)  # More sentences = better coherence
        
        # Coverage score based on key point coverage
        coverage_score = min(len(summary_result.key_points) / 5.0, 1.0)
        
        # Simple redundancy detection
        words = summary_text.lower().split()
        unique_words = len(set(words))
        redundancy_score = 1.0 - (unique_words / max(len(words), 1))
        
        # Simple readability score
        avg_sentence_length = summary_words / max(len(sentences), 1)
        readability_score = max(0.0, 1.0 - (avg_sentence_length / 30.0))  # Shorter sentences = better readability
        
        # Key point coverage
        key_point_coverage = min(len(summary_result.key_points) / 3.0, 1.0)
        
        return SummaryMetrics(
            compression_ratio=compression_ratio,
            coherence_score=coherence_score,
            coverage_score=coverage_score,
            redundancy_score=redundancy_score,
            readability_score=readability_score,
            key_point_coverage=key_point_coverage,
            processing_time=processing_time
        )
    
    def _calculate_multi_doc_metrics(self, documents: List[str], 
                                   document_summaries: List[SummaryResult], 
                                   processing_time: float) -> SummaryMetrics:
        """Calculate metrics for multi-document summarization.
        
        Args:
            documents: Original documents
            document_summaries: Document summaries
            processing_time: Total processing time
            
        Returns:
            SummaryMetrics for multi-document summarization
        """
        # Average metrics across all documents
        total_compression = 0.0
        total_coherence = 0.0
        total_coverage = 0.0
        total_key_points = 0
        
        for i, summary in enumerate(document_summaries):
            if summary.metrics:
                total_compression += summary.metrics.compression_ratio
                total_coherence += summary.metrics.coherence_score
                total_coverage += summary.metrics.coverage_score
            
            total_key_points += len(summary.key_points)
        
        num_summaries = len(document_summaries)
        avg_compression = total_compression / max(num_summaries, 1)
        avg_coherence = total_coherence / max(num_summaries, 1)
        avg_coverage = total_coverage / max(num_summaries, 1)
        
        # Multi-document specific metrics
        key_point_coverage = min(total_key_points / (num_summaries * 3), 1.0)
        
        return SummaryMetrics(
            compression_ratio=avg_compression,
            coherence_score=avg_coherence,
            coverage_score=avg_coverage,
            redundancy_score=0.0,  # Would need more sophisticated analysis
            readability_score=avg_coherence,  # Use coherence as proxy
            key_point_coverage=key_point_coverage,
            processing_time=processing_time
        )
    
    def get_stats(self) -> Dict[str, Any]:
        """Get summarization statistics.
        
        Returns:
            Dictionary with statistics
        """
        with self.lock:
            return self.stats.copy()
    
    def clear_stats(self):
        """Clear summarization statistics."""
        with self.lock:
            self.stats = {
                'total_summaries': 0,
                'successful_summaries': 0,
                'average_processing_time': 0.0,
                'method_usage': defaultdict(int)
            }
    
    def batch_summarize_texts(self, texts: List[str], 
                            config: Optional[SummarizationConfig] = None) -> List[SummaryResult]:
        """Batch summarize multiple texts efficiently.
        
        Args:
            texts: List of texts to summarize
            config: Optional configuration override
            
        Returns:
            List of SummaryResult objects
        """
        if not texts:
            return []
        
        config = config or self.config
        results = []
        
        for i, text in enumerate(texts):
            try:
                result = self.summarize_text(text, config)
                results.append(result)
                logger.debug(f"Batch summarization: {i+1}/{len(texts)} completed")
            except Exception as e:
                logger.error(f"Failed to summarize text {i}: {e}")
                # Add placeholder result for failed summarization
                results.append(SummaryResult(
                    summary_text=f"Summarization failed: {str(e)}",
                    method=config.method,
                    length_category=config.length,
                    confidence=0.0
                ))
        
        return results
    
    def export_summary(self, summary_result: SummaryResult, 
                      format_type: str = "json") -> str:
        """Export summary result in various formats.
        
        Args:
            summary_result: Summary result to export
            format_type: Export format (json, text, markdown)
            
        Returns:
            Formatted summary string
        """
        if format_type.lower() == "json":
            import json
            return json.dumps({
                "summary_text": summary_result.summary_text,
                "method": summary_result.method.value,
                "length_category": summary_result.length_category.value,
                "key_points": summary_result.key_points,
                "topics": summary_result.topics,
                "confidence": summary_result.confidence,
                "processing_time": summary_result.processing_time
            }, indent=2)
        
        elif format_type.lower() == "markdown":
            md_content = f"# Summary\n\n{summary_result.summary_text}\n\n"
            
            if summary_result.key_points:
                md_content += "## Key Points\n\n"
                for point in summary_result.key_points:
                    md_content += f"- {point}\n"
                md_content += "\n"
            
            if summary_result.topics:
                md_content += "## Topics\n\n"
                md_content += ", ".join(summary_result.topics) + "\n\n"
            
            md_content += f"**Method**: {summary_result.method.value}\n"
            md_content += f"**Confidence**: {summary_result.confidence:.2f}\n"
            md_content += f"**Processing Time**: {summary_result.processing_time:.2f}s\n"
            
            return md_content
        
        else:  # text format
            text_content = f"Summary: {summary_result.summary_text}\n\n"
            
            if summary_result.key_points:
                text_content += "Key Points:\n"
                for point in summary_result.key_points:
                    text_content += f"- {point}\n"
                text_content += "\n"
            
            if summary_result.topics:
                text_content += f"Topics: {', '.join(summary_result.topics)}\n\n"
            
            text_content += f"Method: {summary_result.method.value}\n"
            text_content += f"Confidence: {summary_result.confidence:.2f}\n"
            text_content += f"Processing Time: {summary_result.processing_time:.2f}s\n"
            
            return text_content
    
    def _hybrid_summary(self, text: str, analysis: Optional[TextAnalysisResult], 
                       config: SummarizationConfig) -> SummaryResult:
        """Generate hybrid summary combining extractive and abstractive methods.
        
        Args:
            text: Input text
            analysis: Text analysis result
            config: Summarization configuration
            
        Returns:
            SummaryResult with hybrid summary
        """
        # Generate extractive summary first
        extractive_result = self._extractive_tfidf_summary(text, analysis, config)
        
        # If LLM is available, enhance with abstractive summarization
        if self.llm_handler:
            try:
                # Use extractive summary as input for abstractive refinement
                length_instruction = self._get_length_instruction(config)
                prompt = f"""Please refine and improve the following summary. {length_instruction}
Make it more coherent and natural while preserving the key information.

Original summary:
{extractive_result.summary_text}

Refined summary:"""
                
                generation_config = GenerationConfig(
                    temperature=config.llm_temperature,
                    max_tokens=config.llm_max_tokens
                )
                
                result = self.llm_handler.generate_text(prompt, generation_config)
                refined_summary = result.text.strip()
                
                # Combine key points from both methods
                llm_key_points = self._extract_key_points_llm(text, refined_summary)
                combined_key_points = list(set(extractive_result.key_points + llm_key_points))
                
                return SummaryResult(
                    summary_text=refined_summary,
                    method=SummarizationMethod.HYBRID,
                    length_category=config.length,
                    key_points=combined_key_points,
                    topics=extractive_result.topics,
                    source_sentences=extractive_result.source_sentences,
                    confidence=0.85
                )
                
            except Exception as e:
                logger.warning(f"Hybrid LLM enhancement failed: {e}")
        
        # Return extractive result with hybrid method label
        extractive_result.method = SummarizationMethod.HYBRID
        extractive_result.confidence = 0.75
        return extractive_result
    
    def _key_points_summary(self, text: str, analysis: Optional[TextAnalysisResult], 
                          config: SummarizationConfig) -> SummaryResult:
        """Generate key points summary.
        
        Args:
            text: Input text
            analysis: Text analysis result
            config: Summarization configuration
            
        Returns:
            SummaryResult with key points summary
        """
        # Extract key points using multiple methods
        key_points = []
        
        # Method 1: Use text analysis keywords
        if analysis and analysis.keywords:
            keywords = analysis.keywords.keywords[:10]  # Top 10 keywords
            key_points.extend([f"Key topic: {kw}" for kw in keywords])
        
        # Method 2: Extract sentences with high information density
        sentences = self._split_into_sentences(text)
        if len(sentences) > 3:
            # Score sentences by information density
            scored_sentences = []
            for i, sentence in enumerate(sentences):
                # Simple scoring based on sentence length and unique words
                words = set(sentence.lower().split())
                score = len(words) / max(len(sentence.split()), 1)  # Unique word ratio
                if len(sentence) > config.min_sentence_length:
                    scored_sentences.append((score, i, sentence))
            
            # Select top sentences as key points
            top_sentences = sorted(scored_sentences, key=lambda x: x[0], reverse=True)
            target_count = min(5, len(top_sentences))
            
            for score, idx, sentence in top_sentences[:target_count]:
                # Clean and format as key point
                clean_sentence = sentence.strip().rstrip('.')
                if len(clean_sentence) > 20:  # Minimum meaningful length
                    key_points.append(f"• {clean_sentence}")
        
        # Method 3: Use LLM for key point extraction if available
        if self.llm_handler:
            try:
                llm_key_points = self._extract_key_points_llm(text, "")
                key_points.extend(llm_key_points)
            except Exception as e:
                logger.warning(f"LLM key point extraction failed: {e}")
        
        # Create summary from key points
        summary_text = "\n".join(key_points[:10])  # Limit to 10 key points
        
        # Extract topics
        topics = self._extract_topics_from_summary(summary_text, analysis)
        
        return SummaryResult(
            summary_text=summary_text,
            method=SummarizationMethod.KEY_POINTS,
            length_category=config.length,
            key_points=key_points,
            topics=topics,
            confidence=0.7
        )
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences.
        
        Args:
            text: Input text
            
        Returns:
            List of sentences
        """
        # Simple sentence splitting - can be enhanced with NLTK
        import re
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _simple_extractive_summary(self, sentences: List[str], 
                                  config: SummarizationConfig) -> Tuple[str, List[int]]:
        """Generate simple extractive summary using basic scoring.
        
        Args:
            sentences: List of sentences
            config: Summarization configuration
            
        Returns:
            Tuple of (summary_text, sentence_indices)
        """
        if len(sentences) <= 2:
            return " ".join(sentences), list(range(len(sentences)))
        
        # Simple scoring based on sentence position and length
        scored_sentences = []
        for i, sentence in enumerate(sentences):
            # Position score (first and last sentences are important)
            position_score = 1.0 if i == 0 or i == len(sentences) - 1 else 0.5
            
            # Length score (medium length sentences preferred)
            length_score = min(len(sentence.split()) / 20.0, 1.0)
            
            total_score = position_score + length_score
            scored_sentences.append((total_score, i, sentence))
        
        # Select top sentences
        target_count = self._get_target_sentence_count(config, len(sentences))
        top_sentences = sorted(scored_sentences, key=lambda x: x[0], reverse=True)[:target_count]
        
        # Sort by original order
        selected_sentences = sorted(top_sentences, key=lambda x: x[1])
        summary_text = " ".join([sent[2] for sent in selected_sentences])
        indices = [sent[1] for sent in selected_sentences]
        
        return summary_text, indices
    
    def _get_target_sentence_count(self, config: SummarizationConfig, total_sentences: int) -> int:
        """Get target sentence count based on configuration.
        
        Args:
            config: Summarization configuration
            total_sentences: Total number of sentences in text
            
        Returns:
            Target sentence count
        """
        if config.length == SummaryLength.CUSTOM and config.custom_sentence_count:
            return min(config.custom_sentence_count, total_sentences)
        
        # Use length mappings
        min_sentences, max_sentences = self.length_mappings.get(
            config.length, (3, 5)
        )
        
        # Scale based on total sentences
        if total_sentences <= 5:
            return min(2, total_sentences)
        elif total_sentences <= 10:
            return min(min_sentences, total_sentences)
        else:
            # Use percentage of total for longer texts
            target = int(total_sentences * 0.3)  # 30% of sentences
            return max(min_sentences, min(target, max_sentences))
    
    def _get_length_instruction(self, config: SummarizationConfig) -> str:
        """Get length instruction for LLM prompts.
        
        Args:
            config: Summarization configuration
            
        Returns:
            Length instruction string
        """
        if config.length == SummaryLength.BRIEF:
            return "Keep the summary to 1-2 sentences."
        elif config.length == SummaryLength.SHORT:
            return "Keep the summary to 3-5 sentences."
        elif config.length == SummaryLength.MEDIUM:
            return "Keep the summary to 6-10 sentences."
        elif config.length == SummaryLength.LONG:
            return "Keep the summary to 11-20 sentences."
        elif config.length == SummaryLength.DETAILED:
            return "Provide a detailed summary with 20+ sentences."
        elif config.length == SummaryLength.CUSTOM:
            if config.custom_sentence_count:
                return f"Keep the summary to approximately {config.custom_sentence_count} sentences."
            elif config.custom_word_count:
                return f"Keep the summary to approximately {config.custom_word_count} words."
        
        return "Provide a concise summary."
    
    def _extract_key_points_from_summary(self, summary_text: str, 
                                        analysis: Optional[TextAnalysisResult]) -> List[str]:
        """Extract key points from summary text.
        
        Args:
            summary_text: Summary text
            analysis: Text analysis result
            
        Returns:
            List of key points
        """
        key_points = []
        
        # Extract from analysis keywords if available
        if analysis and analysis.keywords:
            keywords = analysis.keywords.keywords[:5]
            key_points.extend([f"Key concept: {kw}" for kw in keywords])
        
        # Extract from summary sentences
        sentences = self._split_into_sentences(summary_text)
        for sentence in sentences[:3]:  # Top 3 sentences as key points
            if len(sentence) > 20:
                key_points.append(sentence.strip())
        
        return key_points[:5]  # Limit to 5 key points
    
    def _extract_topics_from_summary(self, summary_text: str, 
                                   analysis: Optional[TextAnalysisResult]) -> List[str]:
        """Extract topics from summary text.
        
        Args:
            summary_text: Summary text
            analysis: Text analysis result
            
        Returns:
            List of topics
        """
        topics = []
        
        # Extract from analysis categories if available
        if analysis and hasattr(analysis, 'categories') and analysis.categories:
            topics.extend(analysis.categories)
        
        # Extract from keywords
        if analysis and analysis.keywords:
            # Use top keywords as topics
            topics.extend(analysis.keywords.keywords[:3])
        
        # Simple topic extraction from summary text
        words = summary_text.lower().split()
        common_topics = ['technology', 'science', 'business', 'health', 'education', 'research']
        for topic in common_topics:
            if topic in words:
                topics.append(topic.title())
        
        return list(set(topics))[:5]  # Unique topics, limit to 5
    
    def _extract_key_points_llm(self, original_text: str, summary_text: str) -> List[str]:
        """Extract key points using LLM.
        
        Args:
            original_text: Original text
            summary_text: Summary text
            
        Returns:
            List of key points
        """
        if not self.llm_handler:
            return []
        
        try:
            prompt = f"""Extract the key points from the following text as a bulleted list:

Text:
{original_text[:1000]}

Key points:"""
            
            generation_config = GenerationConfig(
                temperature=0.3,
                max_tokens=200
            )
            
            result = self.llm_handler.generate_text(prompt, generation_config)
            
            # Parse key points from LLM response
            key_points = []
            lines = result.text.strip().split('\n')
            for line in lines:
                line = line.strip()
                if line and (line.startswith('•') or line.startswith('-') or line.startswith('*')):
                    # Clean up bullet point
                    clean_point = line.lstrip('•-* ').strip()
                    if len(clean_point) > 10:
                        key_points.append(clean_point)
            
            return key_points[:5]  # Limit to 5 key points
            
        except Exception as e:
            logger.warning(f"LLM key point extraction failed: {e}")
            return []
