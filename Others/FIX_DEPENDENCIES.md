# Dependency Fix Guide

## Issue: Sentence Transformers Import Error

**Error**: `cannot import name 'cached_download' from 'huggingface_hub'`

**Root Cause**: Version incompatibility between `sentence-transformers` and `huggingface_hub`. The `cached_download` function was renamed in newer versions of `huggingface_hub`.

## Solution

### Option 1: Upgrade Both Packages (Recommended)
```bash
pip install --upgrade huggingface_hub sentence-transformers
```

### Option 2: Downgrade huggingface_hub
```bash
pip install huggingface_hub==0.10.1
```

### Option 3: Use Compatible Versions
```bash
pip uninstall sentence-transformers huggingface_hub
pip install sentence-transformers==2.2.2 huggingface_hub==0.16.4
```

## Verification

After applying the fix, test with:
```bash
python test_sentence_transformers.py
```

Expected output:
```
✓ sentence_transformers module imported: 2.2.2
✓ SentenceTransformer class imported
✓ sentence_transformers.util imported
✓ Model created successfully
```

## Alternative: Run Without Sentence Transformers

The application will work without sentence-transformers, but with limited embedding features:
- Text similarity calculations will use basic methods
- Semantic search will be limited
- Document clustering will be unavailable

## Current Status

The application has been updated to:
1. ✅ Detect this specific version conflict
2. ✅ Provide clear error messages and fix instructions
3. ✅ Continue running with fallback methods when sentence-transformers is unavailable
4. ✅ Work fully offline without requiring sentence-transformers

## Next Steps

1. Apply one of the fixes above
2. Run the comprehensive test: `python test_full_pipeline.py`
3. Verify all components are working properly

The application is designed to work gracefully with or without sentence-transformers, so you can proceed with testing even if this dependency remains unavailable.
