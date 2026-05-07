#!/usr/bin/env python3
"""Example script for running comprehensive integration tests.

This script demonstrates how to use the Integration Testing Suite to:
- Run end-to-end workflow tests
- Monitor performance and detect regressions
- Generate comprehensive test reports
- Validate cross-component integration
"""

import sys
import argparse
from pathlib import Path
import tempfile
import shutil

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from testing.integration_test_suite import (
    IntegrationTestSuite, TestScenario, run_integration_tests
)


def create_sample_test_data(data_dir: Path):
    """Create sample test data for demonstration.
    
    Args:
        data_dir: Directory to create test data in
    """
    print(f"Creating sample test data in {data_dir}")
    
    # Create various test documents
    documents = {
        'technical_doc.txt': """
        Artificial Intelligence and Machine Learning Overview
        
        This document provides a comprehensive overview of artificial intelligence
        and machine learning technologies. It covers fundamental concepts,
        algorithms, and practical applications.
        
        Key topics include:
        - Neural networks and deep learning
        - Natural language processing
        - Computer vision and image recognition
        - Reinforcement learning algorithms
        - Data preprocessing and feature engineering
        
        The document is designed for technical professionals and researchers
        working in the field of AI and ML.
        """,
        
        'business_report.txt': """
        Quarterly Business Performance Report
        
        Executive Summary:
        This report analyzes the company's performance for Q4 2023,
        highlighting key achievements and areas for improvement.
        
        Financial Highlights:
        - Revenue increased by 15% compared to previous quarter
        - Operating expenses reduced by 8%
        - Net profit margin improved to 12.5%
        
        Market Analysis:
        The technology sector showed strong growth, with particular
        strength in cloud computing and AI services.
        
        Recommendations:
        1. Increase investment in R&D
        2. Expand international markets
        3. Enhance customer support services
        """,
        
        'research_paper.txt': """
        Advanced Natural Language Processing Techniques
        
        Abstract:
        This paper presents novel approaches to natural language understanding
        using transformer-based architectures and attention mechanisms.
        
        Introduction:
        Natural language processing has evolved significantly with the
        introduction of large language models and transformer architectures.
        
        Methodology:
        We employed a multi-layered approach combining:
        - Pre-trained language models
        - Fine-tuning on domain-specific data
        - Advanced tokenization techniques
        - Attention visualization methods
        
        Results:
        Our approach achieved state-of-the-art performance on several
        benchmark datasets, with improvements of 5-15% over baseline models.
        
        Conclusion:
        The proposed techniques demonstrate significant potential for
        real-world NLP applications.
        """
    }
    
    # Write test documents
    for filename, content in documents.items():
        file_path = data_dir / filename
        file_path.write_text(content.strip())
        print(f"  Created: {filename}")
    
    print(f"Sample test data created successfully!")


def run_basic_integration_tests():
    """Run basic integration tests with default configuration."""
    print("=" * 60)
    print("RUNNING BASIC INTEGRATION TESTS")
    print("=" * 60)
    
    # Create temporary test data
    test_data_dir = Path(tempfile.mkdtemp())
    try:
        create_sample_test_data(test_data_dir)
        
        # Run integration tests
        results = run_integration_tests(test_data_dir)
        
        # Print summary
        print("\n" + "=" * 60)
        print("BASIC INTEGRATION TEST RESULTS")
        print("=" * 60)
        print(f"Total Tests: {results.total_tests}")
        print(f"Passed: {results.passed_tests}")
        print(f"Failed: {results.failed_tests}")
        print(f"Skipped: {results.skipped_tests}")
        print(f"Errors: {results.error_tests}")
        print(f"Success Rate: {(results.passed_tests / max(1, results.total_tests)) * 100:.1f}%")
        print(f"Total Execution Time: {results.total_execution_time:.2f}s")
        print(f"Performance Regression: {'Yes' if results.regression_detected else 'No'}")
        
        return results
        
    finally:
        shutil.rmtree(test_data_dir, ignore_errors=True)


def run_advanced_integration_tests():
    """Run advanced integration tests with custom configuration."""
    print("\n" + "=" * 60)
    print("RUNNING ADVANCED INTEGRATION TESTS")
    print("=" * 60)
    
    # Create temporary directories
    test_data_dir = Path(tempfile.mkdtemp())
    output_dir = Path(tempfile.mkdtemp())
    
    try:
        create_sample_test_data(test_data_dir)
        
        # Initialize test suite with custom configuration
        suite = IntegrationTestSuite(test_data_dir)
        
        # Customize performance baselines
        suite.performance_baselines.update({
            'document_processing_time': 3.0,  # More strict
            'search_response_time': 0.5,      # More strict
            'memory_usage_limit': 300.0,      # More strict
        })
        
        print("Custom performance baselines:")
        for metric, limit in suite.performance_baselines.items():
            print(f"  {metric}: {limit}")
        
        # Run all tests
        results = suite.run_all_tests()
        
        # Generate detailed report
        report_file = output_dir / "detailed_integration_report.md"
        report_content = suite.generate_report(results, report_file)
        
        print(f"\nDetailed report saved to: {report_file}")
        
        # Print summary
        print("\n" + "=" * 60)
        print("ADVANCED INTEGRATION TEST RESULTS")
        print("=" * 60)
        print(f"Total Tests: {results.total_tests}")
        print(f"Passed: {results.passed_tests}")
        print(f"Failed: {results.failed_tests}")
        print(f"Skipped: {results.skipped_tests}")
        print(f"Errors: {results.error_tests}")
        print(f"Success Rate: {(results.passed_tests / max(1, results.total_tests)) * 100:.1f}%")
        print(f"Average Memory Usage: {results.average_memory_usage:.2f} MB")
        print(f"Average CPU Usage: {results.average_cpu_usage:.2f}%")
        
        # Show individual test results
        print("\nIndividual Test Results:")
        for result in results.test_results:
            status_icon = {
                'passed': '✅',
                'failed': '❌',
                'skipped': '⏭️',
                'error': '🚫'
            }.get(result.result.value, '❓')
            
            print(f"  {status_icon} {result.test_name}")
            print(f"     Scenario: {result.scenario.value}")
            print(f"     Time: {result.execution_time:.3f}s")
            print(f"     Memory: {result.memory_usage:.1f} MB")
            if result.error_message:
                print(f"     Error: {result.error_message}")
            print()
        
        return results
        
    finally:
        shutil.rmtree(test_data_dir, ignore_errors=True)
        print(f"Detailed report available at: {report_file}")


def run_performance_regression_tests():
    """Run performance regression tests."""
    print("\n" + "=" * 60)
    print("RUNNING PERFORMANCE REGRESSION TESTS")
    print("=" * 60)
    
    test_data_dir = Path(tempfile.mkdtemp())
    
    try:
        create_sample_test_data(test_data_dir)
        
        # Initialize test suite
        suite = IntegrationTestSuite(test_data_dir)
        
        # Set very strict performance baselines to trigger regressions
        suite.performance_baselines.update({
            'document_processing_time': 0.1,  # Very strict
            'search_response_time': 0.01,     # Very strict
            'memory_usage_limit': 10.0,       # Very strict
        })
        
        print("Strict performance baselines (to demonstrate regression detection):")
        for metric, limit in suite.performance_baselines.items():
            print(f"  {metric}: {limit}")
        
        # Run tests
        results = suite.run_all_tests()
        
        print(f"\nPerformance Regression Detected: {'Yes' if results.regression_detected else 'No'}")
        
        if results.regression_detected:
            print("\nPerformance regressions found in:")
            for result in results.test_results:
                if (result.execution_time > suite.performance_baselines.get('document_processing_time', float('inf')) or
                    result.memory_usage > suite.performance_baselines.get('memory_usage_limit', float('inf'))):
                    print(f"  - {result.test_name}: {result.execution_time:.3f}s, {result.memory_usage:.1f} MB")
        
        return results
        
    finally:
        shutil.rmtree(test_data_dir, ignore_errors=True)


def run_stress_tests():
    """Run stress tests to validate system under load."""
    print("\n" + "=" * 60)
    print("RUNNING STRESS TESTS")
    print("=" * 60)
    
    test_data_dir = Path(tempfile.mkdtemp())
    
    try:
        # Create larger test dataset for stress testing
        print("Creating large test dataset...")
        
        # Create multiple large documents
        for i in range(10):
            large_content = f"Large test document {i}. " * 1000  # ~25KB each
            large_file = test_data_dir / f"large_doc_{i}.txt"
            large_file.write_text(large_content)
        
        print(f"Created 10 large test documents (~250KB total)")
        
        # Initialize test suite
        suite = IntegrationTestSuite(test_data_dir)
        
        # Run stress-specific tests
        print("Running stress tests...")
        
        try:
            suite.setup_test_environment()
            
            # Run large document processing test
            suite.run_test(
                suite.test_large_document_processing,
                "Large Document Stress Test",
                TestScenario.STRESS_TEST
            )
            
            # Run concurrent processing test
            suite.run_test(
                suite.test_concurrent_processing,
                "Concurrent Processing Stress Test",
                TestScenario.STRESS_TEST
            )
            
            # Run memory usage test
            suite.run_test(
                suite.test_memory_usage_limits,
                "Memory Usage Stress Test",
                TestScenario.STRESS_TEST
            )
            
            # Compile results
            results = suite._compile_results()
            
            print(f"\nStress Test Results:")
            print(f"Total Tests: {results.total_tests}")
            print(f"Passed: {results.passed_tests}")
            print(f"Failed: {results.failed_tests}")
            print(f"Average Memory Usage: {results.average_memory_usage:.2f} MB")
            print(f"Total Execution Time: {results.total_execution_time:.2f}s")
            
            return results
            
        finally:
            suite.cleanup_test_environment()
        
    finally:
        shutil.rmtree(test_data_dir, ignore_errors=True)


def main():
    """Main function for running integration tests."""
    parser = argparse.ArgumentParser(
        description="Run comprehensive integration tests for the Offline AI Tool"
    )
    parser.add_argument(
        '--test-type',
        choices=['basic', 'advanced', 'regression', 'stress', 'all'],
        default='basic',
        help='Type of integration tests to run'
    )
    parser.add_argument(
        '--output-dir',
        type=Path,
        help='Directory to save test reports'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose output'
    )
    
    args = parser.parse_args()
    
    print("🧪 Offline AI Tool - Integration Testing Suite")
    print("=" * 60)
    print(f"Test Type: {args.test_type}")
    print(f"Verbose: {args.verbose}")
    if args.output_dir:
        print(f"Output Directory: {args.output_dir}")
    print()
    
    try:
        if args.test_type == 'basic':
            results = run_basic_integration_tests()
            
        elif args.test_type == 'advanced':
            results = run_advanced_integration_tests()
            
        elif args.test_type == 'regression':
            results = run_performance_regression_tests()
            
        elif args.test_type == 'stress':
            results = run_stress_tests()
            
        elif args.test_type == 'all':
            print("Running all test types...")
            basic_results = run_basic_integration_tests()
            advanced_results = run_advanced_integration_tests()
            regression_results = run_performance_regression_tests()
            stress_results = run_stress_tests()
            
            # Combine results
            total_tests = (basic_results.total_tests + advanced_results.total_tests + 
                          regression_results.total_tests + stress_results.total_tests)
            total_passed = (basic_results.passed_tests + advanced_results.passed_tests + 
                           regression_results.passed_tests + stress_results.passed_tests)
            
            print("\n" + "=" * 60)
            print("COMBINED RESULTS - ALL TESTS")
            print("=" * 60)
            print(f"Total Tests Run: {total_tests}")
            print(f"Total Passed: {total_passed}")
            print(f"Overall Success Rate: {(total_passed / max(1, total_tests)) * 100:.1f}%")
            
            results = basic_results  # Return basic results for exit code
        
        # Determine exit code
        if results.failed_tests > 0 or results.error_tests > 0:
            print(f"\n❌ Integration tests completed with {results.failed_tests} failures and {results.error_tests} errors")
            return 1
        else:
            print(f"\n✅ All integration tests passed successfully!")
            return 0
            
    except KeyboardInterrupt:
        print("\n⚠️  Integration tests interrupted by user")
        return 130
        
    except Exception as e:
        print(f"\n💥 Error running integration tests: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
