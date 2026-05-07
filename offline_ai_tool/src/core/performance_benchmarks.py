"""Performance Benchmarking System.

This module provides comprehensive performance benchmarking capabilities including:
- Processing speed benchmarks
- Model loading time measurements
- Cache effectiveness analysis
- Resource utilization monitoring
- Comparative performance analysis
"""

import time
import threading
import psutil
import gc
from typing import Dict, List, Any, Optional, Callable, Tuple
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
import statistics
import json
from pathlib import Path
import functools
import sys
import os


class BenchmarkType(Enum):
    """Types of benchmarks."""
    PROCESSING_SPEED = "processing_speed"
    MEMORY_USAGE = "memory_usage"
    MODEL_LOADING = "model_loading"
    CACHE_PERFORMANCE = "cache_performance"
    BATCH_PROCESSING = "batch_processing"
    CONCURRENT_PROCESSING = "concurrent_processing"
    DISK_IO = "disk_io"
    NETWORK_IO = "network_io"


class BenchmarkStatus(Enum):
    """Benchmark execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class BenchmarkResult:
    """Individual benchmark result."""
    benchmark_name: str
    benchmark_type: BenchmarkType
    status: BenchmarkStatus = BenchmarkStatus.PENDING
    start_time: float = 0.0
    end_time: float = 0.0
    execution_time: float = 0.0
    memory_usage_mb: float = 0.0
    cpu_usage_percent: float = 0.0
    metrics: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None


@dataclass
class BenchmarkSuite:
    """Collection of related benchmarks."""
    name: str
    description: str
    benchmarks: List[BenchmarkResult] = field(default_factory=list)
    total_execution_time: float = 0.0
    success_rate: float = 0.0
    created_at: float = field(default_factory=time.time)


class PerformanceBenchmarks:
    """Comprehensive performance benchmarking system."""
    
    def __init__(self):
        """Initialize benchmarking system."""
        self.benchmark_results: Dict[str, BenchmarkResult] = {}
        self.benchmark_suites: Dict[str, BenchmarkSuite] = {}
        self.running_benchmarks: Dict[str, threading.Thread] = {}
        
        # System baseline
        self.system_baseline = self._establish_baseline()
        
        # Statistics
        self.stats = {
            'total_benchmarks': 0,
            'successful_benchmarks': 0,
            'failed_benchmarks': 0,
            'total_execution_time': 0.0
        }
    
    def _establish_baseline(self) -> Dict[str, float]:
        """Establish system performance baseline."""
        baseline = {}
        
        # CPU baseline
        cpu_times = []
        for _ in range(5):
            start = time.time()
            # Simple CPU-bound operation
            sum(i * i for i in range(10000))
            cpu_times.append(time.time() - start)
        
        baseline['cpu_baseline'] = statistics.mean(cpu_times)
        
        # Memory baseline
        baseline['memory_baseline'] = psutil.Process().memory_info().rss / (1024**2)
        
        # Disk I/O baseline
        try:
            import tempfile
            with tempfile.NamedTemporaryFile(delete=True) as f:
                test_data = b'x' * 1024 * 1024  # 1MB
                start = time.time()
                f.write(test_data)
                f.flush()
                os.fsync(f.fileno())
                baseline['disk_write_baseline'] = time.time() - start
        except:
            baseline['disk_write_baseline'] = 0.1  # Default estimate
        
        return baseline
    
    # Core Benchmarking
    def run_benchmark(self, benchmark_name: str, benchmark_func: Callable,
                     benchmark_type: BenchmarkType = BenchmarkType.PROCESSING_SPEED,
                     *args, **kwargs) -> BenchmarkResult:
        """Run a single benchmark.
        
        Args:
            benchmark_name: Name of the benchmark
            benchmark_func: Function to benchmark
            benchmark_type: Type of benchmark
            *args, **kwargs: Arguments for benchmark function
            
        Returns:
            Benchmark result
        """
        result = BenchmarkResult(
            benchmark_name=benchmark_name,
            benchmark_type=benchmark_type
        )
        
        try:
            result.status = BenchmarkStatus.RUNNING
            result.start_time = time.time()
            
            # Record initial system state
            initial_memory = psutil.Process().memory_info().rss / (1024**2)
            initial_cpu = psutil.Process().cpu_percent()
            
            # Run benchmark
            benchmark_result = benchmark_func(*args, **kwargs)
            
            # Record final system state
            result.end_time = time.time()
            result.execution_time = result.end_time - result.start_time
            result.memory_usage_mb = psutil.Process().memory_info().rss / (1024**2) - initial_memory
            result.cpu_usage_percent = psutil.Process().cpu_percent() - initial_cpu
            
            # Store benchmark-specific metrics
            if isinstance(benchmark_result, dict):
                result.metrics = benchmark_result
            else:
                result.metrics = {'result': benchmark_result}
            
            result.status = BenchmarkStatus.COMPLETED
            
        except Exception as e:
            result.status = BenchmarkStatus.FAILED
            result.error_message = str(e)
            result.end_time = time.time()
            result.execution_time = result.end_time - result.start_time
        
        # Store result
        self.benchmark_results[benchmark_name] = result
        self._update_stats(result)
        
        return result
    
    def run_benchmark_suite(self, suite_name: str, benchmarks: List[Dict[str, Any]]) -> BenchmarkSuite:
        """Run a suite of benchmarks.
        
        Args:
            suite_name: Name of the benchmark suite
            benchmarks: List of benchmark configurations
            
        Returns:
            Benchmark suite results
        """
        suite = BenchmarkSuite(
            name=suite_name,
            description=f"Benchmark suite: {suite_name}"
        )
        
        suite_start = time.time()
        
        for benchmark_config in benchmarks:
            name = benchmark_config['name']
            func = benchmark_config['function']
            bench_type = benchmark_config.get('type', BenchmarkType.PROCESSING_SPEED)
            args = benchmark_config.get('args', [])
            kwargs = benchmark_config.get('kwargs', {})
            
            result = self.run_benchmark(name, func, bench_type, *args, **kwargs)
            suite.benchmarks.append(result)
        
        suite.total_execution_time = time.time() - suite_start
        
        # Calculate success rate
        successful = sum(1 for b in suite.benchmarks if b.status == BenchmarkStatus.COMPLETED)
        suite.success_rate = successful / len(suite.benchmarks) if suite.benchmarks else 0.0
        
        self.benchmark_suites[suite_name] = suite
        return suite
    
    # Specific Benchmark Types
    def benchmark_text_processing(self, text_processor, texts: List[str]) -> Dict[str, Any]:
        """Benchmark text processing performance.
        
        Args:
            text_processor: TextProcessor instance
            texts: List of texts to process
            
        Returns:
            Processing metrics
        """
        metrics = {
            'texts_processed': 0,
            'total_characters': 0,
            'processing_rate_chars_per_sec': 0.0,
            'average_processing_time': 0.0
        }
        
        processing_times = []
        total_chars = 0
        
        for text in texts:
            start_time = time.time()
            
            # Process text
            result = text_processor.analyze_text(text)
            
            processing_time = time.time() - start_time
            processing_times.append(processing_time)
            total_chars += len(text)
            metrics['texts_processed'] += 1
        
        if processing_times:
            metrics['total_characters'] = total_chars
            metrics['average_processing_time'] = statistics.mean(processing_times)
            total_time = sum(processing_times)
            metrics['processing_rate_chars_per_sec'] = total_chars / total_time if total_time > 0 else 0
        
        return metrics
    
    def benchmark_embedding_generation(self, embedding_handler, texts: List[str],
                                     batch_sizes: List[int] = None) -> Dict[str, Any]:
        """Benchmark embedding generation performance.
        
        Args:
            embedding_handler: EmbeddingHandler instance
            texts: List of texts to embed
            batch_sizes: List of batch sizes to test
            
        Returns:
            Embedding metrics
        """
        if batch_sizes is None:
            batch_sizes = [1, 8, 16, 32, 64]
        
        metrics = {
            'batch_performance': {},
            'optimal_batch_size': 1,
            'best_throughput': 0.0
        }
        
        for batch_size in batch_sizes:
            if batch_size > len(texts):
                continue
            
            start_time = time.time()
            
            # Process in batches
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                embedding_handler.encode_texts(batch, batch_size=batch_size)
            
            total_time = time.time() - start_time
            throughput = len(texts) / total_time if total_time > 0 else 0
            
            metrics['batch_performance'][batch_size] = {
                'total_time': total_time,
                'throughput_texts_per_sec': throughput,
                'avg_time_per_text': total_time / len(texts) if texts else 0
            }
            
            if throughput > metrics['best_throughput']:
                metrics['best_throughput'] = throughput
                metrics['optimal_batch_size'] = batch_size
        
        return metrics
    
    def benchmark_vector_search(self, vector_store, queries: List[str],
                               k_values: List[int] = None) -> Dict[str, Any]:
        """Benchmark vector search performance.
        
        Args:
            vector_store: VectorStore instance
            queries: List of search queries
            k_values: List of k values to test
            
        Returns:
            Search metrics
        """
        if k_values is None:
            k_values = [1, 5, 10, 20, 50]
        
        metrics = {
            'search_performance': {},
            'average_search_time': 0.0,
            'queries_per_second': 0.0
        }
        
        all_search_times = []
        
        for k in k_values:
            search_times = []
            
            for query in queries:
                start_time = time.time()
                results = vector_store.search_similar(query, k=k)
                search_time = time.time() - start_time
                search_times.append(search_time)
            
            if search_times:
                avg_time = statistics.mean(search_times)
                metrics['search_performance'][k] = {
                    'average_time': avg_time,
                    'min_time': min(search_times),
                    'max_time': max(search_times),
                    'queries_per_second': 1.0 / avg_time if avg_time > 0 else 0
                }
                all_search_times.extend(search_times)
        
        if all_search_times:
            metrics['average_search_time'] = statistics.mean(all_search_times)
            metrics['queries_per_second'] = 1.0 / metrics['average_search_time']
        
        return metrics
    
    def benchmark_model_loading(self, model_configs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Benchmark model loading performance.
        
        Args:
            model_configs: List of model configurations
            
        Returns:
            Loading metrics
        """
        metrics = {
            'model_loading_times': {},
            'average_loading_time': 0.0,
            'fastest_model': None,
            'slowest_model': None
        }
        
        loading_times = []
        
        for config in model_configs:
            model_name = config['name']
            loader_func = config['loader']
            
            # Clear memory before loading
            gc.collect()
            
            start_time = time.time()
            initial_memory = psutil.Process().memory_info().rss / (1024**2)
            
            try:
                model = loader_func()
                loading_time = time.time() - start_time
                final_memory = psutil.Process().memory_info().rss / (1024**2)
                
                metrics['model_loading_times'][model_name] = {
                    'loading_time': loading_time,
                    'memory_usage_mb': final_memory - initial_memory,
                    'status': 'success'
                }
                
                loading_times.append(loading_time)
                
                # Cleanup model if possible
                if hasattr(model, 'cleanup'):
                    model.cleanup()
                del model
                
            except Exception as e:
                metrics['model_loading_times'][model_name] = {
                    'loading_time': 0.0,
                    'memory_usage_mb': 0.0,
                    'status': 'failed',
                    'error': str(e)
                }
        
        if loading_times:
            metrics['average_loading_time'] = statistics.mean(loading_times)
            
            # Find fastest and slowest
            fastest_time = min(loading_times)
            slowest_time = max(loading_times)
            
            for model_name, data in metrics['model_loading_times'].items():
                if data.get('loading_time') == fastest_time:
                    metrics['fastest_model'] = model_name
                if data.get('loading_time') == slowest_time:
                    metrics['slowest_model'] = model_name
        
        return metrics
    
    def benchmark_cache_performance(self, cache_instance, operations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Benchmark cache performance.
        
        Args:
            cache_instance: Cache instance to benchmark
            operations: List of cache operations
            
        Returns:
            Cache metrics
        """
        metrics = {
            'total_operations': 0,
            'cache_hits': 0,
            'cache_misses': 0,
            'hit_rate': 0.0,
            'average_get_time': 0.0,
            'average_set_time': 0.0
        }
        
        get_times = []
        set_times = []
        
        for operation in operations:
            op_type = operation['type']  # 'get' or 'set'
            key = operation['key']
            
            if op_type == 'set':
                value = operation['value']
                start_time = time.time()
                cache_instance.cache_set(key, value)
                set_times.append(time.time() - start_time)
                
            elif op_type == 'get':
                start_time = time.time()
                result = cache_instance.cache_get(key)
                get_times.append(time.time() - start_time)
                
                if result is not None:
                    metrics['cache_hits'] += 1
                else:
                    metrics['cache_misses'] += 1
            
            metrics['total_operations'] += 1
        
        # Calculate metrics
        if metrics['total_operations'] > 0:
            metrics['hit_rate'] = metrics['cache_hits'] / (metrics['cache_hits'] + metrics['cache_misses'])
        
        if get_times:
            metrics['average_get_time'] = statistics.mean(get_times)
        
        if set_times:
            metrics['average_set_time'] = statistics.mean(set_times)
        
        return metrics
    
    # Analysis and Reporting
    def compare_benchmarks(self, benchmark_names: List[str]) -> Dict[str, Any]:
        """Compare multiple benchmark results.
        
        Args:
            benchmark_names: List of benchmark names to compare
            
        Returns:
            Comparison analysis
        """
        comparison = {
            'benchmarks': {},
            'fastest': None,
            'slowest': None,
            'most_memory_efficient': None,
            'least_memory_efficient': None
        }
        
        valid_benchmarks = []
        
        for name in benchmark_names:
            if name in self.benchmark_results:
                result = self.benchmark_results[name]
                if result.status == BenchmarkStatus.COMPLETED:
                    comparison['benchmarks'][name] = {
                        'execution_time': result.execution_time,
                        'memory_usage_mb': result.memory_usage_mb,
                        'cpu_usage_percent': result.cpu_usage_percent,
                        'relative_performance': 0.0  # Will be calculated
                    }
                    valid_benchmarks.append((name, result))
        
        if not valid_benchmarks:
            return comparison
        
        # Find fastest and slowest
        fastest = min(valid_benchmarks, key=lambda x: x[1].execution_time)
        slowest = max(valid_benchmarks, key=lambda x: x[1].execution_time)
        comparison['fastest'] = fastest[0]
        comparison['slowest'] = slowest[0]
        
        # Find most and least memory efficient
        most_efficient = min(valid_benchmarks, key=lambda x: x[1].memory_usage_mb)
        least_efficient = max(valid_benchmarks, key=lambda x: x[1].memory_usage_mb)
        comparison['most_memory_efficient'] = most_efficient[0]
        comparison['least_memory_efficient'] = least_efficient[0]
        
        # Calculate relative performance (baseline = fastest)
        baseline_time = fastest[1].execution_time
        for name in comparison['benchmarks']:
            if baseline_time > 0:
                comparison['benchmarks'][name]['relative_performance'] = (
                    comparison['benchmarks'][name]['execution_time'] / baseline_time
                )
        
        return comparison
    
    def generate_performance_report(self) -> Dict[str, Any]:
        """Generate comprehensive performance report.
        
        Returns:
            Performance report
        """
        report = {
            'system_info': {
                'cpu_count': psutil.cpu_count(),
                'memory_total_gb': psutil.virtual_memory().total / (1024**3),
                'python_version': sys.version,
                'platform': sys.platform
            },
            'system_baseline': self.system_baseline,
            'benchmark_summary': {
                'total_benchmarks': len(self.benchmark_results),
                'successful_benchmarks': sum(
                    1 for r in self.benchmark_results.values()
                    if r.status == BenchmarkStatus.COMPLETED
                ),
                'failed_benchmarks': sum(
                    1 for r in self.benchmark_results.values()
                    if r.status == BenchmarkStatus.FAILED
                ),
                'total_execution_time': sum(
                    r.execution_time for r in self.benchmark_results.values()
                )
            },
            'benchmark_results': {},
            'benchmark_suites': {},
            'recommendations': []
        }
        
        # Add individual benchmark results
        for name, result in self.benchmark_results.items():
            if result.status == BenchmarkStatus.COMPLETED:
                report['benchmark_results'][name] = {
                    'type': result.benchmark_type.value,
                    'execution_time': result.execution_time,
                    'memory_usage_mb': result.memory_usage_mb,
                    'cpu_usage_percent': result.cpu_usage_percent,
                    'metrics': result.metrics
                }
        
        # Add suite results
        for name, suite in self.benchmark_suites.items():
            report['benchmark_suites'][name] = {
                'total_execution_time': suite.total_execution_time,
                'success_rate': suite.success_rate,
                'benchmark_count': len(suite.benchmarks)
            }
        
        # Generate recommendations
        report['recommendations'] = self._generate_performance_recommendations(report)
        
        return report
    
    def _generate_performance_recommendations(self, report: Dict[str, Any]) -> List[str]:
        """Generate performance recommendations based on benchmark results."""
        recommendations = []
        
        # Check for slow benchmarks
        slow_benchmarks = [
            name for name, data in report['benchmark_results'].items()
            if data['execution_time'] > 5.0  # 5 seconds threshold
        ]
        
        if slow_benchmarks:
            recommendations.append(
                f"Slow performance detected in: {', '.join(slow_benchmarks)}. "
                "Consider optimization."
            )
        
        # Check for high memory usage
        high_memory_benchmarks = [
            name for name, data in report['benchmark_results'].items()
            if data['memory_usage_mb'] > 500  # 500MB threshold
        ]
        
        if high_memory_benchmarks:
            recommendations.append(
                f"High memory usage in: {', '.join(high_memory_benchmarks)}. "
                "Consider memory optimization."
            )
        
        # Check success rates
        failed_suites = [
            name for name, data in report['benchmark_suites'].items()
            if data['success_rate'] < 0.8  # 80% threshold
        ]
        
        if failed_suites:
            recommendations.append(
                f"Low success rate in suites: {', '.join(failed_suites)}. "
                "Check for errors and optimize reliability."
            )
        
        return recommendations
    
    def _update_stats(self, result: BenchmarkResult) -> None:
        """Update benchmark statistics."""
        self.stats['total_benchmarks'] += 1
        self.stats['total_execution_time'] += result.execution_time
        
        if result.status == BenchmarkStatus.COMPLETED:
            self.stats['successful_benchmarks'] += 1
        elif result.status == BenchmarkStatus.FAILED:
            self.stats['failed_benchmarks'] += 1
    
    def export_results(self, filepath: Path) -> None:
        """Export benchmark results to file.
        
        Args:
            filepath: Output file path
        """
        report = self.generate_performance_report()
        
        with open(filepath, 'w') as f:
            json.dump(report, f, indent=2, default=str)
    
    def cleanup(self) -> None:
        """Clean up benchmarking resources."""
        # Cancel running benchmarks
        for thread in self.running_benchmarks.values():
            if thread.is_alive():
                # Note: Cannot directly cancel threads, but they should be designed to check status
                pass
        
        # Clear data
        self.benchmark_results.clear()
        self.benchmark_suites.clear()
        self.running_benchmarks.clear()


# Benchmark decorators
def benchmark_function(benchmark_name: str = None, benchmark_type: BenchmarkType = BenchmarkType.PROCESSING_SPEED):
    """Decorator to automatically benchmark a function.
    
    Args:
        benchmark_name: Optional benchmark name
        benchmark_type: Type of benchmark
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            name = benchmark_name or f"{func.__module__}.{func.__name__}"
            
            # Get global benchmarks instance if available
            from .performance_optimizer import get_performance_optimizer
            optimizer = get_performance_optimizer()
            
            if optimizer and hasattr(optimizer, 'benchmarks'):
                return optimizer.benchmarks.run_benchmark(name, func, benchmark_type, *args, **kwargs)
            else:
                # Fallback to direct execution
                return func(*args, **kwargs)
        
        return wrapper
    return decorator


# Global benchmarks instance
_global_benchmarks: Optional[PerformanceBenchmarks] = None

def get_performance_benchmarks() -> Optional[PerformanceBenchmarks]:
    """Get global performance benchmarks instance."""
    return _global_benchmarks

def initialize_performance_benchmarks() -> PerformanceBenchmarks:
    """Initialize global performance benchmarks.
    
    Returns:
        Performance benchmarks instance
    """
    global _global_benchmarks
    _global_benchmarks = PerformanceBenchmarks()
    return _global_benchmarks
