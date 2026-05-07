#!/usr/bin/env python3
"""
Backend Integration Checker
Verifies that all backend components are available and properly integrated
"""

import sys
from pathlib import Path

# Add project paths
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "offline_ai_tool"))

def check_backend_modules():
    """Check if backend modules are available"""
    print("\n" + "="*60)
    print("CHECKING BACKEND MODULES")
    print("="*60)
    
    modules_status = {}
    
    # Check config modules
    print("\n1. Configuration Modules:")
    try:
        from config.settings import Settings
        print("  [OK] config.settings.Settings")
        modules_status['Settings'] = True
    except Exception as e:
        print(f"  [FAIL] config.settings.Settings: {e}")
        modules_status['Settings'] = False
    
    # Check core modules
    print("\n2. Core Processing Modules:")
    try:
        from src.core.audio_processor import AudioProcessor
        print("  [OK] src.core.audio_processor.AudioProcessor")
        modules_status['AudioProcessor'] = True
    except Exception as e:
        print(f"  [FAIL] src.core.audio_processor.AudioProcessor: {e}")
        modules_status['AudioProcessor'] = False
    
    try:
        from src.core.document_processor import DocumentProcessor
        print("  [OK] src.core.document_processor.DocumentProcessor")
        modules_status['DocumentProcessor'] = True
    except Exception as e:
        print(f"  [FAIL] src.core.document_processor.DocumentProcessor: {e}")
        modules_status['DocumentProcessor'] = False
    
    try:
        from src.core.text_processor import TextProcessor
        print("  [OK] src.core.text_processor.TextProcessor")
        modules_status['TextProcessor'] = True
    except Exception as e:
        print(f"  [FAIL] src.core.text_processor.TextProcessor: {e}")
        modules_status['TextProcessor'] = False
    
    # Check model handlers
    print("\n3. Model Handlers:")
    try:
        from src.models.whisper_handler import WhisperHandler
        print("  [OK] src.models.whisper_handler.WhisperHandler")
        modules_status['WhisperHandler'] = True
    except Exception as e:
        print(f"  [FAIL] src.models.whisper_handler.WhisperHandler: {e}")
        modules_status['WhisperHandler'] = False
    
    # Check GUI
    print("\n4. GUI Module:")
    try:
        from gui_main import MainWindow, OfflineAIApplication
        print("  [OK] gui_main.MainWindow")
        print("  [OK] gui_main.OfflineAIApplication")
        modules_status['GUI'] = True
    except Exception as e:
        print(f"  [FAIL] gui_main: {e}")
        modules_status['GUI'] = False
    
    return modules_status

def check_audio_processor_methods():
    """Check if AudioProcessor has all required methods"""
    print("\n" + "="*60)
    print("CHECKING AUDIOPROCESSOR METHODS")
    print("="*60)
    
    try:
        from src.core.audio_processor import AudioProcessor
        
        required_methods = [
            'initialize_audio_system',
            'get_audio_devices',
            'set_input_device',
            'start_real_time_processing',
            'stop_real_time_processing',
            'process_audio_file'
        ]
        
        missing_methods = []
        for method in required_methods:
            if hasattr(AudioProcessor, method):
                print(f"  [OK] {method}")
            else:
                print(f"  [MISSING] {method}")
                missing_methods.append(method)
        
        return len(missing_methods) == 0, missing_methods
        
    except Exception as e:
        print(f"  [ERROR] Could not check AudioProcessor: {e}")
        return False, []

def check_whisper_handler_methods():
    """Check if WhisperHandler has all required methods"""
    print("\n" + "="*60)
    print("CHECKING WHISPERHANDLER METHODS")
    print("="*60)
    
    try:
        from src.models.whisper_handler import WhisperHandler
        
        required_methods = [
            'load_model',
            'transcribe',
            'transcribe_audio',
            'get_available_models'
        ]
        
        missing_methods = []
        for method in required_methods:
            if hasattr(WhisperHandler, method):
                print(f"  [OK] {method}")
            else:
                print(f"  [MISSING] {method}")
                missing_methods.append(method)
        
        return len(missing_methods) == 0, missing_methods
        
    except Exception as e:
        print(f"  [ERROR] Could not check WhisperHandler: {e}")
        return False, []

def check_document_processor_methods():
    """Check if DocumentProcessor has all required methods"""
    print("\n" + "="*60)
    print("CHECKING DOCUMENTPROCESSOR METHODS")
    print("="*60)
    
    try:
        from src.core.document_processor import DocumentProcessor
        
        required_methods = [
            'process_pdf',
            'process_docx',
            'process_image_ocr',
            'extract_text',
            'batch_process'
        ]
        
        missing_methods = []
        for method in required_methods:
            if hasattr(DocumentProcessor, method):
                print(f"  [OK] {method}")
            else:
                print(f"  [MISSING] {method}")
                missing_methods.append(method)
        
        return len(missing_methods) == 0, missing_methods
        
    except Exception as e:
        print(f"  [ERROR] Could not check DocumentProcessor: {e}")
        return False, []

def main():
    """Run all checks"""
    print("\n" + "="*60)
    print("OFFLINE AI TOOL - BACKEND INTEGRATION CHECK")
    print("="*60)
    
    # Check modules
    modules_status = check_backend_modules()
    
    # Check methods
    audio_ok, audio_missing = check_audio_processor_methods()
    whisper_ok, whisper_missing = check_whisper_handler_methods()
    doc_ok, doc_missing = check_document_processor_methods()
    
    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    
    all_modules_ok = all(modules_status.values())
    all_methods_ok = audio_ok and whisper_ok and doc_ok
    
    if all_modules_ok:
        print("\n[OK] All required modules are available")
    else:
        print("\n[FAIL] Some modules are missing:")
        for module, status in modules_status.items():
            if not status:
                print(f"  - {module}")
    
    if all_methods_ok:
        print("[OK] All required methods are present")
    else:
        print("\n[FAIL] Some methods are missing:")
        if audio_missing:
            print(f"  - AudioProcessor: {', '.join(audio_missing)}")
        if whisper_missing:
            print(f"  - WhisperHandler: {', '.join(whisper_missing)}")
        if doc_missing:
            print(f"  - DocumentProcessor: {', '.join(doc_missing)}")
    
    if all_modules_ok and all_methods_ok:
        print("\n" + "="*60)
        print("RESULT: BACKEND IS FULLY INTEGRATED!")
        print("="*60)
        print("\nYou can now run the application using:")
        print("  python launch_app.py")
        return 0
    else:
        print("\n" + "="*60)
        print("RESULT: BACKEND NEEDS FIXES")
        print("="*60)
        print("\nSome components are missing or incomplete.")
        print("Please review the errors above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
