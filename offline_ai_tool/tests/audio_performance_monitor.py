"""Advanced performance monitoring utility for audio system testing.

This module provides comprehensive performance monitoring capabilities
for audio processing operations, including real-time metrics collection,
bottleneck detection, and optimization recommendations.
"""

import time
import threading
import psutil
import numpy as np
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from pathlib import Path
import json
import logging
from datetime import datetime
import queue
import tracemalloc

logger = logging.getLogger(__name__)


@dataclass
class PerformanceMetrics:
    """Container for performance metrics."""
    timestamp: float
    cpu_percent: float
    memory_rss_mb: float
    memory_vms_mb: float
    memory_percent: float
    io_read_bytes: int = 0
    io_write_bytes: int = 0
    thread_count: int = 0
    open_files: int = 0


@dataclass
class AudioProcessingMetrics:
    """Container for audio-specific processing metrics."""
    audio_duration: float
    processing_time: float
    real_time_factor: float
    chunk_size: int
    sample_rate: int
    channels: int
    bit_depth: int
    file_size_mb: float
    throughput_mbps: float


@dataclass
class PerformanceReport:
    """Comprehensive performance report."""
    test_name: str
    start_time: datetime
    end_time: datetime
    duration: float
    system_metrics: List[PerformanceMetrics] = field(default_factory=list)
    audio_metrics: Optional[AudioProcessingMetrics] = None
    peak_memory_mb: float = 0.0
    avg_cpu_percent: float = 0.0
    max_cpu_percent: float = 0.0
    memory_growth_mb: float = 0.0
    bottlenecks: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)


class RealTimePerformanceMonitor:
    """Real-time performance monitoring for audio processing."""
    
    def __init__(self, sampling_interval: float = 0.1):
        """Initialize performance monitor.
        
        Args:
            sampling_interval: Interval between performance samples in seconds
        """
        self.sampling_interval = sampling_interval
        self.monitoring = False
        self.monitor_thread = None
        self.metrics_queue = queue.Queue()
        self.process = psutil.Process()
        
        # Performance tracking
        self.start_time = None
        self.end_time = None
        self.metrics_history = []
        
        # Memory tracking
        self.memory_tracker = None
        self.memory_snapshots = []
        
    def start_monitoring(self, enable_memory_tracking: bool = True):
        """Start performance monitoring.
        
        Args:
            enable_memory_tracking: Enable detailed memory tracking
        """
        self.start_time = time.time()
        self.monitoring = True
        self.metrics_history.clear()
        
        # Start memory tracking if enabled
        if enable_memory_tracking:
            tracemalloc.start()
            self.memory_snapshots.clear()
        
        # Start monitoring thread
        self.monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitor_thread.start()
        
        logger.info("Performance monitoring started")
    
    def stop_monitoring(self) -> PerformanceReport:
        """Stop monitoring and generate report.
        
        Returns:
            Performance report
        """
        self.monitoring = False
        self.end_time = time.time()
        
        # Wait for monitoring thread to finish
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2.0)
        
        # Stop memory tracking
        if tracemalloc.is_tracing():
            current_snapshot = tracemalloc.take_snapshot()
            self.memory_snapshots.append(current_snapshot)
            tracemalloc.stop()
        
        # Generate report
        report = self._generate_report()
        
        logger.info(f"Performance monitoring stopped. Duration: {report.duration:.2f}s")
        
        return report
    
    def _monitoring_loop(self):
        """Main monitoring loop running in background thread."""
        while self.monitoring:
            try:
                metrics = self._collect_metrics()
                self.metrics_history.append(metrics)
                
                # Take memory snapshot periodically
                if tracemalloc.is_tracing() and len(self.metrics_history) % 50 == 0:
                    snapshot = tracemalloc.take_snapshot()
                    self.memory_snapshots.append(snapshot)
                
                time.sleep(self.sampling_interval)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                break
    
    def _collect_metrics(self) -> PerformanceMetrics:
        """Collect current performance metrics.
        
        Returns:
            Current performance metrics
        """
        try:
            # Get process info
            memory_info = self.process.memory_info()
            
            # Get I/O stats if available
            try:
                io_counters = self.process.io_counters()
                io_read = io_counters.read_bytes
                io_write = io_counters.write_bytes
            except (AttributeError, psutil.AccessDenied):
                io_read = io_write = 0
            
            # Get thread count
            try:
                thread_count = self.process.num_threads()
            except (AttributeError, psutil.AccessDenied):
                thread_count = 0
            
            # Get open files count
            try:
                open_files = len(self.process.open_files())
            except (AttributeError, psutil.AccessDenied):
                open_files = 0
            
            return PerformanceMetrics(
                timestamp=time.time(),
                cpu_percent=self.process.cpu_percent(),
                memory_rss_mb=memory_info.rss / 1024 / 1024,
                memory_vms_mb=memory_info.vms / 1024 / 1024,
                memory_percent=self.process.memory_percent(),
                io_read_bytes=io_read,
                io_write_bytes=io_write,
                thread_count=thread_count,
                open_files=open_files
            )
            
        except Exception as e:
            logger.error(f"Error collecting metrics: {e}")
            return PerformanceMetrics(
                timestamp=time.time(),
                cpu_percent=0.0,
                memory_rss_mb=0.0,
                memory_vms_mb=0.0,
                memory_percent=0.0
            )
    
    def _generate_report(self) -> PerformanceReport:
        """Generate comprehensive performance report.
        
        Returns:
            Performance report
        """
        if not self.metrics_history:
            return PerformanceReport(
                test_name="Unknown",
                start_time=datetime.fromtimestamp(self.start_time or 0),
                end_time=datetime.fromtimestamp(self.end_time or 0),
                duration=0.0
            )
        
        # Calculate summary statistics
        cpu_values = [m.cpu_percent for m in self.metrics_history]
        memory_values = [m.memory_rss_mb for m in self.metrics_history]
        
        avg_cpu = np.mean(cpu_values) if cpu_values else 0.0
        max_cpu = np.max(cpu_values) if cpu_values else 0.0
        peak_memory = np.max(memory_values) if memory_values else 0.0
        
        # Calculate memory growth
        initial_memory = memory_values[0] if memory_values else 0.0
        final_memory = memory_values[-1] if memory_values else 0.0
        memory_growth = final_memory - initial_memory
        
        # Create report
        report = PerformanceReport(
            test_name="Performance Test",
            start_time=datetime.fromtimestamp(self.start_time),
            end_time=datetime.fromtimestamp(self.end_time),
            duration=self.end_time - self.start_time,
            system_metrics=self.metrics_history.copy(),
            peak_memory_mb=peak_memory,
            avg_cpu_percent=avg_cpu,
            max_cpu_percent=max_cpu,
            memory_growth_mb=memory_growth
        )
        
        # Analyze for bottlenecks and recommendations
        self._analyze_bottlenecks(report)
        self._generate_recommendations(report)
        
        return report
    
    def _analyze_bottlenecks(self, report: PerformanceReport):
        """Analyze performance data for bottlenecks.
        
        Args:
            report: Performance report to analyze
        """
        bottlenecks = []
        
        # CPU bottleneck analysis
        if report.avg_cpu_percent > 80:
            bottlenecks.append("High average CPU usage detected")
        if report.max_cpu_percent > 95:
            bottlenecks.append("CPU usage spikes detected")
        
        # Memory bottleneck analysis
        if report.peak_memory_mb > 1000:  # 1GB
            bottlenecks.append("High memory usage detected")
        if report.memory_growth_mb > 100:  # 100MB growth
            bottlenecks.append("Significant memory growth detected")
        
        # I/O bottleneck analysis
        if report.system_metrics:
            io_read_rates = []
            io_write_rates = []
            
            for i in range(1, len(report.system_metrics)):
                prev_metrics = report.system_metrics[i-1]
                curr_metrics = report.system_metrics[i]
                time_delta = curr_metrics.timestamp - prev_metrics.timestamp
                
                if time_delta > 0:
                    read_rate = (curr_metrics.io_read_bytes - prev_metrics.io_read_bytes) / time_delta
                    write_rate = (curr_metrics.io_write_bytes - prev_metrics.io_write_bytes) / time_delta
                    
                    io_read_rates.append(read_rate)
                    io_write_rates.append(write_rate)
            
            if io_read_rates and np.max(io_read_rates) > 50 * 1024 * 1024:  # 50 MB/s
                bottlenecks.append("High disk read activity detected")
            if io_write_rates and np.max(io_write_rates) > 50 * 1024 * 1024:  # 50 MB/s
                bottlenecks.append("High disk write activity detected")
        
        # Thread count analysis
        thread_counts = [m.thread_count for m in report.system_metrics if m.thread_count > 0]
        if thread_counts and np.max(thread_counts) > 20:
            bottlenecks.append("High thread count detected")
        
        report.bottlenecks = bottlenecks
    
    def _generate_recommendations(self, report: PerformanceReport):
        """Generate optimization recommendations.
        
        Args:
            report: Performance report to analyze
        """
        recommendations = []
        
        # CPU recommendations
        if report.avg_cpu_percent > 80:
            recommendations.append("Consider optimizing CPU-intensive operations or using multiple cores")
        
        # Memory recommendations
        if report.memory_growth_mb > 50:
            recommendations.append("Review memory management and consider implementing garbage collection")
        if report.peak_memory_mb > 500:
            recommendations.append("Consider processing audio in smaller chunks to reduce memory usage")
        
        # Performance recommendations
        if report.audio_metrics and report.audio_metrics.real_time_factor > 1.0:
            recommendations.append("Processing is slower than real-time; consider model optimization")
        
        # General recommendations
        if len(report.bottlenecks) > 3:
            recommendations.append("Multiple bottlenecks detected; consider comprehensive performance review")
        
        if not recommendations:
            recommendations.append("Performance appears optimal; no specific recommendations")
        
        report.recommendations = recommendations


class AudioPerformanceProfiler:
    """Specialized profiler for audio processing operations."""
    
    def __init__(self):
        """Initialize audio performance profiler."""
        self.monitor = RealTimePerformanceMonitor()
        self.audio_metrics = None
        
    def profile_audio_processing(self, 
                                audio_file: Path,
                                processing_func: Callable,
                                *args, **kwargs) -> PerformanceReport:
        """Profile audio processing operation.
        
        Args:
            audio_file: Path to audio file being processed
            processing_func: Function to profile
            *args: Arguments for processing function
            **kwargs: Keyword arguments for processing function
            
        Returns:
            Performance report with audio-specific metrics
        """
        # Get audio file info
        file_size_mb = audio_file.stat().st_size / 1024 / 1024 if audio_file.exists() else 0.0
        
        # Start monitoring
        self.monitor.start_monitoring()
        
        # Execute processing function
        start_time = time.time()
        try:
            result = processing_func(*args, **kwargs)
        except Exception as e:
            logger.error(f"Error during profiled processing: {e}")
            result = None
        finally:
            end_time = time.time()
        
        # Stop monitoring
        report = self.monitor.stop_monitoring()
        
        # Add audio-specific metrics
        processing_time = end_time - start_time
        
        # Estimate audio duration (this would need actual audio analysis in real implementation)
        estimated_duration = file_size_mb * 8  # Rough estimate: 8 seconds per MB
        
        audio_metrics = AudioProcessingMetrics(
            audio_duration=estimated_duration,
            processing_time=processing_time,
            real_time_factor=processing_time / estimated_duration if estimated_duration > 0 else 0,
            chunk_size=1024,  # Default chunk size
            sample_rate=16000,  # Default sample rate
            channels=1,  # Mono
            bit_depth=16,  # 16-bit
            file_size_mb=file_size_mb,
            throughput_mbps=file_size_mb / processing_time if processing_time > 0 else 0
        )
        
        report.audio_metrics = audio_metrics
        report.test_name = f"Audio Processing: {audio_file.name}"
        
        return report
    
    def profile_real_time_processing(self,
                                   chunk_size: int,
                                   sample_rate: int,
                                   duration: float,
                                   processing_func: Callable) -> PerformanceReport:
        """Profile real-time audio processing.
        
        Args:
            chunk_size: Audio chunk size
            sample_rate: Audio sample rate
            duration: Duration to simulate
            processing_func: Processing function to profile
            
        Returns:
            Performance report for real-time processing
        """
        # Start monitoring
        self.monitor.start_monitoring()
        
        # Simulate real-time processing
        chunk_duration = chunk_size / sample_rate
        num_chunks = int(duration / chunk_duration)
        
        processing_times = []
        
        for i in range(num_chunks):
            # Generate dummy audio chunk
            audio_chunk = np.random.random(chunk_size).astype(np.float32)
            
            # Process chunk
            chunk_start = time.time()
            try:
                processing_func(audio_chunk)
            except Exception as e:
                logger.error(f"Error processing chunk {i}: {e}")
            chunk_end = time.time()
            
            processing_times.append(chunk_end - chunk_start)
            
            # Simulate real-time timing
            time.sleep(max(0, chunk_duration - (chunk_end - chunk_start)))
        
        # Stop monitoring
        report = self.monitor.stop_monitoring()
        
        # Add real-time specific metrics
        avg_processing_time = np.mean(processing_times) if processing_times else 0
        max_processing_time = np.max(processing_times) if processing_times else 0
        
        audio_metrics = AudioProcessingMetrics(
            audio_duration=duration,
            processing_time=sum(processing_times),
            real_time_factor=avg_processing_time / chunk_duration if chunk_duration > 0 else 0,
            chunk_size=chunk_size,
            sample_rate=sample_rate,
            channels=1,
            bit_depth=16,
            file_size_mb=0.0,  # Not applicable for real-time
            throughput_mbps=0.0  # Not applicable for real-time
        )
        
        report.audio_metrics = audio_metrics
        report.test_name = f"Real-time Processing: {chunk_size} samples @ {sample_rate} Hz"
        
        # Add real-time specific analysis
        if max_processing_time > chunk_duration:
            report.bottlenecks.append("Processing time exceeds chunk duration")
        
        return report


class PerformanceReportExporter:
    """Export performance reports in various formats."""
    
    @staticmethod
    def export_json(report: PerformanceReport, output_path: Path):
        """Export report as JSON.
        
        Args:
            report: Performance report to export
            output_path: Output file path
        """
        # Convert report to serializable format
        report_dict = {
            'test_name': report.test_name,
            'start_time': report.start_time.isoformat(),
            'end_time': report.end_time.isoformat(),
            'duration': report.duration,
            'peak_memory_mb': report.peak_memory_mb,
            'avg_cpu_percent': report.avg_cpu_percent,
            'max_cpu_percent': report.max_cpu_percent,
            'memory_growth_mb': report.memory_growth_mb,
            'bottlenecks': report.bottlenecks,
            'recommendations': report.recommendations,
            'system_metrics': [
                {
                    'timestamp': m.timestamp,
                    'cpu_percent': m.cpu_percent,
                    'memory_rss_mb': m.memory_rss_mb,
                    'memory_percent': m.memory_percent,
                    'io_read_bytes': m.io_read_bytes,
                    'io_write_bytes': m.io_write_bytes,
                    'thread_count': m.thread_count,
                    'open_files': m.open_files
                }
                for m in report.system_metrics
            ]
        }
        
        if report.audio_metrics:
            report_dict['audio_metrics'] = {
                'audio_duration': report.audio_metrics.audio_duration,
                'processing_time': report.audio_metrics.processing_time,
                'real_time_factor': report.audio_metrics.real_time_factor,
                'chunk_size': report.audio_metrics.chunk_size,
                'sample_rate': report.audio_metrics.sample_rate,
                'channels': report.audio_metrics.channels,
                'bit_depth': report.audio_metrics.bit_depth,
                'file_size_mb': report.audio_metrics.file_size_mb,
                'throughput_mbps': report.audio_metrics.throughput_mbps
            }
        
        with open(output_path, 'w') as f:
            json.dump(report_dict, f, indent=2)
        
        logger.info(f"Performance report exported to: {output_path}")
    
    @staticmethod
    def export_csv(report: PerformanceReport, output_path: Path):
        """Export system metrics as CSV.
        
        Args:
            report: Performance report to export
            output_path: Output file path
        """
        import csv
        
        with open(output_path, 'w', newline='') as f:
            writer = csv.writer(f)
            
            # Write header
            writer.writerow([
                'timestamp', 'cpu_percent', 'memory_rss_mb', 'memory_percent',
                'io_read_bytes', 'io_write_bytes', 'thread_count', 'open_files'
            ])
            
            # Write metrics
            for m in report.system_metrics:
                writer.writerow([
                    m.timestamp, m.cpu_percent, m.memory_rss_mb, m.memory_percent,
                    m.io_read_bytes, m.io_write_bytes, m.thread_count, m.open_files
                ])
        
        logger.info(f"Performance metrics exported to CSV: {output_path}")


# Example usage functions
def profile_audio_file_processing(audio_file: Path, processing_function: Callable) -> PerformanceReport:
    """Profile audio file processing with comprehensive monitoring.
    
    Args:
        audio_file: Path to audio file
        processing_function: Function to process the audio file
        
    Returns:
        Performance report
    """
    profiler = AudioPerformanceProfiler()
    return profiler.profile_audio_processing(audio_file, processing_function, audio_file)


def profile_real_time_audio(duration: float = 10.0) -> PerformanceReport:
    """Profile real-time audio processing simulation.
    
    Args:
        duration: Duration to simulate in seconds
        
    Returns:
        Performance report
    """
    def dummy_processing(audio_chunk):
        # Simulate processing delay
        time.sleep(0.001)
        return audio_chunk
    
    profiler = AudioPerformanceProfiler()
    return profiler.profile_real_time_processing(
        chunk_size=1024,
        sample_rate=16000,
        duration=duration,
        processing_func=dummy_processing
    )


if __name__ == '__main__':
    # Example usage
    logging.basicConfig(level=logging.INFO)
    
    # Profile a dummy real-time processing scenario
    print("Profiling real-time audio processing...")
    report = profile_real_time_audio(duration=5.0)
    
    print(f"\nPerformance Report: {report.test_name}")
    print(f"Duration: {report.duration:.2f}s")
    print(f"Peak Memory: {report.peak_memory_mb:.1f} MB")
    print(f"Average CPU: {report.avg_cpu_percent:.1f}%")
    print(f"Real-time Factor: {report.audio_metrics.real_time_factor:.2f}")
    print(f"Bottlenecks: {', '.join(report.bottlenecks) if report.bottlenecks else 'None'}")
    print(f"Recommendations: {', '.join(report.recommendations)}")
    
    # Export report
    output_dir = Path("performance_reports")
    output_dir.mkdir(exist_ok=True)
    
    PerformanceReportExporter.export_json(report, output_dir / "example_report.json")
    PerformanceReportExporter.export_csv(report, output_dir / "example_metrics.csv")
