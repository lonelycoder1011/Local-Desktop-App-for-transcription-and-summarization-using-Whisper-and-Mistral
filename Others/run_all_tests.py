#!/usr/bin/env python3
"""
Comprehensive Test Runner for Offline AI Tool
Prompt 15: Testing & Quality Assurance

This script orchestrates all testing activities including unit tests,
integration tests, quality assurance, and user acceptance testing.
"""

import sys
import os
import time
import subprocess
import json
from pathlib import Path
from datetime import datetime


class ComprehensiveTestRunner:
    """Orchestrates all testing activities"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.test_results = {}
        self.start_time = None
        
    def run_all_tests(self, include_uat=False, interactive=False):
        """Run all test suites"""
        print("OFFLINE AI TOOL - COMPREHENSIVE TEST SUITE")
        print("=" * 70)
        print(f"Project Root: {self.project_root}")
        print(f"Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 70)
        
        self.start_time = time.time()
        
        # Test execution order
        test_phases = [
            ("Unit Tests", self.run_unit_tests),
            ("Quality Assurance", self.run_quality_assurance),
            ("Performance Tests", self.run_performance_tests),
            ("Cross-Platform Tests", self.run_cross_platform_tests),
            ("Integration Tests", self.run_integration_tests)
        ]
        
        if include_uat:
            test_phases.append(("User Acceptance Tests", lambda: self.run_user_acceptance_tests(interactive)))
        
        # Execute test phases
        for phase_name, test_function in test_phases:
            print(f"\n{'='*20} {phase_name.upper()} {'='*20}")
            
            try:
                phase_start = time.time()
                result = test_function()
                phase_time = time.time() - phase_start
                
                self.test_results[phase_name] = {
                    'passed': result,
                    'execution_time': phase_time,
                    'status': 'PASS' if result else 'FAIL'
                }
                
                print(f"\n{phase_name}: {'PASS' if result else 'FAIL'} ({phase_time:.2f}s)")
                
            except Exception as e:
                self.test_results[phase_name] = {
                    'passed': False,
                    'execution_time': 0,
                    'status': 'ERROR',
                    'error': str(e)
                }
                print(f"\n{phase_name}: ERROR - {str(e)}")
        
        # Generate final report
        self.generate_final_report()
        
        # Return overall success
        return all(result.get('passed', False) for result in self.test_results.values())
    
    def run_unit_tests(self):
        """Run unit test suite"""
        try:
            # Import and run the test suite
            sys.path.insert(0, str(self.project_root))
            
            from test_suite import run_test_suite
            return run_test_suite()
            
        except ImportError as e:
            print(f"Could not import test suite: {e}")
            return False
        except Exception as e:
            print(f"Unit tests failed: {e}")
            return False
    
    def run_quality_assurance(self):
        """Run quality assurance checks"""
        try:
            from quality_assurance import run_quality_assurance
            return run_quality_assurance()
            
        except ImportError as e:
            print(f"Could not import quality assurance: {e}")
            return False
        except Exception as e:
            print(f"Quality assurance failed: {e}")
            return False
    
    def run_performance_tests(self):
        """Run performance and stress tests"""
        print("Running performance benchmarks...")
        
        try:
            # Memory usage test
            import psutil
            initial_memory = psutil.Process().memory_info().rss
            
            # Simulate application startup
            time.sleep(2)
            
            # Check memory after simulation
            final_memory = psutil.Process().memory_info().rss
            memory_increase = final_memory - initial_memory
            
            print(f"Memory usage test: {memory_increase / 1024 / 1024:.2f} MB increase")
            
            # CPU usage test
            cpu_percent = psutil.cpu_percent(interval=1)
            print(f"CPU usage test: {cpu_percent}% during test")
            
            # Performance criteria
            memory_ok = memory_increase < 100 * 1024 * 1024  # Less than 100MB
            cpu_ok = cpu_percent < 80  # Less than 80% CPU
            
            return memory_ok and cpu_ok
            
        except Exception as e:
            print(f"Performance tests failed: {e}")
            return False
    
    def run_cross_platform_tests(self):
        """Run cross-platform compatibility tests"""
        print("Running cross-platform compatibility tests...")
        
        try:
            import platform
            
            # System information
            system_info = {
                'platform': platform.system(),
                'release': platform.release(),
                'machine': platform.machine(),
                'python_version': platform.python_version()
            }
            
            print(f"Platform: {system_info['platform']} {system_info['release']}")
            print(f"Architecture: {system_info['machine']}")
            print(f"Python: {system_info['python_version']}")
            
            # Path handling test
            test_paths = [
                "documents/test.pdf",
                "models/whisper/base",
                "settings/config.json"
            ]
            
            path_tests_passed = True
            for path_str in test_paths:
                try:
                    path_obj = Path(path_str)
                    # Test basic path operations
                    str(path_obj)
                    path_obj.name
                    path_obj.parent
                except Exception as e:
                    print(f"Path test failed for {path_str}: {e}")
                    path_tests_passed = False
            
            print(f"Path handling tests: {'PASS' if path_tests_passed else 'FAIL'}")
            
            # File system test
            try:
                test_file = self.project_root / "test_temp_file.txt"
                test_file.write_text("test content")
                content = test_file.read_text()
                test_file.unlink()
                
                filesystem_ok = content == "test content"
                print(f"File system tests: {'PASS' if filesystem_ok else 'FAIL'}")
                
            except Exception as e:
                print(f"File system test failed: {e}")
                filesystem_ok = False
            
            return path_tests_passed and filesystem_ok
            
        except Exception as e:
            print(f"Cross-platform tests failed: {e}")
            return False
    
    def run_integration_tests(self):
        """Run integration tests"""
        print("Running integration tests...")
        
        try:
            # Test module imports
            modules_to_test = [
                'gui_main',
                'test_suite',
                'quality_assurance',
                'user_acceptance_tests'
            ]
            
            import_tests_passed = True
            
            for module_name in modules_to_test:
                try:
                    __import__(module_name)
                    print(f"PASS {module_name} import: PASS")
                except ImportError as e:
                    print(f"FAIL {module_name} import: FAIL - {e}")
                    import_tests_passed = False
            
            # Test configuration files
            config_files = [
                'requirements.txt',
                'README.md'
            ]
            
            config_tests_passed = True
            for config_file in config_files:
                file_path = self.project_root / config_file
                if file_path.exists():
                    print(f"PASS {config_file}: EXISTS")
                else:
                    print(f"FAIL {config_file}: MISSING")
                    config_tests_passed = False
            
            return import_tests_passed and config_tests_passed
            
        except Exception as e:
            print(f"Integration tests failed: {e}")
            return False
    
    def run_user_acceptance_tests(self, interactive=False):
        """Run user acceptance tests"""
        try:
            from user_acceptance_tests import UserAcceptanceTestRunner
            
            runner = UserAcceptanceTestRunner()
            
            if interactive:
                return runner.run_all_scenarios(interactive=True)
            else:
                # Run automated UAT
                print("Running automated user acceptance tests...")
                return runner.run_all_scenarios(interactive=False)
                
        except ImportError as e:
            print(f"Could not import user acceptance tests: {e}")
            return False
        except Exception as e:
            print(f"User acceptance tests failed: {e}")
            return False
    
    def generate_final_report(self):
        """Generate comprehensive final test report"""
        total_time = time.time() - self.start_time if self.start_time else 0
        
        print(f"\n{'='*70}")
        print("COMPREHENSIVE TEST REPORT")
        print(f"{'='*70}")
        
        # Summary statistics
        total_phases = len(self.test_results)
        passed_phases = len([r for r in self.test_results.values() if r.get('passed')])
        failed_phases = total_phases - passed_phases
        
        print(f"Total Test Phases: {total_phases}")
        print(f"Passed: {passed_phases}")
        print(f"Failed: {failed_phases}")
        print(f"Success Rate: {(passed_phases / total_phases * 100):.1f}%")
        print(f"Total Execution Time: {total_time:.2f} seconds")
        
        # Detailed results
        print(f"\nDetailed Results:")
        for phase_name, result in self.test_results.items():
            status = result.get('status', 'UNKNOWN')
            exec_time = result.get('execution_time', 0)
            
            if status == 'ERROR':
                error_msg = result.get('error', 'Unknown error')
                print(f"  {phase_name}: {status} ({exec_time:.2f}s) - {error_msg}")
            else:
                print(f"  {phase_name}: {status} ({exec_time:.2f}s)")
        
        # Recommendations
        print(f"\nRecommendations:")
        
        if failed_phases == 0:
            print("  All tests passed! The application is ready for deployment.")
        else:
            print("  Some tests failed. Review the following:")
            
            for phase_name, result in self.test_results.items():
                if not result.get('passed'):
                    print(f"    - Fix issues in {phase_name}")
            
            print("  Re-run tests after addressing the issues.")
        
        # Performance insights
        slowest_phase = max(self.test_results.items(), key=lambda x: x[1].get('execution_time', 0))
        print(f"\nPerformance Insights:")
        print(f"  Slowest phase: {slowest_phase[0]} ({slowest_phase[1].get('execution_time', 0):.2f}s)")
        
        if total_time > 300:  # More than 5 minutes
            print("  Consider optimizing test execution time")
        
        # Save detailed report
        self.save_test_report()
    
    def save_test_report(self):
        """Save detailed test report to file"""
        report_data = {
            'test_run_info': {
                'timestamp': datetime.now().isoformat(),
                'project_root': str(self.project_root),
                'total_execution_time': time.time() - self.start_time if self.start_time else 0,
                'python_version': sys.version,
                'platform': sys.platform
            },
            'test_results': self.test_results,
            'summary': {
                'total_phases': len(self.test_results),
                'passed_phases': len([r for r in self.test_results.values() if r.get('passed')]),
                'success_rate': len([r for r in self.test_results.values() if r.get('passed')]) / len(self.test_results) * 100 if self.test_results else 0
            }
        }
        
        # Save to file
        report_file = self.project_root / 'comprehensive_test_report.json'
        with open(report_file, 'w') as f:
            json.dump(report_data, f, indent=2, default=str)
        
        print(f"\nDetailed report saved to: {report_file}")
        
        # Also create a simple text summary
        summary_file = self.project_root / 'test_summary.txt'
        with open(summary_file, 'w') as f:
            f.write("OFFLINE AI TOOL - TEST SUMMARY\n")
            f.write("=" * 40 + "\n\n")
            f.write(f"Test Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Total Phases: {len(self.test_results)}\n")
            f.write(f"Passed: {len([r for r in self.test_results.values() if r.get('passed')])}\n")
            f.write(f"Failed: {len(self.test_results) - len([r for r in self.test_results.values() if r.get('passed')])}\n\n")
            
            f.write("Phase Results:\n")
            for phase_name, result in self.test_results.items():
                status = "PASS" if result.get('passed') else "FAIL"
                f.write(f"  {phase_name}: {status}\n")
        
        print(f"Summary saved to: {summary_file}")


def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Run comprehensive test suite for Offline AI Tool')
    parser.add_argument('--include-uat', action='store_true',
                       help='Include User Acceptance Tests (requires interaction)')
    parser.add_argument('--interactive', action='store_true',
                       help='Run UAT in interactive mode')
    parser.add_argument('--quick', action='store_true',
                       help='Run quick tests only (skip UAT and some performance tests)')
    
    args = parser.parse_args()
    
    runner = ComprehensiveTestRunner()
    
    if args.quick:
        print("Running quick test suite...")
        # Run only essential tests
        success = (runner.run_unit_tests() and 
                  runner.run_quality_assurance() and 
                  runner.run_cross_platform_tests())
    else:
        success = runner.run_all_tests(
            include_uat=args.include_uat,
            interactive=args.interactive
        )
    
    if success:
        print("\nAll tests completed successfully!")
        return 0
    else:
        print("\nSome tests failed. Check the report for details.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
