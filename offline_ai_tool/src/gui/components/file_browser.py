"""Advanced File Browser Component.

This module provides a comprehensive file browser widget with advanced features including:
- Multi-format file filtering and preview capabilities
- Thumbnail generation for images and file type icons
- Batch selection support and file metadata display
- Sorting and filtering options with recent files tracking
- Favorite locations and advanced navigation
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Optional, List, Callable, Dict, Any, Tuple
from pathlib import Path
import os
import json
from datetime import datetime
from enum import Enum
import threading
import time

try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


class SortOption(Enum):
    """File sorting options."""
    NAME = "name"
    SIZE = "size"
    DATE = "date"
    TYPE = "type"


class FileType(Enum):
    """File type categories."""
    DOCUMENT = "document"
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"
    ARCHIVE = "archive"
    OTHER = "other"


class FileBrowser:
    """Advanced file browser widget with preview and filtering capabilities."""
    
    # File type mappings
    FILE_TYPE_MAP = {
        '.pdf': FileType.DOCUMENT,
        '.docx': FileType.DOCUMENT,
        '.doc': FileType.DOCUMENT,
        '.txt': FileType.DOCUMENT,
        '.rtf': FileType.DOCUMENT,
        '.odt': FileType.DOCUMENT,
        '.png': FileType.IMAGE,
        '.jpg': FileType.IMAGE,
        '.jpeg': FileType.IMAGE,
        '.gif': FileType.IMAGE,
        '.bmp': FileType.IMAGE,
        '.tiff': FileType.IMAGE,
        '.webp': FileType.IMAGE,
        '.mp3': FileType.AUDIO,
        '.wav': FileType.AUDIO,
        '.flac': FileType.AUDIO,
        '.ogg': FileType.AUDIO,
        '.mp4': FileType.VIDEO,
        '.avi': FileType.VIDEO,
        '.mkv': FileType.VIDEO,
        '.mov': FileType.VIDEO,
        '.zip': FileType.ARCHIVE,
        '.rar': FileType.ARCHIVE,
        '.7z': FileType.ARCHIVE,
        '.tar': FileType.ARCHIVE,
    }
    
    # File type icons (Unicode symbols)
    FILE_ICONS = {
        FileType.DOCUMENT: "📄",
        FileType.IMAGE: "🖼️",
        FileType.AUDIO: "🎵",
        FileType.VIDEO: "🎬",
        FileType.ARCHIVE: "📦",
        FileType.OTHER: "📁"
    }
    
    def __init__(self, parent: tk.Widget, settings_path: Optional[str] = None):
        """Initialize the file browser widget.
        
        Args:
            parent: Parent widget
            settings_path: Path to settings file for persistence
        """
        self.parent = parent
        self.settings_path = settings_path or "file_browser_settings.json"
        self.frame = None
        self.tree = None
        self.preview_frame = None
        self.preview_label = None
        self.thumbnail_cache = {}
        
        # State variables
        self.current_directory = Path.home()
        self.selected_files = []
        self.recent_files = []
        self.favorite_locations = []
        self.file_filter = ""
        self.sort_option = SortOption.NAME
        self.sort_reverse = False
        self.show_hidden = False
        
        # Callbacks
        self.selection_callback = None
        self.preview_callback = None
        
        # Load settings
        self._load_settings()
    
    def create_widget(self) -> ttk.Frame:
        """Create the file browser widget.
        
        Returns:
            File browser frame with all components
        """
        self.frame = ttk.Frame(self.parent)
        
        # Create main layout
        self._create_toolbar()
        self._create_file_tree()
        self._create_preview_panel()
        self._create_status_bar()
        
        # Load initial directory
        self._refresh_file_list()
        
        return self.frame
    
    def _create_toolbar(self) -> None:
        """Create the toolbar with navigation and controls."""
        toolbar_frame = ttk.Frame(self.frame)
        toolbar_frame.grid(row=0, column=0, columnspan=2, sticky="ew", padx=5, pady=5)
        
        # Navigation buttons
        ttk.Button(toolbar_frame, text="⬅️", command=self._go_back, width=3).grid(row=0, column=0, padx=2)
        ttk.Button(toolbar_frame, text="⬆️", command=self._go_up, width=3).grid(row=0, column=1, padx=2)
        ttk.Button(toolbar_frame, text="🏠", command=self._go_home, width=3).grid(row=0, column=2, padx=2)
        
        # Path entry
        self.path_var = tk.StringVar(value=str(self.current_directory))
        path_entry = ttk.Entry(toolbar_frame, textvariable=self.path_var, width=40)
        path_entry.grid(row=0, column=3, padx=5, sticky="ew")
        path_entry.bind('<Return>', self._on_path_change)
        
        # Search/filter entry
        ttk.Label(toolbar_frame, text="Filter:").grid(row=0, column=4, padx=5)
        self.filter_var = tk.StringVar()
        filter_entry = ttk.Entry(toolbar_frame, textvariable=self.filter_var, width=15)
        filter_entry.grid(row=0, column=5, padx=2)
        filter_entry.bind('<KeyRelease>', self._on_filter_change)
        
        # Sort options
        ttk.Label(toolbar_frame, text="Sort:").grid(row=0, column=6, padx=5)
        self.sort_var = tk.StringVar(value=self.sort_option.value)
        sort_combo = ttk.Combobox(toolbar_frame, textvariable=self.sort_var, 
                                 values=[opt.value for opt in SortOption], width=10)
        sort_combo.grid(row=0, column=7, padx=2)
        sort_combo.bind('<<ComboboxSelected>>', self._on_sort_change)
        
        # View options
        self.hidden_var = tk.BooleanVar(value=self.show_hidden)
        ttk.Checkbutton(toolbar_frame, text="Hidden", variable=self.hidden_var,
                       command=self._toggle_hidden).grid(row=0, column=8, padx=5)
        
        # Configure column weights
        toolbar_frame.columnconfigure(3, weight=1)
    
    def _create_file_tree(self) -> None:
        """Create the file tree view."""
        tree_frame = ttk.Frame(self.frame)
        tree_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        
        # Create treeview with columns
        columns = ("size", "type", "modified")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="tree headings", height=15)
        
        # Configure columns
        self.tree.heading("#0", text="Name", command=lambda: self._sort_by("name"))
        self.tree.heading("size", text="Size", command=lambda: self._sort_by("size"))
        self.tree.heading("type", text="Type", command=lambda: self._sort_by("type"))
        self.tree.heading("modified", text="Modified", command=lambda: self._sort_by("date"))
        
        self.tree.column("#0", width=300, minwidth=200)
        self.tree.column("size", width=80, minwidth=60)
        self.tree.column("type", width=100, minwidth=80)
        self.tree.column("modified", width=150, minwidth=120)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        h_scrollbar = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Grid layout
        self.tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        # Configure weights
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)
        
        # Bind events
        self.tree.bind("<<TreeviewSelect>>", self._on_selection_change)
        self.tree.bind("<Double-1>", self._on_double_click)
        self.tree.bind("<Button-3>", self._show_context_menu)
    
    def _create_preview_panel(self) -> None:
        """Create the preview panel."""
        self.preview_frame = ttk.LabelFrame(self.frame, text="Preview", width=250)
        self.preview_frame.grid(row=1, column=1, sticky="nsew", padx=5, pady=5)
        self.preview_frame.grid_propagate(False)
        
        # Preview content
        self.preview_label = ttk.Label(self.preview_frame, text="Select a file to preview",
                                      justify="center", wraplength=230)
        self.preview_label.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        
        # File info frame
        self.info_frame = ttk.Frame(self.preview_frame)
        self.info_frame.grid(row=1, column=0, sticky="ew", padx=5, pady=5)
        
        self.info_text = tk.Text(self.info_frame, height=8, width=30, wrap="word")
        info_scroll = ttk.Scrollbar(self.info_frame, orient="vertical", command=self.info_text.yview)
        self.info_text.configure(yscrollcommand=info_scroll.set)
        
        self.info_text.grid(row=0, column=0, sticky="nsew")
        info_scroll.grid(row=0, column=1, sticky="ns")
        
        # Configure weights
        self.preview_frame.rowconfigure(0, weight=1)
        self.preview_frame.columnconfigure(0, weight=1)
        self.info_frame.rowconfigure(0, weight=1)
        self.info_frame.columnconfigure(0, weight=1)
    
    def _create_status_bar(self) -> None:
        """Create the status bar."""
        self.status_frame = ttk.Frame(self.frame)
        self.status_frame.grid(row=2, column=0, columnspan=2, sticky="ew", padx=5, pady=2)
        
        self.status_label = ttk.Label(self.status_frame, text="Ready")
        self.status_label.grid(row=0, column=0, sticky="w")
        
        self.file_count_label = ttk.Label(self.status_frame, text="0 files")
        self.file_count_label.grid(row=0, column=1, sticky="e")
        
        # Configure weights
        self.status_frame.columnconfigure(0, weight=1)
        self.frame.rowconfigure(1, weight=1)
        self.frame.columnconfigure(0, weight=1)
    
    # Navigation methods
    def _go_back(self) -> None:
        """Navigate to previous directory."""
        if hasattr(self, '_history') and self._history:
            self.current_directory = Path(self._history.pop())
            self._refresh_file_list()
    
    def _go_up(self) -> None:
        """Navigate to parent directory."""
        if self.current_directory.parent != self.current_directory:
            self._add_to_history()
            self.current_directory = self.current_directory.parent
            self._refresh_file_list()
    
    def _go_home(self) -> None:
        """Navigate to home directory."""
        self._add_to_history()
        self.current_directory = Path.home()
        self._refresh_file_list()
    
    def _add_to_history(self) -> None:
        """Add current directory to navigation history."""
        if not hasattr(self, '_history'):
            self._history = []
        self._history.append(str(self.current_directory))
        if len(self._history) > 20:  # Limit history size
            self._history.pop(0)
    
    def _on_path_change(self, event) -> None:
        """Handle path entry change."""
        try:
            new_path = Path(self.path_var.get())
            if new_path.exists() and new_path.is_dir():
                self._add_to_history()
                self.current_directory = new_path
                self._refresh_file_list()
            else:
                messagebox.showerror("Error", "Invalid path or directory does not exist")
                self.path_var.set(str(self.current_directory))
        except Exception as e:
            messagebox.showerror("Error", f"Path error: {str(e)}")
            self.path_var.set(str(self.current_directory))
    
    # File operations
    def _refresh_file_list(self) -> None:
        """Refresh the file list display."""
        try:
            # Clear existing items
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            # Update path display
            self.path_var.set(str(self.current_directory))
            
            # Get files and directories
            items = []
            if self.current_directory.exists():
                for item in self.current_directory.iterdir():
                    if not self.show_hidden and item.name.startswith('.'):
                        continue
                    if self.file_filter and self.file_filter.lower() not in item.name.lower():
                        continue
                    items.append(item)
            
            # Sort items
            items = self._sort_items(items)
            
            # Add directories first
            for item in items:
                if item.is_dir():
                    self._add_tree_item(item, is_dir=True)
            
            # Then add files
            file_count = 0
            for item in items:
                if item.is_file():
                    self._add_tree_item(item, is_dir=False)
                    file_count += 1
            
            # Update status
            self.file_count_label.config(text=f"{file_count} files")
            self.status_label.config(text="Ready")
            
        except Exception as e:
            self.status_label.config(text=f"Error: {str(e)}")
    
    def _add_tree_item(self, path: Path, is_dir: bool) -> None:
        """Add an item to the tree view."""
        try:
            # Get file info
            stat = path.stat()
            size = self._format_size(stat.st_size) if not is_dir else ""
            modified = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M")
            
            # Get file type and icon
            if is_dir:
                icon = "📁"
                file_type = "Folder"
            else:
                file_type_enum = self._get_file_type(path)
                icon = self.FILE_ICONS.get(file_type_enum, "📄")
                file_type = file_type_enum.value.title()
            
            # Insert into tree
            display_name = f"{icon} {path.name}"
            self.tree.insert("", "end", text=display_name, 
                           values=(size, file_type, modified),
                           tags=(str(path),))
            
        except Exception as e:
            # Handle permission errors gracefully
            self.tree.insert("", "end", text=f"❌ {path.name}", 
                           values=("", "Error", ""),
                           tags=(str(path),))
    
    def _sort_items(self, items: List[Path]) -> List[Path]:
        """Sort items based on current sort option."""
        if self.sort_option == SortOption.NAME:
            key_func = lambda x: x.name.lower()
        elif self.sort_option == SortOption.SIZE:
            key_func = lambda x: x.stat().st_size if x.is_file() else 0
        elif self.sort_option == SortOption.DATE:
            key_func = lambda x: x.stat().st_mtime
        elif self.sort_option == SortOption.TYPE:
            key_func = lambda x: (x.suffix.lower(), x.name.lower())
        else:
            key_func = lambda x: x.name.lower()
        
        return sorted(items, key=key_func, reverse=self.sort_reverse)
    
    def _get_file_type(self, path: Path) -> FileType:
        """Get file type enum for a path."""
        suffix = path.suffix.lower()
        return self.FILE_TYPE_MAP.get(suffix, FileType.OTHER)
    
    def _format_size(self, size: int) -> str:
        """Format file size in human readable format."""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} PB"
    
    # Event handlers
    def _on_selection_change(self, event) -> None:
        """Handle tree selection change."""
        selection = self.tree.selection()
        if selection:
            item = selection[0]
            tags = self.tree.item(item, "tags")
            if tags:
                file_path = Path(tags[0])
                self.selected_files = [file_path]
                self._update_preview(file_path)
                if self.selection_callback:
                    self.selection_callback(self.selected_files)
    
    def _on_double_click(self, event) -> None:
        """Handle double-click on tree item."""
        selection = self.tree.selection()
        if selection:
            item = selection[0]
            tags = self.tree.item(item, "tags")
            if tags:
                file_path = Path(tags[0])
                if file_path.is_dir():
                    self._add_to_history()
                    self.current_directory = file_path
                    self._refresh_file_list()
                else:
                    # Open file with default application
                    try:
                        os.startfile(str(file_path))  # Windows
                    except AttributeError:
                        try:
                            os.system(f'open "{file_path}"')  # macOS
                        except:
                            os.system(f'xdg-open "{file_path}"')  # Linux
    
    def _on_filter_change(self, event) -> None:
        """Handle filter text change."""
        self.file_filter = self.filter_var.get()
        self._refresh_file_list()
    
    def _on_sort_change(self, event) -> None:
        """Handle sort option change."""
        try:
            self.sort_option = SortOption(self.sort_var.get())
            self._refresh_file_list()
        except ValueError:
            pass
    
    def _sort_by(self, column: str) -> None:
        """Sort by column header click."""
        if column == "name":
            new_option = SortOption.NAME
        elif column == "size":
            new_option = SortOption.SIZE
        elif column == "type":
            new_option = SortOption.TYPE
        elif column == "date":
            new_option = SortOption.DATE
        else:
            return
        
        # Toggle reverse if same column
        if self.sort_option == new_option:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_option = new_option
            self.sort_reverse = False
        
        self.sort_var.set(self.sort_option.value)
        self._refresh_file_list()
    
    def _toggle_hidden(self) -> None:
        """Toggle hidden files visibility."""
        self.show_hidden = self.hidden_var.get()
        self._refresh_file_list()
    
    def _show_context_menu(self, event) -> None:
        """Show context menu for file operations."""
        # Get item under cursor
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            
            # Create context menu
            context_menu = tk.Menu(self.tree, tearoff=0)
            context_menu.add_command(label="Open", command=self._open_selected)
            context_menu.add_command(label="Show in Explorer", command=self._show_in_explorer)
            context_menu.add_separator()
            context_menu.add_command(label="Add to Favorites", command=self._add_to_favorites)
            context_menu.add_command(label="Copy Path", command=self._copy_path)
            
            # Show menu
            try:
                context_menu.tk_popup(event.x_root, event.y_root)
            finally:
                context_menu.grab_release()
    
    def _open_selected(self) -> None:
        """Open selected file/directory."""
        if self.selected_files:
            self._on_double_click(None)
    
    def _show_in_explorer(self) -> None:
        """Show selected file in system explorer."""
        if self.selected_files:
            file_path = self.selected_files[0]
            try:
                if os.name == 'nt':  # Windows
                    os.startfile(str(file_path.parent))
                elif os.name == 'posix':  # macOS/Linux
                    os.system(f'open "{file_path.parent}"')
            except Exception as e:
                messagebox.showerror("Error", f"Cannot open explorer: {str(e)}")
    
    def _add_to_favorites(self) -> None:
        """Add current directory to favorites."""
        if str(self.current_directory) not in self.favorite_locations:
            self.favorite_locations.append(str(self.current_directory))
            self._save_settings()
    
    def _copy_path(self) -> None:
        """Copy selected file path to clipboard."""
        if self.selected_files:
            path_str = str(self.selected_files[0])
            self.parent.clipboard_clear()
            self.parent.clipboard_append(path_str)
    
    # Preview functionality
    def _update_preview(self, file_path: Path) -> None:
        """Update preview panel with file information."""
        try:
            if file_path.is_file():
                # Update preview label
                file_type = self._get_file_type(file_path)
                icon = self.FILE_ICONS.get(file_type, "📄")
                self.preview_label.config(text=f"{icon}\n{file_path.name}")
                
                # Generate thumbnail for images
                if file_type == FileType.IMAGE and PIL_AVAILABLE:
                    self._generate_thumbnail(file_path)
                
                # Update file info
                self._update_file_info(file_path)
                
                # Add to recent files
                self._add_to_recent(file_path)
                
            else:
                self.preview_label.config(text="📁\nFolder")
                self._update_folder_info(file_path)
                
        except Exception as e:
            self.preview_label.config(text="❌\nPreview Error")
            self.info_text.delete(1.0, tk.END)
            self.info_text.insert(tk.END, f"Error: {str(e)}")
    
    def _generate_thumbnail(self, file_path: Path) -> None:
        """Generate thumbnail for image files."""
        try:
            if str(file_path) in self.thumbnail_cache:
                # Use cached thumbnail
                thumbnail = self.thumbnail_cache[str(file_path)]
                self.preview_label.config(image=thumbnail, compound="top")
                return
            
            # Generate new thumbnail in background
            def generate():
                try:
                    with Image.open(file_path) as img:
                        img.thumbnail((200, 200), Image.Resampling.LANCZOS)
                        thumbnail = ImageTk.PhotoImage(img)
                        
                        # Cache and update UI
                        self.thumbnail_cache[str(file_path)] = thumbnail
                        self.parent.after(0, lambda: self.preview_label.config(
                            image=thumbnail, compound="top"))
                        
                except Exception:
                    pass  # Ignore thumbnail generation errors
            
            threading.Thread(target=generate, daemon=True).start()
            
        except Exception:
            pass  # Ignore thumbnail errors
    
    def _update_file_info(self, file_path: Path) -> None:
        """Update file information display."""
        try:
            self.info_text.delete(1.0, tk.END)
            
            stat = file_path.stat()
            info_lines = [
                f"Name: {file_path.name}",
                f"Path: {file_path.parent}",
                f"Size: {self._format_size(stat.st_size)}",
                f"Type: {self._get_file_type(file_path).value.title()}",
                f"Modified: {datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')}",
                f"Created: {datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d %H:%M:%S')}",
            ]
            
            # Add file-specific info
            if file_path.suffix.lower() in ['.txt', '.py', '.md', '.json']:
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read(1000)  # First 1000 chars
                        lines = content.count('\n') + 1
                        info_lines.append(f"Lines: ~{lines}")
                        if len(content) == 1000:
                            info_lines.append("Preview (first 1000 chars):")
                            info_lines.append("-" * 30)
                            info_lines.append(content)
                except Exception:
                    pass
            
            self.info_text.insert(tk.END, "\n".join(info_lines))
            
        except Exception as e:
            self.info_text.insert(tk.END, f"Error reading file info: {str(e)}")
    
    def _update_folder_info(self, folder_path: Path) -> None:
        """Update folder information display."""
        try:
            self.info_text.delete(1.0, tk.END)
            
            # Count items in folder
            file_count = 0
            folder_count = 0
            total_size = 0
            
            try:
                for item in folder_path.iterdir():
                    if item.is_file():
                        file_count += 1
                        total_size += item.stat().st_size
                    elif item.is_dir():
                        folder_count += 1
            except PermissionError:
                self.info_text.insert(tk.END, "Permission denied")
                return
            
            stat = folder_path.stat()
            info_lines = [
                f"Name: {folder_path.name}",
                f"Path: {folder_path.parent}",
                f"Files: {file_count}",
                f"Folders: {folder_count}",
                f"Total Size: {self._format_size(total_size)}",
                f"Modified: {datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')}",
            ]
            
            self.info_text.insert(tk.END, "\n".join(info_lines))
            
        except Exception as e:
            self.info_text.insert(tk.END, f"Error reading folder info: {str(e)}")
    
    def _add_to_recent(self, file_path: Path) -> None:
        """Add file to recent files list."""
        path_str = str(file_path)
        if path_str in self.recent_files:
            self.recent_files.remove(path_str)
        self.recent_files.insert(0, path_str)
        
        # Limit recent files
        if len(self.recent_files) > 50:
            self.recent_files = self.recent_files[:50]
        
        self._save_settings()
    
    # Settings persistence
    def _load_settings(self) -> None:
        """Load settings from file."""
        try:
            if Path(self.settings_path).exists():
                with open(self.settings_path, 'r') as f:
                    settings = json.load(f)
                    self.recent_files = settings.get('recent_files', [])
                    self.favorite_locations = settings.get('favorite_locations', [])
                    self.show_hidden = settings.get('show_hidden', False)
                    
                    # Load sort settings
                    sort_value = settings.get('sort_option', 'name')
                    try:
                        self.sort_option = SortOption(sort_value)
                    except ValueError:
                        self.sort_option = SortOption.NAME
                    
                    self.sort_reverse = settings.get('sort_reverse', False)
        except Exception:
            pass  # Use defaults if loading fails
    
    def _save_settings(self) -> None:
        """Save settings to file."""
        try:
            settings = {
                'recent_files': self.recent_files,
                'favorite_locations': self.favorite_locations,
                'show_hidden': self.show_hidden,
                'sort_option': self.sort_option.value,
                'sort_reverse': self.sort_reverse
            }
            with open(self.settings_path, 'w') as f:
                json.dump(settings, f, indent=2)
        except Exception:
            pass  # Ignore save errors
    
    # Public API methods
    def browse_files(self, file_types: List[tuple] = None) -> List[Path]:
        """Open file browser dialog.
        
        Args:
            file_types: List of file type tuples for filtering
            
        Returns:
            List of selected file paths
        """
        if file_types is None:
            file_types = [("All files", "*.*")]
        
        files = filedialog.askopenfilenames(
            title="Select Files",
            filetypes=file_types,
            initialdir=str(self.current_directory)
        )
        selected = [Path(f) for f in files]
        
        if selected:
            self.selected_files = selected
            # Update current directory to parent of first selected file
            self.current_directory = selected[0].parent
            self._refresh_file_list()
            
        return selected
    
    def browse_folder(self) -> Optional[Path]:
        """Open folder browser dialog.
        
        Returns:
            Selected folder path or None
        """
        folder = filedialog.askdirectory(
            title="Select Folder",
            initialdir=str(self.current_directory)
        )
        
        if folder:
            folder_path = Path(folder)
            self._add_to_history()
            self.current_directory = folder_path
            self._refresh_file_list()
            return folder_path
        
        return None
    
    def get_selected_files(self) -> List[Path]:
        """Get currently selected files.
        
        Returns:
            List of selected file paths
        """
        return self.selected_files.copy()
    
    def clear_selection(self) -> None:
        """Clear file selection."""
        self.selected_files = []
        self.tree.selection_remove(self.tree.selection())
        self.preview_label.config(text="Select a file to preview", image="")
        self.info_text.delete(1.0, tk.END)
    
    def set_directory(self, directory: Path) -> None:
        """Set current directory.
        
        Args:
            directory: Directory path to navigate to
        """
        if directory.exists() and directory.is_dir():
            self._add_to_history()
            self.current_directory = directory
            self._refresh_file_list()
    
    def get_current_directory(self) -> Path:
        """Get current directory.
        
        Returns:
            Current directory path
        """
        return self.current_directory
    
    def set_filter(self, filter_text: str) -> None:
        """Set file filter.
        
        Args:
            filter_text: Filter text to apply
        """
        self.file_filter = filter_text
        self.filter_var.set(filter_text)
        self._refresh_file_list()
    
    def get_recent_files(self) -> List[Path]:
        """Get recent files list.
        
        Returns:
            List of recent file paths
        """
        return [Path(p) for p in self.recent_files if Path(p).exists()]
    
    def get_favorite_locations(self) -> List[Path]:
        """Get favorite locations list.
        
        Returns:
            List of favorite directory paths
        """
        return [Path(p) for p in self.favorite_locations if Path(p).exists()]
    
    def add_favorite_location(self, location: Path) -> None:
        """Add location to favorites.
        
        Args:
            location: Directory path to add to favorites
        """
        if location.exists() and location.is_dir():
            location_str = str(location)
            if location_str not in self.favorite_locations:
                self.favorite_locations.append(location_str)
                self._save_settings()
    
    def remove_favorite_location(self, location: Path) -> None:
        """Remove location from favorites.
        
        Args:
            location: Directory path to remove from favorites
        """
        location_str = str(location)
        if location_str in self.favorite_locations:
            self.favorite_locations.remove(location_str)
            self._save_settings()
    
    def set_selection_callback(self, callback: Callable[[List[Path]], None]) -> None:
        """Set callback for selection changes.
        
        Args:
            callback: Function to call when selection changes
        """
        self.selection_callback = callback
    
    def set_preview_callback(self, callback: Callable[[Path], None]) -> None:
        """Set callback for preview updates.
        
        Args:
            callback: Function to call when preview updates
        """
        self.preview_callback = callback
    
    def refresh(self) -> None:
        """Refresh the file list."""
        self._refresh_file_list()
    
    def cleanup(self) -> None:
        """Cleanup resources and save settings."""
        self._save_settings()
        # Clear thumbnail cache
        self.thumbnail_cache.clear()
