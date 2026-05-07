"""Comprehensive unit tests for Export System.

This module tests all aspects of the export and output generation system including:
- Multiple export formats (JSON, CSV, XML, HTML, TXT, PDF)
- Template-based report generation
- Data validation and format optimization
- Progress tracking and batch processing
- Large dataset export optimization
"""

import unittest
from unittest.mock import Mock, patch, MagicMock, mock_open
import tempfile
import json
import csv
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime
import zipfile
import io

# Test imports
from src.core.export_system import (
    ExportSystem,
    ExportFormat,
    ExportStatus,
    DataType,
    ExportTemplate,
    ExportConfig,
    ExportProgress,
    ExportResult,
    BatchExportResult,
    ExportSystemError
)


class TestExportEnums(unittest.TestCase):
    """Test export system enums."""
    
    def test_export_format(self):
        """Test ExportFormat enum."""
        formats = [
            ExportFormat.JSON,
            ExportFormat.CSV,
            ExportFormat.XML,
            ExportFormat.PDF,
            ExportFormat.HTML,
            ExportFormat.TXT,
            ExportFormat.XLSX,
            ExportFormat.DOCX,
            ExportFormat.ZIP
        ]
        
        for fmt in formats:
            self.assertIsInstance(fmt.value, str)
            self.assertTrue(len(fmt.value) > 0)
    
    def test_export_status(self):
        """Test ExportStatus enum."""
        statuses = [
            ExportStatus.PENDING,
            ExportStatus.PROCESSING,
            ExportStatus.COMPLETED,
            ExportStatus.FAILED,
            ExportStatus.CANCELLED
        ]
        
        for status in statuses:
            self.assertIsInstance(status.value, str)
            self.assertTrue(len(status.value) > 0)
    
    def test_data_type(self):
        """Test DataType enum."""
        types = [
            DataType.TRANSCRIPTION,
            DataType.DOCUMENT_ANALYSIS,
            DataType.SEARCH_RESULTS,
            DataType.CLASSIFICATION_RESULTS,
            DataType.SUMMARY_RESULTS,
            DataType.STATISTICS,
            DataType.MIXED
        ]
        
        for data_type in types:
            self.assertIsInstance(data_type.value, str)
            self.assertTrue(len(data_type.value) > 0)


class TestDataClasses(unittest.TestCase):
    """Test data classes used in export system."""
    
    def test_export_template(self):
        """Test ExportTemplate data class."""
        template = ExportTemplate(
            template_id="test_template",
            name="Test Template",
            description="A test export template",
            format=ExportFormat.HTML,
            template_content="<html>{{content}}</html>",
            variables={"title": "Test"},
            custom_fields={"author": "Test User"},
            is_default=False
        )
        
        self.assertEqual(template.template_id, "test_template")
        self.assertEqual(template.name, "Test Template")
        self.assertEqual(template.description, "A test export template")
        self.assertEqual(template.format, ExportFormat.HTML)
        self.assertEqual(template.template_content, "<html>{{content}}</html>")
        self.assertEqual(template.variables, {"title": "Test"})
        self.assertEqual(template.custom_fields, {"author": "Test User"})
        self.assertFalse(template.is_default)
    
    def test_export_config(self):
        """Test ExportConfig data class."""
        config = ExportConfig(
            format=ExportFormat.JSON,
            include_metadata=True,
            include_timestamps=True,
            include_statistics=False,
            compress_output=True,
            validate_data=True,
            chunk_size=500,
            template_id="custom_template",
            custom_fields={"project": "Test Project"},
            output_encoding="utf-8",
            date_format="%Y-%m-%d %H:%M:%S"
        )
        
        self.assertEqual(config.format, ExportFormat.JSON)
        self.assertTrue(config.include_metadata)
        self.assertTrue(config.include_timestamps)
        self.assertFalse(config.include_statistics)
        self.assertTrue(config.compress_output)
        self.assertTrue(config.validate_data)
        self.assertEqual(config.chunk_size, 500)
        self.assertEqual(config.template_id, "custom_template")
        self.assertEqual(config.custom_fields, {"project": "Test Project"})
        self.assertEqual(config.output_encoding, "utf-8")
        self.assertEqual(config.date_format, "%Y-%m-%d %H:%M:%S")
    
    def test_export_progress(self):
        """Test ExportProgress data class."""
        progress = ExportProgress(
            export_id="export_123",
            status=ExportStatus.PROCESSING,
            progress_percentage=45.5,
            current_item=45,
            total_items=100,
            error_message=None,
            output_file=Path("output.json")
        )
        
        self.assertEqual(progress.export_id, "export_123")
        self.assertEqual(progress.status, ExportStatus.PROCESSING)
        self.assertEqual(progress.progress_percentage, 45.5)
        self.assertEqual(progress.current_item, 45)
        self.assertEqual(progress.total_items, 100)
        self.assertIsNone(progress.error_message)
        self.assertEqual(progress.output_file, Path("output.json"))
    
    def test_export_result(self):
        """Test ExportResult data class."""
        result = ExportResult(
            export_id="export_456",
            success=True,
            output_file=Path("result.csv"),
            format=ExportFormat.CSV,
            data_type=DataType.STATISTICS,
            item_count=250,
            file_size_bytes=1024,
            processing_time=2.5,
            validation_errors=["Warning: Missing field"],
            warnings=["Data truncated"],
            metadata={"rows": 250, "columns": 5}
        )
        
        self.assertEqual(result.export_id, "export_456")
        self.assertTrue(result.success)
        self.assertEqual(result.output_file, Path("result.csv"))
        self.assertEqual(result.format, ExportFormat.CSV)
        self.assertEqual(result.data_type, DataType.STATISTICS)
        self.assertEqual(result.item_count, 250)
        self.assertEqual(result.file_size_bytes, 1024)
        self.assertEqual(result.processing_time, 2.5)
        self.assertEqual(result.validation_errors, ["Warning: Missing field"])
        self.assertEqual(result.warnings, ["Data truncated"])
        self.assertEqual(result.metadata, {"rows": 250, "columns": 5})
    
    def test_batch_export_result(self):
        """Test BatchExportResult data class."""
        individual_result = ExportResult(
            export_id="batch_1",
            success=True,
            output_file=Path("batch1.json"),
            format=ExportFormat.JSON,
            data_type=DataType.MIXED,
            item_count=100,
            file_size_bytes=512,
            processing_time=1.0
        )
        
        batch_result = BatchExportResult(
            batch_id="batch_789",
            total_exports=5,
            successful_exports=4,
            failed_exports=1,
            processing_time=10.5,
            results=[individual_result],
            error_details={"export_5": "Invalid data format"}
        )
        
        self.assertEqual(batch_result.batch_id, "batch_789")
        self.assertEqual(batch_result.total_exports, 5)
        self.assertEqual(batch_result.successful_exports, 4)
        self.assertEqual(batch_result.failed_exports, 1)
        self.assertEqual(batch_result.processing_time, 10.5)
        self.assertEqual(len(batch_result.results), 1)
        self.assertEqual(batch_result.error_details, {"export_5": "Invalid data format"})


class TestExportSystem(unittest.TestCase):
    """Test ExportSystem class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.mock_settings = Mock()
        self.export_system = ExportSystem(self.mock_settings)
        
        # Test data
        self.test_data_list = [
            {"id": 1, "name": "Item 1", "value": 100},
            {"id": 2, "name": "Item 2", "value": 200},
            {"id": 3, "name": "Item 3", "value": 300}
        ]
        
        self.test_data_dict = {
            "title": "Test Document",
            "content": "This is test content",
            "metadata": {
                "author": "Test User",
                "created": "2024-01-01"
            }
        }
        
        # Create temporary directory for test files
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
    
    def tearDown(self):
        """Clean up test fixtures."""
        # Clean up temporary files
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_initialization(self):
        """Test export system initialization."""
        self.assertIsNotNone(self.export_system.templates)
        self.assertIsInstance(self.export_system.templates, dict)
        self.assertIsInstance(self.export_system.stats, dict)
        
        # Check default templates
        self.assertIn("default_json", self.export_system.templates)
        self.assertIn("default_csv", self.export_system.templates)
        self.assertIn("default_html_report", self.export_system.templates)
    
    def test_data_size_calculation(self):
        """Test data size calculation for progress tracking."""
        # Test list
        size = self.export_system._get_data_size(self.test_data_list)
        self.assertEqual(size, 3)
        
        # Test dict
        size = self.export_system._get_data_size(self.test_data_dict)
        self.assertEqual(size, 3)  # Number of keys
        
        # Test single item
        size = self.export_system._get_data_size("single item")
        self.assertEqual(size, 1)
    
    def test_data_type_determination(self):
        """Test data type determination."""
        # Test with mock objects
        mock_transcription = Mock()
        mock_transcription.__class__.__name__ = "TranscriptionResult"
        data_type = self.export_system._determine_data_type(mock_transcription)
        self.assertEqual(data_type, DataType.TRANSCRIPTION)
        
        mock_analysis = Mock()
        mock_analysis.__class__.__name__ = "DocumentAnalysisResult"
        data_type = self.export_system._determine_data_type(mock_analysis)
        self.assertEqual(data_type, DataType.DOCUMENT_ANALYSIS)
        
        # Test with list
        data_type = self.export_system._determine_data_type(self.test_data_list)
        self.assertEqual(data_type, DataType.MIXED)
    
    def test_data_validation(self):
        """Test data validation."""
        config = ExportConfig(format=ExportFormat.JSON)
        
        # Test valid data
        errors = self.export_system._validate_data(self.test_data_list, config)
        self.assertEqual(len(errors), 0)
        
        # Test None data
        errors = self.export_system._validate_data(None, config)
        self.assertGreater(len(errors), 0)
        self.assertIn("Data is None", errors)
        
        # Test empty data
        errors = self.export_system._validate_data([], config)
        self.assertGreater(len(errors), 0)
        self.assertIn("Data is empty", errors)
        
        # Test CSV validation
        csv_config = ExportConfig(format=ExportFormat.CSV)
        errors = self.export_system._validate_data(self.test_data_list, csv_config)
        self.assertEqual(len(errors), 0)  # Should be valid for CSV
        
        errors = self.export_system._validate_data("not tabular", csv_config)
        self.assertGreater(len(errors), 0)
    
    def test_json_data_preparation(self):
        """Test JSON data preparation."""
        config = ExportConfig(format=ExportFormat.JSON, include_metadata=True)
        json_data = self.export_system._prepare_json_data(self.test_data_list, config)
        
        self.assertIn('export_info', json_data)
        self.assertIn('metadata', json_data)
        self.assertIn('data', json_data)
        self.assertEqual(json_data['data'], self.test_data_list)
    
    def test_csv_data_preparation(self):
        """Test CSV data preparation."""
        config = ExportConfig(format=ExportFormat.CSV)
        csv_data = self.export_system._prepare_csv_data(self.test_data_list, config)
        
        self.assertIsInstance(csv_data, list)
        self.assertEqual(len(csv_data), 3)
        self.assertIn('id', csv_data[0])
        self.assertIn('name', csv_data[0])
        self.assertIn('value', csv_data[0])
    
    def test_object_flattening(self):
        """Test object flattening for CSV export."""
        config = ExportConfig(format=ExportFormat.CSV)
        flattened = self.export_system._flatten_object(self.test_data_dict, config)
        
        self.assertIn('title', flattened)
        self.assertIn('content', flattened)
        # Nested dict should be flattened or stringified
        self.assertTrue(any('metadata' in key for key in flattened.keys()))
    
    def test_serializable_conversion(self):
        """Test conversion to JSON-serializable format."""
        # Test datetime conversion
        now = datetime.now()
        result = self.export_system._convert_to_serializable(now)
        self.assertIsInstance(result, str)
        
        # Test nested structure
        nested_data = {
            "timestamp": now,
            "items": [1, 2, 3],
            "nested": {"key": "value"}
        }
        result = self.export_system._convert_to_serializable(nested_data)
        self.assertIsInstance(result['timestamp'], str)
        self.assertEqual(result['items'], [1, 2, 3])
        self.assertEqual(result['nested'], {"key": "value"})
    
    @patch('builtins.open', new_callable=mock_open)
    @patch('json.dump')
    def test_json_export(self, mock_json_dump, mock_file):
        """Test JSON export functionality."""
        config = ExportConfig(format=ExportFormat.JSON)
        output_path = self.temp_path / "test.json"
        progress = ExportProgress("test_export", ExportStatus.PROCESSING, total_items=3)
        
        # Mock file operations
        self.export_system._export_json(self.test_data_list, output_path, config, progress)
        
        # Verify file was opened for writing
        mock_file.assert_called_once_with(output_path, 'w', encoding='utf-8')
        mock_json_dump.assert_called_once()
        
        # Verify progress was updated
        self.assertEqual(progress.progress_percentage, 100.0)
    
    @patch('builtins.open', new_callable=mock_open)
    @patch('csv.writer')
    def test_csv_export(self, mock_csv_writer, mock_file):
        """Test CSV export functionality."""
        config = ExportConfig(format=ExportFormat.CSV)
        output_path = self.temp_path / "test.csv"
        progress = ExportProgress("test_export", ExportStatus.PROCESSING, total_items=3)
        
        # Mock CSV writer
        mock_writer = Mock()
        mock_csv_writer.return_value = mock_writer
        
        self.export_system._export_csv(self.test_data_list, output_path, config, progress)
        
        # Verify file was opened
        mock_file.assert_called_once_with(output_path, 'w', newline='', encoding='utf-8')
        
        # Verify CSV writer was used
        mock_csv_writer.assert_called_once()
        mock_writer.writerow.assert_called()  # Should write header and data rows
        
        # Verify progress was updated
        self.assertEqual(progress.progress_percentage, 100.0)
    
    @patch('xml.etree.ElementTree.ElementTree.write')
    def test_xml_export(self, mock_xml_write):
        """Test XML export functionality."""
        config = ExportConfig(format=ExportFormat.XML, include_metadata=True)
        output_path = self.temp_path / "test.xml"
        progress = ExportProgress("test_export", ExportStatus.PROCESSING, total_items=3)
        
        self.export_system._export_xml(self.test_data_list, output_path, config, progress)
        
        # Verify XML write was called
        mock_xml_write.assert_called_once_with(output_path, encoding='utf-8', xml_declaration=True)
        
        # Verify progress was updated
        self.assertEqual(progress.progress_percentage, 100.0)
    
    @patch('builtins.open', new_callable=mock_open)
    def test_html_export(self, mock_file):
        """Test HTML export functionality."""
        config = ExportConfig(format=ExportFormat.HTML, custom_fields={"title": "Test Report"})
        output_path = self.temp_path / "test.html"
        progress = ExportProgress("test_export", ExportStatus.PROCESSING, total_items=3)
        
        self.export_system._export_html(self.test_data_list, output_path, config, progress)
        
        # Verify file was opened for writing
        mock_file.assert_called_once_with(output_path, 'w', encoding='utf-8')
        
        # Verify progress was updated
        self.assertEqual(progress.progress_percentage, 100.0)
    
    @patch('builtins.open', new_callable=mock_open)
    def test_text_export(self, mock_file):
        """Test plain text export functionality."""
        config = ExportConfig(format=ExportFormat.TXT, include_metadata=True)
        output_path = self.temp_path / "test.txt"
        progress = ExportProgress("test_export", ExportStatus.PROCESSING, total_items=3)
        
        self.export_system._export_txt(self.test_data_list, output_path, config, progress)
        
        # Verify file was opened for writing
        mock_file.assert_called_once_with(output_path, 'w', encoding='utf-8')
        
        # Verify progress was updated
        self.assertEqual(progress.progress_percentage, 100.0)
    
    def test_template_management(self):
        """Test template management operations."""
        # Test adding template
        custom_template = ExportTemplate(
            template_id="custom_test",
            name="Custom Test Template",
            description="A custom template for testing",
            format=ExportFormat.HTML,
            template_content="<div>{{content}}</div>"
        )
        
        success = self.export_system.add_template(custom_template)
        self.assertTrue(success)
        self.assertIn("custom_test", self.export_system.templates)
        
        # Test getting templates
        templates = self.export_system.get_templates()
        self.assertIn("custom_test", templates)
        
        # Test removing template
        success = self.export_system.remove_template("custom_test")
        self.assertTrue(success)
        self.assertNotIn("custom_test", self.export_system.templates)
        
        # Test removing default template (should fail)
        success = self.export_system.remove_template("default_json")
        self.assertFalse(success)
        self.assertIn("default_json", self.export_system.templates)
    
    def test_template_application(self):
        """Test template variable application."""
        template_content = "<html><title>{{title}}</title><body>{{content}}</body></html>"
        variables = {
            "title": "Test Page",
            "content": "This is test content"
        }
        
        result = self.export_system._apply_template(template_content, variables)
        
        self.assertIn("Test Page", result)
        self.assertIn("This is test content", result)
        self.assertNotIn("{{title}}", result)
        self.assertNotIn("{{content}}", result)
    
    def test_statistics_management(self):
        """Test statistics tracking and management."""
        # Get initial stats
        initial_stats = self.export_system.get_stats()
        self.assertEqual(initial_stats['total_exports'], 0)
        
        # Clear stats
        self.export_system.clear_stats()
        cleared_stats = self.export_system.get_stats()
        self.assertEqual(cleared_stats['total_exports'], 0)
        self.assertEqual(cleared_stats['successful_exports'], 0)
    
    def test_active_exports_management(self):
        """Test active exports tracking."""
        # Initially no active exports
        active = self.export_system.get_active_exports()
        self.assertEqual(len(active), 0)
        
        # Add mock active export
        progress = ExportProgress("test_123", ExportStatus.PROCESSING)
        self.export_system.active_exports["test_123"] = progress
        
        active = self.export_system.get_active_exports()
        self.assertEqual(len(active), 1)
        self.assertIn("test_123", active)
        
        # Test cancellation
        success = self.export_system.cancel_export("test_123")
        self.assertTrue(success)
        self.assertEqual(progress.status, ExportStatus.CANCELLED)
        
        # Test cancelling non-existent export
        success = self.export_system.cancel_export("non_existent")
        self.assertFalse(success)


class TestExportSystemIntegration(unittest.TestCase):
    """Integration tests for Export System."""
    
    def setUp(self):
        """Set up integration test fixtures."""
        self.mock_settings = Mock()
        self.export_system = ExportSystem(self.mock_settings)
        
        # Create temporary directory for test files
        self.temp_dir = tempfile.mkdtemp()
        self.temp_path = Path(self.temp_dir)
        
        # Test data representing different system components
        self.transcription_data = {
            "text": "This is a test transcription",
            "confidence": 0.95,
            "language": "en",
            "duration": 10.5,
            "timestamp": datetime.now().isoformat()
        }
        
        self.analysis_data = [
            {
                "document_id": "doc_1",
                "title": "Test Document 1",
                "category": "technical",
                "summary": "This is a summary of document 1",
                "keywords": ["test", "document", "analysis"]
            },
            {
                "document_id": "doc_2", 
                "title": "Test Document 2",
                "category": "business",
                "summary": "This is a summary of document 2",
                "keywords": ["business", "report", "analysis"]
            }
        ]
    
    def tearDown(self):
        """Clean up integration test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch('pathlib.Path.stat')
    @patch('builtins.open', new_callable=mock_open)
    @patch('json.dump')
    def test_end_to_end_json_export(self, mock_json_dump, mock_file, mock_stat):
        """Test complete JSON export workflow."""
        # Mock file size
        mock_stat.return_value.st_size = 1024
        
        config = ExportConfig(
            format=ExportFormat.JSON,
            include_metadata=True,
            validate_data=True
        )
        
        output_path = self.temp_path / "transcription_export.json"
        
        # Track progress
        progress_updates = []
        def progress_callback(progress):
            progress_updates.append((progress.status, progress.progress_percentage))
        
        result = self.export_system.export_data(
            self.transcription_data,
            output_path,
            config,
            progress_callback
        )
        
        # Verify result
        self.assertIsInstance(result, ExportResult)
        self.assertTrue(result.success)
        self.assertEqual(result.format, ExportFormat.JSON)
        self.assertEqual(result.output_file, output_path)
        self.assertGreater(result.processing_time, 0)
        
        # Verify progress updates
        self.assertGreater(len(progress_updates), 0)
        final_status, final_progress = progress_updates[-1]
        self.assertEqual(final_status, ExportStatus.COMPLETED)
        self.assertEqual(final_progress, 100.0)
    
    @patch('pathlib.Path.stat')
    @patch('builtins.open', new_callable=mock_open)
    @patch('csv.writer')
    def test_end_to_end_csv_export(self, mock_csv_writer, mock_file, mock_stat):
        """Test complete CSV export workflow."""
        # Mock file size and CSV writer
        mock_stat.return_value.st_size = 2048
        mock_writer = Mock()
        mock_csv_writer.return_value = mock_writer
        
        config = ExportConfig(
            format=ExportFormat.CSV,
            include_metadata=True,
            validate_data=True
        )
        
        output_path = self.temp_path / "analysis_export.csv"
        
        result = self.export_system.export_data(
            self.analysis_data,
            output_path,
            config
        )
        
        # Verify result
        self.assertTrue(result.success)
        self.assertEqual(result.format, ExportFormat.CSV)
        self.assertEqual(result.item_count, 2)
        self.assertEqual(result.data_type, DataType.MIXED)
    
    def test_export_error_handling(self):
        """Test export error handling and recovery."""
        config = ExportConfig(format=ExportFormat.JSON)
        
        # Test with invalid output path
        invalid_path = Path("/invalid/path/that/does/not/exist.json")
        
        with self.assertRaises(ExportSystemError):
            self.export_system.export_data(
                self.transcription_data,
                invalid_path,
                config
            )
    
    def test_large_dataset_export_optimization(self):
        """Test export optimization for large datasets."""
        # Create large dataset
        large_data = [{"id": i, "value": f"item_{i}"} for i in range(1000)]
        
        config = ExportConfig(
            format=ExportFormat.CSV,
            chunk_size=100,  # Small chunk size for testing
            validate_data=False  # Skip validation for speed
        )
        
        output_path = self.temp_path / "large_export.csv"
        
        # Track progress updates
        progress_updates = []
        def progress_callback(progress):
            progress_updates.append(progress.progress_percentage)
        
        with patch('builtins.open', mock_open()):
            with patch('csv.writer') as mock_csv_writer:
                mock_writer = Mock()
                mock_csv_writer.return_value = mock_writer
                
                with patch('pathlib.Path.stat') as mock_stat:
                    mock_stat.return_value.st_size = 50000
                    
                    result = self.export_system.export_data(
                        large_data,
                        output_path,
                        config,
                        progress_callback
                    )
        
        # Verify large dataset was processed
        self.assertTrue(result.success)
        self.assertEqual(result.item_count, 1000)
        
        # Verify progress was tracked
        self.assertGreater(len(progress_updates), 1)
        self.assertEqual(progress_updates[-1], 100.0)
    
    def test_template_based_export(self):
        """Test template-based export functionality."""
        # Create custom template
        custom_template = ExportTemplate(
            template_id="integration_test",
            name="Integration Test Template",
            description="Template for integration testing",
            format=ExportFormat.HTML,
            template_content="""
            <html>
            <head><title>{{title}}</title></head>
            <body>
                <h1>{{title}}</h1>
                <p>Generated: {{timestamp}}</p>
                <div>{{content}}</div>
                <footer>Items: {{item_count}}</footer>
            </body>
            </html>
            """
        )
        
        # Add template
        self.export_system.add_template(custom_template)
        
        config = ExportConfig(
            format=ExportFormat.HTML,
            template_id="integration_test",
            custom_fields={"title": "Integration Test Report"}
        )
        
        output_path = self.temp_path / "template_export.html"
        
        with patch('builtins.open', mock_open()) as mock_file:
            with patch('pathlib.Path.stat') as mock_stat:
                mock_stat.return_value.st_size = 1500
                
                result = self.export_system.export_data(
                    self.analysis_data,
                    output_path,
                    config
                )
        
        # Verify template-based export
        self.assertTrue(result.success)
        self.assertEqual(result.format, ExportFormat.HTML)
        
        # Verify file was written
        mock_file.assert_called_once_with(output_path, 'w', encoding='utf-8')


if __name__ == '__main__':
    unittest.main()
