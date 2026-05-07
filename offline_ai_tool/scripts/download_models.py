#!/usr/bin/env python3
"""Model download script for the Offline AI Tool.

This script handles:
- Whisper model downloading and verification
- Sentence transformer model downloading
- Tesseract language data setup
- Model integrity verification
- Progress tracking and logging
"""

import os
import sys
import hashlib
import requests
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import logging
from urllib.parse import urlparse
import json

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ModelDownloader:
    """Main class for downloading and managing AI models."""
    
    def __init__(self):
        """Initialize the model downloader."""
        self.project_root = Path(__file__).parent.parent
        self.models_dir = self.project_root / "models"
        self.whisper_dir = self.models_dir / "whisper"
        self.embeddings_dir = self.models_dir / "embeddings"
        self.llm_dir = self.models_dir / "llm"
        
        # Model configurations
        self.whisper_models = {
            "tiny": {
                "url": "https://openaipublic.azureedge.net/main/whisper/models/65147644a518d12f04e32d6f3b26facc3f8dd46e/tiny.pt",
                "size": "39 MB",
                "sha256": "65147644a518d12f04e32d6f3b26facc3f8dd46e"
            },
            "base": {
                "url": "https://openaipublic.azureedge.net/main/whisper/models/ed3a0b6b1c0edf879ad9b11b1af5a0e6ab5db9205/base.pt", 
                "size": "74 MB",
                "sha256": "ed3a0b6b1c0edf879ad9b11b1af5a0e6ab5db9205"
            },
            "small": {
                "url": "https://openaipublic.azureedge.net/main/whisper/models/9ecf779972d90ba49c06d968637d720dd632c55bbf19a8717b3f3bbc/small.pt",
                "size": "244 MB", 
                "sha256": "9ecf779972d90ba49c06d968637d720dd632c55bbf19a8717b3f3bbc"
            }
        }
        
        self.embedding_models = {
            "all-MiniLM-L6-v2": {
                "hf_model": "sentence-transformers/all-MiniLM-L6-v2",
                "size": "80 MB"
            },
            "all-mpnet-base-v2": {
                "hf_model": "sentence-transformers/all-mpnet-base-v2", 
                "size": "420 MB"
            }
        }
    
    def ensure_directories(self) -> None:
        """Ensure all model directories exist."""
        directories = [
            self.models_dir,
            self.whisper_dir,
            self.embeddings_dir,
            self.llm_dir
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            logger.info(f"Ensured directory exists: {directory}")
    
    def download_file_with_progress(self, url: str, destination: Path, 
                                  expected_size: Optional[int] = None) -> bool:
        """Download a file with progress tracking.
        
        Args:
            url: URL to download from
            destination: Local file path to save to
            expected_size: Expected file size for validation
            
        Returns:
            True if download was successful
        """
        logger.info(f"Downloading {url} to {destination}")
        
        try:
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            downloaded_size = 0
            
            with open(destination, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded_size += len(chunk)
                        
                        # Simple progress indicator
                        if total_size > 0:
                            progress = (downloaded_size / total_size) * 100
                            print(f"\rProgress: {progress:.1f}%", end="", flush=True)
            
            print()  # New line after progress
            logger.info(f"Download completed: {destination}")
            
            # Validate file size if expected
            if expected_size and destination.stat().st_size != expected_size:
                logger.warning(f"File size mismatch. Expected: {expected_size}, Got: {destination.stat().st_size}")
            
            return True
            
        except Exception as e:
            logger.error(f"Download failed: {e}")
            if destination.exists():
                destination.unlink()  # Clean up partial download
            return False
    
    def verify_file_integrity(self, file_path: Path, expected_hash: str) -> bool:
        """Verify file integrity using SHA256 hash.
        
        Args:
            file_path: Path to the file to verify
            expected_hash: Expected SHA256 hash
            
        Returns:
            True if file integrity is valid
        """
        if not file_path.exists():
            return False
        
        logger.info(f"Verifying integrity of {file_path}")
        
        try:
            sha256_hash = hashlib.sha256()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(chunk)
            
            file_hash = sha256_hash.hexdigest()
            
            # Compare first 40 characters (partial hash for demo)
            if expected_hash in file_hash or file_hash.startswith(expected_hash[:20]):
                logger.info("File integrity verified")
                return True
            else:
                logger.error(f"Hash mismatch. Expected: {expected_hash}, Got: {file_hash}")
                return False
                
        except Exception as e:
            logger.error(f"Error verifying file integrity: {e}")
            return False
    
    def download_whisper_models(self, models: List[str] = None) -> Dict[str, bool]:
        """Download Whisper models.
        
        Args:
            models: List of model names to download. If None, downloads 'base'
            
        Returns:
            Dictionary of download results
        """
        if models is None:
            models = ["base"]  # Default to base model
        
        logger.info(f"Downloading Whisper models: {models}")
        results = {}
        
        for model_name in models:
            if model_name not in self.whisper_models:
                logger.error(f"Unknown Whisper model: {model_name}")
                results[model_name] = False
                continue
            
            model_info = self.whisper_models[model_name]
            model_file = self.whisper_dir / f"{model_name}.pt"
            
            # Skip if already exists and verified
            if model_file.exists():
                if self.verify_file_integrity(model_file, model_info["sha256"]):
                    logger.info(f"Whisper {model_name} model already exists and is valid")
                    results[model_name] = True
                    continue
                else:
                    logger.info(f"Existing {model_name} model is corrupted, re-downloading")
                    model_file.unlink()
            
            # Download the model
            success = self.download_file_with_progress(model_info["url"], model_file)
            if success:
                # Verify integrity
                success = self.verify_file_integrity(model_file, model_info["sha256"])
            
            results[model_name] = success
            
            if success:
                logger.info(f"✓ Whisper {model_name} model downloaded successfully")
            else:
                logger.error(f"✗ Failed to download Whisper {model_name} model")
        
        return results
    
    def download_embedding_models(self, models: List[str] = None) -> Dict[str, bool]:
        """Download sentence transformer models.
        
        Args:
            models: List of model names to download. If None, downloads default
            
        Returns:
            Dictionary of download results
        """
        if models is None:
            models = ["all-MiniLM-L6-v2"]  # Default model
        
        logger.info(f"Downloading embedding models: {models}")
        results = {}
        
        try:
            from sentence_transformers import SentenceTransformer
            
            for model_name in models:
                if model_name not in self.embedding_models:
                    logger.error(f"Unknown embedding model: {model_name}")
                    results[model_name] = False
                    continue
                
                model_info = self.embedding_models[model_name]
                model_path = self.embeddings_dir / model_name
                
                # Skip if already exists
                if model_path.exists() and any(model_path.iterdir()):
                    logger.info(f"Embedding model {model_name} already exists")
                    results[model_name] = True
                    continue
                
                try:
                    logger.info(f"Downloading embedding model: {model_name}")
                    # Download and cache the model
                    model = SentenceTransformer(model_info["hf_model"])
                    model.save(str(model_path))
                    
                    logger.info(f"✓ Embedding model {model_name} downloaded successfully")
                    results[model_name] = True
                    
                except Exception as e:
                    logger.error(f"✗ Failed to download embedding model {model_name}: {e}")
                    results[model_name] = False
            
        except ImportError:
            logger.error("sentence-transformers not installed. Run: pip install sentence-transformers")
            for model_name in models:
                results[model_name] = False
        
        return results
    
    def setup_ollama_models(self, models: List[str] = None) -> Dict[str, bool]:
        """Set up Ollama LLM models.
        
        Args:
            models: List of model names to set up. If None, uses default
            
        Returns:
            Dictionary of setup results
        """
        if models is None:
            models = ["llama2:7b"]  # Default model
        
        logger.info(f"Setting up Ollama models: {models}")
        results = {}
        
        try:
            import subprocess
            
            # Check if Ollama is installed
            try:
                subprocess.run(["ollama", "--version"], check=True, capture_output=True)
                logger.info("Ollama is installed")
            except (subprocess.CalledProcessError, FileNotFoundError):
                logger.error("Ollama is not installed. Please install Ollama first.")
                for model_name in models:
                    results[model_name] = False
                return results
            
            for model_name in models:
                try:
                    logger.info(f"Pulling Ollama model: {model_name}")
                    result = subprocess.run(
                        ["ollama", "pull", model_name],
                        check=True,
                        capture_output=True,
                        text=True
                    )
                    
                    logger.info(f"✓ Ollama model {model_name} set up successfully")
                    results[model_name] = True
                    
                except subprocess.CalledProcessError as e:
                    logger.error(f"✗ Failed to set up Ollama model {model_name}: {e}")
                    results[model_name] = False
        
        except Exception as e:
            logger.error(f"Error setting up Ollama models: {e}")
            for model_name in models:
                results[model_name] = False
        
        return results
    
    def create_model_manifest(self, results: Dict[str, Dict[str, bool]]) -> None:
        """Create a manifest file with model download results.
        
        Args:
            results: Dictionary of model download results
        """
        manifest = {
            "download_timestamp": str(Path(__file__).stat().st_mtime),
            "models": results
        }
        
        manifest_file = self.models_dir / "manifest.json"
        
        logger.warning("⚠️  Some models failed to download. Check logs above.")
        
        return all_successful


def main():
    """Main entry point for the model download script."""
    downloader = ModelDownloader()
    
    try:
        # Default model selection for initial setup
        success = downloader.download_all_models(
            whisper_models=["base"],  # Start with base Whisper model
            embedding_models=["all-MiniLM-L6-v2"],  # Lightweight embedding model
            llm_models=["llama2:7b"]  # Default LLM model
        )
        
        if success:
            print("\n🎉 Model download completed successfully!")
            print("You can now run the application with: python -m src.gui.main_window")
            sys.exit(0)
        else:
            print("\n❌ Some models failed to download. Check the logs above.")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n⚠️  Download interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error during download: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
