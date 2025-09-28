"""
Performance test specific fixtures and configuration.

Performance tests verify that the system meets speed and memory requirements.
"""

import pytest
import time
import psutil
import os
from typing import Dict, Any, List, Callable
from pathlib import Path
from dataclasses import dataclass


@dataclass
class PerformanceMetrics:
    """Performance measurement results."""
    execution_time: float
    memory_peak_mb: float
    memory_start_mb: float
    memory_end_mb: float
    cpu_percent: float
    disk_io_read_mb: float
    disk_io_write_mb: float


@pytest.fixture
def performance_monitor():
    """Performance monitoring fixture."""
    
    class PerformanceMonitor:
        def __init__(self):
            self.process = psutil.Process(os.getpid())
            self.start_time = None
            self.start_memory = None
            self.peak_memory = 0
            self.io_start = None
            
        def start_monitoring(self):
            """Start performance monitoring."""
            self.start_time = time.time()
            self.start_memory = self.process.memory_info().rss / 1024 / 1024  # MB
            self.peak_memory = self.start_memory
            self.io_start = self.process.io_counters()
            
        def update_peak_memory(self):
            """Update peak memory usage."""
            current_memory = self.process.memory_info().rss / 1024 / 1024  # MB
            self.peak_memory = max(self.peak_memory, current_memory)
            
        def stop_monitoring(self) -> PerformanceMetrics:
            """Stop monitoring and return metrics."""
            end_time = time.time()
            end_memory = self.process.memory_info().rss / 1024 / 1024  # MB
            cpu_percent = self.process.cpu_percent()
            io_end = self.process.io_counters()
            
            return PerformanceMetrics(
                execution_time=end_time - self.start_time,
                memory_peak_mb=self.peak_memory,
                memory_start_mb=self.start_memory,
                memory_end_mb=end_memory,
                cpu_percent=cpu_percent,
                disk_io_read_mb=(io_end.read_bytes - self.io_start.read_bytes) / 1024 / 1024,
                disk_io_write_mb=(io_end.write_bytes - self.io_start.write_bytes) / 1024 / 1024,
            )
    
    return PerformanceMonitor()


@pytest.fixture
def performance_thresholds() -> Dict[str, Any]:
    """Performance thresholds for different operations."""
    return {
        "conversion": {
            "word_small_file": {"max_time": 2.0, "max_memory_mb": 50},
            "word_medium_file": {"max_time": 10.0, "max_memory_mb": 100},
            "word_large_file": {"max_time": 30.0, "max_memory_mb": 200},
            "excel_small_file": {"max_time": 1.5, "max_memory_mb": 30},
            "excel_medium_file": {"max_time": 8.0, "max_memory_mb": 80},
            "excel_large_file": {"max_time": 45.0, "max_memory_mb": 300},
            "ppt_small_file": {"max_time": 3.0, "max_memory_mb": 60},
            "ppt_medium_file": {"max_time": 15.0, "max_memory_mb": 150},
            "ppt_large_file": {"max_time": 60.0, "max_memory_mb": 400},
        },
        "batch_processing": {
            "small_batch": {"max_time": 10.0, "max_memory_mb": 100},
            "medium_batch": {"max_time": 60.0, "max_memory_mb": 300},
            "large_batch": {"max_time": 300.0, "max_memory_mb": 500},
        },
        "ocr_processing": {
            "image_small": {"max_time": 5.0, "max_memory_mb": 80},
            "image_medium": {"max_time": 20.0, "max_memory_mb": 150},
            "image_large": {"max_time": 60.0, "max_memory_mb": 300},
        }
    }


@pytest.fixture
def benchmark_datasets() -> Dict[str, List[Dict[str, Any]]]:
    """Benchmark datasets for performance testing."""
    return {
        "word_documents": [
            {"name": "small_text", "size_mb": 0.1, "pages": 2, "complexity": "low"},
            {"name": "medium_text", "size_mb": 1.0, "pages": 20, "complexity": "medium"},
            {"name": "large_text", "size_mb": 10.0, "pages": 100, "complexity": "high"},
            {"name": "image_heavy", "size_mb": 5.0, "pages": 10, "complexity": "high"},
        ],
        "excel_spreadsheets": [
            {"name": "small_data", "size_mb": 0.1, "sheets": 1, "rows": 100},
            {"name": "medium_data", "size_mb": 2.0, "sheets": 5, "rows": 10000},
            {"name": "large_data", "size_mb": 20.0, "sheets": 10, "rows": 100000},
            {"name": "chart_heavy", "size_mb": 5.0, "sheets": 3, "charts": 20},
        ],
        "powerpoint_presentations": [
            {"name": "small_deck", "size_mb": 0.5, "slides": 5, "complexity": "low"},
            {"name": "medium_deck", "size_mb": 5.0, "slides": 25, "complexity": "medium"},
            {"name": "large_deck", "size_mb": 50.0, "slides": 100, "complexity": "high"},
            {"name": "media_heavy", "size_mb": 20.0, "slides": 15, "videos": 5},
        ]
    }


@pytest.fixture
def stress_test_config() -> Dict[str, Any]:
    """Configuration for stress testing."""
    return {
        "concurrent_conversions": [1, 2, 4, 8],
        "file_sizes_mb": [0.1, 1.0, 10.0, 50.0],
        "iteration_counts": [10, 50, 100],
        "memory_pressure_mb": [100, 300, 500],
        "timeout_seconds": 600,  # 10 minutes max
    }


def performance_test(thresholds: Dict[str, Any]):
    """Decorator for performance tests."""
    def decorator(func: Callable) -> Callable:
        def wrapper(*args, **kwargs):
            # Performance test wrapper logic here
            return func(*args, **kwargs)
        return wrapper
    return decorator
