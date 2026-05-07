# API Reference

## Offline AI Tool for Dictation & Document Processing

This document provides comprehensive technical documentation for the Offline AI Tool API, including all classes, methods, and integration points.

## Table of Contents

1. [Core Components](#core-components)
2. [Audio Processing](#audio-processing)
3. [Document Processing](#document-processing)
4. [Text Analysis](#text-analysis)
5. [Search and Query](#search-and-query)
6. [Vector Storage](#vector-storage)
7. [LLM Integration](#llm-integration)
8. [GUI Components](#gui-components)
9. [Configuration](#configuration)
10. [Error Handling](#error-handling)

## Core Components

### AudioProcessor

Main class for audio processing and transcription.

```python
from src.core.audio_processor import AudioProcessor, AudioConfig

class AudioProcessor:
    def __init__(self, config: AudioConfig = None):
        pass
    
    def process_audio_file(self, file_path: str) -> AudioResult:
        pass
    
    def process_audio_batch(self, file_paths: List[str]) -> List[AudioResult]:
        pass
    
    def start_recording(self, output_path: str = None) -> bool:
        pass
    
    def stop_recording(self) -> AudioResult:
        pass
    
    def get_available_devices(self) -> List[AudioDevice]:
        pass
```

**Parameters:**
- `config`: AudioConfig object with processing settings
- `file_path`: Path to audio file for processing
- `file_paths`: List of audio file paths for batch processing
- `output_path`: Optional path for recording output

**Returns:**
- `AudioResult`: Contains transcription, metadata, and confidence scores
- `List[AudioResult]`: Batch processing results
- `bool`: Success status for recording operations
- `List[AudioDevice]`: Available audio input devices

**Example:**
```python
# Initialize processor
processor = AudioProcessor()

# Process single file
result = processor.process_audio_file("recording.wav")
print(f"Transcription: {result.transcription}")
print(f"Confidence: {result.confidence}")

# Batch processing
results = processor.process_audio_batch(["file1.wav", "file2.mp3"])
for result in results:
    print(f"File: {result.file_path}, Text: {result.transcription}")
```

### DocumentProcessor

Handles document parsing and text extraction.

```python
from src.core.document_processor import DocumentProcessor, ProcessingConfig

class DocumentProcessor:
    def __init__(self, config: ProcessingConfig = None):
        pass
    
    def process_document(self, file_path: str) -> ProcessingResult:
        pass
    
    def process_batch(self, file_paths: List[str]) -> List[ProcessingResult]:
        pass
    
    def extract_text(self, file_path: str) -> str:
        pass
    
    def extract_metadata(self, file_path: str) -> DocumentMetadata:
        pass
    
    def detect_document_type(self, file_path: str) -> DocumentType:
        pass
```

**Methods:**
- `process_document()`: Complete document processing with text and metadata
- `process_batch()`: Process multiple documents simultaneously
- `extract_text()`: Extract only text content
- `extract_metadata()`: Extract only document metadata
- `detect_document_type()`: Identify document format

**Example:**
```python
# Initialize processor
processor = DocumentProcessor()

# Process document
result = processor.process_document("document.pdf")
print(f"Text: {result.text}")
print(f"Pages: {result.page_count}")
print(f"Author: {result.metadata.author}")

# Batch processing
results = processor.process_batch(["doc1.pdf", "doc2.docx"])
```

## Audio Processing

### AudioConfig

Configuration class for audio processing settings.

```python
@dataclass
class AudioConfig:
    sample_rate: int = 16000
    channels: int = 1
    chunk_size: int = 1024
    format: AudioFormat = AudioFormat.WAV
    quality: AudioQuality = AudioQuality.MEDIUM
    language: str = "en"
    model_size: str = "base"
    enable_vad: bool = True
    noise_reduction: bool = True
```

### AudioResult

Result container for audio processing operations.

```python
@dataclass
class AudioResult:
    transcription: str
    confidence: float
    language: str
    duration: float
    file_path: str
    metadata: AudioMetadata
    segments: List[AudioSegment]
    processing_time: float
```

### WhisperHandler

Low-level interface to Whisper transcription models.

```python
from src.models.whisper_handler import WhisperHandler, WhisperConfig

class WhisperHandler:
    def __init__(self, model_name: str = "base"):
        pass
    
    def transcribe(self, audio_path: str, **kwargs) -> WhisperResult:
        pass
    
    def transcribe_with_timestamps(self, audio_path: str) -> WhisperResult:
        pass
    
    def detect_language(self, audio_path: str) -> str:
        pass
    
    def get_available_models(self) -> List[str]:
        pass
    
    def load_model(self, model_name: str) -> bool:
        pass
```

**Example:**
```python
# Initialize handler
handler = WhisperHandler("medium")

# Transcribe with timestamps
result = handler.transcribe_with_timestamps("audio.wav")
for segment in result.segments:
    print(f"{segment.start:.2f}s - {segment.end:.2f}s: {segment.text}")
```

## Document Processing

### ProcessingConfig

Configuration for document processing operations.

```python
@dataclass
class ProcessingConfig:
    extract_images: bool = True
    extract_tables: bool = True
    ocr_language: str = "eng"
    pdf_quality: str = "medium"
    enable_ocr: bool = True
    preserve_formatting: bool = True
    extract_metadata: bool = True
```

### ProcessingResult

Complete result from document processing.

```python
@dataclass
class ProcessingResult:
    text: str
    metadata: DocumentMetadata
    pages: List[PageContent]
    images: List[ImageInfo]
    tables: List[TableData]
    processing_time: float
    file_path: str
    document_type: DocumentType
```

### DocumentMetadata

Comprehensive metadata container.

```python
@dataclass
class DocumentMetadata:
    title: str
    author: str
    subject: str
    creator: str
    producer: str
    creation_date: datetime
    modification_date: datetime
    keywords: List[str]
    page_count: int
    file_size: int
    language: str
    custom_fields: Dict[str, Any]
```

## Text Analysis

### TextProcessor

Advanced text analysis and NLP processing.

```python
from src.core.text_processor import TextProcessor, AnalysisConfig

class TextProcessor:
    def __init__(self, config: AnalysisConfig = None)
    def analyze_text(self, text: str) -> TextAnalysisResult
    def extract_keywords(self, text: str, top_k: int = 10) -> List[Keyword]
    def detect_language(self, text: str) -> str
    def extract_entities(self, text: str) -> List[Entity]
    def calculate_readability(self, text: str) -> ReadabilityScore
    def get_text_statistics(self, text: str) -> TextStatistics
```

**Example:**
```python
# Initialize processor
processor = TextProcessor()

# Analyze text
result = processor.analyze_text("Your text here...")
print(f"Language: {result.language}")
print(f"Keywords: {result.keywords}")
print(f"Entities: {result.entities}")
print(f"Readability: {result.readability_score}")
```

### TextAnalysisResult

Complete text analysis results.

```python
@dataclass
class TextAnalysisResult:
    text: str
    language: str
    keywords: List[Keyword]
    entities: List[Entity]
    sentiment: SentimentScore
    readability_score: float
    statistics: TextStatistics
    topics: List[Topic]
    processing_time: float
```

## Search and Query

### SearchQuerySystem

Advanced search and query processing system.

```python
from src.core.search_query_system import SearchQuerySystem, QueryContext

class SearchQuerySystem:
    def __init__(self, vector_store=None, text_processor=None)
    def search(self, query: str, **kwargs) -> SearchResults
    def semantic_search(self, query: str, k: int = 10) -> SearchResults
    def keyword_search(self, query: str, **kwargs) -> SearchResults
    def hybrid_search(self, query: str, **kwargs) -> SearchResults
    def add_document(self, text: str, metadata: dict) -> str
    def update_document(self, doc_id: str, text: str, metadata: dict)
    def remove_document(self, doc_id: str)
```

**Parameters:**
- `query`: Search query string
- `k`: Number of results to return
- `metadata`: Document metadata for filtering
- `doc_id`: Document identifier

**Example:**
```python
# Initialize search system
search = SearchQuerySystem()

# Add documents
doc_id = search.add_document("Document content...", {"title": "Example"})

# Search
results = search.search("machine learning")
for result in results.results:
    print(f"Title: {result.title}")
    print(f"Score: {result.relevance_score}")
    print(f"Snippet: {result.snippet}")
```

### SearchResults

Search operation results container.

```python
@dataclass
class SearchResults:
    results: List[SearchResultItem]
    total_results: int
    search_time: float
    query: str
    facets: Dict[str, List[str]]
    suggestions: List[str]
    query_expansion: List[str]
```

## Vector Storage

### VectorStore

FAISS-based vector storage and similarity search.

```python
from src.core.vector_store import VectorStore, IndexType

class VectorStore:
    def __init__(self, embedding_handler=None, index_type=IndexType.FLAT)
    def add_documents(self, texts: List[str], metadatas: List[dict]) -> List[str]
    def search_similar(self, query: str, k: int = 10, **kwargs) -> List[SearchResult]
    def search_by_embedding(self, embedding: np.ndarray, k: int = 10) -> List[SearchResult]
    def update_document(self, doc_id: str, text: str = None, metadata: dict = None)
    def remove_document(self, doc_id: str)
    def save_index(self, path: Path)
    def load_index(self, path: Path)
```

**Example:**
```python
# Initialize vector store
store = VectorStore(index_type=IndexType.HNSW)

# Add documents
doc_ids = store.add_documents(
    texts=["Document 1 content", "Document 2 content"],
    metadatas=[{"title": "Doc 1"}, {"title": "Doc 2"}]
)

# Search
results = store.search_similar("search query", k=5)
for result in results:
    print(f"Document: {result.document_id}")
    print(f"Similarity: {result.similarity_score}")
```

## LLM Integration

### LLMHandler

Integration with Ollama for local language models.

```python
from src.models.llm_handler import LLMHandler, GenerationConfig

class LLMHandler:
    def __init__(self, model_name: str = "llama2")
    def generate_text(self, prompt: str, config: GenerationConfig = None) -> GenerationResult
    def chat(self, message: str, context: ConversationContext = None) -> GenerationResult
    def answer_question(self, question: str, context: str) -> GenerationResult
    def summarize_text(self, text: str, length: str = "medium") -> GenerationResult
    def load_model(self, model_name: str) -> bool
    def get_available_models(self) -> List[str]
```

**Example:**
```python
# Initialize LLM handler
llm = LLMHandler("llama2")
llm.load_model()

# Generate text
config = GenerationConfig(temperature=0.7, max_tokens=200)
result = llm.generate_text("Write about AI", config)
print(result.text)

# Question answering
answer = llm.answer_question(
    question="What is machine learning?",
    context="Machine learning is a subset of AI..."
)
print(answer.text)
```

### GenerationConfig

Configuration for text generation.

```python
@dataclass
class GenerationConfig:
    temperature: float = 0.7
    max_tokens: int = 500
    top_p: float = 0.9
    top_k: int = 50
    repeat_penalty: float = 1.1
    stop_sequences: List[str] = None
    stream: bool = False
```

## GUI Components

### MainWindow

Main application window with tabbed interface.

```python
from src.gui.main_window import MainWindow, WindowConfig

class MainWindow:
    def __init__(self, settings=None)
    def create_window(self) -> tk.Tk
    def show(self)
    def hide(self)
    def update_status(self, message: str, progress: float = None)
    def add_tab(self, name: str, widget: tk.Widget)
    def remove_tab(self, name: str)
    def set_theme(self, theme: Theme)
```

### AudioTab

Audio processing interface component.

```python
from src.gui.audio_tab import AudioTab

class AudioTab:
    def __init__(self, parent, audio_processor=None)
    def create_widgets(self)
    def start_recording(self)
    def stop_recording(self)
    def process_files(self, file_paths: List[str])
    def export_results(self, format: str, output_path: str)
    def set_callbacks(self, **callbacks)
```

## Configuration

### Settings

Global application settings management.

```python
from src.config.settings import Settings

class Settings:
    def __init__(self, config_path: str = None)
    def get(self, key: str, default=None) -> Any
    def set(self, key: str, value: Any)
    def save(self)
    def load(self)
    def reset_to_defaults(self)
    def get_section(self, section: str) -> Dict[str, Any]
    def set_section(self, section: str, values: Dict[str, Any])
```

**Example:**
```python
# Initialize settings
settings = Settings()

# Get/set values
audio_quality = settings.get("audio.quality", "medium")
settings.set("audio.quality", "high")

# Work with sections
audio_settings = settings.get_section("audio")
settings.set_section("processing", {
    "threads": 4,
    "batch_size": 32
})

# Save changes
settings.save()
```

## Error Handling

### Custom Exceptions

Application-specific exception classes.

```python
# Base exception
class OfflineAIToolError(Exception):
    pass

# Component-specific exceptions
class AudioProcessingError(OfflineAIToolError):
    pass

class DocumentProcessingError(OfflineAIToolError):
    pass

class SearchError(OfflineAIToolError):
    pass

class VectorStoreError(OfflineAIToolError):
    pass

class LLMHandlerError(OfflineAIToolError):
    pass
```

### ErrorHandler

Centralized error handling and logging.

```python
from src.utils.error_handler import ErrorHandler, initialize_error_handler

class ErrorHandler:
    def __init__(self, log_level: str = "INFO")
    def handle_exception(self, exc: Exception, context: str = None)
    def log_error(self, message: str, exc: Exception = None)
    def log_warning(self, message: str)
    def log_info(self, message: str)
    def get_error_stats(self) -> Dict[str, int]
```

**Example:**
```python
# Initialize error handler
error_handler = initialize_error_handler()

# Handle exceptions
try:
    # Some operation
    pass
except Exception as e:
    error_handler.handle_exception(e, "Audio processing")

# Direct logging
error_handler.log_info("Processing started")
error_handler.log_warning("Low disk space")
error_handler.log_error("Failed to load model", exception)
```

## Integration Examples

### Complete Workflow Example

```python
from src.core.audio_processor import AudioProcessor
from src.core.document_processor import DocumentProcessor
from src.core.search_query_system import SearchQuerySystem
from src.core.vector_store import VectorStore
from src.models.embedding_handler import EmbeddingHandler

# Initialize components
embedding_handler = EmbeddingHandler()
vector_store = VectorStore(embedding_handler)
search_system = SearchQuerySystem(vector_store)
audio_processor = AudioProcessor()
doc_processor = DocumentProcessor()

# Process audio file
audio_result = audio_processor.process_audio_file("meeting.wav")
transcription = audio_result.transcription

# Add to search index
doc_id = search_system.add_document(
    text=transcription,
    metadata={
        "title": "Meeting Recording",
        "type": "audio",
        "date": audio_result.metadata.creation_date
    }
)

# Process related document
doc_result = doc_processor.process_document("meeting_notes.pdf")
search_system.add_document(
    text=doc_result.text,
    metadata={
        "title": doc_result.metadata.title,
        "type": "document",
        "author": doc_result.metadata.author
    }
)

# Search across all content
results = search_system.search("action items from meeting")
for result in results.results:
    print(f"Found in {result.metadata['type']}: {result.snippet}")
```

---

*For usage examples, see the [User Guide](user_guide.md)*
*For installation instructions, see [Installation Guide](installation.md)*
*For system design, see [Architecture Guide](architecture.md)*

*Last updated: September 2024*
*Version: 1.0.0*
