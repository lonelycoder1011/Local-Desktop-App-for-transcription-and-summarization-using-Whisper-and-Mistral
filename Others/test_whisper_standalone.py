#!/usr/bin/env python3
"""Standalone Whisper test for debugging speech-to-text functionality."""

import os
import sys
import time
import tempfile
import numpy as np
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
offline_ai_tool_path = project_root / "offline_ai_tool"
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(offline_ai_tool_path))

def create_test_audio_file(duration=3.0, sample_rate=16000, frequency=440):
    """Create a test audio file with a sine wave."""
    print(f"Creating test audio file ({duration}s)...")
    
    # Generate sine wave
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    audio_data = np.sin(2 * np.pi * frequency * t)
    
    # Convert to 16-bit PCM
    audio_data = (audio_data * 32767).astype(np.int16)
    
    # Save as WAV file
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
    temp_file.close()
    
    try:
        import wave
        with wave.open(temp_file.name, 'wb') as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_data.tobytes())
        
        print(f"  Created: {temp_file.name}")
        return temp_file.name
    except Exception as e:
        print(f"  Error creating audio file: {e}")
        return None

def test_openai_whisper_direct():
    """Test OpenAI Whisper directly without our wrapper."""
    print("\n" + "="*60)
    print("TESTING OPENAI WHISPER DIRECTLY")
    print("="*60)
    
    try:
        import whisper
        print("OK - OpenAI Whisper imported successfully")
        
        # Test model loading
        print("Loading Whisper model (base)...")
        model = whisper.load_model("base")
        print("OK - Model loaded successfully")
        
        # Create test audio
        audio_file = create_test_audio_file(duration=2.0)
        if not audio_file:
            return False
        
        # Test transcription
        print("Transcribing audio...")
        start_time = time.time()
        result = model.transcribe(audio_file)
        processing_time = time.time() - start_time
        
        print(f"OK - Transcription completed in {processing_time:.2f}s")
        print(f"Result: {result['text']}")
        
        # Cleanup
        os.unlink(audio_file)
        return True
        
    except Exception as e:
        print(f"ERROR - OpenAI Whisper direct test failed: {e}")
        return False

def test_whisper_handler():
    """Test our WhisperHandler wrapper."""
    print("\n" + "="*60)
    print("TESTING WHISPER HANDLER WRAPPER")
    print("="*60)
    
    try:
        from src.models.whisper_handler import WhisperHandler
        print("OK - WhisperHandler imported successfully")
        
        # Test initialization
        print("Initializing WhisperHandler...")
        handler = WhisperHandler(model_size="base")
        print("OK - Handler initialized")
        
        # Test model loading
        print("Loading model...")
        if not handler.load_model():
            print("ERROR - Failed to load model")
            return False
        print("OK - Model loaded successfully")
        
        # Check what type of model was loaded
        print(f"Model type: {type(handler.model)}")
        print(f"Has transcribe method: {hasattr(handler.model, 'transcribe')}")
        
        # Create test audio
        audio_file = create_test_audio_file(duration=2.0)
        if not audio_file:
            return False
        
        # Test transcription
        print("Transcribing audio...")
        start_time = time.time()
        result = handler.transcribe_audio(audio_file)
        processing_time = time.time() - start_time
        
        print(f"OK - Transcription completed in {processing_time:.2f}s")
        print(f"Result: {result.text if result else 'No result'}")
        
        # Cleanup
        handler.unload_model()
        os.unlink(audio_file)
        return True
        
    except Exception as e:
        print(f"ERROR - WhisperHandler test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_whisper_with_real_audio():
    """Test with a longer, more complex audio file."""
    print("\n" + "="*60)
    print("TESTING WITH COMPLEX AUDIO")
    print("="*60)
    
    try:
        # Create a more complex audio signal (multiple frequencies)
        duration = 3.0
        sample_rate = 16000
        t = np.linspace(0, duration, int(sample_rate * duration), False)
        
        # Mix multiple frequencies to simulate speech-like patterns
        audio_data = (
            0.3 * np.sin(2 * np.pi * 440 * t) +  # A4
            0.2 * np.sin(2 * np.pi * 880 * t) +  # A5
            0.1 * np.sin(2 * np.pi * 220 * t)    # A3
        )
        
        # Add some amplitude modulation
        envelope = 0.5 * (1 + np.sin(2 * np.pi * 2 * t))
        audio_data = audio_data * envelope
        
        # Convert to 16-bit PCM
        audio_data = (audio_data * 32767).astype(np.int16)
        
        # Save as WAV file
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
        temp_file.close()
        
        import wave
        with wave.open(temp_file.name, 'wb') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_data.tobytes())
        
        print(f"Created complex audio: {temp_file.name}")
        
        # Test with OpenAI Whisper
        import whisper
        model = whisper.load_model("base")
        result = model.transcribe(temp_file.name)
        
        print(f"Complex audio transcription: {result['text']}")
        
        # Cleanup
        os.unlink(temp_file.name)
        return True
        
    except Exception as e:
        print(f"ERROR - Complex audio test failed: {e}")
        return False

def diagnose_whisper_handler():
    """Diagnose issues with WhisperHandler."""
    print("\n" + "="*60)
    print("DIAGNOSING WHISPER HANDLER")
    print("="*60)
    
    try:
        from src.models.whisper_handler import WhisperHandler
        
        # Check initialization
        handler = WhisperHandler(model_size="base")
        print(f"Device: {handler.device}")
        print(f"Model size: {handler.model_size}")
        print(f"Compute type: {handler.compute_type}")
        
        # Check settings
        from config.settings import Settings
        settings = Settings()
        print(f"Whisper model path: {settings.audio.whisper_model_path}")
        
        # Check if local model exists
        if settings.audio.whisper_model_path:
            model_path = Path(settings.audio.whisper_model_path)
            print(f"Local model path exists: {model_path.exists()}")
            if model_path.exists():
                print(f"Contents: {list(model_path.iterdir()) if model_path.is_dir() else 'Not a directory'}")
        
        # Try loading and check what gets loaded
        print("Attempting to load model...")
        success = handler.load_model()
        print(f"Load success: {success}")
        
        if success:
            print(f"Loaded model type: {type(handler.model)}")
            print(f"Model attributes: {[attr for attr in dir(handler.model) if not attr.startswith('_')]}")
            
            # Check if it's the right type
            if hasattr(handler.model, 'transcribe'):
                print("OK - Model has transcribe method (OpenAI Whisper)")
            elif hasattr(handler.model, 'generate'):
                print("WARNING - Model has generate method (Transformers Whisper)")
            else:
                print("ERROR - Unknown model type")
        
        return success
        
    except Exception as e:
        print(f"ERROR - Diagnosis failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all Whisper tests."""
    print("WHISPER STANDALONE TEST SUITE")
    print("="*80)
    
    results = {}
    
    # Test 1: Direct OpenAI Whisper
    results["direct_whisper"] = test_openai_whisper_direct()
    
    # Test 2: Diagnose WhisperHandler
    results["diagnosis"] = diagnose_whisper_handler()
    
    # Test 3: WhisperHandler wrapper
    results["whisper_handler"] = test_whisper_handler()
    
    # Test 4: Complex audio
    results["complex_audio"] = test_whisper_with_real_audio()
    
    # Summary
    print("\n" + "="*80)
    print("TEST RESULTS SUMMARY")
    print("="*80)
    
    for test_name, success in results.items():
        status = "PASS" if success else "FAIL"
        print(f"{test_name:20}: {status}")
    
    total_tests = len(results)
    passed_tests = sum(results.values())
    
    print(f"\nOverall: {passed_tests}/{total_tests} tests passed ({passed_tests/total_tests*100:.1f}%)")
    
    if passed_tests == total_tests:
        print("SUCCESS - All tests passed!")
    elif results.get("direct_whisper", False):
        print("INFO - OpenAI Whisper works directly - issue is in WhisperHandler wrapper")
    else:
        print("ERROR - OpenAI Whisper has fundamental issues")

if __name__ == "__main__":
    main()
