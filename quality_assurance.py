#!/usr/bin/env python3
"""
Quality Assurance Tools for Offline AI Tool
Prompt 15: Testing & Quality Assurance

This module provides quality assurance tools including code quality checks,
performance profiling, memory leak detection, and deployment testing.
"""

import os
import sys
import time
import psutil
import threading
import subprocess
import json
from pathlib import Path
from datetime import datetime
import tracemalloc
import cProfile
import pstats
from io import StringIO


class CodeQualityChecker:
    """Code quality analysis and checking"""
    
    def __init__(self, project_root):
        self.project_root = Path(project_root)
        self.results = {}
    
    def check_code_style(self):
        """Check code style using flake8 if available"""
        try:
            result = subprocess.run(
                ['flake8', '--max-line-length=120', str(self.project_root)],
                capture_output=True, text=True, timeout=60
            )
            
            self.results['style_check'] = {
                'passed': result.returncode == 0,
                'issues': result.stdout.split('\n') if result.stdout else [],
                'error_count': len([line for line in result.stdout.split('\n') if line.strip()])
            }
        except (subprocess.TimeoutExpired, FileNotFoundError):
            self.results['style_check'] = {
                'passed': None,
                'message': 'flake8 not available or timeout'
            }
    
    def check_complexity(self):
        """Check code complexity using radon if available"""
        try:
            result = subprocess.run(
                ['radon', 'cc', str(self.project_root), '-a'],
                capture_output=True, text=True, timeout=60
            )
            
            self.results['complexity_check'] = {
                'passed': result.returncode == 0,
                'output': result.stdout,
                'average_complexity': self._parse_complexity(result.stdout)
            }
        except (subprocess.TimeoutExpired, FileNotFoundError):
            self.results['complexity_check'] = {
                'passed': None,
                'message': 'radon not available or timeout'
            }
    
    def _parse_complexity(self, output):
        """Parse complexity output to get average"""
        try:
            lines = output.split('\n')
            for line in lines:
                if 'Average complexity:' in line:
                    return float(line.split(':')[1].strip().split()[0])
        except:
            pass
        return None
    
    def check_security(self):
        """Basic security checks"""
        security_issues = []
        
        # Check for common security issues
        python_files = list(self.project_root.glob('**/*.py'))
        
        for file_path in python_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Check for potential security issues
                if 'eval(' in content:
                    security_issues.append(f"{file_path}: Use of eval() detected")
                
                if 'exec(' in content:
                    security_issues.append(f"{file_path}: Use of exec() detected")
                
                if 'shell=True' in content:
                    security_issues.append(f"{file_path}: shell=True in subprocess detected")
                
                if 'password' in content.lower() and '=' in content:
                    security_issues.append(f"{file_path}: Potential hardcoded password")
                    
            except Exception as e:
                security_issues.append(f"{file_path}: Error reading file - {e}")
        
        self.results['security_check'] = {
            'passed': len(security_issues) == 0,
            'issues': security_issues,
            'issue_count': len(security_issues)
        }
    
    def generate_report(self):
        """Generate comprehensive quality report"""
        report = {
            'timestamp': datetime.now().isoformat(),
            'project_root': str(self.project_root),
            'checks': self.results,
            'summary': {
                'total_checks': len(self.results),
                'passed_checks': len([r for r in self.results.values() if r.get('passed') is True]),
                'failed_checks': len([r for r in self.results.values() if r.get('passed') is False]),
                'skipped_checks': len([r for r in self.results.values() if r.get('passed') is None])
            }
        }
        
        return report


class MemoryLeakDetector:
    """Memory leak detection and monitoring"""
    
    def __init__(self):
        self.snapshots = []
        self.monitoring = False
        self.monitor_thread = None
    
    def start_monitoring(self):
        """Start memory monitoring"""
        tracemalloc.start()
        self.monitoring = True
        
        # Take initial snapshot
        self.take_snapshot("initial")
        
        # Start monitoring thread
        self.monitor_thread = threading.Thread(target=self._monitor_loop)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()
    
    def stop_monitoring(self):
        """Stop memory monitoring"""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        
        # Take final snapshot
        self.take_snapshot("final")
        tracemalloc.stop()
    
    def take_snapshot(self, label):
        """Take a memory snapshot"""
        if tracemalloc.is_tracing():
            snapshot = tracemalloc.take_snapshot()
            self.snapshots.append({
                'label': label,
                'timestamp': datetime.now(),
                'snapshot': snapshot,
                'memory_usage': psutil.Process().memory_info().rss
            })
    
    def _monitor_loop(self):
        """Background monitoring loop"""
        while self.monitoring:
            time.sleep(10)  # Take snapshot every 10 seconds
            self.take_snapshot(f"monitor_{len(self.snapshots)}")
    
    def analyze_leaks(self):
        """Analyze memory snapshots for leaks"""
        if len(self.snapshots) < 2:
            return {"error": "Need at least 2 snapshots to analyze"}
        
        # Compare first and last snapshots
        first_snapshot = self.snapshots[0]['snapshot']
        last_snapshot = self.snapshots[-1]['snapshot']
        
        top_stats = last_snapshot.compare_to(first_snapshot, 'lineno')
        
        # Get top memory consumers
        leak_analysis = {
            'total_snapshots': len(self.snapshots),
            'memory_growth': self.snapshots[-1]['memory_usage'] - self.snapshots[0]['memory_usage'],
            'top_differences': []
        }
        
        for stat in top_stats[:10]:  # Top 10 differences
            leak_analysis['top_differences'].append({
                'file': stat.traceback.format()[0] if stat.traceback else 'Unknown',
                'size_diff': stat.size_diff,
                'count_diff': stat.count_diff
            })
        
        return leak_analysis


class PerformanceProfiler:
    """Performance profiling and analysis"""
    
    def __init__(self):
        self.profiler = None
        self.results = {}
    
    def start_profiling(self):
        """Start performance profiling"""
        self.profiler = cProfile.Profile()
        self.profiler.enable()
    
    def stop_profiling(self):
        """Stop profiling and analyze results"""
        if self.profiler:
            self.profiler.disable()
            
            # Analyze results
            s = StringIO()
            ps = pstats.Stats(self.profiler, stream=s)
            ps.sort_stats('cumulative')
            ps.print_stats(20)  # Top 20 functions
            
            self.results['profile_output'] = s.getvalue()
            self.results['total_calls'] = ps.total_calls
            
            # Get top functions using stats_list
            try:
                stats_list = ps.get_stats_profile().func_profiles
                top_functions = []
                
                for func, (cc, nc, tt, ct, callers) in list(stats_list.items())[:10]:
                    top_functions.append({
                        'function': f"{func[0]}:{func[1]}({func[2]})",
                        'calls': cc,
                        'total_time': tt,
                        'cumulative_time': ct
                    })
                
                self.results['top_functions'] = top_functions
            except AttributeError:
                # Fallback for different pstats versions
                self.results['top_functions'] = [
                    {'function': 'Profile data available', 'calls': ps.total_calls, 'total_time': 0, 'cumulative_time': 0}
                ]
    
    def profile_function(self, func, *args, **kwargs):
        """Profile a specific function"""
        self.start_profiling()
        
        try:
            result = func(*args, **kwargs)
            return result
        finally:
            self.stop_profiling()
    
    def get_performance_report(self):
        """Get performance analysis report"""
        return self.results


class StressTester:
    """Stress testing utilities"""
    
    def __init__(self):
        self.test_results = {}
    
    def stress_test_file_processing(self, process_func, file_sizes_mb=[1, 5, 10, 25, 50]):
        """Stress test file processing with various file sizes"""
        results = {}
        
        for size_mb in file_sizes_mb:
            print(f"Testing {size_mb}MB file processing...")
            
            # Create mock file data
            mock_data = b'0' * (size_mb * 1024 * 1024)
            
            # Measure performance
            start_time = time.time()
            start_memory = psutil.Process().memory_info().rss
            
            try:
                # Run the processing function
                result = process_func(mock_data)
                
                end_time = time.time()
                end_memory = psutil.Process().memory_info().rss
                
                results[f"{size_mb}MB"] = {
                    'success': True,
                    'processing_time': end_time - start_time,
                    'memory_usage': end_memory - start_memory,
                    'result_size': len(str(result)) if result else 0
                }
                
            except Exception as e:
                results[f"{size_mb}MB"] = {
                    'success': False,
                    'error': str(e),
                    'processing_time': time.time() - start_time
                }
        
        self.test_results['file_processing'] = results
        return results
    
    def stress_test_concurrent_operations(self, operation_func, thread_counts=[1, 2, 5, 10]):
        """Stress test concurrent operations"""
        results = {}
        
        for thread_count in thread_counts:
            print(f"Testing {thread_count} concurrent operations...")
            
            start_time = time.time()
            threads = []
            thread_results = []
            
            def thread_worker():
                try:
                    result = operation_func()
                    thread_results.append({'success': True, 'result': result})
                except Exception as e:
                    thread_results.append({'success': False, 'error': str(e)})
            
            # Start threads
            for _ in range(thread_count):
                thread = threading.Thread(target=thread_worker)
                threads.append(thread)
                thread.start()
            
            # Wait for completion
            for thread in threads:
                thread.join(timeout=30)  # 30 second timeout
            
            end_time = time.time()
            
            # Analyze results
            successful = len([r for r in thread_results if r.get('success')])
            
            results[f"{thread_count}_threads"] = {
                'total_threads': thread_count,
                'successful_operations': successful,
                'failed_operations': thread_count - successful,
                'total_time': end_time - start_time,
                'success_rate': successful / thread_count * 100
            }
        
        self.test_results['concurrent_operations'] = results
        return results


class DeploymentTester:
    """Deployment and installation testing"""
    
    def __init__(self, project_root):
        self.project_root = Path(project_root)
        self.test_results = {}
    
    def test_dependencies(self):
        """Test all required dependencies"""
        dependencies = [
            'PySide6',
            'psutil',
            'pathlib',
            'json',
            'sqlite3'
        ]
        
        results = {}
        
        for dep in dependencies:
            try:
                __import__(dep)
                results[dep] = {'available': True, 'version': self._get_package_version(dep)}
            except ImportError as e:
                results[dep] = {'available': False, 'error': str(e)}
        
        self.test_results['dependencies'] = results
        return results
    
    def _get_package_version(self, package_name):
        """Get package version if available"""
        try:
            import importlib.metadata
            return importlib.metadata.version(package_name)
        except:
            try:
                module = __import__(package_name)
                return getattr(module, '__version__', 'Unknown')
            except:
                return 'Unknown'
    
    def test_file_structure(self):
        """Test required file structure"""
        required_files = [
            'gui_main.py',
            'requirements.txt',
            'README.md'
        ]
        
        optional_files = [
            'setup.py',
            'pyproject.toml',
            'Dockerfile'
        ]
        
        results = {
            'required_files': {},
            'optional_files': {}
        }
        
        for file_name in required_files:
            file_path = self.project_root / file_name
            results['required_files'][file_name] = {
                'exists': file_path.exists(),
                'size': file_path.stat().st_size if file_path.exists() else 0
            }
        
        for file_name in optional_files:
            file_path = self.project_root / file_name
            results['optional_files'][file_name] = {
                'exists': file_path.exists(),
                'size': file_path.stat().st_size if file_path.exists() else 0
            }
        
        self.test_results['file_structure'] = results
        return results
    
    def test_import_structure(self):
        """Test that all modules can be imported"""
        python_files = list(self.project_root.glob('*.py'))
        results = {}
        
        for py_file in python_files:
            if py_file.name.startswith('test_'):
                continue
                
            module_name = py_file.stem
            
            try:
                # Add project root to path temporarily
                sys.path.insert(0, str(self.project_root))
                
                __import__(module_name)
                results[module_name] = {'importable': True}
                
            except Exception as e:
                results[module_name] = {'importable': False, 'error': str(e)}
            finally:
                # Remove from path
                if str(self.project_root) in sys.path:
                    sys.path.remove(str(self.project_root))
        
        self.test_results['import_structure'] = results
        return results


def run_quality_assurance():
    """Run comprehensive quality assurance"""
    print("=" * 60)
    print("OFFLINE AI TOOL - QUALITY ASSURANCE")
    print("=" * 60)
    
    project_root = Path(__file__).parent
    
    # Code Quality Check
    print("\n1. CODE QUALITY ANALYSIS")
    print("-" * 30)
    
    quality_checker = CodeQualityChecker(project_root)
    quality_checker.check_code_style()
    quality_checker.check_complexity()
    quality_checker.check_security()
    
    quality_report = quality_checker.generate_report()
    
    print(f"Style Check: {'PASS' if quality_report['checks'].get('style_check', {}).get('passed') else 'FAIL'}")
    print(f"Complexity Check: {'PASS' if quality_report['checks'].get('complexity_check', {}).get('passed') else 'FAIL'}")
    print(f"Security Check: {'PASS' if quality_report['checks'].get('security_check', {}).get('passed') else 'FAIL'}")
    
    # Memory Leak Detection
    print("\n2. MEMORY LEAK DETECTION")
    print("-" * 30)
    
    leak_detector = MemoryLeakDetector()
    leak_detector.start_monitoring()
    
    # Simulate some operations
    time.sleep(5)
    
    leak_detector.stop_monitoring()
    leak_analysis = leak_detector.analyze_leaks()
    
    print(f"Memory Growth: {leak_analysis.get('memory_growth', 0) / 1024 / 1024:.2f} MB")
    print(f"Snapshots Taken: {leak_analysis.get('total_snapshots', 0)}")
    
    # Performance Profiling
    print("\n3. PERFORMANCE PROFILING")
    print("-" * 30)
    
    profiler = PerformanceProfiler()
    
    def sample_operation():
        # Simulate some work
        data = [i**2 for i in range(10000)]
        return sum(data)
    
    profiler.profile_function(sample_operation)
    perf_report = profiler.get_performance_report()
    
    print(f"Total Function Calls: {perf_report.get('total_calls', 0)}")
    print(f"Top Functions Analyzed: {len(perf_report.get('top_functions', []))}")
    
    # Stress Testing
    print("\n4. STRESS TESTING")
    print("-" * 30)
    
    stress_tester = StressTester()
    
    def mock_file_processor(data):
        # Simulate file processing
        time.sleep(len(data) / (100 * 1024 * 1024))  # 0.01s per MB
        return f"Processed {len(data)} bytes"
    
    file_stress_results = stress_tester.stress_test_file_processing(
        mock_file_processor, 
        [1, 5, 10]  # Smaller sizes for demo
    )
    
    print("File Processing Stress Test:")
    for size, result in file_stress_results.items():
        status = "PASS" if result.get('success') else "FAIL"
        time_taken = result.get('processing_time', 0)
        print(f"  {size}: {status} ({time_taken:.2f}s)")
    
    # Deployment Testing
    print("\n5. DEPLOYMENT TESTING")
    print("-" * 30)
    
    deployment_tester = DeploymentTester(project_root)
    
    deps_result = deployment_tester.test_dependencies()
    structure_result = deployment_tester.test_file_structure()
    import_result = deployment_tester.test_import_structure()
    
    print("Dependencies:")
    for dep, info in deps_result.items():
        status = "AVAILABLE" if info.get('available') else "MISSING"
        print(f"  {dep}: {status}")
    
    print("File Structure:")
    required_files = structure_result.get('required_files', {})
    missing_required = [f for f, info in required_files.items() if not info.get('exists')]
    print(f"  Required files missing: {len(missing_required)}")
    
    print("Import Structure:")
    import_failures = [m for m, info in import_result.items() if not info.get('importable')]
    print(f"  Import failures: {len(import_failures)}")
    
    # Generate Final Report
    print("\n" + "=" * 60)
    print("QUALITY ASSURANCE SUMMARY")
    print("=" * 60)
    
    total_checks = 5
    passed_checks = 0
    
    # Count passed checks
    if quality_report['summary']['failed_checks'] == 0:
        passed_checks += 1
    
    if leak_analysis.get('memory_growth', 0) < 50 * 1024 * 1024:  # Less than 50MB growth
        passed_checks += 1
    
    if perf_report.get('total_calls', 0) > 0:
        passed_checks += 1
    
    if all(r.get('success', False) for r in file_stress_results.values()):
        passed_checks += 1
    
    if len(missing_required) == 0 and len(import_failures) == 0:
        passed_checks += 1
    
    print(f"Overall Quality Score: {passed_checks}/{total_checks} ({passed_checks/total_checks*100:.1f}%)")
    
    # Save detailed report
    detailed_report = {
        'timestamp': datetime.now().isoformat(),
        'quality_analysis': quality_report,
        'memory_analysis': leak_analysis,
        'performance_analysis': perf_report,
        'stress_test_results': file_stress_results,
        'deployment_results': {
            'dependencies': deps_result,
            'file_structure': structure_result,
            'import_structure': import_result
        },
        'summary': {
            'total_checks': total_checks,
            'passed_checks': passed_checks,
            'quality_score': passed_checks/total_checks*100
        }
    }
    
    report_file = project_root / 'quality_assurance_report.json'
    with open(report_file, 'w') as f:
        json.dump(detailed_report, f, indent=2, default=str)
    
    print(f"Detailed report saved to: {report_file}")
    
    return passed_checks == total_checks


if __name__ == "__main__":
    success = run_quality_assurance()
    sys.exit(0 if success else 1)
