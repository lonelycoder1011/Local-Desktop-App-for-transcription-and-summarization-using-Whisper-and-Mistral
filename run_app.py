#!/usr/bin/env python3
"""
Simple Application Launcher for Offline AI Tool

This is a simplified launcher that handles import issues more gracefully.
"""

import sys
import os
from pathlib import Path

# Add the offline_ai_tool directory to Python path
project_root = Path(__file__).parent
offline_ai_tool_dir = project_root / "offline_ai_tool"
sys.path.insert(0, str(offline_ai_tool_dir))

try:
    print("🎤 Offline AI Tool - Dictation & Document Processing")
except UnicodeEncodeError:
    print("Offline AI Tool - Dictation & Document Processing")
print("=" * 60)
print("Starting application...")

try:
    print("Loading configuration...")
    from config.settings import Settings
    settings = Settings()
    print("Configuration loaded")
    
    print("Creating main window...")
    from src.gui.main_window import MainWindow
    main_window = MainWindow(settings)
    print("Main window created")
    
    print("Starting GUI...")
    root = main_window.create_window()
    main_window.update_status("Application started successfully")
    
    print("Application started successfully!")
    print("GUI window should now be visible")
    
    # Run the application
    main_window.run()
    
except ImportError as e:
    print(f"Import Error: {e}")
    print("\nMissing dependencies. Please install:")
    print("pip install tkinter pathlib")
    
    # Try to show a basic error window
    try:
        import tkinter as tk
        from tkinter import messagebox
        
        root = tk.Tk()
        root.withdraw()
        
        messagebox.showerror(
            "Import Error",
            f"Failed to import required modules:\n\n{e}\n\n"
            f"Please install the required dependencies."
        )
        
    except Exception:
        pass
        
except Exception as e:
    print(f"Application Error: {e}")
    print(f"Error type: {type(e).__name__}")
    
    # Try to show error dialog
    try:
        import tkinter as tk
        from tkinter import messagebox
        
        root = tk.Tk()
        root.withdraw()
        
        messagebox.showerror(
            "Application Error",
            f"Application failed to start:\n\n{e}\n\n"
            f"Check the console for more details."
        )
        
    except Exception:
        pass

print("\nApplication closed")
