#!/usr/bin/env python3
"""
Offline AI Tool - Application Launcher
Launch the PySide6 GUI with proper backend integration
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Launch the GUI application directly
if __name__ == "__main__":
    try:
        print("=" * 60)
        print("Offline AI Tool - Dictation & Document Processing")
        print("=" * 60)
        print("Loading application...")
        
        # Import and run the PySide6 GUI
        from gui_main import main
        
        print("Starting GUI application...")
        sys.exit(main())
        
    except ImportError as e:
        print(f"\nError: Missing dependencies - {e}")
        print("\nPlease install required packages:")
        print("  pip install -r requirements.txt")
        sys.exit(1)
    except Exception as e:
        print(f"\nFatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
