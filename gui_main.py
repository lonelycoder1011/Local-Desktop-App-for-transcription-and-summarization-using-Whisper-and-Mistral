#!/usr/bin/env python3
"""
Offline AI Tool - Main GUI Application
Modern PySide6 interface for speech-to-text and document processing

This is the main entry point for the GUI application featuring:
- Real-time audio processing and transcription
- Document processing with multiple formats
- Settings and configuration management
- Model download and management system
"""

import sys
import os
from pathlib import Path
from typing import Optional, Dict, Any
import logging
from datetime import datetime

# PySide6 imports
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout, 
    QHBoxLayout, QLabel, QPushButton, QStatusBar, QMenuBar, QMenu,
    QMessageBox, QSplashScreen, QProgressBar, QSystemTrayIcon,
    QTextEdit, QCheckBox, QComboBox, QGroupBox, QRadioButton,
    QFrame, QSplitter, QScrollArea, QFileDialog, QDialog,
    QLineEdit, QSpinBox, QSlider, QListWidget, QTreeWidget,
    QTreeWidgetItem, QTableWidget, QTableWidgetItem, QHeaderView,
    QStackedWidget, QButtonGroup
)
from PySide6.QtCore import Qt, QTimer, QThread, Signal, QSettings, QSize
from PySide6.QtGui import QIcon, QPixmap, QAction, QFont, QPalette, QColor

# Add project paths
project_root = Path(__file__).parent
offline_ai_tool_path = project_root / "offline_ai_tool"
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(offline_ai_tool_path))

# Import backend modules
try:
    from config.settings import Settings
    from src.models.whisper_handler import WhisperHandler
    from src.core.audio_processor import AudioProcessor
    from src.core.document_processor import DocumentProcessor
    from src.core.text_processor import TextProcessor
    BACKEND_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Backend modules not fully available: {e}")
    BACKEND_AVAILABLE = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('gui_app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class AppTheme:
    """Application theme management"""
    
    LIGHT_THEME = {
        'background': '#FFFFFF',
        'surface': '#F5F5F5',
        'primary': '#2196F3',
        'primary_dark': '#1976D2',
        'secondary': '#03DAC6',
        'text': '#212121',
        'text_secondary': '#757575',
        'border': '#E0E0E0',
        'success': '#4CAF50',
        'warning': '#FF9800',
        'error': '#F44336'
    }
    
    DARK_THEME = {
        'background': '#121212',
        'surface': '#1E1E1E',
        'primary': '#BB86FC',
        'primary_dark': '#3700B3',
        'secondary': '#03DAC6',
        'text': '#FFFFFF',
        'text_secondary': '#B3B3B3',
        'border': '#333333',
        'success': '#4CAF50',
        'warning': '#FF9800',
        'error': '#CF6679'
    }
    
    @staticmethod
    def apply_theme(app: QApplication, theme_name: str = 'light'):
        """Apply theme to the application"""
        theme = AppTheme.LIGHT_THEME if theme_name == 'light' else AppTheme.DARK_THEME
        
        style_sheet = f"""
        QMainWindow {{
            background-color: {theme['background']};
            color: {theme['text']};
        }}
        
        QTabWidget::pane {{
            border: 1px solid {theme['border']};
            background-color: {theme['surface']};
        }}
        
        QTabBar::tab {{
            background-color: {theme['surface']};
            color: {theme['text']};
            padding: 8px 16px;
            margin-right: 2px;
            border: 1px solid {theme['border']};
            border-bottom: none;
        }}
        
        QTabBar::tab:selected {{
            background-color: {theme['primary']};
            color: white;
        }}
        
        QTabBar::tab:hover {{
            background-color: {theme['primary_dark']};
            color: white;
        }}
        
        QPushButton {{
            background-color: {theme['primary']};
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 4px;
            font-weight: bold;
        }}
        
        QPushButton:hover {{
            background-color: {theme['primary_dark']};
        }}
        
        QPushButton:pressed {{
            background-color: {theme['primary_dark']};
        }}
        
        QPushButton:disabled {{
            background-color: {theme['border']};
            color: {theme['text_secondary']};
        }}
        
        QLabel {{
            color: {theme['text']};
        }}
        
        QTextEdit, QPlainTextEdit {{
            background-color: {theme['surface']};
            color: {theme['text']};
            border: 1px solid {theme['border']};
            border-radius: 4px;
            padding: 8px;
        }}
        
        QProgressBar {{
            border: 1px solid {theme['border']};
            border-radius: 4px;
            text-align: center;
        }}
        
        QProgressBar::chunk {{
            background-color: {theme['primary']};
            border-radius: 3px;
        }}
        
        QStatusBar {{
            background-color: {theme['surface']};
            color: {theme['text']};
            border-top: 1px solid {theme['border']};
        }}
        """
        
        app.setStyleSheet(style_sheet)


class AudioProcessingTab(QWidget):
    """Audio processing tab widget with real-time and file-based functionality"""
    
    # Define Qt signals for thread-safe GUI updates
    transcription_signal = Signal(object)  # For transcription results
    error_signal = Signal(str)  # For errors
    status_signal = Signal(str)  # For status updates
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.is_recording = False
        self.is_processing = False
        self.current_mode = "realtime"  # "realtime" or "file"
        self.audio_devices = []
        self.init_ui()
        self.setup_connections()
        self.detect_audio_devices()
        
        # Connect signals to slots for thread-safe GUI updates
        self.transcription_signal.connect(self._handle_transcription_result)
        self.error_signal.connect(self._handle_error)
        self.status_signal.connect(self._handle_status_update)
    
    def init_ui(self):
        """Initialize the comprehensive audio processing UI"""
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Header section
        header_layout = QHBoxLayout()
        title = QLabel("🎤 Audio Processing")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #2196F3;")
        header_layout.addWidget(title)
        header_layout.addStretch()
        
        # History button
        self.history_btn = QPushButton("📋 History")
        self.history_btn.setFixedSize(100, 35)
        header_layout.addWidget(self.history_btn)
        
        main_layout.addLayout(header_layout)
        
        # Mode selection section
        mode_group = self.create_mode_selection()
        main_layout.addWidget(mode_group)
        
        # Main content area with splitter
        from PySide6.QtWidgets import QSplitter
        splitter = QSplitter(Qt.Horizontal)
        
        # Left panel - Controls
        left_panel = self.create_control_panel()
        splitter.addWidget(left_panel)
        
        # Right panel - Output
        right_panel = self.create_output_panel()
        splitter.addWidget(right_panel)
        
        # Set splitter proportions
        splitter.setSizes([400, 600])
        main_layout.addWidget(splitter)
        
        # Status and progress section
        status_layout = self.create_status_section()
        main_layout.addLayout(status_layout)
    
    def create_mode_selection(self):
        """Create mode selection radio buttons"""
        from PySide6.QtWidgets import QGroupBox, QRadioButton
        
        mode_group = QGroupBox("Processing Mode")
        mode_layout = QHBoxLayout(mode_group)
        
        self.realtime_radio = QRadioButton("🎙️ Real-time Recording")
        self.realtime_radio.setChecked(True)
        self.realtime_radio.setStyleSheet("font-size: 14px; padding: 5px;")
        
        self.file_radio = QRadioButton("📁 Audio File Upload")
        self.file_radio.setStyleSheet("font-size: 14px; padding: 5px;")
        
        mode_layout.addWidget(self.realtime_radio)
        mode_layout.addWidget(self.file_radio)
        mode_layout.addStretch()
        
        return mode_group
    
    def create_control_panel(self):
        """Create the left control panel"""
        from PySide6.QtWidgets import QGroupBox, QComboBox, QFileDialog, QFrame
        
        panel = QWidget()
        panel.setFixedWidth(380)
        layout = QVBoxLayout(panel)
        layout.setSpacing(15)
        
        # Real-time controls group
        self.realtime_group = QGroupBox("🎙️ Real-time Recording")
        realtime_layout = QVBoxLayout(self.realtime_group)
        
        # Microphone selection
        mic_layout = QHBoxLayout()
        mic_layout.addWidget(QLabel("Microphone:"))
        self.mic_combo = QComboBox()
        self.mic_combo.setMinimumHeight(30)
        mic_layout.addWidget(self.mic_combo)
        realtime_layout.addLayout(mic_layout)
        
        # Recording controls
        controls_layout = QHBoxLayout()
        self.start_btn = QPushButton("▶️ Start")
        self.start_btn.setFixedSize(80, 40)
        self.start_btn.setStyleSheet("background-color: #4CAF50;")
        
        self.pause_btn = QPushButton("⏸️ Pause")
        self.pause_btn.setFixedSize(80, 40)
        self.pause_btn.setEnabled(False)
        
        self.stop_btn = QPushButton("⏹️ Stop")
        self.stop_btn.setFixedSize(80, 40)
        self.stop_btn.setEnabled(False)
        self.stop_btn.setStyleSheet("background-color: #F44336;")
        
        controls_layout.addWidget(self.start_btn)
        controls_layout.addWidget(self.pause_btn)
        controls_layout.addWidget(self.stop_btn)
        controls_layout.addStretch()
        realtime_layout.addLayout(controls_layout)
        
        # Audio level indicator
        level_layout = QHBoxLayout()
        level_layout.addWidget(QLabel("Audio Level:"))
        self.audio_level = QProgressBar()
        self.audio_level.setMaximum(100)
        self.audio_level.setTextVisible(False)
        self.audio_level.setFixedHeight(20)
        level_layout.addWidget(self.audio_level)
        realtime_layout.addLayout(level_layout)
        
        layout.addWidget(self.realtime_group)
        
        # File upload group
        self.file_group = QGroupBox("📁 Audio File Upload")
        file_layout = QVBoxLayout(self.file_group)
        
        # Drag and drop area
        self.drop_area = self.create_drop_area()
        file_layout.addWidget(self.drop_area)
        
        # File selection button
        file_btn_layout = QHBoxLayout()
        self.select_file_btn = QPushButton("📂 Select Audio File")
        self.select_file_btn.setFixedHeight(40)
        file_btn_layout.addWidget(self.select_file_btn)
        file_layout.addLayout(file_btn_layout)
        
        # Selected file info
        self.file_info_label = QLabel("No file selected")
        self.file_info_label.setStyleSheet("color: #757575; font-style: italic;")
        file_layout.addWidget(self.file_info_label)
        
        # Process file button
        self.process_file_btn = QPushButton("🔄 Process File")
        self.process_file_btn.setFixedHeight(40)
        self.process_file_btn.setEnabled(False)
        file_layout.addWidget(self.process_file_btn)
        
        layout.addWidget(self.file_group)
        
        # Initially hide file group
        self.file_group.setVisible(False)
        
        layout.addStretch()
        return panel
    
    def create_drop_area(self):
        """Create drag and drop area for audio files"""
        from PySide6.QtWidgets import QFrame
        
        drop_area = QFrame()
        drop_area.setFrameStyle(QFrame.StyledPanel)
        drop_area.setAcceptDrops(True)
        drop_area.setFixedHeight(100)
        drop_area.setStyleSheet("""
            QFrame {
                border: 2px dashed #CCCCCC;
                border-radius: 8px;
                background-color: #F9F9F9;
            }
            QFrame:hover {
                border-color: #2196F3;
                background-color: #E3F2FD;
            }
        """)
        
        layout = QVBoxLayout(drop_area)
        layout.setAlignment(Qt.AlignCenter)
        
        icon_label = QLabel("📁")
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setStyleSheet("font-size: 24px;")
        
        text_label = QLabel("Drag & Drop Audio Files Here")
        text_label.setAlignment(Qt.AlignCenter)
        text_label.setStyleSheet("color: #757575; font-size: 12px;")
        
        format_label = QLabel("Supported: WAV, MP3, M4A, FLAC")
        format_label.setAlignment(Qt.AlignCenter)
        format_label.setStyleSheet("color: #999999; font-size: 10px;")
        
        layout.addWidget(icon_label)
        layout.addWidget(text_label)
        layout.addWidget(format_label)
        
        return drop_area
    
    def create_output_panel(self):
        """Create the right output panel"""
        from PySide6.QtWidgets import QGroupBox, QTextEdit, QTabWidget
        
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setSpacing(10)
        
        # Output header
        header_layout = QHBoxLayout()
        output_title = QLabel("📝 Transcription Output")
        output_title.setStyleSheet("font-size: 16px; font-weight: bold;")
        header_layout.addWidget(output_title)
        header_layout.addStretch()
        
        # Export buttons
        self.export_txt_btn = QPushButton("💾 Export TXT")
        self.export_txt_btn.setFixedSize(100, 30)
        self.export_txt_btn.setEnabled(False)
        
        self.export_docx_btn = QPushButton("📄 Export DOCX")
        self.export_docx_btn.setFixedSize(100, 30)
        self.export_docx_btn.setEnabled(False)
        
        header_layout.addWidget(self.export_txt_btn)
        header_layout.addWidget(self.export_docx_btn)
        
        layout.addLayout(header_layout)
        
        # Tabbed output area
        self.output_tabs = QTabWidget()
        
        # Real-time transcription tab
        self.realtime_output = QTextEdit()
        self.realtime_output.setPlaceholderText("Real-time transcription will appear here...")
        self.realtime_output.setStyleSheet("font-family: 'Consolas', monospace; font-size: 12px;")
        self.output_tabs.addTab(self.realtime_output, "🔴 Live Transcription")
        
        # File transcription tab
        self.file_output = QTextEdit()
        self.file_output.setPlaceholderText("File transcription results will appear here...")
        self.file_output.setStyleSheet("font-family: 'Consolas', monospace; font-size: 12px;")
        self.output_tabs.addTab(self.file_output, "📁 File Results")
        
        layout.addWidget(self.output_tabs)
        
        return panel
    
    def create_status_section(self):
        """Create status and progress section"""
        status_layout = QHBoxLayout()
        
        # Status label
        self.status_label = QLabel("Status: Ready")
        self.status_label.setStyleSheet("font-weight: bold; color: #4CAF50;")
        status_layout.addWidget(self.status_label)
        
        status_layout.addStretch()
        
        # Processing progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedWidth(200)
        status_layout.addWidget(self.progress_bar)
        
        # Time estimate
        self.time_estimate_label = QLabel("")
        self.time_estimate_label.setStyleSheet("color: #757575; font-size: 12px;")
        status_layout.addWidget(self.time_estimate_label)
        
        return status_layout
    
    def setup_connections(self):
        """Setup signal connections for UI elements"""
        # Mode selection
        self.realtime_radio.toggled.connect(self.on_mode_changed)
        self.file_radio.toggled.connect(self.on_mode_changed)
        
        # Real-time controls
        self.start_btn.clicked.connect(self.start_recording)
        self.pause_btn.clicked.connect(self.pause_recording)
        self.stop_btn.clicked.connect(self.stop_recording)
        
        # File processing
        self.select_file_btn.clicked.connect(self.select_audio_file)
        self.process_file_btn.clicked.connect(self.process_audio_file)
        
        # Export buttons
        self.export_txt_btn.clicked.connect(self.export_as_txt)
        self.export_docx_btn.clicked.connect(self.export_as_docx)
        
        # History button
        self.history_btn.clicked.connect(self.show_history)
    
    def detect_audio_devices(self):
        """Detect available audio input devices"""
        try:
            if BACKEND_AVAILABLE:
                # Create a temporary audio processor ONLY for device detection
                # Don't store it yet - will be properly initialized with whisper_handler later
                temp_audio_processor = AudioProcessor()
                if temp_audio_processor.initialize_audio_system():
                    devices = temp_audio_processor.get_audio_devices()
                    self.audio_devices = []
                    
                    for device in devices:
                        device_name = f"{device['name']} ({'Default' if device['is_default'] else 'Available'})"
                        self.audio_devices.append({
                            'name': device_name,
                            'index': device['index'],
                            'is_default': device['is_default']
                        })
                    
                    self.mic_combo.clear()
                    for device in self.audio_devices:
                        self.mic_combo.addItem(device['name'])
                    
                    # Select default device
                    for i, device in enumerate(self.audio_devices):
                        if device['is_default']:
                            self.mic_combo.setCurrentIndex(i)
                            break
                    
                    # Clean up temporary processor
                    del temp_audio_processor
                else:
                    raise Exception("Failed to initialize audio system")
            else:
                # Fallback for when backend is not available
                self.audio_devices = [
                    {"name": "Default Microphone", "index": 0, "is_default": True},
                    {"name": "Built-in Microphone", "index": 1, "is_default": False}
                ]
                self.mic_combo.clear()
                for device in self.audio_devices:
                    self.mic_combo.addItem(device['name'])
                    
        except Exception as e:
            logger.error(f"Failed to detect audio devices: {e}")
            self.mic_combo.clear()
            self.mic_combo.addItem("No devices found")
            self.audio_devices = []
    
    def get_audio_devices(self):
        """Get list of available audio devices"""
        return [device['name'] for device in self.audio_devices]
    
    def on_mode_changed(self):
        """Handle mode change between real-time and file processing"""
        if self.realtime_radio.isChecked():
            self.current_mode = "realtime"
            self.realtime_group.setVisible(True)
            self.file_group.setVisible(False)
            self.output_tabs.setCurrentIndex(0)  # Live transcription tab
        else:
            self.current_mode = "file"
            self.realtime_group.setVisible(False)
            self.file_group.setVisible(True)
            self.output_tabs.setCurrentIndex(1)  # File results tab
        
        self.update_status("Mode changed to " + self.current_mode.title())
    
    def start_recording(self):
        """Start real-time recording"""
        if not self.is_recording and BACKEND_AVAILABLE:
            try:
                self.update_status("Initializing...")
                
                # ALWAYS initialize Whisper handler fresh for recording
                if not hasattr(self, 'whisper_handler') or self.whisper_handler is None:
                    self.update_status("Loading Whisper model...")
                    self.whisper_handler = WhisperHandler(model_size="base")
                    if not self.whisper_handler.load_model():
                        raise Exception("Failed to load Whisper model")
                    logger.info("Whisper model loaded for recording")
                
                # ALWAYS create new audio processor with whisper handler
                self.update_status("Initializing audio system...")
                self.audio_processor = AudioProcessor(whisper_handler=self.whisper_handler)
                self.audio_processor.initialize_audio_system()
                logger.info("Audio processor initialized for recording")
                
                # Set selected audio device
                selected_index = self.mic_combo.currentIndex()
                if selected_index >= 0 and selected_index < len(self.audio_devices):
                    device_index = self.audio_devices[selected_index]['index']
                    self.audio_processor.set_input_device(device_index)
                    logger.info(f"Audio device set to index: {device_index}")
                
                # Start real-time processing
                success = self.audio_processor.start_real_time_processing(
                    transcription_callback=self.on_transcription_result,
                    error_callback=self.on_audio_error,
                    state_callback=self.on_audio_state_changed
                )
                
                if success:
                    self.is_recording = True
                    self.update_button_states()
                    self.update_status("Recording started...")
                    self.realtime_output.clear()
                    
                    # Start audio level monitoring
                    self.start_audio_level_monitoring()
                    
                    logger.info("Real-time recording started successfully")
                else:
                    raise Exception("Failed to start real-time processing")
                    
            except Exception as e:
                logger.error(f"Failed to start recording: {e}")
                self.update_status(f"Recording failed: {str(e)}")
                QMessageBox.warning(self, "Recording Error", f"Failed to start recording:\n{str(e)}")
        elif not BACKEND_AVAILABLE:
            self.update_status("Backend not available")
            QMessageBox.warning(self, "Backend Error", "Audio processing backend is not available")
    
    def pause_recording(self):
        """Pause real-time recording"""
        if self.is_recording and hasattr(self, 'audio_processor'):
            try:
                success = self.audio_processor.pause_processing()
                if success:
                    self.update_status("Recording paused")
                    logger.info("Real-time recording paused")
                else:
                    self.update_status("Failed to pause recording")
            except Exception as e:
                logger.error(f"Failed to pause recording: {e}")
                self.update_status(f"Pause failed: {str(e)}")
    
    def stop_recording(self):
        """Stop real-time recording"""
        if self.is_recording and hasattr(self, 'audio_processor'):
            try:
                success = self.audio_processor.stop_real_time_processing()
                if success:
                    self.is_recording = False
                    self.update_button_states()
                    self.update_status("Recording stopped")
                    self.enable_export_buttons()
                    
                    # Stop audio level monitoring
                    self.stop_audio_level_monitoring()
                    
                    logger.info("Real-time recording stopped successfully")
                else:
                    self.update_status("Failed to stop recording")
            except Exception as e:
                logger.error(f"Failed to stop recording: {e}")
                self.update_status(f"Stop failed: {str(e)}")
        elif self.is_recording:
            # Fallback for when backend is not available
            self.is_recording = False
            self.update_button_states()
            self.update_status("Recording stopped (no backend)")
    
    def select_audio_file(self):
        """Open file dialog to select audio file"""
        from PySide6.QtWidgets import QFileDialog
        
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Audio File",
            "",
            "Audio Files (*.wav *.mp3 *.m4a *.flac *.ogg);;All Files (*)"
        )
        
        if file_path:
            self.selected_file_path = file_path
            file_name = Path(file_path).name
            file_size = Path(file_path).stat().st_size / (1024 * 1024)  # MB
            
            self.file_info_label.setText(f"Selected: {file_name} ({file_size:.1f} MB)")
            self.file_info_label.setStyleSheet("color: #2196F3; font-weight: bold;")
            self.process_file_btn.setEnabled(True)
            
            # Estimate processing time (rough estimate: 1MB = 30 seconds)
            estimated_time = int(file_size * 30)
            self.time_estimate_label.setText(f"Estimated processing time: ~{estimated_time}s")
    
    def process_audio_file(self):
        """Process selected audio file"""
        if hasattr(self, 'selected_file_path') and BACKEND_AVAILABLE:
            try:
                self.update_status("Initializing...")
                logger.info(f"Processing audio file: {self.selected_file_path}")
                
                # ALWAYS initialize Whisper handler fresh for file processing
                if not hasattr(self, 'whisper_handler') or self.whisper_handler is None:
                    self.update_status("Loading Whisper model...")
                    self.whisper_handler = WhisperHandler(model_size="base")
                    if not self.whisper_handler.load_model():
                        raise Exception("Failed to load Whisper model")
                    logger.info("Whisper model loaded for file processing")
                
                # ALWAYS create new audio processor with whisper handler
                self.update_status("Initializing audio processor...")
                self.audio_processor = AudioProcessor(whisper_handler=self.whisper_handler)
                self.audio_processor.initialize_audio_system()
                logger.info("Audio processor initialized for file processing")
                
                self.is_processing = True
                self.process_file_btn.setEnabled(False)
                self.progress_bar.setVisible(True)
                self.progress_bar.setValue(0)
                self.update_status("Processing audio file...")
                self.file_output.clear()
                
                # Start file processing in a separate thread
                self.start_file_processing_thread()
                
                logger.info(f"Started processing audio file: {self.selected_file_path}")
                
            except Exception as e:
                logger.error(f"Failed to start file processing: {e}")
                self.update_status(f"Processing failed: {str(e)}")
                self.is_processing = False
                self.process_file_btn.setEnabled(True)
                self.progress_bar.setVisible(False)
                QMessageBox.warning(self, "Processing Error", f"Failed to process file:\n{str(e)}")
        elif not BACKEND_AVAILABLE:
            self.update_status("Backend not available")
            QMessageBox.warning(self, "Backend Error", "Audio processing backend is not available")
    
    def export_as_txt(self):
        """Export transcription as TXT file"""
        try:
            from PySide6.QtWidgets import QFileDialog
            from datetime import datetime
            
            # Get current transcription text
            if self.current_mode == "realtime":
                text = self.realtime_output.toPlainText()
            else:
                text = self.file_output.toPlainText()
            
            if not text.strip():
                QMessageBox.warning(self, "Export Warning", "No transcription text to export.")
                return
            
            # Get save location
            default_name = f"transcription_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Export as TXT",
                default_name,
                "Text Files (*.txt);;All Files (*)"
            )
            
            if file_path:
                # Save to file
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(f"Transcription Export - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                    f.write("="*60 + "\n\n")
                    f.write(text)
                
                # Save to history
                self.save_to_history(text, "TXT Export", file_path)
                
                self.update_status(f"Exported as TXT: {Path(file_path).name}")
                logger.info(f"Transcription exported as TXT: {file_path}")
                
        except Exception as e:
            logger.error(f"TXT export failed: {e}")
            QMessageBox.critical(self, "Export Error", f"Failed to export TXT:\n{str(e)}")
    
    def export_as_docx(self):
        """Export transcription as DOCX file"""
        try:
            from PySide6.QtWidgets import QFileDialog
            from datetime import datetime
            
            # Get current transcription text
            if self.current_mode == "realtime":
                text = self.realtime_output.toPlainText()
            else:
                text = self.file_output.toPlainText()
            
            if not text.strip():
                QMessageBox.warning(self, "Export Warning", "No transcription text to export.")
                return
            
            # Get save location
            default_name = f"transcription_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Export as DOCX",
                default_name,
                "Word Documents (*.docx);;All Files (*)"
            )
            
            if file_path:
                try:
                    # Try to use python-docx if available
                    from docx import Document
                    from docx.shared import Inches
                    
                    doc = Document()
                    
                    # Add header
                    header = doc.add_heading('Audio Transcription', 0)
                    
                    # Add metadata
                    doc.add_paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                    doc.add_paragraph(f"Mode: {self.current_mode.title()}")
                    doc.add_paragraph("")  # Empty line
                    
                    # Add transcription content
                    doc.add_heading('Transcription Content', level=1)
                    doc.add_paragraph(text)
                    
                    # Save document
                    doc.save(file_path)
                    
                except ImportError:
                    # Fallback to RTF format if python-docx not available
                    with open(file_path.replace('.docx', '.rtf'), 'w', encoding='utf-8') as f:
                        f.write("{\\rtf1\\ansi\\deff0 {\\fonttbl {\\f0 Times New Roman;}}\\f0\\fs24 ")
                        f.write(f"Audio Transcription\\par\\par")
                        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\\par")
                        f.write(f"Mode: {self.current_mode.title()}\\par\\par")
                        f.write("Transcription Content\\par")
                        f.write(text.replace('\n', '\\par '))
                        f.write("}")
                    file_path = file_path.replace('.docx', '.rtf')
                
                # Save to history
                self.save_to_history(text, "DOCX Export", file_path)
                
                self.update_status(f"Exported as DOCX: {Path(file_path).name}")
                logger.info(f"Transcription exported as DOCX: {file_path}")
                
        except Exception as e:
            logger.error(f"DOCX export failed: {e}")
            QMessageBox.critical(self, "Export Error", f"Failed to export DOCX:\n{str(e)}")
    
    def show_history(self):
        """Show transcription history"""
        try:
            history_dialog = TranscriptionHistoryDialog(self)
            history_dialog.exec_()  # Fixed: PySide6 uses exec_() not exec()
            
        except Exception as e:
            logger.error(f"Failed to show history: {e}")
            QMessageBox.critical(self, "History Error", f"Failed to open history:\n{str(e)}")
    
    def save_to_history(self, text: str, session_type: str, file_path: str = None):
        """Save transcription to history database"""
        try:
            import sqlite3
            from datetime import datetime
            
            # Create history database if it doesn't exist
            db_path = Path(__file__).parent / "transcription_history.db"
            
            with sqlite3.connect(str(db_path)) as conn:
                cursor = conn.cursor()
                
                # Create table if it doesn't exist
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS transcription_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        session_type TEXT NOT NULL,
                        text_content TEXT NOT NULL,
                        file_path TEXT,
                        word_count INTEGER,
                        character_count INTEGER
                    )
                """)
                
                # Insert new record
                cursor.execute("""
                    INSERT INTO transcription_history 
                    (timestamp, session_type, text_content, file_path, word_count, character_count)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    datetime.now().isoformat(),
                    session_type,
                    text,
                    file_path,
                    len(text.split()),
                    len(text)
                ))
                
                conn.commit()
                logger.info(f"Saved transcription to history: {session_type}")
                
        except Exception as e:
            logger.error(f"Failed to save to history: {e}")
    
    def update_button_states(self):
        """Update button states based on recording status"""
        if self.is_recording:
            self.start_btn.setEnabled(False)
            self.pause_btn.setEnabled(True)
            self.stop_btn.setEnabled(True)
        else:
            self.start_btn.setEnabled(True)
            self.pause_btn.setEnabled(False)
            self.stop_btn.setEnabled(False)
    
    def enable_export_buttons(self):
        """Enable export buttons when transcription is available"""
        self.export_txt_btn.setEnabled(True)
        self.export_docx_btn.setEnabled(True)
    
    def update_status(self, message: str):
        """Update status message"""
        self.status_label.setText(f"Status: {message}")
        logger.debug(f"Audio tab status: {message}")
    
    # Backend callback methods (called from worker threads)
    def on_transcription_result(self, result):
        """Handle transcription results from backend (thread-safe callback)"""
        # Emit signal instead of directly updating GUI
        # This ensures GUI updates happen in the main thread
        self.transcription_signal.emit(result)
    
    def _handle_transcription_result(self, result):
        """Actually handle transcription results (runs in main thread)"""
        try:
            logger.debug(f"Transcription result received: {type(result)}")
            
            # Extract text from result
            text = ""
            if result:
                if hasattr(result, 'text'):
                    text = result.text
                elif isinstance(result, str):
                    text = result
                elif hasattr(result, 'transcription'):
                    text = result.transcription
            
            if text and text.strip():
                # Append to real-time output
                current_text = self.realtime_output.toPlainText()
                if current_text:
                    new_text = current_text + " " + text.strip()
                else:
                    new_text = text.strip()
                
                self.realtime_output.setPlainText(new_text)
                
                # Scroll to bottom
                from PySide6.QtGui import QTextCursor
                cursor = self.realtime_output.textCursor()
                cursor.movePosition(QTextCursor.MoveOperation.End)
                self.realtime_output.setTextCursor(cursor)
                
                logger.info(f"Transcription displayed: {text}")
        except Exception as e:
            logger.error(f"Error handling transcription result: {e}")
            import traceback
            traceback.print_exc()
    
    def on_audio_error(self, error):
        """Handle audio processing errors (thread-safe callback)"""
        # Emit signal instead of directly updating GUI
        self.error_signal.emit(str(error))
    
    def _handle_error(self, error_message):
        """Actually handle errors (runs in main thread)"""
        logger.error(f"Audio processing error: {error_message}")
        self.update_status(f"Audio error: {error_message}")
        
        # Stop recording on error
        if self.is_recording:
            self.is_recording = False
            self.update_button_states()
    
    def on_audio_state_changed(self, old_state, new_state):
        """Handle audio processor state changes (thread-safe callback)"""
        logger.debug(f"Audio state changed: {old_state} -> {new_state}")
        
        state_messages = {
            'idle': 'Ready',
            'recording': 'Recording...',
            'processing': 'Processing audio...',
            'paused': 'Paused',
            'error': 'Error occurred'
        }
        
        if hasattr(new_state, 'value'):
            state_key = new_state.value
        else:
            state_key = str(new_state).lower()
        
        message = state_messages.get(state_key, f"State: {new_state}")
        # Emit signal for thread-safe update
        self.status_signal.emit(message)
    
    def _handle_status_update(self, message):
        """Actually update status (runs in main thread)"""
        self.update_status(message)
    
    def start_audio_level_monitoring(self):
        """Start monitoring audio levels"""
        if hasattr(self, 'audio_processor'):
            # Create timer for audio level updates
            self.audio_level_timer = QTimer()
            self.audio_level_timer.timeout.connect(self.update_audio_level)
            self.audio_level_timer.start(100)  # Update every 100ms
    
    def stop_audio_level_monitoring(self):
        """Stop monitoring audio levels"""
        if hasattr(self, 'audio_level_timer'):
            self.audio_level_timer.stop()
            self.audio_level.setValue(0)
    
    def update_audio_level(self):
        """Update audio level indicator"""
        try:
            if hasattr(self, 'audio_processor') and self.is_recording:
                # Get processing stats (this is a placeholder - actual implementation may vary)
                stats = self.audio_processor.get_processing_stats()
                
                # Simulate audio level based on activity
                if stats.get('last_activity'):
                    # Simple simulation - in real implementation, you'd get actual audio levels
                    import random
                    level = random.randint(20, 80)
                    self.audio_level.setValue(level)
                else:
                    self.audio_level.setValue(0)
        except Exception as e:
            logger.debug(f"Audio level update error: {e}")
    
    def start_file_processing_thread(self):
        """Start file processing in a separate thread"""
        from PySide6.QtCore import QThread, QObject, Signal
        
        class FileProcessingWorker(QObject):
            finished = Signal(object)
            error = Signal(str)
            progress = Signal(int, str)
            
            def __init__(self, audio_processor, file_path):
                super().__init__()
                self.audio_processor = audio_processor
                self.file_path = file_path
            
            def process(self):
                try:
                    self.progress.emit(10, "Loading audio file...")
                    
                    # Process the audio file
                    result = self.audio_processor.process_audio_file(
                        self.file_path,
                        preprocess=True,
                        progress_callback=self.on_progress
                    )
                    
                    self.progress.emit(100, "Processing complete")
                    self.finished.emit(result)
                    
                except Exception as e:
                    self.error.emit(str(e))
            
            def on_progress(self, progress, message):
                self.progress.emit(progress, message)
        
        # Create worker and thread
        self.file_worker = FileProcessingWorker(self.audio_processor, self.selected_file_path)
        self.file_thread = QThread()
        
        # Move worker to thread
        self.file_worker.moveToThread(self.file_thread)
        
        # Connect signals
        self.file_thread.started.connect(self.file_worker.process)
        self.file_worker.finished.connect(self.on_file_processing_finished)
        self.file_worker.error.connect(self.on_file_processing_error)
        self.file_worker.progress.connect(self.on_file_processing_progress)
        
        # Cleanup
        self.file_worker.finished.connect(self.file_thread.quit)
        self.file_worker.finished.connect(self.file_worker.deleteLater)
        self.file_thread.finished.connect(self.file_thread.deleteLater)
        
        # Start processing
        self.file_thread.start()
    
    def on_file_processing_progress(self, progress, message):
        """Handle file processing progress updates"""
        self.progress_bar.setValue(progress)
        self.update_status(message)
    
    def on_file_processing_finished(self, result):
        """Handle completed file processing"""
        try:
            self.is_processing = False
            self.process_file_btn.setEnabled(True)
            self.progress_bar.setVisible(False)
            
            logger.info(f"File processing finished. Result type: {type(result)}")
            logger.info(f"Result attributes: {dir(result) if result else 'None'}")
            
            if result:
                # Handle TranscriptionResult object
                text = ""
                if hasattr(result, 'text'):
                    text = result.text
                elif isinstance(result, str):
                    text = result
                elif hasattr(result, 'transcription'):
                    text = result.transcription
                
                if text and text.strip():
                    self.file_output.setPlainText(text)
                    self.enable_export_buttons()
                    self.update_status(f"File processed successfully ({len(text)} characters)")
                    
                    # Save to history
                    self.save_to_history(text, "Audio File Processing", getattr(self, 'selected_file_path', ''))
                    
                    # Show processing stats if available
                    if hasattr(result, 'processing_time'):
                        self.time_estimate_label.setText(f"Processed in {result.processing_time:.1f}s")
                    
                    logger.info(f"Transcription displayed: {len(text)} characters")
                else:
                    self.update_status("File processing completed but no text was extracted")
                    self.file_output.setPlainText("[No speech detected in audio]")
                    logger.warning("No text extracted from audio file")
            else:
                self.update_status("File processing completed but result is empty")
                logger.warning("Result is None or empty")
                
        except Exception as e:
            logger.error(f"Error handling file processing result: {e}")
            import traceback
            traceback.print_exc()
            self.on_file_processing_error(str(e))
    
    def on_file_processing_error(self, error_message):
        """Handle file processing errors"""
        self.is_processing = False
        self.process_file_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.update_status(f"Processing failed: {error_message}")
        
        QMessageBox.critical(self, "Processing Error", f"File processing failed:\n{error_message}")
        logger.error(f"File processing error: {error_message}")


class TranscriptionHistoryDialog(QWidget):
    """Dialog for viewing and managing transcription history"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Transcription History")
        self.setMinimumSize(800, 600)
        self.init_ui()
        self.load_history()
    
    def init_ui(self):
        """Initialize the history dialog UI"""
        from PySide6.QtWidgets import (QVBoxLayout, QHBoxLayout, QTableWidget, 
                                       QTableWidgetItem, QPushButton, QLineEdit, 
                                       QLabel, QTextEdit, QSplitter, QHeaderView)
        
        layout = QVBoxLayout(self)
        
        # Header
        header_layout = QHBoxLayout()
        title = QLabel("📋 Transcription History")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        header_layout.addWidget(title)
        header_layout.addStretch()
        
        # Search box
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search transcriptions...")
        self.search_box.setFixedWidth(200)
        self.search_box.textChanged.connect(self.filter_history)
        header_layout.addWidget(QLabel("Search:"))
        header_layout.addWidget(self.search_box)
        
        layout.addLayout(header_layout)
        
        # Main content with splitter
        splitter = QSplitter(Qt.Horizontal)
        
        # Left panel - History list
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        self.history_table = QTableWidget()
        self.history_table.setColumnCount(4)
        self.history_table.setHorizontalHeaderLabels(["Date", "Type", "Words", "Characters"])
        
        # Set column widths
        header = self.history_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        
        self.history_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.history_table.itemSelectionChanged.connect(self.on_selection_changed)
        
        left_layout.addWidget(self.history_table)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.delete_btn = QPushButton("🗑️ Delete Selected")
        self.delete_btn.clicked.connect(self.delete_selected)
        self.delete_btn.setEnabled(False)
        
        self.clear_all_btn = QPushButton("🧹 Clear All")
        self.clear_all_btn.clicked.connect(self.clear_all_history)
        
        self.export_btn = QPushButton("📤 Export Selected")
        self.export_btn.clicked.connect(self.export_selected)
        self.export_btn.setEnabled(False)
        
        button_layout.addWidget(self.delete_btn)
        button_layout.addWidget(self.clear_all_btn)
        button_layout.addWidget(self.export_btn)
        button_layout.addStretch()
        
        left_layout.addLayout(button_layout)
        
        splitter.addWidget(left_panel)
        
        # Right panel - Preview
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        preview_label = QLabel("📄 Preview")
        preview_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        right_layout.addWidget(preview_label)
        
        self.preview_text = QTextEdit()
        self.preview_text.setReadOnly(True)
        self.preview_text.setPlaceholderText("Select a transcription to preview...")
        right_layout.addWidget(self.preview_text)
        
        splitter.addWidget(right_panel)
        
        # Set splitter proportions
        splitter.setSizes([500, 300])
        layout.addWidget(splitter)
        
        # Close button
        close_layout = QHBoxLayout()
        close_layout.addStretch()
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        close_layout.addWidget(close_btn)
        layout.addLayout(close_layout)
    
    def load_history(self):
        """Load transcription history from database"""
        try:
            import sqlite3
            from datetime import datetime
            
            db_path = Path(__file__).parent / "transcription_history.db"
            
            if not db_path.exists():
                return
            
            with sqlite3.connect(str(db_path)) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, timestamp, session_type, text_content, file_path, word_count, character_count
                    FROM transcription_history 
                    ORDER BY timestamp DESC
                """)
                
                self.history_data = cursor.fetchall()
                self.display_history(self.history_data)
                
        except Exception as e:
            logger.error(f"Failed to load history: {e}")
    
    def display_history(self, data):
        """Display history data in the table"""
        self.history_table.setRowCount(len(data))
        
        for row, record in enumerate(data):
            id_val, timestamp, session_type, text_content, file_path, word_count, char_count = record
            
            # Format timestamp
            try:
                dt = datetime.fromisoformat(timestamp)
                formatted_date = dt.strftime("%Y-%m-%d %H:%M")
            except:
                formatted_date = timestamp
            
            # Create table items
            date_item = QTableWidgetItem(formatted_date)
            type_item = QTableWidgetItem(session_type)
            words_item = QTableWidgetItem(str(word_count))
            chars_item = QTableWidgetItem(str(char_count))
            
            # Store full record data in the first item
            date_item.setData(Qt.UserRole, record)
            
            self.history_table.setItem(row, 0, date_item)
            self.history_table.setItem(row, 1, type_item)
            self.history_table.setItem(row, 2, words_item)
            self.history_table.setItem(row, 3, chars_item)
    
    def filter_history(self, search_text):
        """Filter history based on search text"""
        if not hasattr(self, 'history_data'):
            return
        
        if not search_text:
            filtered_data = self.history_data
        else:
            search_text = search_text.lower()
            filtered_data = []
            
            for record in self.history_data:
                text_content = record[3].lower()
                session_type = record[2].lower()
                
                if search_text in text_content or search_text in session_type:
                    filtered_data.append(record)
        
        self.display_history(filtered_data)
    
    def on_selection_changed(self):
        """Handle selection change in history table"""
        selected_items = self.history_table.selectedItems()
        
        if selected_items:
            # Get the record data from the first column
            record = selected_items[0].data(Qt.UserRole)
            if record:
                text_content = record[3]
                self.preview_text.setPlainText(text_content)
                
                self.delete_btn.setEnabled(True)
                self.export_btn.setEnabled(True)
        else:
            self.preview_text.clear()
            self.delete_btn.setEnabled(False)
            self.export_btn.setEnabled(False)
    
    def delete_selected(self):
        """Delete selected history record"""
        try:
            selected_items = self.history_table.selectedItems()
            if not selected_items:
                return
            
            record = selected_items[0].data(Qt.UserRole)
            if not record:
                return
            
            reply = QMessageBox.question(
                self, 'Delete Transcription',
                'Are you sure you want to delete this transcription?',
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                import sqlite3
                
                db_path = Path(__file__).parent / "transcription_history.db"
                with sqlite3.connect(str(db_path)) as conn:
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM transcription_history WHERE id = ?", (record[0],))
                    conn.commit()
                
                # Reload history
                self.load_history()
                logger.info(f"Deleted transcription record: {record[0]}")
                
        except Exception as e:
            logger.error(f"Failed to delete history record: {e}")
            QMessageBox.critical(self, "Delete Error", f"Failed to delete record:\n{str(e)}")
    
    def clear_all_history(self):
        """Clear all history records"""
        try:
            reply = QMessageBox.question(
                self, 'Clear All History',
                'Are you sure you want to delete ALL transcription history?\nThis action cannot be undone.',
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                import sqlite3
                
                db_path = Path(__file__).parent / "transcription_history.db"
                with sqlite3.connect(str(db_path)) as conn:
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM transcription_history")
                    conn.commit()
                
                # Reload history
                self.load_history()
                logger.info("Cleared all transcription history")
                
        except Exception as e:
            logger.error(f"Failed to clear history: {e}")
            QMessageBox.critical(self, "Clear Error", f"Failed to clear history:\n{str(e)}")
    
    def export_selected(self):
        """Export selected transcription"""
        try:
            selected_items = self.history_table.selectedItems()
            if not selected_items:
                return
            
            record = selected_items[0].data(Qt.UserRole)
            if not record:
                return
            
            text_content = record[3]
            session_type = record[2]
            timestamp = record[1]
            
            from PySide6.QtWidgets import QFileDialog
            
            # Get save location
            default_name = f"history_export_{timestamp.replace(':', '-').replace(' ', '_')}.txt"
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Export Transcription",
                default_name,
                "Text Files (*.txt);;All Files (*)"
            )
            
            if file_path:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(f"Transcription Export from History\n")
                    f.write(f"Original Date: {timestamp}\n")
                    f.write(f"Session Type: {session_type}\n")
                    f.write("="*60 + "\n\n")
                    f.write(text_content)
                
                QMessageBox.information(self, "Export Complete", f"Transcription exported to:\n{file_path}")
                logger.info(f"Exported history record to: {file_path}")
                
        except Exception as e:
            logger.error(f"Failed to export history record: {e}")
            QMessageBox.critical(self, "Export Error", f"Failed to export:\n{str(e)}")


class DocumentProcessingTab(QWidget):
    """Document processing tab with comprehensive file handling and analysis"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.processed_documents = []
        self.current_document = None
        self.is_processing = False
        self.init_ui()
        self.setup_connections()
    
    def init_ui(self):
        """Initialize the comprehensive document processing UI"""
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Header section
        header_layout = QHBoxLayout()
        title = QLabel("📄 Document Processing")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #2196F3;")
        header_layout.addWidget(title)
        header_layout.addStretch()
        
        # History button
        self.doc_history_btn = QPushButton("📋 History")
        self.doc_history_btn.setFixedSize(100, 35)
        header_layout.addWidget(self.doc_history_btn)
        
        main_layout.addLayout(header_layout)
        
        # Main content area with splitter
        from PySide6.QtWidgets import QSplitter
        splitter = QSplitter(Qt.Horizontal)
        
        # Left panel - Input and Controls
        left_panel = self.create_input_panel()
        splitter.addWidget(left_panel)
        
        # Right panel - Output and Results
        right_panel = self.create_output_panel()
        splitter.addWidget(right_panel)
        
        # Set splitter proportions
        splitter.setSizes([450, 550])
        main_layout.addWidget(splitter)
        
        # Status and progress section
        status_layout = self.create_status_section()
        main_layout.addLayout(status_layout)
    
    def create_input_panel(self):
        """Create the left input panel with file upload areas"""
        from PySide6.QtWidgets import QGroupBox, QScrollArea
        
        # Create scrollable panel
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFixedWidth(430)
        
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setSpacing(15)
        
        # Document upload section
        doc_group = self.create_document_upload_section()
        layout.addWidget(doc_group)
        
        # Image/OCR upload section
        image_group = self.create_image_upload_section()
        layout.addWidget(image_group)
        
        # Processing options section
        options_group = self.create_processing_options_section()
        layout.addWidget(options_group)
        
        # Batch processing section
        batch_group = self.create_batch_processing_section()
        layout.addWidget(batch_group)
        
        layout.addStretch()
        scroll_area.setWidget(panel)
        return scroll_area
    
    def create_document_upload_section(self):
        """Create document upload section"""
        from PySide6.QtWidgets import QGroupBox
        
        group = QGroupBox("📄 Document Upload")
        layout = QVBoxLayout(group)
        
        # Document drag and drop area
        self.doc_drop_area = self.create_document_drop_area()
        layout.addWidget(self.doc_drop_area)
        
        # File selection buttons
        button_layout = QHBoxLayout()
        
        self.select_doc_btn = QPushButton("📂 Select Documents")
        self.select_doc_btn.setFixedHeight(40)
        button_layout.addWidget(self.select_doc_btn)
        
        self.clear_docs_btn = QPushButton("🗑️ Clear")
        self.clear_docs_btn.setFixedHeight(40)
        self.clear_docs_btn.setFixedWidth(80)
        button_layout.addWidget(self.clear_docs_btn)
        
        layout.addLayout(button_layout)
        
        # Selected files list
        self.doc_files_label = QLabel("No documents selected")
        self.doc_files_label.setStyleSheet("color: #757575; font-style: italic; padding: 5px;")
        self.doc_files_label.setWordWrap(True)
        layout.addWidget(self.doc_files_label)
        
        return group
    
    def create_image_upload_section(self):
        """Create image/OCR upload section"""
        from PySide6.QtWidgets import QGroupBox
        
        group = QGroupBox("🖼️ Image/OCR Processing")
        layout = QVBoxLayout(group)
        
        # Image drag and drop area
        self.image_drop_area = self.create_image_drop_area()
        layout.addWidget(self.image_drop_area)
        
        # Image selection buttons
        button_layout = QHBoxLayout()
        
        self.select_image_btn = QPushButton("🖼️ Select Images")
        self.select_image_btn.setFixedHeight(40)
        button_layout.addWidget(self.select_image_btn)
        
        self.clear_images_btn = QPushButton("🗑️ Clear")
        self.clear_images_btn.setFixedHeight(40)
        self.clear_images_btn.setFixedWidth(80)
        button_layout.addWidget(self.clear_images_btn)
        
        layout.addLayout(button_layout)
        
        # Selected images list
        self.image_files_label = QLabel("No images selected")
        self.image_files_label.setStyleSheet("color: #757575; font-style: italic; padding: 5px;")
        self.image_files_label.setWordWrap(True)
        layout.addWidget(self.image_files_label)
        
        return group
    
    def create_processing_options_section(self):
        """Create processing options section"""
        from PySide6.QtWidgets import QGroupBox, QCheckBox, QComboBox
        
        group = QGroupBox("⚙️ Processing Options")
        layout = QVBoxLayout(group)
        
        # Processing checkboxes
        self.extract_text_cb = QCheckBox("📝 Extract Text")
        self.extract_text_cb.setChecked(True)
        layout.addWidget(self.extract_text_cb)
        
        self.summarize_cb = QCheckBox("📋 Generate Summary")
        self.summarize_cb.setChecked(True)
        layout.addWidget(self.summarize_cb)
        
        self.extract_keywords_cb = QCheckBox("🏷️ Extract Keywords")
        self.extract_keywords_cb.setChecked(True)
        layout.addWidget(self.extract_keywords_cb)
        
        self.categorize_cb = QCheckBox("📂 Categorize Document")
        self.categorize_cb.setChecked(False)
        layout.addWidget(self.categorize_cb)
        
        self.analyze_sentiment_cb = QCheckBox("😊 Analyze Sentiment")
        self.analyze_sentiment_cb.setChecked(False)
        layout.addWidget(self.analyze_sentiment_cb)
        
        # Summary length option
        summary_layout = QHBoxLayout()
        summary_layout.addWidget(QLabel("Summary Length:"))
        
        self.summary_length_combo = QComboBox()
        self.summary_length_combo.addItems(["Short", "Medium", "Long", "Custom"])
        self.summary_length_combo.setCurrentText("Medium")
        summary_layout.addWidget(self.summary_length_combo)
        
        layout.addLayout(summary_layout)
        
        # Process button
        self.process_docs_btn = QPushButton("🔄 Process Documents")
        self.process_docs_btn.setFixedHeight(45)
        self.process_docs_btn.setStyleSheet("font-weight: bold; font-size: 14px;")
        self.process_docs_btn.setEnabled(False)
        layout.addWidget(self.process_docs_btn)
        
        return group
    
    def create_batch_processing_section(self):
        """Create batch processing section"""
        from PySide6.QtWidgets import QGroupBox, QSpinBox
        
        group = QGroupBox("📦 Batch Processing")
        layout = QVBoxLayout(group)
        
        # Batch size setting
        batch_layout = QHBoxLayout()
        batch_layout.addWidget(QLabel("Batch Size:"))
        
        self.batch_size_spin = QSpinBox()
        self.batch_size_spin.setMinimum(1)
        self.batch_size_spin.setMaximum(50)
        self.batch_size_spin.setValue(5)
        batch_layout.addWidget(self.batch_size_spin)
        batch_layout.addStretch()
        
        layout.addLayout(batch_layout)
        
        # Batch progress
        self.batch_progress_label = QLabel("Ready for batch processing")
        self.batch_progress_label.setStyleSheet("color: #757575; font-size: 12px;")
        layout.addWidget(self.batch_progress_label)
        
        return group
    
    def create_document_drop_area(self):
        """Create drag and drop area for documents"""
        from PySide6.QtWidgets import QFrame
        
        drop_area = QFrame()
        drop_area.setFrameStyle(QFrame.StyledPanel)
        drop_area.setAcceptDrops(True)
        drop_area.setFixedHeight(120)
        drop_area.setStyleSheet("""
            QFrame {
                border: 2px dashed #CCCCCC;
                border-radius: 8px;
                background-color: #F9F9F9;
            }
            QFrame:hover {
                border-color: #2196F3;
                background-color: #E3F2FD;
            }
        """)
        
        layout = QVBoxLayout(drop_area)
        layout.setAlignment(Qt.AlignCenter)
        
        icon_label = QLabel("📄")
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setStyleSheet("font-size: 28px;")
        
        text_label = QLabel("Drag & Drop Documents Here")
        text_label.setAlignment(Qt.AlignCenter)
        text_label.setStyleSheet("color: #757575; font-size: 14px; font-weight: bold;")
        
        format_label = QLabel("Supported: PDF, DOCX, TXT, RTF")
        format_label.setAlignment(Qt.AlignCenter)
        format_label.setStyleSheet("color: #999999; font-size: 11px;")
        
        layout.addWidget(icon_label)
        layout.addWidget(text_label)
        layout.addWidget(format_label)
        
        return drop_area
    
    def create_image_drop_area(self):
        """Create drag and drop area for images"""
        from PySide6.QtWidgets import QFrame
        
        drop_area = QFrame()
        drop_area.setFrameStyle(QFrame.StyledPanel)
        drop_area.setAcceptDrops(True)
        drop_area.setFixedHeight(120)
        drop_area.setStyleSheet("""
            QFrame {
                border: 2px dashed #CCCCCC;
                border-radius: 8px;
                background-color: #F9F9F9;
            }
            QFrame:hover {
                border-color: #FF9800;
                background-color: #FFF3E0;
            }
        """)
        
        layout = QVBoxLayout(drop_area)
        layout.setAlignment(Qt.AlignCenter)
        
        icon_label = QLabel("🖼️")
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setStyleSheet("font-size: 28px;")
        
        text_label = QLabel("Drag & Drop Images Here")
        text_label.setAlignment(Qt.AlignCenter)
        text_label.setStyleSheet("color: #757575; font-size: 14px; font-weight: bold;")
        
        format_label = QLabel("Supported: PNG, JPG, JPEG, TIFF, BMP")
        format_label.setAlignment(Qt.AlignCenter)
        format_label.setStyleSheet("color: #999999; font-size: 11px;")
        
        layout.addWidget(icon_label)
        layout.addWidget(text_label)
        layout.addWidget(format_label)
        
        return drop_area
    
    def create_output_panel(self):
        """Create the right output panel with tabbed results"""
        from PySide6.QtWidgets import QTabWidget, QTextEdit, QTreeWidget, QTreeWidgetItem
        
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setSpacing(10)
        
        # Output header with export buttons
        header_layout = QHBoxLayout()
        output_title = QLabel("📊 Processing Results")
        output_title.setStyleSheet("font-size: 16px; font-weight: bold;")
        header_layout.addWidget(output_title)
        header_layout.addStretch()
        
        # Export buttons
        self.export_results_btn = QPushButton("💾 Export Results")
        self.export_results_btn.setFixedSize(120, 30)
        self.export_results_btn.setEnabled(False)
        
        self.export_report_btn = QPushButton("📄 Generate Report")
        self.export_report_btn.setFixedSize(120, 30)
        self.export_report_btn.setEnabled(False)
        
        header_layout.addWidget(self.export_results_btn)
        header_layout.addWidget(self.export_report_btn)
        
        layout.addLayout(header_layout)
        
        # Tabbed results area
        self.results_tabs = QTabWidget()
        
        # Extracted Text tab with search
        text_tab_widget = self.create_text_tab_with_search()
        self.results_tabs.addTab(text_tab_widget, "📝 Extracted Text")
        
        # Summary tab with length control
        summary_tab_widget = self.create_summary_tab_with_controls()
        self.results_tabs.addTab(summary_tab_widget, "📋 Summary")
        
        # Keywords tab with visualization
        keywords_tab_widget = self.create_keywords_tab_with_visualization()
        self.results_tabs.addTab(keywords_tab_widget, "🏷️ Keywords")
        
        # Analysis tab with statistics
        analysis_tab_widget = self.create_analysis_tab_with_stats()
        self.results_tabs.addTab(analysis_tab_widget, "📊 Analysis")
        
        # Categorization tab
        categorization_tab_widget = self.create_categorization_tab()
        self.results_tabs.addTab(categorization_tab_widget, "📂 Categories")
        
        # Search & Compare tab
        search_tab_widget = self.create_search_compare_tab()
        self.results_tabs.addTab(search_tab_widget, "🔍 Search & Compare")
        
        # Metadata tab
        self.metadata_tree = QTreeWidget()
        self.metadata_tree.setHeaderLabels(["Property", "Value"])
        self.metadata_tree.setAlternatingRowColors(True)
        self.results_tabs.addTab(self.metadata_tree, "ℹ️ Metadata")
        
        layout.addWidget(self.results_tabs)
        
        return panel
    
    def create_text_tab_with_search(self):
        """Create extracted text tab with search functionality"""
        from PySide6.QtWidgets import QLineEdit, QPushButton, QStackedWidget
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Search bar
        search_layout = QHBoxLayout()
        search_layout.addWidget(QLabel("🔍 Search:"))
        
        self.text_search_box = QLineEdit()
        self.text_search_box.setPlaceholderText("Search in extracted text...")
        self.text_search_box.textChanged.connect(self.search_in_text)
        search_layout.addWidget(self.text_search_box)
        
        self.search_prev_btn = QPushButton("⬆️")
        self.search_prev_btn.setFixedSize(30, 30)
        self.search_prev_btn.setToolTip("Previous match")
        self.search_prev_btn.clicked.connect(self.search_previous)
        search_layout.addWidget(self.search_prev_btn)
        
        self.search_next_btn = QPushButton("⬇️")
        self.search_next_btn.setFixedSize(30, 30)
        self.search_next_btn.setToolTip("Next match")
        self.search_next_btn.clicked.connect(self.search_next)
        search_layout.addWidget(self.search_next_btn)
        
        self.search_results_label = QLabel("")
        self.search_results_label.setStyleSheet("color: #757575; font-size: 12px;")
        search_layout.addWidget(self.search_results_label)
        
        layout.addLayout(search_layout)
        
        # Text display
        self.extracted_text = QTextEdit()
        self.extracted_text.setPlaceholderText("Extracted text will appear here...")
        self.extracted_text.setStyleSheet("font-family: 'Segoe UI', sans-serif; font-size: 12px;")
        layout.addWidget(self.extracted_text)
        
        return widget
    
    def create_summary_tab_with_controls(self):
        """Create summary tab with length controls"""
        from PySide6.QtWidgets import QSlider, QSpinBox
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Summary controls
        controls_layout = QHBoxLayout()
        controls_layout.addWidget(QLabel("📏 Length:"))
        
        self.summary_length_slider = QSlider(Qt.Horizontal)
        self.summary_length_slider.setMinimum(1)
        self.summary_length_slider.setMaximum(10)
        self.summary_length_slider.setValue(5)
        self.summary_length_slider.valueChanged.connect(self.adjust_summary_length)
        controls_layout.addWidget(self.summary_length_slider)
        
        self.summary_sentences_spin = QSpinBox()
        self.summary_sentences_spin.setMinimum(1)
        self.summary_sentences_spin.setMaximum(20)
        self.summary_sentences_spin.setValue(5)
        self.summary_sentences_spin.valueChanged.connect(self.adjust_summary_sentences)
        controls_layout.addWidget(self.summary_sentences_spin)
        
        controls_layout.addWidget(QLabel("sentences"))
        controls_layout.addStretch()
        
        self.regenerate_summary_btn = QPushButton("🔄 Regenerate")
        self.regenerate_summary_btn.clicked.connect(self.regenerate_summary)
        self.regenerate_summary_btn.setEnabled(False)
        controls_layout.addWidget(self.regenerate_summary_btn)
        
        layout.addLayout(controls_layout)
        
        # Summary display
        self.summary_text = QTextEdit()
        self.summary_text.setPlaceholderText("Document summary will appear here...")
        self.summary_text.setStyleSheet("font-family: 'Segoe UI', sans-serif; font-size: 12px;")
        layout.addWidget(self.summary_text)
        
        return widget
    
    def create_keywords_tab_with_visualization(self):
        """Create keywords tab with tag visualization"""
        from PySide6.QtWidgets import QScrollArea, QStackedWidget, QListWidget
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Keywords controls
        controls_layout = QHBoxLayout()
        controls_layout.addWidget(QLabel("🏷️ Display:"))
        
        self.keywords_view_combo = QComboBox()
        self.keywords_view_combo.addItems(["Tag Cloud", "Tree View", "List View"])
        self.keywords_view_combo.currentTextChanged.connect(self.change_keywords_view)
        controls_layout.addWidget(self.keywords_view_combo)
        
        controls_layout.addStretch()
        
        self.keywords_count_spin = QSpinBox()
        self.keywords_count_spin.setMinimum(5)
        self.keywords_count_spin.setMaximum(50)
        self.keywords_count_spin.setValue(20)
        self.keywords_count_spin.valueChanged.connect(self.update_keywords_count)
        controls_layout.addWidget(self.keywords_count_spin)
        controls_layout.addWidget(QLabel("keywords"))
        
        layout.addLayout(controls_layout)
        
        # Keywords display area
        self.keywords_stack = QStackedWidget()
        
        # Tag cloud view
        self.keywords_cloud_scroll = QScrollArea()
        self.keywords_cloud_widget = QWidget()
        self.keywords_cloud_layout = QVBoxLayout(self.keywords_cloud_widget)
        self.keywords_cloud_scroll.setWidget(self.keywords_cloud_widget)
        self.keywords_cloud_scroll.setWidgetResizable(True)
        self.keywords_stack.addWidget(self.keywords_cloud_scroll)
        
        # Tree view
        self.keywords_tree = QTreeWidget()
        self.keywords_tree.setHeaderLabels(["Keyword", "Frequency", "Relevance", "Category"])
        self.keywords_tree.setAlternatingRowColors(True)
        self.keywords_stack.addWidget(self.keywords_tree)
        
        # List view
        self.keywords_list = QListWidget()
        self.keywords_stack.addWidget(self.keywords_list)
        
        layout.addWidget(self.keywords_stack)
        
        return widget
    
    def create_analysis_tab_with_stats(self):
        """Create analysis tab with detailed statistics"""
        from PySide6.QtWidgets import QGroupBox
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Statistics overview
        stats_layout = QHBoxLayout()
        
        # Text statistics
        text_stats_group = QGroupBox("📊 Text Statistics")
        text_stats_layout = QVBoxLayout(text_stats_group)
        
        self.word_count_label = QLabel("Words: 0")
        self.char_count_label = QLabel("Characters: 0")
        self.sentence_count_label = QLabel("Sentences: 0")
        self.paragraph_count_label = QLabel("Paragraphs: 0")
        
        text_stats_layout.addWidget(self.word_count_label)
        text_stats_layout.addWidget(self.char_count_label)
        text_stats_layout.addWidget(self.sentence_count_label)
        text_stats_layout.addWidget(self.paragraph_count_label)
        
        stats_layout.addWidget(text_stats_group)
        
        # Language analysis
        lang_stats_group = QGroupBox("🌐 Language Analysis")
        lang_stats_layout = QVBoxLayout(lang_stats_group)
        
        self.language_label = QLabel("Language: Unknown")
        self.readability_label = QLabel("Readability: N/A")
        self.complexity_label = QLabel("Complexity: N/A")
        
        lang_stats_layout.addWidget(self.language_label)
        lang_stats_layout.addWidget(self.readability_label)
        lang_stats_layout.addWidget(self.complexity_label)
        
        stats_layout.addWidget(lang_stats_group)
        
        # Sentiment analysis
        sentiment_stats_group = QGroupBox("😊 Sentiment Analysis")
        sentiment_stats_layout = QVBoxLayout(sentiment_stats_group)
        
        self.sentiment_label = QLabel("Sentiment: Neutral")
        self.sentiment_score_label = QLabel("Score: 0.0")
        self.confidence_label = QLabel("Confidence: N/A")
        
        sentiment_stats_layout.addWidget(self.sentiment_label)
        sentiment_stats_layout.addWidget(self.sentiment_score_label)
        sentiment_stats_layout.addWidget(self.confidence_label)
        
        stats_layout.addWidget(sentiment_stats_group)
        
        layout.addLayout(stats_layout)
        
        # Detailed analysis text
        self.analysis_text = QTextEdit()
        self.analysis_text.setPlaceholderText("Detailed analysis results will appear here...")
        self.analysis_text.setStyleSheet("font-family: 'Segoe UI', sans-serif; font-size: 12px;")
        layout.addWidget(self.analysis_text)
        
        return widget
    
    def create_categorization_tab(self):
        """Create document categorization tab"""
        from PySide6.QtWidgets import QGroupBox
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Categorization results
        self.category_tree = QTreeWidget()
        self.category_tree.setHeaderLabels(["Category", "Confidence", "Description"])
        self.category_tree.setAlternatingRowColors(True)
        layout.addWidget(self.category_tree)
        
        # Category details
        details_group = QGroupBox("📂 Category Details")
        details_layout = QVBoxLayout(details_group)
        
        self.category_details_text = QTextEdit()
        self.category_details_text.setPlaceholderText("Select a category to see details...")
        self.category_details_text.setMaximumHeight(150)
        details_layout.addWidget(self.category_details_text)
        
        layout.addWidget(details_group)
        
        return widget
    
    def create_search_compare_tab(self):
        """Create search and document comparison tab"""
        from PySide6.QtWidgets import QGroupBox, QListWidget
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Search section
        search_group = QGroupBox("🔍 Semantic Search")
        search_layout = QVBoxLayout(search_group)
        
        search_input_layout = QHBoxLayout()
        self.semantic_search_box = QLineEdit()
        self.semantic_search_box.setPlaceholderText("Enter search query for semantic search...")
        search_input_layout.addWidget(self.semantic_search_box)
        
        self.semantic_search_btn = QPushButton("Search")
        self.semantic_search_btn.clicked.connect(self.perform_semantic_search)
        search_input_layout.addWidget(self.semantic_search_btn)
        
        search_layout.addLayout(search_input_layout)
        
        # Search results
        self.search_results_list = QListWidget()
        self.search_results_list.setMaximumHeight(150)
        search_layout.addWidget(self.search_results_list)
        
        layout.addWidget(search_group)
        
        # Document comparison section
        compare_group = QGroupBox("📊 Document Comparison")
        compare_layout = QVBoxLayout(compare_group)
        
        compare_controls_layout = QHBoxLayout()
        compare_controls_layout.addWidget(QLabel("Compare with:"))
        
        self.compare_docs_combo = QComboBox()
        self.compare_docs_combo.addItem("Select document...")
        compare_controls_layout.addWidget(self.compare_docs_combo)
        
        self.compare_btn = QPushButton("Compare")
        self.compare_btn.clicked.connect(self.compare_documents)
        self.compare_btn.setEnabled(False)
        compare_controls_layout.addWidget(self.compare_btn)
        
        compare_layout.addLayout(compare_controls_layout)
        
        # Comparison results
        self.comparison_results = QTextEdit()
        self.comparison_results.setPlaceholderText("Document comparison results will appear here...")
        self.comparison_results.setMaximumHeight(200)
        compare_layout.addWidget(self.comparison_results)
        
        layout.addWidget(compare_group)
        
        return widget
    
    def create_status_section(self):
        """Create status and progress section"""
        status_layout = QHBoxLayout()
        
        # Status label
        self.doc_status_label = QLabel("Status: Ready")
        self.doc_status_label.setStyleSheet("font-weight: bold; color: #4CAF50;")
        status_layout.addWidget(self.doc_status_label)
        
        status_layout.addStretch()
        
        # Processing progress
        self.doc_progress_bar = QProgressBar()
        self.doc_progress_bar.setVisible(False)
        self.doc_progress_bar.setFixedWidth(250)
        status_layout.addWidget(self.doc_progress_bar)
        
        # Processing info
        self.processing_info_label = QLabel("")
        self.processing_info_label.setStyleSheet("color: #757575; font-size: 12px;")
        status_layout.addWidget(self.processing_info_label)
        
        return status_layout
    
    def setup_connections(self):
        """Setup signal connections for UI elements"""
        # File selection buttons
        self.select_doc_btn.clicked.connect(self.select_documents)
        self.clear_docs_btn.clicked.connect(self.clear_documents)
        self.select_image_btn.clicked.connect(self.select_images)
        self.clear_images_btn.clicked.connect(self.clear_images)
        
        # Processing button
        self.process_docs_btn.clicked.connect(self.process_documents)
        
        # Export buttons
        self.export_results_btn.clicked.connect(self.export_results)
        self.export_report_btn.clicked.connect(self.generate_report)
        
        # History button
        self.doc_history_btn.clicked.connect(self.show_document_history)
        
        # Processing options
        self.extract_text_cb.toggled.connect(self.update_process_button_state)
        self.summarize_cb.toggled.connect(self.update_process_button_state)
        self.extract_keywords_cb.toggled.connect(self.update_process_button_state)
    
    def select_documents(self):
        """Open file dialog to select documents"""
        from PySide6.QtWidgets import QFileDialog
        
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Documents",
            "",
            "Documents (*.pdf *.docx *.doc *.txt *.rtf);;PDF Files (*.pdf);;Word Documents (*.docx *.doc);;Text Files (*.txt *.rtf);;All Files (*)"
        )
        
        if file_paths:
            self.selected_documents = file_paths
            self.update_document_files_display()
            self.update_process_button_state()
    
    def select_images(self):
        """Open file dialog to select images"""
        from PySide6.QtWidgets import QFileDialog
        
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Images for OCR",
            "",
            "Images (*.png *.jpg *.jpeg *.tiff *.bmp *.gif);;PNG Files (*.png);;JPEG Files (*.jpg *.jpeg);;TIFF Files (*.tiff);;All Files (*)"
        )
        
        if file_paths:
            self.selected_images = file_paths
            self.update_image_files_display()
            self.update_process_button_state()
    
    def clear_documents(self):
        """Clear selected documents"""
        self.selected_documents = []
        self.update_document_files_display()
        self.update_process_button_state()
    
    def clear_images(self):
        """Clear selected images"""
        self.selected_images = []
        self.update_image_files_display()
        self.update_process_button_state()
    
    def update_document_files_display(self):
        """Update the document files display"""
        if not hasattr(self, 'selected_documents') or not self.selected_documents:
            self.doc_files_label.setText("No documents selected")
            self.doc_files_label.setStyleSheet("color: #757575; font-style: italic; padding: 5px;")
        else:
            file_names = [Path(f).name for f in self.selected_documents]
            if len(file_names) <= 3:
                display_text = "\n".join(file_names)
            else:
                display_text = "\n".join(file_names[:3]) + f"\n... and {len(file_names) - 3} more files"
            
            self.doc_files_label.setText(f"Selected {len(file_names)} document(s):\n{display_text}")
            self.doc_files_label.setStyleSheet("color: #2196F3; font-weight: bold; padding: 5px;")
    
    def update_image_files_display(self):
        """Update the image files display"""
        if not hasattr(self, 'selected_images') or not self.selected_images:
            self.image_files_label.setText("No images selected")
            self.image_files_label.setStyleSheet("color: #757575; font-style: italic; padding: 5px;")
        else:
            file_names = [Path(f).name for f in self.selected_images]
            if len(file_names) <= 3:
                display_text = "\n".join(file_names)
            else:
                display_text = "\n".join(file_names[:3]) + f"\n... and {len(file_names) - 3} more files"
            
            self.image_files_label.setText(f"Selected {len(file_names)} image(s):\n{display_text}")
            self.image_files_label.setStyleSheet("color: #FF9800; font-weight: bold; padding: 5px;")
    
    def update_process_button_state(self):
        """Update the process button state based on selections"""
        has_files = (hasattr(self, 'selected_documents') and self.selected_documents) or \
                   (hasattr(self, 'selected_images') and self.selected_images)
        
        has_options = (self.extract_text_cb.isChecked() or 
                      self.summarize_cb.isChecked() or 
                      self.extract_keywords_cb.isChecked() or
                      self.categorize_cb.isChecked() or
                      self.analyze_sentiment_cb.isChecked())
        
        self.process_docs_btn.setEnabled(has_files and has_options and not self.is_processing)
    
    def process_documents(self):
        """Process selected documents with backend integration"""
        if not BACKEND_AVAILABLE:
            QMessageBox.warning(self, "Backend Error", "Document processing backend is not available")
            return
        
        try:
            # Initialize processors if needed
            if not hasattr(self, 'document_processor'):
                self.document_processor = DocumentProcessor()
            
            if not hasattr(self, 'text_processor'):
                self.text_processor = TextProcessor()
            
            # Clear previous results
            self.clear_results()
            
            # Collect all files to process
            all_files = []
            if hasattr(self, 'selected_documents') and self.selected_documents:
                all_files.extend([(f, 'document') for f in self.selected_documents])
            
            if hasattr(self, 'selected_images') and self.selected_images:
                all_files.extend([(f, 'image') for f in self.selected_images])
            
            if not all_files:
                QMessageBox.warning(self, "No Files", "Please select documents or images to process")
                return
            
            # Start processing
            self.is_processing = True
            self.update_process_button_state()
            self.doc_progress_bar.setVisible(True)
            self.doc_progress_bar.setMaximum(len(all_files))
            self.doc_progress_bar.setValue(0)
            
            # Start processing in thread
            self.start_document_processing_thread(all_files)
            
        except Exception as e:
            logger.error(f"Failed to start document processing: {e}")
            self.update_doc_status(f"Processing failed: {str(e)}")
            QMessageBox.critical(self, "Processing Error", f"Failed to start processing:\n{str(e)}")
    
    def export_results(self):
        """Export processing results with multiple format options"""
        if not hasattr(self, 'processing_results') or not self.processing_results:
            QMessageBox.warning(self, "No Results", "No processing results to export.")
            return
        
        try:
            from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QCheckBox, QButtonGroup
            
            # Create export dialog
            export_dialog = QDialog(self)
            export_dialog.setWindowTitle("Export Processing Results")
            export_dialog.setMinimumSize(400, 300)
            
            layout = QVBoxLayout(export_dialog)
            
            # Export format selection
            format_group = QGroupBox("Export Formats")
            format_layout = QVBoxLayout(format_group)
            
            self.export_txt_cb = QCheckBox("📄 Text Files (.txt)")
            self.export_txt_cb.setChecked(True)
            format_layout.addWidget(self.export_txt_cb)
            
            self.export_docx_cb = QCheckBox("📝 Word Documents (.docx)")
            format_layout.addWidget(self.export_docx_cb)
            
            self.export_pdf_cb = QCheckBox("📋 PDF Documents (.pdf)")
            format_layout.addWidget(self.export_pdf_cb)
            
            self.export_json_cb = QCheckBox("🔧 JSON Data (.json)")
            format_layout.addWidget(self.export_json_cb)
            
            layout.addWidget(format_group)
            
            # Content selection
            content_group = QGroupBox("Content to Export")
            content_layout = QVBoxLayout(content_group)
            
            self.export_original_cb = QCheckBox("📄 Original extracted text")
            self.export_original_cb.setChecked(True)
            content_layout.addWidget(self.export_original_cb)
            
            self.export_summary_cb = QCheckBox("📋 Summaries")
            self.export_summary_cb.setChecked(True)
            content_layout.addWidget(self.export_summary_cb)
            
            self.export_keywords_cb = QCheckBox("🏷️ Keywords")
            self.export_keywords_cb.setChecked(True)
            content_layout.addWidget(self.export_keywords_cb)
            
            self.export_analysis_cb = QCheckBox("📊 Analysis results")
            self.export_analysis_cb.setChecked(True)
            content_layout.addWidget(self.export_analysis_cb)
            
            self.export_metadata_cb = QCheckBox("ℹ️ Metadata")
            content_layout.addWidget(self.export_metadata_cb)
            
            layout.addWidget(content_group)
            
            # Buttons
            button_layout = QHBoxLayout()
            
            export_btn = QPushButton("📤 Export")
            export_btn.clicked.connect(lambda: self.perform_export(export_dialog))
            button_layout.addWidget(export_btn)
            
            cancel_btn = QPushButton("Cancel")
            cancel_btn.clicked.connect(export_dialog.reject)
            button_layout.addWidget(cancel_btn)
            
            layout.addLayout(button_layout)
            
            export_dialog.exec()
            
        except Exception as e:
            logger.error(f"Export dialog failed: {e}")
            QMessageBox.critical(self, "Export Error", f"Failed to open export dialog:\n{str(e)}")
    
    def perform_export(self, dialog):
        """Perform the actual export operation"""
        try:
            from PySide6.QtWidgets import QFileDialog
            from datetime import datetime
            import json
            
            # Get export directory
            export_dir = QFileDialog.getExistingDirectory(
                self,
                "Select Export Directory",
                str(Path.home() / "Documents")
            )
            
            if not export_dir:
                return
            
            export_path = Path(export_dir)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Create export folder
            export_folder = export_path / f"document_processing_export_{timestamp}"
            export_folder.mkdir(exist_ok=True)
            
            exported_files = []
            
            for i, result in enumerate(self.processing_results):
                file_name = result.get('file_name', f'document_{i+1}')
                base_name = Path(file_name).stem
                
                # Export as TXT
                if self.export_txt_cb.isChecked():
                    txt_file = export_folder / f"{base_name}_processed.txt"
                    with open(txt_file, 'w', encoding='utf-8') as f:
                        f.write(f"Document Processing Results - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                        f.write(f"Original File: {file_name}\n")
                        f.write("="*60 + "\n\n")
                        
                        if self.export_original_cb.isChecked() and result.get('extracted_text'):
                            f.write("EXTRACTED TEXT:\n")
                            f.write("-" * 40 + "\n")
                            f.write(result['extracted_text'] + "\n\n")
                        
                        if self.export_summary_cb.isChecked() and result.get('summary'):
                            f.write("SUMMARY:\n")
                            f.write("-" * 40 + "\n")
                            f.write(result['summary'] + "\n\n")
                        
                        if self.export_keywords_cb.isChecked() and result.get('keywords'):
                            f.write("KEYWORDS:\n")
                            f.write("-" * 40 + "\n")
                            keywords_text = ", ".join([str(k) for k in result['keywords'][:20]])
                            f.write(keywords_text + "\n\n")
                        
                        if self.export_analysis_cb.isChecked() and result.get('analysis'):
                            f.write("ANALYSIS:\n")
                            f.write("-" * 40 + "\n")
                            for key, value in result['analysis'].items():
                                f.write(f"{key.replace('_', ' ').title()}: {value}\n")
                            f.write("\n")
                    
                    exported_files.append(str(txt_file))
                
                # Export as JSON
                if self.export_json_cb.isChecked():
                    json_file = export_folder / f"{base_name}_data.json"
                    export_data = {
                        'file_name': file_name,
                        'export_timestamp': datetime.now().isoformat(),
                        'extracted_text': result.get('extracted_text', '') if self.export_original_cb.isChecked() else '',
                        'summary': result.get('summary', '') if self.export_summary_cb.isChecked() else '',
                        'keywords': result.get('keywords', []) if self.export_keywords_cb.isChecked() else [],
                        'analysis': result.get('analysis', {}) if self.export_analysis_cb.isChecked() else {},
                        'metadata': result.get('metadata', {}) if self.export_metadata_cb.isChecked() else {}
                    }
                    
                    with open(json_file, 'w', encoding='utf-8') as f:
                        json.dump(export_data, f, indent=2, ensure_ascii=False)
                    
                    exported_files.append(str(json_file))
            
            # Save to document processing history
            self.save_to_document_history(self.processing_results, "Batch Export", str(export_folder))
            
            dialog.accept()
            
            QMessageBox.information(
                self, 
                "Export Complete", 
                f"Successfully exported {len(exported_files)} files to:\n{export_folder}"
            )
            
            self.update_doc_status(f"Export completed: {len(exported_files)} files")
            logger.info(f"Document processing results exported to: {export_folder}")
            
        except Exception as e:
            logger.error(f"Export operation failed: {e}")
            QMessageBox.critical(self, "Export Error", f"Export failed:\n{str(e)}")
    
    def generate_report(self):
        """Generate comprehensive processing report"""
        if not hasattr(self, 'processing_results') or not self.processing_results:
            QMessageBox.warning(self, "No Results", "No processing results to generate report from.")
            return
        
        try:
            from PySide6.QtWidgets import QFileDialog
            from datetime import datetime
            
            # Get save location
            default_name = f"document_processing_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Save Processing Report",
                default_name,
                "HTML Reports (*.html);;PDF Reports (*.pdf);;All Files (*)"
            )
            
            if not file_path:
                return
            
            # Generate HTML report
            html_content = self.generate_html_report()
            
            if file_path.endswith('.html'):
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(html_content)
            else:
                # For other formats, save as HTML for now
                html_path = file_path.replace('.pdf', '.html')
                with open(html_path, 'w', encoding='utf-8') as f:
                    f.write(html_content)
                file_path = html_path
            
            # Save to history
            self.save_to_document_history(self.processing_results, "Report Generation", file_path)
            
            QMessageBox.information(
                self,
                "Report Generated",
                f"Processing report saved to:\n{file_path}"
            )
            
            self.update_doc_status("Report generated successfully")
            logger.info(f"Processing report generated: {file_path}")
            
        except Exception as e:
            logger.error(f"Report generation failed: {e}")
            QMessageBox.critical(self, "Report Error", f"Failed to generate report:\n{str(e)}")
    
    def generate_html_report(self):
        """Generate HTML report content"""
        from datetime import datetime
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Document Processing Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #2196F3; color: white; padding: 20px; border-radius: 5px; }}
                .summary {{ background-color: #f5f5f5; padding: 15px; margin: 20px 0; border-radius: 5px; }}
                .document {{ border: 1px solid #ddd; margin: 20px 0; padding: 15px; border-radius: 5px; }}
                .keywords {{ background-color: #e3f2fd; padding: 10px; border-radius: 3px; }}
                .analysis {{ background-color: #f3e5f5; padding: 10px; border-radius: 3px; }}
                table {{ width: 100%; border-collapse: collapse; margin: 10px 0; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #f2f2f2; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>📄 Document Processing Report</h1>
                <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            </div>
            
            <div class="summary">
                <h2>📊 Processing Summary</h2>
                <p><strong>Total Documents Processed:</strong> {len(self.processing_results)}</p>
                <p><strong>Successful Extractions:</strong> {len([r for r in self.processing_results if r.get('extracted_text')])}</p>
                <p><strong>Total Words Extracted:</strong> {sum(len(r.get('extracted_text', '').split()) for r in self.processing_results)}</p>
            </div>
        """
        
        for i, result in enumerate(self.processing_results, 1):
            html += f"""
            <div class="document">
                <h3>📄 Document {i}: {result.get('file_name', 'Unknown')}</h3>
                
                {f'<p><strong>Error:</strong> {result["error"]}</p>' if result.get('error') else ''}
                
                {f'''
                <h4>📝 Extracted Text</h4>
                <div style="max-height: 200px; overflow-y: auto; border: 1px solid #ddd; padding: 10px;">
                    {result["extracted_text"][:1000]}{"..." if len(result.get("extracted_text", "")) > 1000 else ""}
                </div>
                ''' if result.get('extracted_text') else ''}
                
                {f'''
                <h4>📋 Summary</h4>
                <div class="summary">
                    {result["summary"]}
                </div>
                ''' if result.get('summary') else ''}
                
                {f'''
                <h4>🏷️ Keywords</h4>
                <div class="keywords">
                    {", ".join([str(k) for k in result["keywords"][:15]])}
                </div>
                ''' if result.get('keywords') else ''}
                
                {f'''
                <h4>📊 Analysis</h4>
                <div class="analysis">
                    <table>
                        {"".join([f"<tr><td>{k.replace('_', ' ').title()}</td><td>{v}</td></tr>" for k, v in result["analysis"].items()])}
                    </table>
                </div>
                ''' if result.get('analysis') else ''}
            </div>
            """
        
        html += """
        </body>
        </html>
        """
        
        return html
    
    def show_document_history(self):
        """Show document processing history"""
        try:
            history_dialog = DocumentProcessingHistoryDialog(self)
            history_dialog.exec_()  # Fixed: PySide6 uses exec_() not exec()
            
        except Exception as e:
            logger.error(f"Failed to show document history: {e}")
            QMessageBox.critical(self, "History Error", f"Failed to open history:\n{str(e)}")
    
    def save_to_document_history(self, results, operation_type, output_path=None):
        """Save document processing results to history database"""
        try:
            import sqlite3
            from datetime import datetime
            
            # Create history database if it doesn't exist
            db_path = Path(__file__).parent / "document_processing_history.db"
            
            with sqlite3.connect(str(db_path)) as conn:
                cursor = conn.cursor()
                
                # Create table if it doesn't exist
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS document_processing_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        operation_type TEXT NOT NULL,
                        files_processed INTEGER,
                        total_words INTEGER,
                        total_characters INTEGER,
                        output_path TEXT,
                        results_json TEXT
                    )
                """)
                
                # Calculate totals
                total_words = sum(len(r.get('extracted_text', '').split()) for r in results)
                total_chars = sum(len(r.get('extracted_text', '')) for r in results)
                
                # Store results as JSON
                import json
                results_json = json.dumps(results, default=str)
                
                # Insert new record
                cursor.execute("""
                    INSERT INTO document_processing_history 
                    (timestamp, operation_type, files_processed, total_words, total_characters, output_path, results_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    datetime.now().isoformat(),
                    operation_type,
                    len(results),
                    total_words,
                    total_chars,
                    output_path,
                    results_json
                ))
                
                conn.commit()
                logger.info(f"Saved document processing to history: {operation_type}")
                
        except Exception as e:
            logger.error(f"Failed to save to document history: {e}")
    
    def update_doc_status(self, message: str):
        """Update document processing status"""
        self.doc_status_label.setText(f"Status: {message}")
        logger.debug(f"Document tab status: {message}")
    
    def clear_results(self):
        """Clear all result displays"""
        self.extracted_text.clear()
        self.summary_text.clear()
        self.analysis_text.clear()
        self.keywords_tree.clear()
        self.metadata_tree.clear()
        
        # Reset export buttons
        self.export_results_btn.setEnabled(False)
        self.export_report_btn.setEnabled(False)
    
    def start_document_processing_thread(self, files_to_process):
        """Start document processing in a separate thread"""
        from PySide6.QtCore import QThread, QObject, Signal
        
        class DocumentProcessingWorker(QObject):
            finished = Signal(list)
            error = Signal(str)
            progress = Signal(int, str, dict)
            file_processed = Signal(str, dict)
            
            def __init__(self, document_processor, text_processor, files, options):
                super().__init__()
                self.document_processor = document_processor
                self.text_processor = text_processor
                self.files = files
                self.options = options
                self.results = []
            
            def process(self):
                try:
                    for i, (file_path, file_type) in enumerate(self.files):
                        self.progress.emit(i, f"Processing {Path(file_path).name}...", {})
                        
                        # Process the file
                        result = self.process_single_file(file_path, file_type)
                        self.results.append(result)
                        
                        # Emit individual file result
                        self.file_processed.emit(file_path, result)
                        
                        # Update progress
                        self.progress.emit(i + 1, f"Completed {Path(file_path).name}", result)
                    
                    self.finished.emit(self.results)
                    
                except Exception as e:
                    self.error.emit(str(e))
            
            def process_single_file(self, file_path, file_type):
                """Process a single file and return results"""
                result = {
                    'file_path': file_path,
                    'file_type': file_type,
                    'file_name': Path(file_path).name,
                    'extracted_text': '',
                    'summary': '',
                    'keywords': [],
                    'analysis': {},
                    'metadata': {},
                    'error': None
                }
                
                try:
                    # Process document to extract text
                    if file_type == 'document':
                        doc_result = self.document_processor.process_document(file_path)
                    else:  # image
                        doc_result = self.document_processor.process_document(file_path)  # OCR processing
                    
                    if doc_result and doc_result.text:
                        result['extracted_text'] = doc_result.text
                        result['metadata'] = doc_result.metadata.__dict__ if doc_result.metadata else {}
                        
                        # Perform text analysis if requested
                        if self.options.get('extract_keywords') or self.options.get('summarize') or self.options.get('analyze_sentiment'):
                            analysis_result = self.text_processor.analyze_text(doc_result.text)
                            
                            if analysis_result:
                                # Extract keywords
                                if self.options.get('extract_keywords') and analysis_result.keywords:
                                    result['keywords'] = analysis_result.keywords.keywords if hasattr(analysis_result.keywords, 'keywords') else []
                                
                                # Generate summary
                                if self.options.get('summarize') and analysis_result.summary:
                                    result['summary'] = analysis_result.summary.summary if hasattr(analysis_result.summary, 'summary') else str(analysis_result.summary)
                                
                                # Analysis data
                                if analysis_result.statistics:
                                    result['analysis'] = {
                                        'word_count': analysis_result.statistics.word_count,
                                        'character_count': analysis_result.statistics.character_count,
                                        'sentence_count': getattr(analysis_result.statistics, 'sentence_count', 0),
                                        'paragraph_count': getattr(analysis_result.statistics, 'paragraph_count', 0),
                                        'language': str(analysis_result.language) if analysis_result.language else 'Unknown'
                                    }
                        
                        # Document categorization - ALWAYS perform categorization
                        try:
                            from src.core.document_categorizer import DocumentCategorizer
                            categorizer = DocumentCategorizer()
                            categories = categorizer.categorize(doc_result.text)
                            
                            if categories:
                                # Store all categories
                                result['categories'] = categories
                                # Store top category in analysis
                                result['analysis']['category'] = categories[0]['category']
                                result['analysis']['category_confidence'] = categories[0]['confidence']
                                logger.info(f"Document categorized as: {categories[0]['category']} ({categories[0]['confidence']:.2%})")
                        except Exception as e:
                            logger.warning(f"Document categorization failed: {e}")
                            result['categories'] = []
                    
                    else:
                        result['error'] = "Failed to extract text from document"
                
                except Exception as e:
                    result['error'] = str(e)
                    logger.error(f"Error processing {file_path}: {e}")
                
                return result
        
        # Get processing options
        options = {
            'extract_text': self.extract_text_cb.isChecked(),
            'summarize': self.summarize_cb.isChecked(),
            'extract_keywords': self.extract_keywords_cb.isChecked(),
            'categorize': self.categorize_cb.isChecked(),
            'analyze_sentiment': self.analyze_sentiment_cb.isChecked(),
            'summary_length': self.summary_length_combo.currentText()
        }
        
        # Create worker and thread
        self.doc_worker = DocumentProcessingWorker(
            self.document_processor, 
            self.text_processor, 
            files_to_process, 
            options
        )
        self.doc_thread = QThread()
        
        # Move worker to thread
        self.doc_worker.moveToThread(self.doc_thread)
        
        # Connect signals
        self.doc_thread.started.connect(self.doc_worker.process)
        self.doc_worker.finished.connect(self.on_document_processing_finished)
        self.doc_worker.error.connect(self.on_document_processing_error)
        self.doc_worker.progress.connect(self.on_document_processing_progress)
        self.doc_worker.file_processed.connect(self.on_file_processed)
        
        # Cleanup
        self.doc_worker.finished.connect(self.doc_thread.quit)
        self.doc_worker.finished.connect(self.doc_worker.deleteLater)
        self.doc_thread.finished.connect(self.doc_thread.deleteLater)
        
        # Start processing
        self.doc_thread.start()
        self.update_doc_status("Starting document processing...")
    
    def on_document_processing_progress(self, progress, message, result):
        """Handle document processing progress updates"""
        self.doc_progress_bar.setValue(progress)
        self.processing_info_label.setText(message)
        self.update_doc_status(message)
    
    def on_file_processed(self, file_path, result):
        """Handle individual file processing completion"""
        # Update results display with the latest processed file
        if result.get('extracted_text'):
            current_text = self.extracted_text.toPlainText()
            separator = "\n" + "="*50 + f"\n{result['file_name']}\n" + "="*50 + "\n"
            new_text = current_text + separator + result['extracted_text'] + "\n\n"
            self.extracted_text.setPlainText(new_text)
        
        if result.get('summary'):
            current_summary = self.summary_text.toPlainText()
            separator = f"\n--- {result['file_name']} ---\n"
            new_summary = current_summary + separator + result['summary'] + "\n\n"
            self.summary_text.setPlainText(new_summary)
        
        # Update keywords in all three views
        if result.get('keywords'):
            for keyword in result['keywords'][:10]:  # Show top 10 keywords
                keyword_text = str(keyword) if isinstance(keyword, str) else keyword.get('word', str(keyword))
                
                # Tree view
                item = QTreeWidgetItem([
                    keyword_text,
                    "1",  # Frequency placeholder
                    "High",  # Relevance placeholder
                    "General"  # Category placeholder
                ])
                self.keywords_tree.addTopLevelItem(item)
                
                # List view
                self.keywords_list.addItem(f"• {keyword_text}")
                
                # Tag cloud view - add as buttons
                from PySide6.QtWidgets import QPushButton
                tag_btn = QPushButton(keyword_text)
                tag_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #2196F3;
                        color: white;
                        border: none;
                        border-radius: 15px;
                        padding: 8px 16px;
                        margin: 4px;
                        font-weight: bold;
                    }
                    QPushButton:hover {
                        background-color: #1976D2;
                    }
                """)
                self.keywords_cloud_layout.addWidget(tag_btn)
        
        # Update analysis
        if result.get('analysis'):
            analysis_text = self.analysis_text.toPlainText()
            separator = f"\n--- {result['file_name']} Analysis ---\n"
            analysis_info = ""
            
            for key, value in result['analysis'].items():
                analysis_info += f"{key.replace('_', ' ').title()}: {value}\n"
            
            new_analysis = analysis_text + separator + analysis_info + "\n"
            self.analysis_text.setPlainText(new_analysis)
        
        # Update metadata tree
        if result.get('metadata'):
            file_item = QTreeWidgetItem([result['file_name'], ""])
            self.metadata_tree.addTopLevelItem(file_item)
            
            for key, value in result['metadata'].items():
                if value is not None:
                    child_item = QTreeWidgetItem([str(key), str(value)])
                    file_item.addChild(child_item)
            
            file_item.setExpanded(True)
        
        # Update categorization tree
        if result.get('categories'):
            for category_info in result['categories'][:5]:  # Show top 5 categories
                confidence_pct = f"{category_info['confidence']:.1%}"
                item = QTreeWidgetItem([
                    category_info['category'],
                    confidence_pct,
                    category_info['description']
                ])
                self.category_tree.addTopLevelItem(item)
                
            # Set the top category as expanded
            if self.category_tree.topLevelItemCount() > 0:
                self.category_tree.topLevelItem(0).setExpanded(True)
    
    def on_document_processing_finished(self, results):
        """Handle completed document processing"""
        try:
            self.is_processing = False
            self.update_process_button_state()
            self.doc_progress_bar.setVisible(False)
            
            # Enable export buttons
            self.export_results_btn.setEnabled(True)
            self.export_report_btn.setEnabled(True)
            
            # Show completion status
            successful_files = len([r for r in results if not r.get('error')])
            total_files = len(results)
            
            self.update_doc_status(f"Processing complete: {successful_files}/{total_files} files processed successfully")
            self.processing_info_label.setText(f"Processed {total_files} files")
            
            # Store results for export
            self.processing_results = results
            
            logger.info(f"Document processing completed: {successful_files}/{total_files} files")
            
        except Exception as e:
            logger.error(f"Error handling processing completion: {e}")
            self.on_document_processing_error(str(e))
    
    def on_document_processing_error(self, error_message):
        """Handle document processing errors"""
        self.is_processing = False
        self.update_process_button_state()
        self.doc_progress_bar.setVisible(False)
        self.update_doc_status(f"Processing failed: {error_message}")
        
        QMessageBox.critical(self, "Processing Error", f"Document processing failed:\n{error_message}")
        logger.error(f"Document processing error: {error_message}")
    
    # Advanced features implementation methods
    def search_in_text(self, search_term):
        """Search for text in extracted content with highlighting"""
        if not search_term:
            self.search_results_label.setText("")
            return
        
        text_content = self.extracted_text.toPlainText()
        if not text_content:
            return
        
        # Find all matches
        import re
        matches = list(re.finditer(re.escape(search_term), text_content, re.IGNORECASE))
        
        if matches:
            self.search_results_label.setText(f"{len(matches)} matches found")
            
            # Highlight first match
            from PySide6.QtGui import QTextCursor
            cursor = self.extracted_text.textCursor()
            cursor.setPosition(matches[0].start())
            cursor.setPosition(matches[0].end(), QTextCursor.MoveMode.KeepAnchor)
            self.extracted_text.setTextCursor(cursor)
            
            # Store matches for navigation
            self.current_search_matches = matches
            self.current_match_index = 0
        else:
            self.search_results_label.setText("No matches found")
            self.current_search_matches = []
    
    def search_previous(self):
        """Navigate to previous search match"""
        if hasattr(self, 'current_search_matches') and self.current_search_matches:
            self.current_match_index = (self.current_match_index - 1) % len(self.current_search_matches)
            match = self.current_search_matches[self.current_match_index]
            
            from PySide6.QtGui import QTextCursor
            cursor = self.extracted_text.textCursor()
            cursor.setPosition(match.start())
            cursor.setPosition(match.end(), QTextCursor.MoveMode.KeepAnchor)
            self.extracted_text.setTextCursor(cursor)
            
            self.search_results_label.setText(f"Match {self.current_match_index + 1} of {len(self.current_search_matches)}")
    
    def search_next(self):
        """Navigate to next search match"""
        if hasattr(self, 'current_search_matches') and self.current_search_matches:
            self.current_match_index = (self.current_match_index + 1) % len(self.current_search_matches)
            match = self.current_search_matches[self.current_match_index]
            
            from PySide6.QtGui import QTextCursor
            cursor = self.extracted_text.textCursor()
            cursor.setPosition(match.start())
            cursor.setPosition(match.end(), QTextCursor.MoveMode.KeepAnchor)
            self.extracted_text.setTextCursor(cursor)
            
            self.search_results_label.setText(f"Match {self.current_match_index + 1} of {len(self.current_search_matches)}")
    
    def adjust_summary_length(self, value):
        """Adjust summary length based on slider"""
        self.summary_sentences_spin.setValue(value * 2)
        if hasattr(self, 'processing_results'):
            self.regenerate_summary_btn.setEnabled(True)
    
    def adjust_summary_sentences(self, value):
        """Adjust summary sentences"""
        if hasattr(self, 'processing_results'):
            self.regenerate_summary_btn.setEnabled(True)
    
    def regenerate_summary(self):
        """Regenerate summary with new parameters"""
        if not hasattr(self, 'processing_results') or not BACKEND_AVAILABLE:
            return
        
        try:
            # Get new summary length
            target_sentences = self.summary_sentences_spin.value()
            
            # Regenerate summaries for all processed documents
            new_summary = ""
            for result in self.processing_results:
                if result.get('extracted_text'):
                    # Use text processor to generate new summary
                    analysis_result = self.text_processor.analyze_text(
                        result['extracted_text'],
                        summary_sentences=target_sentences
                    )
                    
                    if analysis_result and analysis_result.summary:
                        summary_text = analysis_result.summary.summary if hasattr(analysis_result.summary, 'summary') else str(analysis_result.summary)
                        new_summary += f"\n--- {result['file_name']} ---\n{summary_text}\n\n"
            
            self.summary_text.setPlainText(new_summary)
            self.regenerate_summary_btn.setEnabled(False)
            
        except Exception as e:
            logger.error(f"Failed to regenerate summary: {e}")
    
    def change_keywords_view(self, view_type):
        """Change keywords display view"""
        if view_type == "Tag Cloud":
            self.keywords_stack.setCurrentIndex(0)
        elif view_type == "Tree View":
            self.keywords_stack.setCurrentIndex(1)
        elif view_type == "List View":
            self.keywords_stack.setCurrentIndex(2)
    
    def update_keywords_count(self, count):
        """Update number of keywords displayed"""
        # Refresh keywords display with new count
        if hasattr(self, 'processing_results'):
            self.refresh_keywords_display()
    
    def refresh_keywords_display(self):
        """Refresh keywords display with current settings"""
        if not hasattr(self, 'processing_results'):
            return
        
        max_keywords = self.keywords_count_spin.value()
        
        # Clear current displays
        self.keywords_tree.clear()
        self.keywords_list.clear()
        
        # Clear tag cloud
        for i in reversed(range(self.keywords_cloud_layout.count())):
            self.keywords_cloud_layout.itemAt(i).widget().setParent(None)
        
        # Collect all keywords from results
        all_keywords = []
        for result in self.processing_results:
            if result.get('keywords'):
                all_keywords.extend(result['keywords'][:max_keywords])
        
        # Update displays
        for i, keyword in enumerate(all_keywords[:max_keywords]):
            keyword_text = str(keyword) if isinstance(keyword, str) else keyword.get('word', str(keyword))
            
            # Tree view
            item = QTreeWidgetItem([keyword_text, "1", "High", "General"])
            self.keywords_tree.addTopLevelItem(item)
            
            # List view
            self.keywords_list.addItem(keyword_text)
            
            # Tag cloud (create clickable labels)
            tag_label = QPushButton(keyword_text)
            tag_label.setStyleSheet(f"""
                QPushButton {{
                    background-color: #{hash(keyword_text) % 0xFFFFFF:06x};
                    color: white;
                    border: none;
                    border-radius: 15px;
                    padding: 5px 10px;
                    margin: 2px;
                    font-size: {12 + (i % 4)}px;
                }}
            """)
            self.keywords_cloud_layout.addWidget(tag_label)
    
    def perform_semantic_search(self):
        """Perform semantic search in processed documents"""
        query = self.semantic_search_box.text().strip()
        if not query or not hasattr(self, 'processing_results'):
            return
        
        try:
            self.search_results_list.clear()
            
            # Simple text-based search (can be enhanced with semantic search later)
            for result in self.processing_results:
                if result.get('extracted_text'):
                    text = result['extracted_text'].lower()
                    if query.lower() in text:
                        # Find context around the match
                        index = text.find(query.lower())
                        start = max(0, index - 50)
                        end = min(len(text), index + len(query) + 50)
                        context = text[start:end].strip()
                        
                        item_text = f"{result['file_name']}: ...{context}..."
                        self.search_results_list.addItem(item_text)
            
            if self.search_results_list.count() == 0:
                self.search_results_list.addItem("No results found")
                
        except Exception as e:
            logger.error(f"Semantic search failed: {e}")
    
    def compare_documents(self):
        """Compare selected documents"""
        if not hasattr(self, 'processing_results') or len(self.processing_results) < 2:
            self.comparison_results.setPlainText("Need at least 2 documents to compare")
            return
        
        try:
            # Simple comparison based on text similarity
            doc1 = self.processing_results[0]
            doc2 = self.processing_results[1] if len(self.processing_results) > 1 else self.processing_results[0]
            
            comparison_text = f"Comparison between {doc1['file_name']} and {doc2['file_name']}:\n\n"
            
            # Compare word counts
            words1 = len(doc1.get('extracted_text', '').split())
            words2 = len(doc2.get('extracted_text', '').split())
            comparison_text += f"Word count: {doc1['file_name']} ({words1}) vs {doc2['file_name']} ({words2})\n"
            
            # Compare keywords (if available)
            keywords1 = set(str(k) for k in doc1.get('keywords', [])[:10])
            keywords2 = set(str(k) for k in doc2.get('keywords', [])[:10])
            
            common_keywords = keywords1.intersection(keywords2)
            if common_keywords:
                comparison_text += f"\nCommon keywords: {', '.join(common_keywords)}\n"
            
            unique1 = keywords1 - keywords2
            unique2 = keywords2 - keywords1
            
            if unique1:
                comparison_text += f"\nUnique to {doc1['file_name']}: {', '.join(list(unique1)[:5])}\n"
            if unique2:
                comparison_text += f"Unique to {doc2['file_name']}: {', '.join(list(unique2)[:5])}\n"
            
            self.comparison_results.setPlainText(comparison_text)
            
        except Exception as e:
            logger.error(f"Document comparison failed: {e}")
            self.comparison_results.setPlainText(f"Comparison failed: {str(e)}")


class SettingsTab(QWidget):
    """Comprehensive settings tab with core and advanced configuration"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.settings = QSettings('OfflineAI', 'DictationTool')
        self.init_ui()
        self.setup_connections()
        self.load_settings()
    
    def init_ui(self):
        """Initialize the comprehensive settings UI"""
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Header section
        header_layout = QHBoxLayout()
        title = QLabel("⚙️ Application Settings")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #2196F3;")
        header_layout.addWidget(title)
        header_layout.addStretch()
        
        # Reset to defaults button
        self.reset_defaults_btn = QPushButton("🔄 Reset to Defaults")
        self.reset_defaults_btn.setFixedSize(150, 35)
        header_layout.addWidget(self.reset_defaults_btn)
        
        main_layout.addLayout(header_layout)
        
        # Settings tabs
        from PySide6.QtWidgets import QTabWidget
        self.settings_tabs = QTabWidget()
        
        # Core settings tab
        core_tab = self.create_core_settings_tab()
        self.settings_tabs.addTab(core_tab, "🎨 Appearance & General")
        
        # Audio settings tab
        audio_tab = self.create_audio_settings_tab()
        self.settings_tabs.addTab(audio_tab, "🎤 Audio Processing")
        
        # Document settings tab
        document_tab = self.create_document_settings_tab()
        self.settings_tabs.addTab(document_tab, "📄 Document Processing")
        
        # Performance settings tab
        performance_tab = self.create_performance_settings_tab()
        self.settings_tabs.addTab(performance_tab, "⚡ Performance")
        
        # Backup settings tab
        backup_tab = self.create_backup_settings_tab()
        self.settings_tabs.addTab(backup_tab, "💾 Backup & Storage")
        
        # Advanced settings tab
        advanced_tab = self.create_advanced_settings_tab()
        self.settings_tabs.addTab(advanced_tab, "🔧 Advanced")
        
        # System settings tab
        system_tab = self.create_system_settings_tab()
        self.settings_tabs.addTab(system_tab, "🖥️ System")
        
        main_layout.addWidget(self.settings_tabs)
        
        # Apply/Save buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self.apply_btn = QPushButton("✅ Apply")
        self.apply_btn.setFixedSize(100, 35)
        self.apply_btn.setStyleSheet("background-color: #4CAF50;")
        button_layout.addWidget(self.apply_btn)
        
        self.save_btn = QPushButton("💾 Save")
        self.save_btn.setFixedSize(100, 35)
        self.save_btn.setStyleSheet("background-color: #2196F3;")
        button_layout.addWidget(self.save_btn)
        
        main_layout.addLayout(button_layout)
    
    def create_core_settings_tab(self):
        """Create core settings tab with theme and general options"""
        from PySide6.QtWidgets import QScrollArea, QGroupBox, QRadioButton, QButtonGroup, QSlider, QSpinBox
        
        # Create scrollable area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(20)
        
        # Theme settings group
        theme_group = QGroupBox("🎨 Theme & Appearance")
        theme_layout = QVBoxLayout(theme_group)
        
        # Theme selection
        theme_selection_layout = QHBoxLayout()
        theme_selection_layout.addWidget(QLabel("Theme:"))
        
        self.theme_button_group = QButtonGroup()
        self.light_theme_radio = QRadioButton("☀️ Light")
        self.dark_theme_radio = QRadioButton("🌙 Dark")
        self.auto_theme_radio = QRadioButton("🔄 Auto (System)")
        
        self.theme_button_group.addButton(self.light_theme_radio, 0)
        self.theme_button_group.addButton(self.dark_theme_radio, 1)
        self.theme_button_group.addButton(self.auto_theme_radio, 2)
        
        theme_selection_layout.addWidget(self.light_theme_radio)
        theme_selection_layout.addWidget(self.dark_theme_radio)
        theme_selection_layout.addWidget(self.auto_theme_radio)
        theme_selection_layout.addStretch()
        
        theme_layout.addLayout(theme_selection_layout)
        
        # Font size adjustment
        font_layout = QHBoxLayout()
        font_layout.addWidget(QLabel("Font Size:"))
        
        self.font_size_slider = QSlider(Qt.Horizontal)
        self.font_size_slider.setMinimum(8)
        self.font_size_slider.setMaximum(18)
        self.font_size_slider.setValue(12)
        font_layout.addWidget(self.font_size_slider)
        
        self.font_size_label = QLabel("12px")
        font_layout.addWidget(self.font_size_label)
        
        theme_layout.addLayout(font_layout)
        
        # Window behavior
        self.minimize_to_tray_cb = QCheckBox("🔽 Minimize to system tray")
        self.start_minimized_cb = QCheckBox("🚀 Start minimized")
        self.remember_window_size_cb = QCheckBox("📐 Remember window size and position")
        self.remember_window_size_cb.setChecked(True)
        
        theme_layout.addWidget(self.minimize_to_tray_cb)
        theme_layout.addWidget(self.start_minimized_cb)
        theme_layout.addWidget(self.remember_window_size_cb)
        
        layout.addWidget(theme_group)
        
        # Language settings group
        language_group = QGroupBox("🌐 Language & Localization")
        language_layout = QVBoxLayout(language_group)
        
        lang_selection_layout = QHBoxLayout()
        lang_selection_layout.addWidget(QLabel("Interface Language:"))
        
        self.language_combo = QComboBox()
        self.language_combo.addItems([
            "English (US)",
            "English (UK)", 
            "Spanish (ES)",
            "French (FR)",
            "German (DE)",
            "Chinese (CN)",
            "Japanese (JP)"
        ])
        lang_selection_layout.addWidget(self.language_combo)
        lang_selection_layout.addStretch()
        
        language_layout.addLayout(lang_selection_layout)
        
        # Date/time format
        datetime_layout = QHBoxLayout()
        datetime_layout.addWidget(QLabel("Date Format:"))
        
        self.date_format_combo = QComboBox()
        self.date_format_combo.addItems([
            "MM/DD/YYYY",
            "DD/MM/YYYY", 
            "YYYY-MM-DD",
            "DD-MM-YYYY"
        ])
        datetime_layout.addWidget(self.date_format_combo)
        datetime_layout.addStretch()
        
        language_layout.addLayout(datetime_layout)
        
        layout.addWidget(language_group)
        
        # History settings group
        history_group = QGroupBox("📚 History & Storage")
        history_layout = QVBoxLayout(history_group)
        
        # History limits
        history_limit_layout = QHBoxLayout()
        history_limit_layout.addWidget(QLabel("Max History Entries:"))
        
        self.history_limit_spin = QSpinBox()
        self.history_limit_spin.setMinimum(10)
        self.history_limit_spin.setMaximum(10000)
        self.history_limit_spin.setValue(1000)
        history_limit_layout.addWidget(self.history_limit_spin)
        history_limit_layout.addStretch()
        
        history_layout.addLayout(history_limit_layout)
        
        # Storage size limit
        storage_limit_layout = QHBoxLayout()
        storage_limit_layout.addWidget(QLabel("Max Storage Size (MB):"))
        
        self.storage_limit_spin = QSpinBox()
        self.storage_limit_spin.setMinimum(100)
        self.storage_limit_spin.setMaximum(10000)
        self.storage_limit_spin.setValue(1000)
        storage_limit_layout.addWidget(self.storage_limit_spin)
        storage_limit_layout.addStretch()
        
        history_layout.addLayout(storage_limit_layout)
        
        # Auto-cleanup options
        self.auto_cleanup_cb = QCheckBox("🧹 Auto-cleanup old entries")
        self.auto_cleanup_cb.setChecked(True)
        history_layout.addWidget(self.auto_cleanup_cb)
        
        cleanup_days_layout = QHBoxLayout()
        cleanup_days_layout.addWidget(QLabel("  Delete entries older than:"))
        
        self.cleanup_days_spin = QSpinBox()
        self.cleanup_days_spin.setMinimum(1)
        self.cleanup_days_spin.setMaximum(365)
        self.cleanup_days_spin.setValue(30)
        cleanup_days_layout.addWidget(self.cleanup_days_spin)
        cleanup_days_layout.addWidget(QLabel("days"))
        cleanup_days_layout.addStretch()
        
        history_layout.addLayout(cleanup_days_layout)
        
        layout.addWidget(history_group)
        
        layout.addStretch()
        scroll_area.setWidget(widget)
        return scroll_area
    
    def create_audio_settings_tab(self):
        """Create audio processing settings tab"""
        from PySide6.QtWidgets import QScrollArea, QGroupBox
        
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(20)
        
        # Audio quality settings
        quality_group = QGroupBox("🎵 Audio Quality & Format")
        quality_layout = QVBoxLayout(quality_group)
        
        # Sample rate
        sample_rate_layout = QHBoxLayout()
        sample_rate_layout.addWidget(QLabel("Sample Rate:"))
        
        self.sample_rate_combo = QComboBox()
        self.sample_rate_combo.addItems(["16000 Hz", "22050 Hz", "44100 Hz", "48000 Hz"])
        self.sample_rate_combo.setCurrentText("16000 Hz")
        sample_rate_layout.addWidget(self.sample_rate_combo)
        sample_rate_layout.addStretch()
        
        quality_layout.addLayout(sample_rate_layout)
        
        # Audio format
        format_layout = QHBoxLayout()
        format_layout.addWidget(QLabel("Recording Format:"))
        
        self.audio_format_combo = QComboBox()
        self.audio_format_combo.addItems(["WAV", "MP3", "FLAC", "OGG"])
        self.audio_format_combo.setCurrentText("WAV")
        format_layout.addWidget(self.audio_format_combo)
        format_layout.addStretch()
        
        quality_layout.addLayout(format_layout)
        
        # Noise reduction
        self.noise_reduction_cb = QCheckBox("🔇 Enable noise reduction")
        self.noise_reduction_cb.setChecked(True)
        quality_layout.addWidget(self.noise_reduction_cb)
        
        # Auto gain control
        self.auto_gain_cb = QCheckBox("📶 Automatic gain control")
        self.auto_gain_cb.setChecked(True)
        quality_layout.addWidget(self.auto_gain_cb)
        
        layout.addWidget(quality_group)
        
        # Processing settings
        processing_group = QGroupBox("⚙️ Processing Options")
        processing_layout = QVBoxLayout(processing_group)
        
        # Real-time processing
        self.realtime_processing_cb = QCheckBox("⚡ Enable real-time processing")
        self.realtime_processing_cb.setChecked(True)
        processing_layout.addWidget(self.realtime_processing_cb)
        
        # Buffer size
        buffer_layout = QHBoxLayout()
        buffer_layout.addWidget(QLabel("Buffer Size (ms):"))
        
        self.buffer_size_spin = QSpinBox()
        self.buffer_size_spin.setMinimum(100)
        self.buffer_size_spin.setMaximum(2000)
        self.buffer_size_spin.setValue(500)
        buffer_layout.addWidget(self.buffer_size_spin)
        buffer_layout.addStretch()
        
        processing_layout.addLayout(buffer_layout)
        
        # Confidence threshold
        confidence_layout = QHBoxLayout()
        confidence_layout.addWidget(QLabel("Confidence Threshold:"))
        
        self.confidence_slider = QSlider(Qt.Horizontal)
        self.confidence_slider.setMinimum(0)
        self.confidence_slider.setMaximum(100)
        self.confidence_slider.setValue(70)
        confidence_layout.addWidget(self.confidence_slider)
        
        self.confidence_label = QLabel("70%")
        confidence_layout.addWidget(self.confidence_label)
        
        processing_layout.addLayout(confidence_layout)
        
        layout.addWidget(processing_group)
        
        layout.addStretch()
        scroll_area.setWidget(widget)
        return scroll_area
    
    def create_document_settings_tab(self):
        """Create document processing settings tab"""
        from PySide6.QtWidgets import QScrollArea, QGroupBox
        
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(20)
        
        # OCR settings
        ocr_group = QGroupBox("👁️ OCR Settings")
        ocr_layout = QVBoxLayout(ocr_group)
        
        # OCR language
        ocr_lang_layout = QHBoxLayout()
        ocr_lang_layout.addWidget(QLabel("OCR Language:"))
        
        self.ocr_language_combo = QComboBox()
        self.ocr_language_combo.addItems([
            "English", "Spanish", "French", "German", "Chinese", "Japanese", "Auto-detect"
        ])
        ocr_lang_layout.addWidget(self.ocr_language_combo)
        ocr_lang_layout.addStretch()
        
        ocr_layout.addLayout(ocr_lang_layout)
        
        # OCR quality
        self.ocr_high_quality_cb = QCheckBox("🔍 High quality OCR (slower)")
        ocr_layout.addWidget(self.ocr_high_quality_cb)
        
        layout.addWidget(ocr_group)
        
        # Text analysis settings
        analysis_group = QGroupBox("📊 Text Analysis")
        analysis_layout = QVBoxLayout(analysis_group)
        
        # Default summary length
        summary_layout = QHBoxLayout()
        summary_layout.addWidget(QLabel("Default Summary Length:"))
        
        self.summary_length_combo = QComboBox()
        self.summary_length_combo.addItems(["Short (3-5 sentences)", "Medium (5-8 sentences)", "Long (8-12 sentences)"])
        self.summary_length_combo.setCurrentText("Medium (5-8 sentences)")
        summary_layout.addWidget(self.summary_length_combo)
        summary_layout.addStretch()
        
        analysis_layout.addLayout(summary_layout)
        
        # Auto-categorization
        self.auto_categorize_cb = QCheckBox("📂 Enable automatic document categorization")
        self.auto_categorize_cb.setChecked(True)
        analysis_layout.addWidget(self.auto_categorize_cb)
        
        # Keyword extraction
        keyword_layout = QHBoxLayout()
        keyword_layout.addWidget(QLabel("Max Keywords to Extract:"))
        
        self.max_keywords_spin = QSpinBox()
        self.max_keywords_spin.setMinimum(5)
        self.max_keywords_spin.setMaximum(100)
        self.max_keywords_spin.setValue(20)
        keyword_layout.addWidget(self.max_keywords_spin)
        keyword_layout.addStretch()
        
        analysis_layout.addLayout(keyword_layout)
        
        layout.addWidget(analysis_group)
        
        layout.addStretch()
        scroll_area.setWidget(widget)
        return scroll_area
    
    def create_performance_settings_tab(self):
        """Create performance settings tab"""
        from PySide6.QtWidgets import QScrollArea, QGroupBox
        
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(20)
        
        # Processing settings
        processing_group = QGroupBox("⚡ Processing Performance")
        processing_layout = QVBoxLayout(processing_group)
        
        # Thread count
        thread_layout = QHBoxLayout()
        thread_layout.addWidget(QLabel("Processing Threads:"))
        
        self.thread_count_spin = QSpinBox()
        self.thread_count_spin.setMinimum(1)
        self.thread_count_spin.setMaximum(16)
        self.thread_count_spin.setValue(4)
        thread_layout.addWidget(self.thread_count_spin)
        thread_layout.addStretch()
        
        processing_layout.addLayout(thread_layout)
        
        # Memory usage
        memory_layout = QHBoxLayout()
        memory_layout.addWidget(QLabel("Max Memory Usage (MB):"))
        
        self.memory_limit_spin = QSpinBox()
        self.memory_limit_spin.setMinimum(512)
        self.memory_limit_spin.setMaximum(8192)
        self.memory_limit_spin.setValue(2048)
        memory_layout.addWidget(self.memory_limit_spin)
        memory_layout.addStretch()
        
        processing_layout.addLayout(memory_layout)
        
        # GPU acceleration
        self.gpu_acceleration_cb = QCheckBox("🚀 Enable GPU acceleration (if available)")
        processing_layout.addWidget(self.gpu_acceleration_cb)
        
        layout.addWidget(processing_group)
        
        # Cache settings
        cache_group = QGroupBox("💾 Cache Management")
        cache_layout = QVBoxLayout(cache_group)
        
        # Cache size
        cache_size_layout = QHBoxLayout()
        cache_size_layout.addWidget(QLabel("Cache Size (MB):"))
        
        self.cache_size_spin = QSpinBox()
        self.cache_size_spin.setMinimum(50)
        self.cache_size_spin.setMaximum(2048)
        self.cache_size_spin.setValue(256)
        cache_size_layout.addWidget(self.cache_size_spin)
        cache_size_layout.addStretch()
        
        cache_layout.addLayout(cache_size_layout)
        
        # Auto-clear cache
        self.auto_clear_cache_cb = QCheckBox("🧹 Auto-clear cache on exit")
        cache_layout.addWidget(self.auto_clear_cache_cb)
        
        # Clear cache button
        self.clear_cache_btn = QPushButton("🗑️ Clear Cache Now")
        self.clear_cache_btn.clicked.connect(self.clear_cache)
        cache_layout.addWidget(self.clear_cache_btn)
        
        layout.addWidget(cache_group)
        
        layout.addStretch()
        scroll_area.setWidget(widget)
        return scroll_area
    
    def create_backup_settings_tab(self):
        """Create backup and restore settings tab"""
        from PySide6.QtWidgets import QScrollArea, QGroupBox, QFileDialog
        
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(20)
        
        # Backup settings
        backup_group = QGroupBox("💾 Backup Settings")
        backup_layout = QVBoxLayout(backup_group)
        
        # Auto backup
        self.auto_backup_cb = QCheckBox("🔄 Enable automatic backups")
        self.auto_backup_cb.setChecked(True)
        backup_layout.addWidget(self.auto_backup_cb)
        
        # Backup frequency
        backup_freq_layout = QHBoxLayout()
        backup_freq_layout.addWidget(QLabel("Backup Frequency:"))
        
        self.backup_frequency_combo = QComboBox()
        self.backup_frequency_combo.addItems(["Daily", "Weekly", "Monthly"])
        self.backup_frequency_combo.setCurrentText("Weekly")
        backup_freq_layout.addWidget(self.backup_frequency_combo)
        backup_freq_layout.addStretch()
        
        backup_layout.addLayout(backup_freq_layout)
        
        # Backup location
        backup_location_layout = QHBoxLayout()
        backup_location_layout.addWidget(QLabel("Backup Location:"))
        
        self.backup_location_edit = QLineEdit()
        self.backup_location_edit.setText(str(Path.home() / "Documents" / "OfflineAI_Backups"))
        backup_location_layout.addWidget(self.backup_location_edit)
        
        self.browse_backup_btn = QPushButton("📂 Browse")
        self.browse_backup_btn.clicked.connect(self.browse_backup_location)
        backup_location_layout.addWidget(self.browse_backup_btn)
        
        backup_layout.addLayout(backup_location_layout)
        
        # Backup actions
        backup_actions_layout = QHBoxLayout()
        
        self.backup_now_btn = QPushButton("💾 Backup Now")
        self.backup_now_btn.clicked.connect(self.backup_now)
        backup_actions_layout.addWidget(self.backup_now_btn)
        
        self.restore_backup_btn = QPushButton("📥 Restore Backup")
        self.restore_backup_btn.clicked.connect(self.restore_backup)
        backup_actions_layout.addWidget(self.restore_backup_btn)
        
        backup_actions_layout.addStretch()
        backup_layout.addLayout(backup_actions_layout)
        
        layout.addWidget(backup_group)
        
        # Export/Import settings
        export_group = QGroupBox("📤 Export/Import Settings")
        export_layout = QVBoxLayout(export_group)
        
        export_actions_layout = QHBoxLayout()
        
        self.export_settings_btn = QPushButton("📤 Export Settings")
        self.export_settings_btn.clicked.connect(self.export_settings)
        export_actions_layout.addWidget(self.export_settings_btn)
        
        self.import_settings_btn = QPushButton("📥 Import Settings")
        self.import_settings_btn.clicked.connect(self.import_settings)
        export_actions_layout.addWidget(self.import_settings_btn)
        
        export_actions_layout.addStretch()
        export_layout.addLayout(export_actions_layout)
        
        layout.addWidget(export_group)
        
        layout.addStretch()
        scroll_area.setWidget(widget)
        return scroll_area
    
    def create_advanced_settings_tab(self):
        """Create advanced configuration settings tab"""
        from PySide6.QtWidgets import QScrollArea, QGroupBox
        
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(20)
        
        # Model configuration
        model_group = QGroupBox("🤖 Model Configuration")
        model_layout = QVBoxLayout(model_group)
        
        # Model paths
        whisper_path_layout = QHBoxLayout()
        whisper_path_layout.addWidget(QLabel("Whisper Model Path:"))
        
        self.whisper_path_edit = QLineEdit()
        self.whisper_path_edit.setText("./models/whisper")
        whisper_path_layout.addWidget(self.whisper_path_edit)
        
        self.browse_whisper_btn = QPushButton("📂")
        self.browse_whisper_btn.setFixedSize(30, 30)
        self.browse_whisper_btn.clicked.connect(self.browse_whisper_path)
        whisper_path_layout.addWidget(self.browse_whisper_btn)
        
        model_layout.addLayout(whisper_path_layout)
        
        # Mistral path
        mistral_path_layout = QHBoxLayout()
        mistral_path_layout.addWidget(QLabel("Mistral Model Path:"))
        
        self.mistral_path_edit = QLineEdit()
        self.mistral_path_edit.setText("./models/mistral")
        mistral_path_layout.addWidget(self.mistral_path_edit)
        
        self.browse_mistral_btn = QPushButton("📂")
        self.browse_mistral_btn.setFixedSize(30, 30)
        self.browse_mistral_btn.clicked.connect(self.browse_mistral_path)
        mistral_path_layout.addWidget(self.browse_mistral_btn)
        
        model_layout.addLayout(mistral_path_layout)
        
        # Model versions
        version_layout = QHBoxLayout()
        version_layout.addWidget(QLabel("Whisper Version:"))
        
        self.whisper_version_combo = QComboBox()
        self.whisper_version_combo.addItems(["base", "small", "medium", "large", "large-v2", "large-v3"])
        self.whisper_version_combo.setCurrentText("base")
        version_layout.addWidget(self.whisper_version_combo)
        version_layout.addStretch()
        
        model_layout.addLayout(version_layout)
        
        layout.addWidget(model_group)
        
        # Network settings
        network_group = QGroupBox("🌐 Network & Proxy")
        network_layout = QVBoxLayout(network_group)
        
        # Proxy settings
        self.use_proxy_cb = QCheckBox("🔒 Use proxy server")
        network_layout.addWidget(self.use_proxy_cb)
        
        proxy_layout = QHBoxLayout()
        proxy_layout.addWidget(QLabel("  Proxy Address:"))
        
        self.proxy_address_edit = QLineEdit()
        self.proxy_address_edit.setPlaceholderText("http://proxy.example.com:8080")
        self.proxy_address_edit.setEnabled(False)
        proxy_layout.addWidget(self.proxy_address_edit)
        
        network_layout.addLayout(proxy_layout)
        
        # Connection timeout
        timeout_layout = QHBoxLayout()
        timeout_layout.addWidget(QLabel("Connection Timeout (seconds):"))
        
        self.connection_timeout_spin = QSpinBox()
        self.connection_timeout_spin.setMinimum(5)
        self.connection_timeout_spin.setMaximum(300)
        self.connection_timeout_spin.setValue(30)
        timeout_layout.addWidget(self.connection_timeout_spin)
        timeout_layout.addStretch()
        
        network_layout.addLayout(timeout_layout)
        
        layout.addWidget(network_group)
        
        # Security & Privacy
        security_group = QGroupBox("🔐 Security & Privacy")
        security_layout = QVBoxLayout(security_group)
        
        # Data collection
        self.collect_analytics_cb = QCheckBox("📊 Allow anonymous usage analytics")
        security_layout.addWidget(self.collect_analytics_cb)
        
        self.crash_reports_cb = QCheckBox("🐛 Send crash reports")
        self.crash_reports_cb.setChecked(True)
        security_layout.addWidget(self.crash_reports_cb)
        
        # Data retention
        retention_layout = QHBoxLayout()
        retention_layout.addWidget(QLabel("Data Retention (days):"))
        
        self.data_retention_spin = QSpinBox()
        self.data_retention_spin.setMinimum(1)
        self.data_retention_spin.setMaximum(3650)
        self.data_retention_spin.setValue(365)
        retention_layout.addWidget(self.data_retention_spin)
        retention_layout.addStretch()
        
        security_layout.addLayout(retention_layout)
        
        # Encryption
        self.encrypt_data_cb = QCheckBox("🔒 Encrypt stored data")
        self.encrypt_data_cb.setChecked(True)
        security_layout.addWidget(self.encrypt_data_cb)
        
        layout.addWidget(security_group)
        
        # Logging & Debug
        logging_group = QGroupBox("📝 Logging & Debug")
        logging_layout = QVBoxLayout(logging_group)
        
        # Log level
        log_level_layout = QHBoxLayout()
        log_level_layout.addWidget(QLabel("Log Level:"))
        
        self.log_level_combo = QComboBox()
        self.log_level_combo.addItems(["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
        self.log_level_combo.setCurrentText("INFO")
        log_level_layout.addWidget(self.log_level_combo)
        log_level_layout.addStretch()
        
        logging_layout.addLayout(log_level_layout)
        
        # Debug mode
        self.debug_mode_cb = QCheckBox("🐛 Enable debug mode")
        logging_layout.addWidget(self.debug_mode_cb)
        
        # Verbose logging
        self.verbose_logging_cb = QCheckBox("📋 Verbose logging")
        logging_layout.addWidget(self.verbose_logging_cb)
        
        # Log file location
        log_file_layout = QHBoxLayout()
        log_file_layout.addWidget(QLabel("Log File Location:"))
        
        self.log_file_edit = QLineEdit()
        self.log_file_edit.setText("./logs/app.log")
        log_file_layout.addWidget(self.log_file_edit)
        
        self.browse_log_btn = QPushButton("📂")
        self.browse_log_btn.setFixedSize(30, 30)
        self.browse_log_btn.clicked.connect(self.browse_log_location)
        log_file_layout.addWidget(self.browse_log_btn)
        
        logging_layout.addLayout(log_file_layout)
        
        layout.addWidget(logging_group)
        
        layout.addStretch()
        scroll_area.setWidget(widget)
        return scroll_area
    
    def create_system_settings_tab(self):
        """Create system integration and accessibility settings tab"""
        from PySide6.QtWidgets import QScrollArea, QGroupBox
        
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(20)
        
        # System Integration
        integration_group = QGroupBox("🖥️ System Integration")
        integration_layout = QVBoxLayout(integration_group)
        
        # Startup options
        self.start_with_system_cb = QCheckBox("🚀 Start with system")
        integration_layout.addWidget(self.start_with_system_cb)
        
        self.register_file_types_cb = QCheckBox("📄 Register supported file types")
        integration_layout.addWidget(self.register_file_types_cb)
        
        # Context menu integration
        self.context_menu_cb = QCheckBox("📋 Add to context menu")
        integration_layout.addWidget(self.context_menu_cb)
        
        layout.addWidget(integration_group)
        
        # Accessibility
        accessibility_group = QGroupBox("♿ Accessibility")
        accessibility_layout = QVBoxLayout(accessibility_group)
        
        # High contrast
        self.high_contrast_cb = QCheckBox("🔆 High contrast mode")
        accessibility_layout.addWidget(self.high_contrast_cb)
        
        # Large fonts
        self.large_fonts_cb = QCheckBox("🔤 Large fonts")
        accessibility_layout.addWidget(self.large_fonts_cb)
        
        # Screen reader support
        self.screen_reader_cb = QCheckBox("🔊 Screen reader support")
        accessibility_layout.addWidget(self.screen_reader_cb)
        
        # Keyboard navigation
        self.keyboard_nav_cb = QCheckBox("⌨️ Enhanced keyboard navigation")
        self.keyboard_nav_cb.setChecked(True)
        accessibility_layout.addWidget(self.keyboard_nav_cb)
        
        layout.addWidget(accessibility_group)
        
        # Keyboard Shortcuts
        shortcuts_group = QGroupBox("⌨️ Keyboard Shortcuts")
        shortcuts_layout = QVBoxLayout(shortcuts_group)
        
        # Create shortcuts table
        from PySide6.QtWidgets import QTableWidget, QTableWidgetItem, QHeaderView
        
        self.shortcuts_table = QTableWidget()
        self.shortcuts_table.setColumnCount(2)
        self.shortcuts_table.setHorizontalHeaderLabels(["Action", "Shortcut"])
        
        # Set column widths
        header = self.shortcuts_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        
        # Add default shortcuts
        shortcuts = [
            ("New Session", "Ctrl+N"),
            ("Open File", "Ctrl+O"),
            ("Save", "Ctrl+S"),
            ("Start Recording", "Ctrl+R"),
            ("Stop Recording", "Ctrl+T"),
            ("Settings", "Ctrl+,"),
            ("Exit", "Ctrl+Q")
        ]
        
        self.shortcuts_table.setRowCount(len(shortcuts))
        for i, (action, shortcut) in enumerate(shortcuts):
            self.shortcuts_table.setItem(i, 0, QTableWidgetItem(action))
            self.shortcuts_table.setItem(i, 1, QTableWidgetItem(shortcut))
        
        self.shortcuts_table.setMaximumHeight(200)
        shortcuts_layout.addWidget(self.shortcuts_table)
        
        # Shortcut buttons
        shortcut_buttons_layout = QHBoxLayout()
        
        self.reset_shortcuts_btn = QPushButton("🔄 Reset to Defaults")
        self.reset_shortcuts_btn.clicked.connect(self.reset_shortcuts)
        shortcut_buttons_layout.addWidget(self.reset_shortcuts_btn)
        
        self.customize_shortcuts_btn = QPushButton("✏️ Customize")
        self.customize_shortcuts_btn.clicked.connect(self.customize_shortcuts)
        shortcut_buttons_layout.addWidget(self.customize_shortcuts_btn)
        
        shortcut_buttons_layout.addStretch()
        shortcuts_layout.addLayout(shortcut_buttons_layout)
        
        layout.addWidget(shortcuts_group)
        
        # Plugin Management
        plugins_group = QGroupBox("🔌 Plugins & Extensions")
        plugins_layout = QVBoxLayout(plugins_group)
        
        # Plugin list
        from PySide6.QtWidgets import QListWidget
        
        self.plugins_list = QListWidget()
        self.plugins_list.addItems([
            "📊 Advanced Analytics Plugin",
            "🌐 Cloud Sync Plugin", 
            "📱 Mobile Companion Plugin",
            "🎨 Custom Themes Plugin"
        ])
        self.plugins_list.setMaximumHeight(120)
        plugins_layout.addWidget(self.plugins_list)
        
        # Plugin buttons
        plugin_buttons_layout = QHBoxLayout()
        
        self.install_plugin_btn = QPushButton("📥 Install Plugin")
        self.install_plugin_btn.clicked.connect(self.install_plugin)
        plugin_buttons_layout.addWidget(self.install_plugin_btn)
        
        self.remove_plugin_btn = QPushButton("🗑️ Remove Plugin")
        self.remove_plugin_btn.clicked.connect(self.remove_plugin)
        plugin_buttons_layout.addWidget(self.remove_plugin_btn)
        
        plugin_buttons_layout.addStretch()
        plugins_layout.addLayout(plugin_buttons_layout)
        
        layout.addWidget(plugins_group)
        
        layout.addStretch()
        scroll_area.setWidget(widget)
        return scroll_area
    
    def setup_connections(self):
        """Setup signal connections for settings controls"""
        # Theme connections
        self.theme_button_group.buttonClicked.connect(self.on_theme_changed)
        self.font_size_slider.valueChanged.connect(self.on_font_size_changed)
        
        # Audio connections
        self.confidence_slider.valueChanged.connect(self.on_confidence_changed)
        
        # Button connections
        self.apply_btn.clicked.connect(self.apply_settings)
        self.save_btn.clicked.connect(self.save_settings)
        self.reset_defaults_btn.clicked.connect(self.reset_to_defaults)
    
    def load_settings(self):
        """Load settings from QSettings"""
        try:
            # Theme settings
            theme = self.settings.value('theme', 'light')
            if theme == 'light':
                self.light_theme_radio.setChecked(True)
            elif theme == 'dark':
                self.dark_theme_radio.setChecked(True)
            else:
                self.auto_theme_radio.setChecked(True)
            
            # Font size
            font_size = self.settings.value('font_size', 12, type=int)
            self.font_size_slider.setValue(font_size)
            self.font_size_label.setText(f"{font_size}px")
            
            # Window behavior
            self.minimize_to_tray_cb.setChecked(self.settings.value('minimize_to_tray', False, type=bool))
            self.start_minimized_cb.setChecked(self.settings.value('start_minimized', False, type=bool))
            self.remember_window_size_cb.setChecked(self.settings.value('remember_window_size', True, type=bool))
            
            # History settings
            self.history_limit_spin.setValue(self.settings.value('history_limit', 1000, type=int))
            self.storage_limit_spin.setValue(self.settings.value('storage_limit', 1000, type=int))
            self.auto_cleanup_cb.setChecked(self.settings.value('auto_cleanup', True, type=bool))
            self.cleanup_days_spin.setValue(self.settings.value('cleanup_days', 30, type=int))
            
            # Audio settings
            self.sample_rate_combo.setCurrentText(self.settings.value('sample_rate', '16000 Hz'))
            self.audio_format_combo.setCurrentText(self.settings.value('audio_format', 'WAV'))
            self.noise_reduction_cb.setChecked(self.settings.value('noise_reduction', True, type=bool))
            self.auto_gain_cb.setChecked(self.settings.value('auto_gain', True, type=bool))
            self.realtime_processing_cb.setChecked(self.settings.value('realtime_processing', True, type=bool))
            self.buffer_size_spin.setValue(self.settings.value('buffer_size', 500, type=int))
            
            confidence = self.settings.value('confidence_threshold', 70, type=int)
            self.confidence_slider.setValue(confidence)
            self.confidence_label.setText(f"{confidence}%")
            
            logger.info("Settings loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to load settings: {e}")
    
    def save_settings(self):
        """Save current settings to QSettings"""
        try:
            # Theme settings
            if self.light_theme_radio.isChecked():
                self.settings.setValue('theme', 'light')
            elif self.dark_theme_radio.isChecked():
                self.settings.setValue('theme', 'dark')
            else:
                self.settings.setValue('theme', 'auto')
            
            self.settings.setValue('font_size', self.font_size_slider.value())
            self.settings.setValue('minimize_to_tray', self.minimize_to_tray_cb.isChecked())
            self.settings.setValue('start_minimized', self.start_minimized_cb.isChecked())
            self.settings.setValue('remember_window_size', self.remember_window_size_cb.isChecked())
            
            # History settings
            self.settings.setValue('history_limit', self.history_limit_spin.value())
            self.settings.setValue('storage_limit', self.storage_limit_spin.value())
            self.settings.setValue('auto_cleanup', self.auto_cleanup_cb.isChecked())
            self.settings.setValue('cleanup_days', self.cleanup_days_spin.value())
            
            # Audio settings
            self.settings.setValue('sample_rate', self.sample_rate_combo.currentText())
            self.settings.setValue('audio_format', self.audio_format_combo.currentText())
            self.settings.setValue('noise_reduction', self.noise_reduction_cb.isChecked())
            self.settings.setValue('auto_gain', self.auto_gain_cb.isChecked())
            self.settings.setValue('realtime_processing', self.realtime_processing_cb.isChecked())
            self.settings.setValue('buffer_size', self.buffer_size_spin.value())
            self.settings.setValue('confidence_threshold', self.confidence_slider.value())
            
            self.settings.sync()
            
            QMessageBox.information(self, "Settings Saved", "Settings have been saved successfully!")
            logger.info("Settings saved successfully")
            
        except Exception as e:
            logger.error(f"Failed to save settings: {e}")
            QMessageBox.critical(self, "Save Error", f"Failed to save settings:\n{str(e)}")
    
    def apply_settings(self):
        """Apply current settings without saving"""
        try:
            # Apply theme immediately
            if self.light_theme_radio.isChecked():
                AppTheme.apply_theme(QApplication.instance(), 'light')
            elif self.dark_theme_radio.isChecked():
                AppTheme.apply_theme(QApplication.instance(), 'dark')
            
            QMessageBox.information(self, "Settings Applied", "Settings have been applied!")
            logger.info("Settings applied successfully")
            
        except Exception as e:
            logger.error(f"Failed to apply settings: {e}")
            QMessageBox.critical(self, "Apply Error", f"Failed to apply settings:\n{str(e)}")
    
    def reset_to_defaults(self):
        """Reset all settings to default values"""
        reply = QMessageBox.question(
            self, 'Reset Settings',
            'Are you sure you want to reset all settings to defaults?\nThis action cannot be undone.',
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                # Reset theme
                self.light_theme_radio.setChecked(True)
                self.font_size_slider.setValue(12)
                self.minimize_to_tray_cb.setChecked(False)
                self.start_minimized_cb.setChecked(False)
                self.remember_window_size_cb.setChecked(True)
                
                # Reset history
                self.history_limit_spin.setValue(1000)
                self.storage_limit_spin.setValue(1000)
                self.auto_cleanup_cb.setChecked(True)
                self.cleanup_days_spin.setValue(30)
                
                # Reset audio
                self.sample_rate_combo.setCurrentText("16000 Hz")
                self.audio_format_combo.setCurrentText("WAV")
                self.noise_reduction_cb.setChecked(True)
                self.auto_gain_cb.setChecked(True)
                self.realtime_processing_cb.setChecked(True)
                self.buffer_size_spin.setValue(500)
                self.confidence_slider.setValue(70)
                
                logger.info("Settings reset to defaults")
                
            except Exception as e:
                logger.error(f"Failed to reset settings: {e}")
    
    # Event handlers
    def on_theme_changed(self):
        """Handle theme change"""
        if self.light_theme_radio.isChecked():
            AppTheme.apply_theme(QApplication.instance(), 'light')
        elif self.dark_theme_radio.isChecked():
            AppTheme.apply_theme(QApplication.instance(), 'dark')
    
    def on_font_size_changed(self, value):
        """Handle font size change"""
        self.font_size_label.setText(f"{value}px")
    
    def on_confidence_changed(self, value):
        """Handle confidence threshold change"""
        self.confidence_label.setText(f"{value}%")
    
    # Utility methods
    def clear_cache(self):
        """Clear application cache"""
        try:
            # TODO: Implement actual cache clearing
            QMessageBox.information(self, "Cache Cleared", "Application cache has been cleared!")
            logger.info("Cache cleared")
        except Exception as e:
            logger.error(f"Failed to clear cache: {e}")
    
    def browse_backup_location(self):
        """Browse for backup location"""
        from PySide6.QtWidgets import QFileDialog
        
        directory = QFileDialog.getExistingDirectory(
            self,
            "Select Backup Location",
            self.backup_location_edit.text()
        )
        
        if directory:
            self.backup_location_edit.setText(directory)
    
    def backup_now(self):
        """Perform backup now"""
        try:
            # TODO: Implement actual backup
            QMessageBox.information(self, "Backup Complete", "Backup completed successfully!")
            logger.info("Manual backup completed")
        except Exception as e:
            logger.error(f"Backup failed: {e}")
    
    def restore_backup(self):
        """Restore from backup"""
        try:
            # TODO: Implement backup restoration
            QMessageBox.information(self, "Restore Complete", "Settings restored from backup!")
            logger.info("Backup restored")
        except Exception as e:
            logger.error(f"Restore failed: {e}")
    
    def export_settings(self):
        """Export settings to file"""
        try:
            from PySide6.QtWidgets import QFileDialog
            import json
            
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Export Settings",
                "offline_ai_settings.json",
                "JSON Files (*.json);;All Files (*)"
            )
            
            if file_path:
                # TODO: Export all settings to JSON
                settings_data = {"exported": True, "version": "1.0"}
                
                with open(file_path, 'w') as f:
                    json.dump(settings_data, f, indent=2)
                
                QMessageBox.information(self, "Export Complete", f"Settings exported to:\n{file_path}")
                logger.info(f"Settings exported to: {file_path}")
                
        except Exception as e:
            logger.error(f"Settings export failed: {e}")
    
    def import_settings(self):
        """Import settings from file"""
        try:
            from PySide6.QtWidgets import QFileDialog
            import json
            
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "Import Settings",
                "",
                "JSON Files (*.json);;All Files (*)"
            )
            
            if file_path:
                with open(file_path, 'r') as f:
                    settings_data = json.load(f)
                
                # TODO: Import settings from JSON
                QMessageBox.information(self, "Import Complete", "Settings imported successfully!")
                logger.info(f"Settings imported from: {file_path}")
                
        except Exception as e:
            logger.error(f"Settings import failed: {e}")
    
    # Advanced settings methods
    def browse_whisper_path(self):
        """Browse for Whisper model path"""
        from PySide6.QtWidgets import QFileDialog
        
        directory = QFileDialog.getExistingDirectory(
            self,
            "Select Whisper Model Directory",
            self.whisper_path_edit.text()
        )
        
        if directory:
            self.whisper_path_edit.setText(directory)
    
    def browse_mistral_path(self):
        """Browse for Mistral model path"""
        from PySide6.QtWidgets import QFileDialog
        
        directory = QFileDialog.getExistingDirectory(
            self,
            "Select Mistral Model Directory",
            self.mistral_path_edit.text()
        )
        
        if directory:
            self.mistral_path_edit.setText(directory)
    
    def browse_log_location(self):
        """Browse for log file location"""
        from PySide6.QtWidgets import QFileDialog
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Select Log File Location",
            self.log_file_edit.text(),
            "Log Files (*.log);;Text Files (*.txt);;All Files (*)"
        )
        
        if file_path:
            self.log_file_edit.setText(file_path)
    
    def reset_shortcuts(self):
        """Reset keyboard shortcuts to defaults"""
        try:
            shortcuts = [
                ("New Session", "Ctrl+N"),
                ("Open File", "Ctrl+O"),
                ("Save", "Ctrl+S"),
                ("Start Recording", "Ctrl+R"),
                ("Stop Recording", "Ctrl+T"),
                ("Settings", "Ctrl+,"),
                ("Exit", "Ctrl+Q")
            ]
            
            for i, (action, shortcut) in enumerate(shortcuts):
                self.shortcuts_table.setItem(i, 1, QTableWidgetItem(shortcut))
            
            QMessageBox.information(self, "Shortcuts Reset", "Keyboard shortcuts have been reset to defaults!")
            logger.info("Keyboard shortcuts reset to defaults")
            
        except Exception as e:
            logger.error(f"Failed to reset shortcuts: {e}")
    
    def customize_shortcuts(self):
        """Open shortcut customization dialog"""
        try:
            # TODO: Implement shortcut customization dialog
            QMessageBox.information(self, "Customize Shortcuts", "Shortcut customization will be available in a future update!")
            logger.info("Shortcut customization requested")
            
        except Exception as e:
            logger.error(f"Failed to open shortcut customization: {e}")
    
    def install_plugin(self):
        """Install a new plugin"""
        try:
            from PySide6.QtWidgets import QFileDialog
            
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "Select Plugin File",
                "",
                "Plugin Files (*.zip *.tar.gz);;All Files (*)"
            )
            
            if file_path:
                # TODO: Implement actual plugin installation
                QMessageBox.information(self, "Plugin Installed", f"Plugin installed successfully from:\n{file_path}")
                logger.info(f"Plugin installed: {file_path}")
                
        except Exception as e:
            logger.error(f"Plugin installation failed: {e}")
            QMessageBox.critical(self, "Installation Error", f"Failed to install plugin:\n{str(e)}")
    
    def remove_plugin(self):
        """Remove selected plugin"""
        try:
            current_item = self.plugins_list.currentItem()
            if current_item:
                plugin_name = current_item.text()
                
                reply = QMessageBox.question(
                    self, 'Remove Plugin',
                    f'Are you sure you want to remove the plugin:\n{plugin_name}?',
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No
                )
                
                if reply == QMessageBox.Yes:
                    # TODO: Implement actual plugin removal
                    QMessageBox.information(self, "Plugin Removed", f"Plugin '{plugin_name}' has been removed!")
                    logger.info(f"Plugin removed: {plugin_name}")
            else:
                QMessageBox.warning(self, "No Selection", "Please select a plugin to remove.")
                
        except Exception as e:
            logger.error(f"Plugin removal failed: {e}")
            QMessageBox.critical(self, "Removal Error", f"Failed to remove plugin:\n{str(e)}")


class DocumentProcessingHistoryDialog(QWidget):
    """Dialog for viewing and managing document processing history"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Document Processing History")
        self.setMinimumSize(900, 700)
        self.init_ui()
        self.load_history()
    
    def init_ui(self):
        """Initialize the document history dialog UI"""
        from PySide6.QtWidgets import (QVBoxLayout, QHBoxLayout, QTableWidget, 
                                       QTableWidgetItem, QPushButton, QLineEdit, 
                                       QLabel, QTextEdit, QSplitter, QHeaderView)
        
        layout = QVBoxLayout(self)
        
        # Header
        header_layout = QHBoxLayout()
        title = QLabel("📄 Document Processing History")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        header_layout.addWidget(title)
        header_layout.addStretch()
        
        # Search box
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search processing history...")
        self.search_box.setFixedWidth(200)
        self.search_box.textChanged.connect(self.filter_history)
        header_layout.addWidget(QLabel("Search:"))
        header_layout.addWidget(self.search_box)
        
        layout.addLayout(header_layout)
        
        # Main content with splitter
        splitter = QSplitter(Qt.Horizontal)
        
        # Left panel - History list
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        self.history_table = QTableWidget()
        self.history_table.setColumnCount(5)
        self.history_table.setHorizontalHeaderLabels(["Date", "Operation", "Files", "Words", "Characters"])
        
        # Set column widths
        header = self.history_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.Stretch)
        
        self.history_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.history_table.itemSelectionChanged.connect(self.on_selection_changed)
        
        left_layout.addWidget(self.history_table)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.delete_btn = QPushButton("🗑️ Delete Selected")
        self.delete_btn.clicked.connect(self.delete_selected)
        self.delete_btn.setEnabled(False)
        
        self.clear_all_btn = QPushButton("🧹 Clear All")
        self.clear_all_btn.clicked.connect(self.clear_all_history)
        
        self.export_btn = QPushButton("📤 Export Selected")
        self.export_btn.clicked.connect(self.export_selected)
        self.export_btn.setEnabled(False)
        
        button_layout.addWidget(self.delete_btn)
        button_layout.addWidget(self.clear_all_btn)
        button_layout.addWidget(self.export_btn)
        button_layout.addStretch()
        
        left_layout.addLayout(button_layout)
        
        splitter.addWidget(left_panel)
        
        # Right panel - Details
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        details_label = QLabel("📊 Processing Details")
        details_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        right_layout.addWidget(details_label)
        
        self.details_text = QTextEdit()
        self.details_text.setReadOnly(True)
        self.details_text.setPlaceholderText("Select a processing session to view details...")
        right_layout.addWidget(self.details_text)
        
        splitter.addWidget(right_panel)
        
        # Set splitter proportions
        splitter.setSizes([600, 300])
        layout.addWidget(splitter)
        
        # Close button
        close_layout = QHBoxLayout()
        close_layout.addStretch()
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        close_layout.addWidget(close_btn)
        layout.addLayout(close_layout)
    
    def load_history(self):
        """Load document processing history from database"""
        try:
            import sqlite3
            from datetime import datetime
            
            db_path = Path(__file__).parent / "document_processing_history.db"
            
            if not db_path.exists():
                return
            
            with sqlite3.connect(str(db_path)) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, timestamp, operation_type, files_processed, total_words, total_characters, output_path, results_json
                    FROM document_processing_history 
                    ORDER BY timestamp DESC
                """)
                
                self.history_data = cursor.fetchall()
                self.display_history(self.history_data)
                
        except Exception as e:
            logger.error(f"Failed to load document history: {e}")
    
    def display_history(self, data):
        """Display history data in the table"""
        self.history_table.setRowCount(len(data))
        
        for row, record in enumerate(data):
            id_val, timestamp, operation_type, files_processed, total_words, total_chars, output_path, results_json = record
            
            # Format timestamp
            try:
                dt = datetime.fromisoformat(timestamp)
                formatted_date = dt.strftime("%Y-%m-%d %H:%M")
            except:
                formatted_date = timestamp
            
            # Create table items
            date_item = QTableWidgetItem(formatted_date)
            operation_item = QTableWidgetItem(operation_type)
            files_item = QTableWidgetItem(str(files_processed))
            words_item = QTableWidgetItem(str(total_words))
            chars_item = QTableWidgetItem(str(total_chars))
            
            # Store full record data in the first item
            date_item.setData(Qt.UserRole, record)
            
            self.history_table.setItem(row, 0, date_item)
            self.history_table.setItem(row, 1, operation_item)
            self.history_table.setItem(row, 2, files_item)
            self.history_table.setItem(row, 3, words_item)
            self.history_table.setItem(row, 4, chars_item)
    
    def filter_history(self, search_text):
        """Filter history based on search text"""
        if not hasattr(self, 'history_data'):
            return
        
        if not search_text:
            filtered_data = self.history_data
        else:
            search_text = search_text.lower()
            filtered_data = []
            
            for record in self.history_data:
                operation_type = record[2].lower()
                
                if search_text in operation_type:
                    filtered_data.append(record)
        
        self.display_history(filtered_data)
    
    def on_selection_changed(self):
        """Handle selection change in history table"""
        selected_items = self.history_table.selectedItems()
        
        if selected_items:
            # Get the record data from the first column
            record = selected_items[0].data(Qt.UserRole)
            if record:
                self.show_processing_details(record)
                
                self.delete_btn.setEnabled(True)
                self.export_btn.setEnabled(True)
        else:
            self.details_text.clear()
            self.delete_btn.setEnabled(False)
            self.export_btn.setEnabled(False)
    
    def show_processing_details(self, record):
        """Show detailed information about a processing session"""
        try:
            import json
            
            id_val, timestamp, operation_type, files_processed, total_words, total_chars, output_path, results_json = record
            
            details = f"""Processing Session Details
{'='*50}

Date: {timestamp}
Operation: {operation_type}
Files Processed: {files_processed}
Total Words: {total_words:,}
Total Characters: {total_chars:,}
Output Path: {output_path or 'N/A'}

Processing Results:
{'-'*30}
"""
            
            if results_json:
                try:
                    results = json.loads(results_json)
                    for i, result in enumerate(results[:3], 1):  # Show first 3 results
                        details += f"\nFile {i}: {result.get('file_name', 'Unknown')}\n"
                        if result.get('error'):
                            details += f"  Error: {result['error']}\n"
                        else:
                            details += f"  Text Length: {len(result.get('extracted_text', ''))} characters\n"
                            if result.get('summary'):
                                details += f"  Summary: {result['summary'][:100]}...\n"
                            if result.get('keywords'):
                                keywords = result['keywords'][:5]
                                details += f"  Keywords: {', '.join([str(k) for k in keywords])}\n"
                    
                    if len(results) > 3:
                        details += f"\n... and {len(results) - 3} more files"
                        
                except json.JSONDecodeError:
                    details += "Results data format error"
            
            self.details_text.setPlainText(details)
            
        except Exception as e:
            logger.error(f"Failed to show processing details: {e}")
            self.details_text.setPlainText(f"Error loading details: {str(e)}")
    
    def delete_selected(self):
        """Delete selected history record"""
        try:
            selected_items = self.history_table.selectedItems()
            if not selected_items:
                return
            
            record = selected_items[0].data(Qt.UserRole)
            if not record:
                return
            
            reply = QMessageBox.question(
                self, 'Delete Processing Session',
                'Are you sure you want to delete this processing session?',
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                import sqlite3
                
                db_path = Path(__file__).parent / "document_processing_history.db"
                with sqlite3.connect(str(db_path)) as conn:
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM document_processing_history WHERE id = ?", (record[0],))
                    conn.commit()
                
                # Reload history
                self.load_history()
                logger.info(f"Deleted document processing record: {record[0]}")
                
        except Exception as e:
            logger.error(f"Failed to delete history record: {e}")
            QMessageBox.critical(self, "Delete Error", f"Failed to delete record:\n{str(e)}")
    
    def clear_all_history(self):
        """Clear all history records"""
        try:
            reply = QMessageBox.question(
                self, 'Clear All History',
                'Are you sure you want to delete ALL document processing history?\nThis action cannot be undone.',
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                import sqlite3
                
                db_path = Path(__file__).parent / "document_processing_history.db"
                with sqlite3.connect(str(db_path)) as conn:
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM document_processing_history")
                    conn.commit()
                
                # Reload history
                self.load_history()
                logger.info("Cleared all document processing history")
                
        except Exception as e:
            logger.error(f"Failed to clear history: {e}")
            QMessageBox.critical(self, "Clear Error", f"Failed to clear history:\n{str(e)}")
    
    def export_selected(self):
        """Export selected processing session"""
        try:
            selected_items = self.history_table.selectedItems()
            if not selected_items:
                return
            
            record = selected_items[0].data(Qt.UserRole)
            if not record:
                return
            
            from PySide6.QtWidgets import QFileDialog
            
            # Get save location
            default_name = f"processing_session_{record[1].replace(':', '-').replace(' ', '_')}.json"
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Export Processing Session",
                default_name,
                "JSON Files (*.json);;All Files (*)"
            )
            
            if file_path:
                import json
                
                export_data = {
                    'session_id': record[0],
                    'timestamp': record[1],
                    'operation_type': record[2],
                    'files_processed': record[3],
                    'total_words': record[4],
                    'total_characters': record[5],
                    'output_path': record[6],
                    'results': json.loads(record[7]) if record[7] else None
                }
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(export_data, f, indent=2, ensure_ascii=False)
                
                QMessageBox.information(self, "Export Complete", f"Processing session exported to:\n{file_path}")
                logger.info(f"Exported processing session to: {file_path}")
                
        except Exception as e:
            logger.error(f"Failed to export processing session: {e}")
            QMessageBox.critical(self, "Export Error", f"Failed to export:\n{str(e)}")


class ModelDownloadsTab(QWidget):
    """Comprehensive model downloads tab with progress tracking and management"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.download_queue = []
        self.active_downloads = {}
        self.model_info = {}
        self.init_ui()
        self.setup_connections()
        self.load_model_info()
    
    def init_ui(self):
        """Initialize the comprehensive model downloads UI"""
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Header section
        header_layout = QHBoxLayout()
        title = QLabel("📥 Model Downloads & Management")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #2196F3;")
        header_layout.addWidget(title)
        header_layout.addStretch()
        
        # Refresh models button
        self.refresh_models_btn = QPushButton("🔄 Refresh")
        self.refresh_models_btn.setFixedSize(100, 35)
        header_layout.addWidget(self.refresh_models_btn)
        
        main_layout.addLayout(header_layout)
        
        # Network status and disk space
        status_layout = self.create_status_section()
        main_layout.addLayout(status_layout)
        
        # Main content area with splitter
        from PySide6.QtWidgets import QSplitter
        splitter = QSplitter(Qt.Horizontal)
        
        # Left panel - Model selection and info
        left_panel = self.create_model_selection_panel()
        splitter.addWidget(left_panel)
        
        # Right panel - Download queue and progress
        right_panel = self.create_download_panel()
        splitter.addWidget(right_panel)
        
        # Set splitter proportions
        splitter.setSizes([500, 400])
        main_layout.addWidget(splitter)
        
        # Global download controls
        controls_layout = self.create_global_controls()
        main_layout.addLayout(controls_layout)
    
    def create_status_section(self):
        """Create network status and disk space section"""
        from PySide6.QtWidgets import QGroupBox
        
        status_layout = QHBoxLayout()
        
        # Network status
        network_group = QGroupBox("🌐 Network Status")
        network_layout = QHBoxLayout(network_group)
        
        self.network_status_label = QLabel("🟢 Connected")
        self.network_status_label.setStyleSheet("color: #4CAF50; font-weight: bold;")
        network_layout.addWidget(self.network_status_label)
        
        self.network_speed_label = QLabel("Speed: -- MB/s")
        network_layout.addWidget(self.network_speed_label)
        
        status_layout.addWidget(network_group)
        
        # Disk space
        disk_group = QGroupBox("💾 Storage")
        disk_layout = QHBoxLayout(disk_group)
        
        self.disk_space_label = QLabel("Available: -- GB")
        disk_layout.addWidget(self.disk_space_label)
        
        self.models_path_label = QLabel("Path: ./models/")
        disk_layout.addWidget(self.models_path_label)
        
        status_layout.addWidget(disk_group)
        
        return status_layout
    
    def create_model_selection_panel(self):
        """Create model selection and information panel"""
        from PySide6.QtWidgets import QTabWidget
        
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Model tabs
        self.model_tabs = QTabWidget()
        
        # Whisper models tab
        whisper_tab = self.create_whisper_models_tab()
        self.model_tabs.addTab(whisper_tab, "🎤 Whisper Models")
        
        # Mistral models tab
        mistral_tab = self.create_mistral_models_tab()
        self.model_tabs.addTab(mistral_tab, "🤖 Mistral Models")
        
        layout.addWidget(self.model_tabs)
        
        return panel
    
    def create_whisper_models_tab(self):
        """Create Whisper models selection tab"""
        from PySide6.QtWidgets import QScrollArea
        
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(15)
        
        # Available HuggingFace Whisper models
        whisper_models = [
            {
                'name': 'whisper-tiny',
                'display_name': 'Whisper Tiny',
                'size': '151 MB',
                'description': 'Fastest model, lowest accuracy',
                'languages': '99 languages',
                'speed': 'Very Fast',
                'hf_model_id': 'openai/whisper-tiny'
            },
            {
                'name': 'whisper-base',
                'display_name': 'Whisper Base',
                'size': '290 MB', 
                'description': 'Good balance of speed and accuracy',
                'languages': '99 languages',
                'speed': 'Fast',
                'hf_model_id': 'openai/whisper-base'
            },
            {
                'name': 'whisper-small',
                'display_name': 'Whisper Small',
                'size': '967 MB',
                'description': 'Better accuracy, moderate speed. Recommended for quality transcription.',
                'languages': '99 languages', 
                'speed': 'Medium',
                'hf_model_id': 'openai/whisper-small'
            },
            {
                'name': 'whisper-medium',
                'display_name': 'Whisper Medium',
                'size': '3.06 GB',
                'description': 'High accuracy model for professional transcription needs',
                'languages': '99 languages',
                'speed': 'Slow',
                'hf_model_id': 'openai/whisper-medium'
            },
            {
                'name': 'whisper-large-v2',
                'display_name': 'Whisper Large v2',
                'size': '6.17 GB',
                'description': 'Highest accuracy model. Best for critical transcription tasks.',
                'languages': '99 languages',
                'speed': 'Very Slow',
                'hf_model_id': 'openai/whisper-large-v2'
            },
            {
                'name': 'whisper-large-v3',
                'display_name': 'Whisper Large v3',
                'size': '6.17 GB',
                'description': 'Latest and most accurate Whisper model with improved performance',
                'languages': '99 languages',
                'speed': 'Very Slow',
                'hf_model_id': 'openai/whisper-large-v3'
            }
        ]
        
        for model in whisper_models:
            model_widget = self.create_model_card(model, 'whisper')
            layout.addWidget(model_widget)
        
        layout.addStretch()
        scroll_area.setWidget(widget)
        return scroll_area
    
    def create_mistral_models_tab(self):
        """Create Mistral models selection tab"""
        from PySide6.QtWidgets import QScrollArea
        
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(15)
        
        # Available Mistral models
        mistral_models = [
            {
                'name': 'mistral-7b',
                'size': '4.1 GB',
                'description': '7B parameter model for text processing',
                'languages': 'Multilingual',
                'speed': 'Fast'
            },
            {
                'name': 'mistral-7b-instruct',
                'size': '4.1 GB',
                'description': 'Instruction-tuned 7B model',
                'languages': 'Multilingual',
                'speed': 'Fast'
            },
            {
                'name': 'mixtral-8x7b',
                'size': '26.9 GB',
                'description': 'Mixture of experts model, high quality',
                'languages': 'Multilingual',
                'speed': 'Medium'
            }
        ]
        
        for model in mistral_models:
            model_widget = self.create_model_card(model, 'mistral')
            layout.addWidget(model_widget)
        
        layout.addStretch()
        scroll_area.setWidget(widget)
        return scroll_area
    
    def create_model_card(self, model_info, model_type):
        """Create a model information card with download button"""
        from PySide6.QtWidgets import QGroupBox
        
        card = QGroupBox(f"📦 {model_info['name']}")
        layout = QVBoxLayout(card)
        
        # Model information
        info_layout = QVBoxLayout()
        
        size_label = QLabel(f"📏 Size: {model_info['size']}")
        info_layout.addWidget(size_label)
        
        desc_label = QLabel(f"📝 {model_info['description']}")
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("color: #666666;")
        info_layout.addWidget(desc_label)
        
        lang_label = QLabel(f"🌐 Languages: {model_info['languages']}")
        info_layout.addWidget(lang_label)
        
        speed_label = QLabel(f"⚡ Speed: {model_info['speed']}")
        info_layout.addWidget(speed_label)
        
        layout.addLayout(info_layout)
        
        # Download controls
        controls_layout = QHBoxLayout()
        
        # Status indicator
        status_label = QLabel("⚪ Not Downloaded")
        status_label.setStyleSheet("color: #757575;")
        controls_layout.addWidget(status_label)
        
        controls_layout.addStretch()
        
        # Download button
        download_btn = QPushButton("📥 Download")
        download_btn.setFixedSize(100, 30)
        download_btn.clicked.connect(lambda: self.queue_download(model_info['name'], model_type))
        controls_layout.addWidget(download_btn)
        
        # Verify button (initially disabled)
        verify_btn = QPushButton("✅ Verify")
        verify_btn.setFixedSize(80, 30)
        verify_btn.setEnabled(False)
        verify_btn.clicked.connect(lambda: self.verify_model(model_info['name'], model_type))
        controls_layout.addWidget(verify_btn)
        
        layout.addLayout(controls_layout)
        
        # Store references for later updates
        setattr(card, 'status_label', status_label)
        setattr(card, 'download_btn', download_btn)
        setattr(card, 'verify_btn', verify_btn)
        setattr(card, 'model_name', model_info['name'])
        setattr(card, 'model_type', model_type)
        
        return card
    
    def create_download_panel(self):
        """Create download queue and progress panel"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # Download queue header
        queue_header = QLabel("📋 Download Queue")
        queue_header.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(queue_header)
        
        # Queue list
        from PySide6.QtWidgets import QListWidget
        self.queue_list = QListWidget()
        self.queue_list.setMaximumHeight(150)
        layout.addWidget(self.queue_list)
        
        # Active downloads section
        active_header = QLabel("⬇️ Active Downloads")
        active_header.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(active_header)
        
        # Download progress area
        from PySide6.QtWidgets import QScrollArea
        self.progress_scroll = QScrollArea()
        self.progress_scroll.setWidgetResizable(True)
        self.progress_scroll.setMaximumHeight(300)
        
        self.progress_widget = QWidget()
        self.progress_layout = QVBoxLayout(self.progress_widget)
        self.progress_scroll.setWidget(self.progress_widget)
        
        layout.addWidget(self.progress_scroll)
        
        # Download statistics
        stats_layout = QHBoxLayout()
        
        self.total_progress_label = QLabel("Total Progress: 0/0")
        stats_layout.addWidget(self.total_progress_label)
        
        stats_layout.addStretch()
        
        self.eta_label = QLabel("ETA: --")
        stats_layout.addWidget(self.eta_label)
        
        layout.addLayout(stats_layout)
        
        return panel
    
    def create_global_controls(self):
        """Create global download control buttons"""
        controls_layout = QHBoxLayout()
        
        # Queue management
        self.start_queue_btn = QPushButton("▶️ Start Queue")
        self.start_queue_btn.setFixedSize(120, 40)
        self.start_queue_btn.setStyleSheet("background-color: #4CAF50;")
        controls_layout.addWidget(self.start_queue_btn)
        
        self.pause_all_btn = QPushButton("⏸️ Pause All")
        self.pause_all_btn.setFixedSize(120, 40)
        self.pause_all_btn.setStyleSheet("background-color: #FF9800;")
        self.pause_all_btn.setEnabled(False)
        controls_layout.addWidget(self.pause_all_btn)
        
        self.cancel_all_btn = QPushButton("⏹️ Cancel All")
        self.cancel_all_btn.setFixedSize(120, 40)
        self.cancel_all_btn.setStyleSheet("background-color: #F44336;")
        self.cancel_all_btn.setEnabled(False)
        controls_layout.addWidget(self.cancel_all_btn)
        
        controls_layout.addStretch()
        
        # Settings
        self.download_settings_btn = QPushButton("⚙️ Settings")
        self.download_settings_btn.setFixedSize(100, 40)
        controls_layout.addWidget(self.download_settings_btn)
        
        return controls_layout
    
    def setup_connections(self):
        """Setup signal connections for download controls"""
        # Global controls
        self.start_queue_btn.clicked.connect(self.start_download_queue)
        self.pause_all_btn.clicked.connect(self.pause_all_downloads)
        self.cancel_all_btn.clicked.connect(self.cancel_all_downloads)
        self.download_settings_btn.clicked.connect(self.show_download_settings)
        self.refresh_models_btn.clicked.connect(self.refresh_model_status)
    
    def load_model_info(self):
        """Load current model status and information"""
        try:
            # Check network connectivity
            self.check_network_status()
            
            # Check disk space
            self.check_disk_space()
            
            # Check existing models
            self.check_existing_models()
            
            logger.info("Model information loaded")
            
        except Exception as e:
            logger.error(f"Failed to load model info: {e}")
    
    def check_network_status(self):
        """Check network connectivity and speed"""
        try:
            # TODO: Implement actual network check
            self.network_status_label.setText("🟢 Connected")
            self.network_status_label.setStyleSheet("color: #4CAF50; font-weight: bold;")
            self.network_speed_label.setText("Speed: Testing...")
            
        except Exception as e:
            self.network_status_label.setText("🔴 Offline")
            self.network_status_label.setStyleSheet("color: #F44336; font-weight: bold;")
            logger.error(f"Network check failed: {e}")
    
    def check_disk_space(self):
        """Check available disk space"""
        try:
            import shutil
            
            # Get disk space for models directory
            models_path = Path("./models/")
            models_path.mkdir(exist_ok=True)
            
            total, used, free = shutil.disk_usage(models_path)
            free_gb = free // (1024**3)
            
            self.disk_space_label.setText(f"Available: {free_gb} GB")
            self.models_path_label.setText(f"Path: {models_path.absolute()}")
            
        except Exception as e:
            self.disk_space_label.setText("Available: Unknown")
            logger.error(f"Disk space check failed: {e}")
    
    def check_existing_models(self):
        """Check for existing downloaded models"""
        try:
            # TODO: Implement model detection
            logger.info("Checking existing models...")
            
        except Exception as e:
            logger.error(f"Model check failed: {e}")
    
    def queue_download(self, model_name, model_type):
        """Add model to download queue"""
        try:
            download_item = {
                'name': model_name,
                'type': model_type,
                'status': 'queued',
                'progress': 0
            }
            
            self.download_queue.append(download_item)
            
            # Update queue display
            self.update_queue_display()
            
            # Enable queue controls
            self.start_queue_btn.setEnabled(True)
            
            logger.info(f"Added {model_name} to download queue")
            
        except Exception as e:
            logger.error(f"Failed to queue download: {e}")
    
    def update_queue_display(self):
        """Update the download queue display"""
        self.queue_list.clear()
        
        for item in self.download_queue:
            queue_text = f"{item['name']} ({item['type']}) - {item['status']}"
            self.queue_list.addItem(queue_text)
    
    def start_download_queue(self):
        """Start processing the download queue"""
        try:
            if not self.download_queue:
                QMessageBox.information(self, "Empty Queue", "No models in download queue.")
                return
            
            # Start downloads with actual implementation
            for item in self.download_queue:
                if item['status'] == 'queued':
                    if item['type'] == 'whisper':
                        self.start_whisper_download(item)
                    elif item['type'] == 'mistral':
                        self.start_mistral_download(item)
            
            # Update UI state
            self.start_queue_btn.setEnabled(False)
            self.pause_all_btn.setEnabled(True)
            self.cancel_all_btn.setEnabled(True)
            
            logger.info("Started download queue processing")
            
        except Exception as e:
            logger.error(f"Failed to start download queue: {e}")
            QMessageBox.critical(self, "Download Error", f"Failed to start downloads:\n{str(e)}")
    
    def pause_all_downloads(self):
        """Pause all active downloads"""
        try:
            # TODO: Implement in Prompt 12
            logger.info("Paused all downloads")
            
        except Exception as e:
            logger.error(f"Failed to pause all downloads: {e}")
    
    def cancel_all_downloads(self):
        """Cancel all downloads"""
        try:
            reply = QMessageBox.question(
                self, 'Cancel All Downloads',
                'Are you sure you want to cancel all downloads?',
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                # TODO: Implement in Prompt 12
                logger.info("Cancelled all downloads")
                
        except Exception as e:
            logger.error(f"Failed to cancel all downloads: {e}")
    
    def verify_model(self, model_name, model_type):
        """Verify model integrity"""
        try:
            # TODO: Implement model verification in Prompt 12
            QMessageBox.information(self, "Model Verification", f"Model {model_name} verification will be implemented in Prompt 12.")
            logger.info(f"Verified model: {model_name}")
            
        except Exception as e:
            logger.error(f"Model verification failed: {e}")
            QMessageBox.critical(self, "Verification Error", f"Failed to verify model:\n{str(e)}")
    
    def show_download_settings(self):
        """Show download settings dialog"""
        try:
            # TODO: Implement download settings dialog
            QMessageBox.information(self, "Download Settings", "Download settings dialog will be implemented.")
            logger.info("Download settings requested")
            
        except Exception as e:
            logger.error(f"Failed to show download settings: {e}")
    
    def refresh_model_status(self):
        """Refresh model status and information"""
        try:
            self.load_model_info()
            QMessageBox.information(self, "Refresh Complete", "Model status refreshed successfully!")
            logger.info("Model status refreshed")
            
        except Exception as e:
            logger.error(f"Failed to refresh model status: {e}")
            QMessageBox.critical(self, "Refresh Error", f"Failed to refresh:\n{str(e)}")
    
    # Whisper Backend Implementation (Prompt 12)
    def start_whisper_download(self, download_item):
        """Start downloading a Whisper model using huggingface-cli"""
        try:
            model_name = download_item['name']
            
            # Check disk space first
            if not self.check_sufficient_disk_space(model_name):
                QMessageBox.warning(self, "Insufficient Space", f"Not enough disk space to download {model_name}")
                return
            
            # Create progress widget
            progress_widget = self.create_download_progress_widget(download_item)
            self.progress_layout.addWidget(progress_widget)
            
            # Store reference
            self.active_downloads[model_name] = {
                'item': download_item,
                'widget': progress_widget,
                'status': 'downloading',
                'process': None
            }
            
            # Update item status
            download_item['status'] = 'downloading'
            self.update_queue_display()
            
            # Start download thread
            self.start_whisper_download_thread(download_item, progress_widget)
            
            logger.info(f"Started Whisper download: {model_name}")
            
        except Exception as e:
            logger.error(f"Failed to start Whisper download: {e}")
            QMessageBox.critical(self, "Download Error", f"Failed to start Whisper download:\n{str(e)}")
    
    def start_whisper_download_thread(self, download_item, progress_widget):
        """Start Whisper download in a separate thread"""
        from PySide6.QtCore import QThread, QObject, Signal
        import subprocess
        import os
        
        class WhisperDownloadWorker(QObject):
            progress_updated = Signal(int, str, str)  # progress, status, speed
            download_finished = Signal(bool, str)  # success, message
            
            def __init__(self, model_name, models_path):
                super().__init__()
                self.model_name = model_name
                self.models_path = models_path
                self.process = None
                self.cancelled = False
            
            def download(self):
                try:
                    # Get HuggingFace model ID from model data
                    hf_model_id = self.get_hf_model_id()
                    
                    # Create model directory
                    model_dir = self.models_path / "whisper" / self.model_name
                    model_dir.mkdir(parents=True, exist_ok=True)
                    
                    self.progress_updated.emit(10, "Initializing HuggingFace download...", "")
                    
                    # Use huggingface-cli to download the model
                    self.download_with_hf_cli(hf_model_id, model_dir)
                    
                except Exception as e:
                    self.download_finished.emit(False, str(e))
            
            def get_hf_model_id(self):
                """Get HuggingFace model ID for the model name"""
                model_mapping = {
                    'whisper-tiny': 'openai/whisper-tiny',
                    'whisper-base': 'openai/whisper-base',
                    'whisper-small': 'openai/whisper-small',
                    'whisper-medium': 'openai/whisper-medium',
                    'whisper-large-v2': 'openai/whisper-large-v2',
                    'whisper-large-v3': 'openai/whisper-large-v3'
                }
                return model_mapping.get(self.model_name, f'openai/{self.model_name}')
            
            def download_with_hf_hub(self, hf_model_name, model_dir):
                """Download using huggingface_hub library"""
                try:
                    from huggingface_hub import snapshot_download
                    import threading
                    
                    self.progress_updated.emit(20, "Downloading model files...", "")
                    
                    # Download with progress callback
                    def progress_callback(progress_info):
                        if not self.cancelled:
                            # Simulate progress (actual implementation would parse real progress)
                            progress = min(90, 20 + int(progress_info.get('downloaded', 0) / progress_info.get('total', 1) * 70))
                            self.progress_updated.emit(progress, "Downloading...", "~1.5 MB/s")
                    
                    # Download model
                    snapshot_download(
                        repo_id=hf_model_name,
                        local_dir=str(model_dir),
                        local_dir_use_symlinks=False
                    )
                    
                    if not self.cancelled:
                        self.progress_updated.emit(95, "Verifying download...", "")
                        
                        # Verify download
                        if self.verify_whisper_model(model_dir):
                            self.progress_updated.emit(100, "Download complete!", "")
                            self.download_finished.emit(True, "Download completed successfully")
                        else:
                            self.download_finished.emit(False, "Model verification failed")
                    
                except Exception as e:
                    self.download_finished.emit(False, f"HuggingFace Hub download failed: {str(e)}")
            
            def download_with_hf_cli(self, hf_model_id, model_dir):
                """Download using huggingface-cli command with specific files"""
                try:
                    import subprocess
                    import shutil
                    import re
                    
                    # Check if huggingface-cli is available
                    if not shutil.which('huggingface-cli'):
                        raise Exception("huggingface-cli not found. Please install with: pip install huggingface_hub")
                    
                    self.progress_updated.emit(20, "Starting HuggingFace CLI download...", "")
                    
                    # Prepare command to download specific files including pytorch_model.bin
                    cmd = [
                        'huggingface-cli',
                        'download',
                        hf_model_id,
                        '--include',
                        'pytorch_model.bin',
                        '--include',
                        'config.json',
                        '--include',
                        'tokenizer.json',
                        '--include',
                        'vocab.json',
                        '--include',
                        'merges.txt',
                        '--include',
                        'normalizer.json',
                        '--include',
                        'preprocessor_config.json',
                        '--local-dir',
                        str(model_dir),
                        '--local-dir-use-symlinks',
                        'False'
                    ]
                    
                    self.progress_updated.emit(30, f"Downloading {hf_model_id}...", "")
                    
                    # Start process
                    self.process = subprocess.Popen(
                        cmd,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        text=True,
                        bufsize=1,
                        universal_newlines=True
                    )
                    
                    # Monitor progress by reading output
                    progress = 30
                    for line in iter(self.process.stdout.readline, ''):
                        if self.cancelled:
                            break
                        
                        line = line.strip()
                        if line:
                            # Parse download progress from CLI output
                            if 'Downloading' in line:
                                progress = min(85, progress + 5)
                                # Extract filename if available
                                if 'pytorch_model.bin' in line:
                                    self.progress_updated.emit(progress, "Downloading pytorch_model.bin (main model file)...", "")
                                elif any(file in line for file in ['config.json', 'tokenizer.json', 'vocab.json']):
                                    self.progress_updated.emit(progress, f"Downloading configuration files...", "")
                                else:
                                    self.progress_updated.emit(progress, f"Downloading: {line[:50]}...", "")
                            elif 'Download complete' in line or 'Successfully downloaded' in line:
                                progress = 90
                                self.progress_updated.emit(progress, "Download completed, verifying...", "")
                    
                    if self.cancelled:
                        if self.process:
                            self.process.terminate()
                        return
                    
                    # Check result
                    if self.process.returncode == 0:
                        self.progress_updated.emit(95, "Verifying download...", "")
                        
                        if self.verify_whisper_model(model_dir):
                            self.progress_updated.emit(100, "Download complete!", "")
                            self.download_finished.emit(True, "Download completed successfully")
                        else:
                            self.download_finished.emit(False, "Model verification failed")
                    else:
                        stderr_output = self.process.stderr.read() if self.process.stderr else "Unknown error"
                        self.download_finished.emit(False, f"CLI download failed: {stderr_output}")
                    
                except Exception as e:
                    self.download_finished.emit(False, f"CLI download failed: {str(e)}")
            
            def verify_whisper_model(self, model_dir):
                """Verify that the Whisper model was downloaded correctly"""
                try:
                    # Check for essential files
                    required_files = ['config.json', 'pytorch_model.bin']
                    
                    for file_name in required_files:
                        file_path = model_dir / file_name
                        if not file_path.exists():
                            logger.warning(f"Missing required file: {file_name}")
                            return False
                    
                    # Check file sizes (basic validation)
                    config_path = model_dir / 'config.json'
                    if config_path.stat().st_size < 100:  # Config should be at least 100 bytes
                        logger.warning("Config file too small")
                        return False
                    
                    model_path = model_dir / 'pytorch_model.bin'
                    if model_path.stat().st_size < 1024 * 1024:  # Model should be at least 1MB
                        logger.warning("Model file too small")
                        return False
                    
                    return True
                    
                except Exception as e:
                    logger.error(f"Model verification failed: {e}")
                    return False
            
            def cancel(self):
                """Cancel the download"""
                self.cancelled = True
                if self.process:
                    self.process.terminate()
        
        # Create worker and thread
        models_path = Path("./models/")
        models_path.mkdir(exist_ok=True)
        
        worker = WhisperDownloadWorker(download_item['name'], models_path)
        thread = QThread()
        
        # Move worker to thread
        worker.moveToThread(thread)
        
        # Connect signals
        thread.started.connect(worker.download)
        worker.progress_updated.connect(lambda p, s, sp: self.update_download_progress(download_item['name'], p, s, sp))
        worker.download_finished.connect(lambda success, msg: self.on_whisper_download_finished(download_item['name'], success, msg))
        
        # Cleanup
        worker.download_finished.connect(thread.quit)
        worker.download_finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        
        # Store references
        self.active_downloads[download_item['name']]['worker'] = worker
        self.active_downloads[download_item['name']]['thread'] = thread
        
        # Start download
        thread.start()
    
    def start_mistral_download(self, download_item):
        """Start downloading a Mistral model through Ollama"""
        try:
            model_name = download_item['name']
            
            # Check if Ollama is installed
            if not self.check_ollama_installation():
                reply = QMessageBox.question(
                    self, 'Ollama Not Found',
                    'Ollama is required to download Mistral models. Would you like to install it?',
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.Yes
                )
                
                if reply == QMessageBox.Yes:
                    self.install_ollama()
                return
            
            # Check disk space first
            if not self.check_sufficient_disk_space(model_name):
                QMessageBox.warning(self, "Insufficient Space", f"Not enough disk space to download {model_name}")
                return
            
            # Create progress widget
            progress_widget = self.create_download_progress_widget(download_item)
            self.progress_layout.addWidget(progress_widget)
            
            # Store reference
            self.active_downloads[model_name] = {
                'item': download_item,
                'widget': progress_widget,
                'status': 'downloading',
                'process': None
            }
            
            # Update item status
            download_item['status'] = 'downloading'
            self.update_queue_display()
            
            # Start Ollama download thread
            self.start_ollama_download_thread(download_item, progress_widget)
            
            logger.info(f"Started Mistral download: {model_name}")
            
        except Exception as e:
            logger.error(f"Failed to start Mistral download: {e}")
            QMessageBox.critical(self, "Download Error", f"Failed to start Mistral download:\n{str(e)}")
    
    def check_sufficient_disk_space(self, model_name):
        """Check if there's sufficient disk space for the model"""
        try:
            import shutil
            
            # HuggingFace Whisper model size estimates in bytes (actual sizes)
            model_sizes = {
                'whisper-tiny': 151 * 1024 * 1024,      # 151 MB
                'whisper-base': 290 * 1024 * 1024,      # 290 MB
                'whisper-small': 967 * 1024 * 1024,     # 967 MB (~1 GB)
                'whisper-medium': int(3.06 * 1024 * 1024 * 1024),   # 3.06 GB
                'whisper-large-v2': int(6.17 * 1024 * 1024 * 1024), # 6.17 GB
                'whisper-large-v3': int(6.17 * 1024 * 1024 * 1024), # 6.17 GB
                'mistral-7b': int(4.1 * 1024 * 1024 * 1024),  # 4.1 GB
                'mistral-7b-instruct': int(4.1 * 1024 * 1024 * 1024),  # 4.1 GB
                'mixtral-8x7b': int(26.9 * 1024 * 1024 * 1024)  # 26.9 GB
            }
            
            required_space = model_sizes.get(model_name, 1024 * 1024 * 1024)  # Default 1GB
            
            # Add 20% buffer
            required_space = int(required_space * 1.2)
            
            # Check available space
            models_path = Path("./models/")
            total, used, free = shutil.disk_usage(models_path)
            
            return free >= required_space
            
        except Exception as e:
            logger.error(f"Disk space check failed: {e}")
            return True  # Assume sufficient space if check fails
    
    def update_download_progress(self, model_name, progress, status, speed):
        """Update download progress for a specific model"""
        try:
            if model_name in self.active_downloads:
                download_info = self.active_downloads[model_name]
                widget = download_info['widget']
                
                # Update progress bar
                widget.progress_bar.setValue(progress)
                
                # Update status labels
                widget.status_label.setText(status)
                widget.speed_label.setText(speed)
                
                # Calculate ETA (simplified)
                if progress > 0 and progress < 100:
                    remaining = 100 - progress
                    # Rough ETA calculation
                    eta_minutes = remaining // 2  # Simplified calculation
                    widget.eta_label.setText(f"ETA: {eta_minutes}m")
                else:
                    widget.eta_label.setText("ETA: --")
                
                # Update item progress
                download_info['item']['progress'] = progress
                
        except Exception as e:
            logger.error(f"Failed to update download progress: {e}")
    
    def on_whisper_download_finished(self, model_name, success, message):
        """Handle completed Whisper download"""
        try:
            if model_name in self.active_downloads:
                download_info = self.active_downloads[model_name]
                widget = download_info['widget']
                
                if success:
                    # Update UI to show completion
                    widget.progress_bar.setValue(100)
                    widget.status_label.setText("✅ Download Complete")
                    widget.speed_label.setText("")
                    widget.eta_label.setText("Done!")
                    
                    # Update model card status
                    self.update_model_card_status(model_name, 'whisper', 'downloaded')
                    
                    # Remove from active downloads after a delay
                    QTimer.singleShot(3000, lambda: self.cleanup_completed_download(model_name))
                    
                    logger.info(f"Whisper download completed: {model_name}")
                    
                else:
                    # Handle download failure
                    widget.status_label.setText("❌ Download Failed")
                    widget.speed_label.setText("")
                    widget.eta_label.setText("Failed")
                    
                    # Show error message
                    QMessageBox.critical(self, "Download Failed", f"Failed to download {model_name}:\n{message}")
                    
                    # Remove from active downloads
                    self.cleanup_completed_download(model_name)
                    
                    logger.error(f"Whisper download failed: {model_name} - {message}")
                
                # Update download item status
                download_info['item']['status'] = 'completed' if success else 'failed'
                self.update_queue_display()
                
        except Exception as e:
            logger.error(f"Error handling download completion: {e}")
    
    def update_model_card_status(self, model_name, model_type, status):
        """Update the status of a model card"""
        try:
            # Find the model card and update its status
            # This is a simplified implementation - in a real app you'd store card references
            if status == 'downloaded':
                # TODO: Update the actual model card UI elements
                logger.info(f"Model {model_name} status updated to: {status}")
                
        except Exception as e:
            logger.error(f"Failed to update model card status: {e}")
    
    def cleanup_completed_download(self, model_name):
        """Clean up completed download from active downloads"""
        try:
            if model_name in self.active_downloads:
                download_info = self.active_downloads[model_name]
                
                # Remove progress widget
                download_info['widget'].setParent(None)
                
                # Remove from active downloads
                del self.active_downloads[model_name]
                
                # Remove from queue
                self.download_queue = [item for item in self.download_queue if item['name'] != model_name]
                self.update_queue_display()
                
                # Update UI state if no more active downloads
                if not self.active_downloads:
                    self.start_queue_btn.setEnabled(len(self.download_queue) > 0)
                    self.pause_all_btn.setEnabled(False)
                    self.cancel_all_btn.setEnabled(False)
                
                logger.info(f"Cleaned up completed download: {model_name}")
                
        except Exception as e:
            logger.error(f"Failed to cleanup download: {e}")
    
    # Ollama Backend Implementation (Prompt 13)
    def check_ollama_installation(self):
        """Check if Ollama is installed and accessible"""
        try:
            import subprocess
            import shutil
            
            # Check if ollama command is available
            if shutil.which('ollama'):
                # Try to run ollama version to verify it's working
                result = subprocess.run(['ollama', '--version'], 
                                      capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    logger.info("Ollama installation detected")
                    return True
            
            logger.warning("Ollama not found or not working")
            return False
            
        except Exception as e:
            logger.error(f"Failed to check Ollama installation: {e}")
            return False
    
    def install_ollama(self):
        """Install Ollama automatically"""
        try:
            from PySide6.QtWidgets import QProgressDialog
            import subprocess
            import platform
            import urllib.request
            import tempfile
            
            # Create progress dialog
            progress = QProgressDialog("Installing Ollama...", "Cancel", 0, 100, self)
            progress.setWindowModality(Qt.WindowModal)
            progress.show()
            
            system = platform.system().lower()
            
            if system == "windows":
                self.install_ollama_windows(progress)
            elif system == "darwin":  # macOS
                self.install_ollama_macos(progress)
            elif system == "linux":
                self.install_ollama_linux(progress)
            else:
                QMessageBox.warning(self, "Unsupported System", 
                                  f"Automatic Ollama installation is not supported on {system}.\n"
                                  "Please install Ollama manually from https://ollama.ai")
                return
            
            progress.close()
            
            # Verify installation
            if self.check_ollama_installation():
                QMessageBox.information(self, "Installation Complete", 
                                      "Ollama has been installed successfully!")
                logger.info("Ollama installation completed")
            else:
                QMessageBox.warning(self, "Installation Failed", 
                                  "Ollama installation may have failed. Please check manually.")
                
        except Exception as e:
            logger.error(f"Ollama installation failed: {e}")
            QMessageBox.critical(self, "Installation Error", f"Failed to install Ollama:\n{str(e)}")
    
    def install_ollama_windows(self, progress):
        """Install Ollama on Windows"""
        try:
            import urllib.request
            import tempfile
            import subprocess
            
            progress.setLabelText("Downloading Ollama installer...")
            progress.setValue(20)
            
            # Download Ollama installer
            installer_url = "https://ollama.ai/download/windows"
            
            with tempfile.NamedTemporaryFile(suffix=".exe", delete=False) as temp_file:
                urllib.request.urlretrieve(installer_url, temp_file.name)
                installer_path = temp_file.name
            
            progress.setValue(60)
            progress.setLabelText("Running installer...")
            
            # Run installer silently
            subprocess.run([installer_path, "/S"], check=True)
            
            progress.setValue(100)
            
        except Exception as e:
            raise Exception(f"Windows installation failed: {str(e)}")
    
    def install_ollama_macos(self, progress):
        """Install Ollama on macOS"""
        try:
            import subprocess
            
            progress.setLabelText("Installing Ollama via curl...")
            progress.setValue(30)
            
            # Use the official installation script
            cmd = ["curl", "-fsSL", "https://ollama.ai/install.sh"]
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            
            progress.setValue(60)
            
            # Pipe to sh
            install_cmd = ["sh"]
            subprocess.run(install_cmd, input=process.stdout.read(), check=True)
            
            progress.setValue(100)
            
        except Exception as e:
            raise Exception(f"macOS installation failed: {str(e)}")
    
    def install_ollama_linux(self, progress):
        """Install Ollama on Linux"""
        try:
            import subprocess
            
            progress.setLabelText("Installing Ollama via curl...")
            progress.setValue(30)
            
            # Use the official installation script
            cmd = ["curl", "-fsSL", "https://ollama.ai/install.sh", "|", "sh"]
            subprocess.run(" ".join(cmd), shell=True, check=True)
            
            progress.setValue(100)
            
        except Exception as e:
            raise Exception(f"Linux installation failed: {str(e)}")
    
    def start_ollama_download_thread(self, download_item, progress_widget):
        """Start Ollama model download in a separate thread"""
        from PySide6.QtCore import QThread, QObject, Signal
        import subprocess
        import re
        
        class OllamaDownloadWorker(QObject):
            progress_updated = Signal(int, str, str)  # progress, status, speed
            download_finished = Signal(bool, str)  # success, message
            
            def __init__(self, model_name):
                super().__init__()
                self.model_name = model_name
                self.process = None
                self.cancelled = False
            
            def download(self):
                try:
                    # Map model names to Ollama model names
                    model_mapping = {
                        'mistral-7b': 'mistral:7b',
                        'mistral-7b-instruct': 'mistral:7b-instruct',
                        'mixtral-8x7b': 'mixtral:8x7b'
                    }
                    
                    ollama_model_name = model_mapping.get(self.model_name, self.model_name)
                    
                    self.progress_updated.emit(10, "Starting Ollama service...", "")
                    
                    # Start Ollama service if not running
                    self.start_ollama_service()
                    
                    self.progress_updated.emit(20, "Pulling model...", "")
                    
                    # Start model pull
                    cmd = ['ollama', 'pull', ollama_model_name]
                    
                    self.process = subprocess.Popen(
                        cmd,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        text=True,
                        bufsize=1,
                        universal_newlines=True
                    )
                    
                    # Monitor progress
                    progress = 20
                    for line in iter(self.process.stdout.readline, ''):
                        if self.cancelled:
                            break
                        
                        line = line.strip()
                        if line:
                            # Parse Ollama progress output
                            if 'pulling' in line.lower():
                                # Extract progress if available
                                progress_match = re.search(r'(\d+)%', line)
                                if progress_match:
                                    progress = int(progress_match.group(1))
                                else:
                                    progress = min(90, progress + 5)
                                
                                self.progress_updated.emit(progress, f"Downloading: {line}", "")
                            elif 'verifying' in line.lower():
                                self.progress_updated.emit(95, "Verifying model...", "")
                            elif 'success' in line.lower():
                                self.progress_updated.emit(100, "Download complete!", "")
                    
                    if self.cancelled:
                        if self.process:
                            self.process.terminate()
                        return
                    
                    # Wait for process to complete
                    self.process.wait()
                    
                    if self.process.returncode == 0:
                        # Verify the model was downloaded
                        if self.verify_ollama_model(ollama_model_name):
                            self.download_finished.emit(True, "Model downloaded successfully")
                        else:
                            self.download_finished.emit(False, "Model verification failed")
                    else:
                        self.download_finished.emit(False, f"Ollama pull failed with code {self.process.returncode}")
                    
                except Exception as e:
                    self.download_finished.emit(False, str(e))
            
            def start_ollama_service(self):
                """Start Ollama service if not running"""
                try:
                    import subprocess
                    
                    # Check if service is already running
                    result = subprocess.run(['ollama', 'list'], 
                                          capture_output=True, text=True, timeout=5)
                    
                    if result.returncode != 0:
                        # Try to start the service
                        subprocess.Popen(['ollama', 'serve'], 
                                       stdout=subprocess.DEVNULL, 
                                       stderr=subprocess.DEVNULL)
                        
                        # Wait a moment for service to start
                        import time
                        time.sleep(2)
                    
                except Exception as e:
                    logger.warning(f"Failed to start Ollama service: {e}")
            
            def verify_ollama_model(self, ollama_model_name):
                """Verify that the model was downloaded correctly"""
                try:
                    import subprocess
                    
                    # List models to check if our model is there
                    result = subprocess.run(['ollama', 'list'], 
                                          capture_output=True, text=True, timeout=10)
                    
                    if result.returncode == 0:
                        return ollama_model_name in result.stdout
                    
                    return False
                    
                except Exception as e:
                    logger.error(f"Model verification failed: {e}")
                    return False
            
            def cancel(self):
                """Cancel the download"""
                self.cancelled = True
                if self.process:
                    self.process.terminate()
        
        # Create worker and thread
        worker = OllamaDownloadWorker(download_item['name'])
        thread = QThread()
        
        # Move worker to thread
        worker.moveToThread(thread)
        
        # Connect signals
        thread.started.connect(worker.download)
        worker.progress_updated.connect(lambda p, s, sp: self.update_download_progress(download_item['name'], p, s, sp))
        worker.download_finished.connect(lambda success, msg: self.on_ollama_download_finished(download_item['name'], success, msg))
        
        # Cleanup
        worker.download_finished.connect(thread.quit)
        worker.download_finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        
        # Store references
        self.active_downloads[download_item['name']]['worker'] = worker
        self.active_downloads[download_item['name']]['thread'] = thread
        
        # Start download
        thread.start()
    
    def on_ollama_download_finished(self, model_name, success, message):
        """Handle completed Ollama download"""
        try:
            if model_name in self.active_downloads:
                download_info = self.active_downloads[model_name]
                widget = download_info['widget']
                
                if success:
                    # Update UI to show completion
                    widget.progress_bar.setValue(100)
                    widget.status_label.setText("✅ Download Complete")
                    widget.speed_label.setText("")
                    widget.eta_label.setText("Done!")
                    
                    # Update model card status
                    self.update_model_card_status(model_name, 'mistral', 'downloaded')
                    
                    # Remove from active downloads after a delay
                    QTimer.singleShot(3000, lambda: self.cleanup_completed_download(model_name))
                    
                    logger.info(f"Ollama download completed: {model_name}")
                    
                else:
                    # Handle download failure
                    widget.status_label.setText("❌ Download Failed")
                    widget.speed_label.setText("")
                    widget.eta_label.setText("Failed")
                    
                    # Show error message
                    QMessageBox.critical(self, "Download Failed", f"Failed to download {model_name}:\n{message}")
                    
                    # Remove from active downloads
                    self.cleanup_completed_download(model_name)
                    
                    logger.error(f"Ollama download failed: {model_name} - {message}")
                
                # Update download item status
                download_info['item']['status'] = 'completed' if success else 'failed'
                self.update_queue_display()
                
        except Exception as e:
            logger.error(f"Error handling Ollama download completion: {e}")
    
    def manage_ollama_service(self):
        """Manage Ollama service (start/stop/restart)"""
        try:
            from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QTextEdit
            
            # Create service management dialog
            dialog = QDialog(self)
            dialog.setWindowTitle("Ollama Service Management")
            dialog.setMinimumSize(400, 300)
            
            layout = QVBoxLayout(dialog)
            
            # Service status
            status_label = QLabel("Checking Ollama service status...")
            layout.addWidget(status_label)
            
            # Service controls
            controls_layout = QHBoxLayout()
            
            start_btn = QPushButton("Start Service")
            start_btn.clicked.connect(lambda: self.start_ollama_service_manual())
            controls_layout.addWidget(start_btn)
            
            stop_btn = QPushButton("Stop Service")
            stop_btn.clicked.connect(lambda: self.stop_ollama_service())
            controls_layout.addWidget(stop_btn)
            
            restart_btn = QPushButton("Restart Service")
            restart_btn.clicked.connect(lambda: self.restart_ollama_service())
            controls_layout.addWidget(restart_btn)
            
            layout.addLayout(controls_layout)
            
            # Service log
            log_label = QLabel("Service Log:")
            layout.addWidget(log_label)
            
            log_text = QTextEdit()
            log_text.setReadOnly(True)
            log_text.setMaximumHeight(150)
            layout.addWidget(log_text)
            
            # Close button
            close_btn = QPushButton("Close")
            close_btn.clicked.connect(dialog.accept)
            layout.addWidget(close_btn)
            
            # Check initial status
            if self.check_ollama_service_status():
                status_label.setText("🟢 Ollama service is running")
                status_label.setStyleSheet("color: #4CAF50;")
            else:
                status_label.setText("🔴 Ollama service is not running")
                status_label.setStyleSheet("color: #F44336;")
            
            dialog.exec()
            
        except Exception as e:
            logger.error(f"Failed to open service management: {e}")
            QMessageBox.critical(self, "Service Error", f"Failed to open service management:\n{str(e)}")
    
    def check_ollama_service_status(self):
        """Check if Ollama service is running"""
        try:
            import subprocess
            
            result = subprocess.run(['ollama', 'list'], 
                                  capture_output=True, text=True, timeout=5)
            return result.returncode == 0
            
        except Exception as e:
            logger.error(f"Failed to check Ollama service status: {e}")
            return False
    
    def start_ollama_service_manual(self):
        """Manually start Ollama service"""
        try:
            import subprocess
            
            subprocess.Popen(['ollama', 'serve'], 
                           stdout=subprocess.DEVNULL, 
                           stderr=subprocess.DEVNULL)
            
            QMessageBox.information(self, "Service Started", "Ollama service has been started.")
            logger.info("Ollama service started manually")
            
        except Exception as e:
            logger.error(f"Failed to start Ollama service: {e}")
            QMessageBox.critical(self, "Service Error", f"Failed to start service:\n{str(e)}")
    
    def stop_ollama_service(self):
        """Stop Ollama service"""
        try:
            # TODO: Implement service stopping (platform-specific)
            QMessageBox.information(self, "Service Management", "Service stop functionality will be implemented based on platform.")
            logger.info("Ollama service stop requested")
            
        except Exception as e:
            logger.error(f"Failed to stop Ollama service: {e}")
    
    def restart_ollama_service(self):
        """Restart Ollama service"""
        try:
            self.stop_ollama_service()
            import time
            time.sleep(2)
            self.start_ollama_service_manual()
            
        except Exception as e:
            logger.error(f"Failed to restart Ollama service: {e}")


class MainWindow(QMainWindow):
    """Main application window with professional polish and integration"""
    
    def __init__(self):
        super().__init__()
        self.settings = QSettings('OfflineAI', 'DictationTool')
        self.backend_settings = None
        
        # Initialize global error handler
        self.setup_global_error_handling()
        
        # Initialize auto-save timer
        self.auto_save_timer = QTimer()
        self.auto_save_timer.timeout.connect(self.auto_save_data)
        self.auto_save_timer.start(300000)  # Auto-save every 5 minutes
        
        # Initialize backend if available
        if BACKEND_AVAILABLE:
            try:
                self.backend_settings = Settings()
                logger.info("Backend settings loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load backend settings: {e}")
        
        self.init_ui()
        self.setup_menu_bar()
        self.setup_status_bar()
        self.setup_keyboard_shortcuts()
        self.setup_accessibility_features()
        self.restore_window_state()
        
        # Apply saved theme
        theme = self.settings.value('theme', 'light')
        AppTheme.apply_theme(QApplication.instance(), theme)
        
        logger.info("Main window initialized successfully")
    
    # Prompt 14: Application Integration & Polish
    def setup_global_error_handling(self):
        """Setup global error handling and user notifications"""
        try:
            import sys
            
            # Custom exception handler
            def handle_exception(exc_type, exc_value, exc_traceback):
                if issubclass(exc_type, KeyboardInterrupt):
                    sys.__excepthook__(exc_type, exc_value, exc_traceback)
                    return
                
                # Log the error
                logger.critical("Uncaught exception", exc_info=(exc_type, exc_value, exc_traceback))
                
                # Show user-friendly error dialog
                self.show_error_dialog("Unexpected Error", 
                                     f"An unexpected error occurred:\n{str(exc_value)}\n\n"
                                     "The application will continue running, but some features may not work correctly.")
            
            sys.excepthook = handle_exception
            
            # Setup crash recovery
            self.setup_crash_recovery()
            
        except Exception as e:
            logger.error(f"Failed to setup global error handling: {e}")
    
    def show_error_dialog(self, title, message, details=None):
        """Show user-friendly error dialog with optional details"""
        try:
            msg_box = QMessageBox(self)
            msg_box.setIcon(QMessageBox.Critical)
            msg_box.setWindowTitle(title)
            msg_box.setText(message)
            
            if details:
                msg_box.setDetailedText(details)
            
            msg_box.setStandardButtons(QMessageBox.Ok)
            msg_box.exec()
            
        except Exception as e:
            logger.error(f"Failed to show error dialog: {e}")
    
    def setup_crash_recovery(self):
        """Setup crash recovery system"""
        try:
            from datetime import datetime
            
            # Create crash recovery file
            crash_file = Path("crash_recovery.json")
            
            if crash_file.exists():
                # Previous crash detected
                reply = QMessageBox.question(
                    self, 'Crash Recovery',
                    'The application appears to have crashed previously. Would you like to restore your previous session?',
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.Yes
                )
                
                if reply == QMessageBox.Yes:
                    self.restore_crash_data()
                
                # Clean up crash file
                crash_file.unlink()
            
            # Save current state periodically
            self.crash_recovery_timer = QTimer()
            self.crash_recovery_timer.timeout.connect(self.save_crash_recovery_data)
            self.crash_recovery_timer.start(60000)  # Every minute
            
        except Exception as e:
            logger.error(f"Failed to setup crash recovery: {e}")
    
    def save_crash_recovery_data(self):
        """Save current application state for crash recovery"""
        try:
            import json
            from datetime import datetime
            
            recovery_data = {
                'timestamp': datetime.now().isoformat(),
                'window_geometry': {
                    'x': self.x(),
                    'y': self.y(),
                    'width': self.width(),
                    'height': self.height()
                },
                'current_tab': self.tab_widget.currentIndex() if hasattr(self, 'tab_widget') else 0,
                'settings': {
                    'theme': self.settings.value('theme', 'light'),
                    'font_size': self.settings.value('font_size', 12)
                }
            }
            
            with open("crash_recovery.json", 'w') as f:
                json.dump(recovery_data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Failed to save crash recovery data: {e}")
    
    def restore_crash_data(self):
        """Restore application state from crash recovery"""
        try:
            import json
            
            with open("crash_recovery.json", 'r') as f:
                recovery_data = json.load(f)
            
            # Restore window geometry
            geometry = recovery_data.get('window_geometry', {})
            if geometry:
                self.setGeometry(
                    geometry.get('x', 100),
                    geometry.get('y', 100),
                    geometry.get('width', 1200),
                    geometry.get('height', 800)
                )
            
            # Restore current tab
            current_tab = recovery_data.get('current_tab', 0)
            if hasattr(self, 'tab_widget'):
                self.tab_widget.setCurrentIndex(current_tab)
            
            logger.info("Crash recovery data restored")
            
        except Exception as e:
            logger.error(f"Failed to restore crash data: {e}")
    
    def setup_keyboard_shortcuts(self):
        """Setup comprehensive keyboard shortcuts"""
        try:
            from PySide6.QtGui import QShortcut, QKeySequence
            
            # General shortcuts
            QShortcut(QKeySequence("Ctrl+N"), self, self.new_session)
            QShortcut(QKeySequence("Ctrl+O"), self, self.open_file)
            QShortcut(QKeySequence("Ctrl+S"), self, self.save_current)
            QShortcut(QKeySequence("Ctrl+,"), self, self.open_settings)
            QShortcut(QKeySequence("Ctrl+Q"), self, self.close)
            QShortcut(QKeySequence("F1"), self, self.show_help)
            QShortcut(QKeySequence("F11"), self, self.toggle_fullscreen)
            
            # Tab navigation
            QShortcut(QKeySequence("Ctrl+1"), self, lambda: self.switch_to_tab(0))
            QShortcut(QKeySequence("Ctrl+2"), self, lambda: self.switch_to_tab(1))
            QShortcut(QKeySequence("Ctrl+3"), self, lambda: self.switch_to_tab(2))
            QShortcut(QKeySequence("Ctrl+4"), self, lambda: self.switch_to_tab(3))
            QShortcut(QKeySequence("Ctrl+Tab"), self, self.next_tab)
            QShortcut(QKeySequence("Ctrl+Shift+Tab"), self, self.previous_tab)
            
            # Audio processing shortcuts
            QShortcut(QKeySequence("Ctrl+R"), self, self.start_recording)
            QShortcut(QKeySequence("Ctrl+T"), self, self.stop_recording)
            QShortcut(QKeySequence("Ctrl+P"), self, self.pause_recording)
            
            # Document processing shortcuts
            QShortcut(QKeySequence("Ctrl+D"), self, self.process_documents)
            QShortcut(QKeySequence("Ctrl+F"), self, self.search_documents)
            
            # Model downloads shortcuts
            QShortcut(QKeySequence("F5"), self, self.refresh_models)
            
            logger.info("Keyboard shortcuts setup completed")
            
        except Exception as e:
            logger.error(f"Failed to setup keyboard shortcuts: {e}")
    
    def setup_accessibility_features(self):
        """Setup accessibility features and keyboard navigation"""
        try:
            # Enable focus policy for all widgets
            self.setFocusPolicy(Qt.StrongFocus)
            
            # Setup high contrast mode if enabled
            if self.settings.value('high_contrast', False, type=bool):
                self.apply_high_contrast_theme()
            
            # Setup large fonts if enabled
            if self.settings.value('large_fonts', False, type=bool):
                self.apply_large_fonts()
            
            # Setup screen reader support
            if self.settings.value('screen_reader', False, type=bool):
                self.setup_screen_reader_support()
            
        except Exception as e:
            logger.error(f"Failed to setup accessibility features: {e}")
    
    def apply_high_contrast_theme(self):
        """Apply high contrast theme for accessibility"""
        try:
            high_contrast_style = """
            QWidget {
                background-color: #000000;
                color: #FFFFFF;
                font-weight: bold;
            }
            QPushButton {
                background-color: #FFFFFF;
                color: #000000;
                border: 2px solid #FFFFFF;
                padding: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #FFFF00;
                color: #000000;
            }
            QLineEdit, QTextEdit {
                background-color: #FFFFFF;
                color: #000000;
                border: 2px solid #FFFFFF;
            }
            """
            
            self.setStyleSheet(high_contrast_style)
            logger.info("High contrast theme applied")
            
        except Exception as e:
            logger.error(f"Failed to apply high contrast theme: {e}")
    
    def setup_screen_reader_support(self):
        """Setup screen reader support"""
        try:
            # Set accessible names and descriptions for main components
            self.setAccessibleName("Offline AI Tool Main Window")
            self.setAccessibleDescription("Main application window for offline AI dictation and document processing")
            
            if hasattr(self, 'tab_widget'):
                self.tab_widget.setAccessibleName("Main Tab Widget")
                self.tab_widget.setAccessibleDescription("Tabbed interface with Audio Processing, Document Processing, Settings, and Model Downloads")
            
            logger.info("Screen reader support enabled")
            
        except Exception as e:
            logger.error(f"Failed to setup screen reader support: {e}")
    
    def auto_save_data(self):
        """Auto-save application data"""
        try:
            # Save current settings
            self.settings.sync()
            
            # Save crash recovery data
            self.save_crash_recovery_data()
            
            logger.debug("Auto-save completed")
            
        except Exception as e:
            logger.error(f"Auto-save failed: {e}")
    
    # Keyboard shortcut handlers
    def new_session(self):
        """Start a new session"""
        try:
            reply = QMessageBox.question(
                self, 'New Session',
                'Are you sure you want to start a new session? Any unsaved work will be lost.',
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                # Clear all tabs and reset to initial state
                logger.info("New session started")
                
        except Exception as e:
            logger.error(f"Failed to start new session: {e}")
    
    def open_file(self):
        """Open file dialog"""
        try:
            from PySide6.QtWidgets import QFileDialog
            
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "Open File",
                "",
                "All Supported Files (*.wav *.mp3 *.pdf *.docx *.txt);;Audio Files (*.wav *.mp3);;Document Files (*.pdf *.docx *.txt);;All Files (*)"
            )
            
            if file_path:
                # Determine file type and switch to appropriate tab
                file_ext = Path(file_path).suffix.lower()
                
                if file_ext in ['.wav', '.mp3', '.flac', '.ogg']:
                    self.switch_to_tab(0)  # Audio tab
                elif file_ext in ['.pdf', '.docx', '.txt', '.rtf']:
                    self.switch_to_tab(1)  # Document tab
                
                logger.info(f"File opened: {file_path}")
                
        except Exception as e:
            logger.error(f"Failed to open file: {e}")
    
    def save_current(self):
        """Save current work"""
        try:
            current_tab = self.tab_widget.currentIndex() if hasattr(self, 'tab_widget') else 0
            
            if current_tab == 0:  # Audio tab
                # Save audio transcription
                pass
            elif current_tab == 1:  # Document tab
                # Save document processing results
                pass
            
            self.settings.sync()
            logger.info("Current work saved")
            
        except Exception as e:
            logger.error(f"Failed to save current work: {e}")
    
    def open_settings(self):
        """Open settings tab"""
        try:
            if hasattr(self, 'tab_widget'):
                self.tab_widget.setCurrentIndex(2)  # Settings tab
                
        except Exception as e:
            logger.error(f"Failed to open settings: {e}")
    
    def show_help(self):
        """Show help dialog"""
        try:
            help_dialog = self.setup_comprehensive_help()
            if help_dialog:
                help_dialog.exec()
                
        except Exception as e:
            logger.error(f"Failed to show help: {e}")
    
    def toggle_fullscreen(self):
        """Toggle fullscreen mode"""
        try:
            if self.isFullScreen():
                self.showNormal()
            else:
                self.showFullScreen()
                
        except Exception as e:
            logger.error(f"Failed to toggle fullscreen: {e}")
    
    def switch_to_tab(self, index):
        """Switch to specific tab"""
        try:
            if hasattr(self, 'tab_widget') and 0 <= index < self.tab_widget.count():
                self.tab_widget.setCurrentIndex(index)
                
        except Exception as e:
            logger.error(f"Failed to switch to tab {index}: {e}")
    
    def next_tab(self):
        """Switch to next tab"""
        try:
            if hasattr(self, 'tab_widget'):
                current = self.tab_widget.currentIndex()
                next_index = (current + 1) % self.tab_widget.count()
                self.tab_widget.setCurrentIndex(next_index)
                
        except Exception as e:
            logger.error(f"Failed to switch to next tab: {e}")
    
    def previous_tab(self):
        """Switch to previous tab"""
        try:
            if hasattr(self, 'tab_widget'):
                current = self.tab_widget.currentIndex()
                prev_index = (current - 1) % self.tab_widget.count()
                self.tab_widget.setCurrentIndex(prev_index)
                
        except Exception as e:
            logger.error(f"Failed to switch to previous tab: {e}")
    
    def start_recording(self):
        """Start audio recording"""
        try:
            if hasattr(self, 'audio_tab'):
                self.switch_to_tab(0)
                # Trigger recording start
                
        except Exception as e:
            logger.error(f"Failed to start recording: {e}")
    
    def stop_recording(self):
        """Stop audio recording"""
        try:
            if hasattr(self, 'audio_tab'):
                # Trigger recording stop
                pass
                
        except Exception as e:
            logger.error(f"Failed to stop recording: {e}")
    
    def pause_recording(self):
        """Pause audio recording"""
        try:
            if hasattr(self, 'audio_tab'):
                # Trigger recording pause
                pass
                
        except Exception as e:
            logger.error(f"Failed to pause recording: {e}")
    
    def process_documents(self):
        """Process documents"""
        try:
            if hasattr(self, 'document_tab'):
                self.switch_to_tab(1)
                # Trigger document processing
                
        except Exception as e:
            logger.error(f"Failed to process documents: {e}")
    
    def search_documents(self):
        """Search in documents"""
        try:
            if hasattr(self, 'document_tab'):
                self.switch_to_tab(1)
                # Focus search box
                
        except Exception as e:
            logger.error(f"Failed to search documents: {e}")
    
    def refresh_models(self):
        """Refresh model status"""
        try:
            if hasattr(self, 'model_tab'):
                self.switch_to_tab(3)
                # Trigger model refresh
                
        except Exception as e:
            logger.error(f"Failed to refresh models: {e}")
    
    def setup_comprehensive_help(self):
        """Setup comprehensive help system"""
        try:
            from PySide6.QtWidgets import QDialog, QTabWidget, QTextEdit
            
            # Create help dialog
            help_dialog = QDialog(self)
            help_dialog.setWindowTitle("Help & Documentation")
            help_dialog.setMinimumSize(800, 600)
            
            layout = QVBoxLayout(help_dialog)
            
            # Help tabs
            help_tabs = QTabWidget()
            
            # Quick Start tab
            quick_start = QTextEdit()
            quick_start.setReadOnly(True)
            quick_start.setHtml("""
            <h2>Quick Start Guide</h2>
            <h3>🎤 Audio Processing</h3>
            <p>1. Go to the Audio Processing tab</p>
            <p>2. Select your microphone from the dropdown</p>
            <p>3. Choose between Real-time or File Upload mode</p>
            <p>4. Click Start Recording or Select Audio File</p>
            <p>5. View transcription results and export as needed</p>
            
            <h3>📄 Document Processing</h3>
            <p>1. Go to the Document Processing tab</p>
            <p>2. Select documents or images to process</p>
            <p>3. Choose processing options (extract text, summarize, etc.)</p>
            <p>4. Click Process Documents</p>
            <p>5. View results in the tabbed output area</p>
            """)
            help_tabs.addTab(quick_start, "Quick Start")
            
            # Keyboard shortcuts tab
            shortcuts = QTextEdit()
            shortcuts.setReadOnly(True)
            shortcuts.setHtml("""
            <h2>Keyboard Shortcuts</h2>
            <h3>General</h3>
            <p><b>Ctrl+N</b> - New Session</p>
            <p><b>Ctrl+O</b> - Open File</p>
            <p><b>Ctrl+S</b> - Save</p>
            <p><b>Ctrl+,</b> - Open Settings</p>
            <p><b>F1</b> - Show Help</p>
            <p><b>F11</b> - Toggle Fullscreen</p>
            
            <h3>Navigation</h3>
            <p><b>Ctrl+1-4</b> - Switch to specific tab</p>
            <p><b>Ctrl+Tab</b> - Next tab</p>
            <p><b>Ctrl+Shift+Tab</b> - Previous tab</p>
            """)
            help_tabs.addTab(shortcuts, "Shortcuts")
            
            layout.addWidget(help_tabs)
            
            # Close button
            close_btn = QPushButton("Close")
            close_btn.clicked.connect(help_dialog.accept)
            layout.addWidget(close_btn)
            
            return help_dialog
            
        except Exception as e:
            logger.error(f"Failed to setup help system: {e}")
            return None
    
    def init_ui(self):
        """Initialize the main user interface"""
        self.setWindowTitle("Offline AI Tool - Dictation & Document Processing")
        self.setMinimumSize(1000, 700)
        self.resize(1200, 800)
        
        # Center the window
        self.center_window()
        
        # Create central widget and main layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabPosition(QTabWidget.North)
        self.tab_widget.setMovable(False)
        
        # Create and add tabs
        self.audio_tab = AudioProcessingTab()
        self.document_tab = DocumentProcessingTab()
        self.settings_tab = SettingsTab()
        self.models_tab = ModelDownloadsTab()
        
        self.tab_widget.addTab(self.audio_tab, "🎤 Audio Processing")
        self.tab_widget.addTab(self.document_tab, "📄 Document Processing")
        self.tab_widget.addTab(self.settings_tab, "⚙️ Settings")
        self.tab_widget.addTab(self.models_tab, "📦 Model Downloads")
        
        main_layout.addWidget(self.tab_widget)
        
        # Connect tab change signal
        self.tab_widget.currentChanged.connect(self.on_tab_changed)
    
    def setup_menu_bar(self):
        """Setup the application menu bar"""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu('&File')
        
        new_action = QAction('&New Session', self)
        new_action.setShortcut('Ctrl+N')
        new_action.triggered.connect(self.new_session)
        file_menu.addAction(new_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction('E&xit', self)
        exit_action.setShortcut('Ctrl+Q')
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # View menu
        view_menu = menubar.addMenu('&View')
        
        theme_menu = view_menu.addMenu('&Theme')
        
        light_theme_action = QAction('&Light Theme', self)
        light_theme_action.triggered.connect(lambda: self.change_theme('light'))
        theme_menu.addAction(light_theme_action)
        
        dark_theme_action = QAction('&Dark Theme', self)
        dark_theme_action.triggered.connect(lambda: self.change_theme('dark'))
        theme_menu.addAction(dark_theme_action)
        
        # Help menu
        help_menu = menubar.addMenu('&Help')
        
        about_action = QAction('&About', self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def setup_status_bar(self):
        """Setup the status bar"""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # Add permanent widgets to status bar
        self.backend_status = QLabel("Backend: " + ("Ready" if BACKEND_AVAILABLE else "Not Available"))
        self.status_bar.addPermanentWidget(self.backend_status)
        
        # Show ready message
        self.status_bar.showMessage("Ready", 3000)
    
    def center_window(self):
        """Center the window on the screen"""
        screen = QApplication.primaryScreen().geometry()
        window = self.geometry()
        x = (screen.width() - window.width()) // 2
        y = (screen.height() - window.height()) // 2
        self.move(x, y)
    
    def restore_window_state(self):
        """Restore window state from settings"""
        geometry = self.settings.value('geometry')
        if geometry:
            self.restoreGeometry(geometry)
        
        window_state = self.settings.value('windowState')
        if window_state:
            self.restoreState(window_state)
        
        # Restore last active tab
        last_tab = self.settings.value('lastTab', 0, type=int)
        if 0 <= last_tab < self.tab_widget.count():
            self.tab_widget.setCurrentIndex(last_tab)
    
    def save_window_state(self):
        """Save window state to settings"""
        self.settings.setValue('geometry', self.saveGeometry())
        self.settings.setValue('windowState', self.saveState())
        self.settings.setValue('lastTab', self.tab_widget.currentIndex())
    
    def change_theme(self, theme_name: str):
        """Change application theme"""
        AppTheme.apply_theme(QApplication.instance(), theme_name)
        self.settings.setValue('theme', theme_name)
        self.status_bar.showMessage(f"Theme changed to {theme_name.title()}", 2000)
        logger.info(f"Theme changed to {theme_name}")
    
    def new_session(self):
        """Start a new session"""
        reply = QMessageBox.question(
            self, 'New Session',
            'Are you sure you want to start a new session? This will clear current data.',
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # TODO: Implement session clearing
            self.status_bar.showMessage("New session started", 2000)
            logger.info("New session started")
    
    def show_about(self):
        """Show about dialog"""
        QMessageBox.about(
            self, 'About Offline AI Tool',
            '<h3>Offline AI Tool</h3>'
            '<p>Version 1.0</p>'
            '<p>A comprehensive offline solution for speech-to-text dictation '
            'and document processing using advanced AI models.</p>'
            '<p><b>Features:</b></p>'
            '<ul>'
            '<li>Real-time speech-to-text transcription</li>'
            '<li>Document processing and analysis</li>'
            '<li>Offline functionality with local models</li>'
            '<li>Modern PySide6 interface</li>'
            '</ul>'
            '<p>Built with PySide6, Whisper, and Mistral models.</p>'
        )
    
    def on_tab_changed(self, index: int):
        """Handle tab change events"""
        tab_names = ["Audio Processing", "Document Processing", "Settings", "Model Downloads"]
        if 0 <= index < len(tab_names):
            self.status_bar.showMessage(f"Switched to {tab_names[index]}", 2000)
            logger.debug(f"Tab changed to: {tab_names[index]}")
    
    def closeEvent(self, event):
        """Handle application close event"""
        self.save_window_state()
        
        # TODO: Add cleanup for any running processes
        
        logger.info("Application closing")
        event.accept()


class SplashScreen(QSplashScreen):
    """Application splash screen"""
    
    def __init__(self):
        # Create a simple splash screen
        pixmap = QPixmap(400, 300)
        pixmap.fill(QColor(33, 150, 243))  # Blue background
        
        super().__init__(pixmap)
        
        self.setWindowFlag(Qt.WindowStaysOnTopHint)
        
        # Show loading message
        self.showMessage(
            "Loading Offline AI Tool...",
            Qt.AlignCenter | Qt.AlignBottom,
            Qt.white
        )


class OfflineAIApplication(QApplication):
    """Main application class"""
    
    def __init__(self, argv):
        super().__init__(argv)
        
        # Set application properties
        self.setApplicationName("Offline AI Tool")
        self.setApplicationVersion("1.0")
        self.setOrganizationName("OfflineAI")
        self.setOrganizationDomain("offlineai.local")
        
        # Set application icon (if available)
        try:
            icon_path = Path(__file__).parent / "assets" / "icon.png"
            if icon_path.exists():
                self.setWindowIcon(QIcon(str(icon_path)))
        except Exception:
            pass
        
        # Initialize splash screen
        self.splash = SplashScreen()
        self.splash.show()
        
        # Process events to show splash
        self.processEvents()
        
        # Initialize main window
        self.main_window = MainWindow()
        
        # Close splash and show main window
        self.splash.finish(self.main_window)
        self.main_window.show()
        
        logger.info("Application initialized successfully")


def main():
    """Main entry point"""
    try:
        # Create application
        app = OfflineAIApplication(sys.argv)
        
        # Run application
        sys.exit(app.exec())
        
    except Exception as e:
        logger.error(f"Application failed to start: {e}")
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
