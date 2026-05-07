#!/usr/bin/env python3
"""Environment setup script for the Offline AI Tool.

This script handles:
- Virtual environment creation
- Dependency installation  
- Model directory setup
- System requirements validation
- Initial configuration setup
"""

import os
import sys
import subprocess
import platform
import venv
from pathlib import Path
from typing import List, Dict, Any, Optional
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class EnvironmentSetup:
    """Main class for environment setup and configuration."""
    
    def __init__(self):
        """Initialize the environment setup."""
        self.project_root = Path(__file__).parent.parent
        self.venv_path = self.project_root / "venv"
        self.requirements_file = self.project_root / "requirements.txt"
        self.python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
        self.system_platform = platform.system().lower()
        
    def check_python_version(self) -> bool:
        """Check if Python version meets requirements.
        
        Returns:
            True if Python version is compatible
        """
        logger.info(f"Checking Python version: {self.python_version}")
        
        if sys.version_info < (3, 8):
            logger.error("Python 3.8 or higher is required")
            return False
        
        logger.info(f"Python version {self.python_version} is compatible")
        return True
    
    def check_system_requirements(self) -> Dict[str, bool]:
        """Check system-specific requirements.
        
        Returns:
            Dictionary of requirement checks
        """
        logger.info(f"Checking system requirements for {self.system_platform}")
        
        requirements = {
            "python_version": self.check_python_version(),
            "pip_available": self._check_pip(),
            "git_available": self._check_git(),
            "tesseract_available": self._check_tesseract(),
        }
        
        # Platform-specific checks
        if self.system_platform == "windows":
            requirements["visual_cpp"] = self._check_visual_cpp()
        elif self.system_platform == "linux":
            requirements["build_tools"] = self._check_build_tools()
        
        return requirements
    
    def _check_pip(self) -> bool:
        """Check if pip is available."""
        try:
            subprocess.run([sys.executable, "-m", "pip", "--version"], 
                         check=True, capture_output=True)
            logger.info("pip is available")
            return True
        except subprocess.CalledProcessError:
            logger.error("pip is not available")
            return False
    
    def _check_git(self) -> bool:
        """Check if git is available."""
        try:
            subprocess.run(["git", "--version"], 
                         check=True, capture_output=True)
            logger.info("git is available")
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.warning("git is not available (optional)")
            return False
    
    def _check_tesseract(self) -> bool:
        """Check if Tesseract OCR is available."""
        try:
            subprocess.run(["tesseract", "--version"], 
                         check=True, capture_output=True)
            logger.info("Tesseract OCR is available")
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.warning("Tesseract OCR is not available (will be installed)")
            return False
    
    def _check_visual_cpp(self) -> bool:
        """Check Visual C++ build tools on Windows."""
        # This is a simplified check - in practice, you'd check registry or specific files
        logger.info("Visual C++ build tools check (simplified)")
        return True
    
    def _check_build_tools(self) -> bool:
        """Check build tools on Linux."""
        try:
            subprocess.run(["gcc", "--version"], 
                         check=True, capture_output=True)
            logger.info("Build tools are available")
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            logger.warning("Build tools may not be available")
            return False
    
    def create_virtual_environment(self) -> bool:
        """Create a virtual environment.
        
        Returns:
            True if virtual environment was created successfully
        """
        logger.info(f"Creating virtual environment at {self.venv_path}")
        
        if self.venv_path.exists():
            logger.info("Virtual environment already exists")
            return True
        
        try:
            venv.create(self.venv_path, with_pip=True)
            logger.info("Virtual environment created successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to create virtual environment: {e}")
            return False
    
    def get_venv_python(self) -> Path:
        """Get path to Python executable in virtual environment.
        
        Returns:
            Path to Python executable
        """
        if self.system_platform == "windows":
            return self.venv_path / "Scripts" / "python.exe"
        else:
            return self.venv_path / "bin" / "python"
    
    def get_venv_pip(self) -> Path:
        """Get path to pip executable in virtual environment.
        
        Returns:
            Path to pip executable
        """
        if self.system_platform == "windows":
            return self.venv_path / "Scripts" / "pip.exe"
        else:
            return self.venv_path / "bin" / "pip"
    
    def install_dependencies(self) -> bool:
        """Install dependencies from requirements.txt.
        
        Returns:
            True if dependencies were installed successfully
        """
        logger.info("Installing dependencies from requirements.txt")
        
        if not self.requirements_file.exists():
            logger.error("requirements.txt not found")
            return False
        
        try:
            # Upgrade pip first
            pip_path = self.get_venv_pip()
            subprocess.run([
                str(pip_path), "install", "--upgrade", "pip"
            ], check=True)
            
            # Install dependencies
            subprocess.run([
                str(pip_path), "install", "-r", str(self.requirements_file)
            ], check=True)
            
            logger.info("Dependencies installed successfully")
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to install dependencies: {e}")
            return False
    
    def setup_model_directories(self) -> bool:
        """Set up model storage directories.
        
        Returns:
            True if directories were set up successfully
        """
        logger.info("Setting up model directories")
        
        model_dirs = [
            self.project_root / "models" / "whisper",
            self.project_root / "models" / "embeddings", 
            self.project_root / "models" / "llm",
            self.project_root / "data" / "processed",
            self.project_root / "data" / "embeddings",
            self.project_root / "data" / "temp",
        ]
        
        try:
            for directory in model_dirs:
                directory.mkdir(parents=True, exist_ok=True)
                logger.info(f"Created directory: {directory}")
            
            logger.info("Model directories set up successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to set up model directories: {e}")
            return False
    
    def create_initial_config(self) -> bool:
        """Create initial configuration files.
        
        Returns:
            True if configuration was created successfully
        """
        logger.info("Creating initial configuration")
        
        try:
            # Create .env file if it doesn't exist
            env_file = self.project_root / ".env"
            if not env_file.exists():
                env_content = f"""# Offline AI Tool Configuration
PYTHONPATH={self.project_root}/src
MODEL_PATH={self.project_root}/models
DATA_PATH={self.project_root}/data
LOG_LEVEL=INFO
"""
                env_file.write_text(env_content)
                logger.info("Created .env configuration file")
            
            return True
        except Exception as e:
            logger.error(f"Failed to create initial configuration: {e}")
            return False
    
    def validate_installation(self) -> Dict[str, bool]:
        """Validate the installation by testing imports.
        
        Returns:
            Dictionary of validation results
        """
        logger.info("Validating installation")
        
        python_path = self.get_venv_python()
        validation_results = {}
        
        # Test core dependencies
        test_imports = [
            "whisper",
            "sentence_transformers", 
            "faiss",
            "fitz",  # PyMuPDF
            "docx",  # python-docx
            "pytesseract",
            "PIL",   # Pillow
            "numpy",
            "pandas",
            "torch",
        ]
        
        for module in test_imports:
            try:
                result = subprocess.run([
                    str(python_path), "-c", f"import {module}; print('{module} imported successfully')"
                ], check=True, capture_output=True, text=True)
                
                validation_results[module] = True
                logger.info(f"✓ {module} import successful")
            except subprocess.CalledProcessError:
                validation_results[module] = False
                logger.error(f"✗ {module} import failed")
        
        return validation_results
    
    def run_setup(self) -> bool:
        """Run the complete setup process.
        
        Returns:
            True if setup completed successfully
        """
        logger.info("Starting environment setup")
        
        # Check system requirements
        requirements = self.check_system_requirements()
        if not requirements["python_version"]:
            return False
        
        # Create virtual environment
        if not self.create_virtual_environment():
            return False
        
        # Install dependencies
        if not self.install_dependencies():
            return False
        
        # Setup directories
        if not self.setup_model_directories():
            return False
        
        # Create initial config
        if not self.create_initial_config():
            return False
        
        # Validate installation
        validation_results = self.validate_installation()
        failed_imports = [k for k, v in validation_results.items() if not v]
        
        if failed_imports:
            logger.warning(f"Some imports failed: {failed_imports}")
            logger.warning("You may need to install additional system dependencies")
        
        logger.info("Environment setup completed successfully!")
        logger.info(f"Virtual environment: {self.venv_path}")
        logger.info(f"To activate: source {self.venv_path}/bin/activate (Linux/Mac) or {self.venv_path}\\Scripts\\activate (Windows)")
        
        return True


def main():
    """Main entry point for the setup script."""
    setup = EnvironmentSetup()
    
    try:
        success = setup.run_setup()
        if success:
            print("\n🎉 Setup completed successfully!")
            print("Next steps:")
            print("1. Activate the virtual environment")
            print("2. Run: python scripts/download_models.py")
            print("3. Run: python -m src.gui.main_window")
            sys.exit(0)
        else:
            print("\n❌ Setup failed. Check the logs above for details.")
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n⚠️  Setup interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error during setup: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
