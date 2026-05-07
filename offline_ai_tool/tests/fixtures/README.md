# Test Fixtures

This directory contains sample files for testing purposes:

- `sample_audio.wav` - Sample audio file for speech-to-text testing
- `sample_document.pdf` - Sample PDF document for document processing testing  
- `sample_image.png` - Sample image file for OCR testing

## Usage

These files are used by the unit tests to verify functionality without requiring external files. They should be small, representative samples that cover the main use cases.

## Adding New Fixtures

When adding new test fixtures:
1. Keep file sizes small (< 1MB each)
2. Use representative content that tests edge cases
3. Update the .gitignore if needed to include/exclude certain test files
4. Document the purpose of each fixture file
