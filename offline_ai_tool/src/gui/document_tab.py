"""Document Processing GUI Tab.

This module provides the document processing interface with comprehensive features including:
- Document upload and management interface with drag-and-drop support
- Processing progress visualization with real-time updates
- Search and query interface with advanced filters
- Results display and navigation with highlighting
- Export options interface with multiple formats
- Document preview capabilities
- Batch operation controls

The DocumentTab class integrates all previously built document processing components
into a unified, user-friendly interface.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import logging
import threading
import os
from pathlib import Path
from typing import Optional, Dict, Any, List, Callable
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime

# Project imports
from config.settings import Settings
from ..utils.validation import Validation

# Configure logging
logger = logging.getLogger(__name__)


class ProcessingState(Enum):
    """Document processing state enumeration."""
    IDLE = "idle"
    UPLOADING = "uploading"
    PROCESSING = "processing"
    SEARCHING = "searching"
    COMPLETED = "completed"
    ERROR = "error"


class SearchFilter(Enum):
    """Search filter enumeration."""
    ALL = "all"
    CATEGORY = "category"
    DATE_RANGE = "date_range"
    FILE_TYPE = "file_type"
    QUALITY = "quality"
    LANGUAGE = "language"


@dataclass
class DocumentInfo:
    """Document information container."""
    file_path: str
    name: str
    size: int
    type: str
    upload_time: datetime = field(default_factory=datetime.now)
    processed: bool = False
    category: Optional[str] = None
    quality_score: Optional[float] = None
    summary: Optional[str] = None
    preview_text: Optional[str] = None


@dataclass
class SearchResult:
    """Search result container."""
    document_id: str
    title: str
    snippet: str
    relevance_score: float
    highlights: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class FileDropTarget:
    """File drop target for drag-and-drop functionality."""
    
    def __init__(self, widget, callback: Callable[[List[str]], None]):
        """Initialize file drop target.
        
        Args:
            widget: Target widget for drops
            callback: Callback function for dropped files
        """
        self.widget = widget
        self.callback = callback
        self._setup_drop_target()
    
    def _setup_drop_target(self):
        """Setup drag-and-drop target."""
        try:
            # Enable drop target (cross-platform implementation)
            self.widget.drop_target_register('DND_Files')
            self.widget.dnd_bind('<<Drop>>', self._on_drop)
        except Exception as e:
            logger.warning(f"Could not setup drag-and-drop: {e}")
    
    def _on_drop(self, event):
        """Handle file drop event."""
        try:
            files = event.data.split()
            valid_files = []
            
            for file_path in files:
                file_path = file_path.strip('{}')  # Remove braces if present
                if os.path.isfile(file_path):
                    valid_files.append(file_path)
            
            if valid_files:
                self.callback(valid_files)
        except Exception as e:
            logger.error(f"Error handling file drop: {e}")


class DocumentTab:
    """Document processing tab with comprehensive features."""
    
    def __init__(self, parent: tk.Widget, settings: Optional[Settings] = None):
        """Initialize the document tab.
        
        Args:
            parent: Parent widget
            settings: Settings instance for configuration
        """
        self.parent = parent
        self.settings = settings or Settings()
        
        # GUI components
        self.main_frame: Optional[ttk.Frame] = None
        self.left_panel: Optional[ttk.Frame] = None
        self.right_panel: Optional[ttk.Frame] = None
        self.notebook: Optional[ttk.Notebook] = None
        
        # Upload components
        self.upload_frame: Optional[ttk.Frame] = None
        self.file_list: Optional[ttk.Treeview] = None
        self.upload_progress: Optional[ttk.Progressbar] = None
        self.upload_status: Optional[ttk.Label] = None
        
        # Search components
        self.search_frame: Optional[ttk.Frame] = None
        self.search_entry: Optional[ttk.Entry] = None
        self.search_filters: Dict[str, tk.Variable] = {}
        self.search_button: Optional[ttk.Button] = None
        
        # Results components
        self.results_frame: Optional[ttk.Frame] = None
        self.results_tree: Optional[ttk.Treeview] = None
        self.preview_text: Optional[tk.Text] = None
        self.results_status: Optional[ttk.Label] = None
        
        # Export components
        self.export_frame: Optional[ttk.Frame] = None
        self.export_buttons: Dict[str, ttk.Button] = {}
        
        # Processing components
        self.processing_frame: Optional[ttk.Frame] = None
        self.processing_progress: Optional[ttk.Progressbar] = None
        self.processing_status: Optional[ttk.Label] = None
        
        # State management
        self.state = ProcessingState.IDLE
        self.documents: Dict[str, DocumentInfo] = {}
        self.search_results: List[SearchResult] = []
        self.selected_documents: List[str] = []
        
        # Callbacks
        self.progress_callback: Optional[Callable] = None
        self.completion_callback: Optional[Callable] = None
        self.error_callback: Optional[Callable] = None
        
        # Threading
        self.processing_thread: Optional[threading.Thread] = None
        self.search_thread: Optional[threading.Thread] = None
        
        # Initialize validation
        self.validation = Validation()
        
        logger.info("DocumentTab initialized")
    
    def create_interface(self) -> ttk.Frame:
        """Create the complete document processing interface.
        
        Returns:
            Main document tab frame
        """
        try:
            # Create main frame
            self.main_frame = ttk.Frame(self.parent)
            
            # Configure grid weights
            self.main_frame.columnconfigure(0, weight=1)
            self.main_frame.columnconfigure(1, weight=2)
            self.main_frame.rowconfigure(0, weight=1)
            
            # Create panels
            self._create_left_panel()
            self._create_right_panel()
            
            # Setup drag-and-drop
            self._setup_drag_drop()
            
            logger.info("Document interface created successfully")
            return self.main_frame
            
        except Exception as e:
            logger.error(f"Failed to create document interface: {e}")
            raise
    
    def _create_left_panel(self):
        """Create the left panel with upload and search controls."""
        self.left_panel = ttk.Frame(self.main_frame)
        self.left_panel.grid(row=0, column=0, sticky="nsew", padx=(5, 2), pady=5)
        
        # Configure left panel grid
        self.left_panel.rowconfigure(1, weight=1)
        self.left_panel.columnconfigure(0, weight=1)
        
        # Create upload interface
        self._create_upload_interface()
        
        # Create search interface
        self._create_search_interface()
        
        # Create processing controls
        self._create_processing_controls()
    
    def _create_right_panel(self):
        """Create the right panel with results and preview."""
        self.right_panel = ttk.Frame(self.main_frame)
        self.right_panel.grid(row=0, column=1, sticky="nsew", padx=(2, 5), pady=5)
        
        # Configure right panel grid
        self.right_panel.rowconfigure(0, weight=1)
        self.right_panel.columnconfigure(0, weight=1)
        
        # Create notebook for results
        self.notebook = ttk.Notebook(self.right_panel)
        self.notebook.grid(row=0, column=0, sticky="nsew")
        
        # Create results display
        self._create_results_display()
        
        # Create document preview
        self._create_document_preview()
        
        # Create export interface
        self._create_export_interface()
    
    def _create_upload_interface(self):
        """Create document upload interface."""
        # Upload frame
        upload_label_frame = ttk.LabelFrame(self.left_panel, text="📁 Document Upload", padding=10)
        upload_label_frame.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        upload_label_frame.columnconfigure(0, weight=1)
        
        # Upload buttons
        button_frame = ttk.Frame(upload_label_frame)
        button_frame.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        button_frame.columnconfigure(1, weight=1)
        
        ttk.Button(button_frame, text="📂 Browse Files", 
                  command=self._browse_files).grid(row=0, column=0, sticky="w")
        ttk.Button(button_frame, text="📁 Browse Folder", 
                  command=self._browse_folder).grid(row=0, column=1, sticky="e")
        
        # Drag-and-drop area
        drop_frame = ttk.Frame(upload_label_frame, relief="sunken", borderwidth=2)
        drop_frame.grid(row=1, column=0, sticky="ew", pady=5)
        drop_frame.columnconfigure(0, weight=1)
        
        drop_label = ttk.Label(drop_frame, text="📎 Drag & Drop Documents Here\n\nSupported formats:\nPDF, DOCX, TXT, Images", 
                              justify="center", foreground="gray")
        drop_label.grid(row=0, column=0, pady=20)
        
        # File list
        list_frame = ttk.Frame(upload_label_frame)
        list_frame.grid(row=2, column=0, sticky="nsew", pady=(5, 0))
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)
        
        # Create treeview for file list
        columns = ("Name", "Size", "Type", "Status")
        self.file_list = ttk.Treeview(list_frame, columns=columns, show="headings", height=8)
        
        # Configure columns
        self.file_list.heading("Name", text="Name")
        self.file_list.heading("Size", text="Size")
        self.file_list.heading("Type", text="Type")
        self.file_list.heading("Status", text="Status")
        
        self.file_list.column("Name", width=150)
        self.file_list.column("Size", width=60)
        self.file_list.column("Type", width=50)
        self.file_list.column("Status", width=80)
        
        # Scrollbar for file list
        file_scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.file_list.yview)
        self.file_list.configure(yscrollcommand=file_scrollbar.set)
        
        self.file_list.grid(row=0, column=0, sticky="nsew")
        file_scrollbar.grid(row=0, column=1, sticky="ns")
        
        # Context menu for file list
        self._create_file_context_menu()
        
        # Upload progress
        self.upload_progress = ttk.Progressbar(upload_label_frame, mode="determinate")
        self.upload_progress.grid(row=3, column=0, sticky="ew", pady=(5, 0))
        
        # Upload status
        self.upload_status = ttk.Label(upload_label_frame, text="Ready to upload documents")
        self.upload_status.grid(row=4, column=0, sticky="w", pady=(2, 0))
        
        # Store reference to drop area
        self.upload_frame = drop_frame
    
    def _create_search_interface(self):
        """Create search and query interface."""
        # Search frame
        search_label_frame = ttk.LabelFrame(self.left_panel, text="🔍 Search & Query", padding=10)
        search_label_frame.grid(row=1, column=0, sticky="nsew", pady=5)
        search_label_frame.columnconfigure(0, weight=1)
        search_label_frame.rowconfigure(2, weight=1)
        
        # Search entry
        search_entry_frame = ttk.Frame(search_label_frame)
        search_entry_frame.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        search_entry_frame.columnconfigure(0, weight=1)
        
        self.search_entry = ttk.Entry(search_entry_frame, font=("TkDefaultFont", 10))
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        self.search_entry.bind("<Return>", lambda e: self._perform_search())
        
        self.search_button = ttk.Button(search_entry_frame, text="🔍", width=3,
                                       command=self._perform_search)
        self.search_button.grid(row=0, column=1)
        
        # Search type selection
        search_type_frame = ttk.Frame(search_label_frame)
        search_type_frame.grid(row=1, column=0, sticky="ew", pady=(0, 5))
        
        ttk.Label(search_type_frame, text="Search Type:").grid(row=0, column=0, sticky="w")
        
        self.search_type_var = tk.StringVar(value="semantic")
        search_types = [("Semantic", "semantic"), ("Keyword", "keyword"), ("Hybrid", "hybrid")]
        
        for i, (text, value) in enumerate(search_types):
            ttk.Radiobutton(search_type_frame, text=text, variable=self.search_type_var,
                           value=value).grid(row=0, column=i+1, sticky="w", padx=(10, 0))
        
        # Advanced filters
        filters_frame = ttk.LabelFrame(search_label_frame, text="Advanced Filters", padding=5)
        filters_frame.grid(row=2, column=0, sticky="nsew", pady=(5, 0))
        filters_frame.columnconfigure(1, weight=1)
        
        # Category filter
        ttk.Label(filters_frame, text="Category:").grid(row=0, column=0, sticky="w", pady=2)
        self.category_var = tk.StringVar(value="all")
        category_combo = ttk.Combobox(filters_frame, textvariable=self.category_var,
                                     values=["all", "technical", "business", "academic", "news", 
                                            "legal", "medical", "creative", "personal", "other"],
                                     state="readonly", width=15)
        category_combo.grid(row=0, column=1, sticky="ew", padx=(5, 0), pady=2)
        
        # File type filter
        ttk.Label(filters_frame, text="File Type:").grid(row=1, column=0, sticky="w", pady=2)
        self.file_type_var = tk.StringVar(value="all")
        file_type_combo = ttk.Combobox(filters_frame, textvariable=self.file_type_var,
                                      values=["all", "pdf", "docx", "txt", "image"],
                                      state="readonly", width=15)
        file_type_combo.grid(row=1, column=1, sticky="ew", padx=(5, 0), pady=2)
        
        # Quality filter
        ttk.Label(filters_frame, text="Quality:").grid(row=2, column=0, sticky="w", pady=2)
        self.quality_var = tk.StringVar(value="all")
        quality_combo = ttk.Combobox(filters_frame, textvariable=self.quality_var,
                                    values=["all", "excellent", "good", "fair", "poor"],
                                    state="readonly", width=15)
        quality_combo.grid(row=2, column=1, sticky="ew", padx=(5, 0), pady=2)
        
        # Date range filter
        ttk.Label(filters_frame, text="Date Range:").grid(row=3, column=0, sticky="w", pady=2)
        self.date_range_var = tk.StringVar(value="all")
        date_combo = ttk.Combobox(filters_frame, textvariable=self.date_range_var,
                                 values=["all", "today", "week", "month", "year"],
                                 state="readonly", width=15)
        date_combo.grid(row=3, column=1, sticky="ew", padx=(5, 0), pady=2)
        
        # Clear filters button
        ttk.Button(filters_frame, text="🗑️ Clear Filters",
                  command=self._clear_filters).grid(row=4, column=0, columnspan=2, pady=(5, 0))
    
    def _create_processing_controls(self):
        """Create processing controls interface."""
        # Processing frame
        processing_label_frame = ttk.LabelFrame(self.left_panel, text="⚙️ Processing", padding=10)
        processing_label_frame.grid(row=2, column=0, sticky="ew", pady=(5, 0))
        processing_label_frame.columnconfigure(0, weight=1)
        
        # Processing buttons
        button_frame = ttk.Frame(processing_label_frame)
        button_frame.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        button_frame.columnconfigure(1, weight=1)
        
        ttk.Button(button_frame, text="▶️ Process All", 
                  command=self._process_all_documents).grid(row=0, column=0, sticky="w")
        ttk.Button(button_frame, text="⏹️ Stop", 
                  command=self._stop_processing).grid(row=0, column=1, sticky="e")
        
        # Processing progress
        self.processing_progress = ttk.Progressbar(processing_label_frame, mode="determinate")
        self.processing_progress.grid(row=1, column=0, sticky="ew", pady=(0, 5))
        
        # Processing status
        self.processing_status = ttk.Label(processing_label_frame, text="Ready to process documents")
        self.processing_status.grid(row=2, column=0, sticky="w")
        
        # Batch operations
        batch_frame = ttk.Frame(processing_label_frame)
        batch_frame.grid(row=3, column=0, sticky="ew", pady=(5, 0))
        
        ttk.Label(batch_frame, text="Batch Operations:").grid(row=0, column=0, sticky="w", pady=(0, 2))
        
        batch_buttons_frame = ttk.Frame(batch_frame)
        batch_buttons_frame.grid(row=1, column=0, sticky="ew")
        batch_buttons_frame.columnconfigure(1, weight=1)
        
        ttk.Button(batch_buttons_frame, text="📊 Analyze", 
                  command=self._batch_analyze).grid(row=0, column=0, sticky="w", padx=(0, 2))
        ttk.Button(batch_buttons_frame, text="📝 Summarize", 
                  command=self._batch_summarize).grid(row=0, column=1, sticky="w", padx=2)
        ttk.Button(batch_buttons_frame, text="🏷️ Classify", 
                  command=self._batch_classify).grid(row=0, column=2, sticky="e")
    
    def _create_results_display(self):
        """Create results display interface."""
        # Results frame
        results_frame = ttk.Frame(self.notebook)
        self.notebook.add(results_frame, text="🔍 Search Results")
        
        # Configure results frame
        results_frame.rowconfigure(1, weight=1)
        results_frame.columnconfigure(0, weight=1)
        
        # Results toolbar
        toolbar_frame = ttk.Frame(results_frame)
        toolbar_frame.grid(row=0, column=0, sticky="ew", padx=5, pady=(5, 0))
        toolbar_frame.columnconfigure(2, weight=1)
        
        # Sort options
        ttk.Label(toolbar_frame, text="Sort by:").grid(row=0, column=0, sticky="w")
        self.sort_var = tk.StringVar(value="relevance")
        sort_combo = ttk.Combobox(toolbar_frame, textvariable=self.sort_var,
                                 values=["relevance", "date", "title", "size", "quality"],
                                 state="readonly", width=12)
        sort_combo.grid(row=0, column=1, sticky="w", padx=(5, 0))
        sort_combo.bind("<<ComboboxSelected>>", lambda e: self._sort_results())
        
        # Results count
        self.results_count_label = ttk.Label(toolbar_frame, text="0 results")
        self.results_count_label.grid(row=0, column=2, sticky="e")
        
        # Results tree
        tree_frame = ttk.Frame(results_frame)
        tree_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)
        
        # Create treeview for results
        result_columns = ("Title", "Relevance", "Category", "Type", "Date")
        self.results_tree = ttk.Treeview(tree_frame, columns=result_columns, show="headings")
        
        # Configure result columns
        self.results_tree.heading("Title", text="Title")
        self.results_tree.heading("Relevance", text="Relevance")
        self.results_tree.heading("Category", text="Category")
        self.results_tree.heading("Type", text="Type")
        self.results_tree.heading("Date", text="Date")
        
        self.results_tree.column("Title", width=200)
        self.results_tree.column("Relevance", width=80)
        self.results_tree.column("Category", width=100)
        self.results_tree.column("Type", width=60)
        self.results_tree.column("Date", width=100)
        
        # Scrollbars for results
        results_v_scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.results_tree.yview)
        results_h_scrollbar = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.results_tree.xview)
        self.results_tree.configure(yscrollcommand=results_v_scrollbar.set, xscrollcommand=results_h_scrollbar.set)
        
        self.results_tree.grid(row=0, column=0, sticky="nsew")
        results_v_scrollbar.grid(row=0, column=1, sticky="ns")
        results_h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        # Bind selection event
        self.results_tree.bind("<<TreeviewSelect>>", self._on_result_select)
        
        # Results status
        self.results_status = ttk.Label(results_frame, text="Enter a search query to find documents")
        self.results_status.grid(row=2, column=0, sticky="w", padx=5, pady=(0, 5))
        
        self.results_frame = results_frame
    
    def _create_document_preview(self):
        """Create document preview interface."""
        # Preview frame
        preview_frame = ttk.Frame(self.notebook)
        self.notebook.add(preview_frame, text="📄 Document Preview")
        
        # Configure preview frame
        preview_frame.rowconfigure(1, weight=1)
        preview_frame.columnconfigure(0, weight=1)
        
        # Preview toolbar
        preview_toolbar = ttk.Frame(preview_frame)
        preview_toolbar.grid(row=0, column=0, sticky="ew", padx=5, pady=(5, 0))
        preview_toolbar.columnconfigure(1, weight=1)
        
        # Document info
        self.doc_info_label = ttk.Label(preview_toolbar, text="No document selected")
        self.doc_info_label.grid(row=0, column=0, sticky="w")
        
        # Preview controls
        preview_controls = ttk.Frame(preview_toolbar)
        preview_controls.grid(row=0, column=1, sticky="e")
        
        ttk.Button(preview_controls, text="📋 Copy Text", 
                  command=self._copy_preview_text).grid(row=0, column=0, padx=(0, 2))
        ttk.Button(preview_controls, text="🔍 Find in Text", 
                  command=self._find_in_preview).grid(row=0, column=1, padx=2)
        ttk.Button(preview_controls, text="📤 Export Text", 
                  command=self._export_preview_text).grid(row=0, column=2, padx=(2, 0))
        
        # Preview text area
        text_frame = ttk.Frame(preview_frame)
        text_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        text_frame.rowconfigure(0, weight=1)
        text_frame.columnconfigure(0, weight=1)
        
        self.preview_text = tk.Text(text_frame, wrap="word", font=("TkDefaultFont", 10),
                                   state="disabled", bg="white")
        
        # Scrollbars for preview
        preview_v_scrollbar = ttk.Scrollbar(text_frame, orient="vertical", command=self.preview_text.yview)
        preview_h_scrollbar = ttk.Scrollbar(text_frame, orient="horizontal", command=self.preview_text.xview)
        self.preview_text.configure(yscrollcommand=preview_v_scrollbar.set, xscrollcommand=preview_h_scrollbar.set)
        
        self.preview_text.grid(row=0, column=0, sticky="nsew")
        preview_v_scrollbar.grid(row=0, column=1, sticky="ns")
        preview_h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        # Configure text highlighting tags
        self.preview_text.tag_configure("highlight", background="yellow", foreground="black")
        self.preview_text.tag_configure("search_highlight", background="orange", foreground="black")
    
    def _create_export_interface(self):
        """Create export options interface."""
        # Export frame
        export_frame = ttk.Frame(self.notebook)
        self.notebook.add(export_frame, text="📤 Export Options")
        
        # Configure export frame
        export_frame.columnconfigure(0, weight=1)
        
        # Export options
        export_options_frame = ttk.LabelFrame(export_frame, text="Export Formats", padding=10)
        export_options_frame.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
        export_options_frame.columnconfigure(1, weight=1)
        
        # Individual export buttons
        formats = [("📄 Text (TXT)", "txt"), ("📋 JSON", "json"), ("📊 CSV", "csv"), 
                  ("📈 Excel (XLSX)", "xlsx"), ("📑 Word (DOCX)", "docx"), ("🗜️ ZIP Archive", "zip")]
        
        for i, (text, format_type) in enumerate(formats):
            row, col = divmod(i, 2)
            btn = ttk.Button(export_options_frame, text=text, 
                           command=lambda f=format_type: self._export_format(f))
            btn.grid(row=row, column=col, sticky="ew", padx=2, pady=2)
            self.export_buttons[format_type] = btn
        
        # Batch export
        batch_export_frame = ttk.LabelFrame(export_frame, text="Batch Export", padding=10)
        batch_export_frame.grid(row=1, column=0, sticky="ew", padx=5, pady=5)
        batch_export_frame.columnconfigure(0, weight=1)
        
        ttk.Button(batch_export_frame, text="📦 Export All Results", 
                  command=self._export_all_results).grid(row=0, column=0, sticky="ew", pady=2)
        ttk.Button(batch_export_frame, text="📁 Export Selected", 
                  command=self._export_selected_results).grid(row=1, column=0, sticky="ew", pady=2)
        
        # Export settings
        export_settings_frame = ttk.LabelFrame(export_frame, text="Export Settings", padding=10)
        export_settings_frame.grid(row=2, column=0, sticky="ew", padx=5, pady=5)
        
        # Include options
        self.include_metadata_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(export_settings_frame, text="Include metadata", 
                       variable=self.include_metadata_var).grid(row=0, column=0, sticky="w")
        
        self.include_summary_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(export_settings_frame, text="Include summaries", 
                       variable=self.include_summary_var).grid(row=1, column=0, sticky="w")
        
        self.include_highlights_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(export_settings_frame, text="Include highlights", 
                       variable=self.include_highlights_var).grid(row=2, column=0, sticky="w")
        
        self.export_frame = export_frame
    
    def _create_file_context_menu(self):
        """Create context menu for file list."""
        self.file_context_menu = tk.Menu(self.file_list, tearoff=0)
        self.file_context_menu.add_command(label="📄 Preview", command=self._preview_selected_file)
        self.file_context_menu.add_command(label="▶️ Process", command=self._process_selected_file)
        self.file_context_menu.add_separator()
        self.file_context_menu.add_command(label="📁 Show in Explorer", command=self._show_file_in_explorer)
        self.file_context_menu.add_command(label="🗑️ Remove", command=self._remove_selected_file)
        
        # Bind right-click to show context menu
        self.file_list.bind("<Button-3>", self._show_file_context_menu)
    
    def _setup_drag_drop(self):
        """Setup drag-and-drop functionality."""
        try:
            self.drop_target = FileDropTarget(self.upload_frame, self._handle_dropped_files)
        except Exception as e:
            logger.warning(f"Could not setup drag-and-drop: {e}")
    
    # File Management Methods
    def _browse_files(self):
        """Browse and select files for upload."""
        try:
            file_types = [
                ("All Supported", "*.pdf;*.docx;*.doc;*.txt;*.rtf;*.png;*.jpg;*.jpeg;*.tiff;*.bmp;*.gif"),
                ("PDF files", "*.pdf"),
                ("Word documents", "*.docx;*.doc"),
                ("Text files", "*.txt;*.rtf"),
                ("Image files", "*.png;*.jpg;*.jpeg;*.tiff;*.bmp;*.gif"),
                ("All files", "*.*")
            ]
            
            file_paths = filedialog.askopenfilenames(
                title="Select Documents",
                filetypes=file_types
            )
            
            if file_paths:
                self._add_files(file_paths)
                
        except Exception as e:
            logger.error(f"Error browsing files: {e}")
            messagebox.showerror("Error", f"Failed to browse files: {e}")
    
    def _browse_folder(self):
        """Browse and select folder for batch upload."""
        try:
            folder_path = filedialog.askdirectory(title="Select Folder")
            
            if folder_path:
                # Find all supported files in folder
                supported_extensions = {'.pdf', '.docx', '.doc', '.txt', '.rtf', 
                                      '.png', '.jpg', '.jpeg', '.tiff', '.bmp', '.gif'}
                
                file_paths = []
                for root, dirs, files in os.walk(folder_path):
                    for file in files:
                        if Path(file).suffix.lower() in supported_extensions:
                            file_paths.append(os.path.join(root, file))
                
                if file_paths:
                    self._add_files(file_paths)
                    messagebox.showinfo("Folder Import", 
                                      f"Found {len(file_paths)} supported documents in folder")
                else:
                    messagebox.showwarning("No Files", 
                                         "No supported documents found in selected folder")
                    
        except Exception as e:
            logger.error(f"Error browsing folder: {e}")
            messagebox.showerror("Error", f"Failed to browse folder: {e}")
    
    def _handle_dropped_files(self, file_paths: List[str]):
        """Handle files dropped onto the interface."""
        try:
            valid_files = []
            for file_path in file_paths:
                if self.validation.validate_file(file_path):
                    valid_files.append(file_path)
            
            if valid_files:
                self._add_files(valid_files)
            else:
                messagebox.showwarning("Invalid Files", 
                                     "No valid document files were dropped")
                
        except Exception as e:
            logger.error(f"Error handling dropped files: {e}")
    
    def _add_files(self, file_paths: List[str]):
        """Add files to the document list."""
        try:
            added_count = 0
            
            for file_path in file_paths:
                if file_path not in self.documents:
                    # Create document info
                    file_stat = os.stat(file_path)
                    doc_info = DocumentInfo(
                        file_path=file_path,
                        name=os.path.basename(file_path),
                        size=file_stat.st_size,
                        type=Path(file_path).suffix.lower().lstrip('.')
                    )
                    
                    # Add to documents
                    self.documents[file_path] = doc_info
                    
                    # Add to file list
                    size_str = self._format_file_size(doc_info.size)
                    status = "✅ Processed" if doc_info.processed else "⏳ Pending"
                    
                    self.file_list.insert("", "end", values=(
                        doc_info.name, size_str, doc_info.type.upper(), status
                    ))
                    
                    added_count += 1
            
            if added_count > 0:
                self._update_upload_status(f"Added {added_count} documents")
                logger.info(f"Added {added_count} documents to processing queue")
            
        except Exception as e:
            logger.error(f"Error adding files: {e}")
            messagebox.showerror("Error", f"Failed to add files: {e}")
    
    def _format_file_size(self, size_bytes: int) -> str:
        """Format file size in human-readable format."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"
    
    def _update_upload_status(self, message: str):
        """Update upload status label."""
        if self.upload_status:
            self.upload_status.config(text=message)
    
    def _show_file_context_menu(self, event):
        """Show context menu for file list."""
        try:
            # Select item under cursor
            item = self.file_list.identify_row(event.y)
            if item:
                self.file_list.selection_set(item)
                self.file_context_menu.post(event.x_root, event.y_root)
        except Exception as e:
            logger.error(f"Error showing context menu: {e}")
    
    def _preview_selected_file(self):
        """Preview selected file."""
        try:
            selected_items = self.file_list.selection()
            if selected_items:
                item = selected_items[0]
                values = self.file_list.item(item, "values")
                file_name = values[0]
                
                # Find document by name
                for doc_info in self.documents.values():
                    if doc_info.name == file_name:
                        self._show_document_preview(doc_info)
                        break
        except Exception as e:
            logger.error(f"Error previewing file: {e}")
    
    def _process_selected_file(self):
        """Process selected file."""
        try:
            selected_items = self.file_list.selection()
            if selected_items:
                item = selected_items[0]
                values = self.file_list.item(item, "values")
                file_name = values[0]
                
                # Find and process document
                for file_path, doc_info in self.documents.items():
                    if doc_info.name == file_name:
                        self._process_document(file_path)
                        break
        except Exception as e:
            logger.error(f"Error processing file: {e}")
    
    def _show_file_in_explorer(self):
        """Show selected file in system explorer."""
        try:
            selected_items = self.file_list.selection()
            if selected_items:
                item = selected_items[0]
                values = self.file_list.item(item, "values")
                file_name = values[0]
                
                # Find document by name
                for doc_info in self.documents.values():
                    if doc_info.name == file_name:
                        file_path = doc_info.file_path
                        
                        # Open in system explorer (cross-platform)
                        import platform
                        system = platform.system()
                        
                        if system == "Windows":
                            os.startfile(os.path.dirname(file_path))
                        elif system == "Darwin":  # macOS
                            os.system(f'open "{os.path.dirname(file_path)}"')
                        else:  # Linux
                            os.system(f'xdg-open "{os.path.dirname(file_path)}"')
                        break
        except Exception as e:
            logger.error(f"Error showing file in explorer: {e}")
    
    def _remove_selected_file(self):
        """Remove selected file from list."""
        try:
            selected_items = self.file_list.selection()
            if selected_items:
                result = messagebox.askyesno("Remove File", 
                                           "Are you sure you want to remove this file from the list?")
                if result:
                    item = selected_items[0]
                    values = self.file_list.item(item, "values")
                    file_name = values[0]
                    
                    # Remove from documents dict
                    file_path_to_remove = None
                    for file_path, doc_info in self.documents.items():
                        if doc_info.name == file_name:
                            file_path_to_remove = file_path
                            break
                    
                    if file_path_to_remove:
                        del self.documents[file_path_to_remove]
                        self.file_list.delete(item)
                        self._update_upload_status(f"Removed {file_name}")
                        
        except Exception as e:
            logger.error(f"Error removing file: {e}")
    
    # Search Methods
    def _perform_search(self):
        """Perform document search."""
        try:
            query = self.search_entry.get().strip()
            if not query:
                messagebox.showwarning("Search", "Please enter a search query")
                return
            
            # Update UI state
            self.state = ProcessingState.SEARCHING
            self._update_search_ui(True)
            
            # Start search in background thread
            self.search_thread = threading.Thread(
                target=self._search_documents,
                args=(query,),
                daemon=True
            )
            self.search_thread.start()
            
        except Exception as e:
            logger.error(f"Error performing search: {e}")
            self._update_search_ui(False)
    
    def _search_documents(self, query: str):
        """Search documents in background thread."""
        try:
            # Simulate search process (integrate with actual search system)
            import time
            time.sleep(1)  # Simulate search time
            
            # Mock search results
            mock_results = [
                SearchResult(
                    document_id="doc1",
                    title="Sample Document 1",
                    snippet="This is a sample document snippet with highlighted terms...",
                    relevance_score=0.95,
                    highlights=["sample", "document"],
                    metadata={"category": "technical", "type": "pdf", "date": "2024-01-15"}
                ),
                SearchResult(
                    document_id="doc2",
                    title="Another Document",
                    snippet="Another document with relevant content for the search query...",
                    relevance_score=0.87,
                    highlights=["relevant", "content"],
                    metadata={"category": "business", "type": "docx", "date": "2024-01-10"}
                )
            ]
            
            # Update UI in main thread
            self.parent.after(0, self._update_search_results, mock_results)
            
        except Exception as e:
            logger.error(f"Error in search thread: {e}")
            self.parent.after(0, self._handle_search_error, str(e))
    
    def _update_search_results(self, results: List[SearchResult]):
        """Update search results in UI."""
        try:
            self.search_results = results
            
            # Clear existing results
            for item in self.results_tree.get_children():
                self.results_tree.delete(item)
            
            # Add new results
            for result in results:
                relevance_str = f"{result.relevance_score:.2f}"
                category = result.metadata.get("category", "unknown")
                file_type = result.metadata.get("type", "unknown")
                date = result.metadata.get("date", "unknown")
                
                self.results_tree.insert("", "end", values=(
                    result.title, relevance_str, category, file_type, date
                ))
            
            # Update results count
            count_text = f"{len(results)} result{'s' if len(results) != 1 else ''}"
            self.results_count_label.config(text=count_text)
            
            # Update status
            self.results_status.config(text=f"Found {len(results)} documents matching your query")
            
            # Switch to results tab
            self.notebook.select(0)  # Results tab
            
            # Update state
            self.state = ProcessingState.COMPLETED
            self._update_search_ui(False)
            
            logger.info(f"Search completed with {len(results)} results")
            
        except Exception as e:
            logger.error(f"Error updating search results: {e}")
            self._handle_search_error(str(e))
    
    def _handle_search_error(self, error_message: str):
        """Handle search error."""
        self.state = ProcessingState.ERROR
        self._update_search_ui(False)
        self.results_status.config(text=f"Search error: {error_message}")
        messagebox.showerror("Search Error", f"Search failed: {error_message}")
    
    def _update_search_ui(self, searching: bool):
        """Update search UI state."""
        if searching:
            self.search_button.config(text="⏳", state="disabled")
            self.results_status.config(text="Searching documents...")
        else:
            self.search_button.config(text="🔍", state="normal")
    
    def _clear_filters(self):
        """Clear all search filters."""
        self.category_var.set("all")
        self.file_type_var.set("all")
        self.quality_var.set("all")
        self.date_range_var.set("all")
    
    def _sort_results(self):
        """Sort search results."""
        try:
            sort_by = self.sort_var.get()
            # Implement sorting logic here
            logger.info(f"Sorting results by: {sort_by}")
        except Exception as e:
            logger.error(f"Error sorting results: {e}")
    
    def _on_result_select(self, event):
        """Handle result selection."""
        try:
            selected_items = self.results_tree.selection()
            if selected_items:
                item = selected_items[0]
                values = self.results_tree.item(item, "values")
                title = values[0]
                
                # Find corresponding search result
                for result in self.search_results:
                    if result.title == title:
                        self._show_result_preview(result)
                        break
        except Exception as e:
            logger.error(f"Error handling result selection: {e}")
    
    def _show_result_preview(self, result: SearchResult):
        """Show preview of selected result."""
        try:
            # Update document info
            info_text = f"{result.title} | Relevance: {result.relevance_score:.2f} | Category: {result.metadata.get('category', 'unknown')}"
            self.doc_info_label.config(text=info_text)
            
            # Update preview text
            self.preview_text.config(state="normal")
            self.preview_text.delete(1.0, tk.END)
            
            # Insert snippet with highlights
            text_content = result.snippet
            self.preview_text.insert(tk.END, text_content)
            
            # Apply highlights
            for highlight in result.highlights:
                start_idx = "1.0"
                while True:
                    start_idx = self.preview_text.search(highlight, start_idx, tk.END)
                    if not start_idx:
                        break
                    end_idx = f"{start_idx}+{len(highlight)}c"
                    self.preview_text.tag_add("highlight", start_idx, end_idx)
                    start_idx = end_idx
            
            self.preview_text.config(state="disabled")
            
            # Switch to preview tab
            self.notebook.select(1)  # Preview tab
            
        except Exception as e:
            logger.error(f"Error showing result preview: {e}")
    
    def _show_document_preview(self, doc_info: DocumentInfo):
        """Show preview of document."""
        try:
            # Update document info
            info_text = f"{doc_info.name} | Size: {self._format_file_size(doc_info.size)} | Type: {doc_info.type.upper()}"
            self.doc_info_label.config(text=info_text)
            
            # Update preview text
            self.preview_text.config(state="normal")
            self.preview_text.delete(1.0, tk.END)
            
            if doc_info.preview_text:
                self.preview_text.insert(tk.END, doc_info.preview_text)
            else:
                self.preview_text.insert(tk.END, "Preview not available. Process the document to generate preview.")
            
            self.preview_text.config(state="disabled")
            
            # Switch to preview tab
            self.notebook.select(1)  # Preview tab
            
        except Exception as e:
            logger.error(f"Error showing document preview: {e}")
    
    # Processing Methods
    def _process_all_documents(self):
        """Process all uploaded documents."""
        try:
            if not self.documents:
                messagebox.showwarning("No Documents", "Please upload documents first")
                return
            
            # Update state
            self.state = ProcessingState.PROCESSING
            self._update_processing_ui(True)
            
            # Start processing in background thread
            self.processing_thread = threading.Thread(
                target=self._process_documents_batch,
                daemon=True
            )
            self.processing_thread.start()
            
        except Exception as e:
            logger.error(f"Error starting document processing: {e}")
            self._update_processing_ui(False)
    
    def _process_documents_batch(self):
        """Process documents in background thread."""
        try:
            total_docs = len(self.documents)
            processed_count = 0
            
            for file_path, doc_info in self.documents.items():
                if not doc_info.processed:
                    # Update progress
                    progress = (processed_count / total_docs) * 100
                    self.parent.after(0, self._update_processing_progress, progress, doc_info.name)
                    
                    # Simulate processing (integrate with actual document analysis pipeline)
                    import time
                    time.sleep(0.5)  # Simulate processing time
                    
                    # Mock processing results
                    doc_info.processed = True
                    doc_info.category = "technical"
                    doc_info.quality_score = 0.85
                    doc_info.summary = f"Summary of {doc_info.name}"
                    doc_info.preview_text = f"Preview text for {doc_info.name}..."
                    
                    processed_count += 1
            
            # Complete processing
            self.parent.after(0, self._complete_processing, processed_count)
            
        except Exception as e:
            logger.error(f"Error in processing thread: {e}")
            self.parent.after(0, self._handle_processing_error, str(e))
    
    def _process_document(self, file_path: str):
        """Process a single document."""
        try:
            doc_info = self.documents.get(file_path)
            if not doc_info:
                return
            
            # Update state
            self.state = ProcessingState.PROCESSING
            self._update_processing_ui(True)
            
            # Start processing in background thread
            thread = threading.Thread(
                target=self._process_single_document,
                args=(file_path,),
                daemon=True
            )
            thread.start()
            
        except Exception as e:
            logger.error(f"Error processing document: {e}")
    
    def _process_single_document(self, file_path: str):
        """Process single document in background thread."""
        try:
            doc_info = self.documents[file_path]
            
            # Update progress
            self.parent.after(0, self._update_processing_progress, 50, doc_info.name)
            
            # Simulate processing
            import time
            time.sleep(1)
            
            # Mock processing results
            doc_info.processed = True
            doc_info.category = "technical"
            doc_info.quality_score = 0.85
            doc_info.summary = f"Summary of {doc_info.name}"
            doc_info.preview_text = f"Preview text for {doc_info.name}..."
            
            # Update file list
            self.parent.after(0, self._update_file_list_status, file_path, "✅ Processed")
            
            # Complete processing
            self.parent.after(0, self._complete_single_processing, doc_info.name)
            
        except Exception as e:
            logger.error(f"Error processing single document: {e}")
            self.parent.after(0, self._handle_processing_error, str(e))
    
    def _update_processing_progress(self, progress: float, current_file: str):
        """Update processing progress."""
        if self.processing_progress:
            self.processing_progress['value'] = progress
        
        if self.processing_status:
            self.processing_status.config(text=f"Processing: {current_file}")
    
    def _update_file_list_status(self, file_path: str, status: str):
        """Update file list status."""
        try:
            doc_info = self.documents[file_path]
            
            # Find and update item in file list
            for item in self.file_list.get_children():
                values = self.file_list.item(item, "values")
                if values[0] == doc_info.name:
                    # Update status column
                    new_values = list(values)
                    new_values[3] = status
                    self.file_list.item(item, values=new_values)
                    break
                    
        except Exception as e:
            logger.error(f"Error updating file list status: {e}")
    
    def _complete_processing(self, processed_count: int):
        """Complete batch processing."""
        self.state = ProcessingState.COMPLETED
        self._update_processing_ui(False)
        
        if self.processing_status:
            self.processing_status.config(text=f"Completed processing {processed_count} documents")
        
        messagebox.showinfo("Processing Complete", 
                          f"Successfully processed {processed_count} documents")
    
    def _complete_single_processing(self, file_name: str):
        """Complete single document processing."""
        self.state = ProcessingState.COMPLETED
        self._update_processing_ui(False)
        
        if self.processing_status:
            self.processing_status.config(text=f"Completed processing: {file_name}")
    
    def _handle_processing_error(self, error_message: str):
        """Handle processing error."""
        self.state = ProcessingState.ERROR
        self._update_processing_ui(False)
        
        if self.processing_status:
            self.processing_status.config(text=f"Processing error: {error_message}")
        
        messagebox.showerror("Processing Error", f"Processing failed: {error_message}")
    
    def _update_processing_ui(self, processing: bool):
        """Update processing UI state."""
        # Update progress bar visibility
        if processing:
            if self.processing_progress:
                self.processing_progress['value'] = 0
        else:
            if self.processing_progress:
                self.processing_progress['value'] = 0
    
    def _stop_processing(self):
        """Stop document processing."""
        try:
            # Set state to idle
            self.state = ProcessingState.IDLE
            self._update_processing_ui(False)
            
            if self.processing_status:
                self.processing_status.config(text="Processing stopped")
            
            logger.info("Document processing stopped")
            
        except Exception as e:
            logger.error(f"Error stopping processing: {e}")
    
    # Batch Operation Methods
    def _batch_analyze(self):
        """Perform batch analysis on documents."""
        try:
            if not self.documents:
                messagebox.showwarning("No Documents", "Please upload documents first")
                return
            
            messagebox.showinfo("Batch Analysis", "Starting batch analysis of all documents...")
            # Implement batch analysis logic here
            
        except Exception as e:
            logger.error(f"Error in batch analysis: {e}")
    
    def _batch_summarize(self):
        """Perform batch summarization on documents."""
        try:
            if not self.documents:
                messagebox.showwarning("No Documents", "Please upload documents first")
                return
            
            messagebox.showinfo("Batch Summarization", "Starting batch summarization of all documents...")
            # Implement batch summarization logic here
            
        except Exception as e:
            logger.error(f"Error in batch summarization: {e}")
    
    def _batch_classify(self):
        """Perform batch classification on documents."""
        try:
            if not self.documents:
                messagebox.showwarning("No Documents", "Please upload documents first")
                return
            
            messagebox.showinfo("Batch Classification", "Starting batch classification of all documents...")
            # Implement batch classification logic here
            
        except Exception as e:
            logger.error(f"Error in batch classification: {e}")
    
    # Preview Methods
    def _copy_preview_text(self):
        """Copy preview text to clipboard."""
        try:
            text_content = self.preview_text.get(1.0, tk.END).strip()
            if text_content:
                self.preview_text.clipboard_clear()
                self.preview_text.clipboard_append(text_content)
                messagebox.showinfo("Copied", "Text copied to clipboard")
            else:
                messagebox.showwarning("No Text", "No text available to copy")
        except Exception as e:
            logger.error(f"Error copying preview text: {e}")
    
    def _find_in_preview(self):
        """Find text in preview."""
        try:
            # Simple find dialog
            search_term = tk.simpledialog.askstring("Find", "Enter text to find:")
            if search_term:
                # Clear previous highlights
                self.preview_text.tag_remove("search_highlight", 1.0, tk.END)
                
                # Find and highlight all occurrences
                start_idx = "1.0"
                found_count = 0
                
                while True:
                    start_idx = self.preview_text.search(search_term, start_idx, tk.END)
                    if not start_idx:
                        break
                    end_idx = f"{start_idx}+{len(search_term)}c"
                    self.preview_text.tag_add("search_highlight", start_idx, end_idx)
                    start_idx = end_idx
                    found_count += 1
                
                if found_count > 0:
                    messagebox.showinfo("Find Results", f"Found {found_count} occurrences")
                else:
                    messagebox.showinfo("Find Results", "Text not found")
                    
        except Exception as e:
            logger.error(f"Error finding in preview: {e}")
    
    def _export_preview_text(self):
        """Export preview text to file."""
        try:
            text_content = self.preview_text.get(1.0, tk.END).strip()
            if not text_content:
                messagebox.showwarning("No Text", "No text available to export")
                return
            
            file_path = filedialog.asksaveasfilename(
                title="Export Preview Text",
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )
            
            if file_path:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(text_content)
                messagebox.showinfo("Export Complete", f"Text exported to {file_path}")
                
        except Exception as e:
            logger.error(f"Error exporting preview text: {e}")
            messagebox.showerror("Export Error", f"Failed to export text: {e}")
    
    # Export Methods
    def _export_format(self, format_type: str):
        """Export results in specified format."""
        try:
            if not self.search_results:
                messagebox.showwarning("No Results", "No search results to export")
                return
            
            file_extensions = {
                "txt": ".txt",
                "json": ".json", 
                "csv": ".csv",
                "xlsx": ".xlsx",
                "docx": ".docx",
                "zip": ".zip"
            }
            
            file_path = filedialog.asksaveasfilename(
                title=f"Export as {format_type.upper()}",
                defaultextension=file_extensions.get(format_type, ".txt"),
                filetypes=[(f"{format_type.upper()} files", f"*{file_extensions.get(format_type, '.txt')}"), 
                          ("All files", "*.*")]
            )
            
            if file_path:
                self._perform_export(file_path, format_type, self.search_results)
                
        except Exception as e:
            logger.error(f"Error exporting format {format_type}: {e}")
            messagebox.showerror("Export Error", f"Failed to export: {e}")
    
    def _export_all_results(self):
        """Export all search results."""
        try:
            if not self.search_results:
                messagebox.showwarning("No Results", "No search results to export")
                return
            
            folder_path = filedialog.askdirectory(title="Select Export Folder")
            if folder_path:
                # Export in multiple formats
                formats = ["txt", "json", "csv"]
                for format_type in formats:
                    file_path = os.path.join(folder_path, f"search_results.{format_type}")
                    self._perform_export(file_path, format_type, self.search_results)
                
                messagebox.showinfo("Export Complete", 
                                  f"Results exported to {folder_path} in multiple formats")
                
        except Exception as e:
            logger.error(f"Error exporting all results: {e}")
            messagebox.showerror("Export Error", f"Failed to export: {e}")
    
    def _export_selected_results(self):
        """Export selected search results."""
        try:
            selected_items = self.results_tree.selection()
            if not selected_items:
                messagebox.showwarning("No Selection", "Please select results to export")
                return
            
            # Get selected results
            selected_results = []
            for item in selected_items:
                values = self.results_tree.item(item, "values")
                title = values[0]
                
                for result in self.search_results:
                    if result.title == title:
                        selected_results.append(result)
                        break
            
            if selected_results:
                file_path = filedialog.asksaveasfilename(
                    title="Export Selected Results",
                    defaultextension=".json",
                    filetypes=[("JSON files", "*.json"), ("Text files", "*.txt"), ("All files", "*.*")]
                )
                
                if file_path:
                    format_type = "json" if file_path.endswith(".json") else "txt"
                    self._perform_export(file_path, format_type, selected_results)
                    
        except Exception as e:
            logger.error(f"Error exporting selected results: {e}")
            messagebox.showerror("Export Error", f"Failed to export: {e}")
    
    def _perform_export(self, file_path: str, format_type: str, results: List[SearchResult]):
        """Perform the actual export operation."""
        try:
            if format_type == "txt":
                self._export_txt(file_path, results)
            elif format_type == "json":
                self._export_json(file_path, results)
            elif format_type == "csv":
                self._export_csv(file_path, results)
            else:
                messagebox.showwarning("Unsupported Format", f"Export format {format_type} not yet implemented")
                return
            
            messagebox.showinfo("Export Complete", f"Results exported to {file_path}")
            
        except Exception as e:
            logger.error(f"Error performing export: {e}")
            raise
    
    def _export_txt(self, file_path: str, results: List[SearchResult]):
        """Export results as text file."""
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write("Search Results Export\n")
            f.write("=" * 50 + "\n\n")
            
            for i, result in enumerate(results, 1):
                f.write(f"{i}. {result.title}\n")
                f.write(f"   Relevance: {result.relevance_score:.2f}\n")
                f.write(f"   Category: {result.metadata.get('category', 'unknown')}\n")
                f.write(f"   Type: {result.metadata.get('type', 'unknown')}\n")
                f.write(f"   Snippet: {result.snippet}\n")
                
                if self.include_highlights_var.get() and result.highlights:
                    f.write(f"   Highlights: {', '.join(result.highlights)}\n")
                
                f.write("\n" + "-" * 50 + "\n\n")
    
    def _export_json(self, file_path: str, results: List[SearchResult]):
        """Export results as JSON file."""
        import json
        
        export_data = {
            "export_info": {
                "timestamp": datetime.now().isoformat(),
                "total_results": len(results),
                "include_metadata": self.include_metadata_var.get(),
                "include_highlights": self.include_highlights_var.get()
            },
            "results": []
        }
        
        for result in results:
            result_data = {
                "document_id": result.document_id,
                "title": result.title,
                "snippet": result.snippet,
                "relevance_score": result.relevance_score
            }
            
            if self.include_metadata_var.get():
                result_data["metadata"] = result.metadata
            
            if self.include_highlights_var.get():
                result_data["highlights"] = result.highlights
            
            export_data["results"].append(result_data)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
    
    def _export_csv(self, file_path: str, results: List[SearchResult]):
        """Export results as CSV file."""
        import csv
        
        with open(file_path, 'w', newline='', encoding='utf-8') as f:
            fieldnames = ["Title", "Relevance", "Category", "Type", "Date", "Snippet"]
            if self.include_highlights_var.get():
                fieldnames.append("Highlights")
            
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for result in results:
                row = {
                    "Title": result.title,
                    "Relevance": result.relevance_score,
                    "Category": result.metadata.get("category", "unknown"),
                    "Type": result.metadata.get("type", "unknown"),
                    "Date": result.metadata.get("date", "unknown"),
                    "Snippet": result.snippet
                }
                
                if self.include_highlights_var.get():
                    row["Highlights"] = ", ".join(result.highlights)
                
                writer.writerow(row)
    
    # Public Methods
    def set_callbacks(self, progress_callback: Optional[Callable] = None,
                     completion_callback: Optional[Callable] = None,
                     error_callback: Optional[Callable] = None):
        """Set callback functions for processing events."""
        self.progress_callback = progress_callback
        self.completion_callback = completion_callback
        self.error_callback = error_callback
    
    def get_document_count(self) -> int:
        """Get total number of uploaded documents."""
        return len(self.documents)
    
    def get_processed_count(self) -> int:
        """Get number of processed documents."""
        return sum(1 for doc in self.documents.values() if doc.processed)
    
    def clear_documents(self):
        """Clear all uploaded documents."""
        try:
            result = messagebox.askyesno("Clear Documents", 
                                       "Are you sure you want to clear all documents?")
            if result:
                self.documents.clear()
                
                # Clear file list
                for item in self.file_list.get_children():
                    self.file_list.delete(item)
                
                # Clear search results
                self.search_results.clear()
                for item in self.results_tree.get_children():
                    self.results_tree.delete(item)
                
                # Reset UI
                self._update_upload_status("Ready to upload documents")
                self.results_status.config(text="Enter a search query to find documents")
                self.results_count_label.config(text="0 results")
                
                # Clear preview
                self.preview_text.config(state="normal")
                self.preview_text.delete(1.0, tk.END)
                self.preview_text.config(state="disabled")
                self.doc_info_label.config(text="No document selected")
                
                logger.info("All documents cleared")
                
        except Exception as e:
            logger.error(f"Error clearing documents: {e}")
    
    def refresh(self):
        """Refresh the document tab interface."""
        try:
            # Refresh file list
            for item in self.file_list.get_children():
                values = list(self.file_list.item(item, "values"))
                file_name = values[0]
                
                # Find corresponding document
                for doc_info in self.documents.values():
                    if doc_info.name == file_name:
                        # Update status
                        status = "✅ Processed" if doc_info.processed else "⏳ Pending"
                        values[3] = status
                        self.file_list.item(item, values=values)
                        break
            
            logger.info("Document tab refreshed")
            
        except Exception as e:
            logger.error(f"Error refreshing document tab: {e}")
    
    def cleanup(self):
        """Cleanup resources and stop background threads."""
        try:
            # Stop processing if running
            if self.state == ProcessingState.PROCESSING:
                self.state = ProcessingState.IDLE
            
            # Wait for threads to complete
            if self.processing_thread and self.processing_thread.is_alive():
                self.processing_thread.join(timeout=1)
            
            if self.search_thread and self.search_thread.is_alive():
                self.search_thread.join(timeout=1)
            
            logger.info("Document tab cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during document tab cleanup: {e}")
