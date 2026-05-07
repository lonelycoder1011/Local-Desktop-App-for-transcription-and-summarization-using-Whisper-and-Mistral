"""Advanced Results Viewer Component.

This module provides a comprehensive results viewer widget with advanced features including:
- Rich text display with syntax highlighting for different content types
- Advanced search result highlighting with multiple highlight types
- Export functionality integration with multiple formats
- Content editing capabilities with find and replace functionality
- Text formatting tools and content comparison views
- Print preview and printing support
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, filedialog, messagebox, font
from typing import Optional, Dict, Any, List, Tuple, Callable
import re
from enum import Enum
from pathlib import Path
import json
import threading
import time

try:
    import pygments
    from pygments.lexers import get_lexer_by_name, guess_lexer
    from pygments.formatters import get_formatter_by_name
    PYGMENTS_AVAILABLE = True
except ImportError:
    PYGMENTS_AVAILABLE = False


class ContentType(Enum):
    """Content type for syntax highlighting."""
    PLAIN_TEXT = "text"
    JSON = "json"
    XML = "xml"
    HTML = "html"
    MARKDOWN = "markdown"
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    CSS = "css"
    SQL = "sql"
    LOG = "log"


class HighlightType(Enum):
    """Highlight type for search results."""
    SEARCH_MATCH = "search_match"
    KEYWORD = "keyword"
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"
    SUCCESS = "success"


class ViewMode(Enum):
    """View mode for content display."""
    EDIT = "edit"
    READ_ONLY = "read_only"
    PREVIEW = "preview"
    COMPARISON = "comparison"


class ResultViewer:
    """Advanced results viewer widget with rich text display and editing capabilities."""
    
    # Highlight colors for different types
    HIGHLIGHT_COLORS = {
        HighlightType.SEARCH_MATCH: {"background": "#FFFF00", "foreground": "#000000"},
        HighlightType.KEYWORD: {"background": "#E6F3FF", "foreground": "#0066CC"},
        HighlightType.ERROR: {"background": "#FFE6E6", "foreground": "#CC0000"},
        HighlightType.WARNING: {"background": "#FFF2E6", "foreground": "#FF6600"},
        HighlightType.INFO: {"background": "#E6F7FF", "foreground": "#0080FF"},
        HighlightType.SUCCESS: {"background": "#E6FFE6", "foreground": "#00AA00"},
    }
    
    def __init__(self, parent: tk.Widget, settings: Optional[Dict] = None):
        """Initialize the results viewer widget.
        
        Args:
            parent: Parent widget
            settings: Optional settings dictionary
        """
        self.parent = parent
        self.settings = settings or {}
        self.frame = None
        self.text_widget = None
        self.toolbar_frame = None
        self.status_frame = None
        self.find_frame = None
        
        # State variables
        self.content_type = ContentType.PLAIN_TEXT
        self.view_mode = ViewMode.EDIT
        self.current_content = ""
        self.original_content = ""
        self.is_modified = False
        self.current_file_path = None
        
        # Search and highlight state
        self.search_term = ""
        self.search_matches = []
        self.current_match_index = -1
        self.highlight_tags = {}
        
        # Callbacks
        self.content_changed_callback = None
        self.export_callback = None
        
        # Font settings
        self.default_font = ("Consolas", 11)
        self.current_font_size = 11
        
        # Initialize highlight tags
        self._setup_highlight_tags()
    
    def create_widget(self) -> ttk.Frame:
        """Create the results viewer widget.
        
        Returns:
            Results viewer frame with all components
        """
        self.frame = ttk.Frame(self.parent)
        
        # Create main layout
        self._create_toolbar()
        self._create_text_widget()
        self._create_find_replace_panel()
        self._create_status_bar()
        
        return self.frame
    
    def _create_toolbar(self) -> None:
        """Create the toolbar with formatting and editing controls."""
        self.toolbar_frame = ttk.Frame(self.frame)
        self.toolbar_frame.grid(row=0, column=0, sticky="ew", padx=5, pady=2)
        
        # File operations
        ttk.Button(self.toolbar_frame, text="📂", command=self._open_file, width=3).grid(row=0, column=0, padx=1)
        ttk.Button(self.toolbar_frame, text="💾", command=self._save_file, width=3).grid(row=0, column=1, padx=1)
        ttk.Button(self.toolbar_frame, text="📄", command=self._new_file, width=3).grid(row=0, column=2, padx=1)
        
        ttk.Separator(self.toolbar_frame, orient="vertical").grid(row=0, column=3, sticky="ns", padx=5)
        
        # Edit operations
        ttk.Button(self.toolbar_frame, text="↶", command=self._undo, width=3).grid(row=0, column=4, padx=1)
        ttk.Button(self.toolbar_frame, text="↷", command=self._redo, width=3).grid(row=0, column=5, padx=1)
        ttk.Button(self.toolbar_frame, text="📋", command=self._copy, width=3).grid(row=0, column=6, padx=1)
        ttk.Button(self.toolbar_frame, text="📄", command=self._paste, width=3).grid(row=0, column=7, padx=1)
        
        ttk.Separator(self.toolbar_frame, orient="vertical").grid(row=0, column=8, sticky="ns", padx=5)
        
        # Search operations
        ttk.Button(self.toolbar_frame, text="🔍", command=self._show_find_panel, width=3).grid(row=0, column=9, padx=1)
        ttk.Button(self.toolbar_frame, text="🔄", command=self._show_replace_panel, width=3).grid(row=0, column=10, padx=1)
        
        ttk.Separator(self.toolbar_frame, orient="vertical").grid(row=0, column=11, sticky="ns", padx=5)
        
        # View mode
        ttk.Label(self.toolbar_frame, text="Mode:").grid(row=0, column=12, padx=5)
        self.mode_var = tk.StringVar(value=self.view_mode.value)
        mode_combo = ttk.Combobox(self.toolbar_frame, textvariable=self.mode_var,
                                 values=[mode.value for mode in ViewMode], width=10)
        mode_combo.grid(row=0, column=13, padx=2)
        mode_combo.bind('<<ComboboxSelected>>', self._on_mode_change)
        
        # Content type
        ttk.Label(self.toolbar_frame, text="Type:").grid(row=0, column=14, padx=5)
        self.type_var = tk.StringVar(value=self.content_type.value)
        type_combo = ttk.Combobox(self.toolbar_frame, textvariable=self.type_var,
                                 values=[ct.value for ct in ContentType], width=10)
        type_combo.grid(row=0, column=15, padx=2)
        type_combo.bind('<<ComboboxSelected>>', self._on_type_change)
        
        # Font size
        ttk.Label(self.toolbar_frame, text="Size:").grid(row=0, column=16, padx=5)
        self.font_size_var = tk.StringVar(value=str(self.current_font_size))
        font_spin = ttk.Spinbox(self.toolbar_frame, from_=8, to=24, width=5,
                               textvariable=self.font_size_var, command=self._on_font_size_change)
        font_spin.grid(row=0, column=17, padx=2)
        
        # Export button
        ttk.Button(self.toolbar_frame, text="📤", command=self._export_content, width=3).grid(row=0, column=18, padx=5)
        
        # Configure column weights
        self.toolbar_frame.columnconfigure(18, weight=1)
    
    def _create_text_widget(self) -> None:
        """Create the main text widget with scrollbars."""
        text_frame = ttk.Frame(self.frame)
        text_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        
        # Create text widget with scrollbars
        self.text_widget = tk.Text(text_frame, wrap="word", undo=True, maxundo=50,
                                  font=self.default_font, bg="white", fg="black")
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(text_frame, orient="vertical", command=self.text_widget.yview)
        h_scrollbar = ttk.Scrollbar(text_frame, orient="horizontal", command=self.text_widget.xview)
        self.text_widget.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Grid layout
        self.text_widget.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        # Configure weights
        text_frame.rowconfigure(0, weight=1)
        text_frame.columnconfigure(0, weight=1)
        
        # Bind events
        self.text_widget.bind('<KeyRelease>', self._on_content_change)
        self.text_widget.bind('<Button-1>', self._on_content_change)
        self.text_widget.bind('<Control-f>', lambda e: self._show_find_panel())
        self.text_widget.bind('<Control-h>', lambda e: self._show_replace_panel())
        self.text_widget.bind('<Control-s>', lambda e: self._save_file())
        self.text_widget.bind('<Control-o>', lambda e: self._open_file())
        self.text_widget.bind('<Control-n>', lambda e: self._new_file())
    
    def _create_find_replace_panel(self) -> None:
        """Create the find and replace panel."""
        self.find_frame = ttk.Frame(self.frame)
        # Initially hidden
        
        # Find controls
        ttk.Label(self.find_frame, text="Find:").grid(row=0, column=0, padx=5, pady=2)
        self.find_var = tk.StringVar()
        find_entry = ttk.Entry(self.find_frame, textvariable=self.find_var, width=20)
        find_entry.grid(row=0, column=1, padx=2, pady=2)
        find_entry.bind('<KeyRelease>', self._on_find_change)
        find_entry.bind('<Return>', self._find_next)
        
        ttk.Button(self.find_frame, text="⬆️", command=self._find_previous, width=3).grid(row=0, column=2, padx=1)
        ttk.Button(self.find_frame, text="⬇️", command=self._find_next, width=3).grid(row=0, column=3, padx=1)
        
        # Replace controls
        ttk.Label(self.find_frame, text="Replace:").grid(row=0, column=4, padx=5, pady=2)
        self.replace_var = tk.StringVar()
        replace_entry = ttk.Entry(self.find_frame, textvariable=self.replace_var, width=20)
        replace_entry.grid(row=0, column=5, padx=2, pady=2)
        replace_entry.bind('<Return>', self._replace_current)
        
        ttk.Button(self.find_frame, text="Replace", command=self._replace_current).grid(row=0, column=6, padx=2)
        ttk.Button(self.find_frame, text="Replace All", command=self._replace_all).grid(row=0, column=7, padx=2)
        
        # Options
        self.case_sensitive_var = tk.BooleanVar()
        ttk.Checkbutton(self.find_frame, text="Case sensitive", 
                       variable=self.case_sensitive_var).grid(row=0, column=8, padx=5)
        
        self.regex_var = tk.BooleanVar()
        ttk.Checkbutton(self.find_frame, text="Regex", 
                       variable=self.regex_var).grid(row=0, column=9, padx=5)
        
        # Close button
        ttk.Button(self.find_frame, text="✕", command=self._hide_find_panel, width=3).grid(row=0, column=10, padx=5)
    
    def _create_status_bar(self) -> None:
        """Create the status bar."""
        self.status_frame = ttk.Frame(self.frame)
        self.status_frame.grid(row=3, column=0, sticky="ew", padx=5, pady=2)
        
        self.status_label = ttk.Label(self.status_frame, text="Ready")
        self.status_label.grid(row=0, column=0, sticky="w")
        
        self.position_label = ttk.Label(self.status_frame, text="Line: 1, Col: 1")
        self.position_label.grid(row=0, column=1, sticky="e")
        
        self.word_count_label = ttk.Label(self.status_frame, text="Words: 0")
        self.word_count_label.grid(row=0, column=2, sticky="e", padx=10)
        
        # Configure weights
        self.status_frame.columnconfigure(0, weight=1)
        self.frame.rowconfigure(1, weight=1)
        self.frame.columnconfigure(0, weight=1)
    
    def _setup_highlight_tags(self) -> None:
        """Setup text widget tags for highlighting."""
        if not self.text_widget:
            return
        
        for highlight_type, colors in self.HIGHLIGHT_COLORS.items():
            tag_name = highlight_type.value
            self.text_widget.tag_configure(tag_name, **colors)
            self.highlight_tags[tag_name] = []
    
    # Event handlers
    def _on_content_change(self, event=None) -> None:
        """Handle content change events."""
        if not self.text_widget:
            return
        
        current_content = self.text_widget.get(1.0, tk.END)
        self.is_modified = current_content != self.original_content
        
        # Update status
        self._update_status()
        
        # Trigger callback
        if self.content_changed_callback:
            self.content_changed_callback(current_content, self.is_modified)
    
    def _on_mode_change(self, event=None) -> None:
        """Handle view mode change."""
        try:
            new_mode = ViewMode(self.mode_var.get())
            self.view_mode = new_mode
            self._apply_view_mode()
        except ValueError:
            pass
    
    def _on_type_change(self, event=None) -> None:
        """Handle content type change."""
        try:
            new_type = ContentType(self.type_var.get())
            self.content_type = new_type
            self._apply_syntax_highlighting()
        except ValueError:
            pass
    
    def _on_font_size_change(self) -> None:
        """Handle font size change."""
        try:
            new_size = int(self.font_size_var.get())
            if 8 <= new_size <= 24:
                self.current_font_size = new_size
                self._update_font()
        except ValueError:
            pass
    
    def _on_find_change(self, event=None) -> None:
        """Handle find text change."""
        self.search_term = self.find_var.get()
        if self.search_term:
            self._perform_search()
        else:
            self._clear_search_highlights()
    
    # File operations
    def _new_file(self) -> None:
        """Create a new file."""
        if self.is_modified:
            if not self._confirm_discard_changes():
                return
        
        self.clear_content()
        self.current_file_path = None
        self.original_content = ""
        self.is_modified = False
        self._update_status("New file created")
    
    def _open_file(self) -> None:
        """Open a file."""
        if self.is_modified:
            if not self._confirm_discard_changes():
                return
        
        file_path = filedialog.askopenfilename(
            title="Open File",
            filetypes=[
                ("Text files", "*.txt"),
                ("JSON files", "*.json"),
                ("XML files", "*.xml"),
                ("HTML files", "*.html"),
                ("Markdown files", "*.md"),
                ("Python files", "*.py"),
                ("All files", "*.*")
            ]
        )
        
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                self.display_content(content)
                self.current_file_path = Path(file_path)
                self.original_content = content
                self.is_modified = False
                
                # Auto-detect content type
                self._auto_detect_content_type(file_path)
                
                self._update_status(f"Opened: {file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to open file: {str(e)}")
    
    def _save_file(self) -> None:
        """Save the current file."""
        if not self.current_file_path:
            self._save_file_as()
            return
        
        try:
            content = self.get_content()
            with open(self.current_file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            self.original_content = content
            self.is_modified = False
            self._update_status(f"Saved: {self.current_file_path}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save file: {str(e)}")
    
    def _save_file_as(self) -> None:
        """Save the file with a new name."""
        file_path = filedialog.asksaveasfilename(
            title="Save File As",
            defaultextension=".txt",
            filetypes=[
                ("Text files", "*.txt"),
                ("JSON files", "*.json"),
                ("XML files", "*.xml"),
                ("HTML files", "*.html"),
                ("Markdown files", "*.md"),
                ("Python files", "*.py"),
                ("All files", "*.*")
            ]
        )
        
        if file_path:
            self.current_file_path = Path(file_path)
            self._save_file()
    
    # Edit operations
    def _undo(self) -> None:
        """Undo last operation."""
        if self.text_widget:
            try:
                self.text_widget.edit_undo()
            except tk.TclError:
                pass
    
    def _redo(self) -> None:
        """Redo last undone operation."""
        if self.text_widget:
            try:
                self.text_widget.edit_redo()
            except tk.TclError:
                pass
    
    def _copy(self) -> None:
        """Copy selected text to clipboard."""
        if self.text_widget:
            try:
                self.text_widget.clipboard_clear()
                selected_text = self.text_widget.selection_get()
                self.text_widget.clipboard_append(selected_text)
            except tk.TclError:
                pass
    
    def _paste(self) -> None:
        """Paste text from clipboard."""
        if self.text_widget:
            try:
                clipboard_text = self.text_widget.clipboard_get()
                self.text_widget.insert(tk.INSERT, clipboard_text)
            except tk.TclError:
                pass
    
    # Search and replace operations
    def _show_find_panel(self) -> None:
        """Show the find panel."""
        self.find_frame.grid(row=2, column=0, sticky="ew", padx=5, pady=2)
        # Focus on find entry
        for widget in self.find_frame.winfo_children():
            if isinstance(widget, ttk.Entry):
                widget.focus_set()
                break
    
    def _show_replace_panel(self) -> None:
        """Show the find and replace panel."""
        self._show_find_panel()
    
    def _hide_find_panel(self) -> None:
        """Hide the find panel."""
        self.find_frame.grid_remove()
        self._clear_search_highlights()
    
    def _perform_search(self) -> None:
        """Perform search and highlight matches."""
        if not self.text_widget or not self.search_term:
            return
        
        self._clear_search_highlights()
        
        content = self.text_widget.get(1.0, tk.END)
        flags = 0 if self.case_sensitive_var.get() else re.IGNORECASE
        
        try:
            if self.regex_var.get():
                pattern = self.search_term
            else:
                pattern = re.escape(self.search_term)
            
            matches = list(re.finditer(pattern, content, flags))
            self.search_matches = []
            
            for match in matches:
                start_pos = self._get_text_position(match.start())
                end_pos = self._get_text_position(match.end())
                
                self.text_widget.tag_add(HighlightType.SEARCH_MATCH.value, start_pos, end_pos)
                self.search_matches.append((start_pos, end_pos))
            
            if self.search_matches:
                self.current_match_index = 0
                self._highlight_current_match()
                self._update_status(f"Found {len(self.search_matches)} matches")
            else:
                self._update_status("No matches found")
                
        except re.error as e:
            self._update_status(f"Regex error: {str(e)}")
    
    def _find_next(self, event=None) -> None:
        """Find next match."""
        if self.search_matches:
            self.current_match_index = (self.current_match_index + 1) % len(self.search_matches)
            self._highlight_current_match()
    
    def _find_previous(self, event=None) -> None:
        """Find previous match."""
        if self.search_matches:
            self.current_match_index = (self.current_match_index - 1) % len(self.search_matches)
            self._highlight_current_match()
    
    def _replace_current(self, event=None) -> None:
        """Replace current match."""
        if not self.search_matches or self.current_match_index < 0:
            return
        
        start_pos, end_pos = self.search_matches[self.current_match_index]
        replacement = self.replace_var.get()
        
        self.text_widget.delete(start_pos, end_pos)
        self.text_widget.insert(start_pos, replacement)
        
        # Update search after replacement
        self._perform_search()
    
    def _replace_all(self) -> None:
        """Replace all matches."""
        if not self.search_matches:
            return
        
        replacement = self.replace_var.get()
        count = 0
        
        # Replace from end to beginning to maintain positions
        for start_pos, end_pos in reversed(self.search_matches):
            self.text_widget.delete(start_pos, end_pos)
            self.text_widget.insert(start_pos, replacement)
            count += 1
        
        self._update_status(f"Replaced {count} matches")
        self._perform_search()
    
    def _clear_search_highlights(self) -> None:
        """Clear all search highlights."""
        if self.text_widget:
            self.text_widget.tag_remove(HighlightType.SEARCH_MATCH.value, 1.0, tk.END)
        self.search_matches = []
        self.current_match_index = -1
    
    def _highlight_current_match(self) -> None:
        """Highlight and scroll to current match."""
        if not self.search_matches or self.current_match_index < 0:
            return
        
        start_pos, end_pos = self.search_matches[self.current_match_index]
        self.text_widget.see(start_pos)
        self.text_widget.mark_set(tk.INSERT, start_pos)
    
    # Utility methods
    def _get_text_position(self, char_index: int) -> str:
        """Convert character index to Tkinter text position."""
        content = self.text_widget.get(1.0, tk.END)
        lines = content[:char_index].split('\n')
        line = len(lines)
        col = len(lines[-1]) if lines else 0
        return f"{line}.{col}"
    
    def _auto_detect_content_type(self, file_path: str) -> None:
        """Auto-detect content type from file extension."""
        ext = Path(file_path).suffix.lower()
        type_mapping = {
            '.json': ContentType.JSON,
            '.xml': ContentType.XML,
            '.html': ContentType.HTML,
            '.htm': ContentType.HTML,
            '.md': ContentType.MARKDOWN,
            '.py': ContentType.PYTHON,
            '.js': ContentType.JAVASCRIPT,
            '.css': ContentType.CSS,
            '.sql': ContentType.SQL,
            '.log': ContentType.LOG,
        }
        
        if ext in type_mapping:
            self.content_type = type_mapping[ext]
            self.type_var.set(self.content_type.value)
            self._apply_syntax_highlighting()
    
    def _apply_view_mode(self) -> None:
        """Apply the current view mode."""
        if not self.text_widget:
            return
        
        if self.view_mode == ViewMode.READ_ONLY:
            self.text_widget.configure(state="disabled")
        else:
            self.text_widget.configure(state="normal")
    
    def _apply_syntax_highlighting(self) -> None:
        """Apply syntax highlighting based on content type."""
        if not PYGMENTS_AVAILABLE or not self.text_widget:
            return
        
        # This is a placeholder for syntax highlighting
        # Full implementation would use Pygments to highlight syntax
        pass
    
    def _update_font(self) -> None:
        """Update the font size."""
        if self.text_widget:
            new_font = (self.default_font[0], self.current_font_size)
            self.text_widget.configure(font=new_font)
    
    def _update_status(self, message: str = None) -> None:
        """Update the status bar."""
        if message:
            self.status_label.configure(text=message)
        
        # Update cursor position
        if self.text_widget:
            cursor_pos = self.text_widget.index(tk.INSERT)
            line, col = cursor_pos.split('.')
            self.position_label.configure(text=f"Line: {line}, Col: {col}")
            
            # Update word count
            content = self.text_widget.get(1.0, tk.END)
            word_count = len(content.split())
            self.word_count_label.configure(text=f"Words: {word_count}")
    
    def _confirm_discard_changes(self) -> bool:
        """Confirm discarding unsaved changes."""
        return messagebox.askyesno(
            "Unsaved Changes",
            "You have unsaved changes. Do you want to discard them?"
        )
    
    def _export_content(self) -> None:
        """Export content using callback."""
        if self.export_callback:
            content = self.get_content()
            self.export_callback(content, self.content_type)
        else:
            # Default export behavior
            self._save_file_as()
    
    # Public API methods
    def display_content(self, content: str, content_type: ContentType = None) -> None:
        """Display content in the viewer.
        
        Args:
            content: Content to display
            content_type: Optional content type for syntax highlighting
        """
        if not self.text_widget:
            return
        
        self.text_widget.delete(1.0, tk.END)
        self.text_widget.insert(1.0, content)
        self.current_content = content
        self.original_content = content
        self.is_modified = False
        
        if content_type:
            self.content_type = content_type
            self.type_var.set(content_type.value)
            self._apply_syntax_highlighting()
        
        self._update_status("Content loaded")
    
    def get_content(self) -> str:
        """Get current content.
        
        Returns:
            Current text content
        """
        if self.text_widget:
            return self.text_widget.get(1.0, tk.END).rstrip('\n')
        return ""
    
    def clear_content(self) -> None:
        """Clear all content from the viewer."""
        if self.text_widget:
            self.text_widget.delete(1.0, tk.END)
        self.current_content = ""
        self.is_modified = False
        self._clear_search_highlights()
        self._update_status("Content cleared")
    
    def highlight_text(self, text: str, highlight_type: HighlightType = HighlightType.KEYWORD) -> None:
        """Highlight specific text in the viewer.
        
        Args:
            text: Text to highlight
            highlight_type: Type of highlighting to apply
        """
        if not self.text_widget or not text:
            return
        
        content = self.text_widget.get(1.0, tk.END)
        start_index = 0
        
        while True:
            pos = content.find(text, start_index)
            if pos == -1:
                break
            
            start_pos = self._get_text_position(pos)
            end_pos = self._get_text_position(pos + len(text))
            
            self.text_widget.tag_add(highlight_type.value, start_pos, end_pos)
            start_index = pos + 1
    
    def remove_highlights(self, highlight_type: HighlightType = None) -> None:
        """Remove highlights from the text.
        
        Args:
            highlight_type: Specific highlight type to remove, or None for all
        """
        if not self.text_widget:
            return
        
        if highlight_type:
            self.text_widget.tag_remove(highlight_type.value, 1.0, tk.END)
        else:
            for tag in self.highlight_tags:
                self.text_widget.tag_remove(tag, 1.0, tk.END)
    
    def set_view_mode(self, mode: ViewMode) -> None:
        """Set the view mode.
        
        Args:
            mode: View mode to set
        """
        self.view_mode = mode
        self.mode_var.set(mode.value)
        self._apply_view_mode()
    
    def set_content_type(self, content_type: ContentType) -> None:
        """Set the content type.
        
        Args:
            content_type: Content type to set
        """
        self.content_type = content_type
        self.type_var.set(content_type.value)
        self._apply_syntax_highlighting()
    
    def set_font_size(self, size: int) -> None:
        """Set the font size.
        
        Args:
            size: Font size (8-24)
        """
        if 8 <= size <= 24:
            self.current_font_size = size
            self.font_size_var.set(str(size))
            self._update_font()
    
    def find_text(self, text: str, case_sensitive: bool = False, regex: bool = False) -> int:
        """Find text in the content.
        
        Args:
            text: Text to find
            case_sensitive: Whether search is case sensitive
            regex: Whether to use regex search
            
        Returns:
            Number of matches found
        """
        self.find_var.set(text)
        self.case_sensitive_var.set(case_sensitive)
        self.regex_var.set(regex)
        self._perform_search()
        return len(self.search_matches)
    
    def replace_text(self, find_text: str, replace_text: str, replace_all: bool = False) -> int:
        """Replace text in the content.
        
        Args:
            find_text: Text to find
            replace_text: Text to replace with
            replace_all: Whether to replace all occurrences
            
        Returns:
            Number of replacements made
        """
        self.find_var.set(find_text)
        self.replace_var.set(replace_text)
        self._perform_search()
        
        if replace_all:
            count = len(self.search_matches)
            self._replace_all()
            return count
        else:
            if self.search_matches:
                self._replace_current()
                return 1
            return 0
    
    def set_callbacks(self, content_changed: Callable = None, export: Callable = None) -> None:
        """Set callback functions.
        
        Args:
            content_changed: Callback for content changes (content, is_modified)
            export: Callback for export operations (content, content_type)
        """
        self.content_changed_callback = content_changed
        self.export_callback = export
    
    def get_selection(self) -> str:
        """Get currently selected text.
        
        Returns:
            Selected text or empty string
        """
        if self.text_widget:
            try:
                return self.text_widget.selection_get()
            except tk.TclError:
                return ""
        return ""
    
    def is_content_modified(self) -> bool:
        """Check if content has been modified.
        
        Returns:
            True if content has been modified
        """
        return self.is_modified
    
    def get_current_file_path(self) -> Optional[Path]:
        """Get the current file path.
        
        Returns:
            Current file path or None
        """
        return self.current_file_path
    
    def cleanup(self) -> None:
        """Clean up resources."""
        # Clear all highlights
        self.remove_highlights()
        
        # Clear content
        self.clear_content()
        
        # Reset state
        self.search_matches = []
        self.current_match_index = -1
        self.is_modified = False
