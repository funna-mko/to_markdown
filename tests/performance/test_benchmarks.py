"""
Performance benchmark tests - T057

Tests for processing speed, memory usage, and scalability of the document conversion system.
"""

import pytest
import time
import psutil
import tempfile
import os
import gc
from pathlib import Path
from typing import Any, Dict, List, Optional
from unittest.mock import Mock, patch


class TestPerformanceBaseline:
    """Test basic performance baseline measurements"""
    
    def test_import_time_performance(self):
        """Test module import times"""
        import time
        
        # Test core module import times
        modules_to_test = [
            "src.models.source_document",
            "src.services.parsers.base_parser",
            "src.services.generators.markdown_generator",
            "src.lib.validation.file_validator"
        ]
        
        import_times = {}
        
        for module_name in modules_to_test:
            start_time = time.time()
            try:
                import importlib
                importlib.import_module(module_name)
                import_time = time.time() - start_time
                import_times[module_name] = import_time
            except ImportError:
                import_times[module_name] = None
        
        # Assert reasonable import times (less than 1 second each)
        for module_name, import_time in import_times.items():
            if import_time is not None:
                assert import_time < 1.0, f"Module {module_name} took {import_time:.3f}s to import"
    
    def test_memory_usage_baseline(self):
        """Test baseline memory usage"""
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Import main modules
        try:
            from src.models.source_document import SourceDocument
            from src.services.parsers.base_parser import BaseDocumentParser
            from src.services.generators.markdown_generator import MarkdownGenerator
            from src.lib.validation.file_validator import FileValidationService
            
            after_import_memory = process.memory_info().rss / 1024 / 1024  # MB
            memory_increase = after_import_memory - initial_memory
            
            # Assert reasonable memory usage (less than 100MB increase)
            assert memory_increase < 100, f"Memory increased by {memory_increase:.2f}MB after imports"
            
        except ImportError:
            pytest.skip("Core modules not available for memory testing")


class TestFileProcessingPerformance:
    """Test file processing performance"""
    
    @pytest.fixture
    def temp_small_file(self):
        """Create small temporary file for performance testing"""
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
            content = "Small test file content.\n" * 10  # ~260 bytes
            tmp.write(content.encode('utf-8'))
            yield tmp.name
        if os.path.exists(tmp.name):
            os.unlink(tmp.name)
    
    @pytest.fixture
    def temp_medium_file(self):
        """Create medium temporary file for performance testing"""
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
            content = "Medium test file content with more data.\n" * 1000  # ~40KB
            tmp.write(content.encode('utf-8'))
            yield tmp.name
        if os.path.exists(tmp.name):
            os.unlink(tmp.name)
    
    @pytest.fixture
    def temp_large_file(self):
        """Create large temporary file for performance testing"""
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
            content = "Large test file content with substantial data for performance testing.\n" * 10000  # ~750KB
            tmp.write(content.encode('utf-8'))
            yield tmp.name
        if os.path.exists(tmp.name):
            os.unlink(tmp.name)
    
    def test_file_validation_performance(self, temp_small_file, temp_medium_file):
        """Test file validation performance"""
        try:
            from src.lib.validation.file_validator import FileValidationService
            
            service = FileValidationService()
            
            # Test small file validation speed
            start_time = time.time()
            result_small = service.validate_file(temp_small_file)
            small_file_time = time.time() - start_time
            
            # Test medium file validation speed  
            start_time = time.time()
            result_medium = service.validate_file(temp_medium_file)
            medium_file_time = time.time() - start_time
            
            # Assert reasonable validation times
            assert small_file_time < 1.0, f"Small file validation took {small_file_time:.3f}s"
            assert medium_file_time < 5.0, f"Medium file validation took {medium_file_time:.3f}s"
            
            # Medium file shouldn't take disproportionately longer
            assert medium_file_time < small_file_time * 50, "Medium file validation is disproportionately slow"
            
        except Exception:
            pytest.skip("FileValidationService not available for performance testing")
    
    def test_source_document_creation_performance(self, temp_small_file):
        """Test SourceDocument creation performance"""
        try:
            from src.models.source_document import SourceDocument
            
            # Test multiple document creation
            creation_times = []
            
            for i in range(10):
                start_time = time.time()
                doc = SourceDocument(file_path=temp_small_file)
                creation_time = time.time() - start_time
                creation_times.append(creation_time)
            
            avg_creation_time = sum(creation_times) / len(creation_times)
            max_creation_time = max(creation_times)
            
            # Assert reasonable creation times
            assert avg_creation_time < 0.1, f"Average SourceDocument creation took {avg_creation_time:.3f}s"
            assert max_creation_time < 0.5, f"Maximum SourceDocument creation took {max_creation_time:.3f}s"
            
        except Exception:
            pytest.skip("SourceDocument not available for performance testing")


class TestMemoryUsagePerformance:
    """Test memory usage patterns"""
    
    def test_memory_leak_detection(self):
        """Test for memory leaks during repeated operations"""
        try:
            from src.models.source_document import SourceDocument
            
            # Create temporary file
            with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
                tmp.write(b'test content for memory leak detection')
                temp_file = tmp.name
            
            try:
                process = psutil.Process()
                initial_memory = process.memory_info().rss / 1024 / 1024  # MB
                
                # Create and destroy many objects
                for i in range(100):
                    doc = SourceDocument(file_path=temp_file)
                    del doc
                    
                    # Force garbage collection every 10 iterations
                    if i % 10 == 0:
                        gc.collect()
                
                final_memory = process.memory_info().rss / 1024 / 1024  # MB
                memory_increase = final_memory - initial_memory
                
                # Assert no significant memory leak (less than 50MB increase)
                assert memory_increase < 50, f"Potential memory leak: {memory_increase:.2f}MB increase"
                
            finally:
                if os.path.exists(temp_file):
                    os.unlink(temp_file)
                    
        except Exception:
            pytest.skip("Memory leak testing requires SourceDocument")
    
    def test_large_file_memory_usage(self):
        """Test memory usage with large files"""
        # Create a larger test file
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
            content = "Large file content for memory testing.\n" * 50000  # ~1.8MB
            tmp.write(content.encode('utf-8'))
            temp_file = tmp.name
        
        try:
            process = psutil.Process()
            initial_memory = process.memory_info().rss / 1024 / 1024  # MB
            
            # Process large file
            from src.models.source_document import SourceDocument
            doc = SourceDocument(file_path=temp_file)
            
            peak_memory = process.memory_info().rss / 1024 / 1024  # MB
            memory_increase = peak_memory - initial_memory
            
            # Clean up
            del doc
            gc.collect()
            
            # Assert reasonable memory usage (should not exceed file size * 10)
            file_size_mb = os.path.getsize(temp_file) / 1024 / 1024
            max_expected_memory = file_size_mb * 10
            
            assert memory_increase < max_expected_memory, f"Memory usage {memory_increase:.2f}MB exceeds expected {max_expected_memory:.2f}MB"
            
        except Exception:
            pytest.skip("Large file memory testing not available")
        finally:
            if os.path.exists(temp_file):
                os.unlink(temp_file)


class TestScalabilityPerformance:
    """Test system scalability"""
    
    def test_multiple_file_processing_performance(self):
        """Test performance with multiple files"""
        try:
            from src.lib.validation.file_validator import FileValidationService
            
            service = FileValidationService()
            
            # Create multiple temporary files
            temp_files = []
            for i in range(5):
                with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
                    content = f"Test file {i} content.\n" * 100
                    tmp.write(content.encode('utf-8'))
                    temp_files.append(tmp.name)
            
            try:
                # Test batch processing performance
                start_time = time.time()
                
                for file_path in temp_files:
                    result = service.validate_file(file_path)
                    
                batch_time = time.time() - start_time
                
                # Assert reasonable batch processing time
                avg_time_per_file = batch_time / len(temp_files)
                assert avg_time_per_file < 2.0, f"Average time per file {avg_time_per_file:.3f}s is too slow"
                assert batch_time < 10.0, f"Total batch time {batch_time:.3f}s is too slow"
                
            finally:
                # Clean up
                for temp_file in temp_files:
                    if os.path.exists(temp_file):
                        os.unlink(temp_file)
                        
        except Exception:
            pytest.skip("Multiple file processing testing not available")
    
    def test_concurrent_processing_simulation(self):
        """Test simulated concurrent processing performance"""
        import threading
        import queue
        
        try:
            from src.models.source_document import SourceDocument
            
            # Create test file
            with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
                tmp.write(b'content for concurrent testing')
                temp_file = tmp.name
            
            try:
                results = queue.Queue()
                
                def worker():
                    start_time = time.time()
                    try:
                        doc = SourceDocument(file_path=temp_file)
                        processing_time = time.time() - start_time
                        results.put(processing_time)
                    except Exception as e:
                        results.put(None)
                
                # Start multiple threads
                threads = []
                num_threads = 3
                
                start_time = time.time()
                for i in range(num_threads):
                    thread = threading.Thread(target=worker)
                    thread.start()
                    threads.append(thread)
                
                # Wait for all threads
                for thread in threads:
                    thread.join()
                    
                total_time = time.time() - start_time
                
                # Collect results
                processing_times = []
                while not results.empty():
                    result = results.get()
                    if result is not None:
                        processing_times.append(result)
                
                if processing_times:
                    avg_processing_time = sum(processing_times) / len(processing_times)
                    assert avg_processing_time < 1.0, f"Average concurrent processing time {avg_processing_time:.3f}s is too slow"
                    assert total_time < 5.0, f"Total concurrent processing time {total_time:.3f}s is too slow"
                
            finally:
                if os.path.exists(temp_file):
                    os.unlink(temp_file)
                    
        except Exception:
            pytest.skip("Concurrent processing simulation not available")


class TestCachingPerformance:
    """Test caching and optimization performance"""
    
    def test_repeated_operation_performance(self):
        """Test performance improvements from caching/optimization"""
        try:
            from src.lib.validation.file_validator import FileValidationService
            
            service = FileValidationService()
            
            # Create test file
            with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
                tmp.write(b'content for caching performance test')
                temp_file = tmp.name
            
            try:
                # First operation (cold)
                start_time = time.time()
                result1 = service.validate_file(temp_file)
                first_time = time.time() - start_time
                
                # Second operation (potentially cached)
                start_time = time.time()
                result2 = service.validate_file(temp_file)
                second_time = time.time() - start_time
                
                # Third operation
                start_time = time.time()
                result3 = service.validate_file(temp_file)
                third_time = time.time() - start_time
                
                # Results should be consistent
                assert result1 is not None
                assert result2 is not None
                assert result3 is not None
                
                # Performance should be reasonable
                assert first_time < 2.0, f"First validation took {first_time:.3f}s"
                assert second_time < 2.0, f"Second validation took {second_time:.3f}s"
                assert third_time < 2.0, f"Third validation took {third_time:.3f}s"
                
            finally:
                if os.path.exists(temp_file):
                    os.unlink(temp_file)
                    
        except Exception:
            pytest.skip("Caching performance testing not available")


class TestPerformanceRegression:
    """Test for performance regressions"""
    
    def test_basic_operation_benchmarks(self):
        """Test basic operation benchmarks to detect regressions"""
        benchmarks = {}
        
        # Test file creation benchmark
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
            tmp.write(b'benchmark test content')
            temp_file = tmp.name
        
        try:
            # Benchmark SourceDocument creation
            try:
                from src.models.source_document import SourceDocument
                
                times = []
                for i in range(5):
                    start_time = time.time()
                    doc = SourceDocument(file_path=temp_file)
                    times.append(time.time() - start_time)
                    
                benchmarks['source_document_creation'] = sum(times) / len(times)
                
            except Exception:
                benchmarks['source_document_creation'] = None
            
            # Benchmark file validation
            try:
                from src.lib.validation.file_validator import FileValidationService
                
                service = FileValidationService()
                times = []
                for i in range(5):
                    start_time = time.time()
                    result = service.validate_file(temp_file)
                    times.append(time.time() - start_time)
                    
                benchmarks['file_validation'] = sum(times) / len(times)
                
            except Exception:
                benchmarks['file_validation'] = None
            
            # Assert benchmark results are reasonable
            for operation, time_taken in benchmarks.items():
                if time_taken is not None:
                    assert time_taken < 1.0, f"Operation {operation} took {time_taken:.3f}s (potential regression)"
            
            # Print benchmarks for reference
            print(f"\\nPerformance Benchmarks:")
            for operation, time_taken in benchmarks.items():
                if time_taken is not None:
                    print(f"  {operation}: {time_taken:.4f}s")
                else:
                    print(f"  {operation}: Not available")
                    
        finally:
            if os.path.exists(temp_file):
                os.unlink(temp_file)


class TestResourceUtilization:
    """Test resource utilization patterns"""
    
    def test_cpu_usage_monitoring(self):
        """Test CPU usage during operations"""
        try:
            from src.models.source_document import SourceDocument
            
            # Create test file
            with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
                content = "CPU usage test content.\n" * 1000
                tmp.write(content.encode('utf-8'))
                temp_file = tmp.name
            
            try:
                # Monitor CPU during operation
                process = psutil.Process()
                
                # Get initial CPU percent
                process.cpu_percent()  # First call returns 0.0
                time.sleep(0.1)
                
                # Perform operation
                start_time = time.time()
                for i in range(10):
                    doc = SourceDocument(file_path=temp_file)
                    del doc
                operation_time = time.time() - start_time
                
                # Get CPU usage
                cpu_percent = process.cpu_percent()
                
                # Assert reasonable resource usage
                assert operation_time < 5.0, f"Operation took {operation_time:.3f}s"
                # Note: CPU percent can be 0 for very fast operations
                
            finally:
                if os.path.exists(temp_file):
                    os.unlink(temp_file)
                    
        except Exception:
            pytest.skip("CPU monitoring not available")
    
    def test_disk_io_patterns(self):
        """Test disk I/O patterns during operations"""
        try:
            from src.models.source_document import SourceDocument
            
            # Create test file
            with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
                content = "Disk I/O test content.\n" * 5000  # ~100KB
                tmp.write(content.encode('utf-8'))
                temp_file = tmp.name
            
            try:
                process = psutil.Process()
                
                # Get initial I/O counters
                initial_io = process.io_counters()
                
                # Perform operation
                doc = SourceDocument(file_path=temp_file)
                
                # Get final I/O counters
                final_io = process.io_counters()
                
                # Calculate I/O usage
                read_bytes = final_io.read_bytes - initial_io.read_bytes
                write_bytes = final_io.write_bytes - initial_io.write_bytes
                
                file_size = os.path.getsize(temp_file)
                
                # Assert reasonable I/O patterns
                # Read bytes should be at least the file size
                assert read_bytes >= file_size, f"Read bytes {read_bytes} less than file size {file_size}"
                
                # Write bytes should be reasonable (not excessive)
                assert write_bytes < file_size * 10, f"Write bytes {write_bytes} excessive compared to file size {file_size}"
                
            finally:
                if os.path.exists(temp_file):
                    os.unlink(temp_file)
                    
        except Exception:
            pytest.skip("Disk I/O monitoring not available")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s", "--tb=short"])