"""Comprehensive unit tests for the AudioTab GUI component.

This module contains extensive tests for:
- AudioTab widget functionality and layout
- File upload and drag-drop operations
- Batch processing and progress monitoring
- Transcription results display and formatting
- Export functionality (TXT, JSON, statistics)
- Recording integration and real-time updates
- Error handling and user feedback
- State management and UI interactions
"""

import unittest
import tempfile
import threading
import time
from unittest.mock import Mock, patch, MagicMock, call
from pathlib import Path
import tkinter as tk
from tkinter import ttk
import json

# Import modules
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.gui.audio_tab import AudioTab, ProcessingState, FileDropTarget
from src.core.audio_processor import AudioProcessor
from src.models.whisper_handler import WhisperHandler, TranscriptionResult
from src.config.settings import Settings


class TestProcessingState(unittest.TestCase):
    """Test cases for ProcessingState enumeration."""
    
    def test_processing_states(self):
        """Test processing state values."""
        self.assertEqual(ProcessingState.IDLE, "idle")
        self.assertEqual(ProcessingState.PROCESSING, "processing")
        self.assertEqual(ProcessingState.COMPLETED, "completed")
        self.assertEqual(ProcessingState.ERROR, "error")


class TestFileDropTarget(unittest.TestCase):
    """Test cases for FileDropTarget class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()
        self.callback = Mock()
        
    def tearDown(self):
        """Clean up test fixtures."""
        self.root.destroy()
    
    def test_file_drop_target_creation(self):
        """Test creating FileDropTarget."""
        widget = tk.Label(self.root)
        
        # Mock the DND methods since they may not be available in test environment
        with patch.object(widget, 'drop_target_register'), \
             patch.object(widget, 'dnd_bind'):
            
            drop_target = FileDropTarget(widget, self.callback)
            
            self.assertEqual(drop_target.widget, widget)
            self.assertEqual(drop_target.callback, self.callback)


class TestAudioTab(unittest.TestCase):
    """Test cases for AudioTab class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()
        
        # Create notebook parent
        self.notebook = ttk.Notebook(self.root)
        
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        # Create mock components
        self.mock_audio_processor = MagicMock(spec=AudioProcessor)
        self.mock_whisper_handler = MagicMock(spec=WhisperHandler)
        self.mock_settings = MagicMock(spec=Settings)
        
        # Mock transcription result
        self.mock_result = TranscriptionResult(
            text="Test transcription",
            language="en",
            confidence=0.95
        )
        
        # Create test audio files
        self.test_audio_files = []
        for i in range(3):
            test_file = self.temp_path / f"test_audio_{i}.wav"
            test_file.write_text("fake audio data")  # Placeholder
            self.test_audio_files.append(test_file)
        
    def tearDown(self):
        """Clean up test fixtures."""
        self.root.destroy()
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_audio_tab_initialization(self):
        """Test AudioTab initialization."""
        tab = AudioTab(
            self.notebook,
            audio_processor=self.mock_audio_processor,
            whisper_handler=self.mock_whisper_handler,
            settings=self.mock_settings
        )
        
        self.assertEqual(tab.parent, self.notebook)
        self.assertEqual(tab.audio_processor, self.mock_audio_processor)
        self.assertEqual(tab.whisper_handler, self.mock_whisper_handler)
        self.assertEqual(tab.settings, self.mock_settings)
        self.assertEqual(tab.state, ProcessingState.IDLE)
        self.assertEqual(len(tab.current_files), 0)
        self.assertEqual(len(tab.transcription_results), 0)
    
    def test_tab_creation(self):
        """Test creating the audio tab."""
        tab = AudioTab(self.notebook, audio_processor=self.mock_audio_processor)
        
        frame = tab.create_tab()
        
        self.assertIsInstance(frame, ttk.Frame)
        self.assertEqual(frame, tab.frame)
        self.assertIsNotNone(tab.left_panel)
        self.assertIsNotNone(tab.right_panel)
        
        # Verify main components exist
        self.assertIsNotNone(tab.recording_frame)
        self.assertIsNotNone(tab.file_frame)
        self.assertIsNotNone(tab.progress_frame)
        self.assertIsNotNone(tab.results_frame)
        self.assertIsNotNone(tab.export_frame)
        self.assertIsNotNone(tab.playback_frame)
    
    def test_tab_creation_without_audio_processor(self):
        """Test creating tab without audio processor."""
        tab = AudioTab(self.notebook)  # No audio processor
        
        frame = tab.create_tab()
        
        self.assertIsInstance(frame, ttk.Frame)
        # Should still create the tab but with disabled recording
        self.assertIsNotNone(tab.recording_frame)
    
    def test_recording_controls_creation(self):
        """Test creating recording controls section."""
        tab = AudioTab(self.notebook, audio_processor=self.mock_audio_processor)
        tab.create_tab()
        
        # Should have created AudioRecorder component
        self.assertIsNotNone(tab.audio_recorder)
        self.assertEqual(tab.audio_recorder.audio_processor, self.mock_audio_processor)
    
    def test_file_upload_interface_creation(self):
        """Test creating file upload interface."""
        tab = AudioTab(self.notebook)
        tab.create_tab()
        
        # Verify upload components exist
        self.assertIsNotNone(tab.upload_button)
        self.assertIsNotNone(tab.clear_button)
        self.assertIsNotNone(tab.process_button)
        self.assertIsNotNone(tab.file_listbox)
        
        # Process button should be disabled initially
        self.assertEqual(tab.process_button['state'], 'disabled')
    
    def test_results_display_creation(self):
        """Test creating results display section."""
        tab = AudioTab(self.notebook)
        tab.create_tab()
        
        # Verify results components exist
        self.assertIsNotNone(tab.results_tabs)
        self.assertIsNotNone(tab.results_text)
        self.assertIsNotNone(tab.results_json)
        self.assertIsNotNone(tab.results_stats)
        
        # Should show placeholder text initially
        text_content = tab.results_text.get(1.0, 'end-1c')
        self.assertIn("Welcome to Audio Processing!", text_content)
    
    def test_export_controls_creation(self):
        """Test creating export controls."""
        tab = AudioTab(self.notebook)
        tab.create_tab()
        
        # Verify export buttons exist
        self.assertIsNotNone(tab.export_txt_button)
        self.assertIsNotNone(tab.export_docx_button)
        self.assertIsNotNone(tab.export_json_button)
        self.assertIsNotNone(tab.export_all_button)
        
        # Export buttons should be disabled initially
        self.assertEqual(tab.export_txt_button['state'], 'disabled')
        self.assertEqual(tab.export_json_button['state'], 'disabled')
    
    def test_add_files(self):
        """Test adding files to processing list."""
        tab = AudioTab(self.notebook)
        tab.create_tab()
        
        # Mock validation
        with patch('src.gui.audio_tab.Validation') as mock_validation:
            mock_validation.validate_audio_file.return_value.is_valid = True
            
            tab._add_files(self.test_audio_files)
            
            # Files should be added
            self.assertEqual(len(tab.current_files), 3)
            self.assertEqual(tab.file_listbox.size(), 3)
            self.assertEqual(tab.process_button['state'], 'normal')
    
    def test_add_invalid_files(self):
        """Test adding invalid files."""
        tab = AudioTab(self.notebook)
        tab.create_tab()
        
        # Mock validation to return invalid
        with patch('src.gui.audio_tab.Validation') as mock_validation, \
             patch('tkinter.messagebox.showwarning') as mock_warning:
            
            mock_validation_result = MagicMock()
            mock_validation_result.is_valid = False
            mock_validation_result.message = "Invalid format"
            mock_validation.validate_audio_file.return_value = mock_validation_result
            
            tab._add_files(self.test_audio_files)
            
            # Files should not be added
            self.assertEqual(len(tab.current_files), 0)
            self.assertEqual(tab.process_button['state'], 'disabled')
            
            # Warning should be shown
            self.assertGreater(mock_warning.call_count, 0)
    
    def test_remove_selected_files(self):
        """Test removing selected files."""
        tab = AudioTab(self.notebook)
        tab.create_tab()
        
        # Add files first
        with patch('src.gui.audio_tab.Validation') as mock_validation:
            mock_validation.validate_audio_file.return_value.is_valid = True
            tab._add_files(self.test_audio_files)
        
        # Select first file
        tab.file_listbox.selection_set(0)
        
        # Remove selected
        tab._remove_selected_files()
        
        self.assertEqual(len(tab.current_files), 2)
        self.assertEqual(tab.file_listbox.size(), 2)
    
    def test_clear_files(self):
        """Test clearing all files."""
        tab = AudioTab(self.notebook)
        tab.create_tab()
        
        # Add files first
        with patch('src.gui.audio_tab.Validation') as mock_validation:
            mock_validation.validate_audio_file.return_value.is_valid = True
            tab._add_files(self.test_audio_files)
        
        # Clear all files
        tab._clear_files()
        
        self.assertEqual(len(tab.current_files), 0)
        self.assertEqual(tab.file_listbox.size(), 0)
        self.assertEqual(tab.process_button['state'], 'disabled')
    
    def test_upload_files_dialog(self):
        """Test file upload dialog."""
        tab = AudioTab(self.notebook)
        tab.create_tab()
        
        # Mock file dialog and validation
        with patch('tkinter.filedialog.askopenfilenames') as mock_dialog, \
             patch('src.gui.audio_tab.Validation') as mock_validation:
            
            mock_dialog.return_value = [str(f) for f in self.test_audio_files]
            mock_validation.validate_audio_file.return_value.is_valid = True
            
            tab._upload_files()
            
            mock_dialog.assert_called_once()
            self.assertEqual(len(tab.current_files), 3)
    
    def test_processing_state_management(self):
        """Test processing state management."""
        tab = AudioTab(self.notebook)
        tab.create_tab()
        
        # Test IDLE state
        tab._set_processing_state(ProcessingState.IDLE)
        self.assertEqual(tab.state, ProcessingState.IDLE)
        self.assertEqual(tab.status_label['text'], "Ready")
        self.assertEqual(tab.status_label['foreground'], 'green')
        
        # Test PROCESSING state
        tab._set_processing_state(ProcessingState.PROCESSING)
        self.assertEqual(tab.state, ProcessingState.PROCESSING)
        self.assertEqual(tab.status_label['text'], "Processing...")
        self.assertEqual(tab.status_label['foreground'], 'blue')
        self.assertEqual(tab.process_button['state'], 'disabled')
        
        # Test COMPLETED state
        tab._set_processing_state(ProcessingState.COMPLETED)
        self.assertEqual(tab.state, ProcessingState.COMPLETED)
        self.assertEqual(tab.status_label['text'], "Completed")
        self.assertEqual(tab.status_label['foreground'], 'green')
        
        # Test ERROR state
        tab._set_processing_state(ProcessingState.ERROR)
        self.assertEqual(tab.state, ProcessingState.ERROR)
        self.assertEqual(tab.status_label['text'], "Error")
        self.assertEqual(tab.status_label['foreground'], 'red')
    
    def test_progress_updates(self):
        """Test progress bar updates."""
        tab = AudioTab(self.notebook)
        tab.create_tab()
        
        # Update progress
        tab._update_progress(50.0, "Processing file 1")
        
        self.assertEqual(tab.progress_bar['value'], 50.0)
        self.assertEqual(tab.progress_label['text'], "50.0%")
        self.assertEqual(tab.status_label['text'], "Processing file 1")
    
    def test_results_display_update(self):
        """Test updating results display."""
        tab = AudioTab(self.notebook)
        tab.create_tab()
        
        # Add mock transcription results
        tab.transcription_results = {
            str(self.test_audio_files[0]): self.mock_result,
            str(self.test_audio_files[1]): self.mock_result
        }
        
        tab._update_results_display()
        
        # Check text view
        text_content = tab.results_text.get(1.0, 'end-1c')
        self.assertIn("Test transcription", text_content)
        self.assertIn(self.test_audio_files[0].name, text_content)
        
        # Check JSON view
        json_content = tab.results_json.get(1.0, 'end-1c')
        json_data = json.loads(json_content)
        self.assertEqual(len(json_data['transcriptions']), 2)
        self.assertEqual(json_data['summary']['total_files'], 2)
    
    def test_statistics_generation(self):
        """Test statistics text generation."""
        tab = AudioTab(self.notebook)
        
        # Add mock transcription results
        tab.transcription_results = {
            str(self.test_audio_files[0]): self.mock_result
        }
        
        stats_text = tab._generate_statistics_text()
        
        self.assertIn("TRANSCRIPTION STATISTICS", stats_text)
        self.assertIn("Total Files: 1", stats_text)
        self.assertIn("Language: en", stats_text)
        self.assertIn("Confidence: 0.95", stats_text)
    
    def test_export_functionality(self):
        """Test export functionality."""
        tab = AudioTab(self.notebook)
        tab.create_tab()
        
        # Add mock results
        tab.transcription_results = {str(self.test_audio_files[0]): self.mock_result}
        tab._update_results_display()
        
        # Test TXT export
        with patch('tkinter.filedialog.asksaveasfilename') as mock_dialog, \
             patch('builtins.open', create=True) as mock_open, \
             patch('tkinter.messagebox.showinfo') as mock_info:
            
            mock_dialog.return_value = str(self.temp_path / "export.txt")
            
            tab._export_txt()
            
            mock_dialog.assert_called_once()
            mock_open.assert_called_once()
            mock_info.assert_called_once()
    
    def test_export_json(self):
        """Test JSON export functionality."""
        tab = AudioTab(self.notebook)
        tab.create_tab()
        
        # Add mock results
        tab.transcription_results = {str(self.test_audio_files[0]): self.mock_result}
        tab._update_results_display()
        
        # Test JSON export
        with patch('tkinter.filedialog.asksaveasfilename') as mock_dialog, \
             patch('builtins.open', create=True) as mock_open, \
             patch('tkinter.messagebox.showinfo') as mock_info:
            
            mock_dialog.return_value = str(self.temp_path / "export.json")
            
            tab._export_json()
            
            mock_dialog.assert_called_once()
            mock_open.assert_called_once()
            mock_info.assert_called_once()
    
    def test_export_all_formats(self):
        """Test exporting all formats."""
        tab = AudioTab(self.notebook)
        tab.create_tab()
        
        # Add mock results
        tab.transcription_results = {str(self.test_audio_files[0]): self.mock_result}
        tab._update_results_display()
        
        # Test export all
        with patch('tkinter.filedialog.askdirectory') as mock_dialog, \
             patch('builtins.open', create=True) as mock_open, \
             patch('tkinter.messagebox.showinfo') as mock_info:
            
            mock_dialog.return_value = str(self.temp_path)
            
            tab._export_all()
            
            mock_dialog.assert_called_once()
            # Should open 3 files (txt, json, stats)
            self.assertEqual(mock_open.call_count, 3)
            mock_info.assert_called_once()
    
    def test_export_buttons_state_management(self):
        """Test export buttons state management."""
        tab = AudioTab(self.notebook)
        tab.create_tab()
        
        # Initially disabled
        self.assertEqual(tab.export_txt_button['state'], 'disabled')
        
        # Enable buttons
        tab._enable_export_buttons()
        self.assertEqual(tab.export_txt_button['state'], 'normal')
        self.assertEqual(tab.export_json_button['state'], 'normal')
        
        # Disable buttons
        tab._disable_export_buttons()
        self.assertEqual(tab.export_txt_button['state'], 'disabled')
        self.assertEqual(tab.export_json_button['state'], 'disabled')
    
    def test_recording_callbacks(self):
        """Test recording callback handling."""
        tab = AudioTab(self.notebook, audio_processor=self.mock_audio_processor)
        tab.create_tab()
        
        # Test file path callback
        test_file_path = str(self.test_audio_files[0])
        
        with patch('src.gui.audio_tab.Validation') as mock_validation:
            mock_validation.validate_audio_file.return_value.is_valid = True
            
            tab._on_recording_data(test_file_path)
            
            # File should be added to list
            self.assertIn(test_file_path, tab.current_files)
        
        # Test transcription result callback
        tab._on_recording_data(self.mock_result)
        
        # Should update real-time display
        text_content = tab.results_text.get(1.0, 'end-1c')
        self.assertIn("Test transcription", text_content)
    
    def test_real_time_transcription_updates(self):
        """Test real-time transcription updates."""
        tab = AudioTab(self.notebook)
        tab.create_tab()
        
        # Update with transcription result
        tab._update_realtime_transcription(self.mock_result)
        
        # Check that placeholder text was cleared and new text added
        text_content = tab.results_text.get(1.0, 'end-1c')
        self.assertNotIn("Welcome to Audio Processing!", text_content)
        self.assertIn("Test transcription", text_content)
        
        # Should include timestamp
        self.assertRegex(text_content, r'\[\d{2}:\d{2}:\d{2}\]')
    
    def test_callback_setting(self):
        """Test setting callback functions."""
        tab = AudioTab(self.notebook)
        
        progress_callback = Mock()
        completion_callback = Mock()
        error_callback = Mock()
        
        tab.set_callbacks(
            progress_callback=progress_callback,
            completion_callback=completion_callback,
            error_callback=error_callback
        )
        
        self.assertEqual(tab.progress_callback, progress_callback)
        self.assertEqual(tab.completion_callback, completion_callback)
        self.assertEqual(tab.error_callback, error_callback)
    
    def test_get_transcription_results(self):
        """Test getting transcription results."""
        tab = AudioTab(self.notebook)
        
        # Add mock results
        tab.transcription_results = {str(self.test_audio_files[0]): self.mock_result}
        
        results = tab.get_transcription_results()
        
        self.assertEqual(len(results), 1)
        self.assertIn(str(self.test_audio_files[0]), results)
        
        # Should be a copy, not the original
        self.assertIsNot(results, tab.transcription_results)
    
    def test_clear_results(self):
        """Test clearing transcription results."""
        tab = AudioTab(self.notebook)
        tab.create_tab()
        
        # Add mock results
        tab.transcription_results = {str(self.test_audio_files[0]): self.mock_result}
        
        tab.clear_results()
        
        self.assertEqual(len(tab.transcription_results), 0)
        
        # Should show placeholder text
        text_content = tab.results_text.get(1.0, 'end-1c')
        self.assertIn("Welcome to Audio Processing!", text_content)
    
    def test_error_handling(self):
        """Test error handling in various operations."""
        tab = AudioTab(self.notebook)
        tab.create_tab()
        
        # Test error in recording callback
        with patch('tkinter.messagebox.showerror') as mock_error:
            tab._on_recording_error(Exception("Test error"))
            mock_error.assert_called_once()
    
    def test_cleanup(self):
        """Test resource cleanup."""
        tab = AudioTab(self.notebook, audio_processor=self.mock_audio_processor)
        tab.create_tab()
        
        # Mock audio recorder
        tab.audio_recorder = MagicMock()
        
        tab.cleanup()
        
        # Should cleanup audio recorder
        tab.audio_recorder.cleanup.assert_called_once()


class TestIntegrationScenarios(unittest.TestCase):
    """Integration test scenarios for AudioTab."""
    
    def setUp(self):
        """Set up integration test environment."""
        self.root = tk.Tk()
        self.root.withdraw()
        self.notebook = ttk.Notebook(self.root)
        
        self.mock_audio_processor = MagicMock(spec=AudioProcessor)
        self.mock_whisper_handler = MagicMock(spec=WhisperHandler)
        
        # Mock successful processing
        self.mock_audio_processor.process_audio_file.return_value = TranscriptionResult(
            text="Integration test transcription",
            language="en",
            confidence=0.9
        )
        
    def tearDown(self):
        """Clean up integration test environment."""
        self.root.destroy()
    
    def test_complete_workflow(self):
        """Test complete audio processing workflow."""
        tab = AudioTab(
            self.notebook,
            audio_processor=self.mock_audio_processor,
            whisper_handler=self.mock_whisper_handler
        )
        tab.create_tab()
        
        # Create temporary test file
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            test_file = Path(f.name)
        
        try:
            # Add file
            with patch('src.gui.audio_tab.Validation') as mock_validation:
                mock_validation.validate_audio_file.return_value.is_valid = True
                tab._add_files([test_file])
            
            # Verify file was added
            self.assertEqual(len(tab.current_files), 1)
            self.assertEqual(tab.process_button['state'], 'normal')
            
            # Mock processing thread to avoid actual threading
            with patch.object(tab, '_process_files_thread') as mock_thread:
                tab._process_files()
                
                # Should attempt to start processing
                self.assertIsNotNone(tab.processing_thread)
                
        finally:
            # Cleanup
            if test_file.exists():
                test_file.unlink()


if __name__ == '__main__':
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestProcessingState))
    test_suite.addTest(unittest.makeSuite(TestFileDropTarget))
    test_suite.addTest(unittest.makeSuite(TestAudioTab))
    test_suite.addTest(unittest.makeSuite(TestIntegrationScenarios))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"Audio Tab Tests Summary")
    print(f"{'='*60}")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success rate: {((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100):.1f}%")
    
    if result.failures:
        print(f"\nFailures:")
        for test, traceback in result.failures:
            print(f"- {test}: {traceback.split('AssertionError:')[-1].strip()}")
    
    if result.errors:
        print(f"\nErrors:")
        for test, traceback in result.errors:
            print(f"- {test}: {traceback.split('Exception:')[-1].strip()}")
