"""Comprehensive audio processing tab for the GUI.

This module provides the AudioTab class with advanced features:
- Complete audio processing interface with drag-drop support
- File upload and batch processing capabilities
- Recording controls integration with AudioRecorder
- Real-time transcription results display
- Export functionality (txt, docx, json)
- Progress bars and status monitoring
- Audio playback controls
- Transcription editing capabilities
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText
import tkinter.dnd as dnd
from typing import Optional, Dict, Any, List, Callable
import threading
import time
from pathlib import Path
from datetime import datetime
import json
import logging

# Import project modules
from .components.audio_recorder import AudioRecorder
from src.core.audio_processor import AudioProcessor, AudioProcessorError
from src.models.whisper_handler import WhisperHandler, TranscriptionResult
from config.settings import Settings
from src.utils.validation import Validation
from src.utils.audio_utils import AudioUtils

logger = logging.getLogger(__name__)


class ProcessingState:
    """Audio processing states for the tab."""
    IDLE = "idle"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"


class FileDropTarget:
    """Drag and drop target for audio files."""
    
    def __init__(self, widget, callback):
        """Initialize drop target.
        
        Args:
            widget: Target widget for drops
            callback: Function to call with dropped files
        """
        self.widget = widget
        self.callback = callback
        self.widget.drop_target_register(dnd.DND_FILES)
        self.widget.dnd_bind('<<Drop>>', self._on_drop)
    
    def _on_drop(self, event):
        """Handle file drop event."""
        try:
            files = self.widget.tk.splitlist(event.data)
            audio_files = []
            
            for file_path in files:
                path = Path(file_path)
                if path.suffix.lower() in ['.wav', '.mp3', '.m4a', '.flac', '.ogg']:
                    audio_files.append(path)
            
            if audio_files:
                self.callback(audio_files)
            else:
                messagebox.showwarning("Invalid Files", "Please drop audio files only.")
                
        except Exception as e:
            logger.error(f"Error handling file drop: {e}")
            messagebox.showerror("Drop Error", f"Error processing dropped files: {e}")


class AudioTab:
    """Comprehensive audio processing tab class."""
    
    def __init__(self, parent: ttk.Notebook,
                 audio_processor: Optional[AudioProcessor] = None,
                 whisper_handler: Optional[WhisperHandler] = None,
                 settings: Optional[Settings] = None):
        """Initialize the audio tab.
        
        Args:
            parent: Parent notebook widget
            audio_processor: AudioProcessor instance
            whisper_handler: WhisperHandler instance
            settings: Settings instance
        """
        self.parent = parent
        self.audio_processor = audio_processor
        self.whisper_handler = whisper_handler
        self.settings = settings or Settings()
        
        # Tab components
        self.frame = None
        self.left_panel = None
        self.right_panel = None
        
        # Recording components
        self.audio_recorder = None
        self.recording_frame = None
        
        # File processing components
        self.file_frame = None
        self.file_listbox = None
        self.upload_button = None
        self.process_button = None
        self.clear_button = None
        
        # Progress and status
        self.progress_frame = None
        self.progress_bar = None
        self.status_label = None
        self.current_file_label = None
        
        # Results display
        self.results_frame = None
        self.results_text = None
        self.results_tabs = None
        
        # Export controls
        self.export_frame = None
        self.export_txt_button = None
        self.export_docx_button = None
        self.export_json_button = None
        
        # Playback controls
        self.playback_frame = None
        self.play_button = None
        self.pause_button = None
        self.stop_button = None
        self.position_scale = None
        
        # State management
        self.state = ProcessingState.IDLE
        self.current_files = []
        self.transcription_results = {}
        self.processing_thread = None
        
        # Callbacks
        self.progress_callback = None
        self.completion_callback = None
        self.error_callback = None
        
        logger.info("AudioTab initialized")
    
    def create_tab(self) -> ttk.Frame:
        """Create the comprehensive audio processing tab.
        
        Returns:
            Audio tab frame
        """
        try:
            # Main tab frame
            self.frame = ttk.Frame(self.parent)
            self.parent.add(self.frame, text="🎤 Audio Processing")
            
            # Create main layout with paned window
            main_paned = ttk.PanedWindow(self.frame, orient='horizontal')
            main_paned.pack(fill='both', expand=True, padx=5, pady=5)
            
            # Left panel for controls
            self.left_panel = ttk.Frame(main_paned)
            main_paned.add(self.left_panel, weight=1)
            
            # Right panel for results
            self.right_panel = ttk.Frame(main_paned)
            main_paned.add(self.right_panel, weight=2)
            
            # Create all components
            self._create_recording_controls()
            self._create_file_upload()
            self._create_progress_status()
            self._create_results_display()
            self._create_export_controls()
            self._create_playback_controls()
            
            logger.info("Audio tab created successfully")
            return self.frame
            
        except Exception as e:
            logger.error(f"Error creating audio tab: {e}")
            # Return basic frame on error
            self.frame = ttk.Frame(self.parent)
            self.parent.add(self.frame, text="Audio Processing")
            return self.frame
    
    def _create_recording_controls(self):
        """Create audio recording controls section."""
        try:
            self.recording_frame = ttk.LabelFrame(
                self.left_panel, 
                text="🎙️ Audio Recording", 
                padding=10
            )
            self.recording_frame.pack(fill='x', padx=5, pady=5)
            
            # Create AudioRecorder component
            if self.audio_processor:
                self.audio_recorder = AudioRecorder(
                    self.recording_frame,
                    audio_processor=self.audio_processor,
                    settings=self.settings
                )
                
                # Set callbacks for recording events
                self.audio_recorder.set_callbacks(
                    recording_callback=self._on_recording_data,
                    error_callback=self._on_recording_error,
                    status_callback=self._on_recording_status_changed
                )
                
                # Create the recorder widget
                recorder_widget = self.audio_recorder.create_widget()
                recorder_widget.pack(fill='both', expand=True)
            else:
                # Show message if no audio processor available
                no_processor_label = ttk.Label(
                    self.recording_frame,
                    text="Audio processor not available.\nRecording functionality disabled.",
                    foreground='red',
                    justify='center'
                )
                no_processor_label.pack(pady=20)
                
        except Exception as e:
            logger.error(f"Error creating recording controls: {e}")
    
    def _create_file_upload(self):
        """Create file upload and batch processing interface."""
        try:
            self.file_frame = ttk.LabelFrame(
                self.left_panel, 
                text="📁 File Processing", 
                padding=10
            )
            self.file_frame.pack(fill='both', expand=True, padx=5, pady=5)
            
            # Upload buttons frame
            upload_frame = ttk.Frame(self.file_frame)
            upload_frame.pack(fill='x', pady=(0, 10))
            
            self.upload_button = ttk.Button(
                upload_frame,
                text="📂 Upload Files",
                command=self._upload_files,
                width=15
            )
            self.upload_button.pack(side='left', padx=(0, 5))
            
            self.clear_button = ttk.Button(
                upload_frame,
                text="🗑️ Clear All",
                command=self._clear_files,
                width=15
            )
            self.clear_button.pack(side='left', padx=5)
            
            self.process_button = ttk.Button(
                upload_frame,
                text="▶️ Process",
                command=self._process_files,
                width=15,
                state='disabled'
            )
            self.process_button.pack(side='right')
            
            # Drag-drop area with file list
            drop_frame = ttk.Frame(self.file_frame)
            drop_frame.pack(fill='both', expand=True)
            
            # Instructions label
            instructions = ttk.Label(
                drop_frame,
                text="Drag & drop audio files here or use Upload Files button",
                foreground='gray',
                justify='center'
            )
            instructions.pack(pady=5)
            
            # File listbox with scrollbar
            listbox_frame = ttk.Frame(drop_frame)
            listbox_frame.pack(fill='both', expand=True)
            
            self.file_listbox = tk.Listbox(
                listbox_frame,
                height=8,
                selectmode='extended'
            )
            
            scrollbar = ttk.Scrollbar(listbox_frame, orient='vertical')
            scrollbar.pack(side='right', fill='y')
            
            self.file_listbox.pack(side='left', fill='both', expand=True)
            self.file_listbox.config(yscrollcommand=scrollbar.set)
            scrollbar.config(command=self.file_listbox.yview)
            
            # Enable drag and drop
            self.drop_target = FileDropTarget(self.file_listbox, self._add_files)
            
            # Context menu for file list
            self._create_file_context_menu()
            
        except Exception as e:
            logger.error(f"Error creating file upload interface: {e}")
    
    def _create_file_context_menu(self):
        """Create context menu for file list."""
        try:
            self.file_context_menu = tk.Menu(self.file_listbox, tearoff=0)
            self.file_context_menu.add_command(
                label="Remove Selected",
                command=self._remove_selected_files
            )
            self.file_context_menu.add_command(
                label="Clear All",
                command=self._clear_files
            )
            self.file_context_menu.add_separator()
            self.file_context_menu.add_command(
                label="Show in Explorer",
                command=self._show_in_explorer
            )
            
            # Bind right-click to show menu
            self.file_listbox.bind("<Button-3>", self._show_context_menu)
            
        except Exception as e:
            logger.error(f"Error creating context menu: {e}")
    
    def _show_context_menu(self, event):
        """Show context menu at cursor position."""
        try:
            # Select item under cursor
            index = self.file_listbox.nearest(event.y)
            if index >= 0:
                self.file_listbox.selection_clear(0, 'end')
                self.file_listbox.selection_set(index)
            
            self.file_context_menu.post(event.x_root, event.y_root)
        except Exception as e:
            logger.error(f"Error showing context menu: {e}")
    
    def _create_progress_status(self):
        """Create progress and status monitoring section."""
        try:
            self.progress_frame = ttk.LabelFrame(
                self.left_panel, 
                text="📊 Processing Status", 
                padding=10
            )
            self.progress_frame.pack(fill='x', padx=5, pady=5)
            
            # Status label
            self.status_label = ttk.Label(
                self.progress_frame,
                text="Ready",
                foreground='green'
            )
            self.status_label.pack(anchor='w', pady=(0, 5))
            
            # Current file label
            self.current_file_label = ttk.Label(
                self.progress_frame,
                text="No file selected",
                foreground='gray'
            )
            self.current_file_label.pack(anchor='w', pady=(0, 5))
            
            # Progress bar
            self.progress_bar = ttk.Progressbar(
                self.progress_frame,
                mode='determinate',
                length=300
            )
            self.progress_bar.pack(fill='x', pady=(0, 5))
            
            # Progress percentage label
            self.progress_label = ttk.Label(
                self.progress_frame,
                text="0%"
            )
            self.progress_label.pack(anchor='w')
            
        except Exception as e:
            logger.error(f"Error creating progress status: {e}")
    
    def _create_results_display(self):
        """Create transcription results display section."""
        try:
            self.results_frame = ttk.LabelFrame(
                self.right_panel, 
                text="📝 Transcription Results", 
                padding=10
            )
            self.results_frame.pack(fill='both', expand=True, padx=5, pady=5)
            
            # Create notebook for multiple result views
            self.results_tabs = ttk.Notebook(self.results_frame)
            self.results_tabs.pack(fill='both', expand=True)
            
            # Text view tab
            text_frame = ttk.Frame(self.results_tabs)
            self.results_tabs.add(text_frame, text="📄 Text")
            
            # Text widget with scrollbar
            text_container = ttk.Frame(text_frame)
            text_container.pack(fill='both', expand=True)
            
            self.results_text = ScrolledText(
                text_container,
                wrap='word',
                height=15,
                font=('Consolas', 10)
            )
            self.results_text.pack(fill='both', expand=True)
            
            # JSON view tab
            json_frame = ttk.Frame(self.results_tabs)
            self.results_tabs.add(json_frame, text="🔧 JSON")
            
            self.results_json = ScrolledText(
                json_frame,
                wrap='word',
                height=15,
                font=('Consolas', 9)
            )
            self.results_json.pack(fill='both', expand=True)
            
            # Statistics tab
            stats_frame = ttk.Frame(self.results_tabs)
            self.results_tabs.add(stats_frame, text="📊 Statistics")
            
            self.results_stats = ScrolledText(
                stats_frame,
                wrap='word',
                height=15,
                font=('Consolas', 9)
            )
            self.results_stats.pack(fill='both', expand=True)
            
            # Initially show placeholder text
            self._show_placeholder_text()
            
        except Exception as e:
            logger.error(f"Error creating results display: {e}")
    
    def _create_export_controls(self):
        """Create export functionality controls."""
        try:
            self.export_frame = ttk.LabelFrame(
                self.right_panel, 
                text="💾 Export Results", 
                padding=10
            )
            self.export_frame.pack(fill='x', padx=5, pady=5)
            
            # Export buttons frame
            buttons_frame = ttk.Frame(self.export_frame)
            buttons_frame.pack(fill='x')
            
            self.export_txt_button = ttk.Button(
                buttons_frame,
                text="📄 Export TXT",
                command=self._export_txt,
                width=15,
                state='disabled'
            )
            self.export_txt_button.pack(side='left', padx=(0, 5))
            
            self.export_docx_button = ttk.Button(
                buttons_frame,
                text="📝 Export DOCX",
                command=self._export_docx,
                width=15,
                state='disabled'
            )
            self.export_docx_button.pack(side='left', padx=5)
            
            self.export_json_button = ttk.Button(
                buttons_frame,
                text="🔧 Export JSON",
                command=self._export_json,
                width=15,
                state='disabled'
            )
            self.export_json_button.pack(side='left', padx=5)
            
            # Export all button
            self.export_all_button = ttk.Button(
                buttons_frame,
                text="📦 Export All",
                command=self._export_all,
                width=15,
                state='disabled'
            )
            self.export_all_button.pack(side='right')
            
        except Exception as e:
            logger.error(f"Error creating export controls: {e}")
    
    def _create_playback_controls(self):
        """Create audio playback controls."""
        try:
            self.playback_frame = ttk.LabelFrame(
                self.right_panel, 
                text="🔊 Audio Playback", 
                padding=10
            )
            self.playback_frame.pack(fill='x', padx=5, pady=5)
            
            # Playback buttons frame
            controls_frame = ttk.Frame(self.playback_frame)
            controls_frame.pack(fill='x', pady=(0, 10))
            
            self.play_button = ttk.Button(
                controls_frame,
                text="▶️ Play",
                command=self._play_audio,
                width=10,
                state='disabled'
            )
            self.play_button.pack(side='left', padx=(0, 5))
            
            self.pause_button = ttk.Button(
                controls_frame,
                text="⏸️ Pause",
                command=self._pause_audio,
                width=10,
                state='disabled'
            )
            self.pause_button.pack(side='left', padx=5)
            
            self.stop_button = ttk.Button(
                controls_frame,
                text="⏹️ Stop",
                command=self._stop_audio,
                width=10,
                state='disabled'
            )
            self.stop_button.pack(side='left', padx=5)
            
            # Volume control
            volume_frame = ttk.Frame(controls_frame)
            volume_frame.pack(side='right', padx=10)
            
            ttk.Label(volume_frame, text="🔊").pack(side='left')
            self.volume_scale = ttk.Scale(
                volume_frame,
                from_=0,
                to=100,
                orient='horizontal',
                length=100,
                command=self._on_volume_changed
            )
            self.volume_scale.set(70)  # Default volume
            self.volume_scale.pack(side='left', padx=5)
            
            # Position control
            position_frame = ttk.Frame(self.playback_frame)
            position_frame.pack(fill='x')
            
            ttk.Label(position_frame, text="Position:").pack(side='left')
            self.position_scale = ttk.Scale(
                position_frame,
                from_=0,
                to=100,
                orient='horizontal',
                command=self._on_position_changed
            )
            self.position_scale.pack(side='left', fill='x', expand=True, padx=10)
            
            self.time_label = ttk.Label(position_frame, text="00:00 / 00:00")
            self.time_label.pack(side='right')
            
        except Exception as e:
            logger.error(f"Error creating playback controls: {e}")
    
    def _show_placeholder_text(self):
        """Show placeholder text in results display."""
        try:
            placeholder_text = """Welcome to Audio Processing!

To get started:
1. Use the recording controls to record audio directly
2. Upload audio files using the Upload Files button
3. Drag and drop audio files into the file list
4. Click Process to transcribe your audio files

Supported formats: WAV, MP3, M4A, FLAC, OGG

Results will appear here after processing."""
            
            self.results_text.delete(1.0, 'end')
            self.results_text.insert(1.0, placeholder_text)
            self.results_text.config(state='disabled')
            
            self.results_json.delete(1.0, 'end')
            self.results_json.insert(1.0, "{\n  \"message\": \"No transcription data available\"\n}")
            self.results_json.config(state='disabled')
            
            self.results_stats.delete(1.0, 'end')
            self.results_stats.insert(1.0, "No processing statistics available")
            self.results_stats.config(state='disabled')
            
        except Exception as e:
            logger.error(f"Error showing placeholder text: {e}")
    
    # File Management Methods
    def _upload_files(self):
        """Open file dialog to upload audio files."""
        try:
            filetypes = [
                ("Audio files", "*.wav *.mp3 *.m4a *.flac *.ogg"),
                ("WAV files", "*.wav"),
                ("MP3 files", "*.mp3"),
                ("M4A files", "*.m4a"),
                ("FLAC files", "*.flac"),
                ("OGG files", "*.ogg"),
                ("All files", "*.*")
            ]
            
            files = filedialog.askopenfilenames(
                title="Select Audio Files",
                filetypes=filetypes
            )
            
            if files:
                file_paths = [Path(f) for f in files]
                self._add_files(file_paths)
                
        except Exception as e:
            logger.error(f"Error uploading files: {e}")
            messagebox.showerror("Upload Error", f"Error uploading files: {e}")
    
    def _add_files(self, file_paths: List[Path]):
        """Add files to the processing list."""
        try:
            added_count = 0
            
            for file_path in file_paths:
                # Validate file
                validation_result = Validation.validate_audio_file(file_path)
                if validation_result.is_valid:
                    # Check if file already exists
                    if str(file_path) not in self.current_files:
                        self.current_files.append(str(file_path))
                        self.file_listbox.insert('end', file_path.name)
                        added_count += 1
                    else:
                        logger.info(f"File already in list: {file_path.name}")
                else:
                    logger.warning(f"Invalid audio file: {file_path.name} - {validation_result.message}")
                    messagebox.showwarning(
                        "Invalid File", 
                        f"Skipped invalid file: {file_path.name}\n{validation_result.message}"
                    )
            
            if added_count > 0:
                self.process_button.config(state='normal')
                logger.info(f"Added {added_count} files to processing list")
            
        except Exception as e:
            logger.error(f"Error adding files: {e}")
            messagebox.showerror("Add Files Error", f"Error adding files: {e}")
    
    def _remove_selected_files(self):
        """Remove selected files from the list."""
        try:
            selected_indices = self.file_listbox.curselection()
            if not selected_indices:
                return
            
            # Remove from back to front to maintain indices
            for index in reversed(selected_indices):
                self.file_listbox.delete(index)
                if index < len(self.current_files):
                    removed_file = self.current_files.pop(index)
                    logger.info(f"Removed file: {Path(removed_file).name}")
            
            # Disable process button if no files
            if not self.current_files:
                self.process_button.config(state='disabled')
                
        except Exception as e:
            logger.error(f"Error removing files: {e}")
    
    def _clear_files(self):
        """Clear all files from the list."""
        try:
            self.file_listbox.delete(0, 'end')
            self.current_files.clear()
            self.transcription_results.clear()
            self.process_button.config(state='disabled')
            
            # Reset results display
            self._show_placeholder_text()
            self._disable_export_buttons()
            
            logger.info("Cleared all files")
            
        except Exception as e:
            logger.error(f"Error clearing files: {e}")
    
    def _show_in_explorer(self):
        """Show selected file in file explorer."""
        try:
            selected_indices = self.file_listbox.curselection()
            if not selected_indices:
                return
            
            index = selected_indices[0]
            if index < len(self.current_files):
                file_path = Path(self.current_files[index])
                if file_path.exists():
                    import subprocess
                    import platform
                    
                    if platform.system() == "Windows":
                        subprocess.run(["explorer", "/select,", str(file_path)])
                    elif platform.system() == "Darwin":  # macOS
                        subprocess.run(["open", "-R", str(file_path)])
                    else:  # Linux
                        subprocess.run(["xdg-open", str(file_path.parent)])
                        
        except Exception as e:
            logger.error(f"Error showing file in explorer: {e}")
    
    # Processing Methods
    def _process_files(self):
        """Process all files in the list."""
        try:
            if not self.current_files:
                messagebox.showwarning("No Files", "Please add audio files to process.")
                return
            
            if not self.whisper_handler:
                messagebox.showerror("No Whisper Handler", "Whisper handler not available.")
                return
            
            if self.state == ProcessingState.PROCESSING:
                messagebox.showinfo("Processing", "Processing is already in progress.")
                return
            
            # Start processing in separate thread
            self.processing_thread = threading.Thread(
                target=self._process_files_thread,
                daemon=True
            )
            self.processing_thread.start()
            
        except Exception as e:
            logger.error(f"Error starting file processing: {e}")
            messagebox.showerror("Processing Error", f"Error starting processing: {e}")
    
    def _process_files_thread(self):
        """Process files in background thread."""
        try:
            self._set_processing_state(ProcessingState.PROCESSING)
            
            total_files = len(self.current_files)
            processed_files = 0
            
            for i, file_path in enumerate(self.current_files):
                try:
                    # Update UI
                    self.frame.after(0, lambda f=Path(file_path).name: 
                                   self.current_file_label.config(text=f"Processing: {f}"))
                    
                    # Process file
                    result = self.audio_processor.process_audio_file(
                        file_path,
                        preprocess=True,
                        progress_callback=lambda p, s: self._update_progress(
                            (i + p/100) / total_files * 100, s
                        )
                    )
                    
                    # Store result
                    self.transcription_results[file_path] = result
                    processed_files += 1
                    
                    # Update progress
                    progress = (i + 1) / total_files * 100
                    self.frame.after(0, lambda p=progress: self._update_progress(p, "Completed"))
                    
                except Exception as e:
                    logger.error(f"Error processing file {file_path}: {e}")
                    # Continue with next file
                    continue
            
            # Processing completed
            self.frame.after(0, self._processing_completed)
            
        except Exception as e:
            logger.error(f"Error in processing thread: {e}")
            self.frame.after(0, lambda: self._processing_error(e))
    
    # State Management Methods
    def _set_processing_state(self, new_state: str):
        """Set processing state and update UI."""
        try:
            self.state = new_state
            
            if new_state == ProcessingState.IDLE:
                self.status_label.config(text="Ready", foreground='green')
                self.process_button.config(state='normal' if self.current_files else 'disabled')
                self.upload_button.config(state='normal')
                self.clear_button.config(state='normal')
                
            elif new_state == ProcessingState.PROCESSING:
                self.status_label.config(text="Processing...", foreground='blue')
                self.process_button.config(state='disabled')
                self.upload_button.config(state='disabled')
                self.clear_button.config(state='disabled')
                
            elif new_state == ProcessingState.COMPLETED:
                self.status_label.config(text="Completed", foreground='green')
                self.process_button.config(state='normal' if self.current_files else 'disabled')
                self.upload_button.config(state='normal')
                self.clear_button.config(state='normal')
                
            elif new_state == ProcessingState.ERROR:
                self.status_label.config(text="Error", foreground='red')
                self.process_button.config(state='normal' if self.current_files else 'disabled')
                self.upload_button.config(state='normal')
                self.clear_button.config(state='normal')
                
        except Exception as e:
            logger.error(f"Error setting processing state: {e}")
    
    def _update_progress(self, progress: float, status: str):
        """Update progress bar and status."""
        try:
            self.progress_bar['value'] = progress
            self.progress_label.config(text=f"{progress:.1f}%")
            if status:
                self.status_label.config(text=status)
        except Exception as e:
            logger.error(f"Error updating progress: {e}")
    
    def _processing_completed(self):
        """Handle processing completion."""
        try:
            self._set_processing_state(ProcessingState.COMPLETED)
            self.current_file_label.config(text="Processing completed")
            self._update_progress(100, "All files processed")
            
            # Update results display
            self._update_results_display()
            
            # Enable export buttons
            self._enable_export_buttons()
            
            # Show completion message
            processed_count = len(self.transcription_results)
            messagebox.showinfo(
                "Processing Complete", 
                f"Successfully processed {processed_count} audio files."
            )
            
        except Exception as e:
            logger.error(f"Error handling processing completion: {e}")
    
    def _processing_error(self, error: Exception):
        """Handle processing error."""
        try:
            self._set_processing_state(ProcessingState.ERROR)
            self.current_file_label.config(text="Processing failed")
            
            messagebox.showerror("Processing Error", f"Error during processing: {error}")
            
        except Exception as e:
            logger.error(f"Error handling processing error: {e}")
    
    # Results Display Methods
    def _update_results_display(self):
        """Update the results display with transcription data."""
        try:
            if not self.transcription_results:
                return
            
            # Combine all transcriptions
            combined_text = ""
            combined_data = {
                "transcriptions": [],
                "summary": {
                    "total_files": len(self.transcription_results),
                    "total_duration": 0,
                    "average_confidence": 0
                }
            }
            
            total_confidence = 0
            
            for file_path, result in self.transcription_results.items():
                file_name = Path(file_path).name
                
                # Add to combined text
                combined_text += f"=== {file_name} ===\n"
                combined_text += result.text + "\n\n"
                
                # Add to JSON data
                combined_data["transcriptions"].append({
                    "file": file_name,
                    "text": result.text,
                    "language": result.language,
                    "confidence": result.confidence,
                    "segments": getattr(result, 'segments', [])
                })
                
                total_confidence += result.confidence
            
            # Calculate average confidence
            if self.transcription_results:
                combined_data["summary"]["average_confidence"] = total_confidence / len(self.transcription_results)
            
            # Update text view
            self.results_text.config(state='normal')
            self.results_text.delete(1.0, 'end')
            self.results_text.insert(1.0, combined_text)
            self.results_text.config(state='normal')  # Keep editable
            
            # Update JSON view
            self.results_json.config(state='normal')
            self.results_json.delete(1.0, 'end')
            self.results_json.insert(1.0, json.dumps(combined_data, indent=2))
            self.results_json.config(state='disabled')
            
            # Update statistics view
            stats_text = self._generate_statistics_text()
            self.results_stats.config(state='normal')
            self.results_stats.delete(1.0, 'end')
            self.results_stats.insert(1.0, stats_text)
            self.results_stats.config(state='disabled')
            
        except Exception as e:
            logger.error(f"Error updating results display: {e}")
    
    def _generate_statistics_text(self) -> str:
        """Generate statistics text for display."""
        try:
            if not self.transcription_results:
                return "No transcription data available"
            
            stats = []
            stats.append("=== TRANSCRIPTION STATISTICS ===\n")
            
            total_files = len(self.transcription_results)
            total_words = 0
            total_confidence = 0
            languages = {}
            
            for file_path, result in self.transcription_results.items():
                file_name = Path(file_path).name
                word_count = len(result.text.split())
                total_words += word_count
                total_confidence += result.confidence
                
                # Count languages
                lang = result.language
                languages[lang] = languages.get(lang, 0) + 1
                
                stats.append(f"File: {file_name}")
                stats.append(f"  Words: {word_count}")
                stats.append(f"  Language: {lang}")
                stats.append(f"  Confidence: {result.confidence:.2f}")
                stats.append("")
            
            # Summary statistics
            avg_confidence = total_confidence / total_files if total_files > 0 else 0
            avg_words = total_words / total_files if total_files > 0 else 0
            
            stats.append("=== SUMMARY ===")
            stats.append(f"Total Files: {total_files}")
            stats.append(f"Total Words: {total_words}")
            stats.append(f"Average Words per File: {avg_words:.1f}")
            stats.append(f"Average Confidence: {avg_confidence:.2f}")
            stats.append(f"Languages Detected: {', '.join(languages.keys())}")
            
            return "\n".join(stats)
            
        except Exception as e:
            logger.error(f"Error generating statistics: {e}")
            return f"Error generating statistics: {e}"
    
    # Export Methods
    def _enable_export_buttons(self):
        """Enable export buttons."""
        try:
            self.export_txt_button.config(state='normal')
            self.export_docx_button.config(state='normal')
            self.export_json_button.config(state='normal')
            self.export_all_button.config(state='normal')
        except Exception as e:
            logger.error(f"Error enabling export buttons: {e}")
    
    def _disable_export_buttons(self):
        """Disable export buttons."""
        try:
            self.export_txt_button.config(state='disabled')
            self.export_docx_button.config(state='disabled')
            self.export_json_button.config(state='disabled')
            self.export_all_button.config(state='disabled')
        except Exception as e:
            logger.error(f"Error disabling export buttons: {e}")
    
    def _export_txt(self):
        """Export transcription as TXT file."""
        try:
            if not self.transcription_results:
                messagebox.showwarning("No Data", "No transcription data to export.")
                return
            
            file_path = filedialog.asksaveasfilename(
                title="Export as TXT",
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )
            
            if file_path:
                # Get text from results display
                text_content = self.results_text.get(1.0, 'end-1c')
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(text_content)
                
                messagebox.showinfo("Export Complete", f"Transcription exported to:\n{file_path}")
                
        except Exception as e:
            logger.error(f"Error exporting TXT: {e}")
            messagebox.showerror("Export Error", f"Error exporting TXT: {e}")
    
    def _export_docx(self):
        """Export transcription as DOCX file."""
        try:
            if not self.transcription_results:
                messagebox.showwarning("No Data", "No transcription data to export.")
                return
            
            file_path = filedialog.asksaveasfilename(
                title="Export as DOCX",
                defaultextension=".docx",
                filetypes=[("Word documents", "*.docx"), ("All files", "*.*")]
            )
            
            if file_path:
                # This would require python-docx library
                # For now, show a placeholder message
                messagebox.showinfo(
                    "Export DOCX", 
                    "DOCX export functionality requires python-docx library.\n"
                    "Please use TXT export for now."
                )
                
        except Exception as e:
            logger.error(f"Error exporting DOCX: {e}")
            messagebox.showerror("Export Error", f"Error exporting DOCX: {e}")
    
    def _export_json(self):
        """Export transcription as JSON file."""
        try:
            if not self.transcription_results:
                messagebox.showwarning("No Data", "No transcription data to export.")
                return
            
            file_path = filedialog.asksaveasfilename(
                title="Export as JSON",
                defaultextension=".json",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
            )
            
            if file_path:
                # Get JSON from results display
                json_content = self.results_json.get(1.0, 'end-1c')
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(json_content)
                
                messagebox.showinfo("Export Complete", f"Transcription data exported to:\n{file_path}")
                
        except Exception as e:
            logger.error(f"Error exporting JSON: {e}")
            messagebox.showerror("Export Error", f"Error exporting JSON: {e}")
    
    def _export_all(self):
        """Export transcription in all formats."""
        try:
            if not self.transcription_results:
                messagebox.showwarning("No Data", "No transcription data to export.")
                return
            
            directory = filedialog.askdirectory(title="Select Export Directory")
            if not directory:
                return
            
            base_name = f"transcription_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            # Export TXT
            txt_path = Path(directory) / f"{base_name}.txt"
            text_content = self.results_text.get(1.0, 'end-1c')
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(text_content)
            
            # Export JSON
            json_path = Path(directory) / f"{base_name}.json"
            json_content = self.results_json.get(1.0, 'end-1c')
            with open(json_path, 'w', encoding='utf-8') as f:
                f.write(json_content)
            
            # Export Statistics
            stats_path = Path(directory) / f"{base_name}_stats.txt"
            stats_content = self.results_stats.get(1.0, 'end-1c')
            with open(stats_path, 'w', encoding='utf-8') as f:
                f.write(stats_content)
            
            messagebox.showinfo(
                "Export Complete", 
                f"All files exported to:\n{directory}\n\n"
                f"Files created:\n• {base_name}.txt\n• {base_name}.json\n• {base_name}_stats.txt"
            )
            
        except Exception as e:
            logger.error(f"Error exporting all formats: {e}")
            messagebox.showerror("Export Error", f"Error exporting all formats: {e}")
    
    # Playback Control Methods
    def _play_audio(self):
        """Play selected audio file."""
        try:
            selected_indices = self.file_listbox.curselection()
            if not selected_indices:
                messagebox.showwarning("No Selection", "Please select an audio file to play.")
                return
            
            # For now, show placeholder message
            messagebox.showinfo(
                "Audio Playback", 
                "Audio playback functionality will be implemented with pygame or similar library."
            )
            
        except Exception as e:
            logger.error(f"Error playing audio: {e}")
            messagebox.showerror("Playback Error", f"Error playing audio: {e}")
    
    def _pause_audio(self):
        """Pause audio playback."""
        try:
            # Placeholder for pause functionality
            pass
        except Exception as e:
            logger.error(f"Error pausing audio: {e}")
    
    def _stop_audio(self):
        """Stop audio playback."""
        try:
            # Placeholder for stop functionality
            pass
        except Exception as e:
            logger.error(f"Error stopping audio: {e}")
    
    def _on_volume_changed(self, value):
        """Handle volume change."""
        try:
            # Placeholder for volume control
            pass
        except Exception as e:
            logger.error(f"Error changing volume: {e}")
    
    def _on_position_changed(self, value):
        """Handle position change."""
        try:
            # Placeholder for position control
            pass
        except Exception as e:
            logger.error(f"Error changing position: {e}")
    
    # Recording Callback Methods
    def _on_recording_data(self, data):
        """Handle recording data from AudioRecorder."""
        try:
            if isinstance(data, str):
                # File path from completed recording
                logger.info(f"Recording saved: {data}")
                
                # Add to file list for processing
                file_path = Path(data)
                if file_path.exists():
                    self._add_files([file_path])
                    
            elif hasattr(data, 'text'):
                # Real-time transcription result
                logger.info(f"Real-time transcription: {data.text[:50]}...")
                
                # Update results display with real-time data
                self._update_realtime_transcription(data)
                
        except Exception as e:
            logger.error(f"Error handling recording data: {e}")
    
    def _on_recording_error(self, error):
        """Handle recording errors."""
        try:
            logger.error(f"Recording error: {error}")
            messagebox.showerror("Recording Error", f"Recording error: {error}")
        except Exception as e:
            logger.error(f"Error handling recording error: {e}")
    
    def _on_recording_status_changed(self, old_status, new_status):
        """Handle recording status changes."""
        try:
            logger.info(f"Recording status changed: {old_status} -> {new_status}")
        except Exception as e:
            logger.error(f"Error handling recording status change: {e}")
    
    def _update_realtime_transcription(self, result):
        """Update results display with real-time transcription."""
        try:
            # Enable text widget for updates
            self.results_text.config(state='normal')
            
            # Get current content
            current_text = self.results_text.get(1.0, 'end-1c')
            
            # Check if this is the first real-time transcription
            if "Welcome to Audio Processing!" in current_text:
                # Clear placeholder text
                self.results_text.delete(1.0, 'end')
                current_text = ""
            
            # Add new transcription with timestamp
            timestamp = datetime.now().strftime("%H:%M:%S")
            new_text = f"[{timestamp}] {result.text}\n"
            
            # Append to existing text
            self.results_text.insert('end', new_text)
            
            # Scroll to bottom
            self.results_text.see('end')
            
            # Keep editable
            self.results_text.config(state='normal')
            
        except Exception as e:
            logger.error(f"Error updating real-time transcription: {e}")
    
    # Utility Methods
    def set_callbacks(self, 
                     progress_callback: Optional[Callable] = None,
                     completion_callback: Optional[Callable] = None,
                     error_callback: Optional[Callable] = None):
        """Set callback functions for tab events.
        
        Args:
            progress_callback: Called during processing with progress updates
            completion_callback: Called when processing completes
            error_callback: Called when errors occur
        """
        self.progress_callback = progress_callback
        self.completion_callback = completion_callback
        self.error_callback = error_callback
    
    def get_transcription_results(self) -> Dict[str, Any]:
        """Get current transcription results.
        
        Returns:
            Dictionary of transcription results
        """
        return self.transcription_results.copy()
    
    def clear_results(self):
        """Clear all transcription results."""
        try:
            self.transcription_results.clear()
            self._show_placeholder_text()
            self._disable_export_buttons()
            logger.info("Transcription results cleared")
        except Exception as e:
            logger.error(f"Error clearing results: {e}")
    
    def cleanup(self):
        """Clean up resources and stop any running processes."""
        try:
            # Stop any running processing
            if self.processing_thread and self.processing_thread.is_alive():
                # Note: In a real implementation, you'd want to properly signal
                # the thread to stop and wait for it to finish
                logger.info("Processing thread still running during cleanup")
            
            # Cleanup audio recorder
            if self.audio_recorder:
                self.audio_recorder.cleanup()
            
            logger.info("AudioTab cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during AudioTab cleanup: {e}")
    
    def __del__(self):
        """Destructor."""
        try:
            self.cleanup()
        except Exception:
            pass
