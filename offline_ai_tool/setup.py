"""Setup script for the Offline AI Tool for Dictation & Document Processing.

This script handles the installation and packaging of the application.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read the README file
readme_path = Path(__file__).parent / "README.md"
long_description = readme_path.read_text(encoding="utf-8") if readme_path.exists() else ""

# Read requirements from requirements.txt
requirements_path = Path(__file__).parent / "requirements.txt"
requirements = []
if requirements_path.exists():
    requirements = requirements_path.read_text(encoding="utf-8").strip().split("\n")
    requirements = [req.strip() for req in requirements if req.strip() and not req.startswith("#")]

setup(
    name="offline-ai-tool",
    version="0.1.0",
    author="Offline AI Tool Development Team",
    author_email="dev@offlineaitool.com",
    description="A completely offline AI application for speech-to-text dictation and document processing",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/offlineaitool/offline-ai-tool",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Multimedia :: Sound/Audio :: Speech",
        "Topic :: Text Processing :: General",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
    python_requires=">=3.8",
    install_requires=[
        # Core AI/ML Dependencies
        "openai-whisper>=20231117",
        "sentence-transformers>=2.2.2", 
        "faiss-cpu>=1.7.4",
        "torch>=2.0.0",
        "transformers>=4.30.0",
        
        # Document Processing
        "PyMuPDF>=1.23.0",
        "python-docx>=0.8.11", 
        "pytesseract>=0.3.10",
        "Pillow>=10.0.0",
        
        # Data Processing
        "numpy>=1.24.0",
        "pandas>=2.0.0",
        "scikit-learn>=1.3.0",
        
        # Audio Processing
        "librosa>=0.10.0",
        "soundfile>=0.12.0",
        "pyaudio>=0.2.11",
        
        # Utilities
        "requests>=2.31.0",
        "httpx>=0.24.0",
        "python-dotenv>=1.0.0",
        "pyyaml>=6.0.0",
        "loguru>=0.7.0",
        "watchdog>=3.0.0",
        
        # Platform-specific
        'pywin32>=306; sys_platform == "win32"',
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0",
            "pytest-mock>=3.11.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.5.0",
            "pre-commit>=3.3.0",
        ],
        "gpu": [
            "torch[cuda]>=2.0.0",
            "faiss-gpu>=1.7.4",
        ],
        "full": [
            "torch[cuda]>=2.0.0",
            "faiss-gpu>=1.7.4",
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.5.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "offline-ai-tool=src.gui.main_window:main",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["*.md", "*.txt", "*.yml", "*.yaml"],
    },
    zip_safe=False,
    keywords="ai, speech-to-text, document-processing, offline, whisper, nlp",
    project_urls={
        "Bug Reports": "https://github.com/offlineaitool/offline-ai-tool/issues",
        "Source": "https://github.com/offlineaitool/offline-ai-tool",
        "Documentation": "https://github.com/offlineaitool/offline-ai-tool/docs",
    },
)
