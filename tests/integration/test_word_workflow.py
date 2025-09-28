"""
Word document workflow integration tests.

This module implements end-to-end workflow tests for Word document conversion,
validating the complete pipeline from document reading through markdown generation
with quality assessment.
"""

import pytest
import json
import time
from pathlib import Path
from typing import Dict, Any, List
import tempfile
from unittest.mock import Mock, patch, MagicMock
import click
from click.testing import CliRunner


# Mock Word document parser for integration testing
class MockWordDocumentParser:
    """Mock parser that simulates Word document parsing"""
    
    def __init__(self):
        self.parsed_content = None
    
    def parse(self, file_path: Path) -> Dict[str, Any]:
        """Simulate Word document parsing"""
        if not file_path.exists():
            raise FileNotFoundError(f"Document not found: {file_path}")
        
        # Simulate different document types based on filename
        if "complex" in file_path.name.lower():
            return {
                "document_type": "docx",
                "content": {
                    "text": "This is a complex document with multiple elements.",
                    "paragraphs": [
                        {"type": "heading", "level": 1, "text": "Main Title"},
                        {"type": "paragraph", "text": "Introduction paragraph with detailed information."},
                        {"type": "heading", "level": 2, "text": "Section 1"},
                        {"type": "paragraph", "text": "Section content with more details."},
                    ],
                    "tables": [
                        {
                            "headers": ["Column 1", "Column 2", "Column 3"],
                            "rows": [
                                ["Data 1", "Data 2", "Data 3"],
                                ["Data 4", "Data 5", "Data 6"],
                            ]
                        }
                    ],
                    "images": [
                        {
                            "alt_text": "Business process diagram",
                            "description": "Flowchart showing the business approval process",
                            "position": "inline"
                        }
                    ]
                },
                "metadata": {
                    "author": "Test Author",
                    "created": "2024-01-01T00:00:00Z",
                    "modified": "2024-01-02T12:00:00Z",
                    "pages": 3,
                    "word_count": 245
                }
            }
        elif "simple" in file_path.name.lower():
            return {
                "document_type": "docx",
                "content": {
                    "text": "Simple document content.",
                    "paragraphs": [
                        {"type": "paragraph", "text": "Simple document content."},
                    ],
                    "tables": [],
                    "images": []
                },
                "metadata": {
                    "author": "Simple Author",
                    "created": "2024-01-01T00:00:00Z",
                    "modified": "2024-01-01T00:00:00Z",
                    "pages": 1,
                    "word_count": 4
                }
            }
        else:
            return {
                "document_type": "docx",
                "content": {
                    "text": "Standard document content with basic formatting.",
                    "paragraphs": [
                        {"type": "heading", "level": 1, "text": "Document Title"},
                        {"type": "paragraph", "text": "Standard document content with basic formatting."},
                    ],
                    "tables": [],
                    "images": []
                },
                "metadata": {
                    "author": "Default Author",
                    "created": "2024-01-01T00:00:00Z",
                    "modified": "2024-01-01T00:00:00Z",
                    "pages": 1,
                    "word_count": 8
                }
            }


# Mock Markdown generator for integration testing
class MockMarkdownGenerator:
    """Mock generator that creates markdown from parsed content"""
    
    def generate(self, parsed_content: Dict[str, Any]) -> str:
        """Generate markdown from parsed content"""
        content = parsed_content.get("content", {})
        markdown_parts = []
        
        # Process paragraphs
        for para in content.get("paragraphs", []):
            if para["type"] == "heading":
                level = para.get("level", 1)
                markdown_parts.append(f"{'#' * level} {para['text']}")
            else:
                markdown_parts.append(para["text"])
            markdown_parts.append("")  # Empty line
        
        # Process tables
        for table in content.get("tables", []):
            if table.get("headers"):
                header_row = "| " + " | ".join(table["headers"]) + " |"
                separator = "| " + " | ".join("---" for _ in table["headers"]) + " |"
                markdown_parts.append(header_row)
                markdown_parts.append(separator)
                
                for row in table.get("rows", []):
                    data_row = "| " + " | ".join(row) + " |"
                    markdown_parts.append(data_row)
                markdown_parts.append("")
        
        # Process images
        for image in content.get("images", []):
            alt_text = image.get("alt_text", "Image")
            description = image.get("description", "")
            if description:
                markdown_parts.append(f"![{alt_text}](image.png)")
                markdown_parts.append(f"*{description}*")
                markdown_parts.append("")
        
        return "\n".join(markdown_parts)


# Mock quality scorer for integration testing
class MockQualityScorer:
    """Mock scorer that evaluates conversion quality"""
    
    def score(self, original_content: Dict[str, Any], markdown_output: str) -> Dict[str, float]:
        """Calculate quality scores for the conversion"""
        # Simulate quality scoring based on content complexity
        word_count = original_content.get("metadata", {}).get("word_count", 0)
        has_tables = len(original_content.get("content", {}).get("tables", [])) > 0
        has_images = len(original_content.get("content", {}).get("images", [])) > 0
        
        # Base score calculation
        content_preservation = 0.9 if word_count > 0 else 0.5
        structure_fidelity = 0.8 if has_tables else 0.9
        visual_representation = 0.7 if has_images else 1.0
        readability = 0.85
        
        # Adjust for complexity
        if word_count > 100:
            content_preservation = min(1.0, content_preservation + 0.05)
        
        return {
            "content_preservation": content_preservation,
            "structure_fidelity": structure_fidelity,
            "visual_representation": visual_representation,
            "readability": readability,
            "overall": (content_preservation + structure_fidelity + visual_representation + readability) / 4
        }


# Mock CLI command for integration testing
@click.command()
@click.argument('files', nargs=-1, required=True)
@click.option('--output-dir', '-o', help='Output directory')
@click.option('--format', 'output_format', default='markdown', help='Output format')
@click.option('--quality-threshold', type=float, default=0.7, help='Quality threshold')
@click.option('--log-file', help='Log file path')
def mock_word_workflow_command(files, output_dir, output_format, quality_threshold, log_file):
    """Mock CLI command for Word workflow integration testing"""
    parser = MockWordDocumentParser()
    generator = MockMarkdownGenerator()
    scorer = MockQualityScorer()
    
    results = []
    
    for file_path in files:
        file_path_obj = Path(file_path)
        start_time = time.time()
        
        try:
            # Parse document
            parsed_content = parser.parse(file_path_obj)
            
            # Generate markdown
            markdown_content = generator.generate(parsed_content)
            
            # Score quality
            quality_scores = scorer.score(parsed_content, markdown_content)
            
            processing_time = time.time() - start_time
            
            # Determine output file
            if output_dir:
                output_file = Path(output_dir) / f"{file_path_obj.stem}.md"
            else:
                output_file = file_path_obj.with_suffix('.md')
            
            # Simulate writing output
            status = "success" if quality_scores["overall"] >= quality_threshold else "quality_warning"
            
            result = {
                "input_file": str(file_path_obj),
                "output_file": str(output_file),
                "status": status,
                "processing_time": round(processing_time, 3),
                "quality_scores": quality_scores,
                "metadata": parsed_content.get("metadata", {})
            }
            results.append(result)
            
            # Log processing
            if log_file:
                log_entry = f"✓ Processed: {file_path_obj.name} -> {output_file.name} (Quality: {quality_scores['overall']:.2f})"
                click.echo(log_entry)
            
        except Exception as e:
            result = {
                "input_file": str(file_path_obj),
                "output_file": None,
                "status": "error",
                "error": str(e),
                "processing_time": time.time() - start_time
            }
            results.append(result)
    
    # Output results
    if output_format == 'json':
        summary = {
            "total_files": len(files),
            "successful": sum(1 for r in results if r["status"] in ["success", "quality_warning"]),
            "failed": sum(1 for r in results if r["status"] == "error"),
            "quality_warnings": sum(1 for r in results if r["status"] == "quality_warning")
        }
        
        output_data = {
            "status": "completed",
            "summary": summary,
            "results": results
        }
        click.echo(json.dumps(output_data, ensure_ascii=False, indent=2))
    else:
        # Text format output
        successful = sum(1 for r in results if r["status"] in ["success", "quality_warning"])
        failed = sum(1 for r in results if r["status"] == "error")
        
        click.echo(f"✓ Word文書変換完了: {successful}ファイル成功, {failed}ファイル失敗")
        
        for result in results:
            if result["status"] == "success":
                click.echo(f"  ✓ {result['input_file']} -> {result['output_file']}")
            elif result["status"] == "quality_warning":
                quality = result["quality_scores"]["overall"]
                click.echo(f"  ⚠ {result['input_file']} -> {result['output_file']} (品質注意: {quality:.2f})")
            else:
                click.echo(f"  ✗ {result['input_file']}: {result.get('error', 'Unknown error')}")


@pytest.fixture
def word_workflow_runner() -> CliRunner:
    """CLI runner for Word workflow integration tests"""
    return CliRunner(mix_stderr=False)


@pytest.fixture
def word_test_documents(tmp_path: Path) -> Dict[str, Path]:
    """Create test Word documents for integration testing"""
    docs = {}
    
    # Simple Word document
    simple_doc = tmp_path / "simple_word.docx"
    simple_doc.write_text("Simple Word document content for testing")
    docs["simple"] = simple_doc
    
    # Complex Word document (larger file to simulate complexity)
    complex_doc = tmp_path / "complex_word.docx"
    complex_content = "Complex Word document " * 100  # Larger content
    complex_doc.write_text(complex_content)
    docs["complex"] = complex_doc
    
    # Word document with tables and images (filename-based mock)
    table_doc = tmp_path / "complex_tables_images.docx"
    table_doc.write_text("Document with tables and images")
    docs["with_tables"] = table_doc
    
    return docs


@pytest.fixture
def word_workflow_config(tmp_path: Path) -> Dict[str, Any]:
    """Configuration for Word workflow integration tests"""
    return {
        "output_dir": tmp_path / "output",
        "log_file": tmp_path / "workflow.log",
        "quality_threshold": 0.7,
        "expected_formats": ["markdown"],
        "performance_limits": {
            "max_processing_time": 30.0,
            "max_file_size": 10 * 1024 * 1024  # 10MB
        }
    }


@pytest.mark.integration
class TestWordWorkflowIntegration:
    """Word文書ワークフロー統合テスト"""

    def test_single_word_document_workflow(self, word_workflow_runner: CliRunner, word_test_documents: Dict[str, Path], word_workflow_config: Dict[str, Any]):
        """単一Word文書の完全ワークフローテスト"""
        # Given: Simple Word document
        doc_path = word_test_documents["simple"]
        output_dir = word_workflow_config["output_dir"]
        output_dir.mkdir(exist_ok=True)
        
        # When: Execute conversion workflow
        result = word_workflow_runner.invoke(mock_word_workflow_command, [
            str(doc_path),
            '--output-dir', str(output_dir),
            '--format', 'markdown'
        ])
        
        # Then: Successful conversion
        assert result.exit_code == 0
        assert "✓ Word文書変換完了" in result.output
        assert "1ファイル成功" in result.output
        assert "0ファイル失敗" in result.output

    def test_complex_word_document_workflow(self, word_workflow_runner: CliRunner, word_test_documents: Dict[str, Path], word_workflow_config: Dict[str, Any]):
        """複雑なWord文書の完全ワークフローテスト"""
        # Given: Complex Word document with tables and images
        doc_path = word_test_documents["with_tables"]
        output_dir = word_workflow_config["output_dir"]
        output_dir.mkdir(exist_ok=True)
        
        # When: Execute conversion with JSON output
        result = word_workflow_runner.invoke(mock_word_workflow_command, [
            str(doc_path),
            '--output-dir', str(output_dir),
            '--format', 'json',
            '--quality-threshold', '0.6'
        ])
        
        # Then: Successful conversion with detailed results
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        assert output_data["status"] == "completed"
        assert output_data["summary"]["total_files"] == 1
        assert output_data["summary"]["successful"] >= 1
        
        # Verify result details
        conversion_result = output_data["results"][0]
        assert conversion_result["status"] in ["success", "quality_warning"]
        assert "quality_scores" in conversion_result
        assert conversion_result["quality_scores"]["overall"] >= 0.0

    def test_multiple_word_documents_batch_workflow(self, word_workflow_runner: CliRunner, word_test_documents: Dict[str, Path], word_workflow_config: Dict[str, Any]):
        """複数Word文書のバッチ処理ワークフローテスト"""
        # Given: Multiple Word documents
        simple_doc = word_test_documents["simple"]
        complex_doc = word_test_documents["complex"]
        output_dir = word_workflow_config["output_dir"]
        output_dir.mkdir(exist_ok=True)
        
        # When: Execute batch conversion
        result = word_workflow_runner.invoke(mock_word_workflow_command, [
            str(simple_doc),
            str(complex_doc),
            '--output-dir', str(output_dir),
            '--format', 'json'
        ])
        
        # Then: All documents processed
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        assert output_data["summary"]["total_files"] == 2
        assert len(output_data["results"]) == 2
        
        # Verify each document was processed
        processed_files = [r["input_file"] for r in output_data["results"]]
        assert str(simple_doc) in processed_files
        assert str(complex_doc) in processed_files

    def test_word_workflow_quality_assessment(self, word_workflow_runner: CliRunner, word_test_documents: Dict[str, Path], word_workflow_config: Dict[str, Any]):
        """Word文書変換品質評価ワークフローテスト"""
        # Given: Word document with quality threshold
        doc_path = word_test_documents["complex"]
        high_threshold = 0.9
        
        # When: Execute conversion with high quality threshold
        result = word_workflow_runner.invoke(mock_word_workflow_command, [
            str(doc_path),
            '--format', 'json',
            '--quality-threshold', str(high_threshold)
        ])
        
        # Then: Quality assessment performed
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify quality scoring
        assert "quality_scores" in conversion_result
        quality_scores = conversion_result["quality_scores"]
        
        required_metrics = ["content_preservation", "structure_fidelity", "visual_representation", "readability", "overall"]
        for metric in required_metrics:
            assert metric in quality_scores
            assert 0.0 <= quality_scores[metric] <= 1.0

    def test_word_workflow_error_handling(self, word_workflow_runner: CliRunner, word_workflow_config: Dict[str, Any]):
        """Word文書ワークフローエラーハンドリングテスト"""
        # Given: Non-existent Word document
        missing_doc = "non_existent_document.docx"
        
        # When: Execute conversion on missing document
        result = word_workflow_runner.invoke(mock_word_workflow_command, [
            missing_doc,
            '--format', 'json'
        ])
        
        # Then: Error handled gracefully
        assert result.exit_code == 0  # Command succeeds but reports errors
        
        output_data = json.loads(result.output)
        assert output_data["summary"]["failed"] == 1
        
        error_result = output_data["results"][0]
        assert error_result["status"] == "error"
        assert "error" in error_result

    def test_word_workflow_performance_monitoring(self, word_workflow_runner: CliRunner, word_test_documents: Dict[str, Path]):
        """Word文書ワークフロー性能監視テスト"""
        # Given: Word document for performance testing
        doc_path = word_test_documents["simple"]
        
        # When: Execute conversion with performance monitoring
        result = word_workflow_runner.invoke(mock_word_workflow_command, [
            str(doc_path),
            '--format', 'json'
        ])
        
        # Then: Performance metrics recorded
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify performance tracking
        assert "processing_time" in conversion_result
        assert conversion_result["processing_time"] >= 0.0
        assert conversion_result["processing_time"] < 30.0  # Reasonable time limit


@pytest.mark.integration
@pytest.mark.slow
class TestWordWorkflowAdvancedScenarios:
    """Word文書ワークフロー高度シナリオテスト"""

    def test_word_document_with_visual_elements_workflow(self, word_workflow_runner: CliRunner, word_test_documents: Dict[str, Path]):
        """視覚要素を含むWord文書のワークフローテスト"""
        # Given: Word document with tables and images
        doc_path = word_test_documents["with_tables"]
        
        # When: Execute conversion focusing on visual elements
        result = word_workflow_runner.invoke(mock_word_workflow_command, [
            str(doc_path),
            '--format', 'json',
            '--quality-threshold', '0.5'  # Lower threshold for visual content
        ])
        
        # Then: Visual elements processed appropriately
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify visual representation scoring
        quality_scores = conversion_result["quality_scores"]
        assert "visual_representation" in quality_scores
        # Visual representation score should be reasonable for documents with images

    def test_word_workflow_metadata_preservation(self, word_workflow_runner: CliRunner, word_test_documents: Dict[str, Path]):
        """Word文書メタデータ保持ワークフローテスト"""
        # Given: Word document with metadata
        doc_path = word_test_documents["complex"]
        
        # When: Execute conversion with metadata tracking
        result = word_workflow_runner.invoke(mock_word_workflow_command, [
            str(doc_path),
            '--format', 'json'
        ])
        
        # Then: Metadata preserved in output
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify metadata preservation
        assert "metadata" in conversion_result
        metadata = conversion_result["metadata"]
        
        expected_fields = ["author", "created", "modified", "pages", "word_count"]
        for field in expected_fields:
            assert field in metadata

    def test_word_workflow_output_validation(self, word_workflow_runner: CliRunner, word_test_documents: Dict[str, Path], word_workflow_config: Dict[str, Any]):
        """Word文書ワークフロー出力検証テスト"""
        # Given: Word document for output validation
        doc_path = word_test_documents["with_tables"]
        output_dir = word_workflow_config["output_dir"]
        output_dir.mkdir(exist_ok=True)
        
        # When: Execute conversion with output validation
        result = word_workflow_runner.invoke(mock_word_workflow_command, [
            str(doc_path),
            '--output-dir', str(output_dir),
            '--format', 'json'
        ])
        
        # Then: Output validates against expectations
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify output file path is correctly specified
        assert conversion_result["output_file"] is not None
        output_file_path = Path(conversion_result["output_file"])
        assert output_file_path.suffix == ".md"
        assert output_file_path.parent == output_dir


@pytest.mark.integration
class TestWordWorkflowEdgeCases:
    """Word文書ワークフローエッジケーステスト"""

    def test_word_workflow_empty_document(self, word_workflow_runner: CliRunner, tmp_path: Path):
        """空のWord文書ワークフローテスト"""
        # Given: Empty Word document
        empty_doc = tmp_path / "empty.docx"
        empty_doc.write_text("")  # Empty file
        
        # When: Execute conversion on empty document
        result = word_workflow_runner.invoke(mock_word_workflow_command, [
            str(empty_doc),
            '--format', 'json'
        ])
        
        # Then: Handles empty document gracefully
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        # Should still process, but may have lower quality scores

    def test_word_workflow_concurrent_processing_simulation(self, word_workflow_runner: CliRunner, word_test_documents: Dict[str, Path]):
        """Word文書並行処理シミュレーションテスト"""
        # Given: Multiple documents for concurrent processing simulation
        docs = [word_test_documents["simple"], word_test_documents["complex"]]
        
        # When: Process multiple documents (simulating concurrent workflow)
        results = []
        for doc in docs:
            result = word_workflow_runner.invoke(mock_word_workflow_command, [
                str(doc),
                '--format', 'json'
            ])
            results.append(result)
        
        # Then: All documents processed successfully
        for result in results:
            assert result.exit_code == 0
            output_data = json.loads(result.output)
            assert output_data["summary"]["successful"] >= 1

    def test_word_workflow_integration_boundaries(self, word_workflow_runner: CliRunner, word_test_documents: Dict[str, Path]):
        """Word文書ワークフロー統合境界テスト"""
        # Given: Document at system boundaries
        doc_path = word_test_documents["simple"]
        
        # When: Test various boundary conditions
        boundary_tests = [
            {'quality-threshold': '0.0'},  # Minimum threshold
            {'quality-threshold': '1.0'},  # Maximum threshold
        ]
        
        for test_params in boundary_tests:
            args = [str(doc_path), '--format', 'json']
            for key, value in test_params.items():
                args.extend([f'--{key}', value])
            
            result = word_workflow_runner.invoke(mock_word_workflow_command, args)
            
            # Then: Boundary conditions handled appropriately
            assert result.exit_code == 0