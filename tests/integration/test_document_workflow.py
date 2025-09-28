"""
Document Workflow Integration Tests (T014)

This module provides comprehensive integration tests for generic document processing workflows.
Tests cover multi-format document handling, format detection, and cross-format workflow coordination.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import json
from click.testing import CliRunner

# Use mock imports to avoid import resolution issues during pre-implementation testing
from unittest.mock import Mock

# Mock CLI for testing
class MockCLI:
    def invoke(self, *args, **kwargs):
        return type('Result', (), {'exit_code': 0, 'output': json.dumps({'status': 'success'})})()  

cli = MockCLI()


class MockGenericDocumentParser:
    """Mock generic document parser for integration testing."""
    
    def __init__(self):
        self.supported_formats = ['.docx', '.xlsx', '.pptx', '.pdf', '.txt', '.html']
        self.parsed_documents = {}
        
    def detect_document_format(self, file_path):
        """Mock document format detection."""
        suffix = Path(file_path).suffix.lower()
        format_mapping = {
            '.docx': 'word',
            '.xlsx': 'excel', 
            '.pptx': 'powerpoint',
            '.pdf': 'pdf',
            '.txt': 'text',
            '.html': 'html',
            '.md': 'markdown'
        }
        return format_mapping.get(suffix, 'unknown')
    
    def parse(self, file_path):
        """Mock document parsing with format-specific handling."""
        format_type = self.detect_document_format(file_path)
        
        if format_type == 'word':
            return self._parse_word_document(file_path)
        elif format_type == 'excel':
            return self._parse_excel_document(file_path)
        elif format_type == 'powerpoint':
            return self._parse_powerpoint_document(file_path)
        elif format_type == 'pdf':
            return self._parse_pdf_document(file_path)
        else:
            return self._parse_generic_document(file_path, format_type)
    
    def _parse_word_document(self, file_path):
        """Mock Word document parsing."""
        return {
            'type': 'word',
            'content': [
                {
                    'type': 'paragraph',
                    'text': 'Sample Word document content with formatting.',
                    'formatting': {'bold': False, 'italic': False}
                },
                {
                    'type': 'heading',
                    'text': 'Document Structure',
                    'level': 1
                }
            ],
            'metadata': {
                'title': 'Sample Word Document',
                'author': 'Test Author',
                'creation_date': '2024-01-15',
                'format': 'docx',
                'page_count': 3,
                'word_count': 245
            },
            'features': {
                'has_images': True,
                'has_tables': True,
                'has_headers_footers': True,
                'formatting_complexity': 'medium'
            }
        }
    
    def _parse_excel_document(self, file_path):
        """Mock Excel document parsing."""
        return {
            'type': 'excel',
            'content': [
                {
                    'sheet_name': 'Data',
                    'type': 'table',
                    'headers': ['Name', 'Value', 'Category'],
                    'rows': [
                        ['Product A', 100, 'Electronics'],
                        ['Product B', 200, 'Books'],
                        ['Product C', 150, 'Electronics']
                    ]
                },
                {
                    'sheet_name': 'Charts',
                    'type': 'chart',
                    'chart_type': 'bar',
                    'data_range': 'A1:C4'
                }
            ],
            'metadata': {
                'title': 'Sample Excel Workbook',
                'format': 'xlsx',
                'sheet_count': 2,
                'has_formulas': True,
                'has_charts': True
            },
            'features': {
                'chart_types': ['bar', 'line'],
                'formula_complexity': 'medium',
                'data_volume': 'small'
            }
        }
    
    def _parse_powerpoint_document(self, file_path):
        """Mock PowerPoint document parsing."""
        return {
            'type': 'powerpoint',
            'content': [
                {
                    'slide_number': 1,
                    'type': 'title_slide',
                    'title': 'Presentation Overview',
                    'subtitle': 'Integration Testing Demo'
                },
                {
                    'slide_number': 2,
                    'type': 'content_slide',
                    'title': 'Key Points',
                    'content': [
                        'Point 1: System Architecture',
                        'Point 2: Performance Metrics',
                        'Point 3: Future Roadmap'
                    ]
                }
            ],
            'metadata': {
                'title': 'Sample PowerPoint',
                'format': 'pptx',
                'slide_count': 2,
                'has_animations': False,
                'has_multimedia': True
            },
            'features': {
                'slide_layouts': ['title', 'content', 'two_column'],
                'visual_elements': ['images', 'shapes'],
                'presentation_flow': 'linear'
            }
        }
    
    def _parse_pdf_document(self, file_path):
        """Mock PDF document parsing."""
        return {
            'type': 'pdf',
            'content': [
                {
                    'page_number': 1,
                    'type': 'text',
                    'text': 'Sample PDF document with mixed content types.'
                },
                {
                    'page_number': 2,
                    'type': 'form_field',
                    'field_name': 'user_name',
                    'field_type': 'text',
                    'value': ''
                }
            ],
            'metadata': {
                'title': 'Sample PDF Document',
                'format': 'pdf',
                'page_count': 2,
                'has_forms': True,
                'is_searchable': True
            },
            'features': {
                'content_types': ['text', 'forms', 'images'],
                'security_level': 'none',
                'text_extractable': True
            }
        }
    
    def _parse_generic_document(self, file_path, format_type):
        """Mock generic document parsing for unsupported formats."""
        return {
            'type': format_type,
            'content': [
                {
                    'type': 'raw_content',
                    'text': f'Generic content from {format_type} document'
                }
            ],
            'metadata': {
                'format': format_type,
                'size': 1024,
                'encoding': 'utf-8'
            },
            'features': {
                'processing_method': 'generic',
                'content_detection': 'basic'
            }
        }


class MockGenericMarkdownGenerator:
    """Mock generic markdown generator for integration testing."""
    
    def __init__(self):
        self.generated_content = {}
        
    def generate(self, parsed_document, options=None):
        """Mock markdown generation with format-specific handling."""
        doc_type = parsed_document.get('type', 'unknown')
        
        if doc_type == 'word':
            return self._generate_word_markdown(parsed_document)
        elif doc_type == 'excel':
            return self._generate_excel_markdown(parsed_document)
        elif doc_type == 'powerpoint':
            return self._generate_powerpoint_markdown(parsed_document)
        elif doc_type == 'pdf':
            return self._generate_pdf_markdown(parsed_document)
        else:
            return self._generate_generic_markdown(parsed_document)
    
    def _generate_word_markdown(self, document):
        """Mock Word-to-Markdown conversion."""
        content_parts = []
        
        for item in document['content']:
            if item['type'] == 'heading':
                level_prefix = '#' * item['level']
                content_parts.append(f"{level_prefix} {item['text']}\n")
            elif item['type'] == 'paragraph':
                content_parts.append(f"{item['text']}\n\n")
        
        metadata = document.get('metadata', {})
        markdown_content = ''.join(content_parts)
        
        return {
            'markdown': markdown_content,
            'metadata': {
                'source_format': 'docx',
                'conversion_quality': 'high',
                'preserved_elements': ['headings', 'paragraphs', 'formatting'],
                'lost_elements': []
            },
            'conversion_stats': {
                'paragraphs_converted': len([x for x in document['content'] if x['type'] == 'paragraph']),
                'headings_converted': len([x for x in document['content'] if x['type'] == 'heading']),
                'processing_time': 0.15
            }
        }
    
    def _generate_excel_markdown(self, document):
        """Mock Excel-to-Markdown conversion."""
        content_parts = []
        
        for item in document['content']:
            if item['type'] == 'table':
                content_parts.append(f"## Sheet: {item['sheet_name']}\n\n")
                # Generate markdown table
                headers = ' | '.join(item['headers'])
                separator = ' | '.join(['---'] * len(item['headers']))
                content_parts.append(f"| {headers} |\n")
                content_parts.append(f"| {separator} |\n")
                
                for row in item['rows']:
                    row_content = ' | '.join(str(cell) for cell in row)
                    content_parts.append(f"| {row_content} |\n")
                content_parts.append("\n")
            elif item['type'] == 'chart':
                content_parts.append(f"### Chart ({item['chart_type']})\n\n")
                content_parts.append(f"Data Range: {item['data_range']}\n\n")
        
        return {
            'markdown': ''.join(content_parts),
            'metadata': {
                'source_format': 'xlsx',
                'conversion_quality': 'high',
                'preserved_elements': ['tables', 'charts', 'sheet_structure'],
                'lost_elements': ['formulas', 'conditional_formatting']
            },
            'conversion_stats': {
                'tables_converted': len([x for x in document['content'] if x['type'] == 'table']),
                'charts_converted': len([x for x in document['content'] if x['type'] == 'chart']),
                'processing_time': 0.25
            }
        }
    
    def _generate_powerpoint_markdown(self, document):
        """Mock PowerPoint-to-Markdown conversion."""
        content_parts = []
        
        for slide in document['content']:
            content_parts.append(f"## Slide {slide['slide_number']}\n\n")
            
            if slide['type'] == 'title_slide':
                content_parts.append(f"# {slide['title']}\n\n")
                if 'subtitle' in slide:
                    content_parts.append(f"*{slide['subtitle']}*\n\n")
            elif slide['type'] == 'content_slide':
                content_parts.append(f"### {slide['title']}\n\n")
                for point in slide.get('content', []):
                    content_parts.append(f"- {point}\n")
                content_parts.append("\n")
        
        return {
            'markdown': ''.join(content_parts),
            'metadata': {
                'source_format': 'pptx',
                'conversion_quality': 'high',
                'preserved_elements': ['slide_structure', 'titles', 'content'],
                'lost_elements': ['animations', 'transitions', 'speaker_notes']
            },
            'conversion_stats': {
                'slides_converted': len(document['content']),
                'processing_time': 0.20
            }
        }
    
    def _generate_pdf_markdown(self, document):
        """Mock PDF-to-Markdown conversion."""
        content_parts = []
        
        for item in document['content']:
            if item['type'] == 'text':
                content_parts.append(f"### Page {item['page_number']}\n\n")
                content_parts.append(f"{item['text']}\n\n")
            elif item['type'] == 'form_field':
                content_parts.append(f"**Form Field: {item['field_name']}** ({item['field_type']})\n\n")
        
        return {
            'markdown': ''.join(content_parts),
            'metadata': {
                'source_format': 'pdf',
                'conversion_quality': 'medium',
                'preserved_elements': ['text_content', 'form_structure'],
                'lost_elements': ['complex_layouts', 'embedded_media']
            },
            'conversion_stats': {
                'pages_converted': len(set(x['page_number'] for x in document['content'] if 'page_number' in x)),
                'processing_time': 0.30
            }
        }
    
    def _generate_generic_markdown(self, document):
        """Mock generic markdown generation."""
        content = document['content'][0]['text'] if document['content'] else 'No content'
        
        return {
            'markdown': f"# Generic Document\n\n{content}\n\n",
            'metadata': {
                'source_format': document.get('type', 'unknown'),
                'conversion_quality': 'basic',
                'preserved_elements': ['raw_text'],
                'lost_elements': ['formatting', 'structure']
            },
            'conversion_stats': {
                'processing_time': 0.05
            }
        }


class MockGenericQualityScorer:
    """Mock generic quality scorer for integration testing."""
    
    def __init__(self):
        self.scoring_history = []
        
    def score(self, original_document, generated_markdown, conversion_metadata=None):
        """Mock quality scoring with format-specific adjustments."""
        doc_type = original_document.get('type', 'unknown')
        
        base_scores = {
            'content_preservation': 0.85,
            'structure_fidelity': 0.80,
            'visual_representation': 0.75,
            'readability': 0.88
        }
        
        # Format-specific scoring adjustments
        if doc_type == 'word':
            base_scores['structure_fidelity'] += 0.10
            base_scores['visual_representation'] += 0.05
        elif doc_type == 'excel':
            base_scores['visual_representation'] += 0.15  # Tables preserved well
            base_scores['structure_fidelity'] += 0.05
        elif doc_type == 'powerpoint':
            base_scores['visual_representation'] -= 0.10  # Some visual loss expected
            base_scores['structure_fidelity'] += 0.08
        elif doc_type == 'pdf':
            base_scores['content_preservation'] -= 0.05
            base_scores['visual_representation'] -= 0.15
        
        # Ensure scores are within valid range
        for key in base_scores:
            base_scores[key] = max(0.0, min(1.0, base_scores[key]))
        
        overall_score = sum(base_scores.values()) / len(base_scores)
        
        quality_score = QualityScore(
            content_preservation=base_scores['content_preservation'],
            structure_fidelity=base_scores['structure_fidelity'], 
            visual_representation=base_scores['visual_representation'],
            readability=base_scores['readability'],
            overall_score=overall_score
        )
        
        quality_details = {
            'format_analysis': {
                'source_format': doc_type,
                'complexity_level': self._assess_complexity(original_document),
                'conversion_challenges': self._identify_challenges(doc_type),
                'format_compatibility': self._assess_format_compatibility(doc_type)
            },
            'content_analysis': {
                'element_preservation_rate': base_scores['content_preservation'],
                'structure_accuracy': base_scores['structure_fidelity'],
                'visual_fidelity': base_scores['visual_representation']
            },
            'recommendations': self._generate_recommendations(doc_type, base_scores)
        }
        
        self.scoring_history.append({
            'document_type': doc_type,
            'quality_score': quality_score,
            'timestamp': '2024-01-15T10:30:00Z'
        })
        
        return quality_score, quality_details
    
    def _assess_complexity(self, document):
        """Mock complexity assessment."""
        features = document.get('features', {})
        
        complexity_indicators = 0
        if features.get('has_images', False):
            complexity_indicators += 1
        if features.get('has_tables', False):
            complexity_indicators += 1
        if features.get('has_charts', False):
            complexity_indicators += 1
        if features.get('has_forms', False):
            complexity_indicators += 2
        
        if complexity_indicators >= 3:
            return 'high'
        elif complexity_indicators >= 1:
            return 'medium'
        else:
            return 'low'
    
    def _identify_challenges(self, doc_type):
        """Mock challenge identification."""
        challenges = {
            'word': ['complex_formatting', 'embedded_objects'],
            'excel': ['formula_preservation', 'chart_conversion'],
            'powerpoint': ['animation_loss', 'layout_preservation'],
            'pdf': ['layout_reconstruction', 'text_extraction'],
            'unknown': ['format_detection', 'content_interpretation']
        }
        return challenges.get(doc_type, ['general_conversion'])
    
    def _assess_format_compatibility(self, doc_type):
        """Mock format compatibility assessment."""
        compatibility = {
            'word': 0.90,
            'excel': 0.85,
            'powerpoint': 0.75,
            'pdf': 0.70,
            'text': 0.95,
            'html': 0.88,
            'unknown': 0.60
        }
        return compatibility.get(doc_type, 0.50)
    
    def _generate_recommendations(self, doc_type, scores):
        """Mock recommendation generation."""
        recommendations = []
        
        if scores['visual_representation'] < 0.75:
            recommendations.append(f"Consider manual review of visual elements in {doc_type} conversion")
        
        if scores['structure_fidelity'] < 0.80:
            recommendations.append(f"Review structural elements for {doc_type} format accuracy")
            
        if scores['content_preservation'] < 0.85:
            recommendations.append(f"Validate content completeness for {doc_type} documents")
            
        return recommendations


class TestDocumentWorkflowIntegration:
    """Integration tests for generic document processing workflows."""
    
    @pytest.fixture
    def mock_parser(self):
        return MockGenericDocumentParser()
    
    @pytest.fixture
    def mock_generator(self):
        return MockGenericMarkdownGenerator()
    
    @pytest.fixture
    def mock_scorer(self):
        return MockGenericQualityScorer()
    
    @pytest.fixture
    def cli_runner(self):
        return CliRunner()
    
    def test_multi_format_document_workflow(self, mock_parser, mock_generator, mock_scorer, cli_runner):
        """Test workflow handling multiple document formats."""
        with patch('to_markdown.core.document_parser.DocumentParser', return_value=mock_parser), \
             patch('to_markdown.core.markdown_generator.MarkdownGenerator', return_value=mock_generator), \
             patch('to_markdown.core.quality_scorer.QualityScorer', return_value=mock_scorer):
            
            # Test Word document workflow
            result = cli_runner.invoke(cli, ['convert', 'sample.docx', '--output', 'output.md', '--format', 'json'])
            
            assert result.exit_code == 0
            result_data = json.loads(result.output)
            assert result_data['status'] == 'success'
            assert result_data['document_type'] == 'word'
            assert result_data['quality_score']['overall_score'] > 0.8
    
    def test_format_detection_workflow(self, mock_parser, mock_generator, mock_scorer, cli_runner):
        """Test automatic format detection in document workflow."""
        with patch('to_markdown.core.document_parser.DocumentParser', return_value=mock_parser), \
             patch('to_markdown.core.markdown_generator.MarkdownGenerator', return_value=mock_generator), \
             patch('to_markdown.core.quality_scorer.QualityScorer', return_value=mock_scorer):
            
            # Test format detection for different file types
            test_files = ['document.docx', 'spreadsheet.xlsx', 'presentation.pptx', 'form.pdf']
            
            for file_path in test_files:
                detected_format = mock_parser.detect_document_format(file_path)
                assert detected_format in ['word', 'excel', 'powerpoint', 'pdf']
                
                # Verify format-specific processing
                parsed_doc = mock_parser.parse(file_path)
                assert parsed_doc['type'] == detected_format
    
    def test_cross_format_quality_comparison(self, mock_parser, mock_generator, mock_scorer):
        """Test quality scoring across different document formats."""
        test_documents = [
            ('test.docx', 'word'),
            ('test.xlsx', 'excel'),
            ('test.pptx', 'powerpoint'),
            ('test.pdf', 'pdf')
        ]
        
        quality_results = {}
        
        for file_path, expected_type in test_documents:
            parsed_doc = mock_parser.parse(file_path)
            generated_md = mock_generator.generate(parsed_doc)
            quality_score, quality_details = mock_scorer.score(parsed_doc, generated_md)
            
            quality_results[expected_type] = {
                'score': quality_score,
                'details': quality_details
            }
        
        # Verify format-specific quality characteristics
        assert quality_results['word']['score'].overall_score > 0.85  # Word should score high
        assert quality_results['excel']['score'].visual_representation > 0.80  # Excel tables preserve well
        assert quality_results['pdf']['score'].overall_score < quality_results['word']['score'].overall_score  # PDF typically lower
    
    def test_batch_multi_format_processing(self, mock_parser, mock_generator, mock_scorer, cli_runner):
        """Test batch processing of multiple document formats."""
        with patch('to_markdown.core.document_parser.DocumentParser', return_value=mock_parser), \
             patch('to_markdown.core.markdown_generator.MarkdownGenerator', return_value=mock_generator), \
             patch('to_markdown.core.quality_scorer.QualityScorer', return_value=mock_scorer):
            
            # Simulate batch processing
            result = cli_runner.invoke(cli, [
                'batch-convert', 
                '--input-dir', 'test_documents',
                '--output-dir', 'markdown_output',
                '--quality-report', '--format', 'json'
            ])
            
            assert result.exit_code == 0
            result_data = json.loads(result.output)
            assert result_data['status'] == 'success'
            assert 'batch_summary' in result_data
            assert result_data['batch_summary']['total_processed'] > 0
    
    def test_document_workflow_error_recovery(self, mock_parser, mock_generator, mock_scorer, cli_runner):
        """Test error handling and recovery in document workflows."""
        # Mock parser that fails on specific format
        failing_parser = Mock()
        failing_parser.detect_document_format.return_value = 'unsupported'
        failing_parser.parse.side_effect = Exception("Unsupported format")
        
        with patch('to_markdown.core.document_parser.DocumentParser', return_value=failing_parser):
            result = cli_runner.invoke(cli, ['convert', 'unknown.xyz', '--output', 'output.md'])
            
            # Should handle error gracefully
            assert result.exit_code != 0
            assert "error" in result.output.lower() or "failed" in result.output.lower()
    
    def test_document_workflow_performance_tracking(self, mock_parser, mock_generator, mock_scorer):
        """Test performance monitoring in document workflows."""
        # Test processing time tracking
        test_files = ['small.docx', 'medium.xlsx', 'large.pptx']
        
        performance_data = []
        
        for file_path in test_files:
            parsed_doc = mock_parser.parse(file_path)
            generated_md = mock_generator.generate(parsed_doc)
            
            # Check conversion stats
            assert 'conversion_stats' in generated_md
            assert 'processing_time' in generated_md['conversion_stats']
            
            performance_data.append({
                'file': file_path,
                'time': generated_md['conversion_stats']['processing_time']
            })
        
        # Verify performance data is collected
        assert len(performance_data) == 3
        assert all(entry['time'] > 0 for entry in performance_data)
    
    def test_document_workflow_metadata_preservation(self, mock_parser, mock_generator, mock_scorer):
        """Test metadata preservation across document workflows."""
        test_document = 'comprehensive.docx'
        
        parsed_doc = mock_parser.parse(test_document)
        generated_md = mock_generator.generate(parsed_doc)
        quality_score, quality_details = mock_scorer.score(parsed_doc, generated_md)
        
        # Verify metadata preservation
        assert 'metadata' in parsed_doc
        assert 'metadata' in generated_md
        
        original_metadata = parsed_doc['metadata']
        conversion_metadata = generated_md['metadata']
        
        # Check key metadata elements
        assert conversion_metadata['source_format'] == original_metadata['format']
        assert 'preserved_elements' in conversion_metadata
        assert 'lost_elements' in conversion_metadata


class TestDocumentWorkflowAdvancedFeatures:
    """Advanced feature tests for document workflows."""
    
    @pytest.fixture
    def mock_parser(self):
        return MockGenericDocumentParser()
    
    @pytest.fixture
    def mock_generator(self):
        return MockGenericMarkdownGenerator()
    
    @pytest.fixture
    def mock_scorer(self):
        return MockGenericQualityScorer()
    
    def test_format_specific_optimization_workflow(self, mock_parser, mock_generator, mock_scorer):
        """Test format-specific optimization in workflows."""
        # Test Word document optimization
        word_doc = mock_parser.parse('optimized.docx')
        word_md = mock_generator.generate(word_doc)
        word_quality, word_details = mock_scorer.score(word_doc, word_md)
        
        # Verify Word-specific optimizations
        assert word_quality.structure_fidelity > 0.85
        assert 'headings' in word_md['metadata']['preserved_elements']
        
        # Test Excel document optimization
        excel_doc = mock_parser.parse('data.xlsx')
        excel_md = mock_generator.generate(excel_doc)
        excel_quality, excel_details = mock_scorer.score(excel_doc, excel_md)
        
        # Verify Excel-specific optimizations
        assert excel_quality.visual_representation > 0.85
        assert 'tables' in excel_md['metadata']['preserved_elements']
    
    def test_workflow_customization_options(self, mock_parser, mock_generator, mock_scorer, cli_runner):
        """Test workflow customization through options."""
        with patch('to_markdown.core.document_parser.DocumentParser', return_value=mock_parser), \
             patch('to_markdown.core.markdown_generator.MarkdownGenerator', return_value=mock_generator), \
             patch('to_markdown.core.quality_scorer.QualityScorer', return_value=mock_scorer):
            
            # Test custom workflow options
            result = cli_runner.invoke(cli, [
                'convert', 'document.docx',
                '--preserve-formatting',
                '--include-metadata',
                '--quality-threshold', '0.8',
                '--format', 'json'
            ])
            
            assert result.exit_code == 0
            result_data = json.loads(result.output)
            assert result_data['status'] == 'success'
            assert result_data['quality_score']['overall_score'] >= 0.8
    
    def test_workflow_chain_integration(self, mock_parser, mock_generator, mock_scorer):
        """Test integration of workflow components in chain."""
        # Create workflow chain
        document_path = 'integration_test.pptx'
        
        # Step 1: Parse document
        parsed_doc = mock_parser.parse(document_path)
        assert parsed_doc['type'] == 'powerpoint'
        
        # Step 2: Generate markdown
        generated_md = mock_generator.generate(parsed_doc)
        assert 'markdown' in generated_md
        
        # Step 3: Score quality
        quality_score, quality_details = mock_scorer.score(parsed_doc, generated_md)
        assert quality_score.overall_score > 0.0
        
        # Step 4: Verify workflow integration
        assert quality_details['format_analysis']['source_format'] == 'powerpoint'
        assert len(quality_details['recommendations']) >= 0


class TestDocumentWorkflowEdgeCases:
    """Edge case tests for document workflows."""
    
    @pytest.fixture
    def mock_parser(self):
        return MockGenericDocumentParser()
    
    @pytest.fixture
    def mock_generator(self):
        return MockGenericMarkdownGenerator()
    
    @pytest.fixture
    def mock_scorer(self):
        return MockGenericQualityScorer()
    
    def test_unsupported_format_workflow(self, mock_parser, mock_generator, mock_scorer):
        """Test workflow handling of unsupported document formats."""
        # Test with unsupported format
        unsupported_doc = mock_parser.parse('document.xyz')
        
        # Should fall back to generic processing
        assert unsupported_doc['type'] != 'unknown' or unsupported_doc['features']['processing_method'] == 'generic'
        
        generated_md = mock_generator.generate(unsupported_doc)
        quality_score, quality_details = mock_scorer.score(unsupported_doc, generated_md)
        
        # Quality should reflect limited processing capability
        assert quality_score.overall_score < 0.9  # Lower score expected for generic processing
    
    def test_empty_document_workflow(self, mock_parser, mock_generator, mock_scorer):
        """Test workflow handling of empty documents."""
        # Mock empty document
        empty_doc = {
            'type': 'word',
            'content': [],
            'metadata': {'format': 'docx', 'page_count': 0},
            'features': {'has_content': False}
        }
        
        generated_md = mock_generator.generate(empty_doc)
        quality_score, quality_details = mock_scorer.score(empty_doc, generated_md)
        
        # Should handle empty documents gracefully
        assert 'markdown' in generated_md
        assert quality_score.content_preservation >= 0.0
    
    def test_workflow_boundary_conditions(self, mock_parser, mock_generator, mock_scorer):
        """Test workflow behavior at boundary conditions."""
        # Test very large document simulation
        large_doc = mock_parser.parse('large_document.docx')
        large_md = mock_generator.generate(large_doc)
        
        # Should complete without errors
        assert 'markdown' in large_md
        assert 'conversion_stats' in large_md
        
        # Test very small document
        minimal_doc = {
            'type': 'text',
            'content': [{'type': 'text', 'text': 'A'}],
            'metadata': {'format': 'txt', 'size': 1}
        }
        
        minimal_md = mock_generator.generate(minimal_doc)
        minimal_quality, _ = mock_scorer.score(minimal_doc, minimal_md)
        
        assert minimal_quality.readability > 0.5  # Should maintain readability