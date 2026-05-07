"""Core processing modules for the Offline AI Tool.

This package contains the main processing engines:
- AudioProcessor: Handles audio input and speech-to-text conversion
- DocumentProcessor: Processes various document formats
- TextProcessor: Advanced text analysis and processing
- VectorStore: Manages embeddings and similarity search
"""

from .audio_processor import AudioProcessor
from .document_processor import DocumentProcessor
from .text_processor import TextProcessor
from .vector_store import VectorStore

__all__ = [
    "AudioProcessor",
    "DocumentProcessor", 
    "TextProcessor",
    "VectorStore"
]
