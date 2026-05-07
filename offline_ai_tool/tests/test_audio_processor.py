"""Comprehensive unit tests for the AudioProcessor class.

This module contains extensive tests for:
- Real-time processing simulation
- File processing with various formats
- Audio preprocessing validation
- Queue management testing
- Performance benchmarking
- Error handling and recovery
- Device management
- Threading and synchronization
"""

import unittest
import tempfile
import threading
import time
import queue
from unittest.mock import Mock, patch, MagicMock, call
from pathlib import Path
import numpy as np
import wave
import struct
from datetime import datetime

# Import modules
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.audio_processor import (
    AudioProcessor, AudioProcessorError, ProcessingState, AudioChunk
)
from src.models.whisper_handler import WhisperHandler, TranscriptionResult
from src.config.settings import Settings


class TestAudioChunk(unittest.TestCase):
    """Test cases for AudioChunk class."""
    
    def test_audio_chunk_creation(self):
        """Test creating AudioChunk with metadata."""
        audio_data = np.random.rand(1024).astype(np.float32)
        timestamp = datetime.now()
        
        chunk = AudioChunk(
            data=audio_data,
            timestamp=timestamp,
            sample_rate=16000,
            chunk_id=42
        )
        
        self.assertEqual(chunk.chunk_id, 42)
        self.assertEqual(chunk.sample_rate, 16000)
        self.assertEqual(chunk.timestamp, timestamp)
        self.assertAlmostEqual(chunk.duration, 1024 / 16000, places=4)
        self.assertGreater(chunk.rms_level, 0)
        np.testing.assert_array_equal(chunk.data, audio_data)
    
    def test_audio_chunk_to_dict(self):
        """Test converting AudioChunk to dictionary."""
        audio_data = np.random.rand(512).astype(np.float32)
        chunk = AudioChunk(audio_data, datetime.now(), 16000, 1)
        
        chunk_dict = chunk.to_dict()
        
        self.assertIn('chunk_id', chunk_dict)
        self.assertIn('timestamp', chunk_dict)
        self.assertIn('duration', chunk_dict)
        self.assertIn('sample_rate', chunk_dict)
        self.assertIn('rms_level', chunk_dict)
        self.assertIn('data_shape', chunk_dict)
        
        self.assertEqual(chunk_dict['chunk_id'], 1)
        self.assertEqual(chunk_dict['sample_rate'], 16000)
        self.assertEqual(chunk_dict['data_shape'], (512,))


class TestAudioProcessor(unittest.TestCase):
    """Test cases for AudioProcessor class."""
    
    def setUp(self):
        """Set up test fixtures before each test method."""
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        # Create mock WhisperHandler
        self.mock_whisper = MagicMock(spec=WhisperHandler)
        self.mock_whisper.transcribe_audio_array.return_value = TranscriptionResult(
            text="Test transcription",
            language="en",
            confidence=0.95
        )
        
        # Create mock Settings
        self.mock_settings = MagicMock(spec=Settings)
        
        # Create test audio file
        self.test_audio_file = self.temp_path / "test.wav"
        self._create_test_audio_file(self.test_audio_file)
        
    def tearDown(self):
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def _create_test_audio_file(self, file_path: Path, duration: float = 1.0):
        """Create a test WAV audio file."""
        sample_rate = 16000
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
    
    def test_audio_processor_initialization(self):
        """Test AudioProcessor initialization with various configurations."""
        # Test default initialization
        processor = AudioProcessor()
        self.assertEqual(processor.state, ProcessingState.IDLE)
        self.assertFalse(processor.is_recording)
        self.assertFalse(processor.is_processing)
        self.assertEqual(processor.sample_rate, AudioProcessor.DEFAULT_SAMPLE_RATE)
        
        # Test initialization with WhisperHandler
        processor = AudioProcessor(whisper_handler=self.mock_whisper)
        self.assertEqual(processor.whisper_handler, self.mock_whisper)
        
        # Test initialization with Settings
        processor = AudioProcessor(settings=self.mock_settings)
        self.assertEqual(processor.settings, self.mock_settings)
    
    @patch('src.core.audio_processor.pyaudio.PyAudio')
    def test_initialize_audio_system(self, mock_pyaudio):
        """Test audio system initialization."""
        # Mock PyAudio
        mock_audio = MagicMock()
        mock_pyaudio.return_value = mock_audio
        mock_audio.get_default_input_device_info.return_value = {
            'index': 0,
            'name': 'Test Microphone',
            'defaultSampleRate': 44100.0
        }
        
        processor = AudioProcessor()
        success = processor.initialize_audio_system()
        
        self.assertTrue(success)
        self.assertIsNotNone(processor.audio)
        self.assertEqual(processor.input_device_index, 0)
        mock_pyaudio.assert_called_once()
    
    @patch('src.core.audio_processor.pyaudio.PyAudio')
    def test_get_audio_devices(self, mock_pyaudio):
        """Test getting available audio devices."""
        # Mock PyAudio
        mock_audio = MagicMock()
        mock_pyaudio.return_value = mock_audio
        mock_audio.get_device_count.return_value = 3
        
        # Mock device info
        device_infos = [
            {'name': 'Device 0', 'maxInputChannels': 2, 'defaultSampleRate': 44100.0},
            {'name': 'Device 1', 'maxInputChannels': 0, 'defaultSampleRate': 44100.0},  # Output only
            {'name': 'Device 2', 'maxInputChannels': 1, 'defaultSampleRate': 48000.0}
        ]
        
        mock_audio.get_device_info_by_index.side_effect = device_infos
        mock_audio.get_default_input_device_info.return_value = device_infos[0]
        
        processor = AudioProcessor()
        devices = processor.get_audio_devices()
        
        # Should only return input devices (devices 0 and 2)
        self.assertEqual(len(devices), 2)
        self.assertEqual(devices[0]['name'], 'Device 0')
        self.assertEqual(devices[1]['name'], 'Device 2')
        self.assertTrue(devices[0]['is_default'])
        self.assertFalse(devices[1]['is_default'])
    
    @patch('src.core.audio_processor.pyaudio.PyAudio')
    def test_set_input_device(self, mock_pyaudio):
        """Test setting input device."""
        # Mock PyAudio
        mock_audio = MagicMock()
        mock_pyaudio.return_value = mock_audio
        mock_audio.get_device_info_by_index.return_value = {
            'name': 'New Device',
            'maxInputChannels': 2
        }
        
        processor = AudioProcessor()
        processor.audio = mock_audio
        
        success = processor.set_input_device(1)
        
        self.assertTrue(success)
        self.assertEqual(processor.input_device_index, 1)
    
    def test_audio_preprocessing(self):
        """Test audio preprocessing functionality."""
        processor = AudioProcessor()
        
        # Create test audio with some noise
        audio_data = np.random.rand(16000).astype(np.float32) * 0.1  # Low level noise
        audio_data[8000:12000] += np.sin(2 * np.pi * 440 * np.linspace(0, 0.25, 4000))  # Add signal
        
        # Test preprocessing
        with patch.object(processor, '_apply_highpass_filter', return_value=audio_data) as mock_filter, \
             patch.object(processor, '_apply_noise_reduction', return_value=audio_data) as mock_noise, \
             patch.object(processor, '_normalize_audio', return_value=audio_data) as mock_normalize:
            
            processed = processor.preprocess_audio(audio_data)
            
            mock_filter.assert_called_once()
            mock_noise.assert_called_once()
            mock_normalize.assert_called_once()
            np.testing.assert_array_equal(processed, audio_data)
    
    def test_highpass_filter(self):
        """Test high-pass filter application."""
        processor = AudioProcessor()
        
        # Create test signal with low and high frequency components
        t = np.linspace(0, 1, 16000, False)
        low_freq = np.sin(2 * np.pi * 50 * t)  # 50 Hz (should be filtered)
        high_freq = np.sin(2 * np.pi * 1000 * t)  # 1000 Hz (should pass)
        audio_data = (low_freq + high_freq).astype(np.float32)
        
        filtered = processor._apply_highpass_filter(audio_data, cutoff=100.0)
        
        self.assertEqual(filtered.shape, audio_data.shape)
        self.assertEqual(filtered.dtype, np.float32)
        
        # High-pass filter should reduce low frequency content
        # This is a basic test - in practice you'd use FFT to verify frequency response
        self.assertIsInstance(filtered, np.ndarray)
    
    @patch('src.core.audio_processor.AudioUtils')
    def test_noise_reduction(self, mock_audio_utils):
        """Test noise reduction functionality."""
        processor = AudioProcessor()
        audio_data = np.random.rand(16000).astype(np.float32)
        
        mock_audio_utils.reduce_noise_spectral_gating.return_value = audio_data * 0.5
        
        result = processor._apply_noise_reduction(audio_data)
        
        mock_audio_utils.reduce_noise_spectral_gating.assert_called_once_with(
            audio_data, processor.sample_rate
        )
        np.testing.assert_array_equal(result, audio_data * 0.5)
    
    @patch('src.core.audio_processor.AudioUtils')
    def test_audio_normalization(self, mock_audio_utils):
        """Test audio normalization."""
        processor = AudioProcessor()
        audio_data = np.random.rand(16000).astype(np.float32) * 2.0  # Loud audio
        
        mock_audio_utils.normalize_audio.return_value = audio_data / 2.0
        
        result = processor._normalize_audio(audio_data)
        
        mock_audio_utils.normalize_audio.assert_called_once_with(audio_data)
        np.testing.assert_array_equal(result, audio_data / 2.0)
    
    @patch('src.core.audio_processor.librosa')
    @patch('src.core.audio_processor.Validation')
    def test_process_audio_file(self, mock_validation, mock_librosa):
        """Test processing audio file."""
        # Mock validation
        mock_validation_result = MagicMock()
        mock_validation_result.is_valid = True
        mock_validation.validate_audio_file.return_value = mock_validation_result
        
        # Mock librosa
        test_audio = np.random.rand(16000).astype(np.float32)
        mock_librosa.load.return_value = (test_audio, 16000)
        
        processor = AudioProcessor(whisper_handler=self.mock_whisper)
        
        # Test with progress callback
        progress_calls = []
        def progress_callback(progress, status):
            progress_calls.append((progress, status))
        
        result = processor.process_audio_file(
            self.test_audio_file,
            preprocess=True,
            progress_callback=progress_callback
        )
        
        self.assertIsInstance(result, TranscriptionResult)
        self.assertEqual(result.text, "Test transcription")
        
        # Verify progress callbacks were called
        self.assertGreater(len(progress_calls), 0)
        self.assertEqual(progress_calls[0][0], 0)  # Started at 0%
        self.assertEqual(progress_calls[-1][0], 100)  # Ended at 100%
        
        # Verify Whisper was called
        self.mock_whisper.transcribe_audio_array.assert_called_once()
    
    @patch('src.core.audio_processor.Validation')
    def test_process_audio_file_invalid(self, mock_validation):
        """Test processing invalid audio file."""
        # Mock validation failure
        mock_validation_result = MagicMock()
        mock_validation_result.is_valid = False
        mock_validation_result.message = "Invalid file format"
        mock_validation.validate_audio_file.return_value = mock_validation_result
        
        processor = AudioProcessor(whisper_handler=self.mock_whisper)
        
        with self.assertRaises(AudioProcessorError) as context:
            processor.process_audio_file(self.test_audio_file)
        
        self.assertIn("Invalid audio file", str(context.exception))
    
    def test_process_audio_file_no_whisper(self):
        """Test processing audio file without WhisperHandler."""
        processor = AudioProcessor()  # No whisper handler
        
        with self.assertRaises(AudioProcessorError) as context:
            processor.process_audio_file(self.test_audio_file)
        
        self.assertIn("No Whisper handler available", str(context.exception))
    
    @patch('src.core.audio_processor.pyaudio.PyAudio')
    def test_start_stop_real_time_processing(self, mock_pyaudio):
        """Test starting and stopping real-time processing."""
        # Mock PyAudio
        mock_audio = MagicMock()
        mock_pyaudio.return_value = mock_audio
        mock_audio.get_default_input_device_info.return_value = {
            'index': 0, 'name': 'Test Mic', 'defaultSampleRate': 44100.0
        }
        
        processor = AudioProcessor(whisper_handler=self.mock_whisper)
        
        # Test start
        success = processor.start_real_time_processing()
        self.assertTrue(success)
        self.assertTrue(processor.is_recording)
        self.assertTrue(processor.is_processing)
        self.assertEqual(processor.state, ProcessingState.RECORDING)
        
        # Wait a bit for threads to start
        time.sleep(0.1)
        
        # Test stop
        success = processor.stop_real_time_processing()
        self.assertTrue(success)
        self.assertFalse(processor.is_recording)
        self.assertFalse(processor.is_processing)
        self.assertEqual(processor.state, ProcessingState.IDLE)
    
    def test_start_real_time_processing_no_whisper(self):
        """Test starting real-time processing without WhisperHandler."""
        processor = AudioProcessor()  # No whisper handler
        
        success = processor.start_real_time_processing()
        self.assertFalse(success)
    
    def test_pause_resume_processing(self):
        """Test pausing and resuming processing."""
        processor = AudioProcessor()
        processor.state = ProcessingState.RECORDING
        
        # Test pause
        success = processor.pause_processing()
        self.assertTrue(success)
        self.assertEqual(processor.state, ProcessingState.PAUSED)
        
        # Test resume
        success = processor.resume_processing()
        self.assertTrue(success)
        self.assertEqual(processor.state, ProcessingState.RECORDING)
    
    def test_audio_callback(self):
        """Test audio callback functionality."""
        processor = AudioProcessor()
        processor.state = ProcessingState.RECORDING
        
        # Create test audio data
        test_data = np.random.rand(1024).astype(np.float32).tobytes()
        
        # Call audio callback
        result = processor._audio_callback(test_data, 1024, None, None)
        
        # Should return continue signal
        self.assertEqual(result[1], processor.audio.paContinue if hasattr(processor, 'audio') else 0)
        
        # Should increment chunk counter
        self.assertEqual(processor.total_chunks_processed, 1)
        self.assertIsNotNone(processor.last_activity_time)
    
    def test_processing_statistics(self):
        """Test processing statistics tracking."""
        processor = AudioProcessor()
        
        # Simulate some processing
        processor.total_chunks_processed = 10
        processor.total_processing_time = 5.0
        processor.average_processing_time = 0.5
        
        stats = processor.get_processing_stats()
        
        self.assertIn('state', stats)
        self.assertIn('total_chunks_processed', stats)
        self.assertIn('total_processing_time', stats)
        self.assertIn('average_processing_time', stats)
        self.assertIn('sample_rate', stats)
        
        self.assertEqual(stats['total_chunks_processed'], 10)
        self.assertEqual(stats['total_processing_time'], 5.0)
        self.assertEqual(stats['average_processing_time'], 0.5)
    
    def test_queue_management(self):
        """Test audio queue management."""
        processor = AudioProcessor()
        
        # Test queue clearing
        processor._clear_queues()
        self.assertEqual(processor.audio_queue.qsize(), 0)
        self.assertEqual(processor.result_queue.qsize(), 0)
        
        # Test queue operations
        test_chunk = AudioChunk(
            np.random.rand(1024).astype(np.float32),
            datetime.now(),
            16000,
            1
        )
        
        processor.audio_queue.put(test_chunk)
        self.assertEqual(processor.audio_queue.qsize(), 1)
        
        processor._clear_queues()
        self.assertEqual(processor.audio_queue.qsize(), 0)
    
    def test_error_handling(self):
        """Test error handling mechanisms."""
        processor = AudioProcessor()
        
        # Test error callback
        error_calls = []
        def error_callback(error):
            error_calls.append(error)
        
        processor.error_callback = error_callback
        
        test_error = Exception("Test error")
        processor._handle_error(test_error)
        
        self.assertEqual(processor.state, ProcessingState.ERROR)
        self.assertEqual(len(error_calls), 1)
        self.assertEqual(error_calls[0], test_error)
    
    def test_state_management(self):
        """Test processing state management."""
        processor = AudioProcessor()
        
        # Test state callback
        state_changes = []
        def state_callback(old_state, new_state):
            state_changes.append((old_state, new_state))
        
        processor.state_callback = state_callback
        
        # Change state
        processor._set_state(ProcessingState.RECORDING)
        
        self.assertEqual(processor.state, ProcessingState.RECORDING)
        self.assertEqual(len(state_changes), 1)
        self.assertEqual(state_changes[0], (ProcessingState.IDLE, ProcessingState.RECORDING))
    
    def test_context_manager(self):
        """Test using AudioProcessor as context manager."""
        with patch('src.core.audio_processor.pyaudio.PyAudio') as mock_pyaudio:
            mock_audio = MagicMock()
            mock_pyaudio.return_value = mock_audio
            mock_audio.get_default_input_device_info.return_value = {
                'index': 0, 'name': 'Test', 'defaultSampleRate': 44100.0
            }
            
            with AudioProcessor() as processor:
                self.assertIsNotNone(processor.audio)
            
            # Audio should be terminated after context exit
            mock_audio.terminate.assert_called_once()
    
    def test_cleanup(self):
        """Test resource cleanup."""
        processor = AudioProcessor()
        
        # Simulate some state
        processor.audio_buffer.extend([1, 2, 3, 4, 5])
        processor.speech_buffer = [1, 2, 3]
        
        processor.cleanup()
        
        self.assertEqual(len(processor.audio_buffer), 0)
        self.assertEqual(len(processor.speech_buffer), 0)


class TestPerformanceBenchmarking(unittest.TestCase):
    """Test performance and benchmarking of AudioProcessor."""
    
    def setUp(self):
        """Set up performance test environment."""
        self.mock_whisper = MagicMock(spec=WhisperHandler)
        self.mock_whisper.transcribe_audio_array.return_value = TranscriptionResult(
            text="Performance test",
            language="en",
            confidence=0.9
        )
    
    def test_processing_performance(self):
        """Test processing performance metrics."""
        processor = AudioProcessor(whisper_handler=self.mock_whisper)
        
        # Simulate processing multiple chunks
        start_time = time.time()
        
        for i in range(5):
            audio_data = np.random.rand(8000).astype(np.float32)  # 0.5 seconds
            processor._process_accumulated_audio(audio_data)
        
        total_time = time.time() - start_time
        
        # Verify statistics were updated
        self.assertGreater(processor.total_processing_time, 0)
        self.assertEqual(processor.mock_whisper.transcribe_audio_array.call_count, 5)
        
        # Performance should be reasonable (this is a rough check)
        self.assertLess(total_time, 10.0)  # Should complete in under 10 seconds
    
    def test_memory_usage_monitoring(self):
        """Test memory usage tracking."""
        processor = AudioProcessor()
        
        # Add data to buffers
        large_data = np.random.rand(100000).astype(np.float32)
        processor.audio_buffer.extend(large_data)
        
        stats = processor.get_processing_stats()
        
        # Buffer size should be tracked
        self.assertGreater(stats['buffer_size'], 0)
        self.assertIn('audio_queue_size', stats)
    
    def test_concurrent_processing(self):
        """Test concurrent processing capabilities."""
        processor = AudioProcessor(whisper_handler=self.mock_whisper)
        
        # Test thread safety of statistics updates
        def update_stats():
            for _ in range(10):
                processor.total_chunks_processed += 1
                processor.total_processing_time += 0.1
                time.sleep(0.01)
        
        threads = []
        for _ in range(3):
            thread = threading.Thread(target=update_stats)
            threads.append(thread)
            thread.start()
        
        for thread in threads:
            thread.join()
        
        # All updates should be reflected
        self.assertEqual(processor.total_chunks_processed, 30)
        self.assertAlmostEqual(processor.total_processing_time, 3.0, places=1)


if __name__ == '__main__':
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestAudioChunk))
    test_suite.addTest(unittest.makeSuite(TestAudioProcessor))
    test_suite.addTest(unittest.makeSuite(TestPerformanceBenchmarking))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"Audio Processor Tests Summary")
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
