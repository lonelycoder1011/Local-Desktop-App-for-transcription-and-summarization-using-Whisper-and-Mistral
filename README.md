# Offline AI Tool for Dictation and Document Processing

A Python desktop application for offline speech-to-text dictation and local document processing.

The main application package lives in `offline_ai_tool/`. See `offline_ai_tool/README.md` for the detailed feature list, setup notes, and project structure.

## Quick Start

```powershell
cd offline_ai_tool
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

Note: Install Tesseract OCR, Ollama, pulls whisper and mistral weights, connect the app with ollama so that the whisper and mistral can be used by the app. You can contact me in case of any issue.
```

## Repository Notes

- Runtime logs, SQLite history databases, Python caches, pytest caches, local embeddings, and downloaded AI model files are ignored by Git.
- Large model files should be downloaded or generated locally instead of committed to GitHub.
- Local document drafts and temporary Office files are kept out of version control by default.
- The project license is still marked as "to be determined" in the package README, so choose a license before publishing the repository publicly.
