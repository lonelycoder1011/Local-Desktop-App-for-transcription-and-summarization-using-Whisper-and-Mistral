# Offline AI Tool for Dictation and Document Processing

A comprehensive **offline AI-powered application** for speech-to-text transcription and document processing. All processing happens locally on your machine - no internet required after initial setup!

## Key Features

- **Real-time Voice Transcription** - Live microphone transcription with high accuracy
- **Audio File Processing** - Process pre-recorded audio files (WAV, MP3, M4A, FLAC, OGG)
- **Document Text Extraction** - Extract text from PDFs, Word documents, and images
- **Image OCR** - Extract text from images with high accuracy
- **AI Summarization** - Generate summaries of processed documents
- **History Management** - Track and search all past transcriptions and processing
- **Multiple Export Formats** - Export to TXT, DOCX, PDF, and more
- **100% Private** - All processing happens locally, no data sent to servers

## Features

### Audio Processing
- **Real-time voice transcription** using Whisper models
- **Audio file processing** (WAV, MP3, FLAC formats)
- **Multiple microphone support** with device detection
- **Transcription history** with search and export capabilities
- **Export options** (TXT, DOCX formats)

### 📄 Document Processing
- **PDF text extraction** with high accuracy
- **Image OCR processing** using Tesseract
- **Batch document processing** for multiple files
- **Advanced text analysis** (summarization, keyword extraction)
- **Document categorization** and comparison tools
- **Search and highlighting** functionality

### ⚙️ Settings & Configuration
- **Theme customization** (Light, Dark, Auto modes)
- **Audio quality settings** and processing options
- **Accessibility features** (High contrast, Large fonts)
- **Auto-save and crash recovery**
- **Comprehensive keyboard shortcuts**

### 🤖 Model Management
- **HuggingFace Whisper models** (tiny, base, small, medium, large-v2, large-v3)
- **Ollama integration** for Mistral models
- **Automatic model downloads** with progress tracking
- **Model verification** and integrity checking
- **Disk space management** and size optimization

## Installation

### Prerequisites
- Python 3.8 or higher
- Windows 10/11, macOS 10.15+, or Linux

### Install Dependencies
```bash
# Install required packages
pip install -r requirements.txt

# Install HuggingFace CLI (for model downloads)
pip install huggingface_hub

# Install HuggingFace downloading helper
pip install hf_xet
```

### Verify Installation
```bash
# Check if huggingface-cli is available
huggingface-cli --help

# Test PySide6 installation
python -c "from PySide6.QtWidgets import QApplication; print('PySide6 installed successfully')"
```

## Usage

### Running the Application

**Recommended Method** (Fixed imports):
```bash
python launch_app.py
```

**Alternative Method** (Direct GUI):
```bash
python gui_main.py
```

**Backend Integration Check**:
```bash
python check_integration.py
```

### Basic Workflow

#### Audio Transcription
1. **Open Audio Processing tab**
2. **Select microphone** from dropdown (for real-time)
3. **Choose processing mode**: Real-time or File upload
4. **Start recording** or **upload audio file**
5. **Review transcription** in results panel
6. **Export results** as TXT or DOCX

#### Document Processing
1. **Open Document Processing tab**
2. **Upload documents** (PDF) or **images** (PNG, JPG)
3. **Configure processing options** (OCR language, analysis depth)
4. **Start processing** and monitor progress
5. **Review results** in tabbed output (Text, Summary, Keywords, Analysis)
6. **Export processed data** in various formats

#### Model Downloads
1. **Open Model Downloads tab**
2. **Browse available models** (Whisper or Mistral)
3. **Check disk space** requirements
4. **Start download** with progress monitoring
5. **Verify model installation** after completion

### Keyboard Shortcuts

#### General
- `Ctrl+N`: New session
- `Ctrl+O`: Open file
- `Ctrl+S`: Save current work
- `F1`: Show help
- `F11`: Toggle fullscreen

#### Navigation
- `Ctrl+1-4`: Switch between tabs
- `Ctrl+Tab`: Next tab
- `Ctrl+Shift+Tab`: Previous tab

#### Audio Processing
- `Ctrl+R`: Start/Stop recording
- `Ctrl+T`: Toggle transcription mode
- `Ctrl+P`: Pause/Resume processing

#### Document Processing
- `Ctrl+D`: Start document processing
- `Ctrl+F`: Search in documents

#### Model Management
- `F5`: Refresh model list

## Model Information

### HuggingFace Whisper Models
- **whisper-tiny**: 151 MB - Fastest, lowest accuracy
- **whisper-base**: 290 MB - Good balance of speed and accuracy
- **whisper-small**: 967 MB - Better accuracy, moderate speed (Recommended)
- **whisper-medium**: 3.06 GB - High accuracy, slower processing
- **whisper-large-v2**: 6.17 GB - Highest accuracy, slowest processing
- **whisper-large-v3**: 6.17 GB - Latest model with improved performance

### Mistral Models (via Ollama)
- **mistral-7b**: 4.1 GB - General purpose language model
- **mistral-7b-instruct**: 4.1 GB - Instruction-tuned variant
- **mixtral-8x7b**: 26.9 GB - Large mixture of experts model

## Testing

### Run All Tests
```bash
# Quick test suite
python run_all_tests.py --quick

# Full test suite with quality assurance
python run_all_tests.py

# Include interactive user acceptance tests
python run_all_tests.py --include-uat --interactive
```

### Individual Test Suites
```bash
# Unit tests only
python test_suite.py

# Quality assurance checks
python quality_assurance.py

# User acceptance tests
python user_acceptance_tests.py --category Audio
```

## Architecture

### Core Components
- **MainWindow**: Primary application window with tab management
- **AudioProcessingTab**: Real-time and file-based audio transcription
- **DocumentProcessingTab**: PDF and image processing with OCR
- **SettingsTab**: Configuration and customization options
- **ModelDownloadsTab**: AI model management and downloads

### Backend Integration
- **AudioProcessor**: Handles audio input/output and processing
- **DocumentProcessor**: Manages document parsing and analysis
- **ModelManager**: Coordinates AI model downloads and verification
- **SettingsManager**: Persistent configuration management

### Key Features
- **Threaded Operations**: Non-blocking UI with background processing
- **Progress Tracking**: Real-time progress updates for long operations
- **Error Handling**: Comprehensive error management with user notifications
- **Crash Recovery**: Automatic session restoration after unexpected exits
- **Accessibility**: Full keyboard navigation and screen reader support

## Troubleshooting

### Common Issues

#### Audio Device Not Detected
- Check microphone permissions in system settings
- Restart the application after connecting new devices
- Verify audio drivers are up to date

#### Model Download Fails
- Check internet connection
- Verify sufficient disk space
- Ensure HuggingFace CLI is properly installed
- Try downloading smaller models first

#### Document Processing Errors
- Ensure PDF files are not password-protected
- Check file permissions for uploaded documents
- Verify Tesseract is installed for OCR functionality

#### Performance Issues
- Close unnecessary applications to free memory
- Use smaller models for faster processing
- Enable hardware acceleration if available

### Getting Help
- Check the built-in help system (`F1`)
- Review error logs in the application directory
- Consult the troubleshooting section in settings

## Development

### Project Structure
```
├── gui_main.py                 # Main application entry point
├── test_suite.py              # Comprehensive unit tests
├── quality_assurance.py       # Code quality and performance tests
├── user_acceptance_tests.py   # User acceptance testing scenarios
├── run_all_tests.py           # Test orchestration and reporting
├── requirements.txt           # Python dependencies
├── README.md                  # This file
└── offline_ai_tool/           # Backend modules
    ├── src/
    │   ├── core/
    │   │   ├── audio_processor.py
    │   │   └── document_processor.py
    │   └── utils/
    └── config/
        └── settings_prod.yaml
```

### Contributing
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run the test suite
5. Submit a pull request

### Code Quality Standards
- Follow PEP 8 style guidelines
- Maintain test coverage above 80%
- Document all public methods and classes
- Use type hints where appropriate

## License

This project is licensed under the MIT License. See LICENSE file for details.

## Acknowledgments

- **OpenAI Whisper** for speech recognition models
- **HuggingFace** for model hosting and distribution
- **PySide6** for the GUI framework
- **Tesseract OCR** for optical character recognition
- **Ollama** for local language model serving
