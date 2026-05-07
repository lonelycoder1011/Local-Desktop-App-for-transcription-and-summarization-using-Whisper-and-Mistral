"""Comprehensive text processing and analysis system.

This module provides advanced text processing capabilities including:
- Text cleaning and preprocessing with multiple strategies
- Keyword extraction using TF-IDF and statistical methods
- Text summarization using extractive and frequency-based approaches
- Content categorization with rule-based and statistical methods
- Language detection using character frequency analysis
- Named entity recognition with pattern matching
- Text statistics and quality assessment
- Sentence segmentation and linguistic analysis
"""

import logging
import re
import string
import math
from collections import Counter, defaultdict
from typing import Optional, Dict, Any, List, Tuple, Set
from dataclasses import dataclass, field
from enum import Enum
import unicodedata

# Third-party imports with fallbacks
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    logging.warning("scikit-learn not available. Some features will be limited.")

try:
    import nltk
    from nltk.corpus import stopwords
    from nltk.tokenize import sent_tokenize, word_tokenize
    from nltk.stem import PorterStemmer
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False
    logging.warning("NLTK not available. Using fallback implementations.")

# Project imports
from config.settings import Settings

logger = logging.getLogger(__name__)


class TextQuality(Enum):
    """Text quality assessment levels."""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"


class ContentCategory(Enum):
    """Predefined content categories."""
    TECHNICAL = "technical"
    BUSINESS = "business"
    ACADEMIC = "academic"
    NEWS = "news"
    LEGAL = "legal"
    MEDICAL = "medical"
    CREATIVE = "creative"
    PERSONAL = "personal"
    OTHER = "other"


@dataclass
class TextStatistics:
    """Container for text statistics."""
    character_count: int = 0
    word_count: int = 0
    sentence_count: int = 0
    paragraph_count: int = 0
    avg_words_per_sentence: float = 0.0
    avg_chars_per_word: float = 0.0
    readability_score: float = 0.0
    complexity_score: float = 0.0
    unique_words: int = 0
    vocabulary_richness: float = 0.0


@dataclass
class LanguageDetectionResult:
    """Container for language detection results."""
    language: str = "unknown"
    confidence: float = 0.0
    detected_languages: List[Tuple[str, float]] = field(default_factory=list)


@dataclass
class KeywordExtractionResult:
    """Container for keyword extraction results."""
    keywords: List[str] = field(default_factory=list)
    keyword_scores: Dict[str, float] = field(default_factory=dict)
    method_used: str = ""
    confidence: float = 0.0


@dataclass
class SummarizationResult:
    """Container for text summarization results."""
    summary: str = ""
    key_sentences: List[str] = field(default_factory=list)
    compression_ratio: float = 0.0
    method_used: str = ""


@dataclass
class NamedEntity:
    """Container for named entity information."""
    text: str
    entity_type: str
    start_pos: int
    end_pos: int
    confidence: float = 0.0


@dataclass
class TextAnalysisResult:
    """Comprehensive text analysis result."""
    statistics: TextStatistics = field(default_factory=TextStatistics)
    language: LanguageDetectionResult = field(default_factory=LanguageDetectionResult)
    keywords: KeywordExtractionResult = field(default_factory=KeywordExtractionResult)
    summary: SummarizationResult = field(default_factory=SummarizationResult)
    categories: List[str] = field(default_factory=list)
    named_entities: List[NamedEntity] = field(default_factory=list)
    quality: TextQuality = TextQuality.FAIR
    cleaned_text: str = ""


class TextProcessorError(Exception):
    """Custom exception for text processing errors."""
    pass


class TextProcessor:
    """Comprehensive text processing class for advanced text analysis."""
    
    # Language detection patterns (simplified character frequency approach)
    LANGUAGE_PATTERNS = {
        'en': {
            'common_words': {'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'},
            'char_freq': {'e': 0.127, 't': 0.091, 'a': 0.082, 'o': 0.075, 'i': 0.070, 'n': 0.067}
        },
        'es': {
            'common_words': {'el', 'la', 'de', 'que', 'y', 'a', 'en', 'un', 'es', 'se', 'no', 'te'},
            'char_freq': {'e': 0.137, 'a': 0.125, 'o': 0.086, 's': 0.080, 'n': 0.071, 'r': 0.069}
        },
        'fr': {
            'common_words': {'le', 'de', 'et', 'à', 'un', 'il', 'être', 'et', 'en', 'avoir', 'que', 'pour'},
            'char_freq': {'e': 0.147, 's': 0.081, 'a': 0.076, 'i': 0.075, 't': 0.074, 'n': 0.071}
        }
    }
    
    # Content category keywords
    CATEGORY_KEYWORDS = {
        ContentCategory.TECHNICAL: {
            'algorithm', 'software', 'programming', 'code', 'system', 'technology', 'computer',
            'data', 'network', 'server', 'database', 'api', 'framework', 'development'
        },
        ContentCategory.BUSINESS: {
            'company', 'business', 'market', 'sales', 'revenue', 'profit', 'customer', 'strategy',
            'management', 'finance', 'investment', 'corporate', 'industry', 'commercial'
        },
        ContentCategory.ACADEMIC: {
            'research', 'study', 'analysis', 'theory', 'hypothesis', 'methodology', 'conclusion',
            'abstract', 'literature', 'academic', 'university', 'journal', 'publication'
        },
        ContentCategory.MEDICAL: {
            'patient', 'treatment', 'diagnosis', 'medical', 'health', 'disease', 'symptom',
            'therapy', 'clinical', 'hospital', 'doctor', 'medicine', 'pharmaceutical'
        },
        ContentCategory.LEGAL: {
            'law', 'legal', 'court', 'judge', 'attorney', 'contract', 'agreement', 'regulation',
            'statute', 'litigation', 'jurisdiction', 'plaintiff', 'defendant', 'evidence'
        }
    }
    
    def __init__(self, settings: Optional[Settings] = None):
        """Initialize the text processor.
        
        Args:
            settings: Settings instance for configuration
        """
        self.settings = settings or Settings()
        
        # Initialize components
        self._initialize_nltk_components()
        self._initialize_stopwords()
        self._initialize_stemmer()
        
        # Caching for performance
        self._stopwords_cache = {}
        self._stemmer_cache = {}
        
        logger.info("TextProcessor initialized")
    
    def _initialize_nltk_components(self):
        """Initialize NLTK components if available."""
        if NLTK_AVAILABLE:
            try:
                # Check if NLTK data already exists before attempting download
                try:
                    # Test if punkt tokenizer is available
                    nltk.data.find('tokenizers/punkt')
                    nltk.data.find('corpora/stopwords')
                    logger.info("NLTK components already available")
                except LookupError:
                    # Only attempt download if data is missing
                    try:
                        nltk.download('punkt', quiet=True)
                        nltk.download('stopwords', quiet=True)
                        logger.info("NLTK components downloaded successfully")
                    except Exception as download_error:
                        logger.warning(f"NLTK download failed (offline mode): {download_error}")
                        logger.info("Using fallback text processing methods")
                    # Continue without downloading - use fallback methods
            except Exception as e:
                logger.warning(f"Error initializing NLTK: {e}")
    
    def _initialize_stopwords(self):
        """Initialize stopwords for different languages."""
        self.stopwords = {
            'en': {'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'a', 'an'},
            'es': {'el', 'la', 'de', 'que', 'y', 'a', 'en', 'un', 'es', 'se', 'no', 'te', 'lo', 'le'},
            'fr': {'le', 'de', 'et', 'à', 'un', 'il', 'être', 'en', 'avoir', 'que', 'pour', 'dans', 'ce'}
        }
        
        # Add NLTK stopwords if available
        if NLTK_AVAILABLE:
            try:
                from nltk.corpus import stopwords
                for lang in ['english', 'spanish', 'french']:
                    lang_code = lang[:2]
                    try:
                        nltk_stopwords = set(stopwords.words(lang))
                        self.stopwords[lang_code].update(nltk_stopwords)
                    except Exception as lang_error:
                        logger.info(f"NLTK stopwords for {lang} not available (offline mode?): {lang_error}")
                        # Continue with basic stopwords
            except Exception as e:
                logger.warning(f"Error loading NLTK stopwords: {e}")
    
    def _initialize_stemmer(self):
        """Initialize stemmer for word normalization."""
        if NLTK_AVAILABLE:
            self.stemmer = PorterStemmer()
        else:
            self.stemmer = None
    
    def analyze_text(self, text: str, include_summary: bool = True, 
                    include_keywords: bool = True) -> TextAnalysisResult:
        """Perform comprehensive text analysis.
        
        Args:
            text: Text content to analyze
            include_summary: Whether to generate summary
            include_keywords: Whether to extract keywords
            
        Returns:
            Comprehensive analysis result
        """
        try:
            result = TextAnalysisResult()
            
            # Clean text
            result.cleaned_text = self.clean_text(text)
            
            # Calculate statistics
            result.statistics = self.calculate_text_statistics(result.cleaned_text)
            
            # Detect language
            result.language = self.detect_language(result.cleaned_text)
            
            # Extract keywords if requested
            if include_keywords:
                result.keywords = self.extract_keywords_advanced(result.cleaned_text)
            
            # Generate summary if requested
            if include_summary:
                result.summary = self.summarize_text_advanced(result.cleaned_text)
            
            # Categorize content
            result.categories = self.categorize_content(result.cleaned_text)
            
            # Extract named entities
            result.named_entities = self.extract_named_entities(result.cleaned_text)
            
            # Assess quality
            result.quality = self.assess_text_quality(result.cleaned_text, result.statistics)
            
            return result
            
        except Exception as e:
            raise TextProcessorError(f"Error analyzing text: {e}")
    
    def clean_text(self, text: str, aggressive: bool = False) -> str:
        """Clean and preprocess text content.
        
        Args:
            text: Raw text content
            aggressive: Whether to apply aggressive cleaning
            
        Returns:
            Cleaned text content
        """
        if not text:
            return ""
        
        try:
            # Basic cleaning
            cleaned = text.strip()
            
            # Normalize Unicode characters
            cleaned = unicodedata.normalize('NFKD', cleaned)
            
            # Remove or replace special characters
            if aggressive:
                # Remove all non-alphanumeric characters except spaces and basic punctuation
                cleaned = re.sub(r'[^\w\s\.\,\!\?\;\:\-\(\)]', ' ', cleaned)
            else:
                # Replace problematic characters
                cleaned = re.sub(r'[^\x00-\x7F]+', ' ', cleaned)  # Remove non-ASCII
            
            # Fix spacing issues
            cleaned = re.sub(r'\s+', ' ', cleaned)  # Multiple spaces to single
            cleaned = re.sub(r'\n\s*\n', '\n\n', cleaned)  # Multiple newlines to double
            
            # Remove excessive punctuation
            cleaned = re.sub(r'[\.]{3,}', '...', cleaned)
            cleaned = re.sub(r'[!]{2,}', '!', cleaned)
            cleaned = re.sub(r'[\?]{2,}', '?', cleaned)
            
            # Clean up common OCR errors
            cleaned = re.sub(r'\b[a-zA-Z]\b(?:\s[a-zA-Z]\b){2,}', ' ', cleaned)  # Single letters
            
            return cleaned.strip()
            
        except Exception as e:
            logger.error(f"Error cleaning text: {e}")
            return text.strip()
    
    def tokenize_text(self, text: str, language: str = 'en') -> Dict[str, List[str]]:
        """Tokenize text into sentences and words.
        
        Args:
            text: Text to tokenize
            language: Language code for tokenization
            
        Returns:
            Dictionary with sentences and words
        """
        try:
            if NLTK_AVAILABLE:
                sentences = sent_tokenize(text)
                words = word_tokenize(text.lower())
            else:
                # Fallback sentence tokenization
                sentences = re.split(r'[.!?]+', text)
                sentences = [s.strip() for s in sentences if s.strip()]
                
                # Fallback word tokenization
                words = re.findall(r'\b\w+\b', text.lower())
            
            # Remove stopwords
            lang_stopwords = self.stopwords.get(language, set())
            filtered_words = [w for w in words if w not in lang_stopwords and len(w) > 2]
            
            return {
                'sentences': sentences,
                'words': words,
                'filtered_words': filtered_words
            }
            
        except Exception as e:
            logger.error(f"Error tokenizing text: {e}")
            return {'sentences': [], 'words': [], 'filtered_words': []}
    
    def calculate_text_statistics(self, text: str) -> TextStatistics:
        """Calculate comprehensive text statistics.
        
        Args:
            text: Text to analyze
            
        Returns:
            Text statistics object
        """
        try:
            stats = TextStatistics()
            
            if not text:
                return stats
            
            # Basic counts
            stats.character_count = len(text)
            
            # Tokenize for word and sentence analysis
            tokens = self.tokenize_text(text)
            words = tokens['words']
            sentences = tokens['sentences']
            
            stats.word_count = len(words)
            stats.sentence_count = len(sentences)
            stats.paragraph_count = len([p for p in text.split('\n\n') if p.strip()])
            
            # Calculate averages
            if stats.sentence_count > 0:
                stats.avg_words_per_sentence = stats.word_count / stats.sentence_count
            
            if stats.word_count > 0:
                total_chars = sum(len(word) for word in words)
                stats.avg_chars_per_word = total_chars / stats.word_count
            
            # Vocabulary analysis
            unique_words = set(words)
            stats.unique_words = len(unique_words)
            
            if stats.word_count > 0:
                stats.vocabulary_richness = stats.unique_words / stats.word_count
            
            # Calculate readability (simplified Flesch Reading Ease)
            if stats.sentence_count > 0 and stats.word_count > 0:
                avg_sentence_length = stats.word_count / stats.sentence_count
                avg_syllables = self._estimate_syllables(words) / stats.word_count
                
                stats.readability_score = (206.835 - 
                                         (1.015 * avg_sentence_length) - 
                                         (84.6 * avg_syllables))
                stats.readability_score = max(0, min(100, stats.readability_score))
            
            # Calculate complexity score
            stats.complexity_score = self._calculate_complexity_score(text, stats)
            
            return stats
            
        except Exception as e:
            logger.error(f"Error calculating text statistics: {e}")
            return TextStatistics()
    
    def _estimate_syllables(self, words: List[str]) -> int:
        """Estimate syllable count for words.
        
        Args:
            words: List of words
            
        Returns:
            Estimated total syllable count
        """
        total_syllables = 0
        
        for word in words:
            # Simple syllable estimation
            word = word.lower()
            syllables = 0
            
            # Count vowel groups
            vowels = 'aeiouy'
            prev_was_vowel = False
            
            for char in word:
                is_vowel = char in vowels
                if is_vowel and not prev_was_vowel:
                    syllables += 1
                prev_was_vowel = is_vowel
            
            # Adjust for silent 'e'
            if word.endswith('e') and syllables > 1:
                syllables -= 1
            
            # Minimum one syllable per word
            syllables = max(1, syllables)
            total_syllables += syllables
        
        return total_syllables
    
    def _calculate_complexity_score(self, text: str, stats: TextStatistics) -> float:
        """Calculate text complexity score.
        
        Args:
            text: Original text
            stats: Text statistics
            
        Returns:
            Complexity score (0-100)
        """
        try:
            complexity = 0.0
            
            # Sentence length factor
            if stats.avg_words_per_sentence > 20:
                complexity += 20
            elif stats.avg_words_per_sentence > 15:
                complexity += 10
            
            # Word length factor
            if stats.avg_chars_per_word > 6:
                complexity += 15
            elif stats.avg_chars_per_word > 5:
                complexity += 10
            
            # Vocabulary richness factor
            if stats.vocabulary_richness < 0.3:
                complexity += 10  # Repetitive text
            elif stats.vocabulary_richness > 0.7:
                complexity += 15  # Very diverse vocabulary
            
            # Technical terms factor
            technical_patterns = [
                r'\b\w+tion\b', r'\b\w+ment\b', r'\b\w+ness\b',
                r'\b\w+ity\b', r'\b\w+ism\b', r'\b\w+ology\b'
            ]
            
            for pattern in technical_patterns:
                matches = len(re.findall(pattern, text, re.IGNORECASE))
                complexity += min(10, matches * 2)
            
            # Punctuation complexity
            complex_punct = len(re.findall(r'[;:\(\)\[\]{}"]', text))
            complexity += min(15, complex_punct * 0.5)
            
            return min(100, complexity)
            
        except Exception as e:
            logger.error(f"Error calculating complexity: {e}")
            return 50.0
    
    def extract_keywords_advanced(self, text: str, num_keywords: int = 10) -> KeywordExtractionResult:
        """Extract keywords using advanced methods.
        
        Args:
            text: Text content to analyze
            num_keywords: Number of keywords to extract
            
        Returns:
            Keyword extraction result
        """
        try:
            result = KeywordExtractionResult()
            
            if not text:
                return result
            
            # Try TF-IDF method first if sklearn is available
            if SKLEARN_AVAILABLE:
                result = self._extract_keywords_tfidf(text, num_keywords)
                result.method_used = "TF-IDF"
            else:
                result = self._extract_keywords_frequency(text, num_keywords)
                result.method_used = "Frequency"
            
            return result
            
        except Exception as e:
            logger.error(f"Error extracting keywords: {e}")
            return KeywordExtractionResult()
    
    def _extract_keywords_tfidf(self, text: str, num_keywords: int) -> KeywordExtractionResult:
        """Extract keywords using TF-IDF method.
        
        Args:
            text: Text content
            num_keywords: Number of keywords to extract
            
        Returns:
            Keyword extraction result
        """
        try:
            result = KeywordExtractionResult()
            
            # Tokenize into sentences for TF-IDF
            tokens = self.tokenize_text(text)
            sentences = tokens['sentences']
            
            if len(sentences) < 2:
                # Fall back to frequency method for short texts
                return self._extract_keywords_frequency(text, num_keywords)
            
            # Create TF-IDF vectorizer
            vectorizer = TfidfVectorizer(
                max_features=1000,
                stop_words='english',
                ngram_range=(1, 2),
                min_df=1,
                max_df=0.8
            )
            
            # Fit and transform
            tfidf_matrix = vectorizer.fit_transform(sentences)
            feature_names = vectorizer.get_feature_names_out()
            
            # Calculate mean TF-IDF scores
            mean_scores = tfidf_matrix.mean(axis=0).A1
            
            # Create keyword-score pairs
            keyword_scores = list(zip(feature_names, mean_scores))
            keyword_scores.sort(key=lambda x: x[1], reverse=True)
            
            # Extract top keywords
            top_keywords = keyword_scores[:num_keywords]
            
            result.keywords = [kw for kw, score in top_keywords]
            result.keyword_scores = {kw: float(score) for kw, score in top_keywords}
            result.confidence = min(1.0, len(sentences) / 10.0)  # More sentences = higher confidence
            
            return result
            
        except Exception as e:
            logger.error(f"Error in TF-IDF keyword extraction: {e}")
            return self._extract_keywords_frequency(text, num_keywords)
    
    def _extract_keywords_frequency(self, text: str, num_keywords: int) -> KeywordExtractionResult:
        """Extract keywords using frequency analysis.
        
        Args:
            text: Text content
            num_keywords: Number of keywords to extract
            
        Returns:
            Keyword extraction result
        """
        try:
            result = KeywordExtractionResult()
            
            # Tokenize text
            tokens = self.tokenize_text(text)
            words = tokens['filtered_words']
            
            if not words:
                return result
            
            # Count word frequencies
            word_freq = Counter(words)
            
            # Filter out very short words and common words
            filtered_freq = {
                word: freq for word, freq in word_freq.items()
                if len(word) > 3 and freq > 1
            }
            
            # Calculate TF scores (normalized frequency)
            total_words = sum(filtered_freq.values())
            tf_scores = {word: freq / total_words for word, freq in filtered_freq.items()}
            
            # Sort by frequency
            sorted_keywords = sorted(tf_scores.items(), key=lambda x: x[1], reverse=True)
            
            # Extract top keywords
            top_keywords = sorted_keywords[:num_keywords]
            
            result.keywords = [kw for kw, score in top_keywords]
            result.keyword_scores = {kw: float(score) for kw, score in top_keywords}
            result.confidence = min(1.0, len(words) / 100.0)  # More words = higher confidence
            
            return result
            
        except Exception as e:
            logger.error(f"Error in frequency keyword extraction: {e}")
            return KeywordExtractionResult()
    
    def summarize_text_advanced(self, text: str, max_sentences: int = 3) -> SummarizationResult:
        """Generate text summary using extractive method.
        
        Args:
            text: Text content to summarize
            max_sentences: Maximum number of sentences in summary
            
        Returns:
            Summarization result
        """
        try:
            result = SummarizationResult()
            
            if not text:
                return result
            
            # Tokenize into sentences
            tokens = self.tokenize_text(text)
            sentences = tokens['sentences']
            
            if len(sentences) <= max_sentences:
                result.summary = text
                result.key_sentences = sentences
                result.compression_ratio = 1.0
                result.method_used = "No compression needed"
                return result
            
            # Use TF-IDF for sentence scoring if available
            if SKLEARN_AVAILABLE and len(sentences) > 3:
                result = self._summarize_tfidf(sentences, max_sentences)
                result.method_used = "TF-IDF Extractive"
            else:
                result = self._summarize_frequency(text, sentences, max_sentences)
                result.method_used = "Frequency-based"
            
            # Calculate compression ratio
            result.compression_ratio = len(result.summary) / len(text)
            
            return result
            
        except Exception as e:
            logger.error(f"Error summarizing text: {e}")
            return SummarizationResult()
    
    def _summarize_tfidf(self, sentences: List[str], max_sentences: int) -> SummarizationResult:
        """Summarize using TF-IDF sentence scoring.
        
        Args:
            sentences: List of sentences
            max_sentences: Maximum sentences in summary
            
        Returns:
            Summarization result
        """
        try:
            result = SummarizationResult()
            
            # Create TF-IDF matrix for sentences
            vectorizer = TfidfVectorizer(stop_words='english')
            tfidf_matrix = vectorizer.fit_transform(sentences)
            
            # Calculate sentence scores (sum of TF-IDF values)
            sentence_scores = tfidf_matrix.sum(axis=1).A1
            
            # Get top sentences
            top_indices = sentence_scores.argsort()[-max_sentences:][::-1]
            top_indices.sort()  # Maintain original order
            
            result.key_sentences = [sentences[i] for i in top_indices]
            result.summary = ' '.join(result.key_sentences)
            
            return result
            
        except Exception as e:
            logger.error(f"Error in TF-IDF summarization: {e}")
            return SummarizationResult()
    
    def _summarize_frequency(self, text: str, sentences: List[str], max_sentences: int) -> SummarizationResult:
        """Summarize using word frequency scoring.
        
        Args:
            text: Original text
            sentences: List of sentences
            max_sentences: Maximum sentences in summary
            
        Returns:
            Summarization result
        """
        try:
            result = SummarizationResult()
            
            # Get word frequencies
            tokens = self.tokenize_text(text)
            words = tokens['filtered_words']
            word_freq = Counter(words)
            
            # Score sentences based on word frequencies
            sentence_scores = []
            
            for sentence in sentences:
                sentence_tokens = self.tokenize_text(sentence)
                sentence_words = sentence_tokens['filtered_words']
                
                if sentence_words:
                    score = sum(word_freq.get(word, 0) for word in sentence_words)
                    score = score / len(sentence_words)  # Normalize by sentence length
                else:
                    score = 0
                
                sentence_scores.append(score)
            
            # Get top sentences
            top_indices = sorted(range(len(sentence_scores)), 
                               key=lambda i: sentence_scores[i], reverse=True)[:max_sentences]
            top_indices.sort()  # Maintain original order
            
            result.key_sentences = [sentences[i] for i in top_indices]
            result.summary = ' '.join(result.key_sentences)
            
            return result
            
        except Exception as e:
            logger.error(f"Error in frequency summarization: {e}")
            return SummarizationResult()
    
    def detect_language(self, text: str) -> LanguageDetectionResult:
        """Detect the language of the text.
        
        Args:
            text: Text content to analyze
            
        Returns:
            Language detection result
        """
        try:
            result = LanguageDetectionResult()
            
            if not text or len(text) < 50:
                return result
            
            # Analyze character frequencies and common words
            language_scores = {}
            
            for lang_code, patterns in self.LANGUAGE_PATTERNS.items():
                score = 0.0
                
                # Check common words
                tokens = self.tokenize_text(text.lower(), lang_code)
                words = set(tokens['words'])
                common_words = patterns['common_words']
                
                common_word_matches = len(words.intersection(common_words))
                score += common_word_matches * 10
                
                # Check character frequencies
                text_chars = text.lower()
                char_freq = Counter(char for char in text_chars if char.isalpha())
                total_chars = sum(char_freq.values())
                
                if total_chars > 0:
                    for char, expected_freq in patterns['char_freq'].items():
                        actual_freq = char_freq.get(char, 0) / total_chars
                        # Score based on how close actual frequency is to expected
                        diff = abs(actual_freq - expected_freq)
                        score += max(0, (expected_freq - diff)) * 100
                
                language_scores[lang_code] = score
            
            # Sort by score
            sorted_languages = sorted(language_scores.items(), key=lambda x: x[1], reverse=True)
            
            if sorted_languages and sorted_languages[0][1] > 0:
                result.language = sorted_languages[0][0]
                total_score = sum(score for _, score in sorted_languages)
                result.confidence = sorted_languages[0][1] / total_score if total_score > 0 else 0
                result.detected_languages = [(lang, score/total_score) for lang, score in sorted_languages[:3]]
            
            return result
            
        except Exception as e:
            logger.error(f"Error detecting language: {e}")
            return LanguageDetectionResult()
    
    def categorize_content(self, text: str) -> List[str]:
        """Categorize text content into predefined categories.
        
        Args:
            text: Text content to categorize
            
        Returns:
            List of assigned categories
        """
        try:
            if not text:
                return []
            
            text_lower = text.lower()
            category_scores = {}
            
            # Score each category based on keyword matches
            for category, keywords in self.CATEGORY_KEYWORDS.items():
                score = 0
                for keyword in keywords:
                    # Count occurrences of each keyword
                    count = len(re.findall(r'\b' + re.escape(keyword) + r'\b', text_lower))
                    score += count
                
                if score > 0:
                    category_scores[category.value] = score
            
            # Return categories with scores above threshold
            threshold = max(1, len(text.split()) // 100)  # Dynamic threshold based on text length
            categories = [cat for cat, score in category_scores.items() if score >= threshold]
            
            # Sort by score
            categories.sort(key=lambda cat: category_scores[cat], reverse=True)
            
            # Return top 3 categories or 'other' if none found
            return categories[:3] if categories else [ContentCategory.OTHER.value]
            
        except Exception as e:
            logger.error(f"Error categorizing content: {e}")
            return [ContentCategory.OTHER.value]
    
    def extract_named_entities(self, text: str) -> List[NamedEntity]:
        """Extract named entities using pattern matching.
        
        Args:
            text: Text content to analyze
            
        Returns:
            List of named entities
        """
        try:
            entities = []
            
            if not text:
                return entities
            
            # Define entity patterns
            patterns = {
                'PERSON': [
                    r'\b[A-Z][a-z]+ [A-Z][a-z]+\b',  # First Last
                    r'\bMr\. [A-Z][a-z]+\b',  # Mr. Name
                    r'\bMs\. [A-Z][a-z]+\b',  # Ms. Name
                    r'\bDr\. [A-Z][a-z]+\b',  # Dr. Name
                ],
                'EMAIL': [
                    r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
                ],
                'PHONE': [
                    r'\b\d{3}-\d{3}-\d{4}\b',  # 123-456-7890
                    r'\b\(\d{3}\) \d{3}-\d{4}\b',  # (123) 456-7890
                    r'\b\d{10}\b'  # 1234567890
                ],
                'DATE': [
                    r'\b\d{1,2}/\d{1,2}/\d{4}\b',  # MM/DD/YYYY
                    r'\b\d{4}-\d{2}-\d{2}\b',  # YYYY-MM-DD
                    r'\b[A-Z][a-z]+ \d{1,2}, \d{4}\b'  # Month DD, YYYY
                ],
                'URL': [
                    r'https?://[^\s]+',
                    r'www\.[^\s]+'
                ],
                'MONEY': [
                    r'\$\d+(?:,\d{3})*(?:\.\d{2})?',  # $1,000.00
                    r'\b\d+ dollars?\b'
                ],
                'ORGANIZATION': [
                    r'\b[A-Z][a-z]+ (?:Inc|Corp|LLC|Ltd)\b',
                    r'\b[A-Z][a-z]+ Company\b',
                    r'\b[A-Z][a-z]+ University\b'
                ]
            }
            
            # Extract entities for each pattern type
            for entity_type, type_patterns in patterns.items():
                for pattern in type_patterns:
                    matches = re.finditer(pattern, text)
                    
                    for match in matches:
                        entity = NamedEntity(
                            text=match.group(),
                            entity_type=entity_type,
                            start_pos=match.start(),
                            end_pos=match.end(),
                            confidence=0.8  # Pattern-based confidence
                        )
                        entities.append(entity)
            
            # Remove duplicates and overlapping entities
            entities = self._remove_overlapping_entities(entities)
            
            return entities
            
        except Exception as e:
            logger.error(f"Error extracting named entities: {e}")
            return []
    
    def _remove_overlapping_entities(self, entities: List[NamedEntity]) -> List[NamedEntity]:
        """Remove overlapping named entities, keeping the longer ones.
        
        Args:
            entities: List of named entities
            
        Returns:
            Filtered list without overlaps
        """
        if not entities:
            return entities
        
        # Sort by start position
        entities.sort(key=lambda e: e.start_pos)
        
        filtered = []
        
        for entity in entities:
            # Check if this entity overlaps with any in filtered list
            overlaps = False
            
            for existing in filtered:
                if (entity.start_pos < existing.end_pos and 
                    entity.end_pos > existing.start_pos):
                    # There's an overlap
                    if len(entity.text) > len(existing.text):
                        # Remove the shorter existing entity
                        filtered.remove(existing)
                        filtered.append(entity)
                    overlaps = True
                    break
            
            if not overlaps:
                filtered.append(entity)
        
        return filtered
    
    def assess_text_quality(self, text: str, stats: TextStatistics) -> TextQuality:
        """Assess the quality of text content.
        
        Args:
            text: Text content to assess
            stats: Text statistics
            
        Returns:
            Text quality assessment
        """
        try:
            if not text or stats.word_count == 0:
                return TextQuality.POOR
            
            quality_score = 0
            
            # Length factor (reasonable length gets points)
            if 50 <= stats.word_count <= 10000:
                quality_score += 20
            elif 20 <= stats.word_count < 50:
                quality_score += 10
            
            # Readability factor
            if 60 <= stats.readability_score <= 80:
                quality_score += 25  # Good readability
            elif 40 <= stats.readability_score < 60:
                quality_score += 15
            elif stats.readability_score >= 80:
                quality_score += 20  # Very readable
            
            # Vocabulary richness factor
            if 0.4 <= stats.vocabulary_richness <= 0.8:
                quality_score += 20  # Good variety
            elif 0.2 <= stats.vocabulary_richness < 0.4:
                quality_score += 10
            
            # Sentence structure factor
            if 10 <= stats.avg_words_per_sentence <= 25:
                quality_score += 15  # Good sentence length
            elif 5 <= stats.avg_words_per_sentence < 10:
                quality_score += 10
            
            # Grammar and structure checks
            grammar_score = self._assess_grammar_quality(text)
            quality_score += grammar_score
            
            # Determine quality level
            if quality_score >= 80:
                return TextQuality.EXCELLENT
            elif quality_score >= 60:
                return TextQuality.GOOD
            elif quality_score >= 40:
                return TextQuality.FAIR
            else:
                return TextQuality.POOR
                
        except Exception as e:
            logger.error(f"Error assessing text quality: {e}")
            return TextQuality.FAIR
    
    def _assess_grammar_quality(self, text: str) -> int:
        """Assess grammar quality using simple heuristics.
        
        Args:
            text: Text to assess
            
        Returns:
            Grammar quality score (0-20)
        """
        try:
            score = 0
            
            # Check for proper capitalization
            sentences = re.split(r'[.!?]+', text)
            capitalized_sentences = sum(1 for s in sentences if s.strip() and s.strip()[0].isupper())
            if len(sentences) > 0:
                cap_ratio = capitalized_sentences / len(sentences)
                score += int(cap_ratio * 5)
            
            # Check for proper punctuation
            punct_count = len(re.findall(r'[.!?]', text))
            word_count = len(text.split())
            if word_count > 0:
                punct_ratio = punct_count / (word_count / 15)  # Expect punctuation every ~15 words
                score += min(5, int(punct_ratio * 5))
            
            # Check for excessive repetition
            words = text.lower().split()
            if words:
                word_freq = Counter(words)
                max_freq = max(word_freq.values())
                if max_freq / len(words) < 0.1:  # No word appears more than 10% of the time
                    score += 5
            
            # Check for proper spacing
            if not re.search(r'  +', text):  # No double spaces
                score += 2
            
            # Check for mixed case issues
            if not re.search(r'[a-z][A-Z]', text):  # No mixed case within words
                score += 3
            
            return min(20, score)
            
        except Exception as e:
            logger.error(f"Error assessing grammar: {e}")
            return 10
    
    # Legacy methods for backward compatibility
    def extract_keywords(self, text: str, num_keywords: int = 10) -> List[str]:
        """Extract keywords (legacy method).
        
        Args:
            text: Text content to analyze
            num_keywords: Number of keywords to extract
            
        Returns:
            List of extracted keywords
        """
        result = self.extract_keywords_advanced(text, num_keywords)
        return result.keywords
    
    def summarize_text(self, text: str, max_length: int = 200) -> str:
        """Generate summary (legacy method).
        
        Args:
            text: Text content to summarize
            max_length: Maximum length of summary (approximated by sentences)
            
        Returns:
            Generated summary
        """
        # Estimate sentences needed based on average sentence length
        avg_sentence_length = 20  # Rough estimate
        max_sentences = max(1, max_length // avg_sentence_length)
        
        result = self.summarize_text_advanced(text, max_sentences)
        return result.summary
    
    def get_capabilities(self) -> Dict[str, bool]:
        """Get current processing capabilities.
        
        Returns:
            Dictionary of capability flags
        """
        return {
            'sklearn_available': SKLEARN_AVAILABLE,
            'nltk_available': NLTK_AVAILABLE,
            'tfidf_keywords': SKLEARN_AVAILABLE,
            'tfidf_summarization': SKLEARN_AVAILABLE,
            'advanced_tokenization': NLTK_AVAILABLE,
            'language_detection': True,
            'named_entity_recognition': True,
            'text_quality_assessment': True,
            'content_categorization': True
        }
