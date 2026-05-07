# Installation Guide

## Offline AI Tool for Dictation & Document Processing

This guide provides step-by-step instructions for installing and setting up the Offline AI Tool on Windows and macOS systems.

## System Requirements

### Minimum Requirements
- **OS**: Windows 10+ or macOS 10.15+
- **RAM**: 8GB minimum, 16GB recommended
- **Storage**: 10GB free space (additional space for models)
- **Python**: 3.8 or higher

### Recommended Requirements
- **RAM**: 16GB or more for optimal performance
- **Storage**: 20GB+ for full model collection
- **GPU**: NVIDIA GPU with CUDA support (optional, for faster processing)

## Installation Methods

### Method 1: Quick Install (Recommended)

1. **Download the installer**
   ```bash
   # Windows
   curl -O https://releases.example.com/offline-ai-tool-windows.exe
   
   # macOS
   curl -O https://releases.example.com/offline-ai-tool-macos.dmg
   ```

2. **Run the installer**
   - Windows: Double-click `offline-ai-tool-windows.exe`
   - macOS: Mount the DMG and drag to Applications

3. **Launch the application**
   - Windows: Start menu → Offline AI Tool
   - macOS: Applications → Offline AI Tool

### Method 2: Python Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/example/offline-ai-tool.git
   cd offline-ai-tool
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Install optional dependencies**
   ```bash
   # For advanced document processing
   pip install PyMuPDF python-docx
   
   # For OCR capabilities
   pip install pytesseract pillow
   
   # For vector search
   pip install faiss-cpu sentence-transformers
   
   # For LLM integration
   pip install ollama
   ```

## Initial Setup

### 1. First Launch Configuration

When you first launch the application:

1. **Choose installation directory** (if using Python method)
2. **Select language** (English, Spanish, French, German, etc.)
3. **Configure audio settings**
   - Select default microphone
   - Set audio quality preferences
4. **Choose processing models**
   - Whisper model size (tiny, base, small, medium, large)
   - Embedding model selection

### 2. Model Downloads

The application will automatically download required models:

```
Models downloaded:
✓ Whisper base model (142 MB)
✓ Sentence transformer model (90 MB)
✓ Language detection model (12 MB)

Total download: ~250 MB
Estimated time: 2-5 minutes
```

### 3. Verify Installation

Run the verification script:

```bash
python -m offline_ai_tool.scripts.verify_installation
```

Expected output:
```
✓ Python environment: OK
✓ Required packages: OK
✓ Audio system: OK
✓ Model files: OK
✓ Configuration: OK

Installation verification: PASSED
```

## Configuration

### Audio Settings

1. **Open Settings** → Audio Tab
2. **Configure microphone**:
   - Select input device
   - Set sample rate (16kHz recommended)
   - Adjust input gain
3. **Test recording**:
   - Click "Test Microphone"
   - Speak for 5 seconds
   - Verify audio levels

### Document Processing

1. **Open Settings** → Documents Tab
2. **Configure processing**:
   - Enable OCR for images
   - Set PDF processing quality
   - Choose embedding model
3. **Set file associations**:
   - Associate supported file types
   - Configure default actions

### Performance Tuning

1. **Memory Settings**:
   - Adjust batch sizes for your RAM
   - Enable/disable caching
2. **Processing Threads**:
   - Set based on CPU cores
   - Balance speed vs. system responsiveness
3. **Model Settings**:
   - Choose model sizes based on accuracy needs
   - Enable GPU acceleration if available

## Troubleshooting

### Common Issues

#### Installation Fails
**Problem**: Installation stops with permission errors
**Solution**:
```bash
# Windows: Run as Administrator
# macOS: Use sudo for system-wide install
sudo python -m pip install -r requirements.txt
```

#### Audio Not Working
**Problem**: Microphone not detected
**Solutions**:
1. Check system audio permissions
2. Restart audio service:
   ```bash
   # Windows
   net stop audiosrv && net start audiosrv
   
   # macOS
   sudo killall coreaudiod
   ```

#### Models Won't Download
**Problem**: Network or storage issues
**Solutions**:
1. Check internet connection
2. Verify available disk space
3. Manual model download:
   ```bash
   python -m offline_ai_tool.scripts.download_models --force
   ```

#### Performance Issues
**Problem**: Slow processing
**Solutions**:
1. Reduce model sizes in settings
2. Increase available RAM
3. Close other applications
4. Check CPU usage in Task Manager

### Error Codes

| Code | Description | Solution |
|------|-------------|----------|
| E001 | Audio device not found | Check microphone connection |
| E002 | Model download failed | Check internet, retry download |
| E003 | Insufficient memory | Close apps, increase virtual memory |
| E004 | File permission error | Run as administrator |
| E005 | Corrupted model file | Delete and re-download model |

### Log Files

Find diagnostic information in:
- **Windows**: `%APPDATA%\OfflineAITool\logs\`
- **macOS**: `~/Library/Application Support/OfflineAITool/logs/`

## Uninstallation

### Windows
1. Control Panel → Programs → Uninstall
2. Or run: `offline-ai-tool-uninstaller.exe`

### macOS
1. Drag application to Trash
2. Remove user data:
   ```bash
   rm -rf ~/Library/Application\ Support/OfflineAITool
   ```

### Python Installation
```bash
# Remove virtual environment
rm -rf venv

# Remove downloaded models
rm -rf ~/.cache/offline_ai_tool
```

## Getting Help

- **Documentation**: [User Guide](user_guide.md)
- **API Reference**: [API Documentation](api_reference.md)
- **Issues**: GitHub Issues page
- **Community**: Discord server
- **Email**: support@example.com

## Next Steps

After successful installation:
1. Read the [User Guide](user_guide.md) for feature overview
2. Try the quick start tutorial
3. Explore advanced features
4. Join the community for tips and support

---

*Last updated: September 2024*
*Version: 1.0.0*
