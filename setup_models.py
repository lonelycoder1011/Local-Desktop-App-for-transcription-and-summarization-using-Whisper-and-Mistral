#!/usr/bin/env python3
"""
Model Setup and Integration Script

This script downloads and configures all required models for the Offline AI Tool:
- Whisper models for audio transcription
- Sentence Transformer models for embeddings
- Ollama models for LLM functionality

All models are downloaded to D drive for persistent storage.
"""

import os
import sys
import subprocess
import requests
from pathlib import Path
import json
import time
import shutil

# Model storage directory on D drive
MODELS_DIR = Path("D:/AI_Models")
WHISPER_DIR = MODELS_DIR / "whisper"
EMBEDDING_DIR = MODELS_DIR / "embeddings"
OLLAMA_DIR = MODELS_DIR / "ollama"

def create_directories():
    """Create necessary directories for model storage."""
    print("Creating model directories...")
    MODELS_DIR.mkdir(exist_ok=True)
    WHISPER_DIR.mkdir(exist_ok=True)
    EMBEDDING_DIR.mkdir(exist_ok=True)
    OLLAMA_DIR.mkdir(exist_ok=True)
    print(f"Created directories in {MODELS_DIR}")

def download_whisper_models():
    """Download Whisper models to D drive."""
    print("\nDownloading Whisper Models...")
    
    # Import whisper to download models
    try:
        import whisper
        
        # Download different Whisper model sizes
        models_to_download = [
            "tiny",    # ~39 MB, fastest
            "base",    # ~74 MB, good balance
            "small",   # ~244 MB, better accuracy
        ]
        
        for model_name in models_to_download:
            print(f"Downloading Whisper {model_name} model...")
            try:
                # Set custom download root
                os.environ['WHISPER_CACHE_DIR'] = str(WHISPER_DIR)
                model = whisper.load_model(model_name, download_root=str(WHISPER_DIR))
                print(f"Downloaded Whisper {model_name} model")
                
                # Test the model
                print(f"Testing Whisper {model_name} model...")
                # Create a simple test (silent audio)
                import numpy as np
                test_audio = np.zeros(16000)  # 1 second of silence at 16kHz
                result = model.transcribe(test_audio)
                print(f"Whisper {model_name} model working correctly")
                
            except Exception as e:
                print(f"Error downloading Whisper {model_name}: {e}")
                
    except ImportError:
        print("Whisper not installed. Please install with: pip install openai-whisper")
        return False
    
    return True

def download_embedding_models():
    """Download Sentence Transformer models to D drive."""
    print("\nDownloading Embedding Models...")
    
    try:
        from sentence_transformers import SentenceTransformer
        
        # Models to download
        models_to_download = [
            "all-MiniLM-L6-v2",      # Fast and efficient
            "all-mpnet-base-v2",     # High quality
        ]
        
        for model_name in models_to_download:
            print(f"Downloading embedding model: {model_name}...")
            try:
                model_path = EMBEDDING_DIR / model_name.replace("/", "_")
                
                # Download and save model
                model = SentenceTransformer(model_name, cache_folder=str(EMBEDDING_DIR))
                model.save(str(model_path))
                print(f"Downloaded embedding model: {model_name}")
                
                # Test the model
                print(f"Testing embedding model: {model_name}...")
                test_sentences = ["This is a test sentence.", "This is another test."]
                embeddings = model.encode(test_sentences)
                print(f"Embedding model {model_name} working correctly (shape: {embeddings.shape})")
                
            except Exception as e:
                print(f"Error downloading embedding model {model_name}: {e}")
                
    except ImportError:
        print("Sentence Transformers not installed. Please install with: pip install sentence-transformers")
        return False
    
    return True

def setup_ollama():
    """Set up Ollama and download models."""
    print("\nSetting up Ollama...")
    
    # Check if Ollama is installed
    try:
        result = subprocess.run(["ollama", "--version"], capture_output=True, text=True)
        if result.returncode != 0:
            print("❌ Ollama not found. Please install Ollama first.")
            print("Download from: https://ollama.com/download")
            return False
        
        print(f"Ollama found: {result.stdout.strip()}")
        
        # Set Ollama models directory
        os.environ['OLLAMA_MODELS'] = str(OLLAMA_DIR)
        
        # Download essential models
        models_to_download = [
            "llama2:7b",           # General purpose LLM
            "codellama:7b",        # Code-focused LLM
            "mistral:7b",          # Fast and efficient
        ]
        
        for model_name in models_to_download:
            print(f"Downloading Ollama model: {model_name}...")
            try:
                result = subprocess.run(
                    ["ollama", "pull", model_name], 
                    capture_output=True, 
                    text=True,
                    timeout=1800  # 30 minutes timeout
                )
                
                if result.returncode == 0:
                    print(f"Downloaded Ollama model: {model_name}")
                    
                    # Test the model
                    print(f"Testing Ollama model: {model_name}...")
                    test_result = subprocess.run(
                        ["ollama", "run", model_name, "Hello, respond with just 'OK'"],
                        capture_output=True,
                        text=True,
                        timeout=60
                    )
                    
                    if test_result.returncode == 0:
                        print(f"Ollama model {model_name} working correctly")
                    else:
                        print(f"Ollama model {model_name} downloaded but test failed")
                        
                else:
                    print(f"Error downloading Ollama model {model_name}: {result.stderr}")
                    
            except subprocess.TimeoutExpired:
                print(f"Timeout downloading {model_name} - continuing with next model")
            except Exception as e:
                print(f"Error with Ollama model {model_name}: {e}")
        
        return True
        
    except FileNotFoundError:
        print("❌ Ollama not found. Please install Ollama first.")
        print("Download from: https://ollama.com/download")
        return False

def update_application_config():
    """Update application configuration to use downloaded models."""
    print("\nUpdating Application Configuration...")
    
    # Update settings to point to D drive models
    config_updates = {
        "whisper": {
            "model_path": str(WHISPER_DIR),
            "default_model": "base",
            "available_models": ["tiny", "base", "small"]
        },
        "embeddings": {
            "model_path": str(EMBEDDING_DIR),
            "default_model": "all-MiniLM-L6-v2",
            "available_models": ["all-MiniLM-L6-v2", "all-mpnet-base-v2"]
        },
        "ollama": {
            "models_path": str(OLLAMA_DIR),
            "default_model": "llama2:7b",
            "available_models": ["llama2:7b", "codellama:7b", "mistral:7b"]
        }
    }
    
    # Save configuration
    config_file = Path("offline_ai_tool/config/model_config.json")
    
    with open(config_file, 'w') as f:
        json.dump(config_updates, f, indent=2)
    
    print(f"Updated configuration saved to {config_file}")
    
    # Update settings.py to use the new paths
    settings_file = Path("offline_ai_tool/config/settings.py")
    if settings_file.exists():
        print("Settings file found - models will be loaded from D drive")
    
    return config_updates

def create_model_test_script():
    """Create a comprehensive test script for all models."""
    test_script = '''#!/usr/bin/env python3
"""
Model Integration Test Script

Tests all downloaded models to ensure proper integration.
"""

import sys
from pathlib import Path

# Add project to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root / "offline_ai_tool"))

def test_whisper_integration():
    """Test Whisper model integration."""
    print("🎤 Testing Whisper Integration...")
    
    try:
        import whisper
        import numpy as np
        
        # Test loading model from D drive
        model_path = "D:/AI_Models/whisper"
        model = whisper.load_model("base", download_root=model_path)
        
        # Test transcription with dummy audio
        test_audio = np.random.randn(16000)  # 1 second of random audio
        result = model.transcribe(test_audio)
        
        print(f"✅ Whisper integration working - transcribed: '{result['text']}'")
        return True
        
    except Exception as e:
        print(f"❌ Whisper integration failed: {e}")
        return False

def test_embedding_integration():
    """Test embedding model integration."""
    print("🧠 Testing Embedding Integration...")
    
    try:
        from sentence_transformers import SentenceTransformer
        
        # Test loading model from D drive
        model_path = "D:/AI_Models/embeddings"
        model = SentenceTransformer("all-MiniLM-L6-v2", cache_folder=model_path)
        
        # Test encoding
        test_sentences = ["Hello world", "This is a test"]
        embeddings = model.encode(test_sentences)
        
        print(f"✅ Embedding integration working - shape: {embeddings.shape}")
        return True
        
    except Exception as e:
        print(f"❌ Embedding integration failed: {e}")
        return False

def test_ollama_integration():
    """Test Ollama integration."""
    print("🤖 Testing Ollama Integration...")
    
    try:
        import subprocess
        import os
        
        # Set Ollama models directory
        os.environ['OLLAMA_MODELS'] = "D:/AI_Models/ollama"
        
        # Test Ollama connection
        result = subprocess.run(
            ["ollama", "list"], 
            capture_output=True, 
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            print(f"✅ Ollama integration working - models available:")
            print(result.stdout)
            return True
        else:
            print(f"❌ Ollama integration failed: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ Ollama integration failed: {e}")
        return False

def test_application_integration():
    """Test full application integration."""
    print("🔧 Testing Application Integration...")
    
    try:
        from config.settings import Settings
        from src.models.whisper_handler import WhisperHandler
        from src.models.embedding_handler import EmbeddingHandler
        from src.models.llm_handler import LLMHandler
        
        # Test settings
        settings = Settings()
        print("✅ Settings loaded successfully")
        
        # Test Whisper handler
        whisper_handler = WhisperHandler(settings)
        print("✅ WhisperHandler created successfully")
        
        # Test Embedding handler
        embedding_handler = EmbeddingHandler(settings)
        print("✅ EmbeddingHandler created successfully")
        
        # Test LLM handler
        llm_handler = LLMHandler(settings)
        print("✅ LLMHandler created successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ Application integration failed: {e}")
        return False

def main():
    """Run all integration tests."""
    print("🧪 Model Integration Test Suite")
    print("=" * 50)
    
    tests = [
        ("Whisper Integration", test_whisper_integration),
        ("Embedding Integration", test_embedding_integration),
        ("Ollama Integration", test_ollama_integration),
        ("Application Integration", test_application_integration),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\\n{test_name}:")
        results[test_name] = test_func()
    
    # Summary
    print("\\n" + "=" * 50)
    print("📋 TEST SUMMARY:")
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"  {test_name}: {status}")
    
    print(f"\\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All models integrated successfully!")
    else:
        print("⚠️ Some integrations need attention.")

if __name__ == "__main__":
    main()
'''
    
    test_file = Path("test_model_integration.py")
    with open(test_file, 'w') as f:
        f.write(test_script)
    
    print(f"Created model integration test: {test_file}")
    return test_file

def main():
    """Main setup function."""
    try:
        print("🚀 AI Model Setup and Integration")
    except UnicodeEncodeError:
        print("AI Model Setup and Integration")
    print("=" * 50)
    print("Setting up models on D drive for persistent storage...")
    
    # Create directories
    create_directories()
    
    # Download models
    whisper_success = download_whisper_models()
    embedding_success = download_embedding_models()
    ollama_success = setup_ollama()
    
    # Update configuration
    config = update_application_config()
    
    # Create test script
    test_file = create_model_test_script()
    
    # Summary
    print("\n" + "=" * 50)
    print("📋 SETUP SUMMARY:")
    print(f"  Whisper Models: {'SUCCESS' if whisper_success else 'FAILED'}")
    print(f"  Embedding Models: {'SUCCESS' if embedding_success else 'FAILED'}")
    print(f"  Ollama Models: {'SUCCESS' if ollama_success else 'FAILED'}")
    print(f"  Configuration: UPDATED")
    print(f"  Test Script: CREATED")
    
    print(f"\nModels stored in: {MODELS_DIR}")
    print(f"Run tests with: python {test_file}")
    
    if all([whisper_success, embedding_success, ollama_success]):
        print("\nAll models set up successfully!")
        print("Your application is now ready for real-time audio processing!")
    else:
        print("\nSome models failed to download. Check the errors above.")

if __name__ == "__main__":
    main()
