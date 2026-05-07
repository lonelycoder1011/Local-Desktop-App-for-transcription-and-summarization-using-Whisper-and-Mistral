#!/usr/bin/env python3
"""
Test Audio Processing Integration
Debug and test the audio processing functionality
"""

import sys
from pathlib import Path

# Add project paths
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "offline_ai_tool"))

def test_whisper_handler():
    """Test WhisperHandler initialization and model loading"""
    print("\n" + "="*60)
    print("TEST 1: WhisperHandler")
    print("="*60)
    
    try:
        from src.models.whisper_handler import WhisperHandler
        
        print("\n[1/4] Creating WhisperHandler...")
        handler = WhisperHandler(model_size="base")
        print("  [OK] WhisperHandler created")
        
        print("\n[2/4] Loading Whisper model...")
        try:
            success = handler.load_model()
            if success:
                print("  [OK] Model loaded successfully")
            else:
                print("  [FAIL] Model loading returned False")
                print("  Possible reasons:")
                print("    - Model files not downloaded")
                print("    - Whisper package not installed")
                return False
        except Exception as e:
            print(f"  [ERROR] Model loading failed: {e}")
            print("  Possible reasons:")
            print("    - Run: pip install openai-whisper")
            print("    - Model will auto-download on first use")
            return False
        
        print("\n[3/4] Checking model state...")
        if handler.is_loaded:
            print("  [OK] Model is loaded and ready")
        else:
            print("  [FAIL] Model state shows not loaded")
            return False
        
        print("\n[4/4] Getting available models...")
        models = WhisperHandler.get_available_models()
        print(f"  [OK] Available models: {list(models.keys())}")
        
        return True
        
    except Exception as e:
        print(f"  [ERROR] WhisperHandler test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_audio_processor():
    """Test AudioProcessor initialization"""
    print("\n" + "="*60)
    print("TEST 2: AudioProcessor")
    print("="*60)
    
    try:
        from src.core.audio_processor import AudioProcessor
        from src.models.whisper_handler import WhisperHandler
        
        print("\n[1/5] Creating WhisperHandler...")
        whisper_handler = WhisperHandler(model_size="base")
        print("  [OK] WhisperHandler created")
        
        print("\n[2/5] Creating AudioProcessor...")
        audio_processor = AudioProcessor(whisper_handler=whisper_handler)
        print("  [OK] AudioProcessor created")
        
        print("\n[3/5] Initializing audio system...")
        audio_processor.initialize_audio_system()
        print("  [OK] Audio system initialized")
        
        print("\n[4/5] Getting audio devices...")
        devices = audio_processor.get_audio_devices()
        print(f"  [OK] Found {len(devices)} audio devices:")
        for i, device in enumerate(devices[:3]):  # Show first 3
            print(f"      {i}: {device.get('name', 'Unknown')}")
        
        print("\n[5/5] Checking capabilities...")
        print(f"  - Real-time processing: {'Available' if hasattr(audio_processor, 'start_real_time_processing') else 'Missing'}")
        print(f"  - File processing: {'Available' if hasattr(audio_processor, 'process_audio_file') else 'Missing'}")
        
        return True
        
    except Exception as e:
        print(f"  [ERROR] AudioProcessor test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_audio_file_processing():
    """Test processing a sample audio file"""
    print("\n" + "="*60)
    print("TEST 3: Audio File Processing (Simulation)")
    print("="*60)
    
    try:
        from src.core.audio_processor import AudioProcessor
        from src.models.whisper_handler import WhisperHandler
        import numpy as np
        import tempfile
        import wave
        
        print("\n[1/4] Creating test audio file...")
        # Create a simple test WAV file
        sample_rate = 16000
        duration = 2  # 2 seconds
        frequency = 440  # A4 note
        
        t = np.linspace(0, duration, int(sample_rate * duration))
        audio_data = np.sin(2 * np.pi * frequency * t) * 0.3
        audio_data = (audio_data * 32767).astype(np.int16)
        
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            test_file = f.name
            with wave.open(test_file, 'w') as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_data.tobytes())
        
        print(f"  [OK] Created test file: {test_file}")
        
        print("\n[2/4] Creating AudioProcessor...")
        whisper_handler = WhisperHandler(model_size="base")
        audio_processor = AudioProcessor(whisper_handler=whisper_handler)
        print("  [OK] AudioProcessor created")
        
        print("\n[3/4] Loading Whisper model...")
        if not whisper_handler.load_model():
            print("  [SKIP] Model not available - install with: pip install openai-whisper")
            Path(test_file).unlink()
            return False
        print("  [OK] Model loaded")
        
        print("\n[4/4] Processing test audio file...")
        try:
            result = audio_processor.process_audio_file(test_file)
            print(f"  [OK] Processing completed")
            print(f"  Result text: {result.text if result.text else '(no text)'}")
            Path(test_file).unlink()
            return True
        except Exception as e:
            print(f"  [ERROR] Processing failed: {e}")
            Path(test_file).unlink()
            return False
        
    except Exception as e:
        print(f"  [ERROR] File processing test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all integration tests"""
    print("\n" + "="*60)
    print("AUDIO PROCESSING INTEGRATION TESTS")
    print("="*60)
    
    results = {
        'WhisperHandler': test_whisper_handler(),
        'AudioProcessor': test_audio_processor(),
        'File Processing': test_audio_file_processing()
    }
    
    print("\n" + "="*60)
    print("TEST RESULTS SUMMARY")
    print("="*60)
    
    for test_name, result in results.items():
        status = "[PASS]" if result else "[FAIL]"
        print(f"  {status} {test_name}")
    
    all_passed = all(results.values())
    
    if all_passed:
        print("\n" + "="*60)
        print("ALL TESTS PASSED!")
        print("="*60)
        print("\nAudio processing should work in the GUI.")
        return 0
    else:
        print("\n" + "="*60)
        print("SOME TESTS FAILED")
        print("="*60)
        print("\nRecommendations:")
        if not results['WhisperHandler']:
            print("  1. Install Whisper: pip install openai-whisper")
            print("  2. Install PyTorch: pip install torch")
        if not results['AudioProcessor']:
            print("  1. Install sounddevice: pip install sounddevice")
            print("  2. Install numpy: pip install numpy")
        return 1

if __name__ == "__main__":
    sys.exit(main())
