"""Comprehensive unit tests for the TextProcessor class.

This module contains extensive tests covering:
- Text cleaning and preprocessing effectiveness
- Keyword extraction accuracy with TF-IDF and frequency methods
- Text summarization quality metrics and compression
- Content categorization consistency across different domains
- Language detection accuracy and confidence scoring
- Named entity recognition pattern matching
- Text statistics calculation and readability assessment
- Quality assessment algorithms and scoring
- Performance with large texts and edge cases
"""

import unittest
import tempfile
import time
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

# Import modules
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.text_processor import (
    TextProcessor, TextQuality, ContentCategory, 
    TextStatistics, LanguageDetectionResult, KeywordExtractionResult,
    SummarizationResult, NamedEntity, TextAnalysisResult, TextProcessorError
)
from src.config.settings import Settings


class TestTextQuality(unittest.TestCase):
    """Test cases for TextQuality enumeration."""
    
    def test_quality_levels(self):
        """Test text quality enumeration values."""
        self.assertEqual(TextQuality.EXCELLENT.value, "excellent")
        self.assertEqual(TextQuality.GOOD.value, "good")
        self.assertEqual(TextQuality.FAIR.value, "fair")
        self.assertEqual(TextQuality.POOR.value, "poor")


class TestContentCategory(unittest.TestCase):
    """Test cases for ContentCategory enumeration."""
    
    def test_category_values(self):
        """Test content category enumeration values."""
        self.assertEqual(ContentCategory.TECHNICAL.value, "technical")
        self.assertEqual(ContentCategory.BUSINESS.value, "business")
        self.assertEqual(ContentCategory.ACADEMIC.value, "academic")
        self.assertEqual(ContentCategory.MEDICAL.value, "medical")
        self.assertEqual(ContentCategory.LEGAL.value, "legal")


class TestDataClasses(unittest.TestCase):
    """Test cases for data classes."""
    
    def test_text_statistics_creation(self):
        """Test TextStatistics dataclass creation."""
        stats = TextStatistics()
        
        self.assertEqual(stats.character_count, 0)
        self.assertEqual(stats.word_count, 0)
        self.assertEqual(stats.sentence_count, 0)
        self.assertEqual(stats.avg_words_per_sentence, 0.0)
        self.assertEqual(stats.vocabulary_richness, 0.0)
    
    def test_language_detection_result(self):
        """Test LanguageDetectionResult dataclass."""
        result = LanguageDetectionResult()
        
        self.assertEqual(result.language, "unknown")
        self.assertEqual(result.confidence, 0.0)
        self.assertIsInstance(result.detected_languages, list)
    
    def test_keyword_extraction_result(self):
        """Test KeywordExtractionResult dataclass."""
        result = KeywordExtractionResult()
        
        self.assertIsInstance(result.keywords, list)
        self.assertIsInstance(result.keyword_scores, dict)
        self.assertEqual(result.method_used, "")
        self.assertEqual(result.confidence, 0.0)
    
    def test_named_entity_creation(self):
        """Test NamedEntity dataclass creation."""
        entity = NamedEntity(
            text="John Doe",
            entity_type="PERSON",
            start_pos=0,
            end_pos=8
        )
        
        self.assertEqual(entity.text, "John Doe")
        self.assertEqual(entity.entity_type, "PERSON")
        self.assertEqual(entity.start_pos, 0)
        self.assertEqual(entity.end_pos, 8)


class TestTextProcessor(unittest.TestCase):
    """Comprehensive test cases for TextProcessor class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.settings = Settings()
        self.processor = TextProcessor(self.settings)
        
        # Test texts for different scenarios
        self.simple_text = "This is a simple test sentence."
        
        self.complex_text = """
        This is a comprehensive test document for analyzing text processing capabilities.
        It contains multiple sentences with various structures and complexity levels.
        The document includes technical terms, proper nouns, and different sentence lengths.
        Some sentences are short. Others are significantly longer and contain more complex
        grammatical structures that should challenge the text analysis algorithms.
        """
        
        self.technical_text = """
        The algorithm implements a sophisticated machine learning framework using neural networks.
        The system processes data through multiple layers of abstraction, utilizing advanced
        mathematical computations and statistical analysis. The software architecture incorporates
        modern programming paradigms and design patterns for optimal performance and scalability.
        """
        
        self.business_text = """
        Our company achieved record revenue growth this quarter, with sales increasing by 25%.
        The management team implemented strategic initiatives to improve customer satisfaction
        and market penetration. Investment in new technologies and corporate restructuring
        contributed to enhanced profitability and competitive advantage in the industry.
        """
        
        self.medical_text = """
        The patient presented with acute symptoms requiring immediate medical intervention.
        Clinical diagnosis revealed a complex condition necessitating specialized treatment.
        The therapeutic approach included pharmaceutical intervention and ongoing monitoring
        of vital signs. Hospital staff coordinated comprehensive care protocols.
        """
    
    def test_processor_initialization(self):
        """Test TextProcessor initialization."""
        processor = TextProcessor()
        
        self.assertIsNotNone(processor)
        self.assertIsInstance(processor.stopwords, dict)
        self.assertIn('en', processor.stopwords)
        self.assertIsInstance(processor.LANGUAGE_PATTERNS, dict)
        self.assertIsInstance(processor.CATEGORY_KEYWORDS, dict)
    
    def test_initialization_with_settings(self):
        """Test initialization with custom settings."""
        settings = Settings()
        processor = TextProcessor(settings)
        
        self.assertEqual(processor.settings, settings)
    
    def test_capabilities_reporting(self):
        """Test capability reporting."""
        capabilities = self.processor.get_capabilities()
        
        self.assertIsInstance(capabilities, dict)
        self.assertIn('sklearn_available', capabilities)
        self.assertIn('nltk_available', capabilities)
        self.assertIn('language_detection', capabilities)
        self.assertIn('named_entity_recognition', capabilities)
        self.assertTrue(capabilities['language_detection'])
        self.assertTrue(capabilities['named_entity_recognition'])
    
    def test_text_cleaning_basic(self):
        """Test basic text cleaning functionality."""
        dirty_text = "  \n\t This is dirty text  \n\t  "
        cleaned = self.processor.clean_text(dirty_text)
        
        self.assertEqual(cleaned, "This is dirty text")
    
    def test_text_cleaning_aggressive(self):
        """Test aggressive text cleaning."""
        dirty_text = "This has @#$% special chars and   multiple    spaces"
        cleaned = self.processor.clean_text(dirty_text, aggressive=True)
        
        self.assertNotIn('@', cleaned)
        self.assertNotIn('#', cleaned)
        self.assertNotIn('$', cleaned)
        self.assertNotIn('%', cleaned)
        self.assertNotIn('   ', cleaned)  # No triple spaces
    
    def test_text_cleaning_unicode(self):
        """Test Unicode character cleaning."""
        unicode_text = "This has émojis 🚀 and spëcial chars"
        cleaned = self.processor.clean_text(unicode_text)
        
        self.assertIsInstance(cleaned, str)
        self.assertGreater(len(cleaned), 0)
    
    def test_text_cleaning_empty_input(self):
        """Test cleaning with empty input."""
        cleaned = self.processor.clean_text("")
        self.assertEqual(cleaned, "")
        
        cleaned = self.processor.clean_text(None)
        self.assertEqual(cleaned, "")
    
    def test_tokenization_basic(self):
        """Test basic text tokenization."""
        tokens = self.processor.tokenize_text(self.simple_text)
        
        self.assertIsInstance(tokens, dict)
        self.assertIn('sentences', tokens)
        self.assertIn('words', tokens)
        self.assertIn('filtered_words', tokens)
        
        self.assertGreater(len(tokens['sentences']), 0)
        self.assertGreater(len(tokens['words']), 0)
    
    def test_tokenization_with_language(self):
        """Test tokenization with specific language."""
        tokens = self.processor.tokenize_text(self.simple_text, language='en')
        
        # Should filter out English stopwords
        self.assertNotIn('is', tokens['filtered_words'])
        self.assertNotIn('a', tokens['filtered_words'])
    
    def test_text_statistics_calculation(self):
        """Test comprehensive text statistics calculation."""
        stats = self.processor.calculate_text_statistics(self.complex_text)
        
        self.assertIsInstance(stats, TextStatistics)
        self.assertGreater(stats.character_count, 0)
        self.assertGreater(stats.word_count, 0)
        self.assertGreater(stats.sentence_count, 0)
        self.assertGreater(stats.avg_words_per_sentence, 0)
        self.assertGreater(stats.vocabulary_richness, 0)
        self.assertGreaterEqual(stats.readability_score, 0)
        self.assertLessEqual(stats.readability_score, 100)
    
    def test_text_statistics_empty_input(self):
        """Test statistics with empty input."""
        stats = self.processor.calculate_text_statistics("")
        
        self.assertEqual(stats.character_count, 0)
        self.assertEqual(stats.word_count, 0)
        self.assertEqual(stats.sentence_count, 0)
    
    def test_keyword_extraction_frequency_method(self):
        """Test keyword extraction using frequency method."""
        result = self.processor.extract_keywords_advanced(self.technical_text, 5)
        
        self.assertIsInstance(result, KeywordExtractionResult)
        self.assertIsInstance(result.keywords, list)
        self.assertLessEqual(len(result.keywords), 5)
        self.assertIsInstance(result.keyword_scores, dict)
        self.assertGreater(result.confidence, 0)
    
    @patch('src.core.text_processor.SKLEARN_AVAILABLE', True)
    @patch('src.core.text_processor.TfidfVectorizer')
    def test_keyword_extraction_tfidf_method(self, mock_vectorizer):
        """Test keyword extraction using TF-IDF method."""
        # Mock TF-IDF vectorizer
        mock_vec_instance = MagicMock()
        mock_vectorizer.return_value = mock_vec_instance
        
        mock_vec_instance.fit_transform.return_value.mean.return_value.A1 = [0.5, 0.3, 0.8, 0.2]
        mock_vec_instance.get_feature_names_out.return_value = ['algorithm', 'system', 'data', 'processing']
        
        result = self.processor.extract_keywords_advanced(self.technical_text, 3)
        
        self.assertIsInstance(result, KeywordExtractionResult)
        self.assertEqual(result.method_used, "TF-IDF")
    
    def test_keyword_extraction_empty_input(self):
        """Test keyword extraction with empty input."""
        result = self.processor.extract_keywords_advanced("", 5)
        
        self.assertEqual(len(result.keywords), 0)
        self.assertEqual(len(result.keyword_scores), 0)
    
    def test_text_summarization_frequency_method(self):
        """Test text summarization using frequency method."""
        result = self.processor.summarize_text_advanced(self.complex_text, 2)
        
        self.assertIsInstance(result, SummarizationResult)
        self.assertIsInstance(result.summary, str)
        self.assertIsInstance(result.key_sentences, list)
        self.assertLessEqual(len(result.key_sentences), 2)
        self.assertGreater(result.compression_ratio, 0)
        self.assertLessEqual(result.compression_ratio, 1.0)
    
    @patch('src.core.text_processor.SKLEARN_AVAILABLE', True)
    @patch('src.core.text_processor.TfidfVectorizer')
    def test_text_summarization_tfidf_method(self, mock_vectorizer):
        """Test text summarization using TF-IDF method."""
        # Mock TF-IDF vectorizer
        mock_vec_instance = MagicMock()
        mock_vectorizer.return_value = mock_vec_instance
        
        # Mock sentence scores
        mock_vec_instance.fit_transform.return_value.sum.return_value.A1 = [0.8, 0.3, 0.9, 0.5]
        
        result = self.processor.summarize_text_advanced(self.complex_text, 2)
        
        self.assertIsInstance(result, SummarizationResult)
        self.assertEqual(result.method_used, "TF-IDF Extractive")
    
    def test_summarization_short_text(self):
        """Test summarization with short text."""
        result = self.processor.summarize_text_advanced(self.simple_text, 3)
        
        # Should return original text if shorter than requested summary
        self.assertEqual(result.summary, self.simple_text)
        self.assertEqual(result.compression_ratio, 1.0)
        self.assertEqual(result.method_used, "No compression needed")
    
    def test_language_detection_english(self):
        """Test language detection for English text."""
        result = self.processor.detect_language(self.complex_text)
        
        self.assertIsInstance(result, LanguageDetectionResult)
        self.assertEqual(result.language, 'en')
        self.assertGreater(result.confidence, 0)
        self.assertIsInstance(result.detected_languages, list)
    
    def test_language_detection_short_text(self):
        """Test language detection with short text."""
        result = self.processor.detect_language("Short")
        
        # Should return unknown for very short texts
        self.assertEqual(result.language, "unknown")
        self.assertEqual(result.confidence, 0.0)
    
    def test_content_categorization_technical(self):
        """Test content categorization for technical text."""
        categories = self.processor.categorize_content(self.technical_text)
        
        self.assertIsInstance(categories, list)
        self.assertIn('technical', categories)
    
    def test_content_categorization_business(self):
        """Test content categorization for business text."""
        categories = self.processor.categorize_content(self.business_text)
        
        self.assertIsInstance(categories, list)
        self.assertIn('business', categories)
    
    def test_content_categorization_medical(self):
        """Test content categorization for medical text."""
        categories = self.processor.categorize_content(self.medical_text)
        
        self.assertIsInstance(categories, list)
        self.assertIn('medical', categories)
    
    def test_content_categorization_empty_input(self):
        """Test content categorization with empty input."""
        categories = self.processor.categorize_content("")
        
        self.assertEqual(categories, [])
    
    def test_named_entity_extraction(self):
        """Test named entity extraction."""
        text_with_entities = """
        John Doe works at Microsoft Corp. His email is john.doe@company.com.
        He can be reached at (555) 123-4567. The meeting is on January 15, 2024.
        The project costs $10,000 and more information is at www.example.com.
        """
        
        entities = self.processor.extract_named_entities(text_with_entities)
        
        self.assertIsInstance(entities, list)
        
        # Check for different entity types
        entity_types = [entity.entity_type for entity in entities]
        self.assertIn('PERSON', entity_types)
        self.assertIn('EMAIL', entity_types)
        self.assertIn('PHONE', entity_types)
        self.assertIn('ORGANIZATION', entity_types)
        self.assertIn('MONEY', entity_types)
        self.assertIn('URL', entity_types)
    
    def test_named_entity_extraction_empty_input(self):
        """Test named entity extraction with empty input."""
        entities = self.processor.extract_named_entities("")
        
        self.assertEqual(len(entities), 0)
    
    def test_text_quality_assessment_excellent(self):
        """Test text quality assessment for excellent text."""
        excellent_text = """
        This is a well-written document with proper grammar and structure.
        The sentences are of appropriate length and the vocabulary is diverse.
        The content flows logically and maintains good readability throughout.
        Each paragraph contributes meaningfully to the overall narrative.
        """
        
        stats = self.processor.calculate_text_statistics(excellent_text)
        quality = self.processor.assess_text_quality(excellent_text, stats)
        
        self.assertIn(quality, [TextQuality.GOOD, TextQuality.EXCELLENT])
    
    def test_text_quality_assessment_poor(self):
        """Test text quality assessment for poor text."""
        poor_text = "bad text no punctuation very short"
        
        stats = self.processor.calculate_text_statistics(poor_text)
        quality = self.processor.assess_text_quality(poor_text, stats)
        
        self.assertIn(quality, [TextQuality.POOR, TextQuality.FAIR])
    
    def test_comprehensive_text_analysis(self):
        """Test comprehensive text analysis."""
        result = self.processor.analyze_text(self.complex_text)
        
        self.assertIsInstance(result, TextAnalysisResult)
        self.assertIsInstance(result.statistics, TextStatistics)
        self.assertIsInstance(result.language, LanguageDetectionResult)
        self.assertIsInstance(result.keywords, KeywordExtractionResult)
        self.assertIsInstance(result.summary, SummarizationResult)
        self.assertIsInstance(result.categories, list)
        self.assertIsInstance(result.named_entities, list)
        self.assertIsInstance(result.quality, TextQuality)
        self.assertGreater(len(result.cleaned_text), 0)
    
    def test_comprehensive_analysis_selective(self):
        """Test comprehensive analysis with selective features."""
        result = self.processor.analyze_text(
            self.complex_text,
            include_summary=False,
            include_keywords=False
        )
        
        self.assertEqual(len(result.keywords.keywords), 0)
        self.assertEqual(result.summary.summary, "")
    
    def test_legacy_methods_compatibility(self):
        """Test legacy method compatibility."""
        # Test legacy keyword extraction
        keywords = self.processor.extract_keywords(self.technical_text, 5)
        self.assertIsInstance(keywords, list)
        self.assertLessEqual(len(keywords), 5)
        
        # Test legacy summarization
        summary = self.processor.summarize_text(self.complex_text, 100)
        self.assertIsInstance(summary, str)
    
    def test_performance_with_large_text(self):
        """Test performance with large text."""
        # Create a large text by repeating content
        large_text = self.complex_text * 50  # ~50x larger
        
        start_time = time.time()
        result = self.processor.analyze_text(large_text)
        processing_time = time.time() - start_time
        
        # Should complete within reasonable time (adjust threshold as needed)
        self.assertLess(processing_time, 10.0)
        self.assertIsInstance(result, TextAnalysisResult)
        self.assertGreater(result.statistics.word_count, 1000)
    
    def test_error_handling_invalid_input(self):
        """Test error handling with invalid input."""
        # Test with None input
        result = self.processor.analyze_text(None)
        self.assertIsInstance(result, TextAnalysisResult)
        
        # Test with non-string input
        with self.assertRaises(AttributeError):
            self.processor.clean_text(123)
    
    def test_syllable_estimation(self):
        """Test syllable estimation accuracy."""
        test_words = ['hello', 'computer', 'algorithm', 'the', 'beautiful']
        syllable_count = self.processor._estimate_syllables(test_words)
        
        # Should return reasonable syllable count
        self.assertGreater(syllable_count, len(test_words))  # At least one syllable per word
        self.assertLess(syllable_count, len(test_words) * 5)  # Not too many syllables
    
    def test_complexity_score_calculation(self):
        """Test complexity score calculation."""
        simple_stats = TextStatistics(
            word_count=50,
            sentence_count=5,
            avg_words_per_sentence=10,
            avg_chars_per_word=4,
            vocabulary_richness=0.5
        )
        
        complex_stats = TextStatistics(
            word_count=200,
            sentence_count=5,
            avg_words_per_sentence=40,
            avg_chars_per_word=8,
            vocabulary_richness=0.9
        )
        
        simple_complexity = self.processor._calculate_complexity_score("Simple text.", simple_stats)
        complex_complexity = self.processor._calculate_complexity_score(self.technical_text, complex_stats)
        
        self.assertGreater(complex_complexity, simple_complexity)
    
    def test_overlapping_entity_removal(self):
        """Test removal of overlapping named entities."""
        entities = [
            NamedEntity("John", "PERSON", 0, 4),
            NamedEntity("John Doe", "PERSON", 0, 8),  # Overlaps with first
            NamedEntity("Microsoft", "ORGANIZATION", 20, 29)
        ]
        
        filtered = self.processor._remove_overlapping_entities(entities)
        
        # Should keep the longer entity and remove overlaps
        self.assertEqual(len(filtered), 2)
        self.assertEqual(filtered[0].text, "John Doe")
        self.assertEqual(filtered[1].text, "Microsoft")
    
    def test_grammar_quality_assessment(self):
        """Test grammar quality assessment."""
        good_grammar = "This is a well-written sentence. It has proper punctuation and capitalization."
        poor_grammar = "this has no caps and no punctuation its very bad"
        
        good_score = self.processor._assess_grammar_quality(good_grammar)
        poor_score = self.processor._assess_grammar_quality(poor_grammar)
        
        self.assertGreater(good_score, poor_score)
        self.assertGreaterEqual(good_score, 0)
        self.assertLessEqual(good_score, 20)


class TestTextProcessorIntegration(unittest.TestCase):
    """Integration tests for TextProcessor."""
    
    def setUp(self):
        """Set up integration test environment."""
        self.processor = TextProcessor()
    
    def test_end_to_end_document_analysis(self):
        """Test end-to-end document analysis workflow."""
        document_text = """
        Artificial Intelligence and Machine Learning Technologies
        
        The field of artificial intelligence has experienced rapid growth in recent years.
        Machine learning algorithms, particularly deep neural networks, have revolutionized
        various industries including healthcare, finance, and transportation.
        
        Key technologies include natural language processing, computer vision, and
        predictive analytics. These systems can process vast amounts of data and
        identify patterns that would be impossible for humans to detect manually.
        
        Companies are investing heavily in AI research and development to gain
        competitive advantages in the marketplace. The technology promises to
        transform business operations and create new opportunities for innovation.
        """
        
        # Perform comprehensive analysis
        result = self.processor.analyze_text(document_text)
        
        # Verify all components are working together
        self.assertGreater(result.statistics.word_count, 50)
        self.assertIn('technical', result.categories)
        self.assertGreater(len(result.keywords.keywords), 0)
        self.assertGreater(len(result.summary.summary), 0)
        self.assertEqual(result.language.language, 'en')
        self.assertIn(result.quality, [TextQuality.GOOD, TextQuality.EXCELLENT])
    
    def test_multilingual_content_handling(self):
        """Test handling of mixed language content."""
        mixed_text = """
        This is English text with some français words mixed in.
        The système is designed to handle multiple languages effectively.
        """
        
        result = self.processor.analyze_text(mixed_text)
        
        # Should still detect primary language
        self.assertIsInstance(result.language, LanguageDetectionResult)
        self.assertIsInstance(result.categories, list)
    
    def test_concurrent_processing_safety(self):
        """Test thread safety with concurrent processing."""
        import threading
        
        results = []
        
        def process_text():
            processor = TextProcessor()  # Each thread gets its own processor
            result = processor.analyze_text("Test text for concurrent processing.")
            results.append(result)
        
        # Start multiple threads
        threads = []
        for i in range(3):
            thread = threading.Thread(target=process_text)
            threads.append(thread)
            thread.start()
        
        # Wait for all threads
        for thread in threads:
            thread.join(timeout=10.0)
        
        # All should complete successfully
        self.assertEqual(len(results), 3)
        for result in results:
            self.assertIsInstance(result, TextAnalysisResult)


if __name__ == '__main__':
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestTextQuality))
    test_suite.addTest(unittest.makeSuite(TestContentCategory))
    test_suite.addTest(unittest.makeSuite(TestDataClasses))
    test_suite.addTest(unittest.makeSuite(TestTextProcessor))
    test_suite.addTest(unittest.makeSuite(TestTextProcessorIntegration))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"Text Processor Tests Summary")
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
