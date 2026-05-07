#!/usr/bin/env python3
"""
Test GUI Audio Integration
Diagnose real-time and file audio processing issues
"""

import sys
from pathlib import Path

# Add project paths
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "offline_ai_tool"))

def test_local_whisper_model():
    """Test loading the local HuggingFace Whisper model"""
    print("\n" + "="*60)
    print("TEST: Local HuggingFace Whisper Model Loading")
    print("="*60)
    
    model_path = project_root / "offline_ai_tool" / "models" / "whisper"
    print(f"\nModel path: {model_path}")
    print(f"Model exists: {model_path.exists()}")
    
    pytorch_model = model_path / "pytorch_model.bin"
    print(f"pytorch_model.bin exists: {pytorch_model.exists()}")
    print(f"pytorch_model.bin size: {pytorch_model.stat().st_size / (1024**3):.2f} GB")
    
    try:
        print("\n[1/4] Importing WhisperHandler...")
        from src.models.whisper_handler import WhisperHandler
        print("  [OK] WhisperHandler imported")
        
        print("\n[2/4] Creating WhisperHandler with local model path...")
        handler = WhisperHandler(model_size="base")
        print(f"  [OK] Handler created")
        print(f"  Model size: {handler.model_size}")
        print(f"  Device: {handler.device}")
        
        print("\n[3/4] Loading model from local path...")
        success = handler.load_model()
        
        if success:
            print("  [OK] Model loaded successfully!")
            print(f"  Model type: {handler.model_type}")
            print(f"  Is loaded: {handler.is_loaded}")
            print(f"  Has processor: {handler.processor is not None}")
            return handler
        else:
            print("  [FAIL] Model loading returned False")
            return None
            
    except Exception as e:
        print(f"  [ERROR] {e}")
        import traceback
        traceback.print_exc()
        return None

def test_audio_processor_init():
    """Test AudioProcessor initialization with WhisperHandler"""
    print("\n" + "="*60)
    print("TEST: AudioProcessor Initialization")
    print("="*60)
    
    try:
        print("\n[1/3] Loading WhisperHandler...")
        from src.models.whisper_handler import WhisperHandler
        whisper_handler = WhisperHandler(model_size="base")
        
        if not whisper_handler.load_model():
            print("  [FAIL] Could not load Whisper model")
            return None
        print("  [OK] WhisperHandler loaded")
        
        print("\n[2/3] Creating AudioProcessor...")
        from src.core.audio_processor import AudioProcessor
        audio_processor = AudioProcessor(whisper_handler=whisper_handler)
        print("  [OK] AudioProcessor created")
        
        print("\n[3/3] Initializing audio system...")
        audio_processor.initialize_audio_system()
        print("  [OK] Audio system initialized")
        
        devices = audio_processor.get_audio_devices()
        print(f"  Found {len(devices)} audio devices")
        
        return audio_processor
        
    except Exception as e:
        print(f"  [ERROR] {e}")
        import traceback
        traceback.print_exc()
        return None

def test_transcription_simulation():
    """Test actual transcription with a simple audio array"""
    print("\n" + "="*60)
    print("TEST: Transcription Simulation")
    print("="*60)
    
    try:
        print("\n[1/5] Setting up components...")
        from src.models.whisper_handler import WhisperHandler
        from src.core.audio_processor import AudioProcessor
        import numpy as np
        import tempfile
        import wave
        
        print("\n[2/5] Loading Whisper model...")
        whisper_handler = WhisperHandler(model_size="base")
        if not whisper_handler.load_model():
            print("  [FAIL] Model not loaded")
            return False
        print("  [OK] Model loaded")
        
        print("\n[3/5] Creating test audio...")
        # Create a simple test audio (silence for now)
        sample_rate = 16000
        duration = 2
        audio_data = np.zeros(int(sample_rate * duration), dtype=np.float32)
        
        print("\n[4/5] Testing transcribe method...")
        result = whisper_handler.transcribe(audio_data)
        print(f"  [OK] Transcription completed")
        print(f"  Result: {result.text if hasattr(result, 'text') else result}")
        
        print("\n[5/5] Testing file processing...")
        # Create temp WAV file
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            temp_file = f.name
        
        audio_int = (audio_data * 32767).astype(np.int16)
        with wave.open(temp_file, 'w') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_int.tobytes())
        
        audio_processor = AudioProcessor(whisper_handler=whisper_handler)
        result = audio_processor.process_audio_file(temp_file)
        
        print(f"  [OK] File processing completed")
        print(f"  Result text: {result.text if hasattr(result, 'text') else 'No text'}")
        
        Path(temp_file).unlink()
        return True
        
    except Exception as e:
        print(f"  [ERROR] {e}")
        import traceback
        traceback.print_exc()
        return False

def test_gui_integration():
    """Test how GUI initializes audio components"""
    print("\n" + "="*60)
    print("TEST: GUI Integration Check")
    print("="*60)
    
    try:
        print("\n[1/2] Checking GUI imports...")
        from gui_main import AudioProcessingTab
        print("  [OK] AudioProcessingTab imported")
        
        print("\n[2/2] Checking BACKEND_AVAILABLE flag...")
        from gui_main import BACKEND_AVAILABLE
        print(f"  Backend available: {BACKEND_AVAILABLE}")
        
        if not BACKEND_AVAILABLE:
            print("  [WARNING] Backend not available in GUI!")
            print("  This is why audio features don't work!")
            return False
        
        return True
        
    except Exception as e:
        print(f"  [ERROR] {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all diagnostic tests"""
    print("\n" + "="*60)
    print("GUI AUDIO INTEGRATION DIAGNOSTICS")
    print("="*60)
    
    results = {}
    
    # Test each component
    print("\n>>> Test 1: Local Model Loading")
    handler = test_local_whisper_model()
    results['Model Loading'] = handler is not None
    
    print("\n>>> Test 2: AudioProcessor Init")
    audio_proc = test_audio_processor_init()
    results['AudioProcessor'] = audio_proc is not None
    
    print("\n>>> Test 3: Transcription")
    results['Transcription'] = test_transcription_simulation()
    
    print("\n>>> Test 4: GUI Integration")
    results['GUI Integration'] = test_gui_integration()
    
    # Summary
    print("\n" + "="*60)
    print("DIAGNOSTIC SUMMARY")
    print("="*60)
    
    for test_name, result in results.items():
        status = "[PASS]" if result else "[FAIL]"
        print(f"  {status} {test_name}")
    
    if all(results.values()):
        print("\n[SUCCESS] All components working!")
        print("If GUI still has issues, it's a GUI-specific integration problem.")
    else:
        print("\n[ISSUES FOUND] Some components failed.")
        print("Check the detailed output above for errors.")
    
    return 0 if all(results.values()) else 1

if __name__ == "__main__":
    sys.exit(main())
