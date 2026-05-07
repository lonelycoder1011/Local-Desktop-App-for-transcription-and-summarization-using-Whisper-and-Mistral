"""Performance Optimization System.

This module provides comprehensive performance optimization capabilities including:
- Memory usage optimization and monitoring
- Processing speed improvements and caching
- Model loading optimization with lazy loading
- Resource management and cleanup
- CPU and GPU utilization optimization
"""

import gc
import psutil
import threading
import time
import weakref
from typing import Dict, Any, Optional, List, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import json
import pickle
from collections import defaultdict, deque
from functools import wraps, lru_cache
import sys
import os


class OptimizationLevel(Enum):
    """Optimization levels for different performance modes."""
    MINIMAL = "minimal"
    BALANCED = "balanced"
    AGGRESSIVE = "aggressive"
    MAXIMUM = "maximum"


class ResourceType(Enum):
    """Types of resources being monitored."""
    MEMORY = "memory"
    CPU = "cpu"
    DISK = "disk"
    NETWORK = "network"
    MODEL = "model"
    CACHE = "cache"


@dataclass
class PerformanceMetrics:
    """Performance metrics container."""
    timestamp: float = field(default_factory=time.time)
    memory_usage_mb: float = 0.0
    memory_percent: float = 0.0
    cpu_percent: float = 0.0
    disk_io_read_mb: float = 0.0
    disk_io_write_mb: float = 0.0
    active_threads: int = 0
    cache_hit_rate: float = 0.0
    model_load_time: float = 0.0
    processing_speed: float = 0.0


@dataclass
class OptimizationConfig:
    """Configuration for performance optimization."""
    level: OptimizationLevel = OptimizationLevel.BALANCED
    max_memory_mb: int = 2048
    max_cache_size_mb: int = 512
    enable_lazy_loading: bool = True
    enable_memory_cleanup: bool = True
    enable_model_caching: bool = True
    enable_batch_processing: bool = True
    batch_size: int = 32
    thread_pool_size: int = 4
    gc_threshold: float = 0.8  # Trigger GC at 80% memory usage
    monitoring_interval: float = 1.0  # seconds


@dataclass
class CacheEntry:
    """Cache entry with metadata."""
    data: Any
    size_bytes: int
    access_count: int = 0
    last_access: float = field(default_factory=time.time)
    creation_time: float = field(default_factory=time.time)


class PerformanceOptimizer:
    """Main performance optimization system."""
    
    def __init__(self, config: OptimizationConfig = None):
        """Initialize performance optimizer.
        
        Args:
            config: Optimization configuration
        """
        self.config = config or OptimizationConfig()
        
        # Performance monitoring
        self.metrics_history: deque = deque(maxlen=1000)
        self.current_metrics = PerformanceMetrics()
        self.monitoring_active = False
        self.monitoring_thread: Optional[threading.Thread] = None
        
        # Resource management
        self.resource_locks: Dict[str, threading.RLock] = defaultdict(threading.RLock)
        self.active_resources: Dict[str, Any] = {}
        self.resource_cleanup_callbacks: Dict[str, Callable] = {}
        
        # Cache management
        self.memory_cache: Dict[str, CacheEntry] = {}
        self.cache_lock = threading.RLock()
        self.cache_stats = {
            'hits': 0,
            'misses': 0,
            'evictions': 0,
            'total_size_bytes': 0
        }
        
        # Model management
        self.loaded_models: Dict[str, Any] = {}
        self.model_load_times: Dict[str, float] = {}
        self.model_usage_counts: Dict[str, int] = defaultdict(int)
        
        # Batch processing
        self.batch_queues: Dict[str, deque] = defaultdict(deque)
        self.batch_processors: Dict[str, Callable] = {}
        
        # Performance statistics
        self.stats = {
            'total_optimizations': 0,
            'memory_cleanups': 0,
            'cache_operations': 0,
            'model_loads': 0,
            'batch_processes': 0
        }
        
        # Initialize monitoring
        self._initialize_monitoring()
    
    def _initialize_monitoring(self) -> None:
        """Initialize performance monitoring."""
        try:
            # Get initial system info
            self.system_info = {
                'total_memory_gb': psutil.virtual_memory().total / (1024**3),
                'cpu_count': psutil.cpu_count(),
                'disk_usage': psutil.disk_usage('/').total / (1024**3)
            }
            
            # Start monitoring if configured
            if self.config.monitoring_interval > 0:
                self.start_monitoring()
                
        except Exception as e:
            print(f"Warning: Could not initialize performance monitoring: {e}")
    
    def start_monitoring(self) -> None:
        """Start performance monitoring."""
        if not self.monitoring_active:
            self.monitoring_active = True
            self.monitoring_thread = threading.Thread(
                target=self._monitoring_loop, 
                daemon=True
            )
            self.monitoring_thread.start()
    
    def stop_monitoring(self) -> None:
        """Stop performance monitoring."""
        self.monitoring_active = False
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=1.0)
    
    def _monitoring_loop(self) -> None:
        """Main monitoring loop."""
        while self.monitoring_active:
            try:
                self._collect_metrics()
                self._check_optimization_triggers()
                time.sleep(self.config.monitoring_interval)
            except Exception as e:
                print(f"Monitoring error: {e}")
                time.sleep(1.0)
    
    def _collect_metrics(self) -> None:
        """Collect current performance metrics."""
        try:
            # Memory metrics
            memory = psutil.virtual_memory()
            process = psutil.Process()
            
            self.current_metrics = PerformanceMetrics(
                memory_usage_mb=process.memory_info().rss / (1024**2),
                memory_percent=memory.percent,
                cpu_percent=process.cpu_percent(),
                active_threads=threading.active_count(),
                cache_hit_rate=self._calculate_cache_hit_rate()
            )
            
            # Add to history
            self.metrics_history.append(self.current_metrics)
            
        except Exception as e:
            print(f"Metrics collection error: {e}")
    
    def _check_optimization_triggers(self) -> None:
        """Check if optimization should be triggered."""
        metrics = self.current_metrics
        
        # Memory pressure trigger
        if metrics.memory_percent > self.config.gc_threshold * 100:
            self.optimize_memory()
        
        # Cache size trigger
        if self.cache_stats['total_size_bytes'] > self.config.max_cache_size_mb * 1024**2:
            self.optimize_cache()
    
    def _calculate_cache_hit_rate(self) -> float:
        """Calculate cache hit rate."""
        total_requests = self.cache_stats['hits'] + self.cache_stats['misses']
        if total_requests == 0:
            return 0.0
        return self.cache_stats['hits'] / total_requests
    
    # Memory Optimization
    def optimize_memory(self, aggressive: bool = False) -> Dict[str, Any]:
        """Optimize memory usage.
        
        Args:
            aggressive: Whether to use aggressive optimization
            
        Returns:
            Optimization results
        """
        results = {
            'initial_memory_mb': self.current_metrics.memory_usage_mb,
            'optimizations_applied': [],
            'memory_freed_mb': 0.0
        }
        
        initial_memory = psutil.Process().memory_info().rss / (1024**2)
        
        # Clear unused cache entries
        if self.config.enable_memory_cleanup:
            freed_cache = self._cleanup_cache(aggressive)
            results['optimizations_applied'].append(f"Cache cleanup: {freed_cache:.1f}MB")
        
        # Unload unused models
        if aggressive:
            freed_models = self._unload_unused_models()
            results['optimizations_applied'].append(f"Model unload: {freed_models:.1f}MB")
        
        # Force garbage collection
        collected = gc.collect()
        results['optimizations_applied'].append(f"GC collected: {collected} objects")
        
        # Calculate memory freed
        final_memory = psutil.Process().memory_info().rss / (1024**2)
        results['memory_freed_mb'] = max(0, initial_memory - final_memory)
        results['final_memory_mb'] = final_memory
        
        self.stats['memory_cleanups'] += 1
        self.stats['total_optimizations'] += 1
        
        return results
    
    def _cleanup_cache(self, aggressive: bool = False) -> float:
        """Clean up memory cache.
        
        Args:
            aggressive: Whether to use aggressive cleanup
            
        Returns:
            Memory freed in MB
        """
        with self.cache_lock:
            initial_size = self.cache_stats['total_size_bytes']
            
            if aggressive:
                # Clear all cache
                self.memory_cache.clear()
                self.cache_stats['total_size_bytes'] = 0
            else:
                # Remove least recently used entries
                current_time = time.time()
                entries_to_remove = []
                
                for key, entry in self.memory_cache.items():
                    # Remove entries older than 1 hour or with low access count
                    if (current_time - entry.last_access > 3600 or 
                        entry.access_count < 2):
                        entries_to_remove.append(key)
                
                for key in entries_to_remove:
                    entry = self.memory_cache.pop(key, None)
                    if entry:
                        self.cache_stats['total_size_bytes'] -= entry.size_bytes
                        self.cache_stats['evictions'] += 1
            
            freed_bytes = initial_size - self.cache_stats['total_size_bytes']
            return freed_bytes / (1024**2)
    
    def _unload_unused_models(self) -> float:
        """Unload unused models from memory.
        
        Returns:
            Memory freed in MB
        """
        freed_mb = 0.0
        models_to_unload = []
        
        for model_name, usage_count in self.model_usage_counts.items():
            if usage_count == 0 and model_name in self.loaded_models:
                models_to_unload.append(model_name)
        
        for model_name in models_to_unload:
            model = self.loaded_models.pop(model_name, None)
            if model:
                # Estimate model size (rough approximation)
                try:
                    model_size = sys.getsizeof(model) / (1024**2)
                    freed_mb += model_size
                except:
                    freed_mb += 100  # Default estimate
                
                # Clean up model
                if hasattr(model, 'cleanup'):
                    model.cleanup()
                del model
        
        return freed_mb
    
    # Cache Optimization
    def optimize_cache(self) -> Dict[str, Any]:
        """Optimize cache performance.
        
        Returns:
            Optimization results
        """
        results = {
            'initial_cache_size_mb': self.cache_stats['total_size_bytes'] / (1024**2),
            'optimizations_applied': [],
            'cache_freed_mb': 0.0
        }
        
        initial_size = self.cache_stats['total_size_bytes']
        
        # Clean up old entries
        freed_mb = self._cleanup_cache(aggressive=False)
        results['cache_freed_mb'] = freed_mb
        results['optimizations_applied'].append(f"Cache cleanup: {freed_mb:.1f}MB")
        
        # Optimize cache structure if needed
        if len(self.memory_cache) > 1000:
            self._optimize_cache_structure()
            results['optimizations_applied'].append("Cache structure optimization")
        
        results['final_cache_size_mb'] = self.cache_stats['total_size_bytes'] / (1024**2)
        
        return results
    
    def _optimize_cache_structure(self) -> None:
        """Optimize cache data structure."""
        with self.cache_lock:
            # Sort by access frequency and recency
            sorted_entries = sorted(
                self.memory_cache.items(),
                key=lambda x: (x[1].access_count, x[1].last_access),
                reverse=True
            )
            
            # Keep only top entries
            max_entries = min(500, len(sorted_entries))
            new_cache = dict(sorted_entries[:max_entries])
            
            # Update cache stats
            removed_size = sum(
                entry.size_bytes for _, entry in sorted_entries[max_entries:]
            )
            
            self.memory_cache = new_cache
            self.cache_stats['total_size_bytes'] -= removed_size
            self.cache_stats['evictions'] += len(sorted_entries) - max_entries
    
    # Model Loading Optimization
    def optimize_model_loading(self, model_name: str, loader_func: Callable) -> Any:
        """Optimize model loading with caching and lazy loading.
        
        Args:
            model_name: Name of the model
            loader_func: Function to load the model
            
        Returns:
            Loaded model
        """
        if not self.config.enable_model_caching:
            return loader_func()
        
        # Check if model is already loaded
        if model_name in self.loaded_models:
            self.model_usage_counts[model_name] += 1
            return self.loaded_models[model_name]
        
        # Load model with timing
        start_time = time.time()
        model = loader_func()
        load_time = time.time() - start_time
        
        # Cache model
        self.loaded_models[model_name] = model
        self.model_load_times[model_name] = load_time
        self.model_usage_counts[model_name] = 1
        
        self.stats['model_loads'] += 1
        
        return model
    
    def preload_models(self, model_configs: List[Dict[str, Any]]) -> None:
        """Preload models in background.
        
        Args:
            model_configs: List of model configurations
        """
        def preload_worker():
            for config in model_configs:
                try:
                    model_name = config['name']
                    loader_func = config['loader']
                    
                    if model_name not in self.loaded_models:
                        self.optimize_model_loading(model_name, loader_func)
                        
                except Exception as e:
                    print(f"Preload error for {config.get('name', 'unknown')}: {e}")
        
        threading.Thread(target=preload_worker, daemon=True).start()
    
    # Batch Processing Optimization
    def optimize_batch_processing(self, batch_name: str, processor_func: Callable,
                                batch_size: int = None) -> None:
        """Setup optimized batch processing.
        
        Args:
            batch_name: Name of the batch processor
            processor_func: Function to process batches
            batch_size: Optional batch size override
        """
        self.batch_processors[batch_name] = processor_func
        
        if batch_size is None:
            batch_size = self.config.batch_size
        
        # Start batch processor thread
        def batch_worker():
            while True:
                try:
                    queue = self.batch_queues[batch_name]
                    if len(queue) >= batch_size:
                        # Process batch
                        batch_items = []
                        for _ in range(min(batch_size, len(queue))):
                            if queue:
                                batch_items.append(queue.popleft())
                        
                        if batch_items:
                            processor_func(batch_items)
                            self.stats['batch_processes'] += 1
                    
                    time.sleep(0.1)  # Small delay to prevent busy waiting
                    
                except Exception as e:
                    print(f"Batch processing error for {batch_name}: {e}")
                    time.sleep(1.0)
        
        threading.Thread(target=batch_worker, daemon=True).start()
    
    def add_to_batch(self, batch_name: str, item: Any) -> None:
        """Add item to batch queue.
        
        Args:
            batch_name: Name of the batch
            item: Item to add to batch
        """
        if batch_name in self.batch_queues:
            self.batch_queues[batch_name].append(item)
    
    # Caching System
    def cache_get(self, key: str) -> Optional[Any]:
        """Get item from cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached item or None
        """
        with self.cache_lock:
            entry = self.memory_cache.get(key)
            if entry:
                entry.access_count += 1
                entry.last_access = time.time()
                self.cache_stats['hits'] += 1
                return entry.data
            else:
                self.cache_stats['misses'] += 1
                return None
    
    def cache_set(self, key: str, data: Any, size_hint: int = None) -> None:
        """Set item in cache.
        
        Args:
            key: Cache key
            data: Data to cache
            size_hint: Optional size hint in bytes
        """
        with self.cache_lock:
            # Estimate size if not provided
            if size_hint is None:
                try:
                    size_hint = sys.getsizeof(data)
                except:
                    size_hint = 1024  # Default estimate
            
            # Check cache size limits
            if (self.cache_stats['total_size_bytes'] + size_hint > 
                self.config.max_cache_size_mb * 1024**2):
                self._cleanup_cache(aggressive=False)
            
            # Add to cache
            entry = CacheEntry(data=data, size_bytes=size_hint)
            self.memory_cache[key] = entry
            self.cache_stats['total_size_bytes'] += size_hint
            self.cache_stats['cache_operations'] += 1
    
    def cache_clear(self, pattern: str = None) -> None:
        """Clear cache entries.
        
        Args:
            pattern: Optional pattern to match keys
        """
        with self.cache_lock:
            if pattern is None:
                # Clear all
                self.memory_cache.clear()
                self.cache_stats['total_size_bytes'] = 0
            else:
                # Clear matching pattern
                keys_to_remove = [k for k in self.memory_cache.keys() if pattern in k]
                for key in keys_to_remove:
                    entry = self.memory_cache.pop(key, None)
                    if entry:
                        self.cache_stats['total_size_bytes'] -= entry.size_bytes
    
    # Resource Management
    def register_resource(self, resource_id: str, resource: Any, 
                         cleanup_callback: Callable = None) -> None:
        """Register a resource for management.
        
        Args:
            resource_id: Unique resource identifier
            resource: Resource object
            cleanup_callback: Optional cleanup function
        """
        with self.resource_locks[resource_id]:
            self.active_resources[resource_id] = resource
            if cleanup_callback:
                self.resource_cleanup_callbacks[resource_id] = cleanup_callback
    
    def release_resource(self, resource_id: str) -> None:
        """Release a managed resource.
        
        Args:
            resource_id: Resource identifier
        """
        with self.resource_locks[resource_id]:
            resource = self.active_resources.pop(resource_id, None)
            cleanup_callback = self.resource_cleanup_callbacks.pop(resource_id, None)
            
            if cleanup_callback and resource:
                try:
                    cleanup_callback(resource)
                except Exception as e:
                    print(f"Resource cleanup error for {resource_id}: {e}")
    
    def cleanup_all_resources(self) -> None:
        """Clean up all managed resources."""
        resource_ids = list(self.active_resources.keys())
        for resource_id in resource_ids:
            self.release_resource(resource_id)
    
    # Performance Analysis
    def get_performance_report(self) -> Dict[str, Any]:
        """Get comprehensive performance report.
        
        Returns:
            Performance report
        """
        if not self.metrics_history:
            return {"error": "No metrics available"}
        
        recent_metrics = list(self.metrics_history)[-10:]  # Last 10 measurements
        
        report = {
            'current_metrics': {
                'memory_usage_mb': self.current_metrics.memory_usage_mb,
                'memory_percent': self.current_metrics.memory_percent,
                'cpu_percent': self.current_metrics.cpu_percent,
                'active_threads': self.current_metrics.active_threads,
                'cache_hit_rate': self.current_metrics.cache_hit_rate
            },
            'averages': {
                'memory_usage_mb': sum(m.memory_usage_mb for m in recent_metrics) / len(recent_metrics),
                'cpu_percent': sum(m.cpu_percent for m in recent_metrics) / len(recent_metrics),
                'cache_hit_rate': sum(m.cache_hit_rate for m in recent_metrics) / len(recent_metrics)
            },
            'cache_stats': self.cache_stats.copy(),
            'model_stats': {
                'loaded_models': len(self.loaded_models),
                'total_loads': self.stats['model_loads'],
                'average_load_time': (
                    sum(self.model_load_times.values()) / len(self.model_load_times)
                    if self.model_load_times else 0.0
                )
            },
            'optimization_stats': self.stats.copy(),
            'system_info': getattr(self, 'system_info', {}),
            'recommendations': self._generate_recommendations()
        }
        
        return report
    
    def _generate_recommendations(self) -> List[str]:
        """Generate performance recommendations.
        
        Returns:
            List of recommendations
        """
        recommendations = []
        
        if self.current_metrics.memory_percent > 80:
            recommendations.append("High memory usage detected. Consider enabling aggressive memory cleanup.")
        
        if self.current_metrics.cache_hit_rate < 0.5:
            recommendations.append("Low cache hit rate. Consider increasing cache size or reviewing cache strategy.")
        
        if len(self.loaded_models) > 5:
            recommendations.append("Many models loaded. Consider implementing model unloading for unused models.")
        
        if self.current_metrics.active_threads > 20:
            recommendations.append("High thread count detected. Consider optimizing thread usage.")
        
        return recommendations
    
    def cleanup(self) -> None:
        """Clean up optimizer resources."""
        self.stop_monitoring()
        self.cleanup_all_resources()
        self.cache_clear()
        
        # Clear loaded models
        for model_name in list(self.loaded_models.keys()):
            model = self.loaded_models.pop(model_name, None)
            if model and hasattr(model, 'cleanup'):
                try:
                    model.cleanup()
                except:
                    pass


# Decorator for performance monitoring
def monitor_performance(optimizer: PerformanceOptimizer = None):
    """Decorator to monitor function performance.
    
    Args:
        optimizer: Optional performance optimizer instance
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            start_memory = psutil.Process().memory_info().rss
            
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                end_time = time.time()
                end_memory = psutil.Process().memory_info().rss
                
                execution_time = end_time - start_time
                memory_delta = (end_memory - start_memory) / (1024**2)  # MB
                
                if optimizer:
                    # Log performance data
                    print(f"Function {func.__name__}: {execution_time:.3f}s, "
                          f"Memory delta: {memory_delta:+.1f}MB")
        
        return wrapper
    return decorator


# Global optimizer instance
_global_optimizer: Optional[PerformanceOptimizer] = None

def get_performance_optimizer() -> Optional[PerformanceOptimizer]:
    """Get global performance optimizer instance."""
    return _global_optimizer

def initialize_performance_optimizer(config: OptimizationConfig = None) -> PerformanceOptimizer:
    """Initialize global performance optimizer.
    
    Args:
        config: Optimization configuration
        
    Returns:
        Performance optimizer instance
    """
    global _global_optimizer
    _global_optimizer = PerformanceOptimizer(config)
    return _global_optimizer
