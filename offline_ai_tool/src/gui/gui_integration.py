"""GUI Integration and Polish Module.

This module provides comprehensive GUI integration features including:
- Component integration and coordination
- Error handling and user feedback
- Loading animations and progress tracking
- Help system and context-sensitive assistance
- Cross-platform compatibility enhancements
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, Any, Optional, Callable, List
import threading
import time
import sys
import platform
from pathlib import Path
from enum import Enum

from .style_manager import StyleManager, Theme, MessageType, get_style_manager
from .main_window import MainWindow
from .audio_tab import AudioTab
from .document_tab import DocumentTab
from .components.audio_recorder import AudioRecorder
from .components.file_browser import FileBrowser
from .components.result_viewer import ResultViewer


class IntegrationState(Enum):
    """Integration state for components."""
    INITIALIZING = "initializing"
    READY = "ready"
    PROCESSING = "processing"
    ERROR = "error"
    UPDATING = "updating"


class ComponentManager:
    """Manages GUI component integration and coordination."""
    
    def __init__(self, main_window: MainWindow, style_manager: StyleManager):
        """Initialize component manager.
        
        Args:
            main_window: Main application window
            style_manager: Style manager instance
        """
        self.main_window = main_window
        self.style_manager = style_manager
        self.components = {}
        self.state = IntegrationState.INITIALIZING
        
        # Component states
        self.component_states = {}
        self.component_errors = {}
        
        # Progress tracking
        self.progress_dialogs = {}
        self.background_tasks = {}
        
        # Help system
        self.help_content = {}
        self.context_help = {}
        
        # Initialize integration
        self._initialize_components()
        self._setup_error_handling()
        self._setup_help_system()
    
    def _initialize_components(self) -> None:
        """Initialize and register all GUI components."""
        try:
            # Register main window components
            if hasattr(self.main_window, 'audio_tab'):
                self.register_component('audio_tab', self.main_window.audio_tab)
            
            if hasattr(self.main_window, 'document_tab'):
                self.register_component('document_tab', self.main_window.document_tab)
            
            # Setup component communication
            self._setup_component_communication()
            
            self.state = IntegrationState.READY
            
        except Exception as e:
            self.state = IntegrationState.ERROR
            self._handle_integration_error("Component initialization failed", e)
    
    def register_component(self, name: str, component: Any) -> None:
        """Register a GUI component.
        
        Args:
            name: Component name
            component: Component instance
        """
        self.components[name] = component
        self.component_states[name] = IntegrationState.READY
        
        # Apply styling if component supports it
        if hasattr(component, 'apply_styling'):
            component.apply_styling(self.style_manager)
        
        # Setup error handling
        if hasattr(component, 'set_error_callback'):
            component.set_error_callback(
                lambda error, comp=name: self._handle_component_error(comp, error)
            )
    
    def _setup_component_communication(self) -> None:
        """Setup communication between components."""
        # Audio tab to document tab communication
        if 'audio_tab' in self.components and 'document_tab' in self.components:
            audio_tab = self.components['audio_tab']
            document_tab = self.components['document_tab']
            
            # Setup transcription result forwarding
            if hasattr(audio_tab, 'set_transcription_callback'):
                audio_tab.set_transcription_callback(
                    lambda text: self._forward_transcription(text, document_tab)
                )
        
        # Setup file sharing between components
        self._setup_file_sharing()
    
    def _forward_transcription(self, text: str, document_tab: Any) -> None:
        """Forward transcription results to document tab.
        
        Args:
            text: Transcribed text
            document_tab: Document tab component
        """
        try:
            if hasattr(document_tab, 'add_transcription_result'):
                document_tab.add_transcription_result(text)
            
            self.style_manager.show_message(
                self.main_window.root,
                "Transcription forwarded to document processing",
                MessageType.SUCCESS
            )
        except Exception as e:
            self._handle_component_error('document_tab', e)
    
    def _setup_file_sharing(self) -> None:
        """Setup file sharing between components."""
        # Create shared file manager if needed
        pass
    
    def _setup_error_handling(self) -> None:
        """Setup comprehensive error handling."""
        # Global exception handler
        def handle_exception(exc_type, exc_value, exc_traceback):
            if issubclass(exc_type, KeyboardInterrupt):
                sys.__excepthook__(exc_type, exc_value, exc_traceback)
                return
            
            error_msg = f"Unexpected error: {exc_value}"
            self._show_error_dialog("Application Error", error_msg)
        
        sys.excepthook = handle_exception
    
    def _handle_component_error(self, component_name: str, error: Exception) -> None:
        """Handle component-specific errors.
        
        Args:
            component_name: Name of the component
            error: Error that occurred
        """
        self.component_states[component_name] = IntegrationState.ERROR
        self.component_errors[component_name] = str(error)
        
        # Show user-friendly error message
        self.style_manager.show_message(
            self.main_window.root,
            f"Error in {component_name}: {str(error)}",
            MessageType.ERROR,
            duration=5000
        )
        
        # Log error for debugging
        self._log_error(component_name, error)
    
    def _handle_integration_error(self, message: str, error: Exception) -> None:
        """Handle integration-level errors.
        
        Args:
            message: Error message
            error: Exception that occurred
        """
        self._show_error_dialog("Integration Error", f"{message}\n\nDetails: {str(error)}")
        self._log_error("integration", error)
    
    def _show_error_dialog(self, title: str, message: str) -> None:
        """Show error dialog to user.
        
        Args:
            title: Dialog title
            message: Error message
        """
        messagebox.showerror(title, message)
    
    def _log_error(self, component: str, error: Exception) -> None:
        """Log error for debugging.
        
        Args:
            component: Component name
            error: Exception that occurred
        """
        # In a real implementation, this would use proper logging
        print(f"ERROR [{component}]: {str(error)}")
    
    def _setup_help_system(self) -> None:
        """Setup context-sensitive help system."""
        self.help_content = {
            'audio_tab': {
                'title': 'Audio Processing Help',
                'content': '''
Audio Processing Features:
• Record audio using your microphone
• Upload audio files for transcription
• Support for multiple audio formats (WAV, MP3, M4A, FLAC)
• Real-time transcription display
• Export transcriptions in multiple formats

Getting Started:
1. Select your audio input device
2. Choose audio quality settings
3. Click Record to start recording
4. Click Stop when finished
5. View transcription results in the text area
                '''
            },
            'document_tab': {
                'title': 'Document Processing Help',
                'content': '''
Document Processing Features:
• Upload and process multiple document formats
• Advanced search and query capabilities
• Document summarization and analysis
• Export processed results
• Batch processing support

Getting Started:
1. Upload documents using the file browser
2. Wait for processing to complete
3. Use search to find specific content
4. View results in the preview panel
5. Export results in your preferred format
                '''
            }
        }
        
        # Setup F1 key for context help
        self.main_window.root.bind('<F1>', self._show_context_help)
    
    def _show_context_help(self, event=None) -> None:
        """Show context-sensitive help.
        
        Args:
            event: Key event (optional)
        """
        # Determine current context
        focused_widget = self.main_window.root.focus_get()
        context = self._determine_help_context(focused_widget)
        
        if context in self.help_content:
            self._show_help_dialog(context)
        else:
            self._show_general_help()
    
    def _determine_help_context(self, widget: tk.Widget) -> str:
        """Determine help context from focused widget.
        
        Args:
            widget: Currently focused widget
            
        Returns:
            Context identifier
        """
        # Walk up widget hierarchy to find context
        current = widget
        while current:
            widget_name = str(current)
            if 'audio' in widget_name.lower():
                return 'audio_tab'
            elif 'document' in widget_name.lower():
                return 'document_tab'
            current = current.master
        
        return 'general'
    
    def _show_help_dialog(self, context: str) -> None:
        """Show help dialog for specific context.
        
        Args:
            context: Help context
        """
        help_info = self.help_content.get(context, {})
        title = help_info.get('title', 'Help')
        content = help_info.get('content', 'No help available for this context.')
        
        # Create help dialog
        dialog = tk.Toplevel(self.main_window.root)
        dialog.title(title)
        dialog.geometry("500x400")
        dialog.configure(bg=self.style_manager.get_color("bg"))
        
        # Help content
        text_widget = tk.Text(dialog, wrap=tk.WORD, 
                             bg=self.style_manager.get_color("bg"),
                             fg=self.style_manager.get_color("fg"),
                             font=self.style_manager.get_font("default"))
        text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        text_widget.insert(tk.END, content)
        text_widget.configure(state='disabled')
        
        # Close button
        close_button = ttk.Button(dialog, text="Close", 
                                 command=dialog.destroy)
        close_button.pack(pady=10)
    
    def _show_general_help(self) -> None:
        """Show general application help."""
        general_help = '''
Offline AI Tool for Dictation & Document Processing

This application provides comprehensive offline AI capabilities for:
• Speech-to-text transcription
• Document processing and analysis
• Content search and summarization
• Multi-format export capabilities

Navigation:
• Use tabs to switch between Audio and Document processing
• Press F1 for context-sensitive help
• Use Ctrl+S to save current work
• Use Ctrl+O to open files

For specific help with each feature, navigate to the relevant tab and press F1.
        '''
        
        messagebox.showinfo("Application Help", general_help)
    
    def show_progress(self, title: str, message: str, 
                     cancellable: bool = False) -> Dict[str, Any]:
        """Show progress dialog.
        
        Args:
            title: Dialog title
            message: Progress message
            cancellable: Whether operation can be cancelled
            
        Returns:
            Progress dialog components
        """
        dialog_id = f"progress_{len(self.progress_dialogs)}"
        
        progress_dialog = self.style_manager.create_progress_dialog(
            self.main_window.root, title
        )
        
        progress_dialog['label'].configure(text=message)
        
        if not cancellable:
            progress_dialog['cancel_button'].configure(state='disabled')
        
        self.progress_dialogs[dialog_id] = progress_dialog
        
        return progress_dialog
    
    def update_progress(self, dialog: Dict[str, Any], progress: int, 
                       message: str = None) -> None:
        """Update progress dialog.
        
        Args:
            dialog: Progress dialog components
            progress: Progress percentage (0-100)
            message: Optional message update
        """
        try:
            dialog['progress']['value'] = progress
            
            if message:
                dialog['label'].configure(text=message)
            
            dialog['dialog'].update()
        except tk.TclError:
            # Dialog was closed
            pass
    
    def close_progress(self, dialog: Dict[str, Any]) -> None:
        """Close progress dialog.
        
        Args:
            dialog: Progress dialog to close
        """
        try:
            dialog['dialog'].destroy()
        except tk.TclError:
            pass
    
    def run_background_task(self, task_func: Callable, 
                           progress_title: str = "Processing",
                           progress_message: str = "Please wait...",
                           completion_callback: Callable = None) -> None:
        """Run a task in the background with progress indication.
        
        Args:
            task_func: Function to run in background
            progress_title: Progress dialog title
            progress_message: Progress dialog message
            completion_callback: Callback when task completes
        """
        # Show progress dialog
        progress_dialog = self.show_progress(progress_title, progress_message, True)
        
        def task_wrapper():
            try:
                result = task_func()
                
                # Close progress dialog
                self.main_window.root.after(0, lambda: self.close_progress(progress_dialog))
                
                # Call completion callback
                if completion_callback:
                    self.main_window.root.after(0, lambda: completion_callback(result))
                    
            except Exception as e:
                # Close progress dialog
                self.main_window.root.after(0, lambda: self.close_progress(progress_dialog))
                
                # Show error
                self.main_window.root.after(0, lambda: self._handle_integration_error(
                    "Background task failed", e
                ))
        
        # Start background thread
        thread = threading.Thread(target=task_wrapper, daemon=True)
        thread.start()
    
    def apply_cross_platform_fixes(self) -> None:
        """Apply cross-platform compatibility fixes."""
        system = platform.system()
        
        if system == "Windows":
            self._apply_windows_fixes()
        elif system == "Darwin":  # macOS
            self._apply_macos_fixes()
        elif system == "Linux":
            self._apply_linux_fixes()
    
    def _apply_windows_fixes(self) -> None:
        """Apply Windows-specific fixes."""
        # High DPI awareness
        try:
            from ctypes import windll
            windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
        
        # Windows-specific styling
        self.style_manager.style.theme_use('vista')
    
    def _apply_macos_fixes(self) -> None:
        """Apply macOS-specific fixes."""
        # macOS-specific styling
        self.style_manager.style.theme_use('aqua')
        
        # Menu bar integration
        if hasattr(self.main_window, 'create_menu_bar'):
            self.main_window.create_menu_bar()
    
    def _apply_linux_fixes(self) -> None:
        """Apply Linux-specific fixes."""
        # Linux-specific styling
        self.style_manager.style.theme_use('clam')
    
    def setup_keyboard_shortcuts(self) -> None:
        """Setup global keyboard shortcuts."""
        root = self.main_window.root
        
        # File operations
        root.bind('<Control-o>', lambda e: self._handle_open_file())
        root.bind('<Control-s>', lambda e: self._handle_save_file())
        root.bind('<Control-n>', lambda e: self._handle_new_file())
        
        # Edit operations
        root.bind('<Control-z>', lambda e: self._handle_undo())
        root.bind('<Control-y>', lambda e: self._handle_redo())
        root.bind('<Control-c>', lambda e: self._handle_copy())
        root.bind('<Control-v>', lambda e: self._handle_paste())
        
        # Application operations
        root.bind('<F11>', lambda e: self._toggle_fullscreen())
        root.bind('<Control-q>', lambda e: self._handle_quit())
        
        # Tab navigation
        root.bind('<Control-Tab>', lambda e: self._next_tab())
        root.bind('<Control-Shift-Tab>', lambda e: self._previous_tab())
    
    def _handle_open_file(self) -> None:
        """Handle open file shortcut."""
        # Delegate to current tab
        current_tab = self._get_current_tab()
        if hasattr(current_tab, 'open_file'):
            current_tab.open_file()
    
    def _handle_save_file(self) -> None:
        """Handle save file shortcut."""
        current_tab = self._get_current_tab()
        if hasattr(current_tab, 'save_file'):
            current_tab.save_file()
    
    def _handle_new_file(self) -> None:
        """Handle new file shortcut."""
        current_tab = self._get_current_tab()
        if hasattr(current_tab, 'new_file'):
            current_tab.new_file()
    
    def _handle_undo(self) -> None:
        """Handle undo shortcut."""
        current_tab = self._get_current_tab()
        if hasattr(current_tab, 'undo'):
            current_tab.undo()
    
    def _handle_redo(self) -> None:
        """Handle redo shortcut."""
        current_tab = self._get_current_tab()
        if hasattr(current_tab, 'redo'):
            current_tab.redo()
    
    def _handle_copy(self) -> None:
        """Handle copy shortcut."""
        focused = self.main_window.root.focus_get()
        if hasattr(focused, 'event_generate'):
            focused.event_generate('<<Copy>>')
    
    def _handle_paste(self) -> None:
        """Handle paste shortcut."""
        focused = self.main_window.root.focus_get()
        if hasattr(focused, 'event_generate'):
            focused.event_generate('<<Paste>>')
    
    def _toggle_fullscreen(self) -> None:
        """Toggle fullscreen mode."""
        current_state = self.main_window.root.attributes('-fullscreen')
        self.main_window.root.attributes('-fullscreen', not current_state)
    
    def _handle_quit(self) -> None:
        """Handle quit application."""
        if hasattr(self.main_window, 'on_closing'):
            self.main_window.on_closing()
        else:
            self.main_window.root.quit()
    
    def _next_tab(self) -> None:
        """Switch to next tab."""
        if hasattr(self.main_window, 'notebook'):
            current = self.main_window.notebook.index('current')
            total = self.main_window.notebook.index('end')
            next_tab = (current + 1) % total
            self.main_window.notebook.select(next_tab)
    
    def _previous_tab(self) -> None:
        """Switch to previous tab."""
        if hasattr(self.main_window, 'notebook'):
            current = self.main_window.notebook.index('current')
            total = self.main_window.notebook.index('end')
            prev_tab = (current - 1) % total
            self.main_window.notebook.select(prev_tab)
    
    def _get_current_tab(self) -> Any:
        """Get currently active tab component."""
        if hasattr(self.main_window, 'notebook'):
            current_tab_id = self.main_window.notebook.select()
            tab_text = self.main_window.notebook.tab(current_tab_id, 'text')
            
            if 'Audio' in tab_text:
                return self.components.get('audio_tab')
            elif 'Document' in tab_text:
                return self.components.get('document_tab')
        
        return None
    
    def get_component_status(self) -> Dict[str, str]:
        """Get status of all components.
        
        Returns:
            Dictionary of component statuses
        """
        return {name: state.value for name, state in self.component_states.items()}
    
    def restart_component(self, component_name: str) -> bool:
        """Restart a failed component.
        
        Args:
            component_name: Name of component to restart
            
        Returns:
            True if restart successful
        """
        if component_name not in self.components:
            return False
        
        try:
            component = self.components[component_name]
            
            # Call restart method if available
            if hasattr(component, 'restart'):
                component.restart()
            
            self.component_states[component_name] = IntegrationState.READY
            
            self.style_manager.show_message(
                self.main_window.root,
                f"Component {component_name} restarted successfully",
                MessageType.SUCCESS
            )
            
            return True
            
        except Exception as e:
            self._handle_component_error(component_name, e)
            return False
    
    def cleanup(self) -> None:
        """Clean up integration resources."""
        # Close all progress dialogs
        for dialog in self.progress_dialogs.values():
            try:
                dialog['dialog'].destroy()
            except tk.TclError:
                pass
        
        self.progress_dialogs.clear()
        
        # Cancel background tasks
        for task in self.background_tasks.values():
            if hasattr(task, 'cancel'):
                task.cancel()
        
        self.background_tasks.clear()
        
        # Cleanup components
        for component in self.components.values():
            if hasattr(component, 'cleanup'):
                try:
                    component.cleanup()
                except Exception:
                    pass


def initialize_gui_integration(main_window: MainWindow) -> ComponentManager:
    """Initialize GUI integration and polish.
    
    Args:
        main_window: Main application window
        
    Returns:
        Component manager instance
    """
    # Get or create style manager
    style_manager = get_style_manager()
    if not style_manager:
        style_manager = StyleManager(main_window.root)
    
    # Create component manager
    component_manager = ComponentManager(main_window, style_manager)
    
    # Apply cross-platform fixes
    component_manager.apply_cross_platform_fixes()
    
    # Setup keyboard shortcuts
    component_manager.setup_keyboard_shortcuts()
    
    return component_manager
