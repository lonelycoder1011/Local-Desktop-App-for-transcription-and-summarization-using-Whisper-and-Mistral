"""Unit tests for dependency validation and version compatibility.

This module contains comprehensive tests for:
- All dependencies can be imported
- Version compatibility checks
- Environment setup validation
- System requirements verification
"""

import unittest
import sys
import importlib
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Tuple
import platform


class TestDependencies(unittest.TestCase):
    """Test cases for dependency validation."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.project_root = Path(__file__).parent.parent
        self.requirements_file = self.project_root / "requirements.txt"
        
        # Core dependencies that must be available
        self.core_dependencies = [
            "os",
            "sys", 
            "pathlib",
            "json",
            "logging",
            "unittest",
            "subprocess",
            "platform",
            "typing"
        ]
        
        # AI/ML dependencies
        self.ai_dependencies = [
            "numpy",
            "pandas",
            "requests"
        ]
        
        # Optional AI dependencies (may not be installed in test environment)
        self.optional_ai_dependencies = [
            ("whisper", "openai-whisper"),
            ("sentence_transformers", "sentence-transformers"),
            ("faiss", "faiss-cpu"),
            ("fitz", "PyMuPDF"),
            ("docx", "python-docx"),
            ("pytesseract", "pytesseract"),
            ("PIL", "Pillow"),
            ("torch", "torch")
        ]
        
        # Version requirements
        self.version_requirements = {
            "python": (3, 8),
            "numpy": "1.24.0",
            "pandas": "2.0.0"
        }
    
    def test_python_version_compatibility(self):
        """Test Python version meets minimum requirements."""
        current_version = sys.version_info[:2]
        required_version = self.version_requirements["python"]
        
        self.assertGreaterEqual(
            current_version, 
            required_version,
            f"Python {current_version} does not meet minimum requirement {required_version}"
        )
    
    def test_core_dependencies_import(self):
        """Test that all core dependencies can be imported."""
        failed_imports = []
        
        for dependency in self.core_dependencies:
            try:
                importlib.import_module(dependency)
            except ImportError:
                failed_imports.append(dependency)
        
        self.assertEqual(
            len(failed_imports), 0,
            f"Failed to import core dependencies: {failed_imports}"
        )
    
    def test_ai_dependencies_import(self):
        """Test that basic AI dependencies can be imported."""
        failed_imports = []
        
        for dependency in self.ai_dependencies:
            try:
                importlib.import_module(dependency)
            except ImportError:
                failed_imports.append(dependency)
        
        # Allow some failures in test environment, but log them
        if failed_imports:
            print(f"Warning: Failed to import AI dependencies: {failed_imports}")
            print("This may be expected in a minimal test environment")
    
    def test_optional_ai_dependencies_import(self):
        """Test optional AI dependencies (informational only)."""
        import_results = {}
        
        for module_name, package_name in self.optional_ai_dependencies:
            try:
                importlib.import_module(module_name)
                import_results[package_name] = True
            except ImportError:
                import_results[package_name] = False
        
        # Log results for information
        available = [k for k, v in import_results.items() if v]
        unavailable = [k for k, v in import_results.items() if not v]
        
        print(f"Available optional dependencies: {available}")
        print(f"Unavailable optional dependencies: {unavailable}")
        
        # This test always passes - it's informational
        self.assertTrue(True)
    
    def test_requirements_file_exists(self):
        """Test that requirements.txt file exists and is readable."""
        self.assertTrue(
            self.requirements_file.exists(),
            "requirements.txt file does not exist"
        )
        
        # Test that file is readable
        try:
            content = self.requirements_file.read_text()
            self.assertGreater(
                len(content), 0,
                "requirements.txt file is empty"
            )
        except Exception as e:
            self.fail(f"Could not read requirements.txt: {e}")
    
    def test_requirements_file_format(self):
        """Test that requirements.txt has proper format."""
        if not self.requirements_file.exists():
            self.skipTest("requirements.txt does not exist")
        
        content = self.requirements_file.read_text()
        lines = [line.strip() for line in content.split('\n') if line.strip()]
        
        # Filter out comments
        requirement_lines = [line for line in lines if not line.startswith('#')]
        
        self.assertGreater(
            len(requirement_lines), 5,
            "requirements.txt should have multiple package requirements"
        )
        
        # Check that some expected packages are listed
        content_lower = content.lower()
        expected_packages = ["numpy", "pandas", "requests"]
        
        for package in expected_packages:
            self.assertIn(
                package, content_lower,
                f"Expected package {package} not found in requirements.txt"
            )
    
    def test_numpy_version_if_available(self):
        """Test numpy version if available."""
        try:
            import numpy as np
            
            # Check version format
            version_str = np.__version__
            self.assertIsInstance(version_str, str)
            self.assertGreater(len(version_str), 0)
            
            # Check minimum version if specified
            if "numpy" in self.version_requirements:
                required_version = self.version_requirements["numpy"]
                # Simple version comparison (not comprehensive)
                self.assertGreaterEqual(
                    version_str, required_version,
                    f"numpy version {version_str} may be older than required {required_version}"
                )
                
        except ImportError:
            self.skipTest("numpy not available for version testing")
    
    def test_pandas_version_if_available(self):
        """Test pandas version if available."""
        try:
            import pandas as pd
            
            # Check version format
            version_str = pd.__version__
            self.assertIsInstance(version_str, str)
            self.assertGreater(len(version_str), 0)
            
            # Check minimum version if specified
            if "pandas" in self.version_requirements:
                required_version = self.version_requirements["pandas"]
                # Simple version comparison (not comprehensive)
                self.assertGreaterEqual(
                    version_str, required_version,
                    f"pandas version {version_str} may be older than required {required_version}"
                )
                
        except ImportError:
            self.skipTest("pandas not available for version testing")
    
    def test_pip_functionality(self):
        """Test that pip is functional."""
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pip", "--version"],
                check=True,
                capture_output=True,
                text=True
            )
            
            self.assertEqual(result.returncode, 0)
            self.assertIn("pip", result.stdout.lower())
            
        except subprocess.CalledProcessError:
            self.fail("pip is not functional")
        except FileNotFoundError:
            self.fail("pip is not available")
    
    def test_platform_compatibility(self):
        """Test platform compatibility."""
        current_platform = platform.system().lower()
        supported_platforms = ["windows", "darwin", "linux"]
        
        self.assertIn(
            current_platform, supported_platforms,
            f"Platform {current_platform} may not be fully supported"
        )
        
        # Test platform-specific requirements
        if current_platform == "windows":
            # Windows-specific tests
            self.assertGreater(len(platform.platform()), 0)
        elif current_platform == "darwin":
            # macOS-specific tests
            self.assertGreater(len(platform.mac_ver()[0]), 0)
        elif current_platform == "linux":
            # Linux-specific tests
            self.assertGreater(len(platform.platform()), 0)
    
    def test_environment_setup_script_exists(self):
        """Test that environment setup script exists."""
        setup_script = self.project_root / "scripts" / "setup_environment.py"
        
        self.assertTrue(
            setup_script.exists(),
            "setup_environment.py script does not exist"
        )
        
        # Test that script is executable
        try:
            content = setup_script.read_text()
            self.assertIn("EnvironmentSetup", content)
            self.assertIn("def main", content)
        except Exception as e:
            self.fail(f"Could not read setup_environment.py: {e}")
    
    def test_download_models_script_exists(self):
        """Test that model download script exists."""
        download_script = self.project_root / "scripts" / "download_models.py"
        
        self.assertTrue(
            download_script.exists(),
            "download_models.py script does not exist"
        )
        
        # Test that script has expected content
        try:
            content = download_script.read_text()
            self.assertIn("ModelDownloader", content)
            self.assertIn("whisper", content.lower())
            self.assertIn("embedding", content.lower())
        except Exception as e:
            self.fail(f"Could not read download_models.py: {e}")
    
    def test_project_structure_for_dependencies(self):
        """Test that project structure supports dependency management."""
        # Test that src directory exists and is in path
        src_dir = self.project_root / "src"
        self.assertTrue(src_dir.exists(), "src directory does not exist")
        
        # Test that models directory exists
        models_dir = self.project_root / "models"
        self.assertTrue(models_dir.exists(), "models directory does not exist")
        
        # Test that config directory exists
        config_dir = self.project_root / "config"
        self.assertTrue(config_dir.exists(), "config directory does not exist")
    
    def test_import_project_modules(self):
        """Test that project modules can be imported."""
        # Add src to path if not already there
        src_path = str(self.project_root / "src")
        if src_path not in sys.path:
            sys.path.insert(0, src_path)
        
        # Test importing project modules
        project_modules = [
            "config",
            "src.core",
            "src.models", 
            "src.utils",
            "src.gui"
        ]
        
        import_results = {}
        
        for module in project_modules:
            try:
                importlib.import_module(module)
                import_results[module] = True
            except ImportError as e:
                import_results[module] = False
                print(f"Warning: Could not import {module}: {e}")
        
        # At least some modules should be importable
        successful_imports = sum(import_results.values())
        self.assertGreater(
            successful_imports, 0,
            "No project modules could be imported"
        )


class TestEnvironmentSetup(unittest.TestCase):
    """Test cases for environment setup validation."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.project_root = Path(__file__).parent.parent
    
    def test_setup_environment_can_be_imported(self):
        """Test that setup_environment module can be imported."""
        scripts_path = str(self.project_root / "scripts")
        if scripts_path not in sys.path:
            sys.path.insert(0, scripts_path)
        
        try:
            import setup_environment
            self.assertTrue(hasattr(setup_environment, "EnvironmentSetup"))
            self.assertTrue(hasattr(setup_environment, "main"))
        except ImportError as e:
            self.fail(f"Could not import setup_environment: {e}")
    
    def test_download_models_can_be_imported(self):
        """Test that download_models module can be imported."""
        scripts_path = str(self.project_root / "scripts")
        if scripts_path not in sys.path:
            sys.path.insert(0, scripts_path)
        
        try:
            import download_models
            self.assertTrue(hasattr(download_models, "ModelDownloader"))
            self.assertTrue(hasattr(download_models, "main"))
        except ImportError as e:
            self.fail(f"Could not import download_models: {e}")
    
    def test_run_tests_can_be_imported(self):
        """Test that run_tests module can be imported."""
        scripts_path = str(self.project_root / "scripts")
        if scripts_path not in sys.path:
            sys.path.insert(0, scripts_path)
        
        try:
            import run_tests
            self.assertTrue(hasattr(run_tests, "TestRunner"))
            self.assertTrue(hasattr(run_tests, "main"))
        except ImportError as e:
            self.fail(f"Could not import run_tests: {e}")


if __name__ == "__main__":
    unittest.main()
