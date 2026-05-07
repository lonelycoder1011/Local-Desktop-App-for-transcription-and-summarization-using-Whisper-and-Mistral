"""Unit tests for Integration Testing Suite.

This module tests the comprehensive integration testing capabilities including:
- Test scenario execution and monitoring
- Performance regression detection
- Cross-component integration validation
- Stress testing and error recovery
- Test reporting and result compilation
"""

import unittest
from unittest.mock import Mock, patch, MagicMock, mock_open
import tempfile
import shutil
import json
import time
import threading
from pathlib import Path
from collections import defaultdict

from src.testing.integration_test_suite import (
    IntegrationTestSuite, TestScenario, TestResult, IntegrationTestResult,
    TestSuiteResult, PerformanceMonitor, run_integration_tests
)


class TestTestScenario(unittest.TestCase):
    """Test TestScenario enumeration."""
    
    def test_scenario_values(self):
        """Test scenario enumeration values."""
        expected_scenarios = [
            "audio_to_text", "document_processing", "search_query",
            "export_import", "multi_user", "stress_test", "performance_regression"
        ]
        
        for scenario in TestScenario:
            self.assertIn(scenario.value, expected_scenarios)
    
    def test_scenario_count(self):
        """Test number of scenarios."""
        self.assertEqual(len(TestScenario), 7)


class TestTestResult(unittest.TestCase):
    """Test TestResult enumeration."""
    
    def test_result_values(self):
        """Test result enumeration values."""
        expected_results = ["passed", "failed", "skipped", "error"]
        
        for result in TestResult:
            self.assertIn(result.value, expected_results)
    
    def test_result_count(self):
        """Test number of result types."""
        self.assertEqual(len(TestResult), 4)


class TestIntegrationTestResult(unittest.TestCase):
    """Test IntegrationTestResult data class."""
    
    def test_default_initialization(self):
        """Test default result initialization."""
        result = IntegrationTestResult(
            test_name="test",
            scenario=TestScenario.DOCUMENT_PROCESSING,
            result=TestResult.PASSED,
            execution_time=1.5,
            memory_usage=100.0,
            cpu_usage=25.0
        )
        
        self.assertEqual(result.test_name, "test")
        self.assertEqual(result.scenario, TestScenario.DOCUMENT_PROCESSING)
        self.assertEqual(result.result, TestResult.PASSED)
        self.assertEqual(result.execution_time, 1.5)
        self.assertEqual(result.memory_usage, 100.0)
        self.assertEqual(result.cpu_usage, 25.0)
        self.assertIsNone(result.error_message)
        self.assertEqual(result.details, {})
        self.assertEqual(result.performance_metrics, {})
    
    def test_custom_initialization(self):
        """Test custom result initialization."""
        details = {"processed_files": 5}
        metrics = {"peak_memory": 150.0}
        
        result = IntegrationTestResult(
            test_name="custom_test",
            scenario=TestScenario.STRESS_TEST,
            result=TestResult.FAILED,
            execution_time=2.5,
            memory_usage=200.0,
            cpu_usage=75.0,
            error_message="Test error",
            details=details,
            performance_metrics=metrics
        )
        
        self.assertEqual(result.test_name, "custom_test")
        self.assertEqual(result.scenario, TestScenario.STRESS_TEST)
        self.assertEqual(result.result, TestResult.FAILED)
        self.assertEqual(result.error_message, "Test error")
        self.assertEqual(result.details, details)
        self.assertEqual(result.performance_metrics, metrics)


class TestTestSuiteResult(unittest.TestCase):
    """Test TestSuiteResult data class."""
    
    def test_default_initialization(self):
        """Test default suite result initialization."""
        result = TestSuiteResult()
        
        self.assertEqual(result.total_tests, 0)
        self.assertEqual(result.passed_tests, 0)
        self.assertEqual(result.failed_tests, 0)
        self.assertEqual(result.skipped_tests, 0)
        self.assertEqual(result.error_tests, 0)
        self.assertEqual(result.total_execution_time, 0.0)
        self.assertEqual(result.average_memory_usage, 0.0)
        self.assertEqual(result.average_cpu_usage, 0.0)
        self.assertEqual(result.test_results, [])
        self.assertEqual(result.performance_baseline, {})
        self.assertFalse(result.regression_detected)


class TestPerformanceMonitor(unittest.TestCase):
    """Test PerformanceMonitor class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.monitor = PerformanceMonitor()
    
    @patch('src.testing.integration_test_suite.psutil.Process')
    @patch('src.testing.integration_test_suite.tracemalloc')
    @patch('src.testing.integration_test_suite.time.time')
    def test_monitoring_cycle(self, mock_time, mock_tracemalloc, mock_process):
        """Test complete monitoring cycle."""
        # Mock process
        mock_proc = Mock()
        mock_proc.memory_info.return_value.rss = 100 * 1024 * 1024  # 100 MB
        mock_proc.cpu_percent.return_value = 25.0
        mock_process.return_value = mock_proc
        
        # Mock time
        mock_time.side_effect = [1000.0, 1002.5]  # 2.5 second execution
        
        # Mock tracemalloc
        mock_tracemalloc.get_traced_memory.return_value = (50 * 1024 * 1024, 75 * 1024 * 1024)
        
        # Start monitoring
        self.monitor.start_monitoring()
        
        # Verify start calls
        mock_tracemalloc.start.assert_called_once()
        
        # Stop monitoring
        metrics = self.monitor.stop_monitoring()
        
        # Verify stop calls
        mock_tracemalloc.stop.assert_called_once()
        mock_tracemalloc.get_traced_memory.assert_called_once()
        
        # Verify metrics
        self.assertEqual(metrics['execution_time'], 2.5)
        self.assertIn('memory_usage', metrics)
        self.assertIn('peak_memory', metrics)
        self.assertIn('cpu_usage', metrics)


class TestIntegrationTestSuite(unittest.TestCase):
    """Test IntegrationTestSuite class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.suite = IntegrationTestSuite(self.temp_dir)
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
        self.suite.cleanup_test_environment()
    
    def test_initialization(self):
        """Test suite initialization."""
        self.assertIsInstance(self.suite.test_data_dir, Path)
        self.assertIsInstance(self.suite.temp_dir, Path)
        self.assertEqual(self.suite.results, [])
        self.assertIsInstance(self.suite.performance_monitor, PerformanceMonitor)
        self.assertIsNotNone(self.suite.settings)
        self.assertIsNotNone(self.suite.validation)
        self.assertIsNotNone(self.suite.error_handler)
        self.assertIsInstance(self.suite.performance_baselines, dict)
    
    def test_create_test_data(self):
        """Test test data creation."""
        test_files = self.suite.create_test_data()
        
        # Verify files created
        self.assertIn('text', test_files)
        self.assertIn('json', test_files)
        
        # Verify text file
        text_file = test_files['text']
        self.assertTrue(text_file.exists())
        content = text_file.read_text()
        self.assertIn("test document", content.lower())
        
        # Verify JSON file
        json_file = test_files['json']
        self.assertTrue(json_file.exists())
        with open(json_file, 'r') as f:
            data = json.load(f)
        self.assertIn('title', data)
        self.assertIn('content', data)
        self.assertIn('metadata', data)
    
    @patch('src.testing.integration_test_suite.time.time')
    def test_run_test_success(self, mock_time):
        """Test successful test execution."""
        mock_time.side_effect = [1000.0, 1002.0]  # 2 second execution
        
        def mock_test_func():
            """Mock test function that passes."""
            pass
        
        with patch.object(self.suite.performance_monitor, 'start_monitoring'):
            with patch.object(self.suite.performance_monitor, 'stop_monitoring') as mock_stop:
                mock_stop.return_value = {
                    'execution_time': 2.0,
                    'memory_usage': 50.0,
                    'peak_memory': 75.0,
                    'cpu_usage': 30.0
                }
                
                result = self.suite.run_test(
                    mock_test_func,
                    "Test Success",
                    TestScenario.DOCUMENT_PROCESSING
                )
        
        # Verify result
        self.assertEqual(result.test_name, "Test Success")
        self.assertEqual(result.scenario, TestScenario.DOCUMENT_PROCESSING)
        self.assertEqual(result.result, TestResult.PASSED)
        self.assertIsNone(result.error_message)
        self.assertEqual(len(self.suite.results), 1)
    
    def test_run_test_failure(self):
        """Test failed test execution."""
        def mock_test_func():
            """Mock test function that fails."""
            raise ValueError("Test error")
        
        with patch.object(self.suite.performance_monitor, 'start_monitoring'):
            with patch.object(self.suite.performance_monitor, 'stop_monitoring') as mock_stop:
                mock_stop.return_value = {
                    'execution_time': 1.0,
                    'memory_usage': 25.0,
                    'peak_memory': 30.0,
                    'cpu_usage': 15.0
                }
                
                result = self.suite.run_test(
                    mock_test_func,
                    "Test Failure",
                    TestScenario.STRESS_TEST
                )
        
        # Verify result
        self.assertEqual(result.result, TestResult.FAILED)
        self.assertIn("ValueError: Test error", result.error_message)
    
    def test_run_test_skip(self):
        """Test skipped test execution."""
        def mock_test_func():
            """Mock test function that skips."""
            raise unittest.SkipTest("Test skipped")
        
        with patch.object(self.suite.performance_monitor, 'start_monitoring'):
            with patch.object(self.suite.performance_monitor, 'stop_monitoring') as mock_stop:
                mock_stop.return_value = {
                    'execution_time': 0.1,
                    'memory_usage': 5.0,
                    'peak_memory': 5.0,
                    'cpu_usage': 2.0
                }
                
                result = self.suite.run_test(
                    mock_test_func,
                    "Test Skip",
                    TestScenario.SEARCH_QUERY
                )
        
        # Verify result
        self.assertEqual(result.result, TestResult.SKIPPED)
        self.assertEqual(result.error_message, "Test skipped")
    
    def test_document_processing_workflow(self):
        """Test document processing workflow."""
        # Mock document processor
        mock_processor = Mock()
        mock_result = Mock()
        mock_result.status.name = 'COMPLETED'
        mock_result.text = "Processed text content"
        mock_result.metadata = {"key": "value"}
        mock_processor.process_file.return_value = mock_result
        
        self.suite.document_processor = mock_processor
        
        # Run test
        self.suite.test_document_processing_workflow()
        
        # Verify processor was called
        mock_processor.process_file.assert_called_once()
    
    def test_document_processing_workflow_no_processor(self):
        """Test document processing workflow without processor."""
        self.suite.document_processor = None
        
        # Should skip test
        with self.assertRaises(unittest.SkipTest):
            self.suite.test_document_processing_workflow()
    
    @patch('src.testing.integration_test_suite.patch')
    def test_search_query_workflow(self, mock_patch_func):
        """Test search query workflow."""
        # Mock search system
        mock_search_system = Mock()
        mock_results = Mock()
        mock_results.total_results = 3
        mock_results.results = [
            Mock(title="Doc 1", relevance_score=0.95),
            Mock(title="Doc 2", relevance_score=0.87),
            Mock(title="Doc 3", relevance_score=0.82)
        ]
        mock_results.search_time = 0.15
        
        # Mock patch context manager
        mock_context = Mock()
        mock_context.__enter__ = Mock(return_value=Mock())
        mock_context.__exit__ = Mock(return_value=None)
        mock_patch_func.object.return_value = mock_context
        
        self.suite.search_system = mock_search_system
        
        # Configure mock to return our results
        mock_search_system.search.return_value = mock_results
        
        # Run test with patched search
        with patch.object(self.suite.search_system, 'search', return_value=mock_results):
            self.suite.test_search_query_workflow()
    
    def test_search_query_workflow_no_system(self):
        """Test search query workflow without search system."""
        self.suite.search_system = None
        
        # Should skip test
        with self.assertRaises(unittest.SkipTest):
            self.suite.test_search_query_workflow()
    
    def test_export_import_workflow(self):
        """Test export import workflow."""
        # Run test
        self.suite.test_export_import_workflow()
        
        # Verify files were created
        export_file = self.suite.temp_dir / "export_test.json"
        csv_file = self.suite.temp_dir / "export_test.csv"
        
        self.assertTrue(export_file.exists())
        self.assertTrue(csv_file.exists())
        
        # Verify JSON content
        with open(export_file, 'r') as f:
            data = json.load(f)
        self.assertIn('documents', data)
        self.assertIn('metadata', data)
    
    def test_large_document_processing(self):
        """Test large document processing."""
        # Mock document processor
        mock_processor = Mock()
        mock_result = Mock()
        mock_result.status.name = 'COMPLETED'
        mock_result.text = "Large processed content"
        mock_processor.process_file.return_value = mock_result
        
        self.suite.document_processor = mock_processor
        
        # Run test
        self.suite.test_large_document_processing()
        
        # Verify processor was called
        mock_processor.process_file.assert_called_once()
        
        # Verify large file was created
        large_file = self.suite.temp_dir / "large_document.txt"
        self.assertTrue(large_file.exists())
        content = large_file.read_text()
        self.assertGreater(len(content), 100000)  # Should be large
    
    def test_concurrent_processing(self):
        """Test concurrent processing."""
        # Mock document processor
        mock_processor = Mock()
        mock_result = Mock()
        mock_result.status.name = 'COMPLETED'
        mock_result.text = "Processed content"
        mock_processor.process_file.return_value = mock_result
        
        self.suite.document_processor = mock_processor
        
        # Run test
        self.suite.test_concurrent_processing()
        
        # Verify processor was called multiple times
        self.assertEqual(mock_processor.process_file.call_count, 5)
    
    @patch('src.testing.integration_test_suite.psutil.Process')
    def test_memory_usage_limits(self, mock_process):
        """Test memory usage limits."""
        # Mock process memory info
        mock_proc = Mock()
        mock_proc.memory_info.return_value.rss = 100 * 1024 * 1024  # 100 MB
        mock_process.return_value = mock_proc
        
        # Run test
        self.suite.test_memory_usage_limits()
        
        # Test should complete without assertion error
        # (actual memory usage depends on system)
    
    def test_error_recovery(self):
        """Test error recovery."""
        # Mock document processor
        mock_processor = Mock()
        mock_result = Mock()
        mock_result.status.name = 'ERROR'
        mock_processor.process_file.return_value = mock_result
        
        self.suite.document_processor = mock_processor
        
        # Run test
        self.suite.test_error_recovery()
        
        # Test should complete (error handling is tested)
    
    def test_compile_results(self):
        """Test result compilation."""
        # Add mock results
        self.suite.results = [
            IntegrationTestResult(
                "Test 1", TestScenario.DOCUMENT_PROCESSING, TestResult.PASSED,
                1.0, 50.0, 25.0
            ),
            IntegrationTestResult(
                "Test 2", TestScenario.SEARCH_QUERY, TestResult.FAILED,
                2.0, 75.0, 35.0, "Error message"
            ),
            IntegrationTestResult(
                "Test 3", TestScenario.STRESS_TEST, TestResult.SKIPPED,
                0.1, 10.0, 5.0, "Skipped"
            )
        ]
        
        # Compile results
        suite_result = self.suite._compile_results()
        
        # Verify compilation
        self.assertEqual(suite_result.total_tests, 3)
        self.assertEqual(suite_result.passed_tests, 1)
        self.assertEqual(suite_result.failed_tests, 1)
        self.assertEqual(suite_result.skipped_tests, 1)
        self.assertEqual(suite_result.error_tests, 0)
        self.assertEqual(suite_result.total_execution_time, 3.1)
        self.assertEqual(suite_result.average_memory_usage, 45.0)
        self.assertEqual(suite_result.average_cpu_usage, 21.67, places=1)
    
    def test_check_performance_regression(self):
        """Test performance regression detection."""
        # Add results with regression
        self.suite.results = [
            IntegrationTestResult(
                "Slow Test", TestScenario.DOCUMENT_PROCESSING, TestResult.PASSED,
                10.0, 600.0, 25.0  # Exceeds baselines
            )
        ]
        
        # Check regression
        regression = self.suite._check_performance_regression()
        
        # Should detect regression
        self.assertTrue(regression)
    
    def test_generate_report(self):
        """Test report generation."""
        # Create suite result
        suite_result = TestSuiteResult()
        suite_result.total_tests = 2
        suite_result.passed_tests = 1
        suite_result.failed_tests = 1
        suite_result.total_execution_time = 3.0
        suite_result.average_memory_usage = 100.0
        suite_result.average_cpu_usage = 50.0
        suite_result.test_results = [
            IntegrationTestResult(
                "Test 1", TestScenario.DOCUMENT_PROCESSING, TestResult.PASSED,
                1.5, 75.0, 30.0
            ),
            IntegrationTestResult(
                "Test 2", TestScenario.SEARCH_QUERY, TestResult.FAILED,
                1.5, 125.0, 70.0, "Test failed"
            )
        ]
        
        # Generate report
        report = self.suite.generate_report(suite_result)
        
        # Verify report content
        self.assertIn("Integration Test Suite Report", report)
        self.assertIn("Total Tests: 2", report)
        self.assertIn("Passed: 1", report)
        self.assertIn("Failed: 1", report)
        self.assertIn("Success Rate: 50.0%", report)
        self.assertIn("Test 1", report)
        self.assertIn("Test 2", report)
        self.assertIn("✅", report)  # Passed icon
        self.assertIn("❌", report)  # Failed icon
    
    def test_generate_report_with_file(self):
        """Test report generation with file output."""
        suite_result = TestSuiteResult()
        suite_result.total_tests = 1
        suite_result.passed_tests = 1
        
        output_file = self.temp_dir / "test_report.md"
        
        # Generate report
        report = self.suite.generate_report(suite_result, output_file)
        
        # Verify file created
        self.assertTrue(output_file.exists())
        
        # Verify file content matches return value
        file_content = output_file.read_text()
        self.assertEqual(file_content, report)
    
    @patch('src.testing.integration_test_suite.IntegrationTestSuite.setup_test_environment')
    @patch('src.testing.integration_test_suite.IntegrationTestSuite.cleanup_test_environment')
    def test_run_all_tests(self, mock_cleanup, mock_setup):
        """Test running all tests."""
        # Mock test methods to avoid actual execution
        with patch.object(self.suite, 'run_test') as mock_run_test:
            mock_run_test.return_value = IntegrationTestResult(
                "Mock Test", TestScenario.DOCUMENT_PROCESSING, TestResult.PASSED,
                1.0, 50.0, 25.0
            )
            
            # Run all tests
            result = self.suite.run_all_tests()
            
            # Verify setup and cleanup called
            mock_setup.assert_called_once()
            mock_cleanup.assert_called_once()
            
            # Verify tests were run
            self.assertGreater(mock_run_test.call_count, 0)
            
            # Verify result structure
            self.assertIsInstance(result, TestSuiteResult)


class TestIntegrationTestSuiteIntegration(unittest.TestCase):
    """Integration tests for IntegrationTestSuite."""
    
    def setUp(self):
        """Set up integration test fixtures."""
        self.temp_dir = Path(tempfile.mkdtemp())
    
    def tearDown(self):
        """Clean up integration test fixtures."""
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch('src.testing.integration_test_suite.IntegrationTestSuite.setup_test_environment')
    @patch('src.testing.integration_test_suite.IntegrationTestSuite.cleanup_test_environment')
    def test_run_integration_tests_function(self, mock_cleanup, mock_setup):
        """Test run_integration_tests convenience function."""
        output_file = self.temp_dir / "integration_report.md"
        
        # Mock the test execution to avoid actual component dependencies
        with patch('src.testing.integration_test_suite.IntegrationTestSuite.run_all_tests') as mock_run:
            mock_result = TestSuiteResult()
            mock_result.total_tests = 1
            mock_result.passed_tests = 1
            mock_run.return_value = mock_result
            
            with patch('src.testing.integration_test_suite.IntegrationTestSuite.generate_report') as mock_report:
                mock_report.return_value = "Mock report content"
                
                # Run integration tests
                result = run_integration_tests(self.temp_dir, output_file)
                
                # Verify result
                self.assertIsInstance(result, TestSuiteResult)
                self.assertEqual(result.total_tests, 1)
                self.assertEqual(result.passed_tests, 1)
                
                # Verify report generation was called
                mock_report.assert_called_once()
    
    def test_full_workflow_with_mocks(self):
        """Test full workflow with mocked components."""
        suite = IntegrationTestSuite(self.temp_dir)
        
        # Mock all components to avoid dependencies
        suite.document_processor = Mock()
        suite.text_processor = Mock()
        suite.embedding_handler = Mock()
        suite.search_system = Mock()
        
        # Configure mocks
        mock_doc_result = Mock()
        mock_doc_result.status.name = 'COMPLETED'
        mock_doc_result.text = "Test content"
        mock_doc_result.metadata = {}
        suite.document_processor.process_file.return_value = mock_doc_result
        
        mock_analysis = Mock()
        mock_analysis.word_count = 10
        mock_analysis.keywords = ["test", "content"]
        suite.text_processor.analyze_text.return_value = mock_analysis
        
        mock_embedding = Mock()
        mock_embedding.embeddings = [0.1, 0.2, 0.3]
        suite.embedding_handler.encode_single_text.return_value = mock_embedding
        
        # Run specific test
        try:
            suite.test_document_processing_workflow()
            test_passed = True
        except Exception as e:
            test_passed = False
            print(f"Test failed: {e}")
        
        # Verify test execution
        self.assertTrue(test_passed)
        suite.document_processor.process_file.assert_called()


if __name__ == '__main__':
    unittest.main()
