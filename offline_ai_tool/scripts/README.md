# Scripts Directory

This directory contains utility scripts for setup, maintenance, and testing:

## Available Scripts

### Setup Scripts
- `setup_environment.py` - Complete environment setup and configuration
- `download_models.py` - Download and verify AI models

### Testing Scripts  
- `run_tests.py` - Execute the complete test suite

## Usage

### Initial Setup
```bash
# Set up the complete environment
python scripts/setup_environment.py

# Download required AI models
python scripts/download_models.py
```

### Testing
```bash
# Run all tests
python scripts/run_tests.py

# Run specific test categories
python scripts/run_tests.py --category core
python scripts/run_tests.py --category models
python scripts/run_tests.py --category gui
```

## Script Features

### Environment Setup
- Creates virtual environment if needed
- Installs all dependencies
- Configures application settings
- Verifies system requirements

### Model Downloads
- Downloads Whisper models
- Downloads embedding models
- Sets up Ollama for LLM
- Verifies model integrity

### Test Runner
- Comprehensive test execution
- Coverage reporting
- Performance benchmarking
- Cross-platform compatibility testing

## Requirements

- Python 3.8+
- Internet connection (for initial setup only)
- Sufficient disk space for models
- Administrative privileges (for some system configurations)
