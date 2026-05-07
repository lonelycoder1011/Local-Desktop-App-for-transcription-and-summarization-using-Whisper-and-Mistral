"""Validation utility functions for the Offline AI Tool.

This module provides comprehensive utilities for:
- Input validation functions with detailed error reporting
- File format validators with security checks
- Audio quality checks and validation
- Error handling utilities and custom exceptions
- Data type and range validation
"""

from typing import Optional, Dict, Any, List, Union, Tuple, Callable
from pathlib import Path
import logging
import re
import os
import mimetypes
import numpy as np
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Custom exception for validation errors."""
    
    def __init__(self, message: str, error_code: str = None, details: Dict[str, Any] = None):
        super().__init__(message)
        self.error_code = error_code
        self.details = details or {}


class ValidationResult:
    """Container for validation results with detailed information."""
    
    def __init__(self, is_valid: bool, message: str = "", 
                 warnings: List[str] = None, details: Dict[str, Any] = None):
        self.is_valid = is_valid
        self.message = message
        self.warnings = warnings or []
        self.details = details or {}
    
    def __bool__(self):
        return self.is_valid
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'is_valid': self.is_valid,
            'message': self.message,
            'warnings': self.warnings,
            'details': self.details
        }


class Validation:
    """Comprehensive utility class for validation operations."""
    
    # File size limits (in bytes)
    MAX_FILE_SIZES = {
        'audio': 500 * 1024 * 1024,  # 500MB
        'document': 100 * 1024 * 1024,  # 100MB
        'image': 50 * 1024 * 1024,  # 50MB
        'general': 1024 * 1024 * 1024  # 1GB
    }
    
    # Dangerous file extensions
    DANGEROUS_EXTENSIONS = {
        '.exe', '.bat', '.cmd', '.com', '.pif', '.scr', '.vbs', '.js',
        '.jar', '.app', '.deb', '.pkg', '.dmg', '.msi', '.dll', '.so'
    }
    
    # Valid filename characters pattern
    VALID_FILENAME_PATTERN = re.compile(r'^[a-zA-Z0-9._\-\s()[\]{}]+$')
    
    @staticmethod
    def validate_file_path(file_path: Union[str, Path]) -> ValidationResult:
        """Validate file path exists and is accessible with security checks.
        
        Args:
            file_path: Path to validate
            
        Returns:
            ValidationResult with detailed validation information
        """
        try:
            path = Path(file_path)
            details = {'path': str(path), 'absolute_path': str(path.absolute())}
            warnings = []
            
            # Check if path exists
            if not path.exists():
                return ValidationResult(
                    False, f"File does not exist: {file_path}", 
                    details=details
                )
            
            # Check if it's actually a file
            if not path.is_file():
                return ValidationResult(
                    False, f"Path is not a file: {file_path}",
                    details=details
                )
            
            # Security checks
            extension = path.suffix.lower()
            if extension in Validation.DANGEROUS_EXTENSIONS:
                return ValidationResult(
                    False, f"Potentially dangerous file type: {extension}",
                    details={**details, 'security_risk': True}
                )
            
            # Check filename for suspicious characters
            if not Validation.VALID_FILENAME_PATTERN.match(path.name):
                warnings.append("Filename contains unusual characters")
            
            # Check file permissions
            if not os.access(path, os.R_OK):
                return ValidationResult(
                    False, f"File is not readable: {file_path}",
                    details=details
                )
            
            # Get file stats
            stat_info = path.stat()
            details.update({
                'size_bytes': stat_info.st_size,
                'size_mb': stat_info.st_size / (1024 * 1024),
                'modified': datetime.fromtimestamp(stat_info.st_mtime).isoformat(),
                'permissions': oct(stat_info.st_mode)[-3:]
            })
            
            # Check file size
            if stat_info.st_size == 0:
                warnings.append("File is empty")
            elif stat_info.st_size > Validation.MAX_FILE_SIZES['general']:
                warnings.append(f"File is very large: {details['size_mb']:.1f}MB")
            
            return ValidationResult(
                True, f"Valid file: {path.name}",
                warnings=warnings, details=details
            )
            
        except Exception as e:
            logger.error(f"Error validating file path {file_path}: {e}")
            return ValidationResult(
                False, f"Validation error: {str(e)}",
                details={'error': str(e)}
            )
    
    @staticmethod
    def validate_directory_path(dir_path: Union[str, Path]) -> ValidationResult:
        """Validate directory path with comprehensive checks.
        
        Args:
            dir_path: Directory path to validate
            
        Returns:
            ValidationResult with detailed validation information
        """
        try:
            path = Path(dir_path)
            details = {'path': str(path), 'absolute_path': str(path.absolute())}
            warnings = []
            
            # Check if path exists
            if not path.exists():
                return ValidationResult(
                    False, f"Directory does not exist: {dir_path}",
                    details=details
                )
            
            # Check if it's actually a directory
            if not path.is_dir():
                return ValidationResult(
                    False, f"Path is not a directory: {dir_path}",
                    details=details
                )
            
            # Check permissions
            if not os.access(path, os.R_OK):
                return ValidationResult(
                    False, f"Directory is not readable: {dir_path}",
                    details=details
                )
            
            if not os.access(path, os.W_OK):
                warnings.append("Directory is not writable")
            
            # Get directory stats
            try:
                file_count = len(list(path.iterdir()))
                details['file_count'] = file_count
                
                if file_count == 0:
                    warnings.append("Directory is empty")
                elif file_count > 10000:
                    warnings.append(f"Directory contains many files: {file_count}")
                    
            except PermissionError:
                warnings.append("Cannot count files in directory")
            
            return ValidationResult(
                True, f"Valid directory: {path.name}",
                warnings=warnings, details=details
            )
            
        except Exception as e:
            logger.error(f"Error validating directory path {dir_path}: {e}")
            return ValidationResult(
                False, f"Validation error: {str(e)}",
                details={'error': str(e)}
            )
    
    @staticmethod
    def validate_audio_file(file_path: Union[str, Path]) -> ValidationResult:
        """Comprehensive audio file validation.
        
        Args:
            file_path: Path to audio file
            
        Returns:
            ValidationResult with detailed audio validation information
        """
        try:
            # First validate as general file
            file_result = Validation.validate_file_path(file_path)
            if not file_result.is_valid:
                return file_result
            
            path = Path(file_path)
            details = file_result.details.copy()
            warnings = file_result.warnings.copy()
            
            # Import audio utils for validation
            from .audio_utils import AudioUtils
            
            # Check if it's a supported audio format
            if not AudioUtils.validate_audio_format(path):
                return ValidationResult(
                    False, f"Unsupported audio format: {path.suffix}",
                    details=details
                )
            
            # Check file size limits for audio
            if details['size_bytes'] > Validation.MAX_FILE_SIZES['audio']:
                return ValidationResult(
                    False, f"Audio file too large: {details['size_mb']:.1f}MB "
                          f"(max: {Validation.MAX_FILE_SIZES['audio'] / (1024*1024):.0f}MB)",
                    details=details
                )
            
            # Get audio-specific information
            try:
                audio_info = AudioUtils.get_audio_info(path)
                if 'error' in audio_info:
                    warnings.append(f"Could not read audio metadata: {audio_info['error']}")
                else:
                    details.update(audio_info)
                    
                    # Validate audio properties
                    if audio_info.get('duration_seconds'):
                        duration = audio_info['duration_seconds']
                        if duration < 0.1:
                            warnings.append("Audio duration is very short")
                        elif duration > 3600:  # 1 hour
                            warnings.append(f"Audio duration is very long: {duration/60:.1f} minutes")
                    
                    if audio_info.get('sample_rate'):
                        sr = audio_info['sample_rate']
                        if sr < 8000:
                            warnings.append(f"Low sample rate: {sr}Hz")
                        elif sr > 96000:
                            warnings.append(f"Very high sample rate: {sr}Hz")
                    
                    if audio_info.get('channels'):
                        channels = audio_info['channels']
                        if channels > 2:
                            warnings.append(f"Multi-channel audio: {channels} channels")
                            
            except Exception as e:
                warnings.append(f"Could not analyze audio properties: {e}")
            
            return ValidationResult(
                True, f"Valid audio file: {path.name}",
                warnings=warnings, details=details
            )
            
        except Exception as e:
            logger.error(f"Error validating audio file {file_path}: {e}")
            return ValidationResult(
                False, f"Audio validation error: {str(e)}",
                details={'error': str(e)}
            )
    
    @staticmethod
    def validate_text_input(text: str, min_length: int = 1, max_length: int = 10000,
                          allowed_chars: Optional[str] = None) -> ValidationResult:
        """Validate text input with comprehensive checks.
        
        Args:
            text: Text to validate
            min_length: Minimum allowed length
            max_length: Maximum allowed length
            allowed_chars: Pattern of allowed characters (regex)
            
        Returns:
            ValidationResult with detailed text validation information
        """
        try:
            details = {
                'length': len(text),
                'min_length': min_length,
                'max_length': max_length
            }
            warnings = []
            
            # Length validation
            if len(text) < min_length:
                return ValidationResult(
                    False, f"Text too short: {len(text)} chars (min: {min_length})",
                    details=details
                )
            
            if len(text) > max_length:
                return ValidationResult(
                    False, f"Text too long: {len(text)} chars (max: {max_length})",
                    details=details
                )
            
            # Character validation
            if allowed_chars:
                pattern = re.compile(allowed_chars)
                if not pattern.match(text):
                    return ValidationResult(
                        False, "Text contains invalid characters",
                        details=details
                    )
            
            # Content analysis
            if text.strip() == "":
                warnings.append("Text is empty or only whitespace")
            
            # Check for suspicious patterns
            suspicious_patterns = [
                (r'<script', 'Contains script tags'),
                (r'javascript:', 'Contains JavaScript'),
                (r'data:.*base64', 'Contains base64 data URLs'),
                (r'\\x[0-9a-fA-F]{2}', 'Contains hex escape sequences')
            ]
            
            for pattern, description in suspicious_patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    warnings.append(description)
            
            # Text statistics
            details.update({
                'word_count': len(text.split()),
                'line_count': text.count('\n') + 1,
                'char_count_no_spaces': len(text.replace(' ', '')),
                'has_special_chars': bool(re.search(r'[^\w\s]', text))
            })
            
            return ValidationResult(
                True, "Valid text input",
                warnings=warnings, details=details
            )
            
        except Exception as e:
            logger.error(f"Error validating text input: {e}")
            return ValidationResult(
                False, f"Text validation error: {str(e)}",
                details={'error': str(e)}
            )
    
    @staticmethod
    def validate_numeric_input(value: Union[int, float, str], 
                             min_value: Optional[Union[int, float]] = None,
                             max_value: Optional[Union[int, float]] = None,
                             data_type: type = float) -> ValidationResult:
        """Validate numeric input with range checks.
        
        Args:
            value: Value to validate
            min_value: Minimum allowed value
            max_value: Maximum allowed value
            data_type: Expected data type (int or float)
            
        Returns:
            ValidationResult with detailed numeric validation information
        """
        try:
            details = {
                'original_value': value,
                'data_type': data_type.__name__,
                'min_value': min_value,
                'max_value': max_value
            }
            warnings = []
            
            # Type conversion
            try:
                if isinstance(value, str):
                    converted_value = data_type(value)
                else:
                    converted_value = data_type(value)
                    
                details['converted_value'] = converted_value
                
            except (ValueError, TypeError) as e:
                return ValidationResult(
                    False, f"Cannot convert to {data_type.__name__}: {value}",
                    details=details
                )
            
            # Range validation
            if min_value is not None and converted_value < min_value:
                return ValidationResult(
                    False, f"Value too small: {converted_value} < {min_value}",
                    details=details
                )
            
            if max_value is not None and converted_value > max_value:
                return ValidationResult(
                    False, f"Value too large: {converted_value} > {max_value}",
                    details=details
                )
            
            # Special value checks
            if data_type == float:
                if np.isnan(converted_value):
                    return ValidationResult(
                        False, "Value is NaN (Not a Number)",
                        details=details
                    )
                
                if np.isinf(converted_value):
                    return ValidationResult(
                        False, "Value is infinite",
                        details=details
                    )
                
                # Check for very small or large values
                if abs(converted_value) < 1e-10 and converted_value != 0:
                    warnings.append("Value is very close to zero")
                elif abs(converted_value) > 1e10:
                    warnings.append("Value is very large")
            
            return ValidationResult(
                True, f"Valid {data_type.__name__}: {converted_value}",
                warnings=warnings, details=details
            )
            
        except Exception as e:
            logger.error(f"Error validating numeric input: {e}")
            return ValidationResult(
                False, f"Numeric validation error: {str(e)}",
                details={'error': str(e)}
            )
    
    @staticmethod
    def create_validation_report(results: List[ValidationResult]) -> Dict[str, Any]:
        """Create a comprehensive validation report from multiple results.
        
        Args:
            results: List of ValidationResult objects
            
        Returns:
            Dictionary with comprehensive validation report
        """
        try:
            total_results = len(results)
            valid_results = sum(1 for r in results if r.is_valid)
            invalid_results = total_results - valid_results
            
            all_warnings = []
            all_errors = []
            
            for result in results:
                all_warnings.extend(result.warnings)
                if not result.is_valid:
                    all_errors.append(result.message)
            
            report = {
                'timestamp': datetime.now().isoformat(),
                'summary': {
                    'total_validations': total_results,
                    'valid_count': valid_results,
                    'invalid_count': invalid_results,
                    'success_rate': (valid_results / total_results * 100) if total_results > 0 else 0,
                    'warning_count': len(all_warnings),
                    'error_count': len(all_errors)
                },
                'warnings': all_warnings,
                'errors': all_errors,
                'detailed_results': [result.to_dict() for result in results]
            }
            
            return report
            
        except Exception as e:
            logger.error(f"Error creating validation report: {e}")
            return {'error': str(e)}
