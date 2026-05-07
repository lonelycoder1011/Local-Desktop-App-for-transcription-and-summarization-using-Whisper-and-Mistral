"""Audio utility functions for the Offline AI Tool.

This module provides comprehensive utilities for:
- Audio format validation and conversion
- Audio file preprocessing and enhancement
- Sample rate and channel handling
- Audio quality analysis and optimization
- Real-time audio processing support
"""

from typing import Optional, Tuple, Dict, Any, Union, List
from pathlib import Path
import numpy as np
import logging
import wave
import struct
import math
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class AudioProcessingError(Exception):
    """Custom exception for audio processing errors."""
    pass


class AudioUtils:
    """Comprehensive utility class for audio processing operations."""
    
    # Supported audio formats
    SUPPORTED_FORMATS = {
        '.wav': 'WAV (Waveform Audio File Format)',
        '.mp3': 'MP3 (MPEG Audio Layer III)',
        '.flac': 'FLAC (Free Lossless Audio Codec)',
        '.ogg': 'OGG (Ogg Vorbis)',
        '.m4a': 'M4A (MPEG-4 Audio)',
        '.aac': 'AAC (Advanced Audio Coding)',
        '.wma': 'WMA (Windows Media Audio)',
        '.opus': 'OPUS (Opus Audio Codec)'
    }
    
    # Standard sample rates
    STANDARD_SAMPLE_RATES = [8000, 16000, 22050, 44100, 48000, 96000, 192000]
    
    # Audio quality thresholds
    QUALITY_THRESHOLDS = {
        'sample_rate': {'min': 8000, 'recommended': 16000, 'high': 44100},
        'bit_depth': {'min': 8, 'recommended': 16, 'high': 24},
        'snr_db': {'min': 20, 'good': 40, 'excellent': 60}
    }
    
    @staticmethod
    def validate_audio_format(file_path: Union[str, Path]) -> bool:
        """Validate if audio file format is supported.
        
        Args:
            file_path: Path to the audio file
            
        Returns:
            True if audio format is supported
        """
        try:
            path = Path(file_path)
            extension = path.suffix.lower()
            return extension in AudioUtils.SUPPORTED_FORMATS
        except Exception as e:
            logger.error(f"Error validating audio format for {file_path}: {e}")
            return False
    
    @staticmethod
    def get_audio_info(file_path: Union[str, Path]) -> Dict[str, Any]:
        """Get comprehensive audio file information.
        
        Args:
            file_path: Path to the audio file
            
        Returns:
            Dictionary containing detailed audio information
        """
        try:
            path = Path(file_path)
            if not path.exists():
                raise AudioProcessingError(f"Audio file does not exist: {file_path}")
            
            info = {
                'file_path': str(path),
                'file_name': path.name,
                'file_size_bytes': path.stat().st_size,
                'file_size_mb': path.stat().st_size / (1024 * 1024),
                'format': path.suffix.lower(),
                'format_description': AudioUtils.SUPPORTED_FORMATS.get(path.suffix.lower(), 'Unknown'),
                'is_supported': AudioUtils.validate_audio_format(path)
            }
            
            # Try to get detailed audio properties for WAV files
            if path.suffix.lower() == '.wav':
                try:
                    with wave.open(str(path), 'rb') as wav_file:
                        info.update({
                            'duration_seconds': wav_file.getnframes() / wav_file.getframerate(),
                            'sample_rate': wav_file.getframerate(),
                            'channels': wav_file.getnchannels(),
                            'bit_depth': wav_file.getsampwidth() * 8,
                            'total_frames': wav_file.getnframes(),
                            'compression': wav_file.getcomptype() or 'None'
                        })
                except Exception as e:
                    logger.warning(f"Could not read WAV details for {file_path}: {e}")
            
            # Estimate properties for other formats (would need additional libraries)
            if 'duration_seconds' not in info:
                info.update({
                    'duration_seconds': None,
                    'sample_rate': None,
                    'channels': None,
                    'bit_depth': None,
                    'total_frames': None,
                    'compression': 'Compressed'
                })
            
            return info
            
        except Exception as e:
            logger.error(f"Error getting audio info for {file_path}: {e}")
            return {'error': str(e)}
    
    @staticmethod
    def normalize_audio(audio_array: np.ndarray, target_level: float = 0.95) -> np.ndarray:
        """Normalize audio array to specified peak level.
        
        Args:
            audio_array: Input audio array
            target_level: Target peak level (0.0 to 1.0)
            
        Returns:
            Normalized audio array
        """
        try:
            if len(audio_array) == 0:
                return audio_array
            
            # Handle different array shapes
            if len(audio_array.shape) > 1:
                # Multi-channel audio
                max_val = np.max(np.abs(audio_array))
            else:
                # Single-channel audio
                max_val = np.max(np.abs(audio_array))
            
            if max_val > 0:
                scaling_factor = target_level / max_val
                normalized = audio_array * scaling_factor
                
                # Ensure we don't exceed the target level due to floating point precision
                normalized = np.clip(normalized, -target_level, target_level)
                
                logger.debug(f"Audio normalized: max_val={max_val:.4f}, scaling_factor={scaling_factor:.4f}")
                return normalized
            
            return audio_array
            
        except Exception as e:
            logger.error(f"Error normalizing audio: {e}")
            return audio_array
    
    @staticmethod
    def resample_audio(audio_array: np.ndarray, original_sr: int, target_sr: int) -> np.ndarray:
        """Resample audio to target sample rate using linear interpolation.
        
        Args:
            audio_array: Input audio array
            original_sr: Original sample rate
            target_sr: Target sample rate
            
        Returns:
            Resampled audio array
        """
        try:
            if original_sr == target_sr:
                return audio_array
            
            if len(audio_array) == 0:
                return audio_array
            
            # Calculate resampling ratio
            ratio = target_sr / original_sr
            
            # Calculate new length
            new_length = int(len(audio_array) * ratio)
            
            # Create new time indices
            original_indices = np.arange(len(audio_array))
            new_indices = np.linspace(0, len(audio_array) - 1, new_length)
            
            # Perform linear interpolation
            resampled = np.interp(new_indices, original_indices, audio_array)
            
            logger.debug(f"Audio resampled: {original_sr}Hz -> {target_sr}Hz, "
                        f"length: {len(audio_array)} -> {len(resampled)}")
            
            return resampled.astype(audio_array.dtype)
            
        except Exception as e:
            logger.error(f"Error resampling audio from {original_sr}Hz to {target_sr}Hz: {e}")
            return audio_array
    
    @staticmethod
    def convert_to_mono(audio_array: np.ndarray, method: str = 'average') -> np.ndarray:
        """Convert multi-channel audio to mono.
        
        Args:
            audio_array: Input audio array (can be multi-channel)
            method: Conversion method ('average', 'left', 'right', 'max')
            
        Returns:
            Mono audio array
        """
        try:
            if len(audio_array.shape) == 1:
                # Already mono
                return audio_array
            
            if len(audio_array.shape) > 2:
                raise AudioProcessingError(f"Unsupported audio array shape: {audio_array.shape}")
            
            # Handle stereo/multi-channel conversion
            if method == 'average':
                mono = np.mean(audio_array, axis=1)
            elif method == 'left':
                mono = audio_array[:, 0]
            elif method == 'right':
                mono = audio_array[:, -1]
            elif method == 'max':
                mono = np.max(audio_array, axis=1)
            else:
                raise AudioProcessingError(f"Unknown conversion method: {method}")
            
            logger.debug(f"Audio converted to mono using '{method}' method: "
                        f"{audio_array.shape} -> {mono.shape}")
            
            return mono
            
        except Exception as e:
            logger.error(f"Error converting audio to mono: {e}")
            return audio_array
    
    @staticmethod
    def detect_silence(audio_array: np.ndarray, threshold: float = 0.01, 
                      sample_rate: int = 16000) -> Tuple[float, float]:
        """Detect silence at the beginning and end of audio.
        
        Args:
            audio_array: Input audio array
            threshold: Silence detection threshold (0.0 to 1.0)
            sample_rate: Audio sample rate for time calculation
            
        Returns:
            Tuple of (start_silence_duration, end_silence_duration) in seconds
        """
        try:
            if len(audio_array) == 0:
                return (0.0, 0.0)
            
            # Convert to absolute values for threshold comparison
            abs_audio = np.abs(audio_array)
            
            # Find first non-silent sample
            start_idx = 0
            for i, sample in enumerate(abs_audio):
                if sample > threshold:
                    start_idx = i
                    break
            
            # Find last non-silent sample
            end_idx = len(abs_audio) - 1
            for i in range(len(abs_audio) - 1, -1, -1):
                if abs_audio[i] > threshold:
                    end_idx = i
                    break
            
            # Convert to time
            start_silence = start_idx / sample_rate
            end_silence = (len(abs_audio) - 1 - end_idx) / sample_rate
            
            logger.debug(f"Silence detected: start={start_silence:.3f}s, end={end_silence:.3f}s")
            
            return (start_silence, end_silence)
            
        except Exception as e:
            logger.error(f"Error detecting silence: {e}")
            return (0.0, 0.0)
    
    @staticmethod
    def trim_silence(audio_array: np.ndarray, threshold: float = 0.01, 
                    sample_rate: int = 16000, padding: float = 0.1) -> np.ndarray:
        """Trim silence from beginning and end of audio.
        
        Args:
            audio_array: Input audio array
            threshold: Silence detection threshold
            sample_rate: Audio sample rate
            padding: Padding to keep around non-silent audio (seconds)
            
        Returns:
            Trimmed audio array
        """
        try:
            if len(audio_array) == 0:
                return audio_array
            
            abs_audio = np.abs(audio_array)
            
            # Find non-silent region
            start_idx = 0
            end_idx = len(abs_audio) - 1
            
            for i, sample in enumerate(abs_audio):
                if sample > threshold:
                    start_idx = i
                    break
            
            for i in range(len(abs_audio) - 1, -1, -1):
                if abs_audio[i] > threshold:
                    end_idx = i
                    break
            
            # Add padding
            padding_samples = int(padding * sample_rate)
            start_idx = max(0, start_idx - padding_samples)
            end_idx = min(len(audio_array) - 1, end_idx + padding_samples)
            
            trimmed = audio_array[start_idx:end_idx + 1]
            
            logger.debug(f"Audio trimmed: {len(audio_array)} -> {len(trimmed)} samples")
            
            return trimmed
            
        except Exception as e:
            logger.error(f"Error trimming silence: {e}")
            return audio_array
    
    @staticmethod
    def apply_noise_reduction(audio_array: np.ndarray, noise_factor: float = 0.1) -> np.ndarray:
        """Apply basic noise reduction using spectral gating.
        
        Args:
            audio_array: Input audio array
            noise_factor: Noise reduction factor (0.0 to 1.0)
            
        Returns:
            Noise-reduced audio array
        """
        try:
            if len(audio_array) == 0 or noise_factor <= 0:
                return audio_array
            
            # Simple noise gate implementation
            abs_audio = np.abs(audio_array)
            noise_threshold = np.percentile(abs_audio, 10) * (1 + noise_factor)
            
            # Create mask for samples above noise threshold
            mask = abs_audio > noise_threshold
            
            # Apply soft gating
            gated_audio = audio_array.copy()
            gated_audio[~mask] *= (1 - noise_factor)
            
            logger.debug(f"Noise reduction applied: factor={noise_factor}, "
                        f"threshold={noise_threshold:.4f}")
            
            return gated_audio
            
        except Exception as e:
            logger.error(f"Error applying noise reduction: {e}")
            return audio_array
    
    @staticmethod
    def calculate_rms_level(audio_array: np.ndarray) -> float:
        """Calculate RMS (Root Mean Square) level of audio.
        
        Args:
            audio_array: Input audio array
            
        Returns:
            RMS level (0.0 to 1.0)
        """
        try:
            if len(audio_array) == 0:
                return 0.0
            
            rms = np.sqrt(np.mean(audio_array ** 2))
            return float(rms)
            
        except Exception as e:
            logger.error(f"Error calculating RMS level: {e}")
            return 0.0
    
    @staticmethod
    def calculate_snr(audio_array: np.ndarray, noise_start: int = 0, 
                     noise_end: int = 1000) -> float:
        """Calculate Signal-to-Noise Ratio (SNR) in dB.
        
        Args:
            audio_array: Input audio array
            noise_start: Start index for noise estimation
            noise_end: End index for noise estimation
            
        Returns:
            SNR in decibels
        """
        try:
            if len(audio_array) == 0:
                return 0.0
            
            # Estimate noise level from specified region
            noise_end = min(noise_end, len(audio_array))
            noise_samples = audio_array[noise_start:noise_end]
            
            if len(noise_samples) == 0:
                return 0.0
            
            noise_power = np.mean(noise_samples ** 2)
            signal_power = np.mean(audio_array ** 2)
            
            if noise_power <= 0:
                return float('inf')
            
            snr_db = 10 * np.log10(signal_power / noise_power)
            return float(snr_db)
            
        except Exception as e:
            logger.error(f"Error calculating SNR: {e}")
            return 0.0
    
    @staticmethod
    def analyze_audio_quality(audio_array: np.ndarray, sample_rate: int = 16000) -> Dict[str, Any]:
        """Analyze audio quality metrics.
        
        Args:
            audio_array: Input audio array
            sample_rate: Audio sample rate
            
        Returns:
            Dictionary with quality metrics
        """
        try:
            if len(audio_array) == 0:
                return {'error': 'Empty audio array'}
            
            # Calculate various quality metrics
            rms_level = AudioUtils.calculate_rms_level(audio_array)
            peak_level = np.max(np.abs(audio_array))
            snr_db = AudioUtils.calculate_snr(audio_array)
            
            # Dynamic range
            dynamic_range_db = 20 * np.log10(peak_level / (rms_level + 1e-10))
            
            # Clipping detection
            clipping_samples = np.sum(np.abs(audio_array) >= 0.99)
            clipping_percentage = (clipping_samples / len(audio_array)) * 100
            
            # Silence analysis
            start_silence, end_silence = AudioUtils.detect_silence(audio_array, sample_rate=sample_rate)
            
            quality_metrics = {
                'duration_seconds': len(audio_array) / sample_rate,
                'sample_rate': sample_rate,
                'rms_level': rms_level,
                'peak_level': peak_level,
                'snr_db': snr_db,
                'dynamic_range_db': dynamic_range_db,
                'clipping_samples': int(clipping_samples),
                'clipping_percentage': clipping_percentage,
                'start_silence_seconds': start_silence,
                'end_silence_seconds': end_silence,
                'is_clipped': clipping_percentage > 1.0,
                'quality_rating': AudioUtils._calculate_quality_rating(
                    snr_db, clipping_percentage, rms_level
                )
            }
            
            return quality_metrics
            
        except Exception as e:
            logger.error(f"Error analyzing audio quality: {e}")
            return {'error': str(e)}
    
    @staticmethod
    def _calculate_quality_rating(snr_db: float, clipping_percentage: float, 
                                rms_level: float) -> str:
        """Calculate overall quality rating based on metrics.
        
        Args:
            snr_db: Signal-to-noise ratio in dB
            clipping_percentage: Percentage of clipped samples
            rms_level: RMS level
            
        Returns:
            Quality rating string
        """
        try:
            score = 0
            
            # SNR scoring
            if snr_db >= 60:
                score += 40
            elif snr_db >= 40:
                score += 30
            elif snr_db >= 20:
                score += 20
            else:
                score += 10
            
            # Clipping penalty
            if clipping_percentage == 0:
                score += 30
            elif clipping_percentage < 0.1:
                score += 20
            elif clipping_percentage < 1.0:
                score += 10
            else:
                score += 0
            
            # Level scoring
            if 0.1 <= rms_level <= 0.7:
                score += 30
            elif 0.05 <= rms_level <= 0.9:
                score += 20
            else:
                score += 10
            
            # Convert to rating
            if score >= 90:
                return 'Excellent'
            elif score >= 70:
                return 'Good'
            elif score >= 50:
                return 'Fair'
            else:
                return 'Poor'
                
        except Exception:
            return 'Unknown'
    
    @staticmethod
    def generate_test_tone(frequency: float, duration: float, sample_rate: int = 44100, 
                          amplitude: float = 0.5) -> np.ndarray:
        """Generate a test tone for audio testing.
        
        Args:
            frequency: Tone frequency in Hz
            duration: Duration in seconds
            sample_rate: Sample rate
            amplitude: Amplitude (0.0 to 1.0)
            
        Returns:
            Generated tone as numpy array
        """
        try:
            t = np.linspace(0, duration, int(sample_rate * duration), False)
            tone = amplitude * np.sin(2 * np.pi * frequency * t)
            
            logger.debug(f"Generated test tone: {frequency}Hz, {duration}s, {sample_rate}Hz")
            
            return tone.astype(np.float32)
            
        except Exception as e:
            logger.error(f"Error generating test tone: {e}")
            return np.array([])
    
    @staticmethod
    @contextmanager
    def temporary_audio_file(audio_array: np.ndarray, sample_rate: int = 16000, 
                           format: str = 'wav'):
        """Context manager for creating temporary audio files.
        
        Args:
            audio_array: Audio data
            sample_rate: Sample rate
            format: Audio format
            
        Yields:
            Path to temporary audio file
        """
        import tempfile
        
        temp_file = None
        try:
            # Create temporary file
            fd, temp_path = tempfile.mkstemp(suffix=f'.{format}')
            os.close(fd)
            temp_file = Path(temp_path)
            
            # Write audio data (simplified for WAV)
            if format.lower() == 'wav':
                AudioUtils._write_wav_file(temp_file, audio_array, sample_rate)
            
            yield temp_file
            
        finally:
            if temp_file and temp_file.exists():
                try:
                    temp_file.unlink()
                except Exception as e:
                    logger.warning(f"Failed to cleanup temporary audio file: {e}")
    
    @staticmethod
    def _write_wav_file(file_path: Path, audio_array: np.ndarray, sample_rate: int):
        """Write audio array to WAV file.
        
        Args:
            file_path: Output file path
            audio_array: Audio data
            sample_rate: Sample rate
        """
        try:
            # Normalize to 16-bit range
            if audio_array.dtype != np.int16:
                # Convert float to int16
                audio_int16 = (audio_array * 32767).astype(np.int16)
            else:
                audio_int16 = audio_array
            
            with wave.open(str(file_path), 'wb') as wav_file:
                wav_file.setnchannels(1)  # Mono
                wav_file.setsampwidth(2)  # 16-bit
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_int16.tobytes())
                
        except Exception as e:
            raise AudioProcessingError(f"Error writing WAV file: {e}")
