# User Guide

Welcome to the Offline AI Tool for Dictation & Document Processing! This comprehensive guide will help you get the most out of the application.

## Table of Contents

1. [Getting Started](#getting-started)
2. [Speech-to-Text Features](#speech-to-text-features)
3. [Document Processing](#document-processing)
4. [Search and Query](#search-and-query)
5. [Settings and Configuration](#settings-and-configuration)
6. [Tips and Best Practices](#tips-and-best-practices)
7. [Troubleshooting](#troubleshooting)

## Getting Started

### First Launch

1. **Start the Application**
   ```bash
   python -m src.gui.main_window
   ```

2. **Initial Setup**
   - The application will check for required models
   - If models are missing, you'll be prompted to download them
   - This is a one-time setup process

3. **Main Interface**
   - The application opens with a tabbed interface
   - **Audio Tab**: Speech-to-text functionality
   - **Documents Tab**: Document processing and search

## Speech-to-Text Features

### Real-Time Dictation

1. **Start Recording**
   - Click the "Start Recording" button in the Audio tab
   - Speak clearly into your microphone
   - You'll see real-time audio level indicators

2. **Stop Recording**
   - Click "Stop Recording" when finished
   - The transcription will appear in the results area
   - Processing may take a few moments depending on audio length

3. **Audio Quality Tips**
   - Use a good quality microphone
   - Minimize background noise
   - Speak at a normal pace and volume
   - Pause between sentences for better accuracy

### File-Based Transcription

1. **Upload Audio Files**
   - Click "Browse Files" or drag-and-drop audio files
   - Supported formats: WAV, MP3, M4A, FLAC, OGG

2. **Batch Processing**
   - Select multiple files for batch transcription
   - Files are processed sequentially
   - Progress is shown for each file

3. **Transcription Results**
   - View transcribed text in the results panel
   - Copy text to clipboard
   - Export to various formats (TXT, DOCX, JSON)

### Audio Settings

- **Model Selection**: Choose between different Whisper models
  - Tiny: Fastest, lower accuracy
  - Base: Balanced speed and accuracy (default)
  - Small/Medium/Large: Higher accuracy, slower processing

- **Language Detection**: 
  - Automatic language detection (default)
  - Manual language selection for better accuracy

- **Audio Enhancement**:
  - Noise reduction
  - Volume normalization
  - Silence trimming

## Document Processing

### Supported Formats

The application can process various document types:

- **PDF Documents**: Text extraction and OCR for scanned PDFs
- **Word Documents**: .docx and .doc files
- **Text Files**: Plain text, RTF
- **Images**: PNG, JPG, JPEG, GIF, BMP, TIFF (with OCR)

### Document Upload

1. **Single Document**
   - Click "Upload Document" in the Documents tab
   - Select your file from the file browser
   - Processing begins automatically

2. **Batch Upload**
   - Select multiple documents at once
   - Drag and drop multiple files
   - Monitor processing progress

3. **Processing Status**
   - Real-time progress indicators
   - Error handling for corrupted files
   - Processing time estimates

### Text Extraction

- **PDF Processing**:
  - Extracts text from text-based PDFs
  - OCR for scanned PDFs and images
  - Preserves document structure when possible

- **Word Documents**:
  - Extracts text and basic formatting
  - Handles tables and lists
  - Preserves document metadata

- **Image OCR**:
  - Uses Tesseract OCR engine
  - Supports multiple languages
  - Confidence scoring for OCR results

### Content Analysis

After processing, documents are analyzed for:

- **Text Summarization**: Automatic summary generation
- **Keyword Extraction**: Important terms and phrases
- **Content Categorization**: Automatic topic classification
- **Metadata Extraction**: File properties and statistics

## Search and Query

### Basic Search

1. **Text Search**
   - Enter search terms in the search box
   - Case-insensitive by default
   - Supports partial word matching

2. **Search Results**
   - Ranked by relevance
   - Highlighted search terms
   - Document preview with context

### Advanced Search

1. **Semantic Search**
   - Uses AI embeddings for meaning-based search
   - Find documents by concept, not just keywords
   - Example: Search "financial reports" to find budget documents

2. **Filters**
   - **Date Range**: Filter by document date
   - **File Type**: Filter by document format
   - **Size**: Filter by document size
   - **Category**: Filter by auto-detected categories

3. **Search Operators**
   - `"exact phrase"`: Search for exact phrases
   - `word1 AND word2`: Both terms must be present
   - `word1 OR word2`: Either term can be present
   - `-word`: Exclude documents containing this word

### Natural Language Queries

Ask questions about your documents in plain English:

- "What are the main points in the quarterly report?"
- "Show me all documents about compliance requirements"
- "Find contracts signed in 2023"
- "Summarize the meeting notes from last week"

### Query Results

- **Ranked Results**: Most relevant documents first
- **Snippets**: Preview text with highlighted matches
- **Full Document View**: Click to view complete document
- **Related Documents**: Suggestions based on content similarity

## Settings and Configuration

### General Settings

1. **Language Preferences**
   - Default language for speech recognition
   - OCR language settings
   - Interface language

2. **Performance Settings**
   - Model selection (speed vs. accuracy trade-off)
   - Processing thread count
   - Memory usage limits

3. **Storage Settings**
   - Document storage location
   - Automatic cleanup of temporary files
   - Index backup and restore

### Privacy and Security

- **Local Processing**: All data stays on your device
- **No Internet Required**: Works completely offline after setup
- **Data Encryption**: Optional encryption for sensitive documents
- **Secure Deletion**: Permanent removal of deleted documents

### Model Management

1. **Whisper Models**
   - Download additional model sizes
   - Switch between models based on needs
   - Model storage location

2. **Embedding Models**
   - Choose embedding model for search quality
   - Model update and management
   - Custom model integration

3. **LLM Models**
   - Ollama model management
   - Model switching for different tasks
   - Performance optimization

## Tips and Best Practices

### For Best Speech Recognition

- **Audio Quality**: Use a good microphone in a quiet environment
- **Speaking Style**: Speak clearly and at moderate pace
- **Language Consistency**: Stick to one language per recording
- **File Formats**: Use uncompressed formats (WAV) for best quality

### For Document Processing

- **File Organization**: Keep documents organized in folders
- **Naming Convention**: Use descriptive file names
- **Regular Processing**: Process documents regularly to maintain search index
- **Quality Check**: Review OCR results for scanned documents

### For Effective Search

- **Use Descriptive Terms**: Be specific in your search queries
- **Try Different Approaches**: Use both keyword and semantic search
- **Utilize Filters**: Narrow down results with date and type filters
- **Save Searches**: Bookmark frequently used search queries

### Performance Optimization

- **Model Selection**: Choose appropriate models for your hardware
- **Batch Processing**: Process multiple files together for efficiency
- **Regular Maintenance**: Clean up temporary files and optimize indexes
- **Hardware Considerations**: More RAM and faster CPU improve performance

## Troubleshooting

### Common Issues

**1. Poor Speech Recognition Accuracy**
- Check microphone settings and quality
- Reduce background noise
- Try different Whisper model sizes
- Ensure correct language selection

**2. Slow Document Processing**
- Use smaller/faster models for large batches
- Close other applications to free up resources
- Process documents in smaller batches
- Check available disk space

**3. Search Not Finding Documents**
- Verify documents have been processed and indexed
- Try different search terms or approaches
- Check if documents are in supported formats
- Rebuild search index if necessary

**4. Application Crashes or Freezes**
- Check system resources (RAM, CPU usage)
- Restart the application
- Check error logs for specific issues
- Verify all dependencies are installed

### Error Messages

**"Model not found"**
- Run the model download script
- Check internet connection during setup
- Verify model files in the models directory

**"OCR failed"**
- Ensure Tesseract is properly installed
- Check image quality and format
- Try different OCR language settings

**"Insufficient memory"**
- Close other applications
- Use smaller model sizes
- Process fewer documents simultaneously
- Consider upgrading system RAM

### Getting Support

If you need help:

1. Check this user guide and installation documentation
2. Run diagnostic tests: `python scripts/run_tests.py`
3. Check the FAQ section in the repository
4. Create an issue with detailed error information

## Advanced Features

### Custom Workflows

- **Automated Processing**: Set up folder monitoring for automatic processing
- **Export Formats**: Customize output formats and templates
- **Integration**: API endpoints for integration with other tools

### Extensibility

- **Plugin System**: Add custom processing modules
- **Custom Models**: Integrate your own trained models
- **Scripting**: Automate tasks with Python scripts

### Data Management

- **Backup and Restore**: Export/import your document database
- **Data Migration**: Move data between installations
- **Archive Management**: Long-term storage and retrieval

---

**Need more help?** Check out the [API Reference](api_reference.md) for technical details or the [Architecture Guide](architecture.md) for system information.
