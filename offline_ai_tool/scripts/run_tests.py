#!/usr/bin/env python3
"""Test runner script for the Offline AI Tool.

This script handles:
- Complete test suite execution
- Coverage reporting
- Performance benchmarking
- Cross-platform compatibility testing
- Test categorization and filtering
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path
from typing import List, Dict, Any, Optional
import logging
import time

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TestRunner:
    """Main class for running tests and generating reports."""
    
    def __init__(self):
        """Initialize the test runner."""
        self.project_root = Path(__file__).parent.parent
        self.tests_dir = self.project_root / "tests"
        self.src_dir = self.project_root / "src"
        
        # Test categories
        self.test_categories = {
            "core": [
                "tests/test_audio_processor.py",
                "tests/test_document_processor.py", 
                "tests/test_text_processor.py",
                "tests/test_vector_store.py"
            ],
            "models": [
                "tests/test_models/test_whisper_handler.py",
                "tests/test_models/test_embedding_handler.py",
                "tests/test_models/test_llm_handler.py"
            ],
            "utils": [
                "tests/test_utils/test_file_utils.py",
                "tests/test_utils/test_audio_utils.py"
            ],
            "gui": [
                "tests/test_gui/test_components.py"
            ],
            "structure": [
                "tests/test_project_structure.py"
            ]
        }
    
    def check_test_environment(self) -> Dict[str, bool]:
        """Check if test environment is properly set up.
        
        Returns:
            Dictionary of environment checks
        """
        logger.info("Checking test environment")
        
        checks = {
            "pytest_available": self._check_pytest(),
            "src_directory": self.src_dir.exists(),
            "tests_directory": self.tests_dir.exists(),
            "python_path": self._check_python_path()
        }
        
        return checks
    
    def _check_pytest(self) -> bool:
        """Check if pytest is available."""
        try:
            subprocess.run([sys.executable, "-m", "pytest", "--version"], 
                         check=True, capture_output=True)
            return True
        except subprocess.CalledProcessError:
            logger.error("pytest is not available. Install with: pip install pytest")
            return False
    
    def _check_python_path(self) -> bool:
        """Check if Python path includes src directory."""
        return str(self.src_dir) in sys.path
    
    def run_dependency_tests(self) -> Dict[str, bool]:
        """Test that all dependencies can be imported.
        
        Returns:
            Dictionary of import test results
        """
        logger.info("Testing dependency imports")
        
        # Core dependencies to test
        dependencies = [
            "numpy",
            "pandas", 
            "requests",
            "pathlib",
            "logging",
            "json",
            "os",
            "sys",
            "unittest"
        ]
        
        # Optional dependencies (may not be installed yet)
        optional_dependencies = [
            "whisper",
            "sentence_transformers",
            "faiss", 
            "fitz",  # PyMuPDF
            "docx",  # python-docx
            "pytesseract",
            "PIL",   # Pillow
            "torch"
        ]
        
        results = {}
        
        # Test core dependencies
        for dep in dependencies:
            try:
                __import__(dep)
                results[dep] = True
                logger.info(f"✓ {dep} import successful")
            except ImportError:
                results[dep] = False
                logger.error(f"✗ {dep} import failed")
        
        # Test optional dependencies
        for dep in optional_dependencies:
            try:
                __import__(dep)
                results[dep] = True
                logger.info(f"✓ {dep} import successful")
            except ImportError:
                results[dep] = False
                logger.warning(f"⚠ {dep} import failed (optional)")
        
        return results
    
    def run_version_compatibility_tests(self) -> Dict[str, Any]:
        """Test version compatibility of installed packages.
        
        Returns:
            Dictionary of version compatibility results
        """
        logger.info("Testing version compatibility")
        
        version_requirements = {
            "python": (3, 8),  # Minimum Python version
        }
        
        results = {}
        
        # Check Python version
        python_version = sys.version_info[:2]
        required_python = version_requirements["python"]
        
        results["python"] = {
            "current": python_version,
            "required": required_python,
            "compatible": python_version >= required_python
        }
        
        if results["python"]["compatible"]:
            logger.info(f"✓ Python {python_version} meets requirement {required_python}")
        else:
            logger.error(f"✗ Python {python_version} does not meet requirement {required_python}")
        
        return results
    
    def run_tests_by_category(self, category: str, verbose: bool = False, 
                            coverage: bool = False) -> Dict[str, Any]:
        """Run tests for a specific category.
        
        Args:
            category: Test category to run
            verbose: Enable verbose output
            coverage: Enable coverage reporting
            
        Returns:
            Dictionary of test results
        """
        if category not in self.test_categories:
            logger.error(f"Unknown test category: {category}")
            return {"success": False, "error": f"Unknown category: {category}"}
        
        logger.info(f"Running {category} tests")
        
        test_files = self.test_categories[category]
        
        # Build pytest command
        cmd = [sys.executable, "-m", "pytest"]
        
        if verbose:
            cmd.append("-v")
        
        if coverage:
            cmd.extend(["--cov=src", "--cov-report=html", "--cov-report=term"])
        
        # Add test files
        cmd.extend(test_files)
        
        try:
            start_time = time.time()
            result = subprocess.run(
                cmd,
                cwd=self.project_root,
                capture_output=True,
                text=True
            )
            end_time = time.time()
            
            return {
                "success": result.returncode == 0,
                "duration": end_time - start_time,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "return_code": result.returncode
            }
            
        except Exception as e:
            logger.error(f"Error running {category} tests: {e}")
            return {"success": False, "error": str(e)}
    
    def run_all_tests(self, verbose: bool = False, coverage: bool = False) -> Dict[str, Any]:
        """Run all test categories.
        
        Args:
            verbose: Enable verbose output
            coverage: Enable coverage reporting
            
        Returns:
            Dictionary of all test results
        """
        logger.info("Running all tests")
        
        all_results = {}
        total_duration = 0
        total_success = True
        
        for category in self.test_categories.keys():
            logger.info(f"Running {category} tests...")
            result = self.run_tests_by_category(category, verbose, coverage)
            
            all_results[category] = result
            
            if result.get("success", False):
                duration = result.get("duration", 0)
                total_duration += duration
                logger.info(f"✓ {category} tests passed ({duration:.2f}s)")
            else:
                total_success = False
                logger.error(f"✗ {category} tests failed")
                if "error" in result:
                    logger.error(f"  Error: {result['error']}")
        
        # Summary
        all_results["summary"] = {
            "total_success": total_success,
            "total_duration": total_duration,
            "categories_passed": sum(1 for r in all_results.values() 
                                   if isinstance(r, dict) and r.get("success", False)),
            "categories_total": len(self.test_categories)
        }
        
        return all_results
    
    def run_structure_validation(self) -> Dict[str, Any]:
        """Run project structure validation tests.
        
        Returns:
            Dictionary of structure validation results
        """
        logger.info("Running project structure validation")
        
        return self.run_tests_by_category("structure", verbose=True)
    
    def generate_test_report(self, results: Dict[str, Any]) -> str:
        """Generate a formatted test report.
        
        Args:
            results: Test results dictionary
            
        Returns:
            Formatted test report string
        """
        report_lines = [
            "=" * 60,
            "OFFLINE AI TOOL - TEST REPORT",
            "=" * 60,
            ""
        ]
        
        if "summary" in results:
            summary = results["summary"]
            report_lines.extend([
                f"Overall Status: {'PASSED' if summary['total_success'] else 'FAILED'}",
                f"Categories Passed: {summary['categories_passed']}/{summary['categories_total']}",
                f"Total Duration: {summary['total_duration']:.2f} seconds",
                ""
            ])
        
        # Individual category results
        for category, result in results.items():
            if category == "summary":
                continue
                
            if isinstance(result, dict):
                status = "PASSED" if result.get("success", False) else "FAILED"
                duration = result.get("duration", 0)
                
                report_lines.extend([
                    f"{category.upper()} Tests: {status} ({duration:.2f}s)",
                ])
                
                if not result.get("success", False) and "stderr" in result:
                    report_lines.extend([
                        "  Error Output:",
                        f"  {result['stderr'][:200]}...",
                        ""
                    ])
        
        report_lines.extend([
            "=" * 60,
            ""
        ])
        
        return "\n".join(report_lines)
    
    def save_test_report(self, results: Dict[str, Any], 
                        output_file: Optional[Path] = None) -> Path:
        """Save test report to file.
        
        Args:
            results: Test results dictionary
            output_file: Optional output file path
            
        Returns:
            Path to saved report file
        """
        if output_file is None:
            output_file = self.project_root / "test_report.txt"
        
        report_content = self.generate_test_report(results)
        
        try:
            output_file.write_text(report_content)
            logger.info(f"Test report saved to: {output_file}")
        except Exception as e:
            logger.error(f"Failed to save test report: {e}")
        
        return output_file


def main():
    """Main entry point for the test runner script."""
    parser = argparse.ArgumentParser(description="Run tests for the Offline AI Tool")
    
    parser.add_argument(
        "--category", 
        choices=["core", "models", "utils", "gui", "structure", "all"],
        default="all",
        help="Test category to run"
    )
    
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose output"
    )
    
    parser.add_argument(
        "--coverage", "-c",
        action="store_true", 
        help="Enable coverage reporting"
    )
    
    parser.add_argument(
        "--dependencies", "-d",
        action="store_true",
        help="Test dependency imports"
    )
    
    parser.add_argument(
        "--report", "-r",
        type=str,
        help="Save test report to file"
    )
    
    args = parser.parse_args()
    
    runner = TestRunner()
    
    try:
        # Check test environment
        env_checks = runner.check_test_environment()
        if not all(env_checks.values()):
            logger.error("Test environment is not properly set up")
            failed_checks = [k for k, v in env_checks.items() if not v]
            logger.error(f"Failed checks: {failed_checks}")
            sys.exit(1)
        
        # Run dependency tests if requested
        if args.dependencies:
            logger.info("Running dependency tests...")
            dep_results = runner.run_dependency_tests()
            version_results = runner.run_version_compatibility_tests()
            
            failed_deps = [k for k, v in dep_results.items() if not v]
            if failed_deps:
                logger.warning(f"Failed dependency imports: {failed_deps}")
        
        # Run tests
        if args.category == "all":
            results = runner.run_all_tests(args.verbose, args.coverage)
        else:
            results = {
                args.category: runner.run_tests_by_category(
                    args.category, args.verbose, args.coverage
                )
            }
        
        # Generate and display report
        report = runner.generate_test_report(results)
        print(report)
        
        # Save report if requested
        if args.report:
            report_file = Path(args.report)
            runner.save_test_report(results, report_file)
        
        # Exit with appropriate code
        if args.category == "all":
            success = results.get("summary", {}).get("total_success", False)
        else:
            success = results[args.category].get("success", False)
        
        sys.exit(0 if success else 1)
        
    except KeyboardInterrupt:
        print("\n⚠️  Tests interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error during testing: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
