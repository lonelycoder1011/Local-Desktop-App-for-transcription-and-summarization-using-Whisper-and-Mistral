"""
Offline AI Tool for Dictation & Document Processing

A comprehensive offline AI application that provides:
- Real-time speech-to-text dictation using Whisper
- Document processing (PDF, Word, text, scanned images)
- Text analysis, summarization, and categorization
- Semantic search and query capabilities
- Vector-based document storage and retrieval
- AI-powered content enhancement
- Professional GUI interface

The application is designed to work completely offline for privacy and security.
"""

__version__ = "1.0.0"
__author__ = "Offline AI Tool Team"
__description__ = "Offline AI Tool for Dictation & Document Processing"

# Main application entry point
from .src.main import main

__all__ = [
    "main",
    "__version__",
    "__author__",
    "__description__"
]
