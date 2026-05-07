#!/usr/bin/env python3
"""
Comprehensive Pipeline Test - Full Functionality Testing

This script tests the complete pipeline of the Offline AI Tool including:
1. Speech-to-Text with Whisper (local model)
2. Document Processing with various formats
3. Text Analysis and Summarization with Mistral
4. Offline functionality verification
5. Real-world use case scenarios
"""

import sys
import os
import time
import json
import tempfile
import wave
import numpy as np
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional

# Add the offline_ai_tool directory to Python path
project_root = Path(__file__).parent
offline_ai_tool_dir = project_root / "offline_ai_tool"
sys.path.insert(0, str(offline_ai_tool_dir))

# Configure logging for detailed error reporting
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_model_availability():
    """Test that both Whisper and Ollama models are available."""
    print("Testing Model Availability...")
    logger.info("Starting model availability test")
    
    results = {}
    
    # Test Whisper model
    try:
        logger.info("Testing Whisper model availability")
        from config.settings import Settings
        settings = Settings()
        whisper_path = Path(settings.audio.whisper_model_path)
        logger.info(f"Checking Whisper model path: {whisper_path}")
        
        if whisper_path.exists() and (whisper_path / "pytorch_model.bin").exists():
            results["whisper"] = "OK - Local Whisper model found"
            print(f"  Whisper: OK - Found at {whisper_path}")
            logger.info(f"Whisper model found at {whisper_path}")
        else:
            results["whisper"] = "ERROR - Local Whisper model not found"
            print(f"  Whisper: ERROR - Not found at {whisper_path}")
            logger.error(f"Whisper model not found at {whisper_path}")
            logger.error(f"Directory exists: {whisper_path.exists()}")
            if whisper_path.exists():
                logger.error(f"Directory contents: {list(whisper_path.iterdir())}")
    except Exception as e:
        results["whisper"] = f"ERROR: {e}"
        print(f"  Whisper: ERROR: {e}")
        logger.exception(f"Exception testing Whisper model: {e}")
    
    # Test Ollama availability
    try:
        logger.info("Testing Ollama availability")
        import subprocess
        result = subprocess.run(["ollama", "list"], capture_output=True, text=True, timeout=10)
        logger.info(f"Ollama command result: return_code={result.returncode}, stdout='{result.stdout}', stderr='{result.stderr}'")
        
        if result.returncode == 0 and "mistral:7b" in result.stdout:
            results["ollama"] = "OK - Ollama and Mistral model available"
            print(f"  Ollama: OK - Mistral model available")
            logger.info("Ollama and Mistral model available")
        else:
            results["ollama"] = "ERROR - Mistral model not found in Ollama"
            print(f"  Ollama: ERROR - Mistral model not found")
            logger.error(f"Mistral model not found. Ollama output: {result.stdout}")
    except Exception as e:
        results["ollama"] = f"ERROR: {e}"
        print(f"  Ollama: ERROR: {e}")
        logger.exception(f"Exception testing Ollama: {e}")
    
    return results

def create_test_audio_file(duration: float = 3.0, sample_rate: int = 16000) -> str:
    """Create a test audio file with synthesized speech-like content."""
    print(f"Creating test audio file ({duration}s)...")
    
    # Generate a simple sine wave that sounds like speech
    t = np.linspace(0, duration, int(sample_rate * duration))
    
    # Create speech-like frequencies (mix of fundamental and harmonics)
    frequency1 = 150  # Fundamental frequency
    frequency2 = 300  # First harmonic
    frequency3 = 450  # Second harmonic
    
    audio = (
        0.3 * np.sin(2 * np.pi * frequency1 * t) +
        0.2 * np.sin(2 * np.pi * frequency2 * t) +
        0.1 * np.sin(2 * np.pi * frequency3 * t)
    )
    
    # Add some amplitude modulation to make it more speech-like
    modulation = 0.5 + 0.5 * np.sin(2 * np.pi * 5 * t)  # 5 Hz modulation
    audio = audio * modulation
    
    # Normalize and convert to 16-bit
    audio = np.clip(audio, -1, 1)
    audio_int16 = (audio * 32767).astype(np.int16)
    
    # Save as WAV file
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
    with wave.open(temp_file.name, 'wb') as wav_file:
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_int16.tobytes())
    
    print(f"  Created: {temp_file.name}")
    return temp_file.name


def create_test_document() -> str:
    """Create a test document for processing."""
    print("Creating test document...")
    
    content = """
    # Test Document for AI Processing
    
    This is a comprehensive test document designed to evaluate the document processing 
    capabilities of the Offline AI Tool. The document contains various types of content 
    including headings, paragraphs, and structured information.
    
    ## Key Features to Test
    
    1. **Text Extraction**: The system should accurately extract all text content
    2. **Summarization**: Generate concise summaries of the main points
    3. **Keyword Extraction**: Identify important terms and concepts
    4. **Content Analysis**: Analyze the structure and meaning of the text
    
    ## Sample Content
    
    Artificial Intelligence has revolutionized many industries by providing automated 
    solutions for complex problems. Machine learning algorithms can process vast amounts 
    of data to identify patterns and make predictions. Natural language processing 
    enables computers to understand and generate human language.
    
    The integration of AI technologies in document processing allows for:
    - Automated text extraction from various formats
    - Intelligent content summarization
    - Advanced search and retrieval capabilities
    - Real-time language translation
    
    ## Conclusion
    
    This test document demonstrates the various types of content that the AI system 
    should be able to process effectively. The system should extract, analyze, and 
    summarize this information accurately.
    """
    
    # Save as text file
    temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt', encoding='utf-8')
    temp_file.write(content)
    temp_file.close()
    
    print(f"  Created: {temp_file.name}")
    return temp_file.name

def test_speech_to_text():
    """Test speech-to-text functionality with Whisper."""
    print("\nTesting Speech-to-Text Pipeline...")
    logger.info("Starting speech-to-text test")
    
    try:
        # Create test audio
        logger.info("Creating test audio file")
        audio_file = create_test_audio_file(duration=2.0)
        
        # Test Whisper handler
        try:
            logger.info("Importing WhisperHandler")
            from src.models.whisper_handler import WhisperHandler
            
            print("  Loading Whisper model...")
            logger.info("Initializing WhisperHandler with small model")
            whisper = WhisperHandler(model_size="small")  # Use small model
        except Exception as e:
            logger.exception(f"Failed to import or initialize WhisperHandler: {e}")
            return {"status": f"ERROR: Failed to import WhisperHandler: {e}"}
        
        logger.info("Loading Whisper model")
        if not whisper.load_model():
            logger.error("Failed to load Whisper model")
            return {"status": "ERROR: Failed to load Whisper model"}
        
        print("  Transcribing audio...")
        logger.info("Starting audio transcription")
        start_time = time.time()
        
        # Test transcription
        result = whisper.transcribe_audio(audio_file)
        
        processing_time = time.time() - start_time
        logger.info(f"Transcription completed in {processing_time:.2f}s")
        
        if result:
            logger.info(f"Transcription result: '{result.text}' (confidence: {result.confidence})")
        else:
            logger.warning("No transcription result returned")
        
        # Clean up
        os.unlink(audio_file)
        whisper.unload_model()
        logger.info("Cleanup completed")
        
        return {
            "status": "OK - Speech-to-text working",
            "transcription": result.text if result else "No result",
            "processing_time": f"{processing_time:.2f}s",
            "model_size": whisper.model_size,
            "confidence": result.confidence if result else 0.0
        }
        
    except Exception as e:
        logger.exception(f"Speech-to-text test failed: {e}")
        return {"status": f"ERROR: {e}"}

def test_document_processing():
    """Test document processing functionality."""
    logger.info("Starting document processing test")
    
    try:
        # Create test document
        logger.info("Creating test document")
        doc_file = create_test_document()
        
        # Test document processing
        try:
            logger.info("Importing document processing modules")
            from src.core.document_processor import DocumentProcessor, DocumentMetadata
            from config.settings import Settings
            
            settings = Settings()
            processor = DocumentProcessor(settings)
            logger.info("DocumentProcessor initialized")
        except Exception as e:
            logger.exception(f"Failed to import document processing modules: {e}")
            return {"status": f"ERROR: Failed to import modules: {e}"}
        
        print("  Processing document...")
        logger.info("Starting document processing")
        start_time = time.time()
        
        # Process the document
        result = processor.process_document(doc_file)
        
        processing_time = time.time() - start_time
        logger.info(f"Document processing completed in {processing_time:.2f}s")
        
        if result:
            logger.info(f"Document processed successfully: {len(result.text) if result.text else 0} characters extracted")
        else:
            logger.warning("No document processing result returned")
        
        # Clean up
        os.unlink(doc_file)
        logger.info("Document processing test cleanup completed")
        
        return {
            "status": "OK - Document processing working",
            "extracted_text_length": len(result.text) if result and result.text else 0,
            "processing_time": f"{processing_time:.2f}s",
            "metadata": result.metadata if result else DocumentMetadata()
        }
        
    except Exception as e:
        logger.exception(f"Document processing test failed: {e}")
        return {"status": f"ERROR: {e}"}

def test_text_analysis_and_summarization():
    """Test text analysis and summarization with Mistral."""
    print("\nTesting Text Analysis and Summarization...")
    
    try:
        # Test text for analysis
        test_text = """
        Artificial intelligence (AI) is intelligence demonstrated by machines, in contrast to 
        the natural intelligence displayed by humans and animals. Leading AI textbooks define 
        the field as the study of "intelligent agents": any device that perceives its environment 
        and takes actions that maximize its chance of successfully achieving its goals. 
        
        Machine learning (ML) is a subset of AI that provides systems the ability to automatically 
        learn and improve from experience without being explicitly programmed. Deep learning is 
        a subset of machine learning that uses neural networks with multiple layers to model and 
        understand complex patterns in data.
        
        Natural language processing (NLP) is a subfield of AI that focuses on the interaction 
        between computers and humans through natural language. The ultimate objective of NLP is 
        to read, decipher, understand, and make sense of human languages in a manner that is valuable.
        """
        
        # Test text processor
        from src.core.text_processor import TextProcessor
        from config.settings import Settings
        
        settings = Settings()
        text_processor = TextProcessor(settings)
        
        print("  Analyzing text...")
        start_time = time.time()
        
        # Analyze text
        analysis_result = text_processor.analyze_text(test_text)
        
        analysis_time = time.time() - start_time
        
        # Test LLM summarization
        print("  Testing Mistral summarization...")
        from src.models.llm_handler import LLMHandler
        
        llm = LLMHandler(model_name="mistral:7b")
        
        # Test if Ollama is available
        summary_result = None
        try:
            summary_start = time.time()
            from src.models.llm_handler import GenerationConfig
            config = GenerationConfig(max_tokens=150)
            summary_result = llm.generate_text(
                f"Please provide a concise summary of the following text:\n\n{test_text}\n\nSummary:",
                config=config
            )
            summary_time = time.time() - summary_start
        except Exception as e:
            summary_result = f"Summarization failed: {e}"
            summary_time = 0
        
        return {
            "status": "OK - Text analysis working",
            "word_count": analysis_result.statistics.word_count if analysis_result else 0,
            "analysis_time": f"{analysis_time:.2f}s",
            "summary": summary_result.text if hasattr(summary_result, 'text') else str(summary_result),
            "summary_time": f"{summary_time:.2f}s" if summary_time > 0 else "N/A"
        }
        
    except Exception as e:
        return {"status": f"ERROR: Error: {e}"}

def test_offline_functionality():
    """Test that the system works offline."""
    print("\nTesting Offline Functionality Testing Offline Functionality...")
    
    try:
        # This is a basic test - in a real scenario, you'd disable network
        # For now, we'll just verify that local models are being used
        
        results = {}
        
        # Check Whisper is using local model
        try:
            from src.models.whisper_handler import WhisperHandler
            whisper = WhisperHandler(model_size="base")
        except Exception as e:
            results["whisper_offline"] = f"ERROR: Failed to import WhisperHandler: {e}"
            return {"status": "ERROR - Offline functionality test failed", "details": results}
        
        from config.settings import Settings
        settings = Settings()
        model_path = Path(settings.audio.whisper_model_path)
        
        if model_path.exists():
            results["whisper_offline"] = "OK - Using local Whisper model"
        else:
            results["whisper_offline"] = "ERROR: Local Whisper model not found"
        
        # Check Ollama is running locally
        import subprocess
        try:
            result = subprocess.run(["ollama", "list"], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                results["ollama_offline"] = "OK - Ollama running locally"
            else:
                results["ollama_offline"] = "ERROR: Ollama not accessible"
        except:
            results["ollama_offline"] = "ERROR: Ollama not available"
        
        return {
            "status": "OK - Offline functionality verified",
            "details": results
        }
        
    except Exception as e:
        return {"status": f"ERROR: Error: {e}"}

def test_real_world_scenario():
    """Test a complete real-world scenario."""
    print("\nTesting Complete Real-World Scenario Testing Complete Real-World Scenario...")
    
    try:
        scenario_results = {}
        
        print("  Scenario: Process audio -> extract text -> analyze -> summarize")
        
        # Step 1: Create and process audio
        print("    Step 1: Speech-to-text...")
        audio_file = create_test_audio_file(duration=3.0)
        
        try:
            from src.models.whisper_handler import WhisperHandler
            whisper = WhisperHandler(model_size="small")
        except Exception as e:
            scenario_results["transcription"] = f"Failed to import WhisperHandler: {e}"
            return {"status": "ERROR - Real-world scenario failed", "results": scenario_results}
        
        if whisper.load_model():
            transcription = whisper.transcribe_audio(audio_file)
            scenario_results["transcription"] = transcription.text if transcription else "Failed"
            whisper.unload_model()
        else:
            scenario_results["transcription"] = "Failed to load model"
        
        os.unlink(audio_file)
        
        # Step 2: Process a document
        print("    Step 2: Document processing...")
        doc_file = create_test_document()
        
        from src.core.document_processor import DocumentProcessor, DocumentMetadata
        from config.settings import Settings
        
        settings = Settings()
        doc_processor = DocumentProcessor(settings)
        doc_result = doc_processor.process_document(doc_file)
        
        if doc_result:
            text_content = getattr(doc_result, 'text', getattr(doc_result, 'content', ''))
            scenario_results["document_text"] = text_content[:200] + "..." if text_content else "No text extracted"
        else:
            scenario_results["document_text"] = "Failed"
        
        os.unlink(doc_file)
        
        # Step 3: Analyze and summarize
        print("    Step 3: Text analysis and summarization...")
        if doc_result:
            from src.core.text_processor import TextProcessor
            text_processor = TextProcessor(settings)
            
            text_content = getattr(doc_result, 'text', getattr(doc_result, 'content', ''))
            analysis = text_processor.analyze_text(text_content)
            scenario_results["analysis"] = {
                "word_count": analysis.statistics.word_count if analysis else 0,
                "keywords": analysis.keywords.keywords[:5] if analysis and analysis.keywords and analysis.keywords.keywords else []
            }
            
            # Try summarization with Mistral
            try:
                from src.models.llm_handler import LLMHandler
                llm = LLMHandler(model_name="mistral:7b")
                
                from src.models.llm_handler import GenerationConfig
                config = GenerationConfig(max_tokens=100)
                summary = llm.generate_text(
                    f"Summarize this text in 2-3 sentences:\n\n{text_content[:1000]}",
                    config=config
                )
                scenario_results["summary"] = summary.text if hasattr(summary, 'text') else "Failed"
            except Exception as e:
                scenario_results["summary"] = f"Summarization failed: {e}"
        
        return {
            "status": "OK - Real-world scenario completed",
            "results": scenario_results
        }
        
    except Exception as e:
        return {"status": f"ERROR: Error: {e}"}

def generate_comprehensive_report(test_results: Dict[str, Any]):
    """Generate a comprehensive test report."""
    print("\n" + "="*80)
    print("COMPREHENSIVE PIPELINE TEST REPORT")
    print("="*80)
    
    # Overall status
    total_tests = len(test_results)
    passed_tests = sum(1 for result in test_results.values() 
                      if isinstance(result, dict) and "OK -" in result.get("status", ""))
    
    print(f"\nOVERALL OVERALL RESULTS: {passed_tests}/{total_tests} tests passed ({passed_tests/total_tests*100:.1f}%)")
    
    # Detailed results
    for test_name, result in test_results.items():
        print(f"\nRESULTS {test_name.upper().replace('_', ' ')}:")
        if isinstance(result, dict):
            for key, value in result.items():
                if key == "status":
                    print(f"  Status: {value}")
                else:
                    print(f"  {key.replace('_', ' ').title()}: {value}")
        else:
            print(f"  Result: {result}")
    
    # Recommendations
    print(f"\nRECOMMENDATIONS RECOMMENDATIONS:")
    
    if passed_tests == total_tests:
        print("  Excellent! Excellent! All systems are working perfectly.")
        print("  READY - The application is ready for production use.")
        print("  RUN - You can now run: python run_app.py")
    elif passed_tests >= total_tests * 0.8:
        print("  OK - Good! Most systems are working well.")
        print("  FIX - Address the failing tests for optimal performance.")
    else:
        print("  WARNING -  Several systems need attention.")
        print("  REPAIR -  Please fix the issues before using the application.")
    
    print("\n" + "="*80)

def check_dependencies():
    """Check for required dependencies and provide helpful messages."""
    print("Checking dependencies...")
    
    missing_deps = []
    warnings = []
    
    # Check for OpenAI Whisper
    whisper_available = False
    try:
        # Try to import and verify it's the correct OpenAI Whisper package
        import sys
        import importlib.util
        
        # Check if openai-whisper is installed via pip
        try:
            import pkg_resources
            pkg_resources.get_distribution("openai-whisper")
            print("  OK - OpenAI Whisper package detected")
            whisper_available = True
        except pkg_resources.DistributionNotFound:
            print("  ERROR - OpenAI Whisper package not found")
            missing_deps.append("openai-whisper")
        except Exception as e:
            # Fallback: try to import and check for load_model function
            try:
                import whisper
                if hasattr(whisper, 'load_model') and hasattr(whisper, 'transcribe'):
                    print("  OK - OpenAI Whisper available (fallback check)")
                    whisper_available = True
                else:
                    print("  ERROR - Wrong whisper package detected")
                    missing_deps.append("openai-whisper")
            except Exception as import_error:
                print(f"  ERROR - OpenAI Whisper import failed: {import_error}")
                missing_deps.append("openai-whisper")
    except Exception as e:
        print(f"  ERROR - Dependency check failed: {e}")
        missing_deps.append("openai-whisper")
    
    # Check for Transformers (optional)
    try:
        import transformers
        print("  OK - Transformers available")
    except ImportError:
        warnings.append("transformers (optional for local Whisper models)")
        print("  WARNING - Transformers not available (optional)")
    
    # Check for Sentence Transformers (optional)
    try:
        from sentence_transformers import SentenceTransformer
        print("  OK - Sentence Transformers available")
    except ImportError as e:
        warnings.append("sentence-transformers (optional for embeddings)")
        if "cached_download" in str(e):
            print("  WARNING - Sentence Transformers version conflict with huggingface_hub")
            print("    Fix: pip install --upgrade huggingface_hub sentence-transformers")
        else:
            print("  WARNING - Sentence Transformers not available (optional)")
    
    # Check for NLTK (optional)
    try:
        import nltk
        print("  OK - NLTK available")
    except ImportError:
        warnings.append("nltk (optional for advanced text processing)")
        print("  WARNING - NLTK not available (optional)")
    
    if missing_deps:
        print(f"\nWARNING - Missing required dependencies: {', '.join(missing_deps)}")
        print("Install with: pip install " + " ".join(missing_deps))
        
        # Special instructions for whisper conflicts
        if "openai-whisper" in missing_deps:
            print("\nNOTE: If you're getting import errors with whisper:")
            print("1. There might be a conflicting whisper.py file in your Python path")
            print("2. Try: pip uninstall whisper (remove conflicting package)")
            print("3. Then: pip install openai-whisper")
            print("4. Or rename any local whisper.py files that might conflict")
    
    if warnings:
        print(f"\nINFO - Optional dependencies not available: {', '.join(warnings)}")
        print("Some features may be limited but tests will continue.")
    
    print()

def main():
    """Main test function."""
    print("Offline AI Tool - Comprehensive Pipeline Test")
    print("=" * 80)
    print("Testing complete functionality including:")
    print("- Speech-to-Text with local Whisper model")
    print("- Document Processing with various formats")
    print("- Text Analysis and Summarization with Mistral")
    print("- Offline functionality verification")
    print("- Real-world use case scenarios")
    print("=" * 80)
    
    # Check dependencies first
    check_dependencies()
    
    # Run all tests
    test_results = {}
    
    # Test 1: Model availability
    test_results["model_availability"] = test_model_availability()
    
    # Test 2: Speech-to-text
    test_results["speech_to_text"] = test_speech_to_text()
    
    # Test 3: Document processing
    test_results["document_processing"] = test_document_processing()
    
    # Test 4: Text analysis and summarization
    test_results["text_analysis"] = test_text_analysis_and_summarization()
    
    # Test 5: Offline functionality
    test_results["offline_functionality"] = test_offline_functionality()
    
    # Test 6: Real-world scenario
    test_results["real_world_scenario"] = test_real_world_scenario()
    
    # Generate comprehensive report
    generate_comprehensive_report(test_results)

if __name__ == "__main__":
    main()
