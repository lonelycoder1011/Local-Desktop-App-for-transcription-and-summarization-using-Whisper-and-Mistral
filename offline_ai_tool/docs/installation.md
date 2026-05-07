# Installation Guide

This guide provides step-by-step instructions for installing the Offline AI Tool for Dictation & Document Processing.

## System Requirements

### Minimum Requirements
- **Operating System**: Windows 10+, macOS 10.15+, or Linux (Ubuntu 18.04+)
- **Python**: 3.8 or higher
- **RAM**: 4GB minimum, 8GB recommended
- **Storage**: 2GB for models and application data
- **Internet**: Required only for initial setup and model downloads

### Recommended Requirements
- **RAM**: 8GB or more for better performance
- **Storage**: 5GB for full model collection
- **CPU**: Multi-core processor for faster processing
- **Audio**: Microphone for real-time dictation (optional)

## Installation Methods

### Method 1: Automated Setup (Recommended)

1. **Clone or Download the Project**
   ```bash
   git clone <repository-url>
   cd offline_ai_tool
   ```

2. **Run the Setup Script**
   ```bash
   python scripts/setup_environment.py
   ```
   
   This script will:
   - Check system requirements
   - Create a virtual environment
   - Install all dependencies
   - Set up model directories
   - Create initial configuration

3. **Download AI Models**
   ```bash
   # Activate virtual environment first
   source venv/bin/activate  # Linux/Mac
   # or
   venv\Scripts\activate     # Windows
   
   # Download models
   python scripts/download_models.py
   ```

4. **Verify Installation**
   ```bash
   python scripts/run_tests.py --dependencies
   ```

### Method 2: Manual Installation

1. **Create Virtual Environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # or
   venv\Scripts\activate     # Windows
   ```

2. **Install Dependencies**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

3. **Set Up Directories**
   ```bash
   mkdir -p models/whisper models/embeddings models/llm
   mkdir -p data/processed data/embeddings data/temp
   ```

4. **Download Models Manually**
   - Follow the model download instructions in the next section

## Model Setup

### Whisper Models
The application uses OpenAI Whisper for speech-to-text. Choose based on your needs:

- **tiny** (39 MB): Fastest, lowest accuracy
- **base** (74 MB): Good balance (default)
- **small** (244 MB): Better accuracy
- **medium** (769 MB): High accuracy
- **large** (1550 MB): Highest accuracy

### Embedding Models
For document processing and search:

- **all-MiniLM-L6-v2** (80 MB): Fast and efficient (default)
- **all-mpnet-base-v2** (420 MB): Higher quality embeddings

### LLM Models
For advanced text processing (requires Ollama):

1. **Install Ollama**
   - Visit: https://ollama.ai/
   - Download and install for your platform

2. **Download LLM Model**
   ```bash
   ollama pull llama2:7b
   ```

## Platform-Specific Instructions

### Windows

1. **Install Python 3.8+**
   - Download from python.org
   - Ensure "Add to PATH" is checked during installation

2. **Install Visual C++ Build Tools** (if needed)
   - Download from Microsoft Visual Studio website
   - Required for some Python packages

3. **Install Tesseract OCR**
   ```bash
   # Using chocolatey
   choco install tesseract
   
   # Or download from: https://github.com/UB-Mannheim/tesseract/wiki
   ```

4. **Run Setup**
   ```cmd
   python scripts\setup_environment.py
   ```

### macOS

1. **Install Python 3.8+**
   ```bash
   # Using Homebrew
   brew install python@3.9
   ```

2. **Install Tesseract OCR**
   ```bash
   brew install tesseract
   ```

3. **Run Setup**
   ```bash
   python3 scripts/setup_environment.py
   ```

### Linux (Ubuntu/Debian)

1. **Install Python and Dependencies**
   ```bash
   sudo apt update
   sudo apt install python3 python3-pip python3-venv
   sudo apt install tesseract-ocr
   sudo apt install build-essential
   ```

2. **Install Audio Dependencies**
   ```bash
   sudo apt install portaudio19-dev python3-pyaudio
   sudo apt install ffmpeg
   ```

3. **Run Setup**
   ```bash
   python3 scripts/setup_environment.py
   ```

## Verification

### Test Installation
```bash
# Run all tests
python scripts/run_tests.py

# Test specific components
python scripts/run_tests.py --category core
python scripts/run_tests.py --dependencies
```

### Test Application Launch
```bash
python -m src.gui.main_window
```

## Troubleshooting

### Common Issues

**1. Python Version Error**
```
Error: Python 3.8 or higher is required
```
Solution: Install Python 3.8+ and ensure it's in your PATH

**2. Permission Errors on Windows**
```
Error: Access denied
```
Solution: Run command prompt as Administrator

**3. Audio Dependencies Missing**
```
Error: No module named 'pyaudio'
```
Solution:
- Windows: `pip install pyaudio`
- macOS: `brew install portaudio && pip install pyaudio`
- Linux: `sudo apt install python3-pyaudio`

**4. Tesseract Not Found**
```
Error: tesseract is not installed
```
Solution: Install Tesseract OCR for your platform (see platform-specific instructions)

**5. Model Download Fails**
```
Error: Failed to download model
```
Solution: 
- Check internet connection
- Try downloading individual models
- Check available disk space

**6. Import Errors**
```
ModuleNotFoundError: No module named 'whisper'
```
Solution:
- Ensure virtual environment is activated
- Reinstall requirements: `pip install -r requirements.txt`

### Getting Help

If you encounter issues:

1. **Check the logs** in the console output
2. **Run diagnostics**: `python scripts/run_tests.py --dependencies`
3. **Verify system requirements** are met
4. **Check the troubleshooting section** above
5. **Create an issue** on the project repository with:
   - Your operating system and version
   - Python version (`python --version`)
   - Error messages and logs
   - Steps to reproduce the issue

## Next Steps

After successful installation:

1. **Read the User Guide**: `docs/user_guide.md`
2. **Explore the API Reference**: `docs/api_reference.md`
3. **Start using the application**: Launch the GUI and try the features

## Uninstallation

To remove the application:

1. **Delete the project directory**
2. **Remove the virtual environment**
3. **Uninstall Ollama** (if installed separately)
4. **Remove Tesseract** (if installed separately)

The application doesn't modify system files outside its directory, so removal is straightforward.
