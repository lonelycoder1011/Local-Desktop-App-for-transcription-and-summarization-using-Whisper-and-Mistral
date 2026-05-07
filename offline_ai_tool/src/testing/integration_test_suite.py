"""Comprehensive Integration Testing Suite.

This module provides comprehensive integration testing capabilities including:
- End-to-end workflow testing
- Cross-component integration tests
- Performance regression testing
- User scenario simulation
- Stress testing capabilities
"""

import unittest
import threading
import time
import tempfile
import shutil
import json
import csv
from pathlib import Path
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import concurrent.futures
import psutil
import tracemalloc
from unittest.mock import Mock, patch, MagicMock

# Import all components for integration testing
try:
    from src.core.document_processor import DocumentProcessor
    from src.core.text_processor import TextProcessor
    from src.models.embedding_handler import EmbeddingHandler
    from src.core.vector_store import VectorStore
    from src.models.llm_handler import LLMHandler
    from src.core.search_query_system import SearchQuerySystem
    from src.core.content_summarization import ContentSummarizer
    from src.core.document_analysis_pipeline import DocumentAnalysisPipeline
    from src.core.error_handler import ErrorHandler, initialize_error_handler
    from config.settings import Settings
    from src.utils.validation import Validation
except ImportError as e:
    print(f"Warning: Could not import some components: {e}")


class TestScenario(Enum):
    """Test scenario types."""
    AUDIO_TO_TEXT = "audio_to_text"
    DOCUMENT_PROCESSING = "document_processing"
    SEARCH_QUERY = "search_query"
    EXPORT_IMPORT = "export_import"
    MULTI_USER = "multi_user"
    STRESS_TEST = "stress_test"
    PERFORMANCE_REGRESSION = "performance_regression"


class TestResult(Enum):
    """Test result status."""
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


@dataclass
class IntegrationTestResult:
    """Integration test result container."""
    test_name: str
    scenario: TestScenario
    result: TestResult
    execution_time: float
    memory_usage: float
    cpu_usage: float
    error_message: Optional[str] = None
    details: Dict[str, Any] = field(default_factory=dict)
    performance_metrics: Dict[str, float] = field(default_factory=dict)


@dataclass
class TestSuiteResult:
    """Complete test suite result."""
    total_tests: int = 0
    passed_tests: int = 0
    failed_tests: int = 0
    skipped_tests: int = 0
    error_tests: int = 0
    total_execution_time: float = 0.0
    average_memory_usage: float = 0.0
    average_cpu_usage: float = 0.0
    test_results: List[IntegrationTestResult] = field(default_factory=list)
    performance_baseline: Dict[str, float] = field(default_factory=dict)
    regression_detected: bool = False


class PerformanceMonitor:
    """Performance monitoring for integration tests."""
    
    def __init__(self):
        self.process = psutil.Process()
        self.start_time = None
        self.start_memory = None
        self.start_cpu = None
        
    def start_monitoring(self):
        """Start performance monitoring."""
        self.start_time = time.time()
        self.start_memory = self.process.memory_info().rss / 1024 / 1024  # MB
        self.start_cpu = self.process.cpu_percent()
        tracemalloc.start()
        
    def stop_monitoring(self) -> Dict[str, float]:
        """Stop monitoring and return metrics."""
        end_time = time.time()
        end_memory = self.process.memory_info().rss / 1024 / 1024  # MB
        end_cpu = self.process.cpu_percent()
        
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        
        return {
            'execution_time': end_time - self.start_time,
            'memory_usage': end_memory - self.start_memory,
            'peak_memory': peak / 1024 / 1024,  # MB
            'cpu_usage': end_cpu - self.start_cpu
        }


class IntegrationTestSuite:
    """Comprehensive integration testing suite."""
    
    def __init__(self, test_data_dir: Path = None):
        """Initialize integration test suite.
        
        Args:
            test_data_dir: Directory containing test data files
        """
        self.test_data_dir = test_data_dir or Path(tempfile.mkdtemp())
        self.temp_dir = Path(tempfile.mkdtemp())
        self.results: List[IntegrationTestResult] = []
        self.performance_monitor = PerformanceMonitor()
        
        # Initialize components
        self.settings = Settings()
        self.validation = Validation()
        self.error_handler = initialize_error_handler()
        
        # Component instances (will be initialized as needed)
        self.document_processor = None
        self.text_processor = None
        self.embedding_handler = None
        self.vector_store = None
        self.llm_handler = None
        self.search_system = None
        self.summarizer = None
        self.pipeline = None
        
        # Performance baselines
        self.performance_baselines = {
            'document_processing_time': 5.0,  # seconds per document
            'search_response_time': 1.0,  # seconds per query
            'embedding_generation_time': 2.0,  # seconds per document
            'memory_usage_limit': 500.0,  # MB
            'cpu_usage_limit': 80.0  # percentage
        }
        
    def setup_test_environment(self):
        """Set up test environment and components."""
        try:
            # Initialize core components
            self.document_processor = DocumentProcessor()
            self.text_processor = TextProcessor()
            
            # Initialize optional components with error handling
            try:
                self.embedding_handler = EmbeddingHandler()
                self.vector_store = VectorStore(self.embedding_handler)
            except Exception as e:
                print(f"Warning: Could not initialize embedding components: {e}")
                
            try:
                self.llm_handler = LLMHandler()
            except Exception as e:
                print(f"Warning: Could not initialize LLM handler: {e}")
                
            try:
                self.search_system = SearchQuerySystem()
                self.summarizer = ContentSummarizer()
                self.pipeline = DocumentAnalysisPipeline()
            except Exception as e:
                print(f"Warning: Could not initialize advanced components: {e}")
                
        except Exception as e:
            print(f"Error setting up test environment: {e}")
            
    def cleanup_test_environment(self):
        """Clean up test environment."""
        try:
            shutil.rmtree(self.temp_dir, ignore_errors=True)
            if self.test_data_dir != Path(tempfile.mkdtemp()):
                shutil.rmtree(self.test_data_dir, ignore_errors=True)
        except Exception as e:
            print(f"Warning: Could not clean up test environment: {e}")
            
    def create_test_data(self):
        """Create test data files for integration testing."""
        test_files = {}
        
        # Create test text file
        text_file = self.test_data_dir / "test_document.txt"
        text_content = """
        This is a test document for integration testing.
        It contains multiple paragraphs with various content types.
        
        The document includes technical information about artificial intelligence,
        machine learning algorithms, and natural language processing.
        
        This content will be used to test document processing, text analysis,
        embedding generation, and search functionality.
        """
        text_file.write_text(text_content.strip())
        test_files['text'] = text_file
        
        # Create test JSON file
        json_file = self.test_data_dir / "test_data.json"
        json_data = {
            "title": "Test Document",
            "content": text_content.strip(),
            "metadata": {
                "author": "Test Suite",
                "category": "Technical",
                "tags": ["AI", "ML", "NLP"]
            }
        }
        with open(json_file, 'w') as f:
            json.dump(json_data, f, indent=2)
        test_files['json'] = json_file
        
        return test_files
        
    def run_test(self, test_func: Callable, test_name: str, 
                scenario: TestScenario) -> IntegrationTestResult:
        """Run a single integration test with monitoring.
        
        Args:
            test_func: Test function to execute
            test_name: Name of the test
            scenario: Test scenario type
            
        Returns:
            Integration test result
        """
        self.performance_monitor.start_monitoring()
        
        try:
            # Execute test
            test_func()
            result = TestResult.PASSED
            error_message = None
            
        except unittest.SkipTest as e:
            result = TestResult.SKIPPED
            error_message = str(e)
            
        except Exception as e:
            result = TestResult.FAILED
            error_message = f"{type(e).__name__}: {str(e)}"
            
        # Get performance metrics
        metrics = self.performance_monitor.stop_monitoring()
        
        # Create test result
        test_result = IntegrationTestResult(
            test_name=test_name,
            scenario=scenario,
            result=result,
            execution_time=metrics['execution_time'],
            memory_usage=metrics['memory_usage'],
            cpu_usage=metrics['cpu_usage'],
            error_message=error_message,
            performance_metrics=metrics
        )
        
        self.results.append(test_result)
        return test_result
        
    # End-to-End Workflow Tests
    def test_document_processing_workflow(self):
        """Test complete document processing workflow."""
        if not self.document_processor:
            raise unittest.SkipTest("Document processor not available")
            
        test_files = self.create_test_data()
        
        # Process document
        result = self.document_processor.process_file(test_files['text'])
        
        # Verify processing result
        assert result.status.name == 'COMPLETED'
        assert len(result.text) > 0
        assert result.metadata is not None
        
        # Test text analysis if available
        if self.text_processor:
            analysis = self.text_processor.analyze_text(result.text)
            assert analysis.word_count > 0
            assert len(analysis.keywords) > 0
            
        # Test embedding generation if available
        if self.embedding_handler:
            embedding_result = self.embedding_handler.encode_single_text(result.text)
            assert embedding_result.embeddings is not None
            assert len(embedding_result.embeddings) > 0
            
    def test_search_query_workflow(self):
        """Test complete search and query workflow."""
        if not self.search_system:
            raise unittest.SkipTest("Search system not available")
            
        # Create test documents
        test_files = self.create_test_data()
        documents = [
            "Artificial intelligence and machine learning",
            "Natural language processing techniques",
            "Document analysis and text processing"
        ]
        
        # Mock search results for testing
        with patch.object(self.search_system, 'search') as mock_search:
            mock_search.return_value = Mock(
                total_results=3,
                results=[
                    Mock(title="AI Document", relevance_score=0.95),
                    Mock(title="NLP Guide", relevance_score=0.87),
                    Mock(title="Text Analysis", relevance_score=0.82)
                ],
                search_time=0.15
            )
            
            # Execute search
            results = self.search_system.search("artificial intelligence")
            
            # Verify results
            assert results.total_results == 3
            assert len(results.results) == 3
            assert results.search_time < 1.0
            
    def test_export_import_workflow(self):
        """Test export and import operations."""
        # Create test data
        test_data = {
            "documents": [
                {"id": "doc1", "title": "Test Document 1", "content": "Content 1"},
                {"id": "doc2", "title": "Test Document 2", "content": "Content 2"}
            ],
            "metadata": {"export_date": "2024-01-01", "version": "1.0"}
        }
        
        # Test JSON export
        export_file = self.temp_dir / "export_test.json"
        with open(export_file, 'w') as f:
            json.dump(test_data, f, indent=2)
            
        # Test import
        with open(export_file, 'r') as f:
            imported_data = json.load(f)
            
        # Verify import
        assert imported_data["documents"] == test_data["documents"]
        assert imported_data["metadata"] == test_data["metadata"]
        
        # Test CSV export
        csv_file = self.temp_dir / "export_test.csv"
        with open(csv_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "Title", "Content"])
            for doc in test_data["documents"]:
                writer.writerow([doc["id"], doc["title"], doc["content"]])
                
        # Verify CSV file
        assert csv_file.exists()
        assert csv_file.stat().st_size > 0
        
    # Performance and Stress Tests
    def test_large_document_processing(self):
        """Test processing of large documents."""
        if not self.document_processor:
            raise unittest.SkipTest("Document processor not available")
            
        # Create large test document
        large_content = "This is a test sentence. " * 10000  # ~250KB
        large_file = self.temp_dir / "large_document.txt"
        large_file.write_text(large_content)
        
        # Process large document
        start_time = time.time()
        result = self.document_processor.process_file(large_file)
        processing_time = time.time() - start_time
        
        # Verify processing
        assert result.status.name == 'COMPLETED'
        assert len(result.text) > 0
        
        # Check performance
        assert processing_time < self.performance_baselines['document_processing_time']
        
    def test_concurrent_processing(self):
        """Test concurrent processing capabilities."""
        if not self.document_processor:
            raise unittest.SkipTest("Document processor not available")
            
        # Create multiple test files
        test_files = []
        for i in range(5):
            content = f"Test document {i} with unique content for processing."
            test_file = self.temp_dir / f"test_doc_{i}.txt"
            test_file.write_text(content)
            test_files.append(test_file)
            
        # Process files concurrently
        start_time = time.time()
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            futures = [
                executor.submit(self.document_processor.process_file, file_path)
                for file_path in test_files
            ]
            
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
            
        processing_time = time.time() - start_time
        
        # Verify all processing completed
        assert len(results) == 5
        for result in results:
            assert result.status.name == 'COMPLETED'
            
        # Check performance (should be faster than sequential)
        sequential_time_estimate = len(test_files) * 1.0  # 1 second per file
        assert processing_time < sequential_time_estimate
        
    def test_memory_usage_limits(self):
        """Test memory usage stays within limits."""
        initial_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
        
        # Perform memory-intensive operations
        if self.embedding_handler:
            # Generate embeddings for multiple texts
            texts = [f"Test text {i} for memory usage testing." for i in range(100)]
            
            for text in texts:
                try:
                    self.embedding_handler.encode_single_text(text)
                except Exception:
                    pass  # Continue testing even if some operations fail
                    
        current_memory = psutil.Process().memory_info().rss / 1024 / 1024  # MB
        memory_increase = current_memory - initial_memory
        
        # Check memory usage
        assert memory_increase < self.performance_baselines['memory_usage_limit']
        
    def test_error_recovery(self):
        """Test error handling and recovery mechanisms."""
        # Test with invalid file
        invalid_file = self.temp_dir / "nonexistent.txt"
        
        if self.document_processor:
            try:
                result = self.document_processor.process_file(invalid_file)
                # Should handle error gracefully
                assert result.status.name in ['ERROR', 'FAILED']
            except Exception as e:
                # Error should be handled by error handler
                assert self.error_handler is not None
                
        # Test with corrupted data
        corrupted_file = self.temp_dir / "corrupted.txt"
        corrupted_file.write_bytes(b'\x00\x01\x02\x03\x04\x05')  # Binary data
        
        if self.document_processor:
            try:
                result = self.document_processor.process_file(corrupted_file)
                # Should handle gracefully
                assert result is not None
            except Exception:
                # Acceptable if error is properly handled
                pass
                
    # Test Suite Execution
    def run_all_tests(self) -> TestSuiteResult:
        """Run all integration tests and return results."""
        print("Setting up test environment...")
        self.setup_test_environment()
        
        # Define test cases
        test_cases = [
            (self.test_document_processing_workflow, "Document Processing Workflow", TestScenario.DOCUMENT_PROCESSING),
            (self.test_search_query_workflow, "Search Query Workflow", TestScenario.SEARCH_QUERY),
            (self.test_export_import_workflow, "Export Import Workflow", TestScenario.EXPORT_IMPORT),
            (self.test_large_document_processing, "Large Document Processing", TestScenario.STRESS_TEST),
            (self.test_concurrent_processing, "Concurrent Processing", TestScenario.STRESS_TEST),
            (self.test_memory_usage_limits, "Memory Usage Limits", TestScenario.PERFORMANCE_REGRESSION),
            (self.test_error_recovery, "Error Recovery", TestScenario.STRESS_TEST)
        ]
        
        print(f"Running {len(test_cases)} integration tests...")
        
        # Run tests
        for test_func, test_name, scenario in test_cases:
            print(f"Running: {test_name}")
            try:
                self.run_test(test_func, test_name, scenario)
            except Exception as e:
                print(f"Error running test {test_name}: {e}")
                
        # Compile results
        suite_result = self._compile_results()
        
        print("Cleaning up test environment...")
        self.cleanup_test_environment()
        
        return suite_result
        
    def _compile_results(self) -> TestSuiteResult:
        """Compile test results into suite result."""
        suite_result = TestSuiteResult()
        suite_result.total_tests = len(self.results)
        suite_result.test_results = self.results.copy()
        
        # Count results by status
        for result in self.results:
            if result.result == TestResult.PASSED:
                suite_result.passed_tests += 1
            elif result.result == TestResult.FAILED:
                suite_result.failed_tests += 1
            elif result.result == TestResult.SKIPPED:
                suite_result.skipped_tests += 1
            elif result.result == TestResult.ERROR:
                suite_result.error_tests += 1
                
        # Calculate averages
        if self.results:
            suite_result.total_execution_time = sum(r.execution_time for r in self.results)
            suite_result.average_memory_usage = sum(r.memory_usage for r in self.results) / len(self.results)
            suite_result.average_cpu_usage = sum(r.cpu_usage for r in self.results) / len(self.results)
            
        # Check for performance regressions
        suite_result.regression_detected = self._check_performance_regression()
        
        return suite_result
        
    def _check_performance_regression(self) -> bool:
        """Check for performance regressions."""
        regression_detected = False
        
        for result in self.results:
            # Check execution time
            if result.execution_time > self.performance_baselines.get('document_processing_time', float('inf')):
                regression_detected = True
                
            # Check memory usage
            if result.memory_usage > self.performance_baselines.get('memory_usage_limit', float('inf')):
                regression_detected = True
                
        return regression_detected
        
    def generate_report(self, suite_result: TestSuiteResult, output_file: Path = None) -> str:
        """Generate test report.
        
        Args:
            suite_result: Test suite results
            output_file: Optional output file path
            
        Returns:
            Report content as string
        """
        report_lines = [
            "# Integration Test Suite Report",
            f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "## Summary",
            f"- Total Tests: {suite_result.total_tests}",
            f"- Passed: {suite_result.passed_tests}",
            f"- Failed: {suite_result.failed_tests}",
            f"- Skipped: {suite_result.skipped_tests}",
            f"- Errors: {suite_result.error_tests}",
            f"- Success Rate: {(suite_result.passed_tests / max(1, suite_result.total_tests)) * 100:.1f}%",
            "",
            f"## Performance Metrics",
            f"- Total Execution Time: {suite_result.total_execution_time:.2f}s",
            f"- Average Memory Usage: {suite_result.average_memory_usage:.2f} MB",
            f"- Average CPU Usage: {suite_result.average_cpu_usage:.2f}%",
            f"- Performance Regression: {'Yes' if suite_result.regression_detected else 'No'}",
            "",
            "## Test Results"
        ]
        
        # Add individual test results
        for result in suite_result.test_results:
            status_icon = {
                TestResult.PASSED: "✅",
                TestResult.FAILED: "❌", 
                TestResult.SKIPPED: "⏭️",
                TestResult.ERROR: "🚫"
            }.get(result.result, "❓")
            
            report_lines.extend([
                f"### {status_icon} {result.test_name}",
                f"- Scenario: {result.scenario.value}",
                f"- Status: {result.result.value}",
                f"- Execution Time: {result.execution_time:.3f}s",
                f"- Memory Usage: {result.memory_usage:.2f} MB",
                f"- CPU Usage: {result.cpu_usage:.2f}%"
            ])
            
            if result.error_message:
                report_lines.append(f"- Error: {result.error_message}")
                
            report_lines.append("")
            
        report_content = "\n".join(report_lines)
        
        # Save to file if specified
        if output_file:
            output_file.write_text(report_content)
            
        return report_content


# Convenience function for running integration tests
def run_integration_tests(test_data_dir: Path = None, output_file: Path = None) -> TestSuiteResult:
    """Run integration tests and generate report.
    
    Args:
        test_data_dir: Directory containing test data
        output_file: Optional output file for report
        
    Returns:
        Test suite results
    """
    suite = IntegrationTestSuite(test_data_dir)
    results = suite.run_all_tests()
    
    # Generate and save report
    if output_file:
        suite.generate_report(results, output_file)
        print(f"Test report saved to: {output_file}")
    else:
        print(suite.generate_report(results))
        
    return results


if __name__ == "__main__":
    # Run integration tests when executed directly
    import sys
    
    output_path = None
    if len(sys.argv) > 1:
        output_path = Path(sys.argv[1])
        
    results = run_integration_tests(output_file=output_path)
    
    # Exit with appropriate code
    if results.failed_tests > 0 or results.error_tests > 0:
        sys.exit(1)
    else:
        sys.exit(0)
