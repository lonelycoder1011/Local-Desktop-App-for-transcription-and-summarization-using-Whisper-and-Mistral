"""Memory Profiling and Analysis System.

This module provides comprehensive memory profiling capabilities including:
- Memory usage tracking and analysis
- Memory leak detection
- Object lifecycle monitoring
- Memory optimization recommendations
- Garbage collection analysis
"""

import gc
import sys
import tracemalloc
import psutil
import threading
import time
import weakref
from typing import Dict, List, Any, Optional, Callable, Tuple
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
import pickle
import json
from pathlib import Path


class MemoryEventType(Enum):
    """Types of memory events."""
    ALLOCATION = "allocation"
    DEALLOCATION = "deallocation"
    PEAK = "peak"
    LEAK_DETECTED = "leak_detected"
    GC_TRIGGERED = "gc_triggered"


@dataclass
class MemorySnapshot:
    """Memory snapshot at a point in time."""
    timestamp: float = field(default_factory=time.time)
    total_memory_mb: float = 0.0
    available_memory_mb: float = 0.0
    process_memory_mb: float = 0.0
    memory_percent: float = 0.0
    gc_counts: Tuple[int, int, int] = field(default_factory=lambda: (0, 0, 0))
    object_counts: Dict[str, int] = field(default_factory=dict)
    top_allocations: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class MemoryEvent:
    """Memory event record."""
    event_type: MemoryEventType
    timestamp: float = field(default_factory=time.time)
    memory_mb: float = 0.0
    details: Dict[str, Any] = field(default_factory=dict)
    stack_trace: Optional[List[str]] = None


@dataclass
class ObjectTracker:
    """Object lifecycle tracker."""
    object_type: str
    creation_time: float
    size_bytes: int
    creation_stack: Optional[List[str]] = None
    last_access: float = field(default_factory=time.time)
    access_count: int = 0


class MemoryProfiler:
    """Comprehensive memory profiler and analyzer."""
    
    def __init__(self, enable_tracemalloc: bool = True):
        """Initialize memory profiler.
        
        Args:
            enable_tracemalloc: Whether to enable tracemalloc
        """
        self.enable_tracemalloc = enable_tracemalloc
        self.profiling_active = False
        self.profiling_thread: Optional[threading.Thread] = None
        
        # Memory tracking
        self.snapshots: deque = deque(maxlen=1000)
        self.events: deque = deque(maxlen=5000)
        self.peak_memory_mb = 0.0
        self.baseline_memory_mb = 0.0
        
        # Object tracking
        self.tracked_objects: Dict[int, ObjectTracker] = {}
        self.object_creation_callbacks: List[Callable] = []
        self.object_deletion_callbacks: List[Callable] = []
        
        # Leak detection
        self.potential_leaks: Dict[str, List[ObjectTracker]] = defaultdict(list)
        self.leak_detection_threshold = 100  # objects
        self.leak_check_interval = 60.0  # seconds
        
        # Statistics
        self.stats = {
            'total_snapshots': 0,
            'total_events': 0,
            'leaks_detected': 0,
            'gc_collections': 0,
            'peak_memory_mb': 0.0
        }
        
        # Initialize tracemalloc if enabled
        if self.enable_tracemalloc and not tracemalloc.is_tracing():
            tracemalloc.start(10)  # Keep 10 frames
    
    def start_profiling(self, interval: float = 1.0) -> None:
        """Start memory profiling.
        
        Args:
            interval: Profiling interval in seconds
        """
        if not self.profiling_active:
            self.profiling_active = True
            self.baseline_memory_mb = self._get_process_memory_mb()
            
            self.profiling_thread = threading.Thread(
                target=self._profiling_loop,
                args=(interval,),
                daemon=True
            )
            self.profiling_thread.start()
    
    def stop_profiling(self) -> None:
        """Stop memory profiling."""
        self.profiling_active = False
        if self.profiling_thread and self.profiling_thread.is_alive():
            self.profiling_thread.join(timeout=2.0)
    
    def _profiling_loop(self, interval: float) -> None:
        """Main profiling loop."""
        last_leak_check = time.time()
        
        while self.profiling_active:
            try:
                # Take memory snapshot
                snapshot = self._take_snapshot()
                self.snapshots.append(snapshot)
                self.stats['total_snapshots'] += 1
                
                # Check for memory peaks
                if snapshot.process_memory_mb > self.peak_memory_mb:
                    self.peak_memory_mb = snapshot.process_memory_mb
                    self.stats['peak_memory_mb'] = self.peak_memory_mb
                    
                    # Record peak event
                    event = MemoryEvent(
                        event_type=MemoryEventType.PEAK,
                        memory_mb=snapshot.process_memory_mb,
                        details={'previous_peak': self.peak_memory_mb}
                    )
                    self._record_event(event)
                
                # Periodic leak detection
                current_time = time.time()
                if current_time - last_leak_check >= self.leak_check_interval:
                    self._detect_memory_leaks()
                    last_leak_check = current_time
                
                time.sleep(interval)
                
            except Exception as e:
                print(f"Profiling error: {e}")
                time.sleep(1.0)
    
    def _take_snapshot(self) -> MemorySnapshot:
        """Take a memory snapshot."""
        # System memory info
        memory = psutil.virtual_memory()
        process = psutil.Process()
        
        snapshot = MemorySnapshot(
            total_memory_mb=memory.total / (1024**2),
            available_memory_mb=memory.available / (1024**2),
            process_memory_mb=process.memory_info().rss / (1024**2),
            memory_percent=memory.percent,
            gc_counts=gc.get_count()
        )
        
        # Object counts
        snapshot.object_counts = self._get_object_counts()
        
        # Top allocations from tracemalloc
        if self.enable_tracemalloc and tracemalloc.is_tracing():
            snapshot.top_allocations = self._get_top_allocations()
        
        return snapshot
    
    def _get_process_memory_mb(self) -> float:
        """Get current process memory usage in MB."""
        try:
            return psutil.Process().memory_info().rss / (1024**2)
        except:
            return 0.0
    
    def _get_object_counts(self) -> Dict[str, int]:
        """Get counts of objects by type."""
        counts = defaultdict(int)
        
        for obj in gc.get_objects():
            obj_type = type(obj).__name__
            counts[obj_type] += 1
        
        # Return top 20 object types
        sorted_counts = sorted(counts.items(), key=lambda x: x[1], reverse=True)
        return dict(sorted_counts[:20])
    
    def _get_top_allocations(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top memory allocations from tracemalloc."""
        if not tracemalloc.is_tracing():
            return []
        
        try:
            snapshot = tracemalloc.take_snapshot()
            top_stats = snapshot.statistics('lineno')
            
            allocations = []
            for stat in top_stats[:limit]:
                allocations.append({
                    'filename': stat.traceback.format()[0] if stat.traceback else 'unknown',
                    'size_mb': stat.size / (1024**2),
                    'count': stat.count
                })
            
            return allocations
        except Exception:
            return []
    
    def _record_event(self, event: MemoryEvent) -> None:
        """Record a memory event."""
        self.events.append(event)
        self.stats['total_events'] += 1
    
    def _detect_memory_leaks(self) -> None:
        """Detect potential memory leaks."""
        if len(self.snapshots) < 2:
            return
        
        # Compare recent snapshots
        recent_snapshots = list(self.snapshots)[-10:]  # Last 10 snapshots
        if len(recent_snapshots) < 5:
            return
        
        # Check for consistently growing object types
        for obj_type in recent_snapshots[0].object_counts:
            counts = [s.object_counts.get(obj_type, 0) for s in recent_snapshots]
            
            # Check if consistently growing
            if len(counts) >= 5 and all(counts[i] <= counts[i+1] for i in range(len(counts)-1)):
                growth = counts[-1] - counts[0]
                if growth > self.leak_detection_threshold:
                    # Potential leak detected
                    event = MemoryEvent(
                        event_type=MemoryEventType.LEAK_DETECTED,
                        memory_mb=recent_snapshots[-1].process_memory_mb,
                        details={
                            'object_type': obj_type,
                            'growth': growth,
                            'current_count': counts[-1]
                        }
                    )
                    self._record_event(event)
                    self.stats['leaks_detected'] += 1
    
    # Object Tracking
    def track_object(self, obj: Any, obj_type: str = None) -> None:
        """Track an object's lifecycle.
        
        Args:
            obj: Object to track
            obj_type: Optional object type name
        """
        obj_id = id(obj)
        obj_type = obj_type or type(obj).__name__
        
        # Get creation stack trace
        stack_trace = None
        if self.enable_tracemalloc:
            try:
                stack_trace = traceback.format_stack()
            except:
                pass
        
        tracker = ObjectTracker(
            object_type=obj_type,
            creation_time=time.time(),
            size_bytes=sys.getsizeof(obj),
            creation_stack=stack_trace
        )
        
        self.tracked_objects[obj_id] = tracker
        
        # Use weak reference to detect deletion
        def cleanup_callback(ref):
            self._on_object_deleted(obj_id)
        
        weakref.ref(obj, cleanup_callback)
        
        # Notify callbacks
        for callback in self.object_creation_callbacks:
            try:
                callback(obj, tracker)
            except:
                pass
    
    def _on_object_deleted(self, obj_id: int) -> None:
        """Handle object deletion."""
        tracker = self.tracked_objects.pop(obj_id, None)
        if tracker:
            # Notify callbacks
            for callback in self.object_deletion_callbacks:
                try:
                    callback(obj_id, tracker)
                except:
                    pass
    
    def get_tracked_objects(self, obj_type: str = None) -> List[ObjectTracker]:
        """Get tracked objects, optionally filtered by type.
        
        Args:
            obj_type: Optional object type filter
            
        Returns:
            List of object trackers
        """
        if obj_type:
            return [t for t in self.tracked_objects.values() if t.object_type == obj_type]
        return list(self.tracked_objects.values())
    
    # Analysis and Reporting
    def analyze_memory_usage(self) -> Dict[str, Any]:
        """Analyze memory usage patterns.
        
        Returns:
            Memory analysis report
        """
        if not self.snapshots:
            return {"error": "No snapshots available"}
        
        snapshots = list(self.snapshots)
        
        # Basic statistics
        memory_values = [s.process_memory_mb for s in snapshots]
        
        analysis = {
            'current_memory_mb': memory_values[-1] if memory_values else 0,
            'peak_memory_mb': max(memory_values) if memory_values else 0,
            'baseline_memory_mb': self.baseline_memory_mb,
            'memory_growth_mb': memory_values[-1] - memory_values[0] if len(memory_values) > 1 else 0,
            'average_memory_mb': sum(memory_values) / len(memory_values) if memory_values else 0,
            'memory_variance': self._calculate_variance(memory_values),
            'total_snapshots': len(snapshots),
            'profiling_duration_minutes': (
                (snapshots[-1].timestamp - snapshots[0].timestamp) / 60
                if len(snapshots) > 1 else 0
            )
        }
        
        # Object analysis
        if snapshots:
            latest_snapshot = snapshots[-1]
            analysis['top_object_types'] = latest_snapshot.object_counts
            analysis['total_objects'] = sum(latest_snapshot.object_counts.values())
        
        # Leak analysis
        leak_events = [e for e in self.events if e.event_type == MemoryEventType.LEAK_DETECTED]
        analysis['potential_leaks'] = len(leak_events)
        analysis['leak_details'] = [
            {
                'object_type': e.details.get('object_type'),
                'growth': e.details.get('growth'),
                'timestamp': e.timestamp
            }
            for e in leak_events[-5:]  # Last 5 leaks
        ]
        
        # GC analysis
        if snapshots:
            gc_collections = [sum(s.gc_counts) for s in snapshots]
            analysis['gc_collections_total'] = gc_collections[-1] if gc_collections else 0
            analysis['gc_collections_rate'] = (
                (gc_collections[-1] - gc_collections[0]) / len(snapshots)
                if len(gc_collections) > 1 else 0
            )
        
        # Recommendations
        analysis['recommendations'] = self._generate_memory_recommendations(analysis)
        
        return analysis
    
    def _calculate_variance(self, values: List[float]) -> float:
        """Calculate variance of values."""
        if len(values) < 2:
            return 0.0
        
        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        return variance
    
    def _generate_memory_recommendations(self, analysis: Dict[str, Any]) -> List[str]:
        """Generate memory optimization recommendations."""
        recommendations = []
        
        # High memory usage
        if analysis['current_memory_mb'] > 1000:
            recommendations.append("High memory usage detected. Consider implementing memory cleanup.")
        
        # Memory growth
        if analysis['memory_growth_mb'] > 100:
            recommendations.append("Significant memory growth detected. Check for memory leaks.")
        
        # High variance
        if analysis['memory_variance'] > 10000:  # High variance threshold
            recommendations.append("High memory usage variance. Consider more consistent memory management.")
        
        # Potential leaks
        if analysis['potential_leaks'] > 0:
            recommendations.append(f"{analysis['potential_leaks']} potential memory leaks detected.")
        
        # High GC rate
        if analysis.get('gc_collections_rate', 0) > 1:
            recommendations.append("High garbage collection rate. Consider reducing object creation.")
        
        # Object count recommendations
        top_objects = analysis.get('top_object_types', {})
        for obj_type, count in list(top_objects.items())[:3]:
            if count > 10000:
                recommendations.append(f"High count of {obj_type} objects ({count}). Consider object pooling.")
        
        return recommendations
    
    def get_memory_timeline(self) -> List[Dict[str, Any]]:
        """Get memory usage timeline.
        
        Returns:
            Timeline data points
        """
        timeline = []
        
        for snapshot in self.snapshots:
            timeline.append({
                'timestamp': snapshot.timestamp,
                'memory_mb': snapshot.process_memory_mb,
                'memory_percent': snapshot.memory_percent,
                'object_count': sum(snapshot.object_counts.values())
            })
        
        return timeline
    
    def export_profile_data(self, filepath: Path) -> None:
        """Export profiling data to file.
        
        Args:
            filepath: Output file path
        """
        data = {
            'analysis': self.analyze_memory_usage(),
            'timeline': self.get_memory_timeline(),
            'events': [
                {
                    'type': e.event_type.value,
                    'timestamp': e.timestamp,
                    'memory_mb': e.memory_mb,
                    'details': e.details
                }
                for e in self.events
            ],
            'stats': self.stats,
            'tracked_objects': {
                str(obj_id): {
                    'type': tracker.object_type,
                    'creation_time': tracker.creation_time,
                    'size_bytes': tracker.size_bytes,
                    'access_count': tracker.access_count
                }
                for obj_id, tracker in self.tracked_objects.items()
            }
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2, default=str)
    
    def force_garbage_collection(self) -> Dict[str, int]:
        """Force garbage collection and return statistics.
        
        Returns:
            GC statistics
        """
        # Record pre-GC memory
        pre_gc_memory = self._get_process_memory_mb()
        
        # Force collection
        collected = gc.collect()
        
        # Record post-GC memory
        post_gc_memory = self._get_process_memory_mb()
        
        # Record GC event
        event = MemoryEvent(
            event_type=MemoryEventType.GC_TRIGGERED,
            memory_mb=post_gc_memory,
            details={
                'objects_collected': collected,
                'memory_freed_mb': pre_gc_memory - post_gc_memory
            }
        )
        self._record_event(event)
        self.stats['gc_collections'] += 1
        
        return {
            'objects_collected': collected,
            'memory_before_mb': pre_gc_memory,
            'memory_after_mb': post_gc_memory,
            'memory_freed_mb': pre_gc_memory - post_gc_memory
        }
    
    def cleanup(self) -> None:
        """Clean up profiler resources."""
        self.stop_profiling()
        
        # Clear data structures
        self.snapshots.clear()
        self.events.clear()
        self.tracked_objects.clear()
        self.potential_leaks.clear()
        
        # Stop tracemalloc if we started it
        if self.enable_tracemalloc and tracemalloc.is_tracing():
            tracemalloc.stop()


# Global profiler instance
_global_profiler: Optional[MemoryProfiler] = None

def get_memory_profiler() -> Optional[MemoryProfiler]:
    """Get global memory profiler instance."""
    return _global_profiler

def initialize_memory_profiler(enable_tracemalloc: bool = True) -> MemoryProfiler:
    """Initialize global memory profiler.
    
    Args:
        enable_tracemalloc: Whether to enable tracemalloc
        
    Returns:
        Memory profiler instance
    """
    global _global_profiler
    _global_profiler = MemoryProfiler(enable_tracemalloc)
    return _global_profiler
