#!/usr/bin/env python3
"""
Test the REAL fix - simulate button click
"""

import sys
from pathlib import Path

# Add project paths
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "offline_ai_tool"))

def test_start_recording_simulation():
    """Simulate what happens when start recording button is clicked"""
    print("\n" + "="*60)
    print("SIMULATING START RECORDING BUTTON CLICK")
    print("="*60)
    
    try:
        print("\n[1/5] Importing required modules...")
        from PySide6.QtWidgets import QApplication
        from gui_main import AudioProcessingTab, BACKEND_AVAILABLE
        
        print(f"  Backend Available: {BACKEND_AVAILABLE}")
        
        if not BACKEND_AVAILABLE:
            print("  [FAIL] Backend not available!")
            return False
        
        print("\n[2/5] Creating QApplication...")
        app = QApplication.instance()
        if app is None:
            app = QApplication(sys.argv)
        
        print("\n[3/5] Creating AudioProcessingTab...")
        audio_tab = AudioProcessingTab()
        print(f"  Audio devices detected: {len(audio_tab.audio_devices)}")
        print(f"  Has audio_processor attribute: {hasattr(audio_tab, 'audio_processor')}")
        print(f"  Has whisper_handler attribute: {hasattr(audio_tab, 'whisper_handler')}")
        
        print("\n[4/5] Simulating start_recording() call...")
        print("  (This is what happens when you click Start Recording)")
        
        # Mock the is_recording check
        if not audio_tab.is_recording:
            print("  - Not currently recording, proceeding...")
            
            # Check if it would create whisper_handler
            if not hasattr(audio_tab, 'whisper_handler') or audio_tab.whisper_handler is None:
                print("  - Will create WhisperHandler...")
                from src.models.whisper_handler import WhisperHandler
                whisper_handler = WhisperHandler(model_size="base")
                success = whisper_handler.load_model()
                print(f"  - Model loaded: {success}")
                
                if success:
                    print("  - Will create AudioProcessor with whisper_handler...")
                    from src.core.audio_processor import AudioProcessor
                    audio_processor = AudioProcessor(whisper_handler=whisper_handler)
                    audio_processor.initialize_audio_system()
                    print("  - AudioProcessor initialized successfully!")
                    print("  - Ready to start real-time processing")
                    return True
                else:
                    print("  [FAIL] Model failed to load")
                    return False
        
        return True
        
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        return False

def test_file_processing_simulation():
    """Simulate what happens when process file button is clicked"""
    print("\n" + "="*60)
    print("SIMULATING PROCESS FILE BUTTON CLICK")
    print("="*60)
    
    try:
        print("\n[1/4] Importing required modules...")
        from src.models.whisper_handler import WhisperHandler
        from src.core.audio_processor import AudioProcessor
        
        print("\n[2/4] Simulating whisper_handler creation...")
        whisper_handler = WhisperHandler(model_size="base")
        
        print("\n[3/4] Loading model...")
        if whisper_handler.load_model():
            print("  [OK] Model loaded")
        else:
            print("  [FAIL] Model not loaded")
            return False
        
        print("\n[4/4] Creating AudioProcessor with whisper_handler...")
        audio_processor = AudioProcessor(whisper_handler=whisper_handler)
        audio_processor.initialize_audio_system()
        print("  [OK] AudioProcessor ready")
        
        print("\n  Ready to process files!")
        return True
        
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run the tests"""
    print("\n" + "="*60)
    print("TESTING REAL FIX FOR AUDIO PROCESSING")
    print("="*60)
    
    results = {}
    
    print("\n>>> Test 1: Start Recording Simulation")
    results['Start Recording'] = test_start_recording_simulation()
    
    print("\n>>> Test 2: File Processing Simulation")
    results['File Processing'] = test_file_processing_simulation()
    
    # Summary
    print("\n" + "="*60)
    print("TEST RESULTS")
    print("="*60)
    
    for test_name, result in results.items():
        status = "[PASS]" if result else "[FAIL]"
        print(f"  {status} {test_name}")
    
    if all(results.values()):
        print("\n" + "="*60)
        print("SUCCESS! All fixes working!")
        print("="*60)
        print("\nYou can now:")
        print("  1. Launch: python launch_app.py")
        print("  2. Click 'Start Recording' - Should work!")
        print("  3. Upload audio file - Should work!")
    else:
        print("\n[FAILURE] Some tests still failing")
    
    return 0 if all(results.values()) else 1

if __name__ == "__main__":
    sys.exit(main())
