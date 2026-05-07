"""Comprehensive integration test runner for the audio system.

This script orchestrates all integration tests with detailed reporting,
performance analysis, and system monitoring capabilities.
"""

import unittest
import sys
import time
import psutil
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any
import argparse

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import test modules
from tests.test_audio_integration import (
    TestAudioSystemIntegration,
    TestAudioPerformanceBenchmarks, 
    TestAudioStressScenarios,
    PerformanceMonitor
)

logger = logging.getLogger(__name__)


class IntegrationTestRunner:
    """Comprehensive integration test runner with reporting."""
    
    def __init__(self, output_dir: Path = None):
        """Initialize test runner.
        
        Args:
            output_dir: Directory for test reports and logs
        """
        self.output_dir = output_dir or Path("test_reports")
        self.output_dir.mkdir(exist_ok=True)
        
        self.start_time = None
        self.end_time = None
        self.system_info = {}
        self.test_results = {}
        self.performance_data = {}
        
        # Configure logging
        self._setup_logging()
        
    def _setup_logging(self):
        """Set up comprehensive logging."""
        log_file = self.output_dir / f"integration_tests_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        logger.info(f"Integration test logging initialized: {log_file}")
    
    def collect_system_info(self):
        """Collect system information for test context."""
        try:
            self.system_info = {
                'platform': sys.platform,
                'python_version': sys.version,
                'cpu_count': psutil.cpu_count(),
                'cpu_freq': psutil.cpu_freq()._asdict() if psutil.cpu_freq() else None,
                'memory_total_gb': psutil.virtual_memory().total / (1024**3),
                'memory_available_gb': psutil.virtual_memory().available / (1024**3),
                'disk_usage': {
                    'total_gb': psutil.disk_usage('/').total / (1024**3),
                    'free_gb': psutil.disk_usage('/').free / (1024**3)
                },
                'timestamp': datetime.now().isoformat()
            }
            
            logger.info(f"System info collected: {self.system_info}")
            
        except Exception as e:
            logger.error(f"Error collecting system info: {e}")
            self.system_info = {'error': str(e)}
    
    def run_test_suite(self, test_categories: List[str] = None) -> Dict[str, Any]:
        """Run comprehensive integration test suite.
        
        Args:
            test_categories: List of test categories to run
            
        Returns:
            Test results summary
        """
        logger.info("Starting comprehensive audio system integration tests")
        
        self.start_time = time.time()
        self.collect_system_info()
        
        # Define test categories
        all_categories = {
            'integration': TestAudioSystemIntegration,
            'performance': TestAudioPerformanceBenchmarks,
            'stress': TestAudioStressScenarios
        }
        
        # Filter test categories if specified
        if test_categories:
            categories_to_run = {k: v for k, v in all_categories.items() if k in test_categories}
        else:
            categories_to_run = all_categories
        
        # Run tests for each category
        overall_results = {
            'categories': {},
            'summary': {
                'total_tests': 0,
                'total_failures': 0,
                'total_errors': 0,
                'success_rate': 0.0
            }
        }
        
        for category_name, test_class in categories_to_run.items():
            logger.info(f"\n{'='*60}")
            logger.info(f"Running {category_name.upper()} tests")
            logger.info(f"{'='*60}")
            
            category_results = self._run_test_category(category_name, test_class)
            overall_results['categories'][category_name] = category_results
            
            # Update overall summary
            overall_results['summary']['total_tests'] += category_results['tests_run']
            overall_results['summary']['total_failures'] += category_results['failures']
            overall_results['summary']['total_errors'] += category_results['errors']
        
        # Calculate overall success rate
        total_tests = overall_results['summary']['total_tests']
        if total_tests > 0:
            successful_tests = (total_tests - 
                              overall_results['summary']['total_failures'] - 
                              overall_results['summary']['total_errors'])
            overall_results['summary']['success_rate'] = (successful_tests / total_tests) * 100
        
        self.end_time = time.time()
        overall_results['execution_time'] = self.end_time - self.start_time
        overall_results['system_info'] = self.system_info
        
        # Generate reports
        self._generate_reports(overall_results)
        
        logger.info(f"\nIntegration tests completed in {overall_results['execution_time']:.2f} seconds")
        
        return overall_results
    
    def _run_test_category(self, category_name: str, test_class) -> Dict[str, Any]:
        """Run tests for a specific category.
        
        Args:
            category_name: Name of the test category
            test_class: Test class to run
            
        Returns:
            Category test results
        """
        # Create test suite
        suite = unittest.TestLoader().loadTestsFromTestCase(test_class)
        
        # Run tests with custom result collector
        result_collector = DetailedTestResult()
        runner = unittest.TextTestRunner(
            stream=sys.stdout,
            verbosity=2,
            resultclass=lambda stream, descriptions, verbosity: result_collector
        )
        
        category_start_time = time.time()
        result = runner.run(suite)
        category_end_time = time.time()
        
        # Collect category results
        category_results = {
            'tests_run': result.testsRun,
            'failures': len(result.failures),
            'errors': len(result.errors),
            'success_rate': ((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100) if result.testsRun > 0 else 0,
            'execution_time': category_end_time - category_start_time,
            'failure_details': [{'test': str(test), 'traceback': traceback} for test, traceback in result.failures],
            'error_details': [{'test': str(test), 'traceback': traceback} for test, traceback in result.errors],
            'performance_data': getattr(result_collector, 'performance_data', {})
        }
        
        logger.info(f"{category_name.upper()} Results: "
                   f"{result.testsRun} tests, "
                   f"{len(result.failures)} failures, "
                   f"{len(result.errors)} errors, "
                   f"{category_results['success_rate']:.1f}% success rate")
        
        return category_results
    
    def _generate_reports(self, results: Dict[str, Any]):
        """Generate comprehensive test reports.
        
        Args:
            results: Test results data
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Generate JSON report
        json_report_path = self.output_dir / f"integration_test_report_{timestamp}.json"
        with open(json_report_path, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        # Generate HTML report
        html_report_path = self.output_dir / f"integration_test_report_{timestamp}.html"
        self._generate_html_report(results, html_report_path)
        
        # Generate summary report
        summary_report_path = self.output_dir / f"integration_test_summary_{timestamp}.txt"
        self._generate_summary_report(results, summary_report_path)
        
        logger.info(f"Reports generated:")
        logger.info(f"  JSON: {json_report_path}")
        logger.info(f"  HTML: {html_report_path}")
        logger.info(f"  Summary: {summary_report_path}")
    
    def _generate_html_report(self, results: Dict[str, Any], output_path: Path):
        """Generate HTML test report.
        
        Args:
            results: Test results data
            output_path: Output file path
        """
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Audio System Integration Test Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background-color: #f0f0f0; padding: 20px; border-radius: 5px; }}
        .summary {{ background-color: #e8f5e8; padding: 15px; margin: 20px 0; border-radius: 5px; }}
        .category {{ margin: 20px 0; border: 1px solid #ddd; border-radius: 5px; }}
        .category-header {{ background-color: #f8f8f8; padding: 10px; font-weight: bold; }}
        .category-content {{ padding: 15px; }}
        .success {{ color: green; }}
        .failure {{ color: red; }}
        .error {{ color: orange; }}
        .performance {{ background-color: #f0f8ff; padding: 10px; margin: 10px 0; border-radius: 3px; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f2f2f2; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Audio System Integration Test Report</h1>
        <p><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p><strong>Execution Time:</strong> {results['execution_time']:.2f} seconds</p>
    </div>
    
    <div class="summary">
        <h2>Test Summary</h2>
        <table>
            <tr><th>Metric</th><th>Value</th></tr>
            <tr><td>Total Tests</td><td>{results['summary']['total_tests']}</td></tr>
            <tr><td>Failures</td><td class="failure">{results['summary']['total_failures']}</td></tr>
            <tr><td>Errors</td><td class="error">{results['summary']['total_errors']}</td></tr>
            <tr><td>Success Rate</td><td class="success">{results['summary']['success_rate']:.1f}%</td></tr>
        </table>
    </div>
    
    <div class="system-info">
        <h2>System Information</h2>
        <table>
            <tr><th>Property</th><th>Value</th></tr>
            <tr><td>Platform</td><td>{results['system_info'].get('platform', 'Unknown')}</td></tr>
            <tr><td>CPU Count</td><td>{results['system_info'].get('cpu_count', 'Unknown')}</td></tr>
            <tr><td>Memory Total</td><td>{results['system_info'].get('memory_total_gb', 0):.1f} GB</td></tr>
            <tr><td>Memory Available</td><td>{results['system_info'].get('memory_available_gb', 0):.1f} GB</td></tr>
        </table>
    </div>
"""
        
        # Add category details
        for category_name, category_data in results['categories'].items():
            html_content += f"""
    <div class="category">
        <div class="category-header">{category_name.upper()} Tests</div>
        <div class="category-content">
            <table>
                <tr><th>Metric</th><th>Value</th></tr>
                <tr><td>Tests Run</td><td>{category_data['tests_run']}</td></tr>
                <tr><td>Failures</td><td class="failure">{category_data['failures']}</td></tr>
                <tr><td>Errors</td><td class="error">{category_data['errors']}</td></tr>
                <tr><td>Success Rate</td><td class="success">{category_data['success_rate']:.1f}%</td></tr>
                <tr><td>Execution Time</td><td>{category_data['execution_time']:.2f}s</td></tr>
            </table>
"""
            
            # Add failure details if any
            if category_data['failures'] or category_data['errors']:
                html_content += "<h4>Issues:</h4><ul>"
                for failure in category_data['failure_details']:
                    html_content += f"<li class='failure'><strong>FAILURE:</strong> {failure['test']}</li>"
                for error in category_data['error_details']:
                    html_content += f"<li class='error'><strong>ERROR:</strong> {error['test']}</li>"
                html_content += "</ul>"
            
            html_content += "</div></div>"
        
        html_content += """
</body>
</html>
"""
        
        with open(output_path, 'w') as f:
            f.write(html_content)
    
    def _generate_summary_report(self, results: Dict[str, Any], output_path: Path):
        """Generate text summary report.
        
        Args:
            results: Test results data
            output_path: Output file path
        """
        summary_lines = [
            "AUDIO SYSTEM INTEGRATION TEST SUMMARY",
            "=" * 50,
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"Execution Time: {results['execution_time']:.2f} seconds",
            "",
            "OVERALL RESULTS:",
            f"  Total Tests: {results['summary']['total_tests']}",
            f"  Failures: {results['summary']['total_failures']}",
            f"  Errors: {results['summary']['total_errors']}",
            f"  Success Rate: {results['summary']['success_rate']:.1f}%",
            "",
            "SYSTEM INFORMATION:",
            f"  Platform: {results['system_info'].get('platform', 'Unknown')}",
            f"  CPU Count: {results['system_info'].get('cpu_count', 'Unknown')}",
            f"  Memory Total: {results['system_info'].get('memory_total_gb', 0):.1f} GB",
            f"  Memory Available: {results['system_info'].get('memory_available_gb', 0):.1f} GB",
            "",
            "CATEGORY BREAKDOWN:",
        ]
        
        for category_name, category_data in results['categories'].items():
            summary_lines.extend([
                f"  {category_name.upper()}:",
                f"    Tests: {category_data['tests_run']}",
                f"    Failures: {category_data['failures']}",
                f"    Errors: {category_data['errors']}",
                f"    Success Rate: {category_data['success_rate']:.1f}%",
                f"    Execution Time: {category_data['execution_time']:.2f}s",
                ""
            ])
        
        # Add recommendations
        summary_lines.extend([
            "RECOMMENDATIONS:",
            self._generate_recommendations(results),
            ""
        ])
        
        with open(output_path, 'w') as f:
            f.write('\n'.join(summary_lines))
    
    def _generate_recommendations(self, results: Dict[str, Any]) -> str:
        """Generate recommendations based on test results.
        
        Args:
            results: Test results data
            
        Returns:
            Recommendations text
        """
        recommendations = []
        
        # Check overall success rate
        success_rate = results['summary']['success_rate']
        if success_rate < 90:
            recommendations.append("- Overall success rate is below 90%. Review failed tests and address issues.")
        elif success_rate < 95:
            recommendations.append("- Success rate is good but could be improved. Review minor issues.")
        else:
            recommendations.append("- Excellent success rate! System is performing well.")
        
        # Check execution time
        execution_time = results['execution_time']
        if execution_time > 300:  # 5 minutes
            recommendations.append("- Test execution time is high. Consider optimizing test performance.")
        
        # Check memory usage
        memory_available = results['system_info'].get('memory_available_gb', 0)
        if memory_available < 2:
            recommendations.append("- Low available memory detected. Consider running tests on a system with more RAM.")
        
        # Check category-specific issues
        for category_name, category_data in results['categories'].items():
            if category_data['failures'] > 0 or category_data['errors'] > 0:
                recommendations.append(f"- {category_name.upper()} category has issues. Review specific test failures.")
        
        return '\n'.join(recommendations) if recommendations else "- All tests passed successfully. No specific recommendations."


class DetailedTestResult(unittest.TestResult):
    """Custom test result collector with performance tracking."""
    
    def __init__(self):
        super().__init__()
        self.performance_data = {}
        self.test_start_times = {}
    
    def startTest(self, test):
        super().startTest(test)
        self.test_start_times[test] = time.time()
    
    def stopTest(self, test):
        super().stopTest(test)
        if test in self.test_start_times:
            execution_time = time.time() - self.test_start_times[test]
            self.performance_data[str(test)] = {
                'execution_time': execution_time,
                'memory_usage': psutil.Process().memory_info().rss / 1024 / 1024  # MB
            }


def main():
    """Main entry point for integration test runner."""
    parser = argparse.ArgumentParser(description='Run audio system integration tests')
    parser.add_argument('--categories', nargs='+', 
                       choices=['integration', 'performance', 'stress'],
                       help='Test categories to run (default: all)')
    parser.add_argument('--output-dir', type=Path, default=Path('test_reports'),
                       help='Output directory for test reports')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Enable verbose output')
    
    args = parser.parse_args()
    
    # Set up logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Create test runner
    runner = IntegrationTestRunner(output_dir=args.output_dir)
    
    try:
        # Run tests
        results = runner.run_test_suite(test_categories=args.categories)
        
        # Print final summary
        print(f"\n{'='*80}")
        print(f"INTEGRATION TEST EXECUTION COMPLETED")
        print(f"{'='*80}")
        print(f"Total Tests: {results['summary']['total_tests']}")
        print(f"Failures: {results['summary']['total_failures']}")
        print(f"Errors: {results['summary']['total_errors']}")
        print(f"Success Rate: {results['summary']['success_rate']:.1f}%")
        print(f"Execution Time: {results['execution_time']:.2f} seconds")
        print(f"Reports saved to: {args.output_dir}")
        
        # Exit with appropriate code
        if results['summary']['total_failures'] > 0 or results['summary']['total_errors'] > 0:
            sys.exit(1)
        else:
            sys.exit(0)
            
    except Exception as e:
        logger.error(f"Integration test execution failed: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
