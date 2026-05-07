"""GUI Style Manager for consistent styling and theming.

This module provides comprehensive styling and theming capabilities including:
- Consistent color schemes and fonts across all components
- Loading animations and progress indicators
- Error handling and user feedback systems
- Help system and tooltips
- Accessibility features and compliance
"""

import tkinter as tk
from tkinter import ttk, font
from typing import Dict, Any, Optional, Callable
import threading
import time
from enum import Enum
from pathlib import Path
import json


class Theme(Enum):
    """Available themes for the application."""
    LIGHT = "light"
    DARK = "dark"
    HIGH_CONTRAST = "high_contrast"
    BLUE = "blue"


class MessageType(Enum):
    """Message types for user feedback."""
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"


class StyleManager:
    """Manages consistent styling and theming across the application."""
    
    # Color schemes for different themes
    THEMES = {
        Theme.LIGHT: {
            "bg": "#FFFFFF",
            "fg": "#000000",
            "select_bg": "#0078D4",
            "select_fg": "#FFFFFF",
            "button_bg": "#F0F0F0",
            "button_fg": "#000000",
            "button_active": "#E0E0E0",
            "entry_bg": "#FFFFFF",
            "entry_fg": "#000000",
            "frame_bg": "#F8F8F8",
            "accent": "#0078D4",
            "success": "#107C10",
            "warning": "#FF8C00",
            "error": "#D13438",
            "info": "#0078D4",
            "border": "#D1D1D1",
            "disabled": "#A0A0A0"
        },
        Theme.DARK: {
            "bg": "#1E1E1E",
            "fg": "#FFFFFF",
            "select_bg": "#0078D4",
            "select_fg": "#FFFFFF",
            "button_bg": "#2D2D2D",
            "button_fg": "#FFFFFF",
            "button_active": "#3D3D3D",
            "entry_bg": "#2D2D2D",
            "entry_fg": "#FFFFFF",
            "frame_bg": "#252525",
            "accent": "#0078D4",
            "success": "#107C10",
            "warning": "#FF8C00",
            "error": "#D13438",
            "info": "#0078D4",
            "border": "#404040",
            "disabled": "#606060"
        },
        Theme.HIGH_CONTRAST: {
            "bg": "#000000",
            "fg": "#FFFFFF",
            "select_bg": "#FFFF00",
            "select_fg": "#000000",
            "button_bg": "#000000",
            "button_fg": "#FFFFFF",
            "button_active": "#FFFFFF",
            "entry_bg": "#000000",
            "entry_fg": "#FFFFFF",
            "frame_bg": "#000000",
            "accent": "#FFFF00",
            "success": "#00FF00",
            "warning": "#FFFF00",
            "error": "#FF0000",
            "info": "#00FFFF",
            "border": "#FFFFFF",
            "disabled": "#808080"
        },
        Theme.BLUE: {
            "bg": "#F0F8FF",
            "fg": "#000080",
            "select_bg": "#4169E1",
            "select_fg": "#FFFFFF",
            "button_bg": "#E6F3FF",
            "button_fg": "#000080",
            "button_active": "#D6E9FF",
            "entry_bg": "#FFFFFF",
            "entry_fg": "#000080",
            "frame_bg": "#F8FCFF",
            "accent": "#4169E1",
            "success": "#228B22",
            "warning": "#FF8C00",
            "error": "#DC143C",
            "info": "#4169E1",
            "border": "#B0C4DE",
            "disabled": "#A0A0A0"
        }
    }
    
    # Font configurations
    FONTS = {
        "default": ("Segoe UI", 9),
        "heading": ("Segoe UI", 12, "bold"),
        "subheading": ("Segoe UI", 10, "bold"),
        "code": ("Consolas", 9),
        "small": ("Segoe UI", 8),
        "large": ("Segoe UI", 11)
    }
    
    def __init__(self, root: tk.Tk, theme: Theme = Theme.LIGHT):
        """Initialize the style manager.
        
        Args:
            root: Root Tkinter window
            theme: Initial theme to apply
        """
        self.root = root
        self.current_theme = theme
        self.style = ttk.Style()
        self.colors = self.THEMES[theme]
        self.fonts = {}
        
        # Animation and feedback state
        self.animations = {}
        self.loading_widgets = {}
        self.tooltip_widgets = {}
        
        # Initialize fonts and styles
        self._initialize_fonts()
        self._configure_styles()
        
        # Load user preferences
        self._load_preferences()
    
    def _initialize_fonts(self) -> None:
        """Initialize font objects."""
        for name, config in self.FONTS.items():
            try:
                self.fonts[name] = font.Font(family=config[0], size=config[1],
                                           weight=config[2] if len(config) > 2 else "normal")
            except Exception:
                # Fallback to default font
                self.fonts[name] = font.Font(family="TkDefaultFont", size=config[1])
    
    def _configure_styles(self) -> None:
        """Configure ttk styles based on current theme."""
        colors = self.colors
        
        # Configure general styles
        self.style.theme_use('clam')
        
        # Frame styles
        self.style.configure('TFrame', background=colors["frame_bg"])
        self.style.configure('Card.TFrame', background=colors["bg"], relief="raised", borderwidth=1)
        
        # Label styles
        self.style.configure('TLabel', background=colors["frame_bg"], foreground=colors["fg"])
        self.style.configure('Heading.TLabel', font=self.fonts["heading"])
        self.style.configure('Subheading.TLabel', font=self.fonts["subheading"])
        self.style.configure('Code.TLabel', font=self.fonts["code"])
        self.style.configure('Success.TLabel', foreground=colors["success"])
        self.style.configure('Warning.TLabel', foreground=colors["warning"])
        self.style.configure('Error.TLabel', foreground=colors["error"])
        self.style.configure('Info.TLabel', foreground=colors["info"])
        
        # Button styles
        self.style.configure('TButton',
                           background=colors["button_bg"],
                           foreground=colors["button_fg"],
                           borderwidth=1,
                           focuscolor='none')
        self.style.map('TButton',
                      background=[('active', colors["button_active"]),
                                ('pressed', colors["select_bg"])])
        
        # Primary button style
        self.style.configure('Primary.TButton',
                           background=colors["accent"],
                           foreground=colors["select_fg"])
        self.style.map('Primary.TButton',
                      background=[('active', colors["select_bg"]),
                                ('pressed', colors["accent"])])
        
        # Entry styles
        self.style.configure('TEntry',
                           fieldbackground=colors["entry_bg"],
                           foreground=colors["entry_fg"],
                           borderwidth=1)
        
        # Combobox styles
        self.style.configure('TCombobox',
                           fieldbackground=colors["entry_bg"],
                           foreground=colors["entry_fg"])
        
        # Notebook styles
        self.style.configure('TNotebook', background=colors["frame_bg"])
        self.style.configure('TNotebook.Tab',
                           background=colors["button_bg"],
                           foreground=colors["button_fg"],
                           padding=[10, 5])
        self.style.map('TNotebook.Tab',
                      background=[('selected', colors["accent"]),
                                ('active', colors["button_active"])])
        
        # Treeview styles
        self.style.configure('Treeview',
                           background=colors["bg"],
                           foreground=colors["fg"],
                           fieldbackground=colors["bg"])
        self.style.map('Treeview',
                      background=[('selected', colors["select_bg"])],
                      foreground=[('selected', colors["select_fg"])])
        
        # Progressbar styles
        self.style.configure('TProgressbar',
                           background=colors["accent"],
                           troughcolor=colors["frame_bg"])
        
        # Scrollbar styles
        self.style.configure('TScrollbar',
                           background=colors["button_bg"],
                           troughcolor=colors["frame_bg"],
                           arrowcolor=colors["fg"])
    
    def set_theme(self, theme: Theme) -> None:
        """Change the application theme.
        
        Args:
            theme: New theme to apply
        """
        self.current_theme = theme
        self.colors = self.THEMES[theme]
        self._configure_styles()
        self._save_preferences()
        
        # Update root window colors
        self.root.configure(bg=self.colors["bg"])
    
    def get_color(self, color_name: str) -> str:
        """Get a color from the current theme.
        
        Args:
            color_name: Name of the color
            
        Returns:
            Color value as hex string
        """
        return self.colors.get(color_name, "#000000")
    
    def get_font(self, font_name: str) -> font.Font:
        """Get a font object.
        
        Args:
            font_name: Name of the font
            
        Returns:
            Font object
        """
        return self.fonts.get(font_name, self.fonts["default"])
    
    def create_loading_indicator(self, parent: tk.Widget, text: str = "Loading...") -> ttk.Frame:
        """Create a loading indicator widget.
        
        Args:
            parent: Parent widget
            text: Loading text to display
            
        Returns:
            Loading indicator frame
        """
        frame = ttk.Frame(parent)
        
        # Progress bar
        progress = ttk.Progressbar(frame, mode='indeterminate', length=200)
        progress.pack(pady=10)
        
        # Loading text
        label = ttk.Label(frame, text=text)
        label.pack()
        
        # Start animation
        progress.start(10)
        
        # Store reference for cleanup
        widget_id = id(frame)
        self.loading_widgets[widget_id] = progress
        
        return frame
    
    def remove_loading_indicator(self, frame: ttk.Frame) -> None:
        """Remove a loading indicator.
        
        Args:
            frame: Loading indicator frame to remove
        """
        widget_id = id(frame)
        if widget_id in self.loading_widgets:
            self.loading_widgets[widget_id].stop()
            del self.loading_widgets[widget_id]
        
        frame.destroy()
    
    def show_message(self, parent: tk.Widget, message: str, 
                    message_type: MessageType = MessageType.INFO,
                    duration: int = 3000) -> None:
        """Show a temporary message to the user.
        
        Args:
            parent: Parent widget
            message: Message text
            message_type: Type of message
            duration: Duration in milliseconds
        """
        # Create message frame
        message_frame = ttk.Frame(parent, style='Card.TFrame')
        
        # Choose appropriate style based on message type
        style_map = {
            MessageType.INFO: 'Info.TLabel',
            MessageType.SUCCESS: 'Success.TLabel',
            MessageType.WARNING: 'Warning.TLabel',
            MessageType.ERROR: 'Error.TLabel'
        }
        
        # Message label
        label = ttk.Label(message_frame, text=message, 
                         style=style_map[message_type])
        label.pack(padx=10, pady=5)
        
        # Position at top of parent
        message_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)
        
        # Auto-remove after duration
        def remove_message():
            try:
                message_frame.destroy()
            except tk.TclError:
                pass
        
        parent.after(duration, remove_message)
    
    def add_tooltip(self, widget: tk.Widget, text: str) -> None:
        """Add a tooltip to a widget.
        
        Args:
            widget: Widget to add tooltip to
            text: Tooltip text
        """
        def on_enter(event):
            tooltip = tk.Toplevel()
            tooltip.wm_overrideredirect(True)
            tooltip.configure(bg=self.colors["frame_bg"], relief="solid", borderwidth=1)
            
            label = tk.Label(tooltip, text=text,
                           bg=self.colors["frame_bg"],
                           fg=self.colors["fg"],
                           font=self.fonts["small"],
                           padx=5, pady=3)
            label.pack()
            
            # Position tooltip
            x = widget.winfo_rootx() + 20
            y = widget.winfo_rooty() + widget.winfo_height() + 5
            tooltip.geometry(f"+{x}+{y}")
            
            # Store tooltip reference
            widget.tooltip = tooltip
        
        def on_leave(event):
            if hasattr(widget, 'tooltip'):
                widget.tooltip.destroy()
                del widget.tooltip
        
        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)
    
    def create_progress_dialog(self, parent: tk.Widget, title: str = "Processing") -> Dict[str, Any]:
        """Create a progress dialog.
        
        Args:
            parent: Parent widget
            title: Dialog title
            
        Returns:
            Dictionary with dialog components
        """
        dialog = tk.Toplevel(parent)
        dialog.title(title)
        dialog.geometry("300x120")
        dialog.resizable(False, False)
        dialog.configure(bg=self.colors["bg"])
        
        # Center dialog
        dialog.transient(parent)
        dialog.grab_set()
        
        # Progress label
        label = ttk.Label(dialog, text="Initializing...")
        label.pack(pady=10)
        
        # Progress bar
        progress = ttk.Progressbar(dialog, length=250, mode='determinate')
        progress.pack(pady=5)
        
        # Cancel button
        cancel_button = ttk.Button(dialog, text="Cancel")
        cancel_button.pack(pady=10)
        
        return {
            'dialog': dialog,
            'label': label,
            'progress': progress,
            'cancel_button': cancel_button
        }
    
    def animate_widget(self, widget: tk.Widget, animation_type: str = "fade_in",
                      duration: int = 500, callback: Callable = None) -> None:
        """Animate a widget.
        
        Args:
            widget: Widget to animate
            animation_type: Type of animation
            duration: Animation duration in milliseconds
            callback: Optional callback when animation completes
        """
        if animation_type == "fade_in":
            self._fade_in_animation(widget, duration, callback)
        elif animation_type == "fade_out":
            self._fade_out_animation(widget, duration, callback)
        elif animation_type == "slide_in":
            self._slide_in_animation(widget, duration, callback)
    
    def _fade_in_animation(self, widget: tk.Widget, duration: int, callback: Callable) -> None:
        """Fade in animation."""
        steps = 20
        step_duration = duration // steps
        
        def animate_step(step):
            if step <= steps:
                alpha = step / steps
                # Note: Tkinter doesn't support alpha transparency directly
                # This is a placeholder for animation logic
                widget.after(step_duration, lambda: animate_step(step + 1))
            elif callback:
                callback()
        
        animate_step(0)
    
    def _fade_out_animation(self, widget: tk.Widget, duration: int, callback: Callable) -> None:
        """Fade out animation."""
        steps = 20
        step_duration = duration // steps
        
        def animate_step(step):
            if step <= steps:
                alpha = 1 - (step / steps)
                # Note: Tkinter doesn't support alpha transparency directly
                # This is a placeholder for animation logic
                widget.after(step_duration, lambda: animate_step(step + 1))
            elif callback:
                callback()
        
        animate_step(0)
    
    def _slide_in_animation(self, widget: tk.Widget, duration: int, callback: Callable) -> None:
        """Slide in animation."""
        # Placeholder for slide animation
        if callback:
            widget.after(duration, callback)
    
    def apply_accessibility_features(self, widget: tk.Widget) -> None:
        """Apply accessibility features to a widget.
        
        Args:
            widget: Widget to enhance for accessibility
        """
        # High contrast support
        if self.current_theme == Theme.HIGH_CONTRAST:
            if isinstance(widget, (ttk.Button, tk.Button)):
                widget.configure(relief="raised", borderwidth=2)
        
        # Keyboard navigation
        if isinstance(widget, (ttk.Button, tk.Button, ttk.Entry, tk.Entry)):
            widget.configure(takefocus=True)
        
        # Screen reader support (placeholder)
        # In a real implementation, this would integrate with screen reader APIs
    
    def create_help_button(self, parent: tk.Widget, help_text: str) -> ttk.Button:
        """Create a help button with tooltip.
        
        Args:
            parent: Parent widget
            help_text: Help text to display
            
        Returns:
            Help button widget
        """
        help_button = ttk.Button(parent, text="?", width=3)
        self.add_tooltip(help_button, help_text)
        return help_button
    
    def _load_preferences(self) -> None:
        """Load user preferences from file."""
        try:
            prefs_file = Path.home() / ".offline_ai_tool" / "preferences.json"
            if prefs_file.exists():
                with open(prefs_file, 'r') as f:
                    prefs = json.load(f)
                
                theme_name = prefs.get('theme', Theme.LIGHT.value)
                try:
                    self.current_theme = Theme(theme_name)
                    self.colors = self.THEMES[self.current_theme]
                except ValueError:
                    pass  # Use default theme
        except Exception:
            pass  # Use defaults
    
    def _save_preferences(self) -> None:
        """Save user preferences to file."""
        try:
            prefs_dir = Path.home() / ".offline_ai_tool"
            prefs_dir.mkdir(exist_ok=True)
            
            prefs = {
                'theme': self.current_theme.value
            }
            
            with open(prefs_dir / "preferences.json", 'w') as f:
                json.dump(prefs, f, indent=2)
        except Exception:
            pass  # Ignore save errors
    
    def cleanup(self) -> None:
        """Clean up resources."""
        # Stop all loading animations
        for progress in self.loading_widgets.values():
            try:
                progress.stop()
            except Exception:
                pass
        
        self.loading_widgets.clear()
        self.animations.clear()
        self.tooltip_widgets.clear()


class AccessibilityManager:
    """Manages accessibility features for the application."""
    
    def __init__(self, style_manager: StyleManager):
        """Initialize accessibility manager.
        
        Args:
            style_manager: Style manager instance
        """
        self.style_manager = style_manager
        self.high_contrast_mode = False
        self.large_font_mode = False
        self.keyboard_navigation = True
    
    def enable_high_contrast(self) -> None:
        """Enable high contrast mode."""
        self.high_contrast_mode = True
        self.style_manager.set_theme(Theme.HIGH_CONTRAST)
    
    def disable_high_contrast(self) -> None:
        """Disable high contrast mode."""
        self.high_contrast_mode = False
        self.style_manager.set_theme(Theme.LIGHT)
    
    def enable_large_fonts(self) -> None:
        """Enable large font mode."""
        self.large_font_mode = True
        # Increase font sizes
        for font_obj in self.style_manager.fonts.values():
            current_size = font_obj.cget("size")
            font_obj.configure(size=current_size + 2)
    
    def disable_large_fonts(self) -> None:
        """Disable large font mode."""
        self.large_font_mode = False
        # Reset font sizes
        for font_obj in self.style_manager.fonts.values():
            current_size = font_obj.cget("size")
            font_obj.configure(size=max(8, current_size - 2))
    
    def setup_keyboard_navigation(self, root: tk.Widget) -> None:
        """Setup keyboard navigation for the application.
        
        Args:
            root: Root widget
        """
        def on_tab_navigation(event):
            # Custom tab navigation logic
            pass
        
        def on_escape(event):
            # Close dialogs or cancel operations
            pass
        
        root.bind('<Tab>', on_tab_navigation)
        root.bind('<Escape>', on_escape)
        root.bind('<F1>', lambda e: self._show_help())
    
    def _show_help(self) -> None:
        """Show help dialog."""
        # Placeholder for help system
        pass


# Global style manager instance
_style_manager = None

def get_style_manager() -> Optional[StyleManager]:
    """Get the global style manager instance."""
    return _style_manager

def initialize_style_manager(root: tk.Tk, theme: Theme = Theme.LIGHT) -> StyleManager:
    """Initialize the global style manager.
    
    Args:
        root: Root Tkinter window
        theme: Initial theme
        
    Returns:
        Style manager instance
    """
    global _style_manager
    _style_manager = StyleManager(root, theme)
    return _style_manager
