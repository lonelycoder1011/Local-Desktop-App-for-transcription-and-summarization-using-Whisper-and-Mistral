#!/usr/bin/env python3
"""
Main Entry Point for Offline AI Tool

This is the main entry point for the Offline AI Tool application.
It initializes the application, sets up logging, and launches the GUI.

Usage:
    python main.py [options]

Options:
    --debug         Enable debug logging
    --config FILE   Use custom configuration file
    --help          Show this help message
"""

import sys
import os
import logging
import argparse
from pathlib import Path
from typing import Optional, Tuple
# Add offline_ai_tool directory to Python path
project_root = Path(__file__).parent.parent.parent
offline_ai_tool_dir = project_root / "offline_ai_tool"
sys.path.insert(0, str(offline_ai_tool_dir))

# Import application components
from config.settings import Settings
from core.error_handler import initialize_error_handler

# Import the NEW PySide6 GUI instead of old Tkinter GUI
sys.path.insert(0, str(project_root))  # Add project root for gui_main.py
from gui_main import MainWindow as PySide6MainWindow, OfflineAIApplication



def setup_logging(debug: bool = False) -> None:
    """Setup application logging.
    
    Args:
        debug: Enable debug level logging
    """
    # Create logs directory
    log_dir = project_root / "logs"
    log_dir.mkdir(exist_ok=True)
    
    # Configure logging level
    level = logging.DEBUG if debug else logging.INFO
    
    # Setup logging configuration
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_dir / "offline_ai_tool.log"),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Set specific logger levels
    logging.getLogger('PIL').setLevel(logging.WARNING)
    logging.getLogger('matplotlib').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    
    logger = logging.getLogger(__name__)
    logger.info("Logging initialized")


def check_dependencies() -> bool:
    """Check if required dependencies are available.
    
    Returns:
        True if all critical dependencies are available
    """
    logger = logging.getLogger(__name__)
    missing_deps = []
    
    # Check critical dependencies
    try:
        import PySide6
        logger.debug("✅ PySide6 available")
    except ImportError:
        missing_deps.append("PySide6")
        
    try:
        import pathlib
        logger.debug("✅ pathlib available")
    except ImportError:
        missing_deps.append("pathlib")
        
    try:
        import json
        logger.debug("✅ json available")
    except ImportError:
        missing_deps.append("json")
        
    # Check optional dependencies
    optional_deps = []
    
    try:
        import torch
        logger.debug("✅ torch available")
    except ImportError:
        optional_deps.append("torch")
        
    try:
        import whisper
        logger.debug("✅ whisper available")
    except ImportError:
        optional_deps.append("whisper")
        
    try:
        import transformers
        logger.debug("✅ transformers available")
    except ImportError:
        optional_deps.append("transformers")
        
    try:
        import faiss
        logger.debug("✅ faiss available")
    except ImportError:
        optional_deps.append("faiss")
        
    # Report missing dependencies
    if missing_deps:
        logger.error(f"❌ Missing critical dependencies: {', '.join(missing_deps)}")
        print(f"\n❌ Missing critical dependencies: {', '.join(missing_deps)}")
        print("Please install them with: pip install -r requirements.txt")
        return False
        
    if optional_deps:
        logger.warning(f"⚠️ Missing optional dependencies: {', '.join(optional_deps)}")
        print(f"\n⚠️ Missing optional dependencies: {', '.join(optional_deps)}")
        print("Some features may not be available. Install with: pip install -r requirements.txt")
        
    return True


def initialize_application(config_file: Optional[str] = None) -> Tuple[Settings, OfflineAIApplication]:
    """Initialize the application components.
    
    Args:
        config_file: Optional custom configuration file path
        
    Returns:
        Tuple of (settings, pyside6_app)
    """
    logger = logging.getLogger(__name__)
    
    try:
        # Initialize error handler
        logger.info("Initializing error handler...")
        initialize_error_handler()
        
        # Load settings
        logger.info("Loading application settings...")
        if config_file:
            settings = Settings(config_file=Path(config_file))
        else:
            settings = Settings()
            
        # Create PySide6 application
        logger.info("Creating PySide6 application...")
        app = OfflineAIApplication(sys.argv)
        
        logger.info("Application initialized successfully")
        return settings, app
        
    except Exception as e:
        logger.error(f"Failed to initialize application: {e}")
        raise


def main() -> int:
    """Main application entry point.
    
    Returns:
        Exit code (0 for success, 1 for error)
    """
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description="Offline AI Tool - Dictation & Document Processing",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python main.py                    # Run with default settings
    python main.py --debug            # Run with debug logging
    python main.py --config my.yaml   # Run with custom config
        """
    )
    
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging"
    )
    
    parser.add_argument(
        "--config",
        type=str,
        help="Path to custom configuration file"
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version="Offline AI Tool v1.0.0"
    )
    
    args = parser.parse_args()
    
    try:
        # Setup logging
        setup_logging(debug=args.debug)
        logger = logging.getLogger(__name__)
        
        # Print startup banner
        print("Offline AI Tool - Dictation & Document Processing")
        print("=" * 60)
        print("Starting application...")
        
        # Check dependencies
        logger.info("Checking dependencies...")
        if not check_dependencies():
            return 1
            
        # Initialize application
        logger.info("Initializing application...")
        settings, app = initialize_application(args.config)
        
        # Show startup message
        logger.info("Starting PySide6 GUI application...")
        print("Application started successfully!")
        print("PySide6 GUI window should now be visible")
        print("Running PySide6 main loop...")
        
        # Start PySide6 main loop
        exit_code = app.exec()
        logger.info("Application closed normally")
        return exit_code
        
    except KeyboardInterrupt:
        print("\nApplication interrupted by user")
        logger.info("Application interrupted by user")
        return 0
        
    except Exception as e:
        print(f"\nApplication failed to start: {e}")
        logger.error(f"Application failed to start: {e}", exc_info=True)
        
        # Try to show error to user
        try:
            from PySide6.QtWidgets import QApplication, QMessageBox
            import sys
            
            app = QApplication.instance()
            if app is None:
                app = QApplication(sys.argv)
            
            QMessageBox.critical(
                None,
                "Application Error",
                f"Failed to start Offline AI Tool:\n\n{e}\n\n"
                f"Please check the logs for more details."
            )
            
        except Exception:
            pass  # If we can't show GUI error, just exit
            
        return 1


if __name__ == "__main__":
    # Set up error handling for the main process
    try:
        exit_code = main()
        sys.exit(exit_code)
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)
