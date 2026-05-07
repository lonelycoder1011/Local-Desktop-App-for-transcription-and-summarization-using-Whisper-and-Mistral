"""Comprehensive audio processing module for speech-to-text functionality.

This module provides the AudioProcessor class with advanced capabilities:
- Real-time audio capture and processing with microphone input
- File-based audio processing with multiple format support
- Audio preprocessing (noise reduction, normalization, enhancement)
- Integration with Whisper models for transcription
- Queue management for continuous processing
- Multiple input source support
- Performance optimization and monitoring
"""

from typing import Optional, Dict, Any, List, Callable, Union, Tuple
from pathlib import Path
import numpy as np
import threading
import queue
import time
import logging
from datetime import datetime, timedelta
import json
from collections import deque
from enum import Enum

# Audio processing imports
import pyaudio
import librosa
import soundfile as sf
from scipy import signal
from scipy.signal import butter, filtfilt

# Import project modules
from src.models.whisper_handler import WhisperHandler, TranscriptionResult
from src.utils.audio_utils import AudioUtils
from src.utils.validation import Validation
from config.settings import Settings

logger = logging.getLogger(__name__)


class AudioProcessorError(Exception):
    """Custom exception for audio processor errors."""
    pass


class ProcessingState(Enum):
    """Audio processing states."""
    IDLE = "idle"
    RECORDING = "recording"
    PROCESSING = "processing"
    PAUSED = "paused"
    ERROR = "error"


class AudioChunk:
    """Container for audio chunk data with metadata."""
    
    def __init__(self, data: np.ndarray, timestamp: datetime, 
                 sample_rate: int = 16000, chunk_id: int = 0):
        self.data = data
        self.timestamp = timestamp
        self.sample_rate = sample_rate
        self.chunk_id = chunk_id
        self.duration = len(data) / sample_rate
        self.rms_level = np.sqrt(np.mean(data**2)) if len(data) > 0 else 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert chunk to dictionary."""
        return {
            'chunk_id': self.chunk_id,
            'timestamp': self.timestamp.isoformat(),
            'duration': self.duration,
            'sample_rate': self.sample_rate,
            'rms_level': self.rms_level,
            'data_shape': self.data.shape
        }


class AudioProcessor:
    """Comprehensive audio processing class for speech-to-text conversion."""
    
    # Audio configuration constants
    DEFAULT_SAMPLE_RATE = 16000
    DEFAULT_CHUNK_SIZE = 1024
    DEFAULT_CHANNELS = 1
    DEFAULT_FORMAT = pyaudio.paFloat32
    
    # Processing parameters
    SILENCE_THRESHOLD = 0.01
    MIN_SPEECH_DURATION = 2.0  # seconds - Whisper needs at least 2s for good transcription
    MAX_SPEECH_DURATION = 30.0  # seconds
    BUFFER_DURATION = 3.0  # seconds - increased for better real-time performance
    
    def __init__(self, whisper_handler: Optional[WhisperHandler] = None,
                 settings: Optional[Settings] = None):
        """Initialize the audio processor with advanced configuration.
        
        Args:
            whisper_handler: WhisperHandler instance for transcription
            settings: Settings instance for configuration
        """
        self.whisper_handler = whisper_handler
        self.settings = settings or Settings()
        
        # Audio configuration
        self.sample_rate = self.DEFAULT_SAMPLE_RATE
        self.chunk_size = self.DEFAULT_CHUNK_SIZE
        self.channels = self.DEFAULT_CHANNELS
        self.format = self.DEFAULT_FORMAT
        
        # Processing state
        self.state = ProcessingState.IDLE
        self.is_recording = False
        self.is_processing = False
        
        # Audio streams and devices
        self.audio = None
        self.input_stream = None
        self.input_device_index = None
        
        # Threading and queues
        self.audio_queue = queue.Queue(maxsize=500)  # Increased from 100 to 500 to handle processing delays
        self.result_queue = queue.Queue()
        self.processing_thread = None
        self.recording_thread = None
        
        # Audio buffers
        self.audio_buffer = deque(maxlen=int(self.BUFFER_DURATION * self.sample_rate))
        self.speech_buffer = []
        
        # Statistics and monitoring
        self.total_chunks_processed = 0
        self.total_processing_time = 0.0
        self.average_processing_time = 0.0
        self.last_activity_time = None
        
        # Callbacks
        self.transcription_callback = None
        self.error_callback = None
        self.state_callback = None
        
        # Thread safety
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        
        logger.info("AudioProcessor initialized")
    
    def initialize_audio_system(self) -> bool:
        """Initialize PyAudio system and detect available devices.
        
        Returns:
            True if initialization successful
        """
        try:
            self.audio = pyaudio.PyAudio()
            
            # Get default input device
            default_device = self.audio.get_default_input_device_info()
            self.input_device_index = default_device['index']
            
            logger.info(f"Audio system initialized with device: {default_device['name']}")
            logger.info(f"Default sample rate: {default_device['defaultSampleRate']}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize audio system: {e}")
            return False
    
    def get_audio_devices(self) -> List[Dict[str, Any]]:
        """Get list of available audio input devices.
        
        Returns:
            List of device information dictionaries
        """
        devices = []
        
        if not self.audio:
            if not self.initialize_audio_system():
                return devices
        
        try:
            device_count = self.audio.get_device_count()
            
            for i in range(device_count):
                device_info = self.audio.get_device_info_by_index(i)
                
                # Only include input devices
                if device_info['maxInputChannels'] > 0:
                    devices.append({
                        'index': i,
                        'name': device_info['name'],
                        'channels': device_info['maxInputChannels'],
                        'sample_rate': device_info['defaultSampleRate'],
                        'is_default': i == self.input_device_index
                    })
            
            logger.info(f"Found {len(devices)} audio input devices")
            return devices
            
        except Exception as e:
            logger.error(f"Error getting audio devices: {e}")
            return devices
    
    def set_input_device(self, device_index: int) -> bool:
        """Set the input audio device.
        
        Args:
            device_index: Index of the audio device to use
            
        Returns:
            True if device set successfully
        """
        try:
            if self.is_recording:
                logger.warning("Cannot change device while recording")
                return False
            
            # Validate device
            if self.audio:
                device_info = self.audio.get_device_info_by_index(device_index)
                if device_info['maxInputChannels'] == 0:
                    logger.error(f"Device {device_index} is not an input device")
                    return False
                
                self.input_device_index = device_index
                logger.info(f"Input device set to: {device_info['name']}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error setting input device: {e}")
            return False
    
    def preprocess_audio(self, audio_data: np.ndarray, 
                        apply_noise_reduction: bool = True,
                        apply_normalization: bool = True,
                        apply_filtering: bool = True) -> np.ndarray:
        """Apply audio preprocessing to improve transcription quality.
        
        Args:
            audio_data: Raw audio data
            apply_noise_reduction: Whether to apply noise reduction
            apply_normalization: Whether to normalize audio levels
            apply_filtering: Whether to apply frequency filtering
            
        Returns:
            Preprocessed audio data
        """
        try:
            processed_audio = audio_data.copy()
            
            # Apply high-pass filter to remove low-frequency noise
            if apply_filtering and len(processed_audio) > 0:
                processed_audio = self._apply_highpass_filter(processed_audio)
            
            # Apply noise reduction using spectral gating
            if apply_noise_reduction and len(processed_audio) > 0:
                processed_audio = self._apply_noise_reduction(processed_audio)
            
            # Normalize audio levels
            if apply_normalization and len(processed_audio) > 0:
                processed_audio = self._normalize_audio(processed_audio)
            
            return processed_audio
            
        except Exception as e:
            logger.error(f"Error in audio preprocessing: {e}")
            return audio_data
    
    def _apply_highpass_filter(self, audio_data: np.ndarray, 
                              cutoff: float = 80.0) -> np.ndarray:
        """Apply high-pass filter to remove low-frequency noise."""
        try:
            nyquist = self.sample_rate / 2
            normalized_cutoff = cutoff / nyquist
            
            # Design Butterworth high-pass filter
            b, a = butter(4, normalized_cutoff, btype='high')
            
            # Apply filter
            filtered_audio = filtfilt(b, a, audio_data)
            
            return filtered_audio.astype(np.float32)
            
        except Exception as e:
            logger.warning(f"High-pass filter failed: {e}")
            return audio_data
    
    def _apply_noise_reduction(self, audio_data: np.ndarray) -> np.ndarray:
        """Apply spectral gating noise reduction."""
        try:
            # Use AudioUtils for noise reduction
            return AudioUtils.reduce_noise_spectral_gating(
                audio_data, self.sample_rate
            )
        except Exception as e:
            logger.warning(f"Noise reduction failed: {e}")
            return audio_data
    
    def _normalize_audio(self, audio_data: np.ndarray) -> np.ndarray:
        """Normalize audio levels."""
        try:
            return AudioUtils.normalize_audio(audio_data)
        except Exception as e:
            logger.warning(f"Audio normalization failed: {e}")
            return audio_data
    
    def process_audio_file(self, file_path: Union[str, Path], 
                          preprocess: bool = True,
                          progress_callback: Optional[Callable] = None) -> TranscriptionResult:
        """Process an audio file and return transcription.
        
        Args:
            file_path: Path to the audio file
            preprocess: Whether to apply audio preprocessing
            progress_callback: Optional callback for progress updates
            
        Returns:
            TranscriptionResult with transcription data
        """
        try:
            file_path = Path(file_path)
            
            if progress_callback:
                progress_callback(0, f"Loading audio file: {file_path.name}")
            
            # Validate file
            validation_result = Validation.validate_audio_file(file_path)
            if not validation_result.is_valid:
                raise AudioProcessorError(f"Invalid audio file: {validation_result.message}")
            
            # Load audio file
            audio_data, sample_rate = librosa.load(
                str(file_path), sr=self.sample_rate, mono=True
            )
            
            if progress_callback:
                progress_callback(20, "Preprocessing audio...")
            
            # Apply preprocessing if requested
            if preprocess:
                audio_data = self.preprocess_audio(audio_data)
            
            if progress_callback:
                progress_callback(40, "Starting transcription...")
            
            # Transcribe using Whisper handler
            if not self.whisper_handler:
                raise AudioProcessorError("No Whisper handler available")
            
            result = self.whisper_handler.transcribe_audio_array(
                audio_data, 
                sample_rate=self.sample_rate,
                progress_callback=lambda p, s: progress_callback(40 + p * 0.6, s) if progress_callback else None
            )
            
            if progress_callback:
                progress_callback(100, "Transcription complete")
            
            logger.info(f"File processing completed: {file_path.name}")
            return result
            
        except Exception as e:
            logger.error(f"Error processing audio file {file_path}: {e}")
            raise AudioProcessorError(f"File processing failed: {e}")
    
    def start_real_time_processing(self, 
                                  transcription_callback: Optional[Callable] = None,
                                  error_callback: Optional[Callable] = None,
                                  state_callback: Optional[Callable] = None) -> bool:
        """Start real-time audio processing.
        
        Args:
            transcription_callback: Callback for transcription results
            error_callback: Callback for error handling
            state_callback: Callback for state changes
            
        Returns:
            True if real-time processing started successfully
        """
        try:
            if self.is_recording:
                logger.warning("Real-time processing already running")
                return True
            
            # Set callbacks
            self.transcription_callback = transcription_callback
            self.error_callback = error_callback
            self.state_callback = state_callback
            
            # Initialize audio system if needed
            if not self.audio:
                if not self.initialize_audio_system():
                    raise AudioProcessorError("Failed to initialize audio system")
            
            # Ensure Whisper handler is available
            if not self.whisper_handler:
                raise AudioProcessorError("No Whisper handler available")
            
            # Clear stop event and queues
            self._stop_event.clear()
            self._clear_queues()
            
            # Start recording thread
            self.recording_thread = threading.Thread(
                target=self._recording_loop,
                name="AudioRecording"
            )
            self.recording_thread.daemon = True
            self.recording_thread.start()
            
            # Start processing thread
            self.processing_thread = threading.Thread(
                target=self._processing_loop,
                name="AudioProcessing"
            )
            self.processing_thread.daemon = True
            self.processing_thread.start()
            
            # Update state
            self._set_state(ProcessingState.RECORDING)
            self.is_recording = True
            self.is_processing = True
            
            logger.info("Real-time audio processing started")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start real-time processing: {e}")
            self._handle_error(e)
            return False
    
    def stop_real_time_processing(self) -> bool:
        """Stop real-time audio processing.
        
        Returns:
            True if real-time processing stopped successfully
        """
        try:
            if not self.is_recording:
                logger.info("Real-time processing not running")
                return True
            
            logger.info("Stopping real-time audio processing...")
            
            # Signal threads to stop
            self._stop_event.set()
            
            # Stop audio stream
            if self.input_stream:
                self.input_stream.stop_stream()
                self.input_stream.close()
                self.input_stream = None
            
            # Wait for threads to finish
            if self.recording_thread and self.recording_thread.is_alive():
                self.recording_thread.join(timeout=2.0)
            
            if self.processing_thread and self.processing_thread.is_alive():
                self.processing_thread.join(timeout=2.0)
            
            # Update state
            self.is_recording = False
            self.is_processing = False
            self._set_state(ProcessingState.IDLE)
            
            logger.info("Real-time audio processing stopped")
            return True
            
        except Exception as e:
            logger.error(f"Error stopping real-time processing: {e}")
            return False
    
    def pause_processing(self) -> bool:
        """Pause real-time processing."""
        try:
            if self.state == ProcessingState.RECORDING:
                self._set_state(ProcessingState.PAUSED)
                logger.info("Audio processing paused")
                return True
            return False
        except Exception as e:
            logger.error(f"Error pausing processing: {e}")
            return False
    
    def resume_processing(self) -> bool:
        """Resume real-time processing."""
        try:
            if self.state == ProcessingState.PAUSED:
                self._set_state(ProcessingState.RECORDING)
                logger.info("Audio processing resumed")
                return True
            return False
        except Exception as e:
            logger.error(f"Error resuming processing: {e}")
            return False
    
    def _recording_loop(self):
        """Main recording loop for real-time audio capture."""
        try:
            # Open audio stream
            self.input_stream = self.audio.open(
                format=self.format,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                input_device_index=self.input_device_index,
                frames_per_buffer=self.chunk_size,
                stream_callback=self._audio_callback
            )
            
            self.input_stream.start_stream()
            
            # Keep recording until stop event
            while not self._stop_event.is_set():
                time.sleep(0.1)
                
        except Exception as e:
            logger.error(f"Error in recording loop: {e}")
            self._handle_error(e)
    
    def _audio_callback(self, in_data, frame_count, time_info, status):
        """PyAudio callback for audio data."""
        try:
            if status:
                logger.warning(f"Audio callback status: {status}")
            
            # Convert bytes to numpy array
            audio_data = np.frombuffer(in_data, dtype=np.float32)
            
            # Create audio chunk
            chunk = AudioChunk(
                data=audio_data,
                timestamp=datetime.now(),
                sample_rate=self.sample_rate,
                chunk_id=self.total_chunks_processed
            )
            
            # Add to buffer and queue if not paused
            if self.state == ProcessingState.RECORDING:
                self.audio_buffer.extend(audio_data)
                
                # Add to processing queue if not full
                try:
                    self.audio_queue.put_nowait(chunk)
                except queue.Full:
                    logger.warning("Audio queue full, dropping chunk")
            
            self.total_chunks_processed += 1
            self.last_activity_time = datetime.now()
            
            return (None, pyaudio.paContinue)
            
        except Exception as e:
            logger.error(f"Error in audio callback: {e}")
            return (None, pyaudio.paAbort)
    
    def _processing_loop(self):
        """Main processing loop for audio transcription."""
        try:
            accumulated_audio = []
            last_transcription_time = time.time()
            
            while not self._stop_event.is_set():
                try:
                    # Get audio chunk from queue
                    chunk = self.audio_queue.get(timeout=1.0)
                    
                    # Accumulate audio data
                    accumulated_audio.extend(chunk.data)
                    
                    # Check if we have enough audio for transcription
                    current_time = time.time()
                    duration = len(accumulated_audio) / self.sample_rate
                    
                    should_transcribe = (
                        duration >= self.MIN_SPEECH_DURATION and
                        (current_time - last_transcription_time) >= 2.5  # Minimum 2.5 seconds between transcriptions for better quality
                    ) or duration >= self.MAX_SPEECH_DURATION
                    
                    if should_transcribe and len(accumulated_audio) > 0:
                        self._process_accumulated_audio(np.array(accumulated_audio))
                        accumulated_audio = []
                        last_transcription_time = current_time
                    
                except queue.Empty:
                    # Process any remaining audio if we have some
                    if len(accumulated_audio) > 0:
                        duration = len(accumulated_audio) / self.sample_rate
                        if duration >= self.MIN_SPEECH_DURATION:
                            self._process_accumulated_audio(np.array(accumulated_audio))
                            accumulated_audio = []
                    continue
                except Exception as e:
                    logger.error(f"Error in processing loop: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Fatal error in processing loop: {e}")
            self._handle_error(e)
    
    def _process_accumulated_audio(self, audio_data: np.ndarray):
        """Process accumulated audio data for transcription."""
        try:
            start_time = time.time()
            
            # Apply preprocessing
            processed_audio = self.preprocess_audio(audio_data)
            
            # Transcribe audio
            result = self.whisper_handler.transcribe_audio_array(
                processed_audio,
                sample_rate=self.sample_rate,
                word_timestamps=True
            )
            
            # Update statistics
            processing_time = time.time() - start_time
            self.total_processing_time += processing_time
            self.average_processing_time = self.total_processing_time / max(1, self.total_chunks_processed)
            
            # Call transcription callback if available
            if self.transcription_callback and result.text.strip():
                self.transcription_callback(result)
            
            logger.debug(f"Processed audio chunk: {len(audio_data)} samples, "
                        f"result: '{result.text[:50]}...', time: {processing_time:.2f}s")
            
        except Exception as e:
            logger.error(f"Error processing accumulated audio: {e}")
            self._handle_error(e)
    
    def _set_state(self, new_state: ProcessingState):
        """Set processing state and notify callback."""
        with self._lock:
            old_state = self.state
            self.state = new_state
            
            if self.state_callback and old_state != new_state:
                try:
                    self.state_callback(old_state, new_state)
                except Exception as e:
                    logger.error(f"Error in state callback: {e}")
    
    def _handle_error(self, error: Exception):
        """Handle processing errors."""
        self._set_state(ProcessingState.ERROR)
        
        if self.error_callback:
            try:
                self.error_callback(error)
            except Exception as e:
                logger.error(f"Error in error callback: {e}")
    
    def _clear_queues(self):
        """Clear all processing queues."""
        while not self.audio_queue.empty():
            try:
                self.audio_queue.get_nowait()
            except queue.Empty:
                break
        
        while not self.result_queue.empty():
            try:
                self.result_queue.get_nowait()
            except queue.Empty:
                break
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get current processing statistics."""
        return {
            'state': self.state.value,
            'is_recording': self.is_recording,
            'is_processing': self.is_processing,
            'total_chunks_processed': self.total_chunks_processed,
            'total_processing_time': self.total_processing_time,
            'average_processing_time': self.average_processing_time,
            'audio_queue_size': self.audio_queue.qsize(),
            'buffer_size': len(self.audio_buffer),
            'last_activity': self.last_activity_time.isoformat() if self.last_activity_time else None,
            'input_device': self.input_device_index,
            'sample_rate': self.sample_rate,
            'chunk_size': self.chunk_size
        }
    
    def cleanup(self):
        """Clean up resources."""
        try:
            # Stop processing
            self.stop_real_time_processing()
            
            # Close audio system
            if self.audio:
                self.audio.terminate()
                self.audio = None
            
            # Clear buffers
            self.audio_buffer.clear()
            self.speech_buffer.clear()
            self._clear_queues()
            
            logger.info("AudioProcessor cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
    
    def __enter__(self):
        """Context manager entry."""
        if not self.audio:
            self.initialize_audio_system()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.cleanup()
    
    def __del__(self):
        """Destructor."""
        try:
            self.cleanup()
        except Exception:
            pass
