"""File utility functions for the Offline AI Tool.

This module provides utilities for:
- File type detection and validation
- Safe file operations (read, write, delete)
- Directory management
- File size and format checks
- Cross-platform file handling
"""

from typing import Optional, List, Dict, Any, Union, Tuple, Generator
from pathlib import Path
import mimetypes
import logging
import os
import shutil
import hashlib
import tempfile
import stat
import time
from datetime import datetime
import json
import threading
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class FileOperationError(Exception):
    """Custom exception for file operation errors."""
    pass


class FileUtils:
    """Utility class for comprehensive file operations."""
    
    # Supported file formats
    AUDIO_EXTENSIONS = {
        '.wav', '.mp3', '.flac', '.ogg', '.m4a', '.aac', '.wma', '.opus'
    }
    
    DOCUMENT_EXTENSIONS = {
        '.pdf', '.docx', '.doc', '.txt', '.rtf', '.odt', '.pages'
    }
    
    IMAGE_EXTENSIONS = {
        '.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.tif', '.webp', '.svg'
    }
    
    VIDEO_EXTENSIONS = {
        '.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm', '.m4v'
    }
    
    ARCHIVE_EXTENSIONS = {
        '.zip', '.rar', '.7z', '.tar', '.gz', '.bz2', '.xz'
    }
    
    # MIME type mappings
    MIME_TYPE_MAP = {
        'audio': AUDIO_EXTENSIONS,
        'document': DOCUMENT_EXTENSIONS,
        'image': IMAGE_EXTENSIONS,
        'video': VIDEO_EXTENSIONS,
        'archive': ARCHIVE_EXTENSIONS
    }
    
    @staticmethod
    def get_file_type(file_path: Union[str, Path]) -> Optional[str]:
        """Detect file type from extension and MIME type.
        
        Args:
            file_path: Path to the file
            
        Returns:
            File type string ('audio', 'document', 'image', 'video', 'archive') or None
        """
        try:
            path = Path(file_path)
            extension = path.suffix.lower()
            
            # Check by extension first
            for file_type, extensions in FileUtils.MIME_TYPE_MAP.items():
                if extension in extensions:
                    return file_type
            
            # Fallback to MIME type detection
            mime_type, _ = mimetypes.guess_type(str(path))
            if mime_type:
                main_type = mime_type.split('/')[0]
                if main_type in ['audio', 'image', 'video']:
                    return main_type
                elif main_type == 'application':
                    if 'pdf' in mime_type:
                        return 'document'
                    elif any(doc_type in mime_type for doc_type in ['word', 'document', 'text']):
                        return 'document'
                elif main_type == 'text':
                    return 'document'
            
            return None
            
        except Exception as e:
            logger.error(f"Error detecting file type for {file_path}: {e}")
            return None
    
    @staticmethod
    def is_audio_file(file_path: Union[str, Path]) -> bool:
        """Check if file is an audio file.
        
        Args:
            file_path: Path to check
            
        Returns:
            True if audio file
        """
        return FileUtils.get_file_type(file_path) == 'audio'
    
    @staticmethod
    def is_document_file(file_path: Union[str, Path]) -> bool:
        """Check if file is a document file.
        
        Args:
            file_path: Path to check
            
        Returns:
            True if document file
        """
        return FileUtils.get_file_type(file_path) == 'document'
    
    @staticmethod
    def is_image_file(file_path: Union[str, Path]) -> bool:
        """Check if file is an image file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            True if file is an image file
        """
        image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.webp'}
        return file_path.suffix.lower() in image_extensions
    
    @staticmethod
    def get_file_size(file_path: Path) -> int:
        """Get file size in bytes.
        
        Args:
            file_path: Path to the file
            
        Returns:
            File size in bytes
        """
        try:
            return file_path.stat().st_size
        except (OSError, FileNotFoundError):
            return 0
    
    @staticmethod
    def ensure_directory_exists(directory_path: Path) -> bool:
        """Ensure directory exists, create if it doesn't.
        
        Args:
            directory_path: Path to the directory
            
        Returns:
            True if directory exists or was created successfully
        """
        try:
            directory_path.mkdir(parents=True, exist_ok=True)
            return True
        except OSError:
            return False
    
    @staticmethod
    def safe_delete_file(file_path: Path) -> bool:
        """Safely delete a file.
        
        Args:
            file_path: Path to the file to delete
            
        Returns:
            True if file was deleted successfully
        """
        try:
            if file_path.exists():
                file_path.unlink()
            return True
        except OSError:
            return False
