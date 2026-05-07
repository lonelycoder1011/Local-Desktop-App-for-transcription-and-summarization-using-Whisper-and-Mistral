# Data Directory

This directory contains application data and processing outputs:

## Directory Structure

- `processed/` - Processed documents and extracted content
- `embeddings/` - Generated embeddings and vector indices
- `temp/` - Temporary files during processing

## Data Management

### Processed Documents
- Extracted text content from various document formats
- Document metadata and processing results
- Organized by processing date and document type

### Embeddings
- FAISS vector indices for similarity search
- Document embeddings for semantic search
- Cached embeddings to avoid reprocessing

### Temporary Files
- Intermediate processing files
- Audio conversion outputs
- Temporary document extracts
- Automatically cleaned up after processing

## Privacy and Security

- All data remains local to your device
- No data is transmitted over the network
- Temporary files are securely deleted after use
- Processing history can be cleared manually

## Storage Management

- Regular cleanup of temporary files
- Configurable retention periods for processed data
- Compression of older embedding indices
- User-controlled data deletion options
