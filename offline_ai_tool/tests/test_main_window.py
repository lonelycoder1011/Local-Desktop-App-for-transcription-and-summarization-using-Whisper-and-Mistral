"""Comprehensive unit tests for Main Application Window.

This module tests all aspects of the main application window including:
- Window initialization and configuration
- Menu system and keyboard shortcuts
- Tabbed interface and tab switching
- Status bar and progress indicators
- Theme support and window state persistence
- Layout responsiveness and UI components
"""

import unittest
from unittest.mock import Mock, patch, MagicMock, call
import tkinter as tk
from tkinter import ttk
import json
import tempfile
from pathlib import Path
from datetime import datetime

# Test imports
from src.gui.main_window import (
    MainWindow,
    Theme,
    WindowState,
    WindowConfig,
    StatusInfo
)
from config.settings import Settings


class TestThemeEnum(unittest.TestCase):
    """Test Theme enumeration."""
    
    def test_theme_values(self):
        """Test theme enumeration values."""
        self.assertEqual(Theme.LIGHT.value, "light")
        self.assertEqual(Theme.DARK.value, "dark")
        self.assertEqual(Theme.SYSTEM.value, "system")


class TestWindowStateEnum(unittest.TestCase):
    """Test WindowState enumeration."""
    
    def test_window_state_values(self):
        """Test window state enumeration values."""
        self.assertEqual(WindowState.NORMAL.value, "normal")
        self.assertEqual(WindowState.MAXIMIZED.value, "zoomed")
        self.assertEqual(WindowState.MINIMIZED.value, "iconic")


class TestWindowConfig(unittest.TestCase):
    """Test WindowConfig data class."""
    
    def test_default_values(self):
        """Test default configuration values."""
        config = WindowConfig()
        
        self.assertEqual(config.width, 1200)
        self.assertEqual(config.height, 800)
        self.assertIsNone(config.x)
        self.assertIsNone(config.y)
        self.assertEqual(config.state, WindowState.NORMAL)
        self.assertEqual(config.theme, Theme.LIGHT)
        self.assertEqual(config.last_active_tab, 0)
        self.assertTrue(config.show_status_bar)
        self.assertTrue(config.show_toolbar)
    
    def test_custom_values(self):
        """Test custom configuration values."""
        config = WindowConfig(
            width=1600,
            height=900,
            x=100,
            y=50,
            state=WindowState.MAXIMIZED,
            theme=Theme.DARK,
            last_active_tab=1,
            show_status_bar=False,
            show_toolbar=False
        )
        
        self.assertEqual(config.width, 1600)
        self.assertEqual(config.height, 900)
        self.assertEqual(config.x, 100)
        self.assertEqual(config.y, 50)
        self.assertEqual(config.state, WindowState.MAXIMIZED)
        self.assertEqual(config.theme, Theme.DARK)
        self.assertEqual(config.last_active_tab, 1)
        self.assertFalse(config.show_status_bar)
        self.assertFalse(config.show_toolbar)


class TestStatusInfo(unittest.TestCase):
    """Test StatusInfo data class."""
    
    def test_default_values(self):
        """Test default status info values."""
        status = StatusInfo()
        
        self.assertEqual(status.message, "Ready")
        self.assertEqual(status.progress, 0.0)
        self.assertFalse(status.show_progress)
        self.assertIsInstance(status.timestamp, datetime)
    
    def test_custom_values(self):
        """Test custom status info values."""
        timestamp = datetime.now()
        status = StatusInfo(
            message="Processing...",
            progress=50.0,
            show_progress=True,
            timestamp=timestamp
        )
        
        self.assertEqual(status.message, "Processing...")
        self.assertEqual(status.progress, 50.0)
        self.assertTrue(status.show_progress)
        self.assertEqual(status.timestamp, timestamp)


class TestMainWindow(unittest.TestCase):
    """Test MainWindow class."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create mock settings
        self.mock_settings = Mock(spec=Settings)
        
        # Create temporary directory for config files
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        # Patch tkinter to avoid actual GUI creation during tests
        self.tk_patcher = patch('tkinter.Tk')
        self.mock_tk = self.tk_patcher.start()
        
        self.ttk_patcher = patch('tkinter.ttk')
        self.mock_ttk = self.ttk_patcher.start()
        
        # Create main window instance
        self.main_window = MainWindow(self.mock_settings)
        
        # Override config file path to use temp directory
        self.main_window.config_file = self.temp_path / "test_config.json"
    
    def tearDown(self):
        """Clean up test fixtures."""
        # Stop patches
        self.tk_patcher.stop()
        self.ttk_patcher.stop()
        
        # Clean up temporary files
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_initialization(self):
        """Test main window initialization."""
        # Test default initialization
        window = MainWindow()
        
        self.assertIsNotNone(window.settings)
        self.assertIsInstance(window.config, WindowConfig)
        self.assertIsInstance(window.status_info, StatusInfo)
        self.assertEqual(window.current_theme, Theme.LIGHT)
        self.assertIsInstance(window.tabs, dict)
        self.assertIsInstance(window.tab_components, dict)
        self.assertIsInstance(window.shortcuts, dict)
    
    def test_initialization_with_settings(self):
        """Test initialization with custom settings."""
        self.assertEqual(self.main_window.settings, self.mock_settings)
        self.assertIsNotNone(self.main_window.config)
        self.assertIsNotNone(self.main_window.status_info)
    
    @patch('src.gui.main_window.logger')
    def test_config_loading(self, mock_logger):
        """Test configuration loading from file."""
        # Create test config file
        config_data = {
            'width': 1600,
            'height': 900,
            'x': 100,
            'y': 50,
            'state': 'maximized',
            'theme': 'dark',
            'last_active_tab': 2,
            'show_status_bar': False,
            'show_toolbar': True
        }
        
        with open(self.main_window.config_file, 'w') as f:
            json.dump(config_data, f)
        
        # Create new window to test loading
        window = MainWindow(self.mock_settings)
        window.config_file = self.main_window.config_file
        window._load_config()
        
        # Verify loaded configuration
        self.assertEqual(window.config.width, 1600)
        self.assertEqual(window.config.height, 900)
        self.assertEqual(window.config.x, 100)
        self.assertEqual(window.config.y, 50)
        self.assertEqual(window.config.state, WindowState.MAXIMIZED)
        self.assertEqual(window.config.theme, Theme.DARK)
        self.assertEqual(window.config.last_active_tab, 2)
        self.assertFalse(window.config.show_status_bar)
        self.assertTrue(window.config.show_toolbar)
        
        mock_logger.info.assert_called_with("Window configuration loaded")
    
    @patch('src.gui.main_window.logger')
    def test_config_loading_missing_file(self, mock_logger):
        """Test configuration loading with missing file."""
        # Ensure config file doesn't exist
        if self.main_window.config_file.exists():
            self.main_window.config_file.unlink()
        
        # Load config should not fail
        self.main_window._load_config()
        
        # Should use default values
        self.assertEqual(self.main_window.config.width, 1200)
        self.assertEqual(self.main_window.config.height, 800)
    
    @patch('src.gui.main_window.logger')
    def test_config_saving(self, mock_logger):
        """Test configuration saving to file."""
        # Set up mock root window
        mock_root = Mock()
        mock_root.winfo_width.return_value = 1400
        mock_root.winfo_height.return_value = 800
        mock_root.winfo_x.return_value = 200
        mock_root.winfo_y.return_value = 100
        mock_root.state.return_value = 'normal'
        
        # Set up mock notebook
        mock_notebook = Mock()
        mock_notebook.select.return_value = "tab1"
        mock_notebook.index.return_value = 1
        
        self.main_window.root = mock_root
        self.main_window.notebook = mock_notebook
        
        # Save configuration
        self.main_window._save_config()
        
        # Verify file was created
        self.assertTrue(self.main_window.config_file.exists())
        
        # Verify saved data
        with open(self.main_window.config_file, 'r') as f:
            saved_data = json.load(f)
        
        self.assertEqual(saved_data['width'], 1400)
        self.assertEqual(saved_data['height'], 800)
        self.assertEqual(saved_data['x'], 200)
        self.assertEqual(saved_data['y'], 100)
        self.assertEqual(saved_data['state'], 'normal')
        self.assertEqual(saved_data['last_active_tab'], 1)
        
        mock_logger.info.assert_called_with("Window configuration saved")
    
    @patch('src.gui.main_window.MainWindow._create_menu')
    @patch('src.gui.main_window.MainWindow._create_toolbar')
    @patch('src.gui.main_window.MainWindow._create_main_content')
    @patch('src.gui.main_window.MainWindow._create_status_bar')
    @patch('src.gui.main_window.MainWindow._setup_shortcuts')
    @patch('src.gui.main_window.MainWindow._setup_window_events')
    @patch('src.gui.main_window.MainWindow._restore_window_state')
    @patch('src.gui.main_window.MainWindow._configure_window')
    @patch('src.gui.main_window.MainWindow._apply_theme')
    def test_create_window(self, mock_apply_theme, mock_configure, mock_restore,
                          mock_setup_events, mock_setup_shortcuts, mock_status_bar,
                          mock_main_content, mock_toolbar, mock_menu):
        """Test window creation process."""
        # Mock tkinter components
        mock_root = Mock()
        mock_style = Mock()
        
        with patch('tkinter.Tk', return_value=mock_root), \
             patch('tkinter.ttk.Style', return_value=mock_style):
            
            result = self.main_window.create_window()
            
            # Verify window was created
            self.assertEqual(result, mock_root)
            self.assertEqual(self.main_window.root, mock_root)
            self.assertEqual(self.main_window.style, mock_style)
            
            # Verify all setup methods were called
            mock_configure.assert_called_once()
            mock_apply_theme.assert_called_once()
            mock_menu.assert_called_once()
            mock_main_content.assert_called_once()
            mock_setup_shortcuts.assert_called_once()
            mock_setup_events.assert_called_once()
            mock_restore.assert_called_once()
            
            # Verify title was set
            mock_root.title.assert_called_with("🎤 Offline AI Tool - Dictation & Document Processing")
    
    def test_window_configuration(self):
        """Test window configuration setup."""
        mock_root = Mock()
        self.main_window.root = mock_root
        
        # Test configuration
        self.main_window._configure_window()
        
        # Verify geometry was set
        expected_geometry = f"{self.main_window.config.width}x{self.main_window.config.height}"
        mock_root.geometry.assert_called_with(expected_geometry)
        
        # Verify minimum size was set
        mock_root.minsize.assert_called_with(800, 600)
        
        # Verify grid configuration
        mock_root.columnconfigure.assert_called_with(0, weight=1)
        mock_root.rowconfigure.assert_called_with(1, weight=1)
    
    def test_theme_application(self):
        """Test theme application."""
        mock_style = Mock()
        self.main_window.style = mock_style
        self.main_window.root = Mock()
        
        # Test light theme
        self.main_window.current_theme = Theme.LIGHT
        self.main_window._apply_theme()
        mock_style.theme_use.assert_called_with('default')
        
        # Test dark theme
        self.main_window.current_theme = Theme.DARK
        self.main_window._apply_theme()
        mock_style.theme_use.assert_called_with('clam')
        
        # Verify dark theme styles were configured
        expected_calls = [
            call('TLabel', background='#2b2b2b', foreground='white'),
            call('TFrame', background='#2b2b2b'),
            call('TNotebook', background='#2b2b2b'),
            call('TNotebook.Tab', background='#404040', foreground='white')
        ]
        
        for expected_call in expected_calls:
            self.assertIn(expected_call, mock_style.configure.call_args_list)
    
    def test_status_update(self):
        """Test status bar updates."""
        # Set up mock components
        mock_label = Mock()
        mock_progress = Mock()
        mock_root = Mock()
        
        self.main_window.status_label = mock_label
        self.main_window.progress_bar = mock_progress
        self.main_window.root = mock_root
        
        # Test basic status update
        self.main_window.update_status("Test message")
        
        mock_label.config.assert_called_with(text="Test message")
        self.assertEqual(self.main_window.status_info.message, "Test message")
        
        # Test status update with progress
        self.main_window.update_status("Processing...", progress=50.0, show_progress=True)
        
        mock_label.config.assert_called_with(text="Processing...")
        mock_progress.__setitem__.assert_called_with('value', 50.0)
        mock_progress.grid.assert_called()
        
        # Test hiding progress
        self.main_window.update_status("Complete", show_progress=False)
        mock_progress.grid_remove.assert_called()
    
    def test_theme_change(self):
        """Test theme changing functionality."""
        mock_style = Mock()
        self.main_window.style = mock_style
        self.main_window.root = Mock()
        
        # Test changing to dark theme
        self.main_window._change_theme(Theme.DARK)
        
        self.assertEqual(self.main_window.current_theme, Theme.DARK)
        self.assertEqual(self.main_window.config.theme, Theme.DARK)
        mock_style.theme_use.assert_called_with('clam')
    
    def test_theme_toggle(self):
        """Test theme toggling functionality."""
        mock_style = Mock()
        self.main_window.style = mock_style
        self.main_window.root = Mock()
        
        # Start with light theme
        self.main_window.current_theme = Theme.LIGHT
        
        # Toggle to dark
        self.main_window._toggle_theme()
        self.assertEqual(self.main_window.current_theme, Theme.DARK)
        
        # Toggle back to light
        self.main_window._toggle_theme()
        self.assertEqual(self.main_window.current_theme, Theme.LIGHT)
    
    def test_keyboard_shortcuts_setup(self):
        """Test keyboard shortcuts setup."""
        mock_root = Mock()
        self.main_window.root = mock_root
        
        # Setup shortcuts
        self.main_window._setup_shortcuts()
        
        # Verify shortcuts were created
        self.assertGreater(len(self.main_window.shortcuts), 0)
        
        # Verify some key shortcuts exist
        self.assertIn('<Control-n>', self.main_window.shortcuts)
        self.assertIn('<Control-o>', self.main_window.shortcuts)
        self.assertIn('<Control-s>', self.main_window.shortcuts)
        self.assertIn('<Control-q>', self.main_window.shortcuts)
        self.assertIn('<F1>', self.main_window.shortcuts)
        
        # Verify shortcuts were bound to root
        self.assertGreater(mock_root.bind.call_count, 0)
    
    def test_window_events_setup(self):
        """Test window events setup."""
        mock_root = Mock()
        self.main_window.root = mock_root
        
        # Setup events
        self.main_window._setup_window_events()
        
        # Verify protocol and bindings were set
        mock_root.protocol.assert_called_with("WM_DELETE_WINDOW", self.main_window._on_window_close)
        mock_root.bind.assert_any_call("<Configure>", self.main_window._on_window_configure)
        mock_root.bind.assert_any_call("<FocusIn>", self.main_window._on_window_focus_in)
        mock_root.bind.assert_any_call("<FocusOut>", self.main_window._on_window_focus_out)
    
    @patch('tkinter.messagebox.askyesnocancel')
    def test_new_project(self, mock_messagebox):
        """Test new project creation."""
        # Test cancel
        mock_messagebox.return_value = None
        self.main_window._new_project()
        mock_messagebox.assert_called_once()
        
        # Test yes (save first)
        mock_messagebox.reset_mock()
        mock_messagebox.return_value = True
        
        with patch.object(self.main_window, '_save_project') as mock_save:
            self.main_window._new_project()
            mock_save.assert_called_once()
        
        # Test no (don't save)
        mock_messagebox.reset_mock()
        mock_messagebox.return_value = False
        self.main_window._new_project()
        # Should complete without error
    
    @patch('tkinter.filedialog.askopenfilename')
    def test_open_project(self, mock_filedialog):
        """Test project opening."""
        # Test file selection
        mock_filedialog.return_value = "/path/to/project.json"
        
        self.main_window._open_project()
        
        mock_filedialog.assert_called_once_with(
            title="Open Project",
            filetypes=[("Project files", "*.json"), ("All files", "*.*")]
        )
        
        # Test no file selected
        mock_filedialog.reset_mock()
        mock_filedialog.return_value = ""
        
        self.main_window._open_project()
        # Should complete without error
    
    @patch('tkinter.filedialog.asksaveasfilename')
    def test_save_project(self, mock_filedialog):
        """Test project saving."""
        # Test file selection
        mock_filedialog.return_value = "/path/to/project.json"
        
        self.main_window._save_project()
        
        mock_filedialog.assert_called_once_with(
            title="Save Project",
            defaultextension=".json",
            filetypes=[("Project files", "*.json"), ("All files", "*.*")]
        )
        
        # Test no file selected
        mock_filedialog.reset_mock()
        mock_filedialog.return_value = ""
        
        self.main_window._save_project()
        # Should complete without error
    
    def test_export_results(self):
        """Test results export."""
        # Set up mock notebook and tab component
        mock_notebook = Mock()
        mock_notebook.index.return_value = 0
        mock_notebook.select.return_value = "tab0"
        
        mock_component = Mock()
        mock_component.export_results = Mock()
        
        self.main_window.notebook = mock_notebook
        self.main_window.tab_components = {"audio": mock_component}
        
        # Test export with available component
        self.main_window._export_results()
        mock_component.export_results.assert_called_once()
    
    @patch('tkinter.messagebox.showinfo')
    def test_export_results_no_component(self, mock_messagebox):
        """Test results export with no component."""
        # Set up mock notebook without component
        mock_notebook = Mock()
        mock_notebook.index.return_value = 0
        mock_notebook.select.return_value = "tab0"
        
        self.main_window.notebook = mock_notebook
        self.main_window.tab_components = {}
        
        # Test export with no component
        self.main_window._export_results()
        mock_messagebox.assert_called_with("Export", "No results to export from current tab")
    
    def test_exit_application(self):
        """Test application exit."""
        with patch.object(self.main_window, '_on_window_close') as mock_close:
            self.main_window._exit_application()
            mock_close.assert_called_once()
    
    def test_clipboard_operations(self):
        """Test clipboard copy and paste operations."""
        mock_root = Mock()
        mock_widget = Mock()
        
        self.main_window.root = mock_root
        mock_root.focus_get.return_value = mock_widget
        mock_root.selection_get.return_value = "test text"
        mock_root.clipboard_get.return_value = "clipboard text"
        
        # Test copy
        self.main_window._copy()
        mock_root.clipboard_clear.assert_called_once()
        mock_root.clipboard_append.assert_called_with("test text")
        
        # Test paste
        mock_widget.insert = Mock()
        self.main_window._paste()
        mock_widget.insert.assert_called_with(tk.INSERT, "clipboard text")
    
    def test_undo_redo_operations(self):
        """Test undo and redo operations."""
        mock_root = Mock()
        mock_widget = Mock()
        mock_widget.edit_undo = Mock()
        mock_widget.edit_redo = Mock()
        
        self.main_window.root = mock_root
        mock_root.focus_get.return_value = mock_widget
        
        # Test undo
        self.main_window._undo()
        mock_widget.edit_undo.assert_called_once()
        
        # Test redo
        self.main_window._redo()
        mock_widget.edit_redo.assert_called_once()
    
    @patch('tkinter.messagebox.showinfo')
    def test_find_operation(self, mock_messagebox):
        """Test find operation."""
        self.main_window._find()
        mock_messagebox.assert_called_with("Find", "Find functionality will be implemented in future updates")
    
    def test_toolbar_toggle(self):
        """Test toolbar visibility toggle."""
        # Set up mock toolbar
        mock_toolbar = Mock()
        self.main_window.toolbar = mock_toolbar
        self.main_window.config.show_toolbar = True
        
        with patch.object(self.main_window, '_adjust_layout') as mock_adjust:
            # Test hiding toolbar
            self.main_window._toggle_toolbar()
            
            self.assertFalse(self.main_window.config.show_toolbar)
            mock_toolbar.grid_remove.assert_called_once()
            mock_adjust.assert_called_once()
    
    def test_status_bar_toggle(self):
        """Test status bar visibility toggle."""
        # Set up mock status bar
        mock_status_bar = Mock()
        self.main_window.status_bar = mock_status_bar
        self.main_window.config.show_status_bar = True
        
        with patch.object(self.main_window, '_adjust_layout') as mock_adjust:
            # Test hiding status bar
            self.main_window._toggle_status_bar()
            
            self.assertFalse(self.main_window.config.show_status_bar)
            mock_status_bar.grid_remove.assert_called_once()
            mock_adjust.assert_called_once()
    
    def test_layout_adjustment(self):
        """Test layout adjustment after UI changes."""
        mock_notebook = Mock()
        self.main_window.notebook = mock_notebook
        self.main_window.config.show_toolbar = True
        
        # Test layout adjustment
        self.main_window._adjust_layout()
        
        # Verify notebook grid was updated
        mock_notebook.grid.assert_called_with(row=2, column=0, sticky="nsew", padx=5, pady=5)
    
    def test_refresh_view(self):
        """Test view refresh functionality."""
        # Set up mock notebook and component
        mock_notebook = Mock()
        mock_notebook.index.return_value = 0
        mock_notebook.select.return_value = "tab0"
        
        mock_component = Mock()
        mock_component.refresh = Mock()
        
        self.main_window.notebook = mock_notebook
        self.main_window.tab_components = {"audio": mock_component}
        
        # Test refresh
        self.main_window._refresh_view()
        mock_component.refresh.assert_called_once()
    
    def test_open_settings(self):
        """Test opening settings tab."""
        # Set up mock notebook
        mock_notebook = Mock()
        mock_notebook.tabs.return_value = ["tab0", "tab1", "tab2"]
        mock_notebook.tab.side_effect = lambda tab_id, option: "⚙️ Settings" if tab_id == "tab2" else "Other Tab"
        
        self.main_window.notebook = mock_notebook
        
        # Test opening settings
        self.main_window._open_settings()
        
        # Verify settings tab was selected
        mock_notebook.select.assert_called_with(2)
    
    @patch('tkinter.messagebox.showinfo')
    def test_show_statistics(self, mock_messagebox):
        """Test statistics display."""
        self.main_window._show_statistics()
        
        # Verify message box was shown
        mock_messagebox.assert_called_once()
        args, kwargs = mock_messagebox.call_args
        self.assertEqual(args[0], "Statistics")
        self.assertIn("Application Statistics", args[1])
    
    @patch('tkinter.messagebox.askyesno')
    @patch('tkinter.messagebox.showinfo')
    def test_clear_cache(self, mock_showinfo, mock_askyesno):
        """Test cache clearing."""
        # Test confirmation yes
        mock_askyesno.return_value = True
        
        self.main_window._clear_cache()
        
        mock_askyesno.assert_called_once()
        mock_showinfo.assert_called_with("Cache", "Cache cleared successfully")
        
        # Test confirmation no
        mock_askyesno.reset_mock()
        mock_showinfo.reset_mock()
        mock_askyesno.return_value = False
        
        self.main_window._clear_cache()
        mock_showinfo.assert_not_called()
    
    @patch('tkinter.messagebox.askyesno')
    @patch('tkinter.messagebox.showinfo')
    def test_reset_settings(self, mock_showinfo, mock_askyesno):
        """Test settings reset."""
        # Test confirmation yes
        mock_askyesno.return_value = True
        mock_style = Mock()
        self.main_window.style = mock_style
        self.main_window.root = Mock()
        
        self.main_window._reset_settings()
        
        mock_askyesno.assert_called_once()
        mock_showinfo.assert_called_with("Settings", "Settings reset successfully")
        
        # Verify settings were reset
        self.assertEqual(self.main_window.current_theme, Theme.LIGHT)
        self.assertIsInstance(self.main_window.config, WindowConfig)
    
    @patch('tkinter.messagebox.showinfo')
    def test_show_system_info(self, mock_messagebox):
        """Test system information display."""
        self.main_window._show_system_info()
        
        # Verify message box was shown
        mock_messagebox.assert_called_once()
        args, kwargs = mock_messagebox.call_args
        self.assertEqual(args[0], "System Info")
        self.assertIn("System Information", args[1])
    
    @patch('tkinter.messagebox.showinfo')
    def test_show_shortcuts(self, mock_messagebox):
        """Test keyboard shortcuts display."""
        self.main_window._show_shortcuts()
        
        # Verify message box was shown
        mock_messagebox.assert_called_once()
        args, kwargs = mock_messagebox.call_args
        self.assertEqual(args[0], "Keyboard Shortcuts")
        self.assertIn("Keyboard Shortcuts", args[1])
    
    @patch('tkinter.messagebox.showinfo')
    def test_show_about(self, mock_messagebox):
        """Test about dialog display."""
        self.main_window._show_about()
        
        # Verify message box was shown
        mock_messagebox.assert_called_once()
        args, kwargs = mock_messagebox.call_args
        self.assertEqual(args[0], "About")
        self.assertIn("Offline AI Tool", args[1])
    
    def test_processing_controls(self):
        """Test processing control methods."""
        # Set up mock components
        mock_label = Mock()
        mock_progress = Mock()
        
        self.main_window.status_label = mock_label
        self.main_window.progress_bar = mock_progress
        
        # Test start processing
        self.main_window._start_processing()
        self.assertTrue(self.main_window.status_info.show_progress)
        
        # Test pause processing
        self.main_window._pause_processing()
        self.assertEqual(self.main_window.status_info.message, "Processing paused")
        
        # Test stop processing
        self.main_window._stop_processing()
        self.assertFalse(self.main_window.status_info.show_progress)
    
    def test_window_close_handling(self):
        """Test window close event handling."""
        mock_root = Mock()
        self.main_window.root = mock_root
        
        with patch.object(self.main_window, '_save_config') as mock_save, \
             patch.object(self.main_window, '_cleanup_resources') as mock_cleanup:
            
            self.main_window._on_window_close()
            
            # Verify cleanup was performed
            mock_save.assert_called_once()
            mock_cleanup.assert_called_once()
            mock_root.quit.assert_called_once()
            mock_root.destroy.assert_called_once()
    
    def test_tab_change_handling(self):
        """Test tab change event handling."""
        # Set up mock notebook
        mock_notebook = Mock()
        mock_notebook.index.return_value = 1
        mock_notebook.select.return_value = "tab1"
        
        self.main_window.notebook = mock_notebook
        
        # Create mock event
        mock_event = Mock()
        
        # Test tab change
        self.main_window._on_tab_changed(mock_event)
        
        # Verify active tab was updated
        self.assertEqual(self.main_window.config.last_active_tab, 1)
    
    def test_resource_cleanup(self):
        """Test resource cleanup."""
        # Set up mock components with cleanup methods
        mock_component1 = Mock()
        mock_component1.cleanup = Mock()
        
        mock_component2 = Mock()
        # Component without cleanup method
        
        self.main_window.tab_components = {
            "audio": mock_component1,
            "documents": mock_component2
        }
        
        # Test cleanup
        self.main_window._cleanup_resources()
        
        # Verify cleanup was called on components that have it
        mock_component1.cleanup.assert_called_once()
    
    def test_run_method(self):
        """Test main application run method."""
        mock_root = Mock()
        self.main_window.root = mock_root
        
        # Test run
        self.main_window.run()
        
        # Verify mainloop was called
        mock_root.mainloop.assert_called_once()


class TestMainWindowIntegration(unittest.TestCase):
    """Integration tests for MainWindow."""
    
    def setUp(self):
        """Set up integration test fixtures."""
        self.mock_settings = Mock(spec=Settings)
        
        # Create temporary directory
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
    
    def tearDown(self):
        """Clean up integration test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch('src.gui.main_window.AudioTab')
    def test_audio_tab_integration(self, mock_audio_tab):
        """Test audio tab integration."""
        # Mock AudioTab creation
        mock_tab_instance = Mock()
        mock_audio_tab.return_value = mock_tab_instance
        
        with patch('tkinter.Tk'), patch('tkinter.ttk'):
            main_window = MainWindow(self.mock_settings)
            main_window._create_audio_tab()
            
            # Verify AudioTab was created
            mock_audio_tab.assert_called_once()
            self.assertIn("audio", main_window.tab_components)
            self.assertEqual(main_window.tab_components["audio"], mock_tab_instance)
    
    def test_complete_window_lifecycle(self):
        """Test complete window creation and cleanup lifecycle."""
        with patch('tkinter.Tk') as mock_tk, \
             patch('tkinter.ttk') as mock_ttk, \
             patch('src.gui.main_window.AudioTab'):
            
            # Create window
            main_window = MainWindow(self.mock_settings)
            main_window.config_file = self.temp_path / "test_config.json"
            
            # Create window components
            mock_root = Mock()
            mock_tk.return_value = mock_root
            
            window = main_window.create_window()
            
            # Verify window was created
            self.assertEqual(window, mock_root)
            self.assertIsNotNone(main_window.root)
            
            # Test cleanup
            main_window._on_window_close()
            
            # Verify cleanup was performed
            mock_root.quit.assert_called_once()
            mock_root.destroy.assert_called_once()


if __name__ == '__main__':
    unittest.main()
