"""Comprehensive unit tests for the AudioRecorder GUI component.

This module contains extensive tests for:
- AudioRecorder widget functionality
- AudioLevelMeter visual component
- Recording state management
- UI interaction and event handling
- Device enumeration and selection
- File saving operations
- Error handling and recovery
- Threading and real-time updates
"""

import unittest
import tempfile
import threading
import time
from unittest.mock import Mock, patch, MagicMock, call
from pathlib import Path
import tkinter as tk
from tkinter import ttk

# Import modules
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.gui.components.audio_recorder import (
    AudioRecorder, AudioLevelMeter, RecordingState
)
from src.core.audio_processor import AudioProcessor, ProcessingState
from src.models.whisper_handler import TranscriptionResult
from src.config.settings import Settings


class TestAudioLevelMeter(unittest.TestCase):
    """Test cases for AudioLevelMeter class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()  # Hide window during tests
        
    def tearDown(self):
        """Clean up test fixtures."""
        self.root.destroy()
    
    def test_audio_level_meter_creation(self):
        """Test creating AudioLevelMeter widget."""
        meter = AudioLevelMeter(self.root, width=150, height=25)
        
        self.assertEqual(meter.width, 150)
        self.assertEqual(meter.height, 25)
        self.assertEqual(meter.level, 0.0)
        self.assertIsNotNone(meter.canvas)
        self.assertEqual(len(meter.colors), 4)  # Four color thresholds
    
    def test_level_update(self):
        """Test updating audio level."""
        meter = AudioLevelMeter(self.root)
        
        # Test valid levels
        meter.update_level(0.5)
        self.assertEqual(meter.level, 0.5)
        
        meter.update_level(0.0)
        self.assertEqual(meter.level, 0.0)
        
        meter.update_level(1.0)
        self.assertEqual(meter.level, 1.0)
        
        # Test clamping
        meter.update_level(-0.1)
        self.assertEqual(meter.level, 0.0)
        
        meter.update_level(1.5)
        self.assertEqual(meter.level, 1.0)
    
    def test_meter_drawing(self):
        """Test meter drawing functionality."""
        meter = AudioLevelMeter(self.root, width=100, height=20)
        
        # Test drawing at different levels
        for level in [0.0, 0.25, 0.5, 0.75, 1.0]:
            meter.update_level(level)
            # Verify canvas has been updated (items created)
            self.assertGreater(len(meter.canvas.find_all()), 0)
    
    def test_meter_packing(self):
        """Test meter widget packing methods."""
        meter = AudioLevelMeter(self.root)
        
        # Test pack method
        meter.pack(fill='x')
        
        # Test grid method
        meter2 = AudioLevelMeter(self.root)
        meter2.grid(row=0, column=0)


class TestRecordingState(unittest.TestCase):
    """Test cases for RecordingState enumeration."""
    
    def test_recording_states(self):
        """Test recording state values."""
        self.assertEqual(RecordingState.IDLE, "idle")
        self.assertEqual(RecordingState.RECORDING, "recording")
        self.assertEqual(RecordingState.PAUSED, "paused")
        self.assertEqual(RecordingState.STOPPING, "stopping")
        self.assertEqual(RecordingState.ERROR, "error")


class TestAudioRecorder(unittest.TestCase):
    """Test cases for AudioRecorder class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.root = tk.Tk()
        self.root.withdraw()  # Hide window during tests
        
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        # Create mock AudioProcessor
        self.mock_audio_processor = MagicMock(spec=AudioProcessor)
        self.mock_audio_processor.get_audio_devices.return_value = [
            {'index': 0, 'name': 'Test Microphone', 'channels': 1, 'is_default': True},
            {'index': 1, 'name': 'Test Microphone 2', 'channels': 2, 'is_default': False}
        ]
        self.mock_audio_processor.start_real_time_processing.return_value = True
        self.mock_audio_processor.stop_real_time_processing.return_value = True
        self.mock_audio_processor.pause_processing.return_value = True
        self.mock_audio_processor.resume_processing.return_value = True
        self.mock_audio_processor.audio_buffer = []
        
        # Create mock Settings
        self.mock_settings = MagicMock(spec=Settings)
        
    def tearDown(self):
        """Clean up test fixtures."""
        self.root.destroy()
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_audio_recorder_initialization(self):
        """Test AudioRecorder initialization."""
        recorder = AudioRecorder(
            self.root, 
            audio_processor=self.mock_audio_processor,
            settings=self.mock_settings
        )
        
        self.assertEqual(recorder.parent, self.root)
        self.assertEqual(recorder.audio_processor, self.mock_audio_processor)
        self.assertEqual(recorder.settings, self.mock_settings)
        self.assertEqual(recorder.state, RecordingState.IDLE)
        self.assertFalse(recorder.is_recording)
        self.assertFalse(recorder.is_paused)
        self.assertEqual(recorder.selected_format, 'WAV')
        self.assertEqual(recorder.selected_quality, 'High')
    
    def test_audio_formats_and_quality(self):
        """Test audio format and quality settings."""
        # Test format options
        self.assertIn('WAV', AudioRecorder.AUDIO_FORMATS)
        self.assertIn('MP3', AudioRecorder.AUDIO_FORMATS)
        self.assertIn('FLAC', AudioRecorder.AUDIO_FORMATS)
        self.assertIn('M4A', AudioRecorder.AUDIO_FORMATS)
        
        # Test quality options
        self.assertIn('Low', AudioRecorder.QUALITY_SETTINGS)
        self.assertIn('Medium', AudioRecorder.QUALITY_SETTINGS)
        self.assertIn('High', AudioRecorder.QUALITY_SETTINGS)
        self.assertIn('Studio', AudioRecorder.QUALITY_SETTINGS)
        
        # Verify quality settings have required keys
        for quality, settings in AudioRecorder.QUALITY_SETTINGS.items():
            self.assertIn('sample_rate', settings)
            self.assertIn('bitrate', settings)
    
    def test_widget_creation(self):
        """Test creating the AudioRecorder widget."""
        recorder = AudioRecorder(self.root, audio_processor=self.mock_audio_processor)
        
        frame = recorder.create_widget()
        
        self.assertIsInstance(frame, ttk.Frame)
        self.assertEqual(frame, recorder.frame)
        self.assertIsNotNone(recorder.control_frame)
        self.assertIsNotNone(recorder.status_frame)
        self.assertIsNotNone(recorder.settings_frame)
        
        # Verify buttons exist
        self.assertIsNotNone(recorder.record_button)
        self.assertIsNotNone(recorder.pause_button)
        self.assertIsNotNone(recorder.stop_button)
        
        # Verify status widgets exist
        self.assertIsNotNone(recorder.status_label)
        self.assertIsNotNone(recorder.time_label)
        self.assertIsNotNone(recorder.level_meter)
        
        # Verify settings widgets exist
        self.assertIsNotNone(recorder.device_combo)
        self.assertIsNotNone(recorder.format_combo)
        self.assertIsNotNone(recorder.quality_combo)
        self.assertIsNotNone(recorder.output_button)
        self.assertIsNotNone(recorder.output_label)
    
    def test_callback_setting(self):
        """Test setting callback functions."""
        recorder = AudioRecorder(self.root)
        
        recording_callback = Mock()
        error_callback = Mock()
        status_callback = Mock()
        
        recorder.set_callbacks(
            recording_callback=recording_callback,
            error_callback=error_callback,
            status_callback=status_callback
        )
        
        self.assertEqual(recorder.recording_callback, recording_callback)
        self.assertEqual(recorder.error_callback, error_callback)
        self.assertEqual(recorder.status_callback, status_callback)
    
    def test_device_refresh(self):
        """Test refreshing audio devices."""
        recorder = AudioRecorder(self.root, audio_processor=self.mock_audio_processor)
        recorder.create_widget()
        
        recorder._refresh_audio_devices()
        
        # Verify AudioProcessor was called
        self.mock_audio_processor.get_audio_devices.assert_called()
        
        # Verify devices were loaded
        self.assertEqual(len(recorder.available_devices), 2)
        self.assertEqual(recorder.available_devices[0]['name'], 'Test Microphone')
        
        # Verify combo box was updated
        self.assertEqual(len(recorder.device_combo['values']), 2)
    
    def test_device_selection(self):
        """Test audio device selection."""
        recorder = AudioRecorder(self.root, audio_processor=self.mock_audio_processor)
        recorder.create_widget()
        recorder._refresh_audio_devices()
        
        # Simulate device selection
        recorder.device_combo.current(1)  # Select second device
        recorder._on_device_changed()
        
        # Verify device was set
        self.assertEqual(recorder.selected_device, 1)
        self.mock_audio_processor.set_input_device.assert_called_with(1)
    
    def test_format_and_quality_selection(self):
        """Test format and quality selection."""
        recorder = AudioRecorder(self.root)
        recorder.create_widget()
        
        # Test format change
        recorder.format_combo.set("MP3 - MP3 (Compressed)")
        recorder._on_format_changed()
        self.assertEqual(recorder.selected_format, "MP3")
        
        # Test quality change
        recorder.quality_combo.set("Studio")
        recorder._on_quality_changed()
        self.assertEqual(recorder.selected_quality, "Studio")
    
    def test_output_directory_selection(self):
        """Test output directory selection."""
        recorder = AudioRecorder(self.root)
        recorder.create_widget()
        
        # Mock filedialog
        with patch('tkinter.filedialog.askdirectory') as mock_dialog:
            mock_dialog.return_value = str(self.temp_path)
            
            recorder._browse_output_directory()
            
            self.assertEqual(recorder.output_directory, self.temp_path)
            mock_dialog.assert_called_once()
    
    def test_start_recording(self):
        """Test starting recording."""
        recorder = AudioRecorder(self.root, audio_processor=self.mock_audio_processor)
        recorder.create_widget()
        
        # Set output directory
        recorder.output_directory = self.temp_path
        
        success = recorder.start_recording()
        
        self.assertTrue(success)
        self.assertEqual(recorder.state, RecordingState.RECORDING)
        self.assertIsNotNone(recorder.recording_start_time)
        self.mock_audio_processor.start_real_time_processing.assert_called_once()
    
    def test_start_recording_no_processor(self):
        """Test starting recording without audio processor."""
        recorder = AudioRecorder(self.root)  # No audio processor
        recorder.create_widget()
        
        success = recorder.start_recording()
        
        self.assertFalse(success)
        self.assertEqual(recorder.state, RecordingState.ERROR)
    
    def test_pause_resume_recording(self):
        """Test pausing and resuming recording."""
        recorder = AudioRecorder(self.root, audio_processor=self.mock_audio_processor)
        recorder.create_widget()
        recorder.output_directory = self.temp_path
        
        # Start recording
        recorder.start_recording()
        self.assertEqual(recorder.state, RecordingState.RECORDING)
        
        # Pause recording
        success = recorder.pause_recording()
        self.assertTrue(success)
        self.assertEqual(recorder.state, RecordingState.PAUSED)
        self.mock_audio_processor.pause_processing.assert_called_once()
        
        # Resume recording
        success = recorder.resume_recording()
        self.assertTrue(success)
        self.assertEqual(recorder.state, RecordingState.RECORDING)
        self.mock_audio_processor.resume_processing.assert_called_once()
    
    def test_stop_recording(self):
        """Test stopping recording."""
        recorder = AudioRecorder(self.root, audio_processor=self.mock_audio_processor)
        recorder.create_widget()
        recorder.output_directory = self.temp_path
        
        # Start recording
        recorder.start_recording()
        
        # Stop recording
        success = recorder.stop_recording()
        
        self.assertTrue(success)
        self.assertEqual(recorder.state, RecordingState.IDLE)
        self.assertIsNone(recorder.recording_start_time)
        self.mock_audio_processor.stop_real_time_processing.assert_called_once()
    
    def test_invalid_state_transitions(self):
        """Test invalid state transitions."""
        recorder = AudioRecorder(self.root, audio_processor=self.mock_audio_processor)
        recorder.create_widget()
        
        # Try to pause when not recording
        success = recorder.pause_recording()
        self.assertFalse(success)
        
        # Try to resume when not paused
        success = recorder.resume_recording()
        self.assertFalse(success)
        
        # Try to stop when not recording
        success = recorder.stop_recording()
        self.assertFalse(success)
    
    def test_audio_level_monitoring(self):
        """Test audio level monitoring."""
        recorder = AudioRecorder(self.root, audio_processor=self.mock_audio_processor)
        
        # Mock audio buffer with test data
        import numpy as np
        test_data = np.random.rand(2048).astype(np.float32) * 0.5
        self.mock_audio_processor.audio_buffer = test_data
        
        level = recorder.get_audio_level()
        
        self.assertIsInstance(level, float)
        self.assertGreaterEqual(level, 0.0)
        self.assertLessEqual(level, 1.0)
    
    def test_button_event_handlers(self):
        """Test button event handlers."""
        recorder = AudioRecorder(self.root, audio_processor=self.mock_audio_processor)
        recorder.create_widget()
        recorder.output_directory = self.temp_path
        
        # Test record button
        recorder._on_record_clicked()
        self.assertEqual(recorder.state, RecordingState.RECORDING)
        
        # Test pause button
        recorder._on_pause_clicked()
        self.assertEqual(recorder.state, RecordingState.PAUSED)
        
        # Test record button when paused (should resume)
        recorder._on_record_clicked()
        self.assertEqual(recorder.state, RecordingState.RECORDING)
        
        # Test stop button
        recorder._on_stop_clicked()
        self.assertEqual(recorder.state, RecordingState.IDLE)
    
    def test_ui_state_updates(self):
        """Test UI state updates."""
        recorder = AudioRecorder(self.root, audio_processor=self.mock_audio_processor)
        recorder.create_widget()
        
        # Test idle state
        recorder._set_state(RecordingState.IDLE)
        self.assertEqual(recorder.record_button['state'], 'normal')
        self.assertEqual(recorder.pause_button['state'], 'disabled')
        self.assertEqual(recorder.stop_button['state'], 'disabled')
        
        # Test recording state
        recorder._set_state(RecordingState.RECORDING)
        self.assertEqual(recorder.record_button['state'], 'disabled')
        self.assertEqual(recorder.pause_button['state'], 'normal')
        self.assertEqual(recorder.stop_button['state'], 'normal')
        
        # Test paused state
        recorder._set_state(RecordingState.PAUSED)
        self.assertEqual(recorder.record_button['state'], 'normal')
        self.assertEqual(recorder.pause_button['state'], 'disabled')
        self.assertEqual(recorder.stop_button['state'], 'normal')
    
    def test_status_callback(self):
        """Test status change callbacks."""
        recorder = AudioRecorder(self.root)
        recorder.create_widget()
        
        status_callback = Mock()
        recorder.set_callbacks(status_callback=status_callback)
        
        # Change state
        recorder._set_state(RecordingState.RECORDING)
        
        status_callback.assert_called_once_with(RecordingState.IDLE, RecordingState.RECORDING)
    
    def test_transcription_callback(self):
        """Test transcription result handling."""
        recorder = AudioRecorder(self.root)
        
        recording_callback = Mock()
        recorder.set_callbacks(recording_callback=recording_callback)
        
        # Mock transcription result
        result = TranscriptionResult(text="Test transcription", language="en", confidence=0.9)
        
        recorder._on_transcription_received(result)
        
        recording_callback.assert_called_once_with(result)
    
    def test_error_handling(self):
        """Test error handling."""
        recorder = AudioRecorder(self.root)
        recorder.create_widget()
        
        error_callback = Mock()
        recorder.set_callbacks(error_callback=error_callback)
        
        test_error = Exception("Test error")
        recorder._handle_error(test_error)
        
        self.assertEqual(recorder.state, RecordingState.ERROR)
        error_callback.assert_called_once_with(test_error)
    
    def test_time_formatting(self):
        """Test recording time formatting."""
        recorder = AudioRecorder(self.root)
        recorder.create_widget()
        
        from datetime import datetime, timedelta
        
        # Mock recording start time
        recorder.recording_start_time = datetime.now() - timedelta(seconds=3661)  # 1:01:01
        recorder.paused_duration = timedelta()
        recorder.state = RecordingState.RECORDING
        
        recorder._update_recording_time()
        
        # Time should be formatted as HH:MM:SS
        # Note: Exact time depends on when test runs, so we check format
        time_text = recorder.time_label['text']
        self.assertRegex(time_text, r'\d{2}:\d{2}:\d{2}')
    
    def test_threading_management(self):
        """Test update thread management."""
        recorder = AudioRecorder(self.root, audio_processor=self.mock_audio_processor)
        recorder.create_widget()
        
        # Start update thread
        recorder._start_update_thread()
        self.assertIsNotNone(recorder.update_thread)
        self.assertTrue(recorder.update_thread.is_alive())
        
        # Stop update thread
        recorder._stop_update_thread_func()
        time.sleep(0.2)  # Give thread time to stop
        self.assertFalse(recorder.update_thread.is_alive())
    
    def test_cleanup(self):
        """Test resource cleanup."""
        recorder = AudioRecorder(self.root, audio_processor=self.mock_audio_processor)
        recorder.create_widget()
        recorder.output_directory = self.temp_path
        
        # Start recording
        recorder.start_recording()
        
        # Cleanup
        recorder.cleanup()
        
        self.assertEqual(recorder.state, RecordingState.IDLE)
        self.mock_audio_processor.stop_real_time_processing.assert_called()
    
    def test_widget_creation_error_handling(self):
        """Test error handling during widget creation."""
        # Mock an error during frame creation
        with patch('tkinter.ttk.Frame', side_effect=Exception("Test error")):
            recorder = AudioRecorder(self.root)
            
            # Should return empty frame on error
            frame = recorder.create_widget()
            self.assertIsInstance(frame, ttk.Frame)


class TestIntegrationScenarios(unittest.TestCase):
    """Integration test scenarios for AudioRecorder."""
    
    def setUp(self):
        """Set up integration test environment."""
        self.root = tk.Tk()
        self.root.withdraw()
        
        self.mock_audio_processor = MagicMock(spec=AudioProcessor)
        self.mock_audio_processor.get_audio_devices.return_value = [
            {'index': 0, 'name': 'Default Mic', 'channels': 1, 'is_default': True}
        ]
        self.mock_audio_processor.start_real_time_processing.return_value = True
        self.mock_audio_processor.stop_real_time_processing.return_value = True
        self.mock_audio_processor.pause_processing.return_value = True
        self.mock_audio_processor.resume_processing.return_value = True
        self.mock_audio_processor.audio_buffer = []
        
    def tearDown(self):
        """Clean up integration test environment."""
        self.root.destroy()
    
    def test_complete_recording_workflow(self):
        """Test complete recording workflow."""
        recorder = AudioRecorder(self.root, audio_processor=self.mock_audio_processor)
        frame = recorder.create_widget()
        
        # Set callbacks
        recording_callback = Mock()
        error_callback = Mock()
        status_callback = Mock()
        
        recorder.set_callbacks(
            recording_callback=recording_callback,
            error_callback=error_callback,
            status_callback=status_callback
        )
        
        # Complete workflow: start -> pause -> resume -> stop
        self.assertTrue(recorder.start_recording())
        self.assertEqual(recorder.state, RecordingState.RECORDING)
        
        self.assertTrue(recorder.pause_recording())
        self.assertEqual(recorder.state, RecordingState.PAUSED)
        
        self.assertTrue(recorder.resume_recording())
        self.assertEqual(recorder.state, RecordingState.RECORDING)
        
        self.assertTrue(recorder.stop_recording())
        self.assertEqual(recorder.state, RecordingState.IDLE)
        
        # Verify callbacks were called
        self.assertGreater(status_callback.call_count, 0)
    
    def test_error_recovery_scenario(self):
        """Test error recovery scenario."""
        recorder = AudioRecorder(self.root, audio_processor=self.mock_audio_processor)
        recorder.create_widget()
        
        # Simulate audio processor error
        self.mock_audio_processor.start_real_time_processing.return_value = False
        
        success = recorder.start_recording()
        
        self.assertFalse(success)
        self.assertEqual(recorder.state, RecordingState.ERROR)
        
        # Should be able to try again after error
        self.mock_audio_processor.start_real_time_processing.return_value = True
        success = recorder.start_recording()
        self.assertTrue(success)


if __name__ == '__main__':
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestAudioLevelMeter))
    test_suite.addTest(unittest.makeSuite(TestRecordingState))
    test_suite.addTest(unittest.makeSuite(TestAudioRecorder))
    test_suite.addTest(unittest.makeSuite(TestIntegrationScenarios))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"Audio Recorder Tests Summary")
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
