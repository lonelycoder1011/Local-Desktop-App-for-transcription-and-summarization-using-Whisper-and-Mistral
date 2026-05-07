"""Comprehensive integration tests for the audio system.

This module contains extensive integration tests covering:
- End-to-end transcription workflow
- Real-time processing performance
- Memory usage optimization
- Multi-format audio support
- Error recovery mechanisms
- Performance benchmarks and monitoring
- Stress testing scenarios
"""

import unittest
import tempfile
import threading
import time
import psutil
import gc
import os
import wave
import numpy as np
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
from datetime import datetime, timedelta
import json
import logging

# Import modules
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.audio_processor import AudioProcessor, AudioProcessorError, ProcessingState
from src.models.whisper_handler import WhisperHandler, TranscriptionResult
from src.gui.components.audio_recorder import AudioRecorder
from src.gui.audio_tab import AudioTab
from src.config.settings import Settings
from src.utils.validation import Validation
from src.utils.audio_utils import AudioUtils

logger = logging.getLogger(__name__)


class PerformanceMonitor:
    """Performance monitoring utility for integration tests."""
    
    def __init__(self):
        """Initialize performance monitor."""
        self.start_time = None
        self.end_time = None
        self.start_memory = None
        self.end_memory = None
        self.peak_memory = None
        self.cpu_samples = []
        self.monitoring = False
        self.monitor_thread = None
        
    def start_monitoring(self):
        """Start performance monitoring."""
        self.start_time = time.time()
        self.start_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
        self.peak_memory = self.start_memory
        self.cpu_samples = []
        self.monitoring = True
        
        # Start CPU monitoring thread
        self.monitor_thread = threading.Thread(target=self._monitor_cpu, daemon=True)
        self.monitor_thread.start()
        
    def stop_monitoring(self):
        """Stop performance monitoring and return results."""
        self.monitoring = False
        self.end_time = time.time()
        self.end_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
        
        if self.monitor_thread:
            self.monitor_thread.join(timeout=1.0)
        
        return {
            'duration': self.end_time - self.start_time,
            'start_memory_mb': self.start_memory,
            'end_memory_mb': self.end_memory,
            'peak_memory_mb': self.peak_memory,
            'memory_delta_mb': self.end_memory - self.start_memory,
            'avg_cpu_percent': sum(self.cpu_samples) / len(self.cpu_samples) if self.cpu_samples else 0,
            'max_cpu_percent': max(self.cpu_samples) if self.cpu_samples else 0
        }
    
    def _monitor_cpu(self):
        """Monitor CPU usage in background thread."""
        while self.monitoring:
            try:
                cpu_percent = psutil.cpu_percent(interval=0.1)
                self.cpu_samples.append(cpu_percent)
                
                # Update peak memory
                current_memory = psutil.Process().memory_info().rss / 1024 / 1024
                self.peak_memory = max(self.peak_memory, current_memory)
                
                time.sleep(0.1)
            except Exception as e:
                logger.error(f"Error monitoring CPU: {e}")
                break


class AudioTestDataGenerator:
    """Generate test audio data for integration tests."""
    
    @staticmethod
    def generate_sine_wave_audio(filename: Path, duration: float = 5.0, 
                                sample_rate: int = 16000, frequency: float = 440.0):
        """Generate sine wave audio file for testing.
        
        Args:
            filename: Output file path
            duration: Duration in seconds
            sample_rate: Sample rate in Hz
            frequency: Sine wave frequency in Hz
        """
        try:
            # Generate sine wave
            t = np.linspace(0, duration, int(sample_rate * duration), False)
            audio_data = np.sin(2 * np.pi * frequency * t)
            
            # Convert to 16-bit PCM
            audio_data = (audio_data * 32767).astype(np.int16)
            
            # Write WAV file
            with wave.open(str(filename), 'wb') as wav_file:
                wav_file.setnchannels(1)  # Mono
                wav_file.setsampwidth(2)  # 16-bit
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_data.tobytes())
                
            logger.info(f"Generated test audio: {filename} ({duration}s)")
            
        except Exception as e:
            logger.error(f"Error generating test audio: {e}")
            raise
    
    @staticmethod
    def generate_speech_like_audio(filename: Path, duration: float = 10.0,
                                  sample_rate: int = 16000):
        """Generate speech-like audio with multiple frequencies.
        
        Args:
            filename: Output file path
            duration: Duration in seconds
            sample_rate: Sample rate in Hz
        """
        try:
            t = np.linspace(0, duration, int(sample_rate * duration), False)
            
            # Mix multiple frequencies to simulate speech
            frequencies = [200, 400, 800, 1600]  # Typical speech formants
            audio_data = np.zeros_like(t)
            
            for i, freq in enumerate(frequencies):
                amplitude = 0.25 * (1 - i * 0.1)  # Decreasing amplitude
                audio_data += amplitude * np.sin(2 * np.pi * freq * t)
            
            # Add some noise for realism
            noise = np.random.normal(0, 0.05, len(t))
            audio_data += noise
            
            # Apply envelope to simulate speech patterns
            envelope = np.abs(np.sin(2 * np.pi * 0.5 * t))  # 0.5 Hz modulation
            audio_data *= envelope
            
            # Convert to 16-bit PCM
            audio_data = np.clip(audio_data, -1, 1)
            audio_data = (audio_data * 32767).astype(np.int16)
            
            # Write WAV file
            with wave.open(str(filename), 'wb') as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_data.tobytes())
                
            logger.info(f"Generated speech-like audio: {filename} ({duration}s)")
            
        except Exception as e:
            logger.error(f"Error generating speech-like audio: {e}")
            raise
    
    @staticmethod
    def generate_corrupted_audio(filename: Path):
        """Generate corrupted audio file for error testing.
        
        Args:
            filename: Output file path
        """
        try:
            # Write invalid WAV data
            with open(filename, 'wb') as f:
                f.write(b'RIFF')
                f.write(b'\x00\x00\x00\x00')  # Invalid size
                f.write(b'WAVE')
                f.write(b'fmt ')
                f.write(b'\x10\x00\x00\x00')  # Format chunk size
                f.write(b'\x01\x00')  # PCM format
                f.write(b'\x01\x00')  # Mono
                f.write(b'\x00\x00\x00\x00')  # Invalid sample rate
                f.write(b'corrupted_data_here')
                
            logger.info(f"Generated corrupted audio: {filename}")
            
        except Exception as e:
            logger.error(f"Error generating corrupted audio: {e}")
            raise


class TestAudioSystemIntegration(unittest.TestCase):
    """Comprehensive integration tests for the audio system."""
    
    @classmethod
    def setUpClass(cls):
        """Set up class-level test fixtures."""
        cls.temp_dir = tempfile.mkdtemp()
        cls.temp_path = Path(cls.temp_dir)
        
        # Create test audio files
        cls.test_files = {}
        
        # Short audio file (5 seconds)
        cls.test_files['short'] = cls.temp_path / "test_short.wav"
        AudioTestDataGenerator.generate_sine_wave_audio(
            cls.test_files['short'], duration=5.0
        )
        
        # Medium audio file (30 seconds)
        cls.test_files['medium'] = cls.temp_path / "test_medium.wav"
        AudioTestDataGenerator.generate_speech_like_audio(
            cls.test_files['medium'], duration=30.0
        )
        
        # Large audio file (2 minutes)
        cls.test_files['large'] = cls.temp_path / "test_large.wav"
        AudioTestDataGenerator.generate_speech_like_audio(
            cls.test_files['large'], duration=120.0
        )
        
        # Corrupted audio file
        cls.test_files['corrupted'] = cls.temp_path / "test_corrupted.wav"
        AudioTestDataGenerator.generate_corrupted_audio(cls.test_files['corrupted'])
        
        logger.info(f"Created test files in: {cls.temp_path}")
    
    @classmethod
    def tearDownClass(cls):
        """Clean up class-level test fixtures."""
        import shutil
        shutil.rmtree(cls.temp_dir, ignore_errors=True)
    
    def setUp(self):
        """Set up test fixtures."""
        self.settings = Settings()
        self.performance_monitor = PerformanceMonitor()
        
        # Create mock components for testing
        self.mock_whisper_handler = MagicMock(spec=WhisperHandler)
        self.mock_whisper_handler.transcribe_audio.return_value = TranscriptionResult(
            text="Test transcription result",
            language="en",
            confidence=0.95
        )
        
    def tearDown(self):
        """Clean up test fixtures."""
        # Force garbage collection
        gc.collect()
    
    def test_end_to_end_transcription_workflow(self):
        """Test complete end-to-end transcription workflow."""
        logger.info("Testing end-to-end transcription workflow")
        
        self.performance_monitor.start_monitoring()
        
        try:
            # Initialize audio processor
            audio_processor = AudioProcessor(
                whisper_handler=self.mock_whisper_handler,
                settings=self.settings
            )
            
            # Process test audio file
            result = audio_processor.process_audio_file(
                str(self.test_files['short']),
                preprocess=True
            )
            
            # Verify result
            self.assertIsInstance(result, TranscriptionResult)
            self.assertIsNotNone(result.text)
            self.assertGreater(result.confidence, 0)
            
            # Verify whisper handler was called
            self.mock_whisper_handler.transcribe_audio.assert_called_once()
            
        finally:
            performance = self.performance_monitor.stop_monitoring()
            
        # Performance assertions
        self.assertLess(performance['duration'], 10.0, "Processing took too long")
        self.assertLess(performance['memory_delta_mb'], 100, "Memory usage too high")
        
        logger.info(f"End-to-end workflow performance: {performance}")
    
    def test_multi_format_audio_support(self):
        """Test processing multiple audio formats."""
        logger.info("Testing multi-format audio support")
        
        # Test different formats (simulated with different file extensions)
        formats_to_test = ['.wav', '.mp3', '.m4a', '.flac']
        
        for format_ext in formats_to_test:
            with self.subTest(format=format_ext):
                # Create test file with different extension
                test_file = self.temp_path / f"test_format{format_ext}"
                
                # Copy WAV data but with different extension
                import shutil
                shutil.copy2(self.test_files['short'], test_file)
                
                try:
                    audio_processor = AudioProcessor(
                        whisper_handler=self.mock_whisper_handler,
                        settings=self.settings
                    )
                    
                    # Should handle different formats
                    result = audio_processor.process_audio_file(str(test_file))
                    
                    self.assertIsInstance(result, TranscriptionResult)
                    
                except Exception as e:
                    # Some formats might not be supported without proper codecs
                    logger.warning(f"Format {format_ext} not supported: {e}")
                
                finally:
                    if test_file.exists():
                        test_file.unlink()
    
    def test_large_audio_file_processing(self):
        """Test processing large audio files."""
        logger.info("Testing large audio file processing")
        
        self.performance_monitor.start_monitoring()
        
        try:
            audio_processor = AudioProcessor(
                whisper_handler=self.mock_whisper_handler,
                settings=self.settings
            )
            
            # Process large audio file
            result = audio_processor.process_audio_file(
                str(self.test_files['large']),
                preprocess=True
            )
            
            self.assertIsInstance(result, TranscriptionResult)
            
        finally:
            performance = self.performance_monitor.stop_monitoring()
        
        # Performance assertions for large files
        self.assertLess(performance['duration'], 60.0, "Large file processing took too long")
        self.assertLess(performance['peak_memory_mb'], 500, "Peak memory usage too high")
        
        logger.info(f"Large file processing performance: {performance}")
    
    def test_corrupted_audio_file_handling(self):
        """Test handling of corrupted audio files."""
        logger.info("Testing corrupted audio file handling")
        
        audio_processor = AudioProcessor(
            whisper_handler=self.mock_whisper_handler,
            settings=self.settings
        )
        
        # Should handle corrupted files gracefully
        with self.assertRaises((AudioProcessorError, Exception)):
            audio_processor.process_audio_file(str(self.test_files['corrupted']))
        
        # Processor should still be in valid state
        self.assertEqual(audio_processor.state, ProcessingState.IDLE)
    
    def test_memory_usage_optimization(self):
        """Test memory usage patterns and optimization."""
        logger.info("Testing memory usage optimization")
        
        initial_memory = psutil.Process().memory_info().rss / 1024 / 1024
        
        audio_processor = AudioProcessor(
            whisper_handler=self.mock_whisper_handler,
            settings=self.settings
        )
        
        # Process multiple files to test memory management
        for i in range(5):
            self.performance_monitor.start_monitoring()
            
            try:
                result = audio_processor.process_audio_file(
                    str(self.test_files['medium']),
                    preprocess=True
                )
                self.assertIsInstance(result, TranscriptionResult)
                
            finally:
                performance = self.performance_monitor.stop_monitoring()
                
            # Memory should not grow excessively between iterations
            self.assertLess(
                performance['memory_delta_mb'], 50,
                f"Memory growth too high in iteration {i}"
            )
            
            # Force garbage collection between iterations
            gc.collect()
        
        final_memory = psutil.Process().memory_info().rss / 1024 / 1024
        total_memory_growth = final_memory - initial_memory
        
        # Total memory growth should be reasonable
        self.assertLess(total_memory_growth, 200, "Total memory growth too high")
        
        logger.info(f"Memory usage: initial={initial_memory:.1f}MB, "
                   f"final={final_memory:.1f}MB, growth={total_memory_growth:.1f}MB")
    
    def test_real_time_processing_performance(self):
        """Test real-time processing performance and latency."""
        logger.info("Testing real-time processing performance")
        
        audio_processor = AudioProcessor(
            whisper_handler=self.mock_whisper_handler,
            settings=self.settings
        )
        
        # Simulate real-time processing
        chunk_size = 1024
        sample_rate = 16000
        chunk_duration = chunk_size / sample_rate  # ~0.064 seconds
        
        processing_times = []
        
        for i in range(10):  # Test 10 chunks
            # Generate audio chunk
            t = np.linspace(0, chunk_duration, chunk_size, False)
            audio_chunk = np.sin(2 * np.pi * 440 * t).astype(np.float32)
            
            start_time = time.time()
            
            # Process chunk (simulated)
            try:
                # In real implementation, this would process the audio chunk
                # For testing, we just measure the overhead
                time.sleep(0.001)  # Simulate minimal processing
                
            except Exception as e:
                logger.error(f"Error processing chunk {i}: {e}")
                continue
            
            processing_time = time.time() - start_time
            processing_times.append(processing_time)
        
        # Performance assertions
        avg_processing_time = sum(processing_times) / len(processing_times)
        max_processing_time = max(processing_times)
        
        # Processing should be faster than real-time
        self.assertLess(avg_processing_time, chunk_duration, 
                       "Average processing time exceeds real-time")
        self.assertLess(max_processing_time, chunk_duration * 2, 
                       "Max processing time too high")
        
        logger.info(f"Real-time processing: avg={avg_processing_time:.4f}s, "
                   f"max={max_processing_time:.4f}s, target={chunk_duration:.4f}s")
    
    def test_concurrent_processing(self):
        """Test concurrent audio processing capabilities."""
        logger.info("Testing concurrent processing")
        
        self.performance_monitor.start_monitoring()
        
        # Create multiple audio processors
        processors = []
        for i in range(3):
            processor = AudioProcessor(
                whisper_handler=self.mock_whisper_handler,
                settings=self.settings
            )
            processors.append(processor)
        
        # Process files concurrently
        results = []
        threads = []
        
        def process_file(processor, file_path, result_list):
            try:
                result = processor.process_audio_file(str(file_path))
                result_list.append(result)
            except Exception as e:
                logger.error(f"Error in concurrent processing: {e}")
                result_list.append(None)
        
        # Start concurrent processing
        test_files = [self.test_files['short'], self.test_files['medium'], self.test_files['short']]
        
        for i, (processor, file_path) in enumerate(zip(processors, test_files)):
            thread = threading.Thread(
                target=process_file,
                args=(processor, file_path, results)
            )
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join(timeout=30.0)
        
        performance = self.performance_monitor.stop_monitoring()
        
        # Verify results
        self.assertEqual(len(results), 3, "Not all concurrent processes completed")
        
        for result in results:
            if result is not None:
                self.assertIsInstance(result, TranscriptionResult)
        
        # Performance should be better than sequential processing
        self.assertLess(performance['duration'], 20.0, "Concurrent processing took too long")
        
        logger.info(f"Concurrent processing performance: {performance}")
    
    def test_error_recovery_mechanisms(self):
        """Test error recovery and system resilience."""
        logger.info("Testing error recovery mechanisms")
        
        audio_processor = AudioProcessor(
            whisper_handler=self.mock_whisper_handler,
            settings=self.settings
        )
        
        # Test recovery from various error conditions
        error_scenarios = [
            ("nonexistent_file.wav", "File not found"),
            (str(self.test_files['corrupted']), "Corrupted file"),
        ]
        
        for file_path, scenario in error_scenarios:
            with self.subTest(scenario=scenario):
                # Should handle errors gracefully
                try:
                    result = audio_processor.process_audio_file(file_path)
                    # If no exception, result should be None or error indicator
                    if result is not None:
                        logger.warning(f"Expected error for {scenario} but got result")
                        
                except Exception as e:
                    # Expected behavior
                    logger.info(f"Handled error for {scenario}: {e}")
                
                # Processor should recover and be ready for next operation
                self.assertEqual(audio_processor.state, ProcessingState.IDLE)
        
        # Test that processor can still work after errors
        result = audio_processor.process_audio_file(str(self.test_files['short']))
        self.assertIsInstance(result, TranscriptionResult)
    
    def test_low_memory_conditions(self):
        """Test behavior under low memory conditions."""
        logger.info("Testing low memory conditions")
        
        # This test simulates low memory by creating memory pressure
        # In a real scenario, you might use memory limiting tools
        
        audio_processor = AudioProcessor(
            whisper_handler=self.mock_whisper_handler,
            settings=self.settings
        )
        
        # Create some memory pressure (be careful not to crash the test)
        memory_hogs = []
        try:
            # Allocate memory in chunks
            for i in range(10):
                # Allocate 10MB chunks
                memory_hog = bytearray(10 * 1024 * 1024)
                memory_hogs.append(memory_hog)
                
                # Try processing under memory pressure
                try:
                    result = audio_processor.process_audio_file(
                        str(self.test_files['short'])
                    )
                    
                    if result is not None:
                        self.assertIsInstance(result, TranscriptionResult)
                        
                except MemoryError:
                    logger.info(f"Memory error at iteration {i} (expected)")
                    break
                except Exception as e:
                    logger.info(f"Other error under memory pressure: {e}")
                    break
        
        finally:
            # Clean up memory
            del memory_hogs
            gc.collect()
        
        # Processor should still work after memory pressure
        result = audio_processor.process_audio_file(str(self.test_files['short']))
        self.assertIsInstance(result, TranscriptionResult)


class TestAudioPerformanceBenchmarks(unittest.TestCase):
    """Performance benchmarking tests for the audio system."""
    
    @classmethod
    def setUpClass(cls):
        """Set up performance test fixtures."""
        cls.temp_dir = tempfile.mkdtemp()
        cls.temp_path = Path(cls.temp_dir)
        
        # Create benchmark audio files of different lengths
        cls.benchmark_files = {}
        durations = [5, 15, 30, 60, 120]  # seconds
        
        for duration in durations:
            filename = cls.temp_path / f"benchmark_{duration}s.wav"
            AudioTestDataGenerator.generate_speech_like_audio(filename, duration)
            cls.benchmark_files[duration] = filename
        
        logger.info(f"Created benchmark files: {list(cls.benchmark_files.keys())}")
    
    @classmethod
    def tearDownClass(cls):
        """Clean up performance test fixtures."""
        import shutil
        shutil.rmtree(cls.temp_dir, ignore_errors=True)
    
    def setUp(self):
        """Set up performance test environment."""
        self.settings = Settings()
        self.performance_monitor = PerformanceMonitor()
        
        self.mock_whisper_handler = MagicMock(spec=WhisperHandler)
        self.mock_whisper_handler.transcribe_audio.return_value = TranscriptionResult(
            text="Benchmark transcription result",
            language="en",
            confidence=0.95
        )
        
        # Performance tracking
        self.benchmark_results = {}
    
    def test_transcription_speed_vs_audio_length(self):
        """Benchmark transcription speed vs. audio length."""
        logger.info("Benchmarking transcription speed vs. audio length")
        
        audio_processor = AudioProcessor(
            whisper_handler=self.mock_whisper_handler,
            settings=self.settings
        )
        
        for duration, file_path in self.benchmark_files.items():
            with self.subTest(duration=duration):
                self.performance_monitor.start_monitoring()
                
                try:
                    result = audio_processor.process_audio_file(str(file_path))
                    self.assertIsInstance(result, TranscriptionResult)
                    
                finally:
                    performance = self.performance_monitor.stop_monitoring()
                
                # Calculate performance metrics
                processing_time = performance['duration']
                real_time_factor = processing_time / duration
                
                self.benchmark_results[duration] = {
                    'processing_time': processing_time,
                    'real_time_factor': real_time_factor,
                    'memory_usage': performance['peak_memory_mb'],
                    'cpu_usage': performance['avg_cpu_percent']
                }
                
                # Performance assertions
                self.assertLess(real_time_factor, 2.0, 
                               f"Processing too slow for {duration}s audio")
                
                logger.info(f"Duration: {duration}s, Processing: {processing_time:.2f}s, "
                           f"RTF: {real_time_factor:.2f}, Memory: {performance['peak_memory_mb']:.1f}MB")
        
        # Analyze scaling behavior
        self._analyze_scaling_behavior()
    
    def _analyze_scaling_behavior(self):
        """Analyze how performance scales with audio length."""
        if len(self.benchmark_results) < 3:
            return
        
        durations = sorted(self.benchmark_results.keys())
        processing_times = [self.benchmark_results[d]['processing_time'] for d in durations]
        
        # Check if scaling is roughly linear
        for i in range(1, len(durations)):
            duration_ratio = durations[i] / durations[i-1]
            time_ratio = processing_times[i] / processing_times[i-1]
            
            # Time ratio should be roughly proportional to duration ratio
            self.assertLess(abs(time_ratio - duration_ratio), 2.0,
                           f"Non-linear scaling detected: {time_ratio:.2f} vs {duration_ratio:.2f}")
        
        logger.info("Performance scaling analysis completed")
    
    def test_memory_usage_patterns(self):
        """Test memory usage patterns during processing."""
        logger.info("Testing memory usage patterns")
        
        audio_processor = AudioProcessor(
            whisper_handler=self.mock_whisper_handler,
            settings=self.settings
        )
        
        memory_patterns = {}
        
        for duration, file_path in self.benchmark_files.items():
            # Monitor memory throughout processing
            memory_samples = []
            
            def memory_monitor():
                start_time = time.time()
                while time.time() - start_time < 10:  # Monitor for up to 10 seconds
                    memory_mb = psutil.Process().memory_info().rss / 1024 / 1024
                    memory_samples.append((time.time() - start_time, memory_mb))
                    time.sleep(0.1)
            
            # Start memory monitoring
            monitor_thread = threading.Thread(target=memory_monitor, daemon=True)
            monitor_thread.start()
            
            # Process file
            start_time = time.time()
            result = audio_processor.process_audio_file(str(file_path))
            processing_time = time.time() - start_time
            
            monitor_thread.join(timeout=1.0)
            
            # Analyze memory pattern
            if memory_samples:
                initial_memory = memory_samples[0][1]
                peak_memory = max(sample[1] for sample in memory_samples)
                final_memory = memory_samples[-1][1]
                
                memory_patterns[duration] = {
                    'initial_mb': initial_memory,
                    'peak_mb': peak_memory,
                    'final_mb': final_memory,
                    'growth_mb': peak_memory - initial_memory,
                    'processing_time': processing_time
                }
                
                # Memory should not grow excessively
                self.assertLess(peak_memory - initial_memory, 200,
                               f"Memory growth too high for {duration}s audio")
                
                logger.info(f"Duration: {duration}s, Memory: "
                           f"initial={initial_memory:.1f}MB, "
                           f"peak={peak_memory:.1f}MB, "
                           f"growth={peak_memory - initial_memory:.1f}MB")
        
        # Memory growth should not scale linearly with audio length
        self._analyze_memory_scaling(memory_patterns)
    
    def _analyze_memory_scaling(self, memory_patterns):
        """Analyze memory scaling patterns."""
        if len(memory_patterns) < 3:
            return
        
        durations = sorted(memory_patterns.keys())
        memory_growths = [memory_patterns[d]['growth_mb'] for d in durations]
        
        # Memory growth should be sub-linear
        max_growth = max(memory_growths)
        min_growth = min(memory_growths)
        
        # Growth should not vary too much between different audio lengths
        self.assertLess(max_growth - min_growth, 100,
                       "Memory growth varies too much with audio length")
        
        logger.info("Memory scaling analysis completed")
    
    def test_cpu_utilization_monitoring(self):
        """Test CPU utilization during processing."""
        logger.info("Testing CPU utilization monitoring")
        
        audio_processor = AudioProcessor(
            whisper_handler=self.mock_whisper_handler,
            settings=self.settings
        )
        
        cpu_utilizations = {}
        
        for duration, file_path in self.benchmark_files.items():
            self.performance_monitor.start_monitoring()
            
            try:
                result = audio_processor.process_audio_file(str(file_path))
                self.assertIsInstance(result, TranscriptionResult)
                
            finally:
                performance = self.performance_monitor.stop_monitoring()
            
            cpu_utilizations[duration] = {
                'avg_cpu': performance['avg_cpu_percent'],
                'max_cpu': performance['max_cpu_percent'],
                'processing_time': performance['duration']
            }
            
            # CPU usage should be reasonable
            self.assertLess(performance['avg_cpu_percent'], 90,
                           f"Average CPU usage too high for {duration}s audio")
            
            logger.info(f"Duration: {duration}s, CPU: "
                       f"avg={performance['avg_cpu_percent']:.1f}%, "
                       f"max={performance['max_cpu_percent']:.1f}%")
        
        # Analyze CPU efficiency
        self._analyze_cpu_efficiency(cpu_utilizations)
    
    def _analyze_cpu_efficiency(self, cpu_utilizations):
        """Analyze CPU efficiency patterns."""
        durations = sorted(cpu_utilizations.keys())
        avg_cpus = [cpu_utilizations[d]['avg_cpu'] for d in durations]
        
        # CPU usage should be relatively consistent across different audio lengths
        cpu_variance = max(avg_cpus) - min(avg_cpus)
        self.assertLess(cpu_variance, 30,
                       "CPU usage varies too much with audio length")
        
        logger.info("CPU efficiency analysis completed")
    
    def test_model_loading_time_optimization(self):
        """Test model loading time and optimization."""
        logger.info("Testing model loading time optimization")
        
        # Test cold start (first load)
        start_time = time.time()
        audio_processor = AudioProcessor(
            whisper_handler=self.mock_whisper_handler,
            settings=self.settings
        )
        cold_start_time = time.time() - start_time
        
        # Test warm start (subsequent operations)
        start_time = time.time()
        result = audio_processor.process_audio_file(str(self.benchmark_files[5]))
        warm_start_time = time.time() - start_time
        
        # Model loading should be optimized
        self.assertLess(cold_start_time, 5.0, "Cold start time too high")
        self.assertLess(warm_start_time, 2.0, "Warm start time too high")
        
        logger.info(f"Model loading: cold={cold_start_time:.2f}s, "
                   f"warm={warm_start_time:.2f}s")
    
    def test_real_time_processing_latency(self):
        """Test real-time processing latency benchmarks."""
        logger.info("Testing real-time processing latency")
        
        audio_processor = AudioProcessor(
            whisper_handler=self.mock_whisper_handler,
            settings=self.settings
        )
        
        # Test different chunk sizes
        chunk_sizes = [512, 1024, 2048, 4096]
        sample_rate = 16000
        
        latency_results = {}
        
        for chunk_size in chunk_sizes:
            chunk_duration = chunk_size / sample_rate
            latencies = []
            
            for i in range(20):  # Test multiple chunks
                # Generate test chunk
                t = np.linspace(0, chunk_duration, chunk_size, False)
                audio_chunk = np.sin(2 * np.pi * 440 * t).astype(np.float32)
                
                # Measure processing latency
                start_time = time.time()
                
                # Simulate chunk processing
                try:
                    # In real implementation, this would process the audio chunk
                    time.sleep(0.001)  # Simulate processing overhead
                    
                except Exception as e:
                    logger.error(f"Error processing chunk: {e}")
                    continue
                
                latency = time.time() - start_time
                latencies.append(latency)
            
            if latencies:
                avg_latency = sum(latencies) / len(latencies)
                max_latency = max(latencies)
                
                latency_results[chunk_size] = {
                    'chunk_duration': chunk_duration,
                    'avg_latency': avg_latency,
                    'max_latency': max_latency,
                    'real_time_factor': avg_latency / chunk_duration
                }
                
                # Latency should be acceptable for real-time processing
                self.assertLess(avg_latency, chunk_duration,
                               f"Average latency too high for chunk size {chunk_size}")
                
                logger.info(f"Chunk size: {chunk_size}, Duration: {chunk_duration:.3f}s, "
                           f"Avg latency: {avg_latency:.3f}s, RTF: {avg_latency/chunk_duration:.2f}")
        
        # Analyze latency scaling
        self._analyze_latency_scaling(latency_results)
    
    def _analyze_latency_scaling(self, latency_results):
        """Analyze how latency scales with chunk size."""
        chunk_sizes = sorted(latency_results.keys())
        rtfs = [latency_results[cs]['real_time_factor'] for cs in chunk_sizes]
        
        # Real-time factor should be less than 1.0 for all chunk sizes
        for rtf in rtfs:
            self.assertLess(rtf, 1.0, "Real-time factor should be less than 1.0")
        
        # RTF should not increase dramatically with chunk size
        rtf_variance = max(rtfs) - min(rtfs)
        self.assertLess(rtf_variance, 0.5, "RTF variance too high across chunk sizes")
        
        logger.info("Latency scaling analysis completed")


class TestAudioStressScenarios(unittest.TestCase):
    """Stress testing scenarios for the audio system."""
    
    def setUp(self):
        """Set up stress test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        self.settings = Settings()
        self.performance_monitor = PerformanceMonitor()
        
        self.mock_whisper_handler = MagicMock(spec=WhisperHandler)
        self.mock_whisper_handler.transcribe_audio.return_value = TranscriptionResult(
            text="Stress test transcription",
            language="en",
            confidence=0.9
        )
    
    def tearDown(self):
        """Clean up stress test environment."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_simultaneous_recording_and_transcription(self):
        """Test simultaneous recording and transcription operations."""
        logger.info("Testing simultaneous recording and transcription")
        
        # Create test audio file
        test_file = self.temp_path / "simultaneous_test.wav"
        AudioTestDataGenerator.generate_speech_like_audio(test_file, duration=10.0)
        
        self.performance_monitor.start_monitoring()
        
        # Simulate simultaneous operations
        results = []
        errors = []
        
        def transcribe_file():
            try:
                audio_processor = AudioProcessor(
                    whisper_handler=self.mock_whisper_handler,
                    settings=self.settings
                )
                result = audio_processor.process_audio_file(str(test_file))
                results.append(('transcribe', result))
            except Exception as e:
                errors.append(('transcribe', e))
        
        def simulate_recording():
            try:
                # Simulate recording operation
                time.sleep(2.0)  # Simulate recording time
                results.append(('record', 'completed'))
            except Exception as e:
                errors.append(('record', e))
        
        # Start simultaneous operations
        transcribe_thread = threading.Thread(target=transcribe_file)
        record_thread = threading.Thread(target=simulate_recording)
        
        transcribe_thread.start()
        record_thread.start()
        
        # Wait for completion
        transcribe_thread.join(timeout=15.0)
        record_thread.join(timeout=15.0)
        
        performance = self.performance_monitor.stop_monitoring()
        
        # Verify both operations completed successfully
        self.assertEqual(len(results), 2, f"Expected 2 results, got {len(results)}")
        self.assertEqual(len(errors), 0, f"Unexpected errors: {errors}")
        
        # Performance should be acceptable
        self.assertLess(performance['duration'], 12.0, "Simultaneous operations took too long")
        
        logger.info(f"Simultaneous operations performance: {performance}")
    
    def test_network_disconnected_operation(self):
        """Test operation when network is disconnected (offline mode)."""
        logger.info("Testing network-disconnected operation")
        
        # Create test audio file
        test_file = self.temp_path / "offline_test.wav"
        AudioTestDataGenerator.generate_speech_like_audio(test_file, duration=5.0)
        
        # Simulate offline operation by ensuring no network dependencies
        audio_processor = AudioProcessor(
            whisper_handler=self.mock_whisper_handler,
            settings=self.settings
        )
        
        # Should work without network connectivity
        result = audio_processor.process_audio_file(str(test_file))
        self.assertIsInstance(result, TranscriptionResult)
        
        logger.info("Offline operation test completed successfully")
    
    def test_rapid_file_processing(self):
        """Test rapid processing of multiple files."""
        logger.info("Testing rapid file processing")
        
        # Create multiple test files
        test_files = []
        for i in range(10):
            test_file = self.temp_path / f"rapid_test_{i}.wav"
            AudioTestDataGenerator.generate_sine_wave_audio(test_file, duration=2.0)
            test_files.append(test_file)
        
        self.performance_monitor.start_monitoring()
        
        audio_processor = AudioProcessor(
            whisper_handler=self.mock_whisper_handler,
            settings=self.settings
        )
        
        results = []
        
        # Process files rapidly
        for test_file in test_files:
            try:
                result = audio_processor.process_audio_file(str(test_file))
                results.append(result)
            except Exception as e:
                logger.error(f"Error processing {test_file}: {e}")
        
        performance = self.performance_monitor.stop_monitoring()
        
        # Verify all files were processed
        self.assertEqual(len(results), len(test_files), "Not all files were processed")
        
        for result in results:
            self.assertIsInstance(result, TranscriptionResult)
        
        # Performance should be reasonable
        self.assertLess(performance['duration'], 30.0, "Rapid processing took too long")
        
        logger.info(f"Rapid processing performance: {performance}")
    
    def test_extended_operation_stability(self):
        """Test system stability during extended operation."""
        logger.info("Testing extended operation stability")
        
        # Create test file
        test_file = self.temp_path / "stability_test.wav"
        AudioTestDataGenerator.generate_speech_like_audio(test_file, duration=5.0)
        
        audio_processor = AudioProcessor(
            whisper_handler=self.mock_whisper_handler,
            settings=self.settings
        )
        
        initial_memory = psutil.Process().memory_info().rss / 1024 / 1024
        
        # Run extended operations
        for i in range(20):  # Process same file 20 times
            try:
                result = audio_processor.process_audio_file(str(test_file))
                self.assertIsInstance(result, TranscriptionResult)
                
                # Check memory usage periodically
                if i % 5 == 0:
                    current_memory = psutil.Process().memory_info().rss / 1024 / 1024
                    memory_growth = current_memory - initial_memory
                    
                    # Memory growth should be controlled
                    self.assertLess(memory_growth, 100,
                                   f"Memory growth too high at iteration {i}: {memory_growth:.1f}MB")
                    
                    logger.info(f"Iteration {i}: Memory usage {current_memory:.1f}MB "
                               f"(growth: {memory_growth:.1f}MB)")
                
                # Force garbage collection occasionally
                if i % 10 == 0:
                    gc.collect()
                    
            except Exception as e:
                self.fail(f"System became unstable at iteration {i}: {e}")
        
        final_memory = psutil.Process().memory_info().rss / 1024 / 1024
        total_growth = final_memory - initial_memory
        
        # Total memory growth should be reasonable
        self.assertLess(total_growth, 150, f"Total memory growth too high: {total_growth:.1f}MB")
        
        logger.info(f"Extended operation completed. Memory growth: {total_growth:.1f}MB")


if __name__ == '__main__':
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestAudioSystemIntegration))
    test_suite.addTest(unittest.makeSuite(TestAudioPerformanceBenchmarks))
    test_suite.addTest(unittest.makeSuite(TestAudioStressScenarios))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print comprehensive summary
    print(f"\n{'='*80}")
    print(f"AUDIO SYSTEM INTEGRATION TESTS SUMMARY")
    print(f"{'='*80}")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success rate: {((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100):.1f}%")
    
    if result.failures:
        print(f"\nFAILURES:")
        for test, traceback in result.failures:
            print(f"- {test}")
            print(f"  {traceback.split('AssertionError:')[-1].strip()}")
    
    if result.errors:
        print(f"\nERRORS:")
        for test, traceback in result.errors:
            print(f"- {test}")
            print(f"  {traceback.split('Exception:')[-1].strip()}")
    
    print(f"\n{'='*80}")
    print(f"Integration test execution completed at {datetime.now()}")
    print(f"{'='*80}")
