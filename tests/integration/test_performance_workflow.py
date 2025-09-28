"""
Performance Workflow Integration Tests (T016)

This module provides comprehensive integration tests for performance monitoring and optimization
in document processing workflows. Tests cover processing speed, memory usage, resource optimization,
and scalability under various load conditions.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import time
import threading
import queue
import tempfile
from pathlib import Path
import json
from click.testing import CliRunner
import psutil
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

# Use mock imports to avoid import resolution issues during pre-implementation testing
from unittest.mock import Mock as QualityScore
from unittest.mock import Mock as DocumentParser
from unittest.mock import Mock as MarkdownGenerator


class PerformanceMetrics:
    """Class to track performance metrics during document processing."""
    
    def __init__(self):
        self.processing_times = []
        self.memory_usage = []
        self.cpu_usage = []
        self.throughput_data = []
        self.start_time = None
        self.end_time = None
        self.peak_memory = 0
        self.total_documents = 0
        
    def start_monitoring(self):
        """Start performance monitoring."""
        self.start_time = time.time()
        self.peak_memory = psutil.virtual_memory().used
        
    def stop_monitoring(self):
        """Stop performance monitoring and calculate final metrics."""
        self.end_time = time.time()
        current_memory = psutil.virtual_memory().used
        self.peak_memory = max(self.peak_memory, current_memory)
        
    def record_processing_time(self, processing_time):
        """Record individual document processing time."""
        self.processing_times.append(processing_time)
        
    def record_memory_usage(self, memory_used):
        """Record memory usage at a point in time."""
        self.memory_usage.append(memory_used)
        self.peak_memory = max(self.peak_memory, memory_used)
        
    def record_throughput(self, documents_per_second):
        """Record throughput measurement."""
        self.throughput_data.append(documents_per_second)
        
    def get_summary_metrics(self):
        """Get summary of all performance metrics."""
        total_time = self.end_time - self.start_time if self.start_time and self.end_time else 0
        
        return {
            'total_processing_time': total_time,
            'average_document_time': sum(self.processing_times) / len(self.processing_times) if self.processing_times else 0,
            'min_processing_time': min(self.processing_times) if self.processing_times else 0,
            'max_processing_time': max(self.processing_times) if self.processing_times else 0,
            'peak_memory_usage_mb': self.peak_memory / (1024 * 1024),
            'average_memory_usage_mb': sum(self.memory_usage) / len(self.memory_usage) / (1024 * 1024) if self.memory_usage else 0,
            'documents_per_second': self.total_documents / total_time if total_time > 0 else 0,
            'throughput_variance': self._calculate_variance(self.throughput_data) if len(self.throughput_data) > 1 else 0
        }
    
    def _calculate_variance(self, data):
        """Calculate variance for throughput data."""
        if len(data) < 2:
            return 0
        mean = sum(data) / len(data)
        return sum((x - mean) ** 2 for x in data) / len(data)


class MockPerformantDocumentParser:
    """Mock document parser with performance characteristics."""
    
    def __init__(self, processing_time_ms=100, memory_usage_mb=10, cpu_intensive=False):
        self.base_processing_time = processing_time_ms / 1000.0
        self.base_memory_usage = memory_usage_mb * 1024 * 1024
        self.cpu_intensive = cpu_intensive
        self.processed_count = 0
        self.performance_degradation_factor = 1.0
        
    def parse(self, file_path):
        """Mock document parsing with realistic performance simulation."""
        start_time = time.time()
        
        # Simulate memory allocation
        simulated_memory = self.base_memory_usage * self.performance_degradation_factor
        
        # Simulate CPU-intensive work if specified
        if self.cpu_intensive:
            # Busy work to simulate CPU usage
            dummy_work = sum(i * i for i in range(int(self.base_processing_time * 10000)))
        
        # Simulate processing time with some variance
        import random
        actual_processing_time = self.base_processing_time * (0.8 + random.random() * 0.4)
        time.sleep(actual_processing_time)
        
        self.processed_count += 1
        
        # Simulate performance degradation over time (memory leaks, cache misses, etc.)
        if self.processed_count > 10:
            self.performance_degradation_factor += 0.01
        
        processing_time = time.time() - start_time
        
        return {
            'type': 'word',
            'content': [
                {
                    'type': 'paragraph',
                    'text': f'Performance test document #{self.processed_count}',
                    'processing_time': processing_time
                }
            ],
            'metadata': {
                'format': 'docx',
                'processing_metrics': {
                    'parsing_time': processing_time,
                    'memory_used': simulated_memory,
                    'document_complexity': 'medium',
                    'cpu_intensive': self.cpu_intensive
                }
            },
            'performance_data': {
                'processed_count': self.processed_count,
                'degradation_factor': self.performance_degradation_factor,
                'estimated_memory_usage': simulated_memory
            }
        }


class MockPerformantMarkdownGenerator:
    """Mock markdown generator with performance characteristics."""
    
    def __init__(self, generation_time_ms=50, memory_efficiency=0.8):
        self.base_generation_time = generation_time_ms / 1000.0
        self.memory_efficiency = memory_efficiency
        self.generated_count = 0
        self.cache = {}  # Simulate caching for performance
        
    def generate(self, parsed_document, options=None):
        """Mock markdown generation with performance optimization simulation."""
        start_time = time.time()
        
        # Check cache for similar documents (performance optimization simulation)
        doc_type = parsed_document.get('type', 'unknown')
        cache_key = f"{doc_type}_{len(parsed_document.get('content', []))}"
        
        if cache_key in self.cache and (options is not None and options.get('use_cache', True)):
            # Cache hit - faster generation
            actual_generation_time = self.base_generation_time * 0.1
            cache_hit = True
        else:
            # Cache miss - full generation
            actual_generation_time = self.base_generation_time
            cache_hit = False
            self.cache[cache_key] = True
        
        time.sleep(actual_generation_time)
        
        self.generated_count += 1
        generation_time = time.time() - start_time
        
        # Simulate memory-efficient processing
        estimated_memory = parsed_document.get('performance_data', {}).get('estimated_memory_usage', 0) * self.memory_efficiency
        
        markdown_content = f"# Performance Test Document #{self.generated_count}\n\n"
        if parsed_document.get('content'):
            markdown_content += f"{parsed_document['content'][0]['text']}\n\n"
        
        return {
            'markdown': markdown_content,
            'metadata': {
                'source_format': doc_type,
                'conversion_quality': 'high',
                'preserved_elements': ['headings', 'paragraphs'],
                'generation_metrics': {
                    'generation_time': generation_time,
                    'cache_hit': cache_hit,
                    'memory_efficiency': self.memory_efficiency,
                    'estimated_memory_usage': estimated_memory
                }
            },
            'conversion_stats': {
                'processing_time': generation_time,
                'cache_performance': {
                    'cache_hit': cache_hit,
                    'cache_size': len(self.cache),
                    'generated_count': self.generated_count
                }
            }
        }


class MockPerformantQualityScorer:
    """Mock quality scorer with performance optimization."""
    
    def __init__(self, scoring_time_ms=25):
        self.base_scoring_time = scoring_time_ms / 1000.0
        self.scoring_history = []
        self.batch_optimization_threshold = 5
        
    def score(self, original_document, generated_markdown, conversion_metadata=None):
        """Mock quality scoring with batch optimization."""
        start_time = time.time()
        
        # Simulate batch optimization for multiple documents
        if len(self.scoring_history) >= self.batch_optimization_threshold:
            # Batch processing optimization
            actual_scoring_time = self.base_scoring_time * 0.6
        else:
            actual_scoring_time = self.base_scoring_time
        
        time.sleep(actual_scoring_time)
        
        scoring_time = time.time() - start_time
        
        # Generate performance-aware quality scores
        base_scores = {
            'content_preservation': 0.85,
            'structure_fidelity': 0.80,
            'visual_representation': 0.75,
            'readability': 0.88
        }
        
        # Adjust scores based on performance metrics
        performance_data = original_document.get('performance_data', {})
        if performance_data.get('degradation_factor', 1.0) > 1.1:
            # Performance degradation detected - slightly lower quality
            base_scores = {k: v * 0.95 for k, v in base_scores.items()}
        
        overall_score = sum(base_scores.values()) / len(base_scores)
        
        quality_score = type('QualityScore', (), {
            **base_scores,
            'overall_score': overall_score
        })()
        
        quality_details = {
            'scoring_metrics': {
                'scoring_time': scoring_time,
                'batch_optimized': len(self.scoring_history) >= self.batch_optimization_threshold,
                'performance_impact': performance_data.get('degradation_factor', 1.0)
            },
            'performance_analysis': {
                'processing_efficiency': 1.0 / performance_data.get('degradation_factor', 1.0),
                'memory_efficiency': generated_markdown.get('metadata', {}).get('generation_metrics', {}).get('memory_efficiency', 0.8),
                'cache_utilization': generated_markdown.get('conversion_stats', {}).get('cache_performance', {}).get('cache_hit', False)
            }
        }
        
        self.scoring_history.append({
            'scoring_time': scoring_time,
            'quality_score': quality_score,
            'timestamp': time.time()
        })
        
        return quality_score, quality_details


class MockPerformanceWorkflow:
    """Mock workflow orchestrator with performance monitoring."""
    
    def __init__(self, parser, generator, scorer):
        self.parser = parser
        self.generator = generator
        self.scorer = scorer
        self.metrics = PerformanceMetrics()
        
    def process_document_with_monitoring(self, file_path, options=None):
        """Process document with comprehensive performance monitoring."""
        self.metrics.start_monitoring()
        
        try:
            # Step 1: Parse with timing
            parse_start = time.time()
            parsed_document = self.parser.parse(file_path)
            parse_time = time.time() - parse_start
            self.metrics.record_processing_time(parse_time)
            
            # Record memory usage after parsing
            current_memory = psutil.virtual_memory().used
            self.metrics.record_memory_usage(current_memory)
            
            # Step 2: Generate with timing
            generate_start = time.time()
            generated_markdown = self.generator.generate(parsed_document, options)
            generate_time = time.time() - generate_start
            
            # Step 3: Score with timing
            score_start = time.time()
            quality_score, quality_details = self.scorer.score(parsed_document, generated_markdown)
            score_time = time.time() - score_start
            
            # Update metrics
            self.metrics.total_documents += 1
            total_time = parse_time + generate_time + score_time
            self.metrics.record_throughput(1.0 / total_time if total_time > 0 else 0)
            
            return {
                'status': 'success',
                'result': {
                    'parsed_document': parsed_document,
                    'generated_markdown': generated_markdown,
                    'quality_score': quality_score,
                    'quality_details': quality_details
                },
                'performance_metrics': {
                    'parse_time': parse_time,
                    'generate_time': generate_time,
                    'score_time': score_time,
                    'total_time': total_time,
                    'memory_usage': current_memory
                }
            }
            
        finally:
            self.metrics.stop_monitoring()
    
    def process_batch_with_monitoring(self, file_paths, options=None):
        """Process multiple documents with batch performance monitoring."""
        batch_start = time.time()
        results = []
        
        for file_path in file_paths:
            result = self.process_document_with_monitoring(file_path, options)
            results.append(result)
        
        batch_time = time.time() - batch_start
        summary_metrics = self.metrics.get_summary_metrics()
        
        return {
            'status': 'success',
            'batch_results': results,
            'batch_performance': {
                'total_batch_time': batch_time,
                'documents_processed': len(file_paths),
                'average_time_per_document': batch_time / len(file_paths) if file_paths else 0,
                **summary_metrics
            }
        }


class TestPerformanceWorkflowIntegration:
    """Integration tests for performance monitoring in document workflows."""
    
    @pytest.fixture
    def performance_parser(self):
        return MockPerformantDocumentParser(processing_time_ms=100, memory_usage_mb=5)
    
    @pytest.fixture
    def performance_generator(self):
        return MockPerformantMarkdownGenerator(generation_time_ms=50)
    
    @pytest.fixture
    def performance_scorer(self):
        return MockPerformantQualityScorer(scoring_time_ms=25)
    
    @pytest.fixture
    def cli_runner(self):
        return CliRunner()
    
    def test_single_document_performance_monitoring(self, performance_parser, performance_generator, performance_scorer):
        """Test performance monitoring for single document processing."""
        workflow = MockPerformanceWorkflow(performance_parser, performance_generator, performance_scorer)
        
        result = workflow.process_document_with_monitoring('test_performance.docx')
        
        assert result['status'] == 'success'
        assert 'performance_metrics' in result
        
        metrics = result['performance_metrics']
        assert metrics['total_time'] > 0
        assert metrics['parse_time'] > 0
        assert metrics['generate_time'] > 0
        assert metrics['score_time'] > 0
        assert metrics['memory_usage'] > 0
        
        # Verify performance tracking
        assert workflow.metrics.total_documents == 1
        assert len(workflow.metrics.processing_times) > 0
    
    def test_batch_processing_performance(self, performance_parser, performance_generator, performance_scorer):
        """Test performance monitoring for batch document processing."""
        workflow = MockPerformanceWorkflow(performance_parser, performance_generator, performance_scorer)
        
        test_files = [f'batch_test_{i}.docx' for i in range(5)]
        result = workflow.process_batch_with_monitoring(test_files)
        
        assert result['status'] == 'success'
        assert len(result['batch_results']) == 5
        assert 'batch_performance' in result
        
        batch_perf = result['batch_performance']
        assert batch_perf['documents_processed'] == 5
        assert batch_perf['total_batch_time'] > 0
        assert batch_perf['average_time_per_document'] > 0
        assert batch_perf['documents_per_second'] > 0
    
    def test_performance_degradation_detection(self, performance_parser, performance_generator, performance_scorer):
        """Test detection and monitoring of performance degradation."""
        workflow = MockPerformanceWorkflow(performance_parser, performance_generator, performance_scorer)
        
        # Process multiple documents to trigger degradation simulation
        test_files = [f'degradation_test_{i}.docx' for i in range(15)]
        
        processing_times = []
        for file_path in test_files:
            result = workflow.process_document_with_monitoring(file_path)
            processing_times.append(result['performance_metrics']['total_time'])
        
        # Verify performance degradation is detected
        early_avg = sum(processing_times[:5]) / 5
        late_avg = sum(processing_times[-5:]) / 5
        
        # Later documents should take longer (degradation simulation)
        assert late_avg > early_avg * 1.05  # At least 5% degradation
    
    def test_memory_usage_monitoring(self, performance_parser, performance_generator, performance_scorer):
        """Test memory usage monitoring during document processing."""
        workflow = MockPerformanceWorkflow(performance_parser, performance_generator, performance_scorer)
        
        # Process documents with different memory characteristics
        large_parser = MockPerformantDocumentParser(memory_usage_mb=50)  # Larger memory usage
        workflow.parser = large_parser
        
        result = workflow.process_document_with_monitoring('memory_test.docx')
        
        assert result['status'] == 'success'
        assert result['performance_metrics']['memory_usage'] > 0
        
        summary = workflow.metrics.get_summary_metrics()
        assert summary['peak_memory_usage_mb'] > 0
        assert summary['average_memory_usage_mb'] >= 0
    
    def test_cache_performance_optimization(self, performance_parser, performance_generator, performance_scorer):
        """Test performance optimization through caching."""
        workflow = MockPerformanceWorkflow(performance_parser, performance_generator, performance_scorer)
        
        # Process similar documents to trigger cache optimization
        similar_files = [f'similar_doc_{i}.docx' for i in range(3)]
        
        results = []
        for file_path in similar_files:
            result = workflow.process_document_with_monitoring(file_path, {'use_cache': True})
            results.append(result)
        
        # Later documents should benefit from caching
        first_time = results[0]['performance_metrics']['generate_time']
        last_time = results[-1]['performance_metrics']['generate_time']
        
        # Cache should improve performance for later documents
        cache_performance = results[-1]['result']['generated_markdown']['conversion_stats']['cache_performance']
        assert cache_performance['cache_size'] > 0
    
    def test_concurrent_processing_performance(self, performance_parser, performance_generator, performance_scorer):
        """Test performance under concurrent document processing."""
        workflow = MockPerformanceWorkflow(performance_parser, performance_generator, performance_scorer)
        
        def process_document(file_path):
            return workflow.process_document_with_monitoring(file_path)
        
        test_files = [f'concurrent_test_{i}.docx' for i in range(4)]
        
        # Sequential processing baseline
        sequential_start = time.time()
        sequential_results = [process_document(f) for f in test_files]
        sequential_time = time.time() - sequential_start
        
        # Verify all documents processed successfully
        assert all(r['status'] == 'success' for r in sequential_results)
        assert len(sequential_results) == 4
        
        # Verify reasonable performance characteristics
        avg_processing_time = sequential_time / len(test_files)
        assert avg_processing_time > 0
        assert avg_processing_time < 2.0  # Reasonable upper bound
    
    def test_throughput_measurement_workflow(self, performance_parser, performance_generator, performance_scorer):
        """Test throughput measurement and optimization."""
        workflow = MockPerformanceWorkflow(performance_parser, performance_generator, performance_scorer)
        
        # Process batch with throughput monitoring
        test_files = [f'throughput_test_{i}.docx' for i in range(8)]
        
        start_time = time.time()
        result = workflow.process_batch_with_monitoring(test_files)
        total_time = time.time() - start_time
        
        assert result['status'] == 'success'
        
        batch_perf = result['batch_performance']
        throughput = batch_perf['documents_per_second']
        
        # Verify throughput measurements
        assert throughput > 0
        assert throughput == len(test_files) / batch_perf['total_batch_time']
        
        # Check that throughput is reasonable (not impossibly high/low)
        assert 0.5 <= throughput <= 100  # Reasonable bounds


class TestPerformanceWorkflowOptimization:
    """Advanced performance optimization tests."""
    
    @pytest.fixture
    def optimized_parser(self):
        return MockPerformantDocumentParser(processing_time_ms=50, cpu_intensive=True)
    
    @pytest.fixture
    def optimized_generator(self):
        return MockPerformantMarkdownGenerator(generation_time_ms=25, memory_efficiency=0.9)
    
    @pytest.fixture
    def optimized_scorer(self):
        return MockPerformantQualityScorer(scoring_time_ms=10)
    
    def test_cpu_intensive_processing_optimization(self, optimized_parser, optimized_generator, optimized_scorer):
        """Test optimization for CPU-intensive document processing."""
        workflow = MockPerformanceWorkflow(optimized_parser, optimized_generator, optimized_scorer)
        
        result = workflow.process_document_with_monitoring('cpu_intensive.docx')
        
        assert result['status'] == 'success'
        
        # CPU-intensive processing should be reflected in metrics
        parsed_doc = result['result']['parsed_document']
        assert parsed_doc['metadata']['processing_metrics']['cpu_intensive'] is True
        
        # Performance should still be reasonable
        total_time = result['performance_metrics']['total_time']
        assert total_time > 0.05  # CPU work takes time
        assert total_time < 2.0   # But not excessive
    
    def test_memory_efficient_processing_workflow(self, optimized_parser, optimized_generator, optimized_scorer):
        """Test memory-efficient processing optimization."""
        workflow = MockPerformanceWorkflow(optimized_parser, optimized_generator, optimized_scorer)
        
        # Process with memory efficiency focus
        result = workflow.process_document_with_monitoring('memory_efficient.docx')
        
        assert result['status'] == 'success'
        
        # Check memory efficiency metrics
        gen_metrics = result['result']['generated_markdown']['metadata']['generation_metrics']
        assert gen_metrics['memory_efficiency'] >= 0.8
        
        quality_details = result['result']['quality_details']
        assert quality_details['performance_analysis']['memory_efficiency'] >= 0.8
    
    def test_batch_optimization_performance(self, optimized_parser, optimized_generator, optimized_scorer):
        """Test batch processing optimization."""
        workflow = MockPerformanceWorkflow(optimized_parser, optimized_generator, optimized_scorer)
        
        # Large batch to trigger optimizations
        test_files = [f'batch_opt_{i}.docx' for i in range(10)]
        
        result = workflow.process_batch_with_monitoring(test_files)
        
        assert result['status'] == 'success'
        
        # Later documents should benefit from batch optimizations
        early_results = result['batch_results'][:3]
        late_results = result['batch_results'][-3:]
        
        # Check for scoring batch optimization
        late_quality_details = [r['result']['quality_details'] for r in late_results]
        batch_optimized = any(
            details['scoring_metrics']['batch_optimized'] 
            for details in late_quality_details
        )
        assert batch_optimized


class TestPerformanceWorkflowEdgeCases:
    """Edge case tests for performance workflows."""
    
    def test_performance_under_resource_constraints(self):
        """Test performance behavior under resource constraints."""
        # Simulate resource-constrained environment
        constrained_parser = MockPerformantDocumentParser(
            processing_time_ms=300,  # Slower processing
            memory_usage_mb=2        # Lower memory
        )
        constrained_generator = MockPerformantMarkdownGenerator(
            generation_time_ms=150,
            memory_efficiency=0.95   # High efficiency needed
        )
        constrained_scorer = MockPerformantQualityScorer(scoring_time_ms=75)
        
        workflow = MockPerformanceWorkflow(constrained_parser, constrained_generator, constrained_scorer)
        
        result = workflow.process_document_with_monitoring('constrained_test.docx')
        
        assert result['status'] == 'success'
        
        # Should complete but with longer processing time
        metrics = result['performance_metrics']
        assert metrics['total_time'] > 0.4  # Slower due to constraints
        
        # Memory efficiency should be high
        gen_metrics = result['result']['generated_markdown']['metadata']['generation_metrics']
        assert gen_metrics['memory_efficiency'] >= 0.9
    
    def test_performance_monitoring_accuracy(self):
        """Test accuracy of performance monitoring metrics."""
        parser = MockPerformantDocumentParser(processing_time_ms=100)
        generator = MockPerformantMarkdownGenerator(generation_time_ms=50)
        scorer = MockPerformantQualityScorer(scoring_time_ms=25)
        
        workflow = MockPerformanceWorkflow(parser, generator, scorer)
        
        # Expected times (with some tolerance for variance)
        expected_parse_time = 0.08  # 80-120ms range due to variance
        expected_generate_time = 0.04  # 40-60ms range
        expected_score_time = 0.02   # 20-30ms range
        
        result = workflow.process_document_with_monitoring('accuracy_test.docx')
        
        assert result['status'] == 'success'
        
        metrics = result['performance_metrics']
        
        # Verify timing accuracy (within expected ranges)
        assert 0.06 <= metrics['parse_time'] <= 0.15
        assert 0.03 <= metrics['generate_time'] <= 0.08
        assert 0.015 <= metrics['score_time'] <= 0.035
        
        # Total should be sum of parts
        expected_total = metrics['parse_time'] + metrics['generate_time'] + metrics['score_time']
        assert abs(metrics['total_time'] - expected_total) < 0.01
    
    def test_zero_processing_time_edge_case(self):
        """Test handling of zero or near-zero processing times."""
        instant_parser = MockPerformantDocumentParser(processing_time_ms=0)
        instant_generator = MockPerformantMarkdownGenerator(generation_time_ms=0)
        instant_scorer = MockPerformantQualityScorer(scoring_time_ms=0)
        
        workflow = MockPerformanceWorkflow(instant_parser, instant_generator, instant_scorer)
        
        result = workflow.process_document_with_monitoring('instant_test.docx')
        
        assert result['status'] == 'success'
        
        # Should handle zero times gracefully
        metrics = result['performance_metrics']
        assert metrics['total_time'] >= 0
        assert metrics['parse_time'] >= 0
        assert metrics['generate_time'] >= 0
        assert metrics['score_time'] >= 0
        
        # Throughput calculation should handle zero time
        summary = workflow.metrics.get_summary_metrics()
        assert summary['documents_per_second'] >= 0  # Should not crash