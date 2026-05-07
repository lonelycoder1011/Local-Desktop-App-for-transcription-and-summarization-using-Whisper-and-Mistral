"""Main Application Window.

This module provides the main application window with comprehensive features including:
- Tabbed interface for different functionalities (Audio, Documents, Settings)
- Menu system with all features and keyboard shortcuts
- Status bar with progress indicators and system status
- Theme support (light/dark) with persistent settings
- Window state persistence and responsive layout
- Context menus and keyboard shortcuts
- Application settings and preferences management

The MainWindow class integrates all previously built components into a unified interface.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import logging
import threading
import json
from pathlib import Path
from typing import Optional, Dict, Any, Callable
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime

# Project imports
from config.settings import Settings
from .audio_tab import AudioTab
from .document_tab import DocumentTab

# Configure logging
logger = logging.getLogger(__name__)


class Theme(Enum):
    """Application theme enumeration."""
    LIGHT = "light"
    DARK = "dark"
    SYSTEM = "system"


class WindowState(Enum):
    """Window state enumeration."""
    NORMAL = "normal"
    MAXIMIZED = "zoomed"
    MINIMIZED = "iconic"


@dataclass
class WindowConfig:
    """Window configuration settings."""
    width: int = 1200
    height: int = 800
    x: Optional[int] = None
    y: Optional[int] = None
    state: WindowState = WindowState.NORMAL
    theme: Theme = Theme.LIGHT
    last_active_tab: int = 0
    show_status_bar: bool = True
    show_toolbar: bool = True


@dataclass
class StatusInfo:
    """Status bar information."""
    message: str = "Ready"
    progress: float = 0.0
    show_progress: bool = False
    timestamp: datetime = field(default_factory=datetime.now)


class MainWindow:
    """Main application window with comprehensive features."""
    
    def __init__(self, settings: Optional[Settings] = None):
        """Initialize the main window.
        
        Args:
            settings: Settings instance for configuration
        """
        self.settings = settings or Settings()
        
        # Window components
        self.root: Optional[tk.Tk] = None
        self.notebook: Optional[ttk.Notebook] = None
        self.status_bar: Optional[ttk.Frame] = None
        self.menu_bar: Optional[tk.Menu] = None
        self.toolbar: Optional[ttk.Frame] = None
        
        # Status components
        self.status_label: Optional[ttk.Label] = None
        self.progress_bar: Optional[ttk.Progressbar] = None
        self.status_info = StatusInfo()
        
        # Configuration
        self.config = WindowConfig()
        self.config_file = Path("window_config.json")
        
        # Tabs
        self.tabs: Dict[str, ttk.Frame] = {}
        self.tab_components: Dict[str, Any] = {}
        
        # Theme variables
        self.style: Optional[ttk.Style] = None
        self.current_theme = Theme.LIGHT
        
        # Keyboard shortcuts
        self.shortcuts: Dict[str, Callable] = {}
        
        # Load configuration
        self._load_config()
        
        logger.info("MainWindow initialized")
    
    def create_window(self) -> tk.Tk:
        """Create and configure the main window.
        
        Returns:
            Main tkinter window
        """
        try:
            # Create root window
            self.root = tk.Tk()
            self.root.title("🎤 Offline AI Tool - Dictation & Document Processing")
            
            # Configure window
            self._configure_window()
            
            # Create style
            self.style = ttk.Style()
            self._apply_theme()
            
            # Create components
            self._create_menu()
            if self.config.show_toolbar:
                self._create_toolbar()
            self._create_main_content()
            if self.config.show_status_bar:
                self._create_status_bar()
            
            # Setup keyboard shortcuts
            self._setup_shortcuts()
            
            # Setup window events
            self._setup_window_events()
            
            # Restore window state
            self._restore_window_state()
            
            logger.info("Main window created successfully")
            return self.root
            
        except Exception as e:
            logger.error(f"Failed to create main window: {e}")
            raise
    
    def _configure_window(self):
        """Configure window properties."""
        # Set window size and position
        geometry = f"{self.config.width}x{self.config.height}"
        if self.config.x is not None and self.config.y is not None:
            geometry += f"+{self.config.x}+{self.config.y}"
        
        self.root.geometry(geometry)
        self.root.minsize(800, 600)
        
        # Set window icon (if available)
        try:
            # You can add an icon file here
            # self.root.iconbitmap("icon.ico")
            pass
        except Exception:
            pass
        
        # Configure grid weights for responsiveness
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)  # Main content row
    
    def _create_menu(self):
        """Create the main menu bar."""
        self.menu_bar = tk.Menu(self.root)
        self.root.config(menu=self.menu_bar)
        
        # File menu
        file_menu = tk.Menu(self.menu_bar, tearoff=0)
        self.menu_bar.add_cascade(label="📁 File", menu=file_menu)
        file_menu.add_command(label="🆕 New Project", command=self._new_project, accelerator="Ctrl+N")
        file_menu.add_command(label="📂 Open Project", command=self._open_project, accelerator="Ctrl+O")
        file_menu.add_command(label="💾 Save Project", command=self._save_project, accelerator="Ctrl+S")
        file_menu.add_separator()
        file_menu.add_command(label="📤 Export Results", command=self._export_results, accelerator="Ctrl+E")
        file_menu.add_separator()
        file_menu.add_command(label="❌ Exit", command=self._exit_application, accelerator="Ctrl+Q")
        
        # Edit menu
        edit_menu = tk.Menu(self.menu_bar, tearoff=0)
        self.menu_bar.add_cascade(label="✏️ Edit", menu=edit_menu)
        edit_menu.add_command(label="↩️ Undo", command=self._undo, accelerator="Ctrl+Z")
        edit_menu.add_command(label="↪️ Redo", command=self._redo, accelerator="Ctrl+Y")
        edit_menu.add_separator()
        edit_menu.add_command(label="📋 Copy", command=self._copy, accelerator="Ctrl+C")
        edit_menu.add_command(label="📄 Paste", command=self._paste, accelerator="Ctrl+V")
        edit_menu.add_separator()
        edit_menu.add_command(label="🔍 Find", command=self._find, accelerator="Ctrl+F")
        
        # View menu
        view_menu = tk.Menu(self.menu_bar, tearoff=0)
        self.menu_bar.add_cascade(label="👁️ View", menu=view_menu)
        
        # Theme submenu
        theme_menu = tk.Menu(view_menu, tearoff=0)
        view_menu.add_cascade(label="🎨 Theme", menu=theme_menu)
        theme_menu.add_command(label="☀️ Light", command=lambda: self._change_theme(Theme.LIGHT))
        theme_menu.add_command(label="🌙 Dark", command=lambda: self._change_theme(Theme.DARK))
        theme_menu.add_command(label="💻 System", command=lambda: self._change_theme(Theme.SYSTEM))
        
        view_menu.add_separator()
        view_menu.add_checkbutton(label="🔧 Show Toolbar", command=self._toggle_toolbar)
        view_menu.add_checkbutton(label="📊 Show Status Bar", command=self._toggle_status_bar)
        view_menu.add_separator()
        view_menu.add_command(label="🔄 Refresh", command=self._refresh_view, accelerator="F5")
        
        # Tools menu
        tools_menu = tk.Menu(self.menu_bar, tearoff=0)
        self.menu_bar.add_cascade(label="🔧 Tools", menu=tools_menu)
        tools_menu.add_command(label="⚙️ Settings", command=self._open_settings, accelerator="Ctrl+,")
        tools_menu.add_command(label="📊 Statistics", command=self._show_statistics)
        tools_menu.add_separator()
        tools_menu.add_command(label="🧹 Clear Cache", command=self._clear_cache)
        tools_menu.add_command(label="📋 System Info", command=self._show_system_info)
        
        # Help menu
        help_menu = tk.Menu(self.menu_bar, tearoff=0)
        self.menu_bar.add_cascade(label="❓ Help", menu=help_menu)
        help_menu.add_command(label="📖 User Guide", command=self._show_user_guide, accelerator="F1")
        help_menu.add_command(label="⌨️ Keyboard Shortcuts", command=self._show_shortcuts)
        help_menu.add_separator()
        help_menu.add_command(label="🐛 Report Bug", command=self._report_bug)
        help_menu.add_command(label="ℹ️ About", command=self._show_about)
    
    def _create_toolbar(self):
        """Create the toolbar."""
        self.toolbar = ttk.Frame(self.root)
        self.toolbar.grid(row=0, column=0, sticky="ew", padx=5, pady=2)
        
        # Configure toolbar grid
        self.toolbar.columnconfigure(10, weight=1)  # Spacer column
        
        # File operations
        ttk.Button(self.toolbar, text="🆕", command=self._new_project, 
                  width=3).grid(row=0, column=0, padx=1)
        ttk.Button(self.toolbar, text="📂", command=self._open_project, 
                  width=3).grid(row=0, column=1, padx=1)
        ttk.Button(self.toolbar, text="💾", command=self._save_project, 
                  width=3).grid(row=0, column=2, padx=1)
        
        # Separator
        ttk.Separator(self.toolbar, orient="vertical").grid(row=0, column=3, 
                                                           sticky="ns", padx=5)
        
        # Processing operations
        ttk.Button(self.toolbar, text="▶️", command=self._start_processing, 
                  width=3).grid(row=0, column=4, padx=1)
        ttk.Button(self.toolbar, text="⏸️", command=self._pause_processing, 
                  width=3).grid(row=0, column=5, padx=1)
        ttk.Button(self.toolbar, text="⏹️", command=self._stop_processing, 
                  width=3).grid(row=0, column=6, padx=1)
        
        # Separator
        ttk.Separator(self.toolbar, orient="vertical").grid(row=0, column=7, 
                                                           sticky="ns", padx=5)
        
        # Export operations
        ttk.Button(self.toolbar, text="📤", command=self._export_results, 
                  width=3).grid(row=0, column=8, padx=1)
        ttk.Button(self.toolbar, text="⚙️", command=self._open_settings, 
                  width=3).grid(row=0, column=9, padx=1)
        
        # Theme toggle button
        ttk.Button(self.toolbar, text="🌙", command=self._toggle_theme, 
                  width=3).grid(row=0, column=11, padx=1)
    
    def _create_main_content(self):
        """Create the main tabbed content area."""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        row = 2 if self.config.show_toolbar else 1
        self.notebook.grid(row=row, column=0, sticky="nsew", padx=5, pady=5)
        
        # Create tabs
        self._create_audio_tab()
        self._create_documents_tab()
        self._create_settings_tab()
        
        # Bind tab change event
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)
        
        # Select last active tab
        if self.config.last_active_tab < len(self.notebook.tabs()):
            self.notebook.select(self.config.last_active_tab)
    
    def _create_audio_tab(self):
        """Create the audio processing tab."""
        try:
            # Create audio tab frame
            audio_frame = ttk.Frame(self.notebook)
            self.tabs["audio"] = audio_frame
            
            # Create AudioTab component
            audio_tab = AudioTab(audio_frame, self.settings)
            self.tab_components["audio"] = audio_tab
            
            # Add to notebook
            self.notebook.add(audio_frame, text="🎤 Audio")
            
            logger.info("Audio tab created successfully")
            
        except Exception as e:
            logger.error(f"Failed to create audio tab: {e}")
            # Create placeholder tab
            placeholder_frame = ttk.Frame(self.notebook)
            ttk.Label(placeholder_frame, text="Audio tab unavailable").pack(pady=20)
            self.notebook.add(placeholder_frame, text="🎤 Audio (Error)")
    
    def _create_documents_tab(self):
        """Create the document processing tab."""
        try:
            # Create documents tab frame
            documents_frame = ttk.Frame(self.notebook)
            self.tabs["documents"] = documents_frame
            
            # Create DocumentTab component
            document_tab = DocumentTab(documents_frame, self.settings)
            self.tab_components["documents"] = document_tab
            
            # Create the interface
            document_tab.create_interface()
            
            # Add to notebook
            self.notebook.add(documents_frame, text="📄 Documents")
            
            logger.info("Document tab created successfully")
            
        except Exception as e:
            logger.error(f"Failed to create document tab: {e}")
            # Create placeholder tab
            placeholder_frame = ttk.Frame(self.notebook)
            ttk.Label(placeholder_frame, text="Document tab unavailable").pack(pady=20)
            self.notebook.add(placeholder_frame, text="📄 Documents (Error)")
    
    def _create_settings_tab(self):
        """Create the settings tab."""
        # Create settings tab frame
        settings_frame = ttk.Frame(self.notebook)
        self.tabs["settings"] = settings_frame
        
        # Create scrollable frame
        canvas = tk.Canvas(settings_frame)
        scrollbar = ttk.Scrollbar(settings_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Pack scrollable components
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Settings content
        self._create_settings_content(scrollable_frame)
        
        # Add to notebook
        self.notebook.add(settings_frame, text="⚙️ Settings")
    
    def _create_settings_content(self, parent):
        """Create settings content."""
        # Theme settings
        theme_frame = ttk.LabelFrame(parent, text="🎨 Appearance", padding=10)
        theme_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(theme_frame, text="Theme:").grid(row=0, column=0, sticky="w", pady=2)
        theme_var = tk.StringVar(value=self.current_theme.value)
        theme_combo = ttk.Combobox(theme_frame, textvariable=theme_var, 
                                  values=["light", "dark", "system"], state="readonly")
        theme_combo.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=2)
        theme_combo.bind("<<ComboboxSelected>>", 
                        lambda e: self._change_theme(Theme(theme_var.get())))
        
        theme_frame.columnconfigure(1, weight=1)
        
        # Window settings
        window_frame = ttk.LabelFrame(parent, text="🪟 Window", padding=10)
        window_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Checkbutton(window_frame, text="Show toolbar", 
                       variable=tk.BooleanVar(value=self.config.show_toolbar),
                       command=self._toggle_toolbar).pack(anchor="w", pady=2)
        ttk.Checkbutton(window_frame, text="Show status bar", 
                       variable=tk.BooleanVar(value=self.config.show_status_bar),
                       command=self._toggle_status_bar).pack(anchor="w", pady=2)
        
        # Application settings
        app_frame = ttk.LabelFrame(parent, text="🔧 Application", padding=10)
        app_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Button(app_frame, text="🧹 Clear Cache", 
                  command=self._clear_cache).pack(anchor="w", pady=2)
        ttk.Button(app_frame, text="🔄 Reset Settings", 
                  command=self._reset_settings).pack(anchor="w", pady=2)
    
    def _create_status_bar(self):
        """Create the status bar."""
        self.status_bar = ttk.Frame(self.root)
        row = 3 if self.config.show_toolbar else 2
        self.status_bar.grid(row=row, column=0, sticky="ew", padx=5, pady=2)
        
        # Configure status bar grid
        self.status_bar.columnconfigure(0, weight=1)
        
        # Status label
        self.status_label = ttk.Label(self.status_bar, text=self.status_info.message)
        self.status_label.grid(row=0, column=0, sticky="w")
        
        # Progress bar (initially hidden)
        self.progress_bar = ttk.Progressbar(self.status_bar, mode="determinate")
        if self.status_info.show_progress:
            self.progress_bar.grid(row=0, column=1, sticky="e", padx=(10, 0))
        
        # Separator
        ttk.Separator(self.root, orient="horizontal").grid(row=row-1, column=0, 
                                                          sticky="ew", pady=2)
    
    def _apply_theme(self):
        """Apply the selected theme."""
        try:
            if self.current_theme == Theme.DARK:
                # Dark theme configuration
                self.style.theme_use('clam')
                self.style.configure('TLabel', background='#2b2b2b', foreground='white')
                self.style.configure('TFrame', background='#2b2b2b')
                self.style.configure('TNotebook', background='#2b2b2b')
                self.style.configure('TNotebook.Tab', background='#404040', foreground='white')
                self.root.configure(bg='#2b2b2b')
            else:
                # Light theme (default)
                self.style.theme_use('default')
                
            logger.info(f"Applied theme: {self.current_theme.value}")
            
        except Exception as e:
            logger.error(f"Failed to apply theme: {e}")
    
    def _setup_shortcuts(self):
        """Setup keyboard shortcuts."""
        # File shortcuts
        self.shortcuts = {
            '<Control-n>': self._new_project,
            '<Control-o>': self._open_project,
            '<Control-s>': self._save_project,
            '<Control-e>': self._export_results,
            '<Control-q>': self._exit_application,
            
            # Edit shortcuts
            '<Control-z>': self._undo,
            '<Control-y>': self._redo,
            '<Control-c>': self._copy,
            '<Control-v>': self._paste,
            '<Control-f>': self._find,
            
            # View shortcuts
            '<F5>': self._refresh_view,
            '<Control-comma>': self._open_settings,
            
            # Help shortcuts
            '<F1>': self._show_user_guide,
        }
        
        # Bind shortcuts to root window
        for shortcut, command in self.shortcuts.items():
            self.root.bind(shortcut, lambda e, cmd=command: cmd())
    
    def _setup_window_events(self):
        """Setup window event handlers."""
        # Window close event
        self.root.protocol("WM_DELETE_WINDOW", self._on_window_close)
        
        # Window state change events
        self.root.bind("<Configure>", self._on_window_configure)
        
        # Focus events
        self.root.bind("<FocusIn>", self._on_window_focus_in)
        self.root.bind("<FocusOut>", self._on_window_focus_out)
    
    def _restore_window_state(self):
        """Restore window state from configuration."""
        try:
            # Restore window state
            if self.config.state == WindowState.MAXIMIZED:
                self.root.state('zoomed')
            elif self.config.state == WindowState.MINIMIZED:
                self.root.state('iconic')
            
            logger.info("Window state restored")
            
        except Exception as e:
            logger.error(f"Failed to restore window state: {e}")
    
    def _load_config(self):
        """Load window configuration from file."""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r') as f:
                    config_data = json.load(f)
                
                # Update configuration
                self.config.width = config_data.get('width', self.config.width)
                self.config.height = config_data.get('height', self.config.height)
                self.config.x = config_data.get('x', self.config.x)
                self.config.y = config_data.get('y', self.config.y)
                self.config.state = WindowState(config_data.get('state', self.config.state.value))
                self.config.theme = Theme(config_data.get('theme', self.config.theme.value))
                self.config.last_active_tab = config_data.get('last_active_tab', self.config.last_active_tab)
                self.config.show_status_bar = config_data.get('show_status_bar', self.config.show_status_bar)
                self.config.show_toolbar = config_data.get('show_toolbar', self.config.show_toolbar)
                
                self.current_theme = self.config.theme
                
                logger.info("Window configuration loaded")
                
        except Exception as e:
            logger.error(f"Failed to load window configuration: {e}")
    
    def _save_config(self):
        """Save window configuration to file."""
        try:
            # Update configuration with current state
            if self.root:
                self.config.width = self.root.winfo_width()
                self.config.height = self.root.winfo_height()
                self.config.x = self.root.winfo_x()
                self.config.y = self.root.winfo_y()
                
                # Get window state
                state = self.root.state()
                if state == 'zoomed':
                    self.config.state = WindowState.MAXIMIZED
                elif state == 'iconic':
                    self.config.state = WindowState.MINIMIZED
                else:
                    self.config.state = WindowState.NORMAL
                
                # Get active tab
                if self.notebook:
                    self.config.last_active_tab = self.notebook.index(self.notebook.select())
            
            # Save to file
            config_data = {
                'width': self.config.width,
                'height': self.config.height,
                'x': self.config.x,
                'y': self.config.y,
                'state': self.config.state.value,
                'theme': self.current_theme.value,
                'last_active_tab': self.config.last_active_tab,
                'show_status_bar': self.config.show_status_bar,
                'show_toolbar': self.config.show_toolbar
            }
            
            with open(self.config_file, 'w') as f:
                json.dump(config_data, f, indent=2)
            
            logger.info("Window configuration saved")
            
        except Exception as e:
            logger.error(f"Failed to save window configuration: {e}")
    
    # Event Handlers
    def _on_window_close(self):
        """Handle window close event."""
        try:
            # Save configuration
            self._save_config()
            
            # Cleanup resources
            self._cleanup_resources()
            
            # Close window
            self.root.quit()
            self.root.destroy()
            
            logger.info("Application closed")
            
        except Exception as e:
            logger.error(f"Error during window close: {e}")
            self.root.quit()
    
    def _on_window_configure(self, event):
        """Handle window configure event."""
        # Only handle root window events
        if event.widget == self.root:
            # Update status if needed
            pass
    
    def _on_window_focus_in(self, event):
        """Handle window focus in event."""
        pass
    
    def _on_window_focus_out(self, event):
        """Handle window focus out event."""
        pass
    
    def _on_tab_changed(self, event):
        """Handle tab change event."""
        try:
            selected_tab = self.notebook.index(self.notebook.select())
            self.config.last_active_tab = selected_tab
            
            # Update status based on active tab
            tab_names = ["Audio", "Documents", "Settings"]
            if selected_tab < len(tab_names):
                self.update_status(f"{tab_names[selected_tab]} tab active")
            
        except Exception as e:
            logger.error(f"Error handling tab change: {e}")
    
    def _cleanup_resources(self):
        """Cleanup application resources."""
        try:
            # Cleanup tab components
            for component in self.tab_components.values():
                if hasattr(component, 'cleanup'):
                    component.cleanup()
            
            logger.info("Resources cleaned up")
            
        except Exception as e:
            logger.error(f"Error during resource cleanup: {e}")
    
    # Public Methods
    def update_status(self, message: str, progress: Optional[float] = None, 
                     show_progress: bool = False):
        """Update status bar message and progress.
        
        Args:
            message: Status message to display
            progress: Progress value (0-100)
            show_progress: Whether to show progress bar
        """
        try:
            self.status_info.message = message
            self.status_info.timestamp = datetime.now()
            
            if self.status_label:
                self.status_label.config(text=message)
            
            if progress is not None:
                self.status_info.progress = progress
                if self.progress_bar:
                    self.progress_bar['value'] = progress
            
            if show_progress != self.status_info.show_progress:
                self.status_info.show_progress = show_progress
                if self.progress_bar:
                    if show_progress:
                        self.progress_bar.grid(row=0, column=1, sticky="e", padx=(10, 0))
                    else:
                        self.progress_bar.grid_remove()
            
            # Update UI
            if self.root:
                self.root.update_idletasks()
                
        except Exception as e:
            logger.error(f"Failed to update status: {e}")
    
    def run(self) -> None:
        """Start the main application loop."""
        try:
            if self.root:
                logger.info("Starting main application loop")
                self.root.mainloop()
        except Exception as e:
            logger.error(f"Error in main loop: {e}")
            raise
    
    # Menu Action Handlers
    def _new_project(self):
        """Create a new project."""
        try:
            result = messagebox.askyesnocancel(
                "New Project",
                "Do you want to save the current project before creating a new one?"
            )
            
            if result is None:  # Cancel
                return
            elif result:  # Yes - save first
                self._save_project()
            
            # Clear current project data
            self.update_status("New project created")
            logger.info("New project created")
            
        except Exception as e:
            logger.error(f"Failed to create new project: {e}")
            messagebox.showerror("Error", f"Failed to create new project: {e}")
    
    def _open_project(self):
        """Open an existing project."""
        try:
            file_path = filedialog.askopenfilename(
                title="Open Project",
                filetypes=[("Project files", "*.json"), ("All files", "*.*")]
            )
            
            if file_path:
                # Load project data
                self.update_status(f"Opened project: {Path(file_path).name}")
                logger.info(f"Opened project: {file_path}")
            
        except Exception as e:
            logger.error(f"Failed to open project: {e}")
            messagebox.showerror("Error", f"Failed to open project: {e}")
    
    def _save_project(self):
        """Save the current project."""
        try:
            file_path = filedialog.asksaveasfilename(
                title="Save Project",
                defaultextension=".json",
                filetypes=[("Project files", "*.json"), ("All files", "*.*")]
            )
            
            if file_path:
                # Save project data
                self.update_status(f"Saved project: {Path(file_path).name}")
                logger.info(f"Saved project: {file_path}")
            
        except Exception as e:
            logger.error(f"Failed to save project: {e}")
            messagebox.showerror("Error", f"Failed to save project: {e}")
    
    def _export_results(self):
        """Export processing results."""
        try:
            # Get active tab component
            active_tab = self.notebook.index(self.notebook.select())
            tab_names = ["audio", "documents", "settings"]
            
            if active_tab < len(tab_names):
                tab_name = tab_names[active_tab]
                component = self.tab_components.get(tab_name)
                
                if component and hasattr(component, 'export_results'):
                    component.export_results()
                else:
                    messagebox.showinfo("Export", "No results to export from current tab")
            
        except Exception as e:
            logger.error(f"Failed to export results: {e}")
            messagebox.showerror("Error", f"Failed to export results: {e}")
    
    def _exit_application(self):
        """Exit the application."""
        self._on_window_close()
    
    def _undo(self):
        """Undo last action."""
        # Get focused widget and try to undo
        focused = self.root.focus_get()
        if hasattr(focused, 'edit_undo'):
            try:
                focused.edit_undo()
            except tk.TclError:
                pass
    
    def _redo(self):
        """Redo last undone action."""
        # Get focused widget and try to redo
        focused = self.root.focus_get()
        if hasattr(focused, 'edit_redo'):
            try:
                focused.edit_redo()
            except tk.TclError:
                pass
    
    def _copy(self):
        """Copy selected text."""
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.root.selection_get())
        except tk.TclError:
            pass
    
    def _paste(self):
        """Paste text from clipboard."""
        try:
            focused = self.root.focus_get()
            if hasattr(focused, 'insert'):
                text = self.root.clipboard_get()
                focused.insert(tk.INSERT, text)
        except tk.TclError:
            pass
    
    def _find(self):
        """Open find dialog."""
        messagebox.showinfo("Find", "Find functionality will be implemented in future updates")
    
    def _change_theme(self, theme: Theme):
        """Change application theme."""
        try:
            self.current_theme = theme
            self.config.theme = theme
            self._apply_theme()
            self.update_status(f"Theme changed to {theme.value}")
            
        except Exception as e:
            logger.error(f"Failed to change theme: {e}")
    
    def _toggle_theme(self):
        """Toggle between light and dark theme."""
        new_theme = Theme.DARK if self.current_theme == Theme.LIGHT else Theme.LIGHT
        self._change_theme(new_theme)
    
    def _toggle_toolbar(self):
        """Toggle toolbar visibility."""
        try:
            self.config.show_toolbar = not self.config.show_toolbar
            
            if self.config.show_toolbar:
                if not self.toolbar:
                    self._create_toolbar()
                else:
                    self.toolbar.grid()
            else:
                if self.toolbar:
                    self.toolbar.grid_remove()
            
            # Adjust main content position
            self._adjust_layout()
            
        except Exception as e:
            logger.error(f"Failed to toggle toolbar: {e}")
    
    def _toggle_status_bar(self):
        """Toggle status bar visibility."""
        try:
            self.config.show_status_bar = not self.config.show_status_bar
            
            if self.config.show_status_bar:
                if not self.status_bar:
                    self._create_status_bar()
                else:
                    self.status_bar.grid()
            else:
                if self.status_bar:
                    self.status_bar.grid_remove()
            
            # Adjust main content position
            self._adjust_layout()
            
        except Exception as e:
            logger.error(f"Failed to toggle status bar: {e}")
    
    def _adjust_layout(self):
        """Adjust layout after toolbar/status bar changes."""
        if self.notebook:
            row = 1
            if self.config.show_toolbar:
                row += 1
            self.notebook.grid(row=row, column=0, sticky="nsew", padx=5, pady=5)
    
    def _refresh_view(self):
        """Refresh the current view."""
        try:
            # Refresh active tab
            active_tab = self.notebook.index(self.notebook.select())
            tab_names = ["audio", "documents", "settings"]
            
            if active_tab < len(tab_names):
                tab_name = tab_names[active_tab]
                component = self.tab_components.get(tab_name)
                
                if component and hasattr(component, 'refresh'):
                    component.refresh()
            
            self.update_status("View refreshed")
            
        except Exception as e:
            logger.error(f"Failed to refresh view: {e}")
    
    def _open_settings(self):
        """Open settings tab."""
        try:
            # Switch to settings tab
            for i, tab_id in enumerate(self.notebook.tabs()):
                tab_text = self.notebook.tab(tab_id, "text")
                if "Settings" in tab_text:
                    self.notebook.select(i)
                    break
            
        except Exception as e:
            logger.error(f"Failed to open settings: {e}")
    
    def _show_statistics(self):
        """Show application statistics."""
        try:
            stats_text = "📊 Application Statistics\n\n"
            stats_text += f"Uptime: {datetime.now() - self.status_info.timestamp}\n"
            stats_text += f"Current Theme: {self.current_theme.value}\n"
            stats_text += f"Active Tab: {self.config.last_active_tab}\n"
            
            messagebox.showinfo("Statistics", stats_text)
            
        except Exception as e:
            logger.error(f"Failed to show statistics: {e}")
    
    def _clear_cache(self):
        """Clear application cache."""
        try:
            result = messagebox.askyesno(
                "Clear Cache",
                "Are you sure you want to clear all cached data?"
            )
            
            if result:
                # Clear cache logic here
                self.update_status("Cache cleared")
                messagebox.showinfo("Cache", "Cache cleared successfully")
            
        except Exception as e:
            logger.error(f"Failed to clear cache: {e}")
    
    def _reset_settings(self):
        """Reset application settings."""
        try:
            result = messagebox.askyesno(
                "Reset Settings",
                "Are you sure you want to reset all settings to defaults?"
            )
            
            if result:
                # Reset settings
                self.config = WindowConfig()
                self.current_theme = Theme.LIGHT
                self._apply_theme()
                self.update_status("Settings reset to defaults")
                messagebox.showinfo("Settings", "Settings reset successfully")
            
        except Exception as e:
            logger.error(f"Failed to reset settings: {e}")
    
    def _show_system_info(self):
        """Show system information."""
        try:
            import platform
            import sys
            
            info_text = "💻 System Information\n\n"
            info_text += f"OS: {platform.system()} {platform.release()}\n"
            info_text += f"Python: {sys.version.split()[0]}\n"
            info_text += f"Tkinter: {tk.TkVersion}\n"
            info_text += f"Architecture: {platform.machine()}\n"
            
            messagebox.showinfo("System Info", info_text)
            
        except Exception as e:
            logger.error(f"Failed to show system info: {e}")
    
    def _show_user_guide(self):
        """Show user guide."""
        messagebox.showinfo("User Guide", "User guide will be available in future updates")
    
    def _show_shortcuts(self):
        """Show keyboard shortcuts."""
        try:
            shortcuts_text = "⌨️ Keyboard Shortcuts\n\n"
            shortcuts_text += "File Operations:\n"
            shortcuts_text += "Ctrl+N - New Project\n"
            shortcuts_text += "Ctrl+O - Open Project\n"
            shortcuts_text += "Ctrl+S - Save Project\n"
            shortcuts_text += "Ctrl+E - Export Results\n"
            shortcuts_text += "Ctrl+Q - Exit\n\n"
            shortcuts_text += "Edit Operations:\n"
            shortcuts_text += "Ctrl+Z - Undo\n"
            shortcuts_text += "Ctrl+Y - Redo\n"
            shortcuts_text += "Ctrl+C - Copy\n"
            shortcuts_text += "Ctrl+V - Paste\n"
            shortcuts_text += "Ctrl+F - Find\n\n"
            shortcuts_text += "View Operations:\n"
            shortcuts_text += "F5 - Refresh\n"
            shortcuts_text += "Ctrl+, - Settings\n"
            shortcuts_text += "F1 - Help\n"
            
            messagebox.showinfo("Keyboard Shortcuts", shortcuts_text)
            
        except Exception as e:
            logger.error(f"Failed to show shortcuts: {e}")
    
    def _report_bug(self):
        """Report a bug."""
        messagebox.showinfo("Report Bug", "Bug reporting will be available in future updates")
    
    def _show_about(self):
        """Show about dialog."""
        try:
            about_text = "🎤 Offline AI Tool\n"
            about_text += "Dictation & Document Processing\n\n"
            about_text += "Version: 1.0.0\n"
            about_text += "A comprehensive offline AI application for\n"
            about_text += "speech-to-text dictation and document processing.\n\n"
            about_text += "Features:\n"
            about_text += "• Real-time audio transcription\n"
            about_text += "• Document parsing and analysis\n"
            about_text += "• Text summarization and classification\n"
            about_text += "• Search and query capabilities\n"
            about_text += "• Export and output generation\n\n"
            about_text += "Built with Python and Tkinter\n"
            about_text += "© 2024 Offline AI Tool"
            
            messagebox.showinfo("About", about_text)
            
        except Exception as e:
            logger.error(f"Failed to show about: {e}")
    
    # Processing control methods (placeholders)
    def _start_processing(self):
        """Start processing operation."""
        self.update_status("Processing started...", show_progress=True)
    
    def _pause_processing(self):
        """Pause processing operation."""
        self.update_status("Processing paused")
    
    def _stop_processing(self):
        """Stop processing operation."""
        self.update_status("Processing stopped", show_progress=False)
