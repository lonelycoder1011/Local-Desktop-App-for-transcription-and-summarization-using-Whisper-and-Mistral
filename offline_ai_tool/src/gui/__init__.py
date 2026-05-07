"""GUI package for the Offline AI Tool.

This package contains all user interface components:
- MainWindow: Main application window
- AudioTab: Audio processing interface
- DocumentTab: Document processing interface
- Components: Reusable GUI components
"""

from .main_window import MainWindow
from .audio_tab import AudioTab
from .document_tab import DocumentTab

__all__ = [
    "MainWindow",
    "AudioTab",
    "DocumentTab"
]
