#!/usr/bin/env python3
"""
Test runner for the GUI application
"""

import sys
from pathlib import Path

# Add project path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

try:
    from gui_main import main
    
    if __name__ == "__main__":
        print("Starting Offline AI Tool GUI...")
        main()
        
except Exception as e:
    print(f"Failed to start GUI: {e}")
    import traceback
    traceback.print_exc()
