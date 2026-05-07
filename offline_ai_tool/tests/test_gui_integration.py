"""Unit tests for GUI Integration and Polish.

This module contains comprehensive tests for the GUI integration features including:
- Style manager functionality and theming
- Component integration and coordination
- Error handling and user feedback systems
- Loading animations and progress indicators
- Help system and accessibility features
"""

import unittest
from unittest.mock import Mock, patch, MagicMock, call
import tkinter as tk
from tkinter import ttk
import tempfile
import json
from pathlib import Path
import os
import sys
import threading
import time

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from gui.style_manager import (
    StyleManager, Theme, MessageType, AccessibilityManager,
    initialize_style_manager, get_style_manager
)
from gui.gui_integration import (
    ComponentManager, IntegrationState, initialize_gui_integration
)


class TestTheme(unittest.TestCase):
    """Test Theme enum."""
    
    def test_theme_values(self):
        """Test theme enum values."""
        self.assertEqual(Theme.LIGHT.value, "light")
        self.assertEqual(Theme.DARK.value, "dark")
        self.assertEqual(Theme.HIGH_CONTRAST.value, "high_contrast")
        self.assertEqual(Theme.BLUE.value, "blue")


class TestMessageType(unittest.TestCase):
    """Test MessageType enum."""
    
    def test_message_type_values(self):
        """Test message type enum values."""
        self.assertEqual(MessageType.INFO.value, "info")
        self.assertEqual(MessageType.SUCCESS.value, "success")
        self.assertEqual(MessageType.WARNING.value, "warning")
        self.assertEqual(MessageType.ERROR.value, "error")


class TestStyleManager(unittest.TestCase):
    """Test StyleManager functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()  # Hide window during tests
        
        # Create temporary directory for preferences
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        # Mock home directory
        self.original_home = Path.home
        Path.home = lambda: self.temp_path
        
        self.style_manager = StyleManager(self.root, Theme.LIGHT)
    
    def tearDown(self):
        """Clean up test fixtures."""
        try:
            # Restore original home
            Path.home = self.original_home
            
            # Cleanup style manager
            if hasattr(self.style_manager, 'cleanup'):
                self.style_manager.cleanup()
            
            # Remove temporary files
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
            
            # Destroy root window
            self.root.destroy()
        except Exception:
            pass
    
    def test_initialization(self):
        """Test style manager initialization."""
        self.assertIsNotNone(self.style_manager.root)
        self.assertEqual(self.style_manager.current_theme, Theme.LIGHT)
        self.assertIsNotNone(self.style_manager.style)
        self.assertIsNotNone(self.style_manager.colors)
        self.assertIsNotNone(self.style_manager.fonts)
        self.assertEqual(len(self.style_manager.animations), 0)
        self.assertEqual(len(self.style_manager.loading_widgets), 0)
    
    def test_theme_switching(self):
        """Test theme switching functionality."""
        # Test switching to dark theme
        self.style_manager.set_theme(Theme.DARK)
        self.assertEqual(self.style_manager.current_theme, Theme.DARK)
        self.assertEqual(self.style_manager.colors, StyleManager.THEMES[Theme.DARK])
        
        # Test switching to high contrast theme
        self.style_manager.set_theme(Theme.HIGH_CONTRAST)
        self.assertEqual(self.style_manager.current_theme, Theme.HIGH_CONTRAST)
        self.assertEqual(self.style_manager.colors, StyleManager.THEMES[Theme.HIGH_CONTRAST])
        
        # Test switching to blue theme
        self.style_manager.set_theme(Theme.BLUE)
        self.assertEqual(self.style_manager.current_theme, Theme.BLUE)
        self.assertEqual(self.style_manager.colors, StyleManager.THEMES[Theme.BLUE])
    
    def test_color_access(self):
        """Test color access functionality."""
        # Test valid color
        bg_color = self.style_manager.get_color("bg")
        self.assertIsInstance(bg_color, str)
        self.assertTrue(bg_color.startswith("#"))
        
        # Test invalid color
        invalid_color = self.style_manager.get_color("nonexistent")
        self.assertEqual(invalid_color, "#000000")  # Default fallback
    
    def test_font_access(self):
        """Test font access functionality."""
        # Test valid font
        default_font = self.style_manager.get_font("default")
        self.assertIsNotNone(default_font)
        
        # Test invalid font
        invalid_font = self.style_manager.get_font("nonexistent")
        self.assertEqual(invalid_font, self.style_manager.fonts["default"])
    
    def test_loading_indicator(self):
        """Test loading indicator functionality."""
        # Create loading indicator
        frame = ttk.Frame(self.root)
        loading_frame = self.style_manager.create_loading_indicator(frame, "Testing...")
        
        self.assertIsInstance(loading_frame, ttk.Frame)
        self.assertGreater(len(self.style_manager.loading_widgets), 0)
        
        # Remove loading indicator
        self.style_manager.remove_loading_indicator(loading_frame)
        self.assertEqual(len(self.style_manager.loading_widgets), 0)
    
    def test_message_display(self):
        """Test message display functionality."""
        frame = ttk.Frame(self.root)
        frame.pack()
        
        # Test different message types
        message_types = [MessageType.INFO, MessageType.SUCCESS, 
                        MessageType.WARNING, MessageType.ERROR]
        
        for msg_type in message_types:
            self.style_manager.show_message(frame, f"Test {msg_type.value} message", 
                                          msg_type, duration=100)
        
        # Let messages display briefly
        self.root.update()
    
    def test_tooltip_functionality(self):
        """Test tooltip functionality."""
        button = ttk.Button(self.root, text="Test Button")
        button.pack()
        
        # Add tooltip
        self.style_manager.add_tooltip(button, "This is a test tooltip")
        
        # Verify tooltip events are bound
        self.assertIn("<Enter>", button.bind())
        self.assertIn("<Leave>", button.bind())
    
    def test_progress_dialog(self):
        """Test progress dialog creation."""
        dialog_components = self.style_manager.create_progress_dialog(self.root, "Test Progress")
        
        self.assertIn('dialog', dialog_components)
        self.assertIn('label', dialog_components)
        self.assertIn('progress', dialog_components)
        self.assertIn('cancel_button', dialog_components)
        
        # Clean up dialog
        dialog_components['dialog'].destroy()
    
    def test_help_button(self):
        """Test help button creation."""
        frame = ttk.Frame(self.root)
        help_button = self.style_manager.create_help_button(frame, "Test help text")
        
        self.assertIsInstance(help_button, ttk.Button)
        self.assertEqual(help_button.cget("text"), "?")
    
    def test_preferences_persistence(self):
        """Test preferences saving and loading."""
        # Change theme
        self.style_manager.set_theme(Theme.DARK)
        
        # Save preferences
        self.style_manager._save_preferences()
        
        # Verify preferences file exists
        prefs_file = self.temp_path / ".offline_ai_tool" / "preferences.json"
        self.assertTrue(prefs_file.exists())
        
        # Load preferences in new instance
        new_style_manager = StyleManager(self.root, Theme.LIGHT)
        self.assertEqual(new_style_manager.current_theme, Theme.DARK)
    
    def test_cleanup(self):
        """Test cleanup functionality."""
        # Create some loading widgets
        frame = ttk.Frame(self.root)
        loading1 = self.style_manager.create_loading_indicator(frame, "Test 1")
        loading2 = self.style_manager.create_loading_indicator(frame, "Test 2")
        
        self.assertEqual(len(self.style_manager.loading_widgets), 2)
        
        # Cleanup
        self.style_manager.cleanup()
        
        self.assertEqual(len(self.style_manager.loading_widgets), 0)
        self.assertEqual(len(self.style_manager.animations), 0)


class TestAccessibilityManager(unittest.TestCase):
    """Test AccessibilityManager functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()
        
        self.style_manager = StyleManager(self.root, Theme.LIGHT)
        self.accessibility_manager = AccessibilityManager(self.style_manager)
    
    def tearDown(self):
        """Clean up test fixtures."""
        try:
            self.style_manager.cleanup()
            self.root.destroy()
        except Exception:
            pass
    
    def test_initialization(self):
        """Test accessibility manager initialization."""
        self.assertIsNotNone(self.accessibility_manager.style_manager)
        self.assertFalse(self.accessibility_manager.high_contrast_mode)
        self.assertFalse(self.accessibility_manager.large_font_mode)
        self.assertTrue(self.accessibility_manager.keyboard_navigation)
    
    def test_high_contrast_mode(self):
        """Test high contrast mode functionality."""
        # Enable high contrast
        self.accessibility_manager.enable_high_contrast()
        self.assertTrue(self.accessibility_manager.high_contrast_mode)
        self.assertEqual(self.style_manager.current_theme, Theme.HIGH_CONTRAST)
        
        # Disable high contrast
        self.accessibility_manager.disable_high_contrast()
        self.assertFalse(self.accessibility_manager.high_contrast_mode)
        self.assertEqual(self.style_manager.current_theme, Theme.LIGHT)
    
    def test_large_font_mode(self):
        """Test large font mode functionality."""
        # Get original font size
        original_size = self.style_manager.fonts["default"].cget("size")
        
        # Enable large fonts
        self.accessibility_manager.enable_large_fonts()
        self.assertTrue(self.accessibility_manager.large_font_mode)
        
        # Check font size increased
        new_size = self.style_manager.fonts["default"].cget("size")
        self.assertEqual(new_size, original_size + 2)
        
        # Disable large fonts
        self.accessibility_manager.disable_large_fonts()
        self.assertFalse(self.accessibility_manager.large_font_mode)
        
        # Check font size restored
        restored_size = self.style_manager.fonts["default"].cget("size")
        self.assertEqual(restored_size, original_size)
    
    def test_keyboard_navigation_setup(self):
        """Test keyboard navigation setup."""
        self.accessibility_manager.setup_keyboard_navigation(self.root)
        
        # Verify key bindings are set up
        self.assertIn("<Tab>", self.root.bind())
        self.assertIn("<Escape>", self.root.bind())
        self.assertIn("<F1>", self.root.bind())


class TestIntegrationState(unittest.TestCase):
    """Test IntegrationState enum."""
    
    def test_integration_state_values(self):
        """Test integration state enum values."""
        self.assertEqual(IntegrationState.INITIALIZING.value, "initializing")
        self.assertEqual(IntegrationState.READY.value, "ready")
        self.assertEqual(IntegrationState.PROCESSING.value, "processing")
        self.assertEqual(IntegrationState.ERROR.value, "error")
        self.assertEqual(IntegrationState.UPDATING.value, "updating")


class TestComponentManager(unittest.TestCase):
    """Test ComponentManager functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()
        
        # Mock main window
        self.main_window = Mock()
        self.main_window.root = self.root
        
        # Create style manager
        self.style_manager = StyleManager(self.root, Theme.LIGHT)
        
        # Create component manager
        self.component_manager = ComponentManager(self.main_window, self.style_manager)
    
    def tearDown(self):
        """Clean up test fixtures."""
        try:
            self.component_manager.cleanup()
            self.style_manager.cleanup()
            self.root.destroy()
        except Exception:
            pass
    
    def test_initialization(self):
        """Test component manager initialization."""
        self.assertIsNotNone(self.component_manager.main_window)
        self.assertIsNotNone(self.component_manager.style_manager)
        self.assertEqual(len(self.component_manager.components), 0)
        self.assertIn(self.component_manager.state, [IntegrationState.READY, IntegrationState.ERROR])
    
    def test_component_registration(self):
        """Test component registration."""
        # Create mock component
        mock_component = Mock()
        mock_component.apply_styling = Mock()
        mock_component.set_error_callback = Mock()
        
        # Register component
        self.component_manager.register_component('test_component', mock_component)
        
        # Verify registration
        self.assertIn('test_component', self.component_manager.components)
        self.assertEqual(self.component_manager.components['test_component'], mock_component)
        self.assertEqual(self.component_manager.component_states['test_component'], IntegrationState.READY)
        
        # Verify styling was applied
        mock_component.apply_styling.assert_called_once_with(self.style_manager)
        
        # Verify error callback was set
        mock_component.set_error_callback.assert_called_once()
    
    def test_error_handling(self):
        """Test error handling functionality."""
        # Test component error handling
        test_error = Exception("Test error")
        self.component_manager._handle_component_error('test_component', test_error)
        
        self.assertEqual(self.component_manager.component_states['test_component'], IntegrationState.ERROR)
        self.assertEqual(self.component_manager.component_errors['test_component'], str(test_error))
    
    def test_progress_dialog_management(self):
        """Test progress dialog management."""
        # Show progress dialog
        dialog = self.component_manager.show_progress("Test Progress", "Testing...", True)
        
        self.assertIn('dialog', dialog)
        self.assertIn('label', dialog)
        self.assertIn('progress', dialog)
        self.assertIn('cancel_button', dialog)
        
        # Update progress
        self.component_manager.update_progress(dialog, 50, "Half way...")
        self.assertEqual(dialog['progress']['value'], 50)
        
        # Close progress
        self.component_manager.close_progress(dialog)
    
    def test_background_task_execution(self):
        """Test background task execution."""
        # Mock task function
        task_result = "Task completed"
        task_func = Mock(return_value=task_result)
        completion_callback = Mock()
        
        # Run background task
        self.component_manager.run_background_task(
            task_func, "Test Task", "Running test...", completion_callback
        )
        
        # Wait for task to complete
        time.sleep(0.1)
        self.root.update()
        
        # Verify task was called
        task_func.assert_called_once()
    
    def test_help_system(self):
        """Test help system functionality."""
        # Test context help determination
        test_widget = ttk.Label(self.root, name="audio_test_widget")
        context = self.component_manager._determine_help_context(test_widget)
        self.assertEqual(context, 'audio_tab')
        
        # Test general help
        with patch('tkinter.messagebox.showinfo') as mock_info:
            self.component_manager._show_general_help()
            mock_info.assert_called_once()
    
    def test_keyboard_shortcuts(self):
        """Test keyboard shortcut setup."""
        self.component_manager.setup_keyboard_shortcuts()
        
        # Verify key bindings are set up
        bindings = self.root.bind()
        expected_bindings = ['<Control-o>', '<Control-s>', '<Control-n>', 
                           '<Control-z>', '<Control-y>', '<Control-c>', 
                           '<Control-v>', '<F11>', '<Control-q>']
        
        for binding in expected_bindings:
            self.assertIn(binding, bindings)
    
    def test_component_status(self):
        """Test component status reporting."""
        # Register test components
        comp1 = Mock()
        comp2 = Mock()
        
        self.component_manager.register_component('comp1', comp1)
        self.component_manager.register_component('comp2', comp2)
        
        # Get status
        status = self.component_manager.get_component_status()
        
        self.assertIn('comp1', status)
        self.assertIn('comp2', status)
        self.assertEqual(status['comp1'], IntegrationState.READY.value)
        self.assertEqual(status['comp2'], IntegrationState.READY.value)
    
    def test_component_restart(self):
        """Test component restart functionality."""
        # Create mock component with restart method
        mock_component = Mock()
        mock_component.restart = Mock()
        
        self.component_manager.register_component('test_comp', mock_component)
        
        # Set component to error state
        self.component_manager.component_states['test_comp'] = IntegrationState.ERROR
        
        # Restart component
        result = self.component_manager.restart_component('test_comp')
        
        self.assertTrue(result)
        mock_component.restart.assert_called_once()
        self.assertEqual(self.component_manager.component_states['test_comp'], IntegrationState.READY)
        
        # Test restart of non-existent component
        result = self.component_manager.restart_component('nonexistent')
        self.assertFalse(result)
    
    def test_cleanup(self):
        """Test cleanup functionality."""
        # Create some progress dialogs
        dialog1 = self.component_manager.show_progress("Test 1", "Testing...")
        dialog2 = self.component_manager.show_progress("Test 2", "Testing...")
        
        self.assertEqual(len(self.component_manager.progress_dialogs), 2)
        
        # Cleanup
        self.component_manager.cleanup()
        
        self.assertEqual(len(self.component_manager.progress_dialogs), 0)
        self.assertEqual(len(self.component_manager.background_tasks), 0)


class TestGUIIntegrationFunctions(unittest.TestCase):
    """Test GUI integration utility functions."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()
        
        # Mock main window
        self.main_window = Mock()
        self.main_window.root = self.root
    
    def tearDown(self):
        """Clean up test fixtures."""
        try:
            self.root.destroy()
        except Exception:
            pass
    
    def test_style_manager_initialization(self):
        """Test style manager initialization function."""
        style_manager = initialize_style_manager(self.root, Theme.DARK)
        
        self.assertIsNotNone(style_manager)
        self.assertEqual(style_manager.current_theme, Theme.DARK)
        
        # Test global access
        global_manager = get_style_manager()
        self.assertEqual(global_manager, style_manager)
    
    def test_gui_integration_initialization(self):
        """Test GUI integration initialization function."""
        # Initialize style manager first
        initialize_style_manager(self.root, Theme.LIGHT)
        
        # Initialize GUI integration
        component_manager = initialize_gui_integration(self.main_window)
        
        self.assertIsNotNone(component_manager)
        self.assertEqual(component_manager.main_window, self.main_window)


class TestGUIIntegrationIntegration(unittest.TestCase):
    """Integration tests for GUI integration and polish."""
    
    def setUp(self):
        """Set up integration test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()
        
        # Create mock main window with components
        self.main_window = Mock()
        self.main_window.root = self.root
        
        # Mock audio and document tabs
        self.audio_tab = Mock()
        self.document_tab = Mock()
        
        self.main_window.audio_tab = self.audio_tab
        self.main_window.document_tab = self.document_tab
        
        # Initialize integration
        self.style_manager = initialize_style_manager(self.root, Theme.LIGHT)
        self.component_manager = initialize_gui_integration(self.main_window)
    
    def tearDown(self):
        """Clean up integration test fixtures."""
        try:
            self.component_manager.cleanup()
            self.style_manager.cleanup()
            self.root.destroy()
        except Exception:
            pass
    
    def test_full_integration_workflow(self):
        """Test complete integration workflow."""
        # Verify components are registered
        self.assertIn('audio_tab', self.component_manager.components)
        self.assertIn('document_tab', self.component_manager.components)
        
        # Test theme switching
        original_theme = self.style_manager.current_theme
        self.style_manager.set_theme(Theme.DARK)
        self.assertEqual(self.style_manager.current_theme, Theme.DARK)
        
        # Test error handling
        test_error = Exception("Integration test error")
        self.component_manager._handle_component_error('audio_tab', test_error)
        self.assertEqual(self.component_manager.component_states['audio_tab'], IntegrationState.ERROR)
        
        # Test component restart
        self.audio_tab.restart = Mock()
        result = self.component_manager.restart_component('audio_tab')
        self.assertTrue(result)
        self.assertEqual(self.component_manager.component_states['audio_tab'], IntegrationState.READY)
    
    def test_cross_platform_compatibility(self):
        """Test cross-platform compatibility features."""
        # Apply cross-platform fixes
        self.component_manager.apply_cross_platform_fixes()
        
        # Verify no errors occurred
        self.assertNotEqual(self.component_manager.state, IntegrationState.ERROR)
    
    def test_accessibility_integration(self):
        """Test accessibility feature integration."""
        # Create accessibility manager
        accessibility_manager = AccessibilityManager(self.style_manager)
        
        # Test high contrast mode
        accessibility_manager.enable_high_contrast()
        self.assertEqual(self.style_manager.current_theme, Theme.HIGH_CONTRAST)
        
        # Test large font mode
        accessibility_manager.enable_large_fonts()
        self.assertTrue(accessibility_manager.large_font_mode)
        
        # Setup keyboard navigation
        accessibility_manager.setup_keyboard_navigation(self.root)
    
    def test_help_system_integration(self):
        """Test help system integration."""
        # Test context help
        with patch.object(self.component_manager, '_show_help_dialog') as mock_help:
            # Simulate F1 key press
            self.component_manager._show_context_help()
            # Help system should handle the request
    
    def test_error_recovery_workflow(self):
        """Test error recovery workflow."""
        # Simulate component error
        test_error = Exception("Simulated error")
        self.component_manager._handle_component_error('document_tab', test_error)
        
        # Verify error state
        self.assertEqual(self.component_manager.component_states['document_tab'], IntegrationState.ERROR)
        
        # Test recovery
        self.document_tab.restart = Mock()
        recovery_result = self.component_manager.restart_component('document_tab')
        
        self.assertTrue(recovery_result)
        self.assertEqual(self.component_manager.component_states['document_tab'], IntegrationState.READY)


if __name__ == '__main__':
    # Run tests
    unittest.main(verbosity=2)
