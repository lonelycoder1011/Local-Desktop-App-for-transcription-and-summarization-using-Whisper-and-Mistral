#!/usr/bin/env python3
"""
Full Application Test - Comprehensive Component Testing

This script tests all major components of the Offline AI Tool to ensure
everything works together properly.
"""

import sys
import os
from pathlib import Path

# Add the offline_ai_tool directory to Python path
project_root = Path(__file__).parent
offline_ai_tool_dir = project_root / "offline_ai_tool"
sys.path.insert(0, str(offline_ai_tool_dir))

def test_component_imports():
    """Test that all major components can be imported successfully."""
    try:
        print("🧪 Testing Component Imports...")
    except UnicodeEncodeError:
        print("Testing Component Imports...")
    
    results = {}
    
    # Test Settings
    try:
        from config.settings import Settings
        settings = Settings()
        results["Settings"] = "[OK]"
        print(f"  Settings: [OK]")
    except Exception as e:
        results["Settings"] = f"[ERROR] {e}"
        print(f"  Settings: [ERROR] {e}")
    
    # Test AudioProcessor
    try:
        from src.core.audio_processor import AudioProcessor
        results["AudioProcessor"] = "[OK]"
        print(f"  AudioProcessor: [OK]")
    except Exception as e:
        results["AudioProcessor"] = f"[ERROR] {e}"
        print(f"  AudioProcessor: [ERROR] {e}")
    
    # Test DocumentProcessor
    try:
        from src.core.document_processor import DocumentProcessor
        results["DocumentProcessor"] = "[OK]"
        print(f"  DocumentProcessor: [OK]")
    except Exception as e:
        results["DocumentProcessor"] = f"[ERROR] {e}"
        print(f"  DocumentProcessor: [ERROR] {e}")
    
    # Test TextProcessor
    try:
        from src.core.text_processor import TextProcessor
        results["TextProcessor"] = "[OK]"
        print(f"  TextProcessor: [OK]")
    except Exception as e:
        results["TextProcessor"] = f"[ERROR] {e}"
        print(f"  TextProcessor: [ERROR] {e}")
    
    # Test VectorStore
    try:
        from src.core.vector_store import VectorStore
        results["VectorStore"] = "[OK]"
        print(f"  VectorStore: [OK]")
    except Exception as e:
        results["VectorStore"] = f"[ERROR] {e}"
        print(f"  VectorStore: [ERROR] {e}")
    
    # Test EmbeddingHandler
    try:
        from src.models.embedding_handler import EmbeddingHandler
        results["EmbeddingHandler"] = "[OK]"
        print(f"  EmbeddingHandler: [OK]")
    except Exception as e:
        results["EmbeddingHandler"] = f"[ERROR] {e}"
        print(f"  EmbeddingHandler: [ERROR] {e}")
    
    # Test WhisperHandler
    try:
        from src.models.whisper_handler import WhisperHandler
        results["WhisperHandler"] = "[OK]"
        print(f"  WhisperHandler: [OK]")
    except Exception as e:
        results["WhisperHandler"] = f"[ERROR] {e}"
        print(f"  WhisperHandler: [ERROR] {e}")
    
    # Test LLMHandler
    try:
        from src.models.llm_handler import LLMHandler
        results["LLMHandler"] = "[OK]"
        print(f"  LLMHandler: [OK]")
    except Exception as e:
        results["LLMHandler"] = f"[ERROR] {e}"
        print(f"  LLMHandler: [ERROR] {e}")
    
    # Test SearchQuerySystem
    try:
        from src.core.search_query_system import SearchQuerySystem
        results["SearchQuerySystem"] = "[OK]"
        print(f"  SearchQuerySystem: [OK]")
    except Exception as e:
        results["SearchQuerySystem"] = f"[ERROR] {e}"
        print(f"  SearchQuerySystem: [ERROR] {e}")
    
    # Test ContentSummarization
    try:
        from src.core.content_summarization import ContentSummarizer
        results["ContentSummarizer"] = "[OK]"
        print(f"  ContentSummarizer: [OK]")
    except Exception as e:
        results["ContentSummarizer"] = f"[ERROR] {e}"
        print(f"  ContentSummarizer: [ERROR] {e}")
    
    # Test GUI Components
    try:
        from src.gui.main_window import MainWindow
        results["MainWindow"] = "[OK]"
        print(f"  MainWindow: [OK]")
    except Exception as e:
        results["MainWindow"] = f"[ERROR] {e}"
        print(f"  MainWindow: [ERROR] {e}")
    
    try:
        from src.gui.audio_tab import AudioTab
        results["AudioTab"] = "[OK]"
        print(f"  AudioTab: [OK]")
    except Exception as e:
        results["AudioTab"] = f"[ERROR] {e}"
        print(f"  AudioTab: [ERROR] {e}")
    
    return results

def test_basic_functionality():
    """Test basic functionality of core components."""
    try:
        print("\n🔧 Testing Basic Functionality...")
    except UnicodeEncodeError:
        print("\nTesting Basic Functionality...")
    
    try:
        # Test Settings
        from config.settings import Settings
        settings = Settings()
        print(f"  Settings loaded: [OK]")
        
        # Test TextProcessor
        from src.core.text_processor import TextProcessor
        text_processor = TextProcessor(settings)
        test_text = "This is a test document for processing."
        result = text_processor.analyze_text(test_text)
        print(f"  TextProcessor analysis: [OK] (found {result.statistics.word_count} words)")
        
        # Test DocumentProcessor capabilities
        from src.core.document_processor import DocumentProcessor
        doc_processor = DocumentProcessor(settings)
        capabilities = doc_processor.get_capabilities()
        print(f"  DocumentProcessor capabilities: [OK] ({sum(capabilities.values())}/{len(capabilities)} available)")
        
        return True
        
    except Exception as e:
        print(f"  Basic functionality test failed: [ERROR] {e}")
        return False

def test_gui_creation():
    """Test GUI component creation without showing the window."""
    try:
        print("\n🖥️ Testing GUI Creation...")
    except UnicodeEncodeError:
        print("\nTesting GUI Creation...")
    
    try:
        from config.settings import Settings
        from src.gui.main_window import MainWindow
        
        settings = Settings()
        main_window = MainWindow(settings)
        
        print(f"  MainWindow created: [OK]")
        return True
        
    except Exception as e:
        print(f"  GUI creation failed: [ERROR] {e}")
        return False

def generate_report(import_results, functionality_test, gui_test):
    """Generate a comprehensive test report."""
    print("\n" + "="*60)
    try:
        print("📋 COMPREHENSIVE TEST REPORT")
    except UnicodeEncodeError:
        print("COMPREHENSIVE TEST REPORT")
    print("="*60)
    
    # Component Import Results
    try:
        print("\n🧪 COMPONENT IMPORT RESULTS:")
    except UnicodeEncodeError:
        print("\nCOMPONENT IMPORT RESULTS:")
    passed_imports = sum(1 for result in import_results.values() if "[OK]" in result)
    total_imports = len(import_results)
    
    for component, result in import_results.items():
        print(f"  {component:<20}: {result}")
    
    print(f"\n  Import Success Rate: {passed_imports}/{total_imports} ({passed_imports/total_imports*100:.1f}%)")
    
    # Overall Status
    try:
        print(f"\nFUNCTIONALITY TEST: {'[PASSED]' if functionality_test else '[FAILED]'}")
        print(f"GUI CREATION TEST: {'[PASSED]' if gui_test else '[FAILED]'}")
    except UnicodeEncodeError:
        print(f"\nFUNCTIONALITY TEST: {'[PASSED]' if functionality_test else '[FAILED]'}")
        print(f"GUI CREATION TEST: {'[PASSED]' if gui_test else '[FAILED]'}")
    
    # Overall Assessment
    overall_success = passed_imports >= total_imports * 0.8 and functionality_test
    
    try:
        print(f"\nOVERALL STATUS: {'[READY FOR USE]' if overall_success else '[NEEDS ATTENTION]'}")
    except UnicodeEncodeError:
        print(f"\nOVERALL STATUS: {'[READY FOR USE]' if overall_success else '[NEEDS ATTENTION]'}")
    
    if overall_success:
        try:
            print("\nThe application is ready to run! You can now use:")
        except UnicodeEncodeError:
            print("\nThe application is ready to run! You can now use:")
        print("   python run_app.py")
        print("   or")
        print("   python offline_ai_tool/src/main.py")
    else:
        try:
            print("\nSome components need attention before the application is fully functional.")
        except UnicodeEncodeError:
            print("\nSome components need attention before the application is fully functional.")
        print("   Check the error messages above for specific issues.")
    
    print("\n" + "="*60)

def main():
    """Main test function."""
    try:
        print("🎤 Offline AI Tool - Comprehensive Component Test")
    except UnicodeEncodeError:
        print("Offline AI Tool - Comprehensive Component Test")
    print("=" * 60)
    
    # Test component imports
    import_results = test_component_imports()
    
    # Test basic functionality
    functionality_test = test_basic_functionality()
    
    # Test GUI creation
    gui_test = test_gui_creation()
    
    # Generate report
    generate_report(import_results, functionality_test, gui_test)

if __name__ == "__main__":
    main()
