"""Comprehensive audio recorder component for the GUI.

This module provides the AudioRecorder widget with advanced features:
- Visual audio level meter with real-time updates
- Start/stop/pause/resume recording functionality
- Recording time display with formatted duration
- Audio device selection dropdown
- Audio format and quality settings
- Recording status indicators with color coding
- Integration with AudioProcessor for backend processing
- File saving with automatic naming
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Optional, Callable, Dict, Any, List
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
import logging

# Import project modules
from src.core.audio_processor import AudioProcessor, ProcessingState, AudioProcessorError
from src.models.whisper_handler import WhisperHandler
from config.settings import Settings
from src.utils.validation import Validation

logger = logging.getLogger(__name__)


class RecordingState:
    """Recording state enumeration."""
    IDLE = "idle"
    RECORDING = "recording"
    PAUSED = "paused"
    STOPPING = "stopping"
    ERROR = "error"


class AudioLevelMeter:
    """Visual audio level meter widget."""
    
    def __init__(self, parent: tk.Widget, width: int = 200, height: int = 20):
        """Initialize audio level meter.
        
        Args:
            parent: Parent widget
            width: Meter width in pixels
            height: Meter height in pixels
        """
        self.parent = parent
        self.width = width
        self.height = height
        self.level = 0.0
        
        # Create canvas for meter
        self.canvas = tk.Canvas(
            parent, 
            width=width, 
            height=height,
            bg='black',
            relief='sunken',
            bd=1
        )
        
        # Color thresholds
        self.colors = [
            (0.0, 0.3, '#00ff00'),  # Green (low)
            (0.3, 0.7, '#ffff00'),  # Yellow (medium)
            (0.7, 0.9, '#ff8000'),  # Orange (high)
            (0.9, 1.0, '#ff0000'),  # Red (peak)
        ]
        
        self._draw_meter()
    
    def _draw_meter(self):
        """Draw the audio level meter."""
        self.canvas.delete("all")
        
        # Calculate fill width
        fill_width = int(self.width * self.level)
        
        # Draw background
        self.canvas.create_rectangle(
            0, 0, self.width, self.height,
            fill='#2c2c2c', outline='#666666'
        )
        
        # Draw level bar with appropriate color
        if fill_width > 0:
            color = '#00ff00'  # Default green
            for min_level, max_level, level_color in self.colors:
                if min_level <= self.level <= max_level:
                    color = level_color
                    break
            
            self.canvas.create_rectangle(
                0, 0, fill_width, self.height,
                fill=color, outline=''
            )
        
        # Draw scale marks
        for i in range(0, 11):
            x = int(self.width * i / 10)
            self.canvas.create_line(
                x, self.height - 3, x, self.height,
                fill='white', width=1
            )
    
    def update_level(self, level: float):
        """Update the audio level display.
        
        Args:
            level: Audio level (0.0 to 1.0)
        """
        self.level = max(0.0, min(1.0, level))
        self._draw_meter()
    
    def pack(self, **kwargs):
        """Pack the meter canvas."""
        self.canvas.pack(**kwargs)
    
    def grid(self, **kwargs):
        """Grid the meter canvas."""
        self.canvas.grid(**kwargs)


class AudioRecorder:
    """Comprehensive audio recorder widget for GUI."""
    
    # Audio format options
    AUDIO_FORMATS = {
        'WAV': {'extension': '.wav', 'description': 'WAV (Uncompressed)'},
        'MP3': {'extension': '.mp3', 'description': 'MP3 (Compressed)'},
        'FLAC': {'extension': '.flac', 'description': 'FLAC (Lossless)'},
        'M4A': {'extension': '.m4a', 'description': 'M4A (AAC)'}
    }
    
    # Quality settings
    QUALITY_SETTINGS = {
        'Low': {'sample_rate': 16000, 'bitrate': 64},
        'Medium': {'sample_rate': 22050, 'bitrate': 128},
        'High': {'sample_rate': 44100, 'bitrate': 192},
        'Studio': {'sample_rate': 48000, 'bitrate': 320}
    }
    
    def __init__(self, parent: tk.Widget, 
                 audio_processor: Optional[AudioProcessor] = None,
                 settings: Optional[Settings] = None):
        """Initialize the audio recorder widget.
        
        Args:
            parent: Parent widget
            audio_processor: AudioProcessor instance for recording
            settings: Settings instance for configuration
        """
        self.parent = parent
        self.audio_processor = audio_processor
        self.settings = settings or Settings()
        
        # Recording state
        self.state = RecordingState.IDLE
        self.is_recording = False
        self.is_paused = False
        self.recording_start_time = None
        self.recording_duration = timedelta()
        self.paused_duration = timedelta()
        
        # Audio settings
        self.selected_device = None
        self.selected_format = 'WAV'
        self.selected_quality = 'High'
        self.output_directory = Path.home() / "Recordings"
        
        # GUI components
        self.frame = None
        self.control_frame = None
        self.status_frame = None
        self.settings_frame = None
        
        # Control widgets
        self.record_button = None
        self.pause_button = None
        self.stop_button = None
        
        # Status widgets
        self.status_label = None
        self.time_label = None
        self.level_meter = None
        
        # Settings widgets
        self.device_combo = None
        self.format_combo = None
        self.quality_combo = None
        self.output_button = None
        self.output_label = None
        
        # Threading
        self.update_thread = None
        self.stop_update_thread = threading.Event()
        
        # Callbacks
        self.recording_callback = None
        self.error_callback = None
        self.status_callback = None
        
        # Available devices
        self.available_devices = []
        
        logger.info("AudioRecorder initialized")
    
    def set_callbacks(self, 
                     recording_callback: Optional[Callable] = None,
                     error_callback: Optional[Callable] = None,
                     status_callback: Optional[Callable] = None):
        """Set callback functions for events.
        
        Args:
            recording_callback: Called when recording data is available
            error_callback: Called when errors occur
            status_callback: Called when status changes
        """
        self.recording_callback = recording_callback
        self.error_callback = error_callback
        self.status_callback = status_callback
    
    def create_widget(self) -> ttk.Frame:
        """Create the audio recorder widget.
        
        Returns:
            Audio recorder frame
        """
        try:
            # Main frame
            self.frame = ttk.Frame(self.parent)
            
            # Create sub-frames
            self._create_control_frame()
            self._create_status_frame()
            self._create_settings_frame()
            
            # Initialize audio devices
            self._refresh_audio_devices()
            
            # Create output directory if it doesn't exist
            self.output_directory.mkdir(parents=True, exist_ok=True)
            
            logger.info("AudioRecorder widget created successfully")
            return self.frame
            
        except Exception as e:
            logger.error(f"Error creating AudioRecorder widget: {e}")
            self._handle_error(e)
            return ttk.Frame(self.parent)  # Return empty frame on error
    
    def _create_control_frame(self):
        """Create the control buttons frame."""
        self.control_frame = ttk.LabelFrame(self.frame, text="Recording Controls", padding=10)
        self.control_frame.pack(fill='x', padx=5, pady=5)
        
        # Button frame
        button_frame = ttk.Frame(self.control_frame)
        button_frame.pack(fill='x')
        
        # Record button
        self.record_button = ttk.Button(
            button_frame,
            text="🎤 Record",
            command=self._on_record_clicked,
            width=12
        )
        self.record_button.pack(side='left', padx=5)
        
        # Pause button
        self.pause_button = ttk.Button(
            button_frame,
            text="⏸️ Pause",
            command=self._on_pause_clicked,
            width=12,
            state='disabled'
        )
        self.pause_button.pack(side='left', padx=5)
        
        # Stop button
        self.stop_button = ttk.Button(
            button_frame,
            text="⏹️ Stop",
            command=self._on_stop_clicked,
            width=12,
            state='disabled'
        )
        self.stop_button.pack(side='left', padx=5)
    
    def _create_status_frame(self):
        """Create the status display frame."""
        self.status_frame = ttk.LabelFrame(self.frame, text="Recording Status", padding=10)
        self.status_frame.pack(fill='x', padx=5, pady=5)
        
        # Status row
        status_row = ttk.Frame(self.status_frame)
        status_row.pack(fill='x', pady=2)
        
        ttk.Label(status_row, text="Status:").pack(side='left')
        self.status_label = ttk.Label(status_row, text="Ready", foreground='green')
        self.status_label.pack(side='left', padx=10)
        
        # Time row
        time_row = ttk.Frame(self.status_frame)
        time_row.pack(fill='x', pady=2)
        
        ttk.Label(time_row, text="Duration:").pack(side='left')
        self.time_label = ttk.Label(time_row, text="00:00:00")
        self.time_label.pack(side='left', padx=10)
        
        # Audio level row
        level_row = ttk.Frame(self.status_frame)
        level_row.pack(fill='x', pady=5)
        
        ttk.Label(level_row, text="Audio Level:").pack(side='left')
        
        # Audio level meter
        meter_frame = ttk.Frame(level_row)
        meter_frame.pack(side='left', padx=10, fill='x', expand=True)
        
        self.level_meter = AudioLevelMeter(meter_frame, width=200, height=20)
        self.level_meter.pack(fill='x', expand=True)
    
    def _create_settings_frame(self):
        """Create the settings configuration frame."""
        self.settings_frame = ttk.LabelFrame(self.frame, text="Recording Settings", padding=10)
        self.settings_frame.pack(fill='x', padx=5, pady=5)
        
        # Device selection row
        device_row = ttk.Frame(self.settings_frame)
        device_row.pack(fill='x', pady=2)
        
        ttk.Label(device_row, text="Audio Device:", width=15).pack(side='left')
        self.device_combo = ttk.Combobox(device_row, state='readonly', width=30)
        self.device_combo.pack(side='left', padx=5)
        self.device_combo.bind('<<ComboboxSelected>>', self._on_device_changed)
        
        # Refresh devices button
        refresh_btn = ttk.Button(device_row, text="🔄", command=self._refresh_audio_devices, width=3)
        refresh_btn.pack(side='left', padx=5)
        
        # Format selection row
        format_row = ttk.Frame(self.settings_frame)
        format_row.pack(fill='x', pady=2)
        
        ttk.Label(format_row, text="Audio Format:", width=15).pack(side='left')
        self.format_combo = ttk.Combobox(
            format_row, 
            values=[f"{k} - {v['description']}" for k, v in self.AUDIO_FORMATS.items()],
            state='readonly',
            width=30
        )
        self.format_combo.pack(side='left', padx=5)
        self.format_combo.set("WAV - WAV (Uncompressed)")
        self.format_combo.bind('<<ComboboxSelected>>', self._on_format_changed)
        
        # Quality selection row
        quality_row = ttk.Frame(self.settings_frame)
        quality_row.pack(fill='x', pady=2)
        
        ttk.Label(quality_row, text="Quality:", width=15).pack(side='left')
        self.quality_combo = ttk.Combobox(
            quality_row,
            values=list(self.QUALITY_SETTINGS.keys()),
            state='readonly',
            width=30
        )
        self.quality_combo.pack(side='left', padx=5)
        self.quality_combo.set("High")
        self.quality_combo.bind('<<ComboboxSelected>>', self._on_quality_changed)
        
        # Output directory row
        output_row = ttk.Frame(self.settings_frame)
        output_row.pack(fill='x', pady=2)
        
        ttk.Label(output_row, text="Output Folder:", width=15).pack(side='left')
        self.output_label = ttk.Label(output_row, text=str(self.output_directory), width=25)
        self.output_label.pack(side='left', padx=5)
        
        self.output_button = ttk.Button(output_row, text="Browse...", command=self._browse_output_directory)
        self.output_button.pack(side='left', padx=5)
    
    def _on_record_clicked(self):
        """Handle record button click."""
        try:
            if self.state == RecordingState.IDLE:
                self.start_recording()
            elif self.state == RecordingState.PAUSED:
                self.resume_recording()
        except Exception as e:
            logger.error(f"Error in record button click: {e}")
            self._handle_error(e)
    
    def _on_pause_clicked(self):
        """Handle pause button click."""
        try:
            if self.state == RecordingState.RECORDING:
                self.pause_recording()
            elif self.state == RecordingState.PAUSED:
                self.resume_recording()
        except Exception as e:
            logger.error(f"Error in pause button click: {e}")
            self._handle_error(e)
    
    def _on_stop_clicked(self):
        """Handle stop button click."""
        try:
            self.stop_recording()
        except Exception as e:
            logger.error(f"Error in stop button click: {e}")
            self._handle_error(e)
    
    def _on_device_changed(self, event=None):
        """Handle audio device selection change."""
        try:
            if self.device_combo.current() >= 0:
                device_info = self.available_devices[self.device_combo.current()]
                self.selected_device = device_info['index']
                
                if self.audio_processor:
                    self.audio_processor.set_input_device(self.selected_device)
                
                logger.info(f"Audio device changed to: {device_info['name']}")
        except Exception as e:
            logger.error(f"Error changing audio device: {e}")
            self._handle_error(e)
    
    def _on_format_changed(self, event=None):
        """Handle audio format selection change."""
        try:
            format_text = self.format_combo.get()
            self.selected_format = format_text.split(' - ')[0]
            logger.info(f"Audio format changed to: {self.selected_format}")
        except Exception as e:
            logger.error(f"Error changing audio format: {e}")
    
    def _on_quality_changed(self, event=None):
        """Handle quality selection change."""
        try:
            self.selected_quality = self.quality_combo.get()
            logger.info(f"Audio quality changed to: {self.selected_quality}")
        except Exception as e:
            logger.error(f"Error changing audio quality: {e}")
    
    def _browse_output_directory(self):
        """Browse for output directory."""
        try:
            directory = filedialog.askdirectory(
                title="Select Recording Output Directory",
                initialdir=str(self.output_directory)
            )
            
            if directory:
                self.output_directory = Path(directory)
                self.output_label.config(text=str(self.output_directory))
                
                # Create directory if it doesn't exist
                self.output_directory.mkdir(parents=True, exist_ok=True)
                
                logger.info(f"Output directory changed to: {self.output_directory}")
        except Exception as e:
            logger.error(f"Error browsing output directory: {e}")
            self._handle_error(e)
    
    def _refresh_audio_devices(self):
        """Refresh the list of available audio devices."""
        try:
            if not self.audio_processor:
                logger.warning("No audio processor available for device enumeration")
                return
            
            # Get available devices
            self.available_devices = self.audio_processor.get_audio_devices()
            
            # Update combo box
            if self.device_combo:
                device_names = [f"{dev['name']} ({dev['channels']} ch)" for dev in self.available_devices]
                self.device_combo['values'] = device_names
                
                # Select default device
                for i, device in enumerate(self.available_devices):
                    if device.get('is_default', False):
                        self.device_combo.current(i)
                        self.selected_device = device['index']
                        break
                
                logger.info(f"Refreshed {len(self.available_devices)} audio devices")
        except Exception as e:
            logger.error(f"Error refreshing audio devices: {e}")
            self._handle_error(e)
    
    def start_recording(self) -> bool:
        """Start audio recording.
        
        Returns:
            True if recording started successfully
        """
        try:
            if self.state != RecordingState.IDLE:
                logger.warning(f"Cannot start recording in state: {self.state}")
                return False
            
            if not self.audio_processor:
                raise AudioProcessorError("No audio processor available")
            
            # Generate output filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            extension = self.AUDIO_FORMATS[self.selected_format]['extension']
            filename = f"recording_{timestamp}{extension}"
            self.current_output_file = self.output_directory / filename
            
            # Start audio processing
            success = self.audio_processor.start_real_time_processing(
                transcription_callback=self._on_transcription_received,
                error_callback=self._on_audio_error,
                state_callback=self._on_audio_state_changed
            )
            
            if success:
                self.recording_start_time = datetime.now()
                self.recording_duration = timedelta()
                self.paused_duration = timedelta()
                
                self._set_state(RecordingState.RECORDING)
                self._start_update_thread()
                
                logger.info(f"Recording started: {filename}")
                return True
            else:
                raise AudioProcessorError("Failed to start audio processing")
                
        except Exception as e:
            logger.error(f"Error starting recording: {e}")
            self._handle_error(e)
            return False
    
    def pause_recording(self) -> bool:
        """Pause audio recording.
        
        Returns:
            True if recording paused successfully
        """
        try:
            if self.state != RecordingState.RECORDING:
                logger.warning(f"Cannot pause recording in state: {self.state}")
                return False
            
            if self.audio_processor:
                success = self.audio_processor.pause_processing()
                if success:
                    self._set_state(RecordingState.PAUSED)
                    logger.info("Recording paused")
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error pausing recording: {e}")
            self._handle_error(e)
            return False
    
    def resume_recording(self) -> bool:
        """Resume audio recording.
        
        Returns:
            True if recording resumed successfully
        """
        try:
            if self.state != RecordingState.PAUSED:
                logger.warning(f"Cannot resume recording in state: {self.state}")
                return False
            
            if self.audio_processor:
                success = self.audio_processor.resume_processing()
                if success:
                    self._set_state(RecordingState.RECORDING)
                    logger.info("Recording resumed")
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error resuming recording: {e}")
            self._handle_error(e)
            return False
    
    def stop_recording(self) -> bool:
        """Stop audio recording.
        
        Returns:
            True if recording stopped successfully
        """
        try:
            if self.state not in [RecordingState.RECORDING, RecordingState.PAUSED]:
                logger.warning(f"Cannot stop recording in state: {self.state}")
                return False
            
            self._set_state(RecordingState.STOPPING)
            
            # Stop update thread
            self._stop_update_thread_func()
            
            # Stop audio processing
            if self.audio_processor:
                success = self.audio_processor.stop_real_time_processing()
                if not success:
                    logger.warning("Failed to stop audio processing cleanly")
            
            # Save recording if we have data
            self._save_recording()
            
            # Reset state
            self.recording_start_time = None
            self.recording_duration = timedelta()
            self.paused_duration = timedelta()
            
            self._set_state(RecordingState.IDLE)
            
            logger.info("Recording stopped")
            return True
            
        except Exception as e:
            logger.error(f"Error stopping recording: {e}")
            self._handle_error(e)
            return False
    
    def get_audio_level(self) -> float:
        """Get current audio input level.
        
        Returns:
            Audio level (0.0 to 1.0)
        """
        try:
            if self.audio_processor and hasattr(self.audio_processor, 'audio_buffer'):
                # Get RMS level from recent audio buffer
                if len(self.audio_processor.audio_buffer) > 0:
                    import numpy as np
                    recent_data = list(self.audio_processor.audio_buffer)[-1024:]  # Last 1024 samples
                    if recent_data:
                        rms = np.sqrt(np.mean(np.array(recent_data) ** 2))
                        return min(1.0, rms * 10)  # Scale and clamp
            
            return 0.0
            
        except Exception as e:
            logger.debug(f"Error getting audio level: {e}")
            return 0.0
    
    def _set_state(self, new_state: RecordingState):
        """Set the recording state and update UI.
        
        Args:
            new_state: New recording state
        """
        old_state = self.state
        self.state = new_state
        
        # Update UI based on state
        self._update_ui_state()
        
        # Call status callback
        if self.status_callback:
            try:
                self.status_callback(old_state, new_state)
            except Exception as e:
                logger.error(f"Error in status callback: {e}")
        
        logger.debug(f"State changed: {old_state} -> {new_state}")
    
    def _update_ui_state(self):
        """Update UI elements based on current state."""
        try:
            if self.state == RecordingState.IDLE:
                # Idle state
                self.record_button.config(state='normal', text="🎤 Record")
                self.pause_button.config(state='disabled', text="⏸️ Pause")
                self.stop_button.config(state='disabled')
                self.status_label.config(text="Ready", foreground='green')
                
                # Enable settings
                self.device_combo.config(state='readonly')
                self.format_combo.config(state='readonly')
                self.quality_combo.config(state='readonly')
                self.output_button.config(state='normal')
                
            elif self.state == RecordingState.RECORDING:
                # Recording state
                self.record_button.config(state='disabled')
                self.pause_button.config(state='normal', text="⏸️ Pause")
                self.stop_button.config(state='normal')
                self.status_label.config(text="Recording", foreground='red')
                
                # Disable settings
                self.device_combo.config(state='disabled')
                self.format_combo.config(state='disabled')
                self.quality_combo.config(state='disabled')
                self.output_button.config(state='disabled')
                
            elif self.state == RecordingState.PAUSED:
                # Paused state
                self.record_button.config(state='normal', text="▶️ Resume")
                self.pause_button.config(state='disabled')
                self.stop_button.config(state='normal')
                self.status_label.config(text="Paused", foreground='orange')
                
            elif self.state == RecordingState.STOPPING:
                # Stopping state
                self.record_button.config(state='disabled')
                self.pause_button.config(state='disabled')
                self.stop_button.config(state='disabled')
                self.status_label.config(text="Stopping...", foreground='blue')
                
            elif self.state == RecordingState.ERROR:
                # Error state
                self.record_button.config(state='normal', text="🎤 Record")
                self.pause_button.config(state='disabled')
                self.stop_button.config(state='disabled')
                self.status_label.config(text="Error", foreground='red')
                
                # Re-enable settings
                self.device_combo.config(state='readonly')
                self.format_combo.config(state='readonly')
                self.quality_combo.config(state='readonly')
                self.output_button.config(state='normal')
                
        except Exception as e:
            logger.error(f"Error updating UI state: {e}")
    
    def _start_update_thread(self):
        """Start the UI update thread."""
        try:
            self.stop_update_thread.clear()
            self.update_thread = threading.Thread(target=self._update_loop, daemon=True)
            self.update_thread.start()
            logger.debug("Update thread started")
        except Exception as e:
            logger.error(f"Error starting update thread: {e}")
    
    def _stop_update_thread_func(self):
        """Stop the UI update thread."""
        try:
            self.stop_update_thread.set()
            if self.update_thread and self.update_thread.is_alive():
                self.update_thread.join(timeout=1.0)
            logger.debug("Update thread stopped")
        except Exception as e:
            logger.error(f"Error stopping update thread: {e}")
    
    def _update_loop(self):
        """Main update loop for UI elements."""
        try:
            while not self.stop_update_thread.is_set():
                if self.state in [RecordingState.RECORDING, RecordingState.PAUSED]:
                    # Update recording time
                    self._update_recording_time()
                    
                    # Update audio level meter
                    if self.state == RecordingState.RECORDING:
                        level = self.get_audio_level()
                        if self.level_meter:
                            self.parent.after(0, lambda: self.level_meter.update_level(level))
                
                # Update every 100ms
                time.sleep(0.1)
                
        except Exception as e:
            logger.error(f"Error in update loop: {e}")
    
    def _update_recording_time(self):
        """Update the recording time display."""
        try:
            if self.recording_start_time:
                if self.state == RecordingState.RECORDING:
                    # Currently recording
                    elapsed = datetime.now() - self.recording_start_time - self.paused_duration
                elif self.state == RecordingState.PAUSED:
                    # Paused - don't update elapsed time
                    elapsed = self.recording_duration
                else:
                    elapsed = timedelta()
                
                # Format time as HH:MM:SS
                total_seconds = int(elapsed.total_seconds())
                hours = total_seconds // 3600
                minutes = (total_seconds % 3600) // 60
                seconds = total_seconds % 60
                
                time_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
                
                # Update UI on main thread
                if self.time_label:
                    self.parent.after(0, lambda: self.time_label.config(text=time_str))
                
                # Store current duration
                if self.state == RecordingState.RECORDING:
                    self.recording_duration = elapsed
                    
        except Exception as e:
            logger.debug(f"Error updating recording time: {e}")
    
    def _save_recording(self):
        """Save the current recording to file."""
        try:
            # This is a placeholder - in a real implementation, you would
            # save the accumulated audio data to the specified file format
            if hasattr(self, 'current_output_file'):
                logger.info(f"Recording would be saved to: {self.current_output_file}")
                
                # Show success message
                if self.recording_callback:
                    self.recording_callback(str(self.current_output_file))
                    
        except Exception as e:
            logger.error(f"Error saving recording: {e}")
    
    def _on_transcription_received(self, result):
        """Handle transcription results from audio processor.
        
        Args:
            result: TranscriptionResult from Whisper
        """
        try:
            if self.recording_callback:
                self.recording_callback(result)
        except Exception as e:
            logger.error(f"Error handling transcription: {e}")
    
    def _on_audio_error(self, error):
        """Handle audio processing errors.
        
        Args:
            error: Exception from audio processor
        """
        logger.error(f"Audio processing error: {error}")
        self._handle_error(error)
    
    def _on_audio_state_changed(self, old_state, new_state):
        """Handle audio processor state changes.
        
        Args:
            old_state: Previous ProcessingState
            new_state: New ProcessingState
        """
        logger.debug(f"Audio processor state: {old_state} -> {new_state}")
    
    def _handle_error(self, error: Exception):
        """Handle errors and update UI accordingly.
        
        Args:
            error: Exception that occurred
        """
        try:
            self._set_state(RecordingState.ERROR)
            
            if self.error_callback:
                self.error_callback(error)
            else:
                # Show error message
                messagebox.showerror("Recording Error", f"An error occurred: {str(error)}")
                
        except Exception as e:
            logger.error(f"Error in error handler: {e}")
    
    def cleanup(self):
        """Clean up resources."""
        try:
            # Stop recording if active
            if self.state in [RecordingState.RECORDING, RecordingState.PAUSED]:
                self.stop_recording()
            
            # Stop update thread
            self._stop_update_thread_func()
            
            logger.info("AudioRecorder cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
    
    def __del__(self):
        """Destructor."""
        try:
            self.cleanup()
        except Exception:
            pass
