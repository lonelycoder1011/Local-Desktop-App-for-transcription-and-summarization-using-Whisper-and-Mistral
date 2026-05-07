"""Comprehensive test for project directory structure.

This module validates that the complete project structure matches
the specification from Prompt 1, including:
- All directories are created correctly
- All __init__.py files are present
- All placeholder files exist
- Directory structure matches specification
"""

import unittest
from pathlib import Path
import os


class TestProjectStructure(unittest.TestCase):
    """Test cases for validating the complete project structure."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.project_root = Path(__file__).parent.parent
        self.expected_structure = {
            # Root files
            "README.md": "file",
            "requirements.txt": "file", 
            "setup.py": "file",
            ".gitignore": "file",
            
            # Config directory
            "config": "dir",
            "config/__init__.py": "file",
            "config/settings.py": "file", 
            "config/model_config.py": "file",
            
            # Source directory
            "src": "dir",
            "src/__init__.py": "file",
            
            # Core modules
            "src/core": "dir",
            "src/core/__init__.py": "file",
            "src/core/audio_processor.py": "file",
            "src/core/document_processor.py": "file",
            "src/core/text_processor.py": "file",
            "src/core/vector_store.py": "file",
            
            # Model handlers
            "src/models": "dir",
            "src/models/__init__.py": "file",
            "src/models/whisper_handler.py": "file",
            "src/models/embedding_handler.py": "file",
            "src/models/llm_handler.py": "file",
            
            # Utilities
            "src/utils": "dir",
            "src/utils/__init__.py": "file",
            "src/utils/file_utils.py": "file",
            "src/utils/audio_utils.py": "file",
            "src/utils/validation.py": "file",
            
            # GUI components
            "src/gui": "dir",
            "src/gui/__init__.py": "file",
            "src/gui/main_window.py": "file",
            "src/gui/audio_tab.py": "file",
            "src/gui/document_tab.py": "file",
            "src/gui/components": "dir",
            "src/gui/components/__init__.py": "file",
            "src/gui/components/audio_recorder.py": "file",
            "src/gui/components/file_browser.py": "file",
            "src/gui/components/result_viewer.py": "file",
            
            # Tests
            "tests": "dir",
            "tests/__init__.py": "file",
            "tests/test_audio_processor.py": "file",
            "tests/test_document_processor.py": "file",
            "tests/test_text_processor.py": "file",
            "tests/test_vector_store.py": "file",
            
            # Model tests
            "tests/test_models": "dir",
            "tests/test_models/__init__.py": "file",
            "tests/test_models/test_whisper_handler.py": "file",
            "tests/test_models/test_embedding_handler.py": "file",
            "tests/test_models/test_llm_handler.py": "file",
            
            # Utility tests
            "tests/test_utils": "dir",
            "tests/test_utils/__init__.py": "file",
            "tests/test_utils/test_file_utils.py": "file",
            "tests/test_utils/test_audio_utils.py": "file",
            
            # GUI tests
            "tests/test_gui": "dir",
            "tests/test_gui/__init__.py": "file",
            "tests/test_gui/test_components.py": "file",
            
            # Test fixtures
            "tests/fixtures": "dir",
            "tests/fixtures/README.md": "file",
            
            # Model storage
            "models": "dir",
            "models/README.md": "file",
            "models/whisper": "dir",
            "models/embeddings": "dir", 
            "models/llm": "dir",
            
            # Data directories
            "data": "dir",
            "data/README.md": "file",
            "data/processed": "dir",
            "data/embeddings": "dir",
            "data/temp": "dir",
            
            # Documentation
            "docs": "dir",
            "docs/README.md": "file",
            "docs/installation.md": "file",
            "docs/user_guide.md": "file", 
            "docs/api_reference.md": "file",
            "docs/architecture.md": "file",
            
            # Scripts
            "scripts": "dir",
            "scripts/README.md": "file",
            "scripts/download_models.py": "file",
            "scripts/setup_environment.py": "file",
            "scripts/run_tests.py": "file"
        }
    
    def test_all_directories_exist(self):
        """Test that all required directories exist."""
        missing_dirs = []
        
        for path, expected_type in self.expected_structure.items():
            if expected_type == "dir":
                full_path = self.project_root / path
                if not full_path.exists() or not full_path.is_dir():
                    missing_dirs.append(path)
        
        self.assertEqual(len(missing_dirs), 0, 
                        f"Missing directories: {missing_dirs}")
    
    def test_all_files_exist(self):
        """Test that all required files exist."""
        missing_files = []
        
        for path, expected_type in self.expected_structure.items():
            if expected_type == "file":
                full_path = self.project_root / path
                if not full_path.exists() or not full_path.is_file():
                    missing_files.append(path)
        
        self.assertEqual(len(missing_files), 0,
                        f"Missing files: {missing_files}")
    
    def test_all_init_files_present(self):
        """Test that all Python packages have __init__.py files."""
        python_packages = [
            "config",
            "src", 
            "src/core",
            "src/models",
            "src/utils",
            "src/gui",
            "src/gui/components",
            "tests",
            "tests/test_models",
            "tests/test_utils", 
            "tests/test_gui"
        ]
        
        missing_init_files = []
        
        for package in python_packages:
            init_file = self.project_root / package / "__init__.py"
            if not init_file.exists():
                missing_init_files.append(f"{package}/__init__.py")
        
        self.assertEqual(len(missing_init_files), 0,
                        f"Missing __init__.py files: {missing_init_files}")
    
    def test_core_module_files_exist(self):
        """Test that all core module files exist."""
        core_modules = [
            "audio_processor.py",
            "document_processor.py", 
            "text_processor.py",
            "vector_store.py"
        ]
        
        missing_modules = []
        core_path = self.project_root / "src" / "core"
        
        for module in core_modules:
            module_path = core_path / module
            if not module_path.exists():
                missing_modules.append(module)
        
        self.assertEqual(len(missing_modules), 0,
                        f"Missing core modules: {missing_modules}")
    
    def test_model_handler_files_exist(self):
        """Test that all model handler files exist."""
        model_handlers = [
            "whisper_handler.py",
            "embedding_handler.py",
            "llm_handler.py"
        ]
        
        missing_handlers = []
        models_path = self.project_root / "src" / "models"
        
        for handler in model_handlers:
            handler_path = models_path / handler
            if not handler_path.exists():
                missing_handlers.append(handler)
        
        self.assertEqual(len(missing_handlers), 0,
                        f"Missing model handlers: {missing_handlers}")
    
    def test_gui_component_files_exist(self):
        """Test that all GUI component files exist."""
        gui_components = [
            "audio_recorder.py",
            "file_browser.py", 
            "result_viewer.py"
        ]
        
        missing_components = []
        components_path = self.project_root / "src" / "gui" / "components"
        
        for component in gui_components:
            component_path = components_path / component
            if not component_path.exists():
                missing_components.append(component)
        
        self.assertEqual(len(missing_components), 0,
                        f"Missing GUI components: {missing_components}")
    
    def test_test_files_exist(self):
        """Test that all test files exist."""
        test_files = [
            "test_audio_processor.py",
            "test_document_processor.py",
            "test_text_processor.py", 
            "test_vector_store.py"
        ]
        
        missing_tests = []
        tests_path = self.project_root / "tests"
        
        for test_file in test_files:
            test_path = tests_path / test_file
            if not test_path.exists():
                missing_tests.append(test_file)
        
        self.assertEqual(len(missing_tests), 0,
                        f"Missing test files: {missing_tests}")
    
    def test_directory_structure_completeness(self):
        """Test that the directory structure is complete and matches specification."""
        # Count expected vs actual items
        expected_dirs = sum(1 for t in self.expected_structure.values() if t == "dir")
        expected_files = sum(1 for t in self.expected_structure.values() if t == "file")
        
        # Verify we have the expected number of items
        self.assertGreater(expected_dirs, 15, "Should have at least 15 directories")
        self.assertGreater(expected_files, 30, "Should have at least 30 files")
        
        # Verify key directories exist
        key_directories = ["src", "tests", "config", "models", "data", "docs", "scripts"]
        for directory in key_directories:
            dir_path = self.project_root / directory
            self.assertTrue(dir_path.exists() and dir_path.is_dir(),
                           f"Key directory {directory} should exist")
    
    def test_file_content_basic_validation(self):
        """Test that key files have basic content."""
        # Test README.md exists and has content
        readme_path = self.project_root / "README.md"
        self.assertTrue(readme_path.exists())
        
        readme_content = readme_path.read_text(encoding='utf-8')
        self.assertIn("Offline AI Tool", readme_content)
        self.assertGreater(len(readme_content), 100, "README should have substantial content")
        
        # Test .gitignore exists and has content
        gitignore_path = self.project_root / ".gitignore"
        self.assertTrue(gitignore_path.exists())
        
        gitignore_content = gitignore_path.read_text(encoding='utf-8')
        self.assertIn("__pycache__", gitignore_content)
        self.assertIn("*.pyc", gitignore_content)


if __name__ == "__main__":
    unittest.main()
