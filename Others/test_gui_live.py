#!/usr/bin/env python3
"""
Test GUI Audio Features Live
Test real-time and file audio processing from GUI
"""

import sys
from pathlib import Path
import numpy as np
import wave
import tempfile

# Add project paths
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "offline_ai_tool"))

def create_test_audio_file():
    """Create a test audio file for processing"""
    sample_rate = 16000
    duration = 3  # 3 seconds
    frequency = 440  # A4 note
    
    # Generate a simple tone
    t = np.linspace(0, duration, int(sample_rate * duration))
    audio_data = np.sin(2 * np.pi * frequency * t) * 0.3
    audio_int = (audio_data * 32767).astype(np.int16)
    
    # Create temp WAV file
    temp_file = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
    temp_path = temp_file.name
    temp_file.close()
    
    with wave.open(temp_path, 'w') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_int.tobytes())
    
    return temp_path

def test_audio_tab_initialization():
    """Test if AudioProcessingTab initializes correctly"""
    print("\n" + "="*60)
    print("TEST: AudioProcessingTab Initialization")
    print("="*60)
    
    try:
        from PySide6.QtWidgets import QApplication
        from gui_main import AudioProcessingTab
        
        print("\n[1/3] Creating QApplication...")
        app = QApplication.instance()
        if app is None:
            app = QApplication(sys.argv)
        print("  [OK] QApplication created")
        
        print("\n[2/3] Creating AudioProcessingTab...")
        audio_tab = AudioProcessingTab()
        print("  [OK] AudioProcessingTab created")
        
        print("\n[3/3] Checking attributes...")
        print(f"  - Has whisper_handler: {hasattr(audio_tab, 'whisper_handler')}")
        print(f"  - Has audio_processor: {hasattr(audio_tab, 'audio_processor')}")
        print(f"  - Audio devices: {len(audio_tab.audio_devices) if hasattr(audio_tab, 'audio_devices') else 0}")
        print(f"  - Is recording: {audio_tab.is_recording}")
        
        return audio_tab
        
    except Exception as e:
        print(f"  [ERROR] {e}")
        import traceback
        traceback.print_exc()
        return None

def test_file_processing_simulation(audio_tab):
    """Simulate file processing"""
    print("\n" + "="*60)
    print("TEST: File Processing Simulation")
    print("="*60)
    
    try:
        print("\n[1/4] Creating test audio file...")
        test_file = create_test_audio_file()
        print(f"  [OK] Created: {test_file}")
        print(f"  Size: {Path(test_file).stat().st_size} bytes")
        
        print("\n[2/4] Setting file path...")
        audio_tab.selected_file_path = test_file
        print("  [OK] File path set")
        
        print("\n[3/4] Calling process_audio_file()...")
        audio_tab.process_audio_file()
        print("  [OK] Processing started")
        
        print("\n[4/4] Waiting for processing...")
        # Give it time to process
        from PySide6.QtCore import QEventLoop, QTimer
        loop = QEventLoop()
        QTimer.singleShot(5000, loop.quit)  # Wait 5 seconds
        loop.exec()
        
        print("  [OK] Processing time elapsed")
        
        # Check output
        if hasattr(audio_tab, 'file_output'):
            text = audio_tab.file_output.toPlainText()
            print(f"\n  Transcribed text: '{text}'")
            success = len(text) > 0
        else:
            success = False
        
        # Cleanup
        Path(test_file).unlink()
        
        return success
        
    except Exception as e:
        print(f"  [ERROR] {e}")
        import traceback
        traceback.print_exc()
        return False

def test_recording_initialization(audio_tab):
    """Test if recording can be initialized (not started)"""
    print("\n" + "="*60)
    print("TEST: Recording Initialization")
    print("="*60)
    
    try:
        print("\n[1/2] Attempting to initialize recording components...")
        
        # Manually trigger what start_recording does
        from src.models.whisper_handler import WhisperHandler
        from src.core.audio_processor import AudioProcessor
        
        print("  Creating WhisperHandler...")
        whisper_handler = WhisperHandler(model_size="base")
        
        print("  Loading model...")
        if whisper_handler.load_model():
            print("  [OK] Model loaded")
        else:
            print("  [FAIL] Model not loaded")
            return False
        
        print("\n[2/2] Creating AudioProcessor...")
        audio_processor = AudioProcessor(whisper_handler=whisper_handler)
        audio_processor.initialize_audio_system()
        print("  [OK] AudioProcessor initialized")
        
        # Check if we can get devices
        devices = audio_processor.get_audio_devices()
        print(f"  Found {len(devices)} devices")
        
        return True
        
    except Exception as e:
        print(f"  [ERROR] {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run GUI integration tests"""
    print("\n" + "="*60)
    print("GUI AUDIO FEATURES LIVE TEST")
    print("="*60)
    
    results = {}
    
    # Test 1: Tab initialization
    print("\n>>> Test 1: Tab Initialization")
    audio_tab = test_audio_tab_initialization()
    results['Tab Init'] = audio_tab is not None
    
    if audio_tab:
        # Test 2: Recording initialization
        print("\n>>> Test 2: Recording Setup")
        results['Recording Init'] = test_recording_initialization(audio_tab)
        
        # Test 3: File processing
        print("\n>>> Test 3: File Processing")
        results['File Processing'] = test_file_processing_simulation(audio_tab)
    
    # Summary
    print("\n" + "="*60)
    print("TEST RESULTS")
    print("="*60)
    
    for test_name, result in results.items():
        status = "[PASS]" if result else "[FAIL]"
        print(f"  {status} {test_name}")
    
    if all(results.values()):
        print("\n[SUCCESS] All GUI features working!")
        print("\nYou can now:")
        print("  1. Launch the app: python launch_app.py")
        print("  2. Go to Audio Processing tab")
        print("  3. Click 'Start Recording' for real-time")
        print("  4. Or select an audio file and click 'Process File'")
    else:
        print("\n[FAILURE] Some tests failed")
        print("Check the errors above for details")
    
    return 0 if all(results.values()) else 1

if __name__ == "__main__":
    sys.exit(main())
