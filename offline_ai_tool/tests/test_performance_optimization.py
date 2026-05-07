"""Unit tests for Performance Optimization System.

This module contains comprehensive tests for the performance optimization features including:
- Performance optimizer functionality
- Memory profiler capabilities
- Performance benchmarking system
- Resource management and cleanup
- Optimization strategies and recommendations
"""

import unittest
from unittest.mock import Mock, patch, MagicMock, call
import threading
import time
import tempfile
import json
from pathlib import Path
import os
import sys
import gc

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from core.performance_optimizer import (
    PerformanceOptimizer, OptimizationConfig, OptimizationLevel,
    ResourceType, PerformanceMetrics, CacheEntry
)
from core.memory_profiler import (
    MemoryProfiler, MemorySnapshot, MemoryEvent, MemoryEventType,
    ObjectTracker
)
from core.performance_benchmarks import (
    PerformanceBenchmarks, BenchmarkResult, BenchmarkSuite,
    BenchmarkType, BenchmarkStatus
)


class TestOptimizationLevel(unittest.TestCase):
    """Test OptimizationLevel enum."""
    
    def test_optimization_level_values(self):
        """Test optimization level enum values."""
        self.assertEqual(OptimizationLevel.MINIMAL.value, "minimal")
        self.assertEqual(OptimizationLevel.BALANCED.value, "balanced")
        self.assertEqual(OptimizationLevel.AGGRESSIVE.value, "aggressive")
        self.assertEqual(OptimizationLevel.MAXIMUM.value, "maximum")


class TestPerformanceOptimizer(unittest.TestCase):
    """Test PerformanceOptimizer functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.config = OptimizationConfig(monitoring_interval=0.1)
        self.optimizer = PerformanceOptimizer(self.config)
    
    def tearDown(self):
        """Clean up test fixtures."""
        try:
            self.optimizer.cleanup()
        except Exception:
            pass
    
    def test_initialization(self):
        """Test optimizer initialization."""
        self.assertIsNotNone(self.optimizer.config)
        self.assertEqual(len(self.optimizer.metrics_history), 0)
        self.assertIsNotNone(self.optimizer.current_metrics)
        self.assertFalse(self.optimizer.monitoring_active)
        self.assertEqual(len(self.optimizer.memory_cache), 0)
        self.assertEqual(len(self.optimizer.loaded_models), 0)
    
    @patch('psutil.virtual_memory')
    @patch('psutil.Process')
    def test_monitoring(self, mock_process, mock_memory):
        """Test monitoring functionality."""
        # Mock system info
        mock_memory.return_value.total = 8 * 1024**3
        mock_memory.return_value.percent = 50.0
        mock_memory.return_value.available = 4 * 1024**3
        
        mock_process_instance = Mock()
        mock_process_instance.memory_info.return_value.rss = 512 * 1024**2
        mock_process_instance.cpu_percent.return_value = 25.0
        mock_process.return_value = mock_process_instance
        
        # Start monitoring
        self.optimizer.start_monitoring()
        self.assertTrue(self.optimizer.monitoring_active)
        
        # Wait briefly
        time.sleep(0.2)
        
        # Stop monitoring
        self.optimizer.stop_monitoring()
        self.assertFalse(self.optimizer.monitoring_active)
        
        # Check metrics collected
        self.assertGreater(len(self.optimizer.metrics_history), 0)
    
    def test_cache_operations(self):
        """Test cache operations."""
        # Test cache set
        self.optimizer.cache_set("key1", "value1", 100)
        self.assertEqual(self.optimizer.cache_stats['total_size_bytes'], 100)
        
        # Test cache get - hit
        value = self.optimizer.cache_get("key1")
        self.assertEqual(value, "value1")
        self.assertEqual(self.optimizer.cache_stats['hits'], 1)
        
        # Test cache get - miss
        value = self.optimizer.cache_get("nonexistent")
        self.assertIsNone(value)
        self.assertEqual(self.optimizer.cache_stats['misses'], 1)
    
    def test_memory_optimization(self):
        """Test memory optimization."""
        # Add cache entries
        self.optimizer.cache_set("test1", "data1", 1024)
        self.optimizer.cache_set("test2", "data2", 2048)
        
        # Run optimization
        results = self.optimizer.optimize_memory()
        
        self.assertIn('initial_memory_mb', results)
        self.assertIn('optimizations_applied', results)
        self.assertIn('memory_freed_mb', results)
        self.assertGreaterEqual(results['memory_freed_mb'], 0)
    
    def test_model_loading_optimization(self):
        """Test model loading optimization."""
        mock_model = Mock()
        
        def mock_loader():
            return mock_model
        
        # Load model
        model = self.optimizer.optimize_model_loading("test_model", mock_loader)
        
        self.assertEqual(model, mock_model)
        self.assertIn("test_model", self.optimizer.loaded_models)
        self.assertEqual(self.optimizer.model_usage_counts["test_model"], 1)


class TestMemoryProfiler(unittest.TestCase):
    """Test MemoryProfiler functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.profiler = MemoryProfiler(enable_tracemalloc=False)
    
    def tearDown(self):
        """Clean up test fixtures."""
        try:
            self.profiler.cleanup()
        except Exception:
            pass
    
    def test_initialization(self):
        """Test profiler initialization."""
        self.assertFalse(self.profiler.enable_tracemalloc)
        self.assertFalse(self.profiler.profiling_active)
        self.assertEqual(len(self.profiler.snapshots), 0)
        self.assertEqual(len(self.profiler.events), 0)
    
    def test_object_tracking(self):
        """Test object tracking."""
        test_obj = {"test": "data"}
        
        # Track object
        self.profiler.track_object(test_obj, "test_dict")
        
        # Check tracking
        self.assertEqual(len(self.profiler.tracked_objects), 1)
        obj_id = id(test_obj)
        self.assertIn(obj_id, self.profiler.tracked_objects)
        
        tracker = self.profiler.tracked_objects[obj_id]
        self.assertEqual(tracker.object_type, "test_dict")
    
    def test_memory_analysis(self):
        """Test memory analysis."""
        # Create test snapshots
        for i in range(3):
            snapshot = MemorySnapshot(
                timestamp=time.time() + i,
                process_memory_mb=100.0 + i * 10,
                memory_percent=50.0 + i * 2,
                object_counts={"dict": 100 + i * 10}
            )
            self.profiler.snapshots.append(snapshot)
        
        # Analyze
        analysis = self.profiler.analyze_memory_usage()
        
        self.assertIn('current_memory_mb', analysis)
        self.assertIn('peak_memory_mb', analysis)
        self.assertIn('memory_growth_mb', analysis)
        self.assertIn('recommendations', analysis)
        self.assertEqual(analysis['total_snapshots'], 3)


class TestPerformanceBenchmarks(unittest.TestCase):
    """Test PerformanceBenchmarks functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.benchmarks = PerformanceBenchmarks()
    
    def tearDown(self):
        """Clean up test fixtures."""
        try:
            self.benchmarks.cleanup()
        except Exception:
            pass
    
    def test_initialization(self):
        """Test benchmarks initialization."""
        self.assertEqual(len(self.benchmarks.benchmark_results), 0)
        self.assertEqual(len(self.benchmarks.benchmark_suites), 0)
        self.assertIn('cpu_baseline', self.benchmarks.system_baseline)
    
    def test_single_benchmark(self):
        """Test running a single benchmark."""
        def test_function(x, y):
            time.sleep(0.01)
            return x + y
        
        result = self.benchmarks.run_benchmark(
            "test_addition",
            test_function,
            BenchmarkType.PROCESSING_SPEED,
            5, 3
        )
        
        self.assertEqual(result.benchmark_name, "test_addition")
        self.assertEqual(result.status, BenchmarkStatus.COMPLETED)
        self.assertGreater(result.execution_time, 0)
        self.assertEqual(result.metrics['result'], 8)
    
    def test_benchmark_suite(self):
        """Test benchmark suite."""
        def fast_function():
            return "fast"
        
        def slow_function():
            time.sleep(0.02)
            return "slow"
        
        benchmarks = [
            {'name': 'fast_test', 'function': fast_function, 'type': BenchmarkType.PROCESSING_SPEED},
            {'name': 'slow_test', 'function': slow_function, 'type': BenchmarkType.PROCESSING_SPEED}
        ]
        
        suite = self.benchmarks.run_benchmark_suite("test_suite", benchmarks)
        
        self.assertEqual(suite.name, "test_suite")
        self.assertEqual(len(suite.benchmarks), 2)
        self.assertEqual(suite.success_rate, 1.0)
    
    def test_performance_report(self):
        """Test performance report generation."""
        def test_func():
            return "test"
        
        self.benchmarks.run_benchmark("test", test_func)
        report = self.benchmarks.generate_performance_report()
        
        self.assertIn('system_info', report)
        self.assertIn('benchmark_summary', report)
        self.assertIn('benchmark_results', report)
        self.assertIn('recommendations', report)


if __name__ == '__main__':
    unittest.main(verbosity=2)
