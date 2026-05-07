"""Test package for the Offline AI Tool.

This package contains all unit and integration tests:
- Core module tests
- Model handler tests
- Utility function tests
- GUI component tests
- Test fixtures and sample data
"""

import unittest
import sys
from pathlib import Path

# Add src directory to Python path for testing
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

__version__ = "0.1.0"
