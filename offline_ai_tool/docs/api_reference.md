# API Reference

This document provides technical API documentation for the Offline AI Tool for Dictation & Document Processing.

## Table of Contents

1. [Core Modules](#core-modules)
2. [Model Handlers](#model-handlers)
3. [Utility Functions](#utility-functions)
4. [GUI Components](#gui-components)
5. [Configuration](#configuration)
6. [Error Handling](#error-handling)

## Core Modules

### AudioProcessor

Main class for handling audio processing and speech-to-text conversion.

```python
from src.core.audio_processor import AudioProcessor

processor = AudioProcessor()
```

#### Methods

##### `process_audio_file(file_path: Path) -> Dict[str, Any]`

Process an audio file and return transcription results.

**Parameters:**
- `file_path` (Path): Path to the audio file

**Returns:**
- Dict containing:
  - `text` (str): Transcribed text
  - `confidence` (float): Confidence score (0.0-1.0)
  - `timestamps` (List): Timestamp information
  - `language` (str): Detected language
  - `segments` (List): Detailed segment information

**Example:**
```python
result = processor.process_audio_file(Path("audio.wav"))
print(result["text"])
```

##### `start_real_time_processing() -> bool`

Start real-time audio processing from microphone.

**Returns:**
- `bool`: True if started successfully

##### `stop_real_time_processing() -> bool`

Stop real-time audio processing.

**Returns:**
- `bool`: True if stopped successfully

### DocumentProcessor

Main class for document processing and text extraction.

```python
from src.core.document_processor import DocumentProcessor

processor = DocumentProcessor()
```

#### Methods

##### `process_document(file_path: Path) -> Dict[str, Any]`

Process a document and extract text content.

**Parameters:**
- `file_path` (Path): Path to the document file

**Returns:**
- Dict containing:
  - `text` (str): Extracted text content
  - `metadata` (Dict): Document metadata
  - `pages` (int): Number of pages
  - `format` (str): Document format
  - `processing_time` (float): Time taken to process

**Example:**
```python
result = processor.process_document(Path("document.pdf"))
print(f"Extracted {len(result['text'])} characters")
```

##### `extract_text_from_pdf(file_path: Path) -> str`

Extract text specifically from PDF documents.

**Parameters:**
- `file_path` (Path): Path to PDF file

**Returns:**
- `str`: Extracted text content

##### `extract_text_from_docx(file_path: Path) -> str`

Extract text from Word documents.

**Parameters:**
- `file_path` (Path): Path to Word document

**Returns:**
- `str`: Extracted text content

##### `extract_text_from_image(file_path: Path) -> str`

Extract text from images using OCR.

**Parameters:**
- `file_path` (Path): Path to image file

**Returns:**
- `str`: OCR extracted text

### TextProcessor

Advanced text processing and analysis.

```python
from src.core.text_processor import TextProcessor

processor = TextProcessor()
```

#### Methods

##### `clean_text(text: str) -> str`

Clean and preprocess text content.

**Parameters:**
- `text` (str): Raw text content

**Returns:**
- `str`: Cleaned text content

##### `extract_keywords(text: str, num_keywords: int = 10) -> List[str]`

Extract keywords using TF-IDF analysis.

**Parameters:**
- `text` (str): Text to analyze
- `num_keywords` (int): Number of keywords to extract

**Returns:**
- `List[str]`: List of extracted keywords

##### `summarize_text(text: str, max_length: int = 200) -> str`

Generate text summary.

**Parameters:**
- `text` (str): Text to summarize
- `max_length` (int): Maximum summary length

**Returns:**
- `str`: Generated summary

##### `categorize_content(text: str) -> List[str]`

Categorize text content.

**Parameters:**
- `text` (str): Text to categorize

**Returns:**
- `List[str]`: List of assigned categories

### VectorStore

Vector storage and similarity search using FAISS.

```python
from src.core.vector_store import VectorStore

store = VectorStore()
```

#### Methods

##### `add_documents(texts: List[str], metadatas: List[Dict[str, Any]]) -> bool`

Add documents to the vector store.

**Parameters:**
- `texts` (List[str]): List of text documents
- `metadatas` (List[Dict]): Metadata for each document

**Returns:**
- `bool`: True if successful

##### `search_similar(query: str, k: int = 5) -> List[Tuple[str, float, Dict]]`

Search for similar documents.

**Parameters:**
- `query` (str): Search query
- `k` (int): Number of results to return

**Returns:**
- `List[Tuple]`: List of (text, similarity_score, metadata) tuples

##### `save_index(file_path: Path) -> bool`

Save vector index to disk.

**Parameters:**
- `file_path` (Path): Path to save index

**Returns:**
- `bool`: True if successful

##### `load_index(file_path: Path) -> bool`

Load vector index from disk.

**Parameters:**
- `file_path` (Path): Path to load index from

**Returns:**
- `bool`: True if successful

## Model Handlers

### WhisperHandler

OpenAI Whisper speech-to-text model handler.

```python
from src.models.whisper_handler import WhisperHandler

handler = WhisperHandler(model_size="base")
```

#### Methods

##### `load_model() -> bool`

Load the Whisper model.

**Returns:**
- `bool`: True if loaded successfully

##### `transcribe_audio(audio_path: Path, language: Optional[str] = None) -> Dict[str, Any]`

Transcribe audio file.

**Parameters:**
- `audio_path` (Path): Path to audio file
- `language` (Optional[str]): Language code (e.g., "en", "es")

**Returns:**
- Dict with transcription results

##### `transcribe_audio_array(audio_array: np.ndarray, sample_rate: int = 16000) -> Dict[str, Any]`

Transcribe audio from numpy array.

**Parameters:**
- `audio_array` (np.ndarray): Audio data
- `sample_rate` (int): Sample rate

**Returns:**
- Dict with transcription results

### EmbeddingHandler

Sentence transformer embedding model handler.

```python
from src.models.embedding_handler import EmbeddingHandler

handler = EmbeddingHandler(model_name="all-MiniLM-L6-v2")
```

#### Methods

##### `load_model() -> bool`

Load the embedding model.

**Returns:**
- `bool`: True if loaded successfully

##### `encode_texts(texts: List[str]) -> np.ndarray`

Encode multiple texts into embeddings.

**Parameters:**
- `texts` (List[str]): List of texts to encode

**Returns:**
- `np.ndarray`: Array of embeddings

##### `encode_single_text(text: str) -> np.ndarray`

Encode single text into embedding.

**Parameters:**
- `text` (str): Text to encode

**Returns:**
- `np.ndarray`: Embedding vector

##### `compute_similarity(embedding1: np.ndarray, embedding2: np.ndarray) -> float`

Compute cosine similarity between embeddings.

**Parameters:**
- `embedding1` (np.ndarray): First embedding
- `embedding2` (np.ndarray): Second embedding

**Returns:**
- `float`: Similarity score (0.0-1.0)

### LLMHandler

Local language model handler for Ollama integration.

```python
from src.models.llm_handler import LLMHandler

handler = LLMHandler(model_name="llama2")
```

#### Methods

##### `load_model() -> bool`

Load the language model.

**Returns:**
- `bool`: True if loaded successfully

##### `generate_text(prompt: str, max_length: int = 200, temperature: float = 0.7) -> str`

Generate text from prompt.

**Parameters:**
- `prompt` (str): Input prompt
- `max_length` (int): Maximum output length
- `temperature` (float): Sampling temperature

**Returns:**
- `str`: Generated text

##### `answer_question(context: str, question: str) -> str`

Answer question based on context.

**Parameters:**
- `context` (str): Context text
- `question` (str): Question to answer

**Returns:**
- `str`: Generated answer

##### `summarize_text(text: str, max_length: int = 150) -> str`

Summarize text using LLM.

**Parameters:**
- `text` (str): Text to summarize
- `max_length` (int): Maximum summary length

**Returns:**
- `str`: Generated summary

## Utility Functions

### FileUtils

File operation utilities.

```python
from src.utils.file_utils import FileUtils
```

#### Static Methods

##### `get_file_type(file_path: Path) -> Optional[str]`

Detect file type from extension.

##### `is_audio_file(file_path: Path) -> bool`

Check if file is an audio file.

##### `is_document_file(file_path: Path) -> bool`

Check if file is a document file.

##### `is_image_file(file_path: Path) -> bool`

Check if file is an image file.

##### `get_file_size(file_path: Path) -> int`

Get file size in bytes.

##### `ensure_directory_exists(directory_path: Path) -> bool`

Create directory if it doesn't exist.

##### `safe_delete_file(file_path: Path) -> bool`

Safely delete a file.

### AudioUtils

Audio processing utilities.

```python
from src.utils.audio_utils import AudioUtils
```

#### Static Methods

##### `validate_audio_format(file_path: Path) -> bool`

Validate audio file format.

##### `get_audio_info(file_path: Path) -> Dict[str, Any]`

Get audio file information.

##### `normalize_audio(audio_array: np.ndarray) -> np.ndarray`

Normalize audio to [-1, 1] range.

##### `resample_audio(audio_array: np.ndarray, original_sr: int, target_sr: int) -> np.ndarray`

Resample audio to target sample rate.

##### `convert_to_mono(audio_array: np.ndarray) -> np.ndarray`

Convert stereo audio to mono.

##### `detect_silence(audio_array: np.ndarray, threshold: float = 0.01) -> Tuple[float, float]`

Detect silence at beginning and end.

### Validation

Input validation utilities.

```python
from src.utils.validation import Validation
```

#### Static Methods

##### `validate_file_path(file_path: Union[str, Path]) -> bool`

Validate file path exists and is accessible.

##### `validate_directory_path(dir_path: Union[str, Path]) -> bool`

Validate directory path.

##### `validate_audio_file(file_path: Path) -> Dict[str, Any]`

Comprehensive audio file validation.

##### `validate_document_file(file_path: Path) -> Dict[str, Any]`

Comprehensive document file validation.

##### `validate_text_input(text: str, min_length: int = 1, max_length: int = 10000) -> Dict[str, Any]`

Validate text input parameters.

## GUI Components

### MainWindow

Main application window.

```python
from src.gui.main_window import MainWindow

window = MainWindow()
```

### AudioTab

Audio processing interface.

```python
from src.gui.audio_tab import AudioTab

tab = AudioTab(parent_notebook)
```

### DocumentTab

Document processing interface.

```python
from src.gui.document_tab import DocumentTab

tab = DocumentTab(parent_notebook)
```

### AudioRecorder

Audio recording widget.

```python
from src.gui.components.audio_recorder import AudioRecorder

recorder = AudioRecorder(parent_widget)
```

### FileBrowser

File browsing widget.

```python
from src.gui.components.file_browser import FileBrowser

browser = FileBrowser(parent_widget)
```

### ResultViewer

Results display widget.

```python
from src.gui.components.result_viewer import ResultViewer

viewer = ResultViewer(parent_widget)
```

## Configuration

### Settings

Application settings management.

```python
from config.settings import Settings

settings = Settings()
config = settings.load_settings()
```

### ModelConfig

Model configuration management.

```python
from config.model_config import ModelConfig

config = ModelConfig()
whisper_config = config.get_whisper_config()
```

## Error Handling

### Common Exceptions

The application uses standard Python exceptions with custom error messages:

- `FileNotFoundError`: File or directory not found
- `ValueError`: Invalid parameter values
- `ImportError`: Missing dependencies
- `RuntimeError`: Runtime processing errors
- `MemoryError`: Insufficient memory for processing

### Error Response Format

API methods return error information in a consistent format:

```python
{
    "success": False,
    "error": "Error description",
    "error_code": "ERROR_CODE",
    "details": {
        "additional": "error details"
    }
}
```

### Logging

The application uses Python's logging module:

```python
import logging

logger = logging.getLogger(__name__)
logger.info("Processing started")
logger.error("Processing failed", exc_info=True)
```

Log levels:
- `DEBUG`: Detailed diagnostic information
- `INFO`: General information about program execution
- `WARNING`: Something unexpected happened
- `ERROR`: Serious problem occurred
- `CRITICAL`: Very serious error occurred

---

For more information, see the [User Guide](user_guide.md) and [Architecture Documentation](architecture.md).
