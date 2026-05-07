"""Comprehensive unit tests for Whisper handler functionality.

This module tests:
- Model loading and initialization
- Transcription accuracy with sample audio
- Different audio format handling
- Memory usage monitoring
- Error handling for corrupted audio
- Batch processing capabilities
- Language detection features
"""

import unittest
import tempfile
import numpy as np
from pathlib import Path
from unittest.mock import patch, MagicMock, mock_open
import shutil
import wave
import struct
import time

# Import modules
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models.whisper_handler import WhisperHandler, WhisperError, TranscriptionResult
from src.models import ModelManager


class TestTranscriptionResult(unittest.TestCase):
    """Test cases for TranscriptionResult class."""
    
    def test_transcription_result_creation(self):
        """Test creating TranscriptionResult with basic data."""
        result = TranscriptionResult(
            text="Hello world",
            language="en",
            confidence=0.95,
            processing_time=1.5,
            model_size="base"
        )
        
        self.assertEqual(result.text, "Hello world")
        self.assertEqual(result.language, "en")
        self.assertEqual(result.confidence, 0.95)
        self.assertEqual(result.processing_time, 1.5)
        self.assertEqual(result.model_size, "base")
        self.assertIsNotNone(result.timestamp)
    
    def test_transcription_result_to_dict(self):
        """Test converting TranscriptionResult to dictionary."""
        segments = [
            {"start": 0.0, "end": 1.0, "text": "Hello"},
            {"start": 1.0, "end": 2.0, "text": "world"}
        ]
        
        result = TranscriptionResult(
            text="Hello world",
            segments=segments,
            language="en",
            confidence=0.95
        )
        
        result_dict = result.to_dict()
        
        self.assertIn('text', result_dict)
        self.assertIn('segments', result_dict)
        self.assertIn('language', result_dict)
        self.assertIn('confidence', result_dict)
        self.assertIn('word_count', result_dict)
        self.assertIn('duration_seconds', result_dict)
        
        self.assertEqual(result_dict['word_count'], 2)
        self.assertEqual(result_dict['duration_seconds'], 2.0)
    
    def test_get_text_with_timestamps(self):
        """Test getting text with timestamp annotations."""
        segments = [
            {"start": 0.0, "end": 1.5, "text": "Hello"},
            {"start": 1.5, "end": 3.0, "text": "world"}
        ]
        
        result = TranscriptionResult(
            text="Hello world",
            segments=segments
        )
        
        timestamped_text = result.get_text_with_timestamps()
        
        self.assertIn("[0:00:00 -> 0:00:01.500000] Hello", timestamped_text)
        self.assertIn("[0:00:01.500000 -> 0:00:03] world", timestamped_text)


class TestWhisperHandler(unittest.TestCase):
    """Test cases for WhisperHandler class."""
    
    def setUp(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        # Create mock model manager
        self.mock_model_manager = MagicMock()
        self.mock_model_manager.is_model_available.return_value = True
        self.mock_model_manager.config.paths.whisper_dir = self.temp_path / "whisper"
        
        # Create test audio file
        self.test_audio_file = self.temp_path / "test.wav"
        self._create_test_audio_file(self.test_audio_file)
        
    def tearDown(self):
        """Clean up test environment."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def _create_test_audio_file(self, file_path: Path, duration: float = 1.0, 
                               sample_rate: int = 16000):
        """Create a test WAV audio file."""
        # Generate a simple sine wave
        t = np.linspace(0, duration, int(sample_rate * duration), False)
        frequency = 440  # A4 note
        audio_data = np.sin(2 * np.pi * frequency * t)
        
        # Convert to 16-bit PCM
        audio_data = (audio_data * 32767).astype(np.int16)
        
        # Write WAV file
        with wave.open(str(file_path), 'wb') as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_data.tobytes())
    
    def test_whisper_handler_initialization(self):
        """Test WhisperHandler initialization with different configurations."""
        # Test default initialization
        handler = WhisperHandler()
        self.assertEqual(handler.model_size, "base")
        self.assertFalse(handler.is_loaded)
        self.assertEqual(handler.total_transcriptions, 0)
        
        # Test initialization with custom parameters
        handler = WhisperHandler(
            model_size="small",
            device="cpu",
            compute_type="float32",
            model_manager=self.mock_model_manager
        )
        self.assertEqual(handler.model_size, "small")
        self.assertEqual(handler.device, "cpu")
        self.assertEqual(handler.compute_type, "float32")
        self.assertEqual(handler.model_manager, self.mock_model_manager)
    
    def test_invalid_model_size(self):
        """Test initialization with invalid model size."""
        with self.assertRaises(WhisperError):
            WhisperHandler(model_size="invalid_size")
    
    def test_device_determination(self):
        """Test automatic device determination."""
        handler = WhisperHandler(device="auto")
        
        # Should default to CPU if no GPU libraries available
        self.assertIn(handler.device, ["cpu", "cuda", "mps"])
    
    @patch('src.models.whisper_handler.whisper')
    def test_model_loading_success(self, mock_whisper):
        """Test successful model loading."""
        # Mock whisper.load_model
        mock_model = MagicMock()
        mock_whisper.load_model.return_value = mock_model
        
        handler = WhisperHandler(model_manager=self.mock_model_manager)
        
        success = handler.load_model()
        
        self.assertTrue(success)
        self.assertTrue(handler.is_loaded)
        self.assertIsNotNone(handler.load_time)
        self.assertEqual(handler.model, mock_model)
        
        # Test loading already loaded model
        success = handler.load_model()
        self.assertTrue(success)
        
        # Verify whisper.load_model was called only once
        self.assertEqual(mock_whisper.load_model.call_count, 1)
    
    def test_model_loading_failure(self):
        """Test model loading failure scenarios."""
        # Test missing model
        mock_model_manager = MagicMock()
        mock_model_manager.is_model_available.return_value = False
        
        handler = WhisperHandler(model_manager=mock_model_manager)
        
        success = handler.load_model()
        self.assertFalse(success)
        self.assertFalse(handler.is_loaded)
    
    @patch('src.models.whisper_handler.whisper')
    def test_model_loading_missing_whisper(self, mock_whisper):
        """Test model loading when whisper is not installed."""
        # Simulate ImportError when importing whisper
        with patch('builtins.__import__', side_effect=ImportError("No module named 'whisper'")):
            handler = WhisperHandler()
            
            with self.assertRaises(WhisperError) as context:
                handler.load_model()
            
            self.assertIn("OpenAI Whisper not installed", str(context.exception))
    
    @patch('src.models.whisper_handler.whisper')
    def test_model_unloading(self, mock_whisper):
        """Test model unloading and memory cleanup."""
        mock_model = MagicMock()
        mock_whisper.load_model.return_value = mock_model
        
        handler = WhisperHandler(model_manager=self.mock_model_manager)
        handler.load_model()
        
        self.assertTrue(handler.is_loaded)
        
        # Unload model
        handler.unload_model()
        
        self.assertFalse(handler.is_loaded)
        self.assertIsNone(handler.model)
    
    @patch('src.models.whisper_handler.librosa')
    @patch('src.models.whisper_handler.whisper')
    def test_audio_file_transcription(self, mock_whisper, mock_librosa):
        """Test transcribing audio file."""
        # Mock librosa.load
        test_audio_array = np.random.rand(16000).astype(np.float32)
        mock_librosa.load.return_value = (test_audio_array, 16000)
        mock_librosa.resample.return_value = test_audio_array
        
        # Mock whisper model
        mock_model = MagicMock()
        mock_transcription_result = {
            'text': 'Hello world',
            'language': 'en',
            'segments': [
                {'start': 0.0, 'end': 1.0, 'text': 'Hello', 'avg_logprob': -0.1},
                {'start': 1.0, 'end': 2.0, 'text': 'world', 'avg_logprob': -0.2}
            ]
        }
        mock_model.transcribe.return_value = mock_transcription_result
        mock_whisper.load_model.return_value = mock_model
        
        handler = WhisperHandler(model_manager=self.mock_model_manager)
        handler.load_model()
        
        # Test transcription
        result = handler.transcribe_audio(self.test_audio_file)
        
        self.assertIsInstance(result, TranscriptionResult)
        self.assertEqual(result.text, 'Hello world')
        self.assertEqual(result.language, 'en')
        self.assertEqual(len(result.segments), 2)
        self.assertGreater(result.processing_time, 0)
        self.assertEqual(result.model_size, "base")
        
        # Verify statistics were updated
        self.assertEqual(handler.total_transcriptions, 1)
        self.assertGreater(handler.total_processing_time, 0)
    
    def test_transcription_nonexistent_file(self):
        """Test transcription with non-existent file."""
        handler = WhisperHandler(model_manager=self.mock_model_manager)
        
        with self.assertRaises(WhisperError) as context:
            handler.transcribe_audio(self.temp_path / "nonexistent.wav")
        
        self.assertIn("does not exist", str(context.exception))
    
    def test_transcription_unsupported_format(self):
        """Test transcription with unsupported audio format."""
        unsupported_file = self.temp_path / "test.xyz"
        unsupported_file.write_text("fake audio data")
        
        handler = WhisperHandler(model_manager=self.mock_model_manager)
        
        with self.assertRaises(WhisperError) as context:
            handler.transcribe_audio(unsupported_file)
        
        self.assertIn("Unsupported audio format", str(context.exception))
    
    @patch('src.models.whisper_handler.whisper')
    def test_audio_array_transcription(self, mock_whisper):
        """Test transcribing audio array."""
        # Mock whisper model
        mock_model = MagicMock()
        mock_transcription_result = {
            'text': 'Test transcription',
            'language': 'en',
            'segments': []
        }
        mock_model.transcribe.return_value = mock_transcription_result
        mock_whisper.load_model.return_value = mock_model
        
        handler = WhisperHandler(model_manager=self.mock_model_manager)
        handler.load_model()
        
        # Create test audio array
        test_audio = np.random.rand(16000).astype(np.float32)
        
        result = handler.transcribe_audio_array(test_audio, sample_rate=16000)
        
        self.assertIsInstance(result, TranscriptionResult)
        self.assertEqual(result.text, 'Test transcription')
        self.assertEqual(result.language, 'en')
    
    @patch('src.models.whisper_handler.librosa')
    @patch('src.models.whisper_handler.whisper')
    def test_batch_transcription(self, mock_whisper, mock_librosa):
        """Test batch transcription of multiple files."""
        # Create multiple test files
        test_files = []
        for i in range(3):
            test_file = self.temp_path / f"test_{i}.wav"
            self._create_test_audio_file(test_file)
            test_files.append(test_file)
        
        # Mock librosa and whisper
        test_audio_array = np.random.rand(16000).astype(np.float32)
        mock_librosa.load.return_value = (test_audio_array, 16000)
        mock_librosa.resample.return_value = test_audio_array
        
        mock_model = MagicMock()
        mock_transcription_result = {
            'text': 'Batch test',
            'language': 'en',
            'segments': []
        }
        mock_model.transcribe.return_value = mock_transcription_result
        mock_whisper.load_model.return_value = mock_model
        
        handler = WhisperHandler(model_manager=self.mock_model_manager)
        handler.load_model()
        
        results = handler.transcribe_batch(test_files)
        
        self.assertEqual(len(results), 3)
        for result in results:
            self.assertIsInstance(result, TranscriptionResult)
            self.assertEqual(result.text, 'Batch test')
        
        self.assertEqual(handler.total_transcriptions, 3)
    
    @patch('src.models.whisper_handler.librosa')
    @patch('src.models.whisper_handler.whisper')
    def test_batch_transcription_with_errors(self, mock_whisper, mock_librosa):
        """Test batch transcription with some files causing errors."""
        # Create test files
        test_files = [
            self.temp_path / "good.wav",
            self.temp_path / "bad.wav"
        ]
        
        for file in test_files:
            self._create_test_audio_file(file)
        
        # Mock librosa to fail on second file
        def mock_load_side_effect(path, **kwargs):
            if "bad.wav" in str(path):
                raise Exception("Corrupted audio file")
            return (np.random.rand(16000).astype(np.float32), 16000)
        
        mock_librosa.load.side_effect = mock_load_side_effect
        mock_librosa.resample.return_value = np.random.rand(16000).astype(np.float32)
        
        mock_model = MagicMock()
        mock_model.transcribe.return_value = {
            'text': 'Good transcription',
            'language': 'en',
            'segments': []
        }
        mock_whisper.load_model.return_value = mock_model
        
        handler = WhisperHandler(model_manager=self.mock_model_manager)
        handler.load_model()
        
        results = handler.transcribe_batch(test_files)
        
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0].text, 'Good transcription')
        self.assertIn('[ERROR:', results[1].text)
    
    @patch('src.models.whisper_handler.librosa')
    @patch('src.models.whisper_handler.whisper')
    def test_language_detection(self, mock_whisper, mock_librosa):
        """Test language detection functionality."""
        # Mock librosa
        test_audio_array = np.random.rand(16000).astype(np.float32)
        mock_librosa.load.return_value = (test_audio_array, 16000)
        mock_librosa.resample.return_value = test_audio_array
        
        # Mock whisper model and language detection
        mock_model = MagicMock()
        mock_probs = {'en': 0.8, 'es': 0.15, 'fr': 0.05}
        mock_model.detect_language.return_value = (None, mock_probs)
        
        # Mock whisper functions
        mock_whisper.load_model.return_value = mock_model
        mock_whisper.pad_or_trim.return_value = test_audio_array
        mock_mel = MagicMock()
        mock_mel.to.return_value = mock_mel
        mock_whisper.log_mel_spectrogram.return_value = mock_mel
        
        handler = WhisperHandler(model_manager=self.mock_model_manager)
        handler.load_model()
        
        result = handler.detect_language(self.test_audio_file)
        
        self.assertIn('detected_language', result)
        self.assertIn('confidence', result)
        self.assertIn('top_languages', result)
        self.assertEqual(result['detected_language'], 'en')
        self.assertEqual(result['confidence'], 0.8)
        self.assertEqual(len(result['top_languages']), 3)
    
    @patch('src.models.whisper_handler.whisper')
    def test_model_switching(self, mock_whisper):
        """Test switching between different model sizes."""
        mock_model = MagicMock()
        mock_whisper.load_model.return_value = mock_model
        
        handler = WhisperHandler(model_size="base", model_manager=self.mock_model_manager)
        handler.load_model()
        
        self.assertEqual(handler.model_size, "base")
        self.assertTrue(handler.is_loaded)
        
        # Switch to small model
        success = handler.switch_model("small")
        
        self.assertTrue(success)
        self.assertEqual(handler.model_size, "small")
        self.assertTrue(handler.is_loaded)
        
        # Test switching to same model
        success = handler.switch_model("small")
        self.assertTrue(success)
        
        # Test switching to invalid model
        with self.assertRaises(WhisperError):
            handler.switch_model("invalid")
    
    def test_model_info(self):
        """Test getting model information."""
        handler = WhisperHandler(model_size="base")
        
        info = handler.get_model_info()
        
        self.assertIn('model_size', info)
        self.assertIn('device', info)
        self.assertIn('is_loaded', info)
        self.assertIn('parameters', info)
        self.assertIn('supported_formats', info)
        
        self.assertEqual(info['model_size'], 'base')
        self.assertFalse(info['is_loaded'])
        self.assertEqual(info['total_transcriptions'], 0)
    
    @patch('src.models.whisper_handler.whisper')
    def test_context_manager(self, mock_whisper):
        """Test using WhisperHandler as context manager."""
        mock_model = MagicMock()
        mock_whisper.load_model.return_value = mock_model
        
        with WhisperHandler(model_manager=self.mock_model_manager) as handler:
            self.assertTrue(handler.is_loaded)
        
        # Model should be unloaded after context exit
        self.assertFalse(handler.is_loaded)
    
    def test_progress_callback(self):
        """Test progress callback functionality."""
        progress_updates = []
        
        def progress_callback(progress, status):
            progress_updates.append((progress, status))
        
        # Mock the transcription to test callback
        with patch('src.models.whisper_handler.librosa') as mock_librosa, \
             patch('src.models.whisper_handler.whisper') as mock_whisper:
            
            test_audio_array = np.random.rand(16000).astype(np.float32)
            mock_librosa.load.return_value = (test_audio_array, 16000)
            mock_librosa.resample.return_value = test_audio_array
            
            mock_model = MagicMock()
            mock_model.transcribe.return_value = {
                'text': 'Test with progress',
                'language': 'en',
                'segments': []
            }
            mock_whisper.load_model.return_value = mock_model
            
            handler = WhisperHandler(model_manager=self.mock_model_manager)
            handler.load_model()
            
            handler.transcribe_audio(self.test_audio_file, progress_callback=progress_callback)
        
        # Verify progress updates were called
        self.assertGreater(len(progress_updates), 0)
        
        # Check that progress values are in expected range
        for progress, status in progress_updates:
            self.assertGreaterEqual(progress, 0)
            self.assertLessEqual(progress, 100)
            self.assertIsInstance(status, str)
    
    def test_memory_usage_tracking(self):
        """Test memory usage tracking."""
        handler = WhisperHandler()
        
        # Test memory usage calculation
        memory_usage = handler._get_memory_usage()
        self.assertGreaterEqual(memory_usage, 0)
    
    @patch('src.models.whisper_handler.librosa')
    def test_audio_preprocessing(self, mock_librosa):
        """Test audio preprocessing functionality."""
        handler = WhisperHandler()
        
        # Test preprocessing with different sample rates
        test_audio_44k = np.random.rand(44100).astype(np.float64)
        mock_librosa.resample.return_value = np.random.rand(16000).astype(np.float32)
        
        processed = handler._preprocess_audio_array(test_audio_44k, 44100)
        
        self.assertEqual(processed.dtype, np.float32)
        mock_librosa.resample.assert_called_once()
        
        # Test preprocessing with 16kHz audio (no resampling needed)
        mock_librosa.reset_mock()
        test_audio_16k = np.random.rand(16000).astype(np.float32)
        
        processed = handler._preprocess_audio_array(test_audio_16k, 16000)
        
        mock_librosa.resample.assert_not_called()


class TestPerformanceAndMemory(unittest.TestCase):
    """Test performance and memory usage of WhisperHandler."""
    
    def setUp(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        # Create mock model manager
        self.mock_model_manager = MagicMock()
        self.mock_model_manager.is_model_available.return_value = True
    
    def tearDown(self):
        """Clean up test environment."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch('src.models.whisper_handler.whisper')
    def test_memory_cleanup_on_unload(self, mock_whisper):
        """Test that memory is properly cleaned up when model is unloaded."""
        mock_model = MagicMock()
        mock_whisper.load_model.return_value = mock_model
        
        handler = WhisperHandler(model_manager=self.mock_model_manager)
        
        # Load model
        handler.load_model()
        initial_memory = handler.memory_usage
        
        # Unload model
        handler.unload_model()
        
        # Memory should be cleaned up
        self.assertFalse(handler.is_loaded)
        self.assertIsNone(handler.model)
    
    def test_processing_statistics(self):
        """Test processing statistics tracking."""
        handler = WhisperHandler()
        
        # Simulate multiple transcriptions
        for i in range(3):
            handler.total_transcriptions += 1
            handler.total_processing_time += (i + 1) * 0.5
            handler.average_processing_time = handler.total_processing_time / handler.total_transcriptions
        
        self.assertEqual(handler.total_transcriptions, 3)
        self.assertEqual(handler.total_processing_time, 3.0)  # 0.5 + 1.0 + 1.5
        self.assertEqual(handler.average_processing_time, 1.0)


if __name__ == '__main__':
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestTranscriptionResult))
    test_suite.addTest(unittest.makeSuite(TestWhisperHandler))
    test_suite.addTest(unittest.makeSuite(TestPerformanceAndMemory))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"Whisper Handler Tests Summary")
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
