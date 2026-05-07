#!/usr/bin/env python3
"""
Dedicated OCR and Tesseract Test Suite

This test specifically focuses on OCR functionality using Tesseract
for processing scanned images and documents.
"""

import os
import sys
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np

# Add project paths
project_root = Path(__file__).parent
offline_ai_tool_path = project_root / "offline_ai_tool"
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(offline_ai_tool_path))

def create_test_image_simple(text="Hello World", width=400, height=100):
    """Create a simple test image with text."""
    img = Image.new('RGB', (width, height), color='white')
    draw = ImageDraw.Draw(img)
    
    try:
        # Try different font options
        font_options = [
            ("arial.ttf", 20),
            ("calibri.ttf", 20),
            ("times.ttf", 20),
            ("DejaVuSans.ttf", 20),
            ("LiberationSans-Regular.ttf", 20)
        ]
        
        font = None
        for font_name, size in font_options:
            try:
                font = ImageFont.truetype(font_name, size)
                break
            except:
                continue
        
        if font is None:
            font = ImageFont.load_default()
    except:
        font = ImageFont.load_default()
    
    # Center the text
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    
    x = (width - text_width) // 2
    y = (height - text_height) // 2
    
    draw.text((x, y), text, fill='black', font=font)
    
    return img

def create_test_document_image():
    """Create a document-like image with multiple lines of text."""
    width, height = 600, 400
    img = Image.new('RGB', (width, height), color='white')
    draw = ImageDraw.Draw(img)
    
    try:
        font = ImageFont.truetype("arial.ttf", 16)
    except:
        font = ImageFont.load_default()
    
    lines = [
        "DOCUMENT PROCESSING TEST",
        "",
        "This is a test document for OCR processing.",
        "It contains multiple lines of text that should",
        "be accurately extracted by Tesseract OCR.",
        "",
        "Key features to test:",
        "• Text recognition accuracy",
        "• Multi-line text handling", 
        "• Special characters and punctuation",
        "• Number recognition: 123456789",
        "",
        "The system should extract all this text",
        "and make it available for further processing."
    ]
    
    y_offset = 20
    line_height = 25
    
    for line in lines:
        if line.strip():  # Skip empty lines for drawing
            draw.text((20, y_offset), line, fill='black', font=font)
        y_offset += line_height
    
    return img

def create_noisy_image(text="Noisy Text Test"):
    """Create an image with some noise to test OCR robustness."""
    width, height = 500, 150
    img = Image.new('RGB', (width, height), color='white')
    draw = ImageDraw.Draw(img)
    
    # Add some background noise
    pixels = img.load()
    for i in range(width):
        for j in range(height):
            if np.random.random() < 0.02:  # 2% noise
                pixels[i, j] = (200, 200, 200)
    
    try:
        font = ImageFont.truetype("arial.ttf", 24)
    except:
        font = ImageFont.load_default()
    
    # Add text
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    
    x = (width - text_width) // 2
    y = (height - text_height) // 2
    
    draw.text((x, y), text, fill='black', font=font)
    
    return img

def test_tesseract_installation():
    """Test if Tesseract is properly installed."""
    print("Testing Tesseract installation...")
    
    try:
        import pytesseract
        from PIL import Image
        
        # Test basic Tesseract functionality
        test_img = create_test_image_simple("TEST")
        result = pytesseract.image_to_string(test_img)
        
        print(f"OK - Tesseract is working")
        print(f"  Version info: {pytesseract.get_tesseract_version()}")
        print(f"  Test result: '{result.strip()}'")
        
        return True, result.strip()
        
    except ImportError:
        print("ERROR - pytesseract not installed")
        return False, "pytesseract not available"
    except Exception as e:
        print(f"ERROR - Tesseract error: {e}")
        return False, str(e)

def test_document_processor_ocr():
    """Test OCR through the document processor."""
    print("\nTesting OCR through DocumentProcessor...")
    
    try:
        from src.core.document_processor import DocumentProcessor
        
        processor = DocumentProcessor()
        
        # Create test image
        img = create_test_document_image()
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.png')
        temp_file.close()
        img.save(temp_file.name)
        
        print(f"Created test image: {temp_file.name}")
        
        # Process through document processor
        result = processor.process_document(temp_file.name)
        
        # Cleanup
        os.unlink(temp_file.name)
        
        if result and result.text:
            print("OK - DocumentProcessor OCR working")
            print(f"  Extracted text length: {len(result.text)} characters")
            print(f"  First 100 characters: '{result.text[:100]}...'")
            
            # Check if key phrases were extracted
            key_phrases = ["DOCUMENT PROCESSING TEST", "OCR processing", "Tesseract"]
            found_phrases = [phrase for phrase in key_phrases if phrase.lower() in result.text.lower()]
            
            print(f"  Key phrases found: {len(found_phrases)}/{len(key_phrases)}")
            for phrase in found_phrases:
                print(f"    OK - Found: '{phrase}'")
            
            return True, result.text
        else:
            print("ERROR - DocumentProcessor OCR failed - no text extracted")
            return False, "No text extracted"
            
    except Exception as e:
        print(f"ERROR - DocumentProcessor OCR error: {e}")
        return False, str(e)

def test_ocr_accuracy():
    """Test OCR accuracy with different types of images."""
    print("\nTesting OCR accuracy with different image types...")
    
    test_cases = [
        ("Simple text", "Hello World 123", create_test_image_simple("Hello World 123")),
        ("Document text", "DOCUMENT PROCESSING", create_test_document_image()),
        ("Noisy text", "Noisy Text Test", create_noisy_image("Noisy Text Test"))
    ]
    
    results = []
    
    try:
        import pytesseract
        
        for test_name, expected_text, img in test_cases:
            print(f"\n  Testing {test_name}...")
            
            # Save image temporarily
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.png')
            temp_file.close()
            img.save(temp_file.name)
            
            try:
                # Test with different OCR configurations
                configs = [
                    "--psm 6",  # Uniform block of text
                    "--psm 7",  # Single text line
                    "--psm 8",  # Single word
                    "--psm 13"  # Raw line
                ]
                
                best_result = ""
                best_confidence = 0
                
                for config in configs:
                    try:
                        result = pytesseract.image_to_string(img, config=config).strip()
                        if len(result) > len(best_result):
                            best_result = result
                    except:
                        continue
                
                # Calculate simple accuracy (character overlap)
                if expected_text.lower() in best_result.lower():
                    accuracy = 100
                else:
                    # Simple character-based similarity
                    common_chars = sum(1 for c in expected_text.lower() if c in best_result.lower())
                    accuracy = (common_chars / len(expected_text)) * 100 if expected_text else 0
                
                results.append({
                    "test_name": test_name,
                    "expected": expected_text,
                    "extracted": best_result,
                    "accuracy": accuracy,
                    "success": accuracy > 50
                })
                
                print(f"    Expected: '{expected_text}'")
                print(f"    Extracted: '{best_result}'")
                print(f"    Accuracy: {accuracy:.1f}%")
                
            finally:
                os.unlink(temp_file.name)
    
    except ImportError:
        print("  Skipping accuracy tests - pytesseract not available")
        return []
    except Exception as e:
        print(f"  Error in accuracy testing: {e}")
        return []
    
    return results

def test_ocr_languages():
    """Test OCR language support."""
    print("\nTesting OCR language support...")
    
    try:
        import pytesseract
        
        # Get available languages
        languages = pytesseract.get_languages()
        print(f"  Available languages: {', '.join(languages)}")
        
        # Test English specifically
        if 'eng' in languages:
            print("  OK - English language support confirmed")
            return True, languages
        else:
            print("  ERROR - English language support not found")
            return False, languages
            
    except Exception as e:
        print(f"  Error checking languages: {e}")
        return False, []

def main():
    """Run comprehensive OCR tests."""
    print("TESSERACT OCR TEST SUITE")
    print("="*50)
    
    results = {
        "tesseract_installed": False,
        "document_processor_ocr": False,
        "accuracy_tests": [],
        "language_support": False
    }
    
    # Test 1: Tesseract installation
    tesseract_ok, tesseract_result = test_tesseract_installation()
    results["tesseract_installed"] = tesseract_ok
    
    if tesseract_ok:
        # Test 2: Document processor OCR
        doc_ocr_ok, doc_ocr_result = test_document_processor_ocr()
        results["document_processor_ocr"] = doc_ocr_ok
        
        # Test 3: OCR accuracy
        accuracy_results = test_ocr_accuracy()
        results["accuracy_tests"] = accuracy_results
        
        # Test 4: Language support
        lang_ok, languages = test_ocr_languages()
        results["language_support"] = lang_ok
        results["available_languages"] = languages
    
    # Generate summary
    print("\n" + "="*50)
    print("OCR TEST SUMMARY")
    print("="*50)
    
    total_tests = 0
    passed_tests = 0
    
    if results["tesseract_installed"]:
        print("OK - Tesseract installation: PASSED")
        passed_tests += 1
    else:
        print("ERROR - Tesseract installation: FAILED")
    total_tests += 1
    
    if results["document_processor_ocr"]:
        print("OK - DocumentProcessor OCR: PASSED")
        passed_tests += 1
    else:
        print("ERROR - DocumentProcessor OCR: FAILED")
    total_tests += 1
    
    if results["accuracy_tests"]:
        successful_accuracy_tests = sum(1 for test in results["accuracy_tests"] if test["success"])
        total_accuracy_tests = len(results["accuracy_tests"])
        status = "OK" if successful_accuracy_tests > 0 else "ERROR"
        print(f"{status} - OCR Accuracy: {successful_accuracy_tests}/{total_accuracy_tests} tests passed")
        if successful_accuracy_tests > 0:
            passed_tests += 1
        total_tests += 1
    
    if results["language_support"]:
        print("OK - Language support: PASSED")
        passed_tests += 1
    else:
        print("ERROR - Language support: FAILED")
    total_tests += 1
    
    print(f"\nOverall OCR Status: {passed_tests}/{total_tests} tests passed ({passed_tests/total_tests*100:.1f}%)")
    
    if passed_tests == total_tests:
        print("SUCCESS - OCR functionality is fully operational!")
    elif passed_tests >= total_tests * 0.75:
        print("GOOD - OCR functionality is mostly working!")
    else:
        print("WARNING - OCR functionality needs attention!")
    
    return results

if __name__ == "__main__":
    main()
