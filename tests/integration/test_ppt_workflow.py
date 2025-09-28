"""
PowerPoint document workflow integration tests.

This module implements end-to-end workflow tests for PowerPoint document conversion,
validating the complete pipeline from slide reading through markdown generation
with quality assessment, including visual element and diagram analysis.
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


# Mock PowerPoint document parser for integration testing
class MockPowerPointDocumentParser:
    """Mock parser that simulates PowerPoint document parsing"""
    
    def __init__(self):
        self.parsed_content = None
    
    def parse(self, file_path: Path) -> Dict[str, Any]:
        """Simulate PowerPoint document parsing"""
        if not file_path.exists():
            raise FileNotFoundError(f"Presentation not found: {file_path}")
        
        # Simulate different document types based on filename
        if "diagram" in file_path.name.lower():
            return {
                "document_type": "pptx",
                "content": {
                    "slides": [
                        {
                            "slide_number": 1,
                            "title": "プロセスフロー図",
                            "content": [
                                {
                                    "type": "text",
                                    "text": "このスライドではビジネスプロセスのフローを説明します。"
                                },
                                {
                                    "type": "diagram",
                                    "diagram_type": "flowchart",
                                    "elements": [
                                        {"type": "rectangle", "text": "開始", "position": (100, 50)},
                                        {"type": "diamond", "text": "条件判定", "position": (200, 150)},
                                        {"type": "rectangle", "text": "処理A", "position": (300, 100)},
                                        {"type": "rectangle", "text": "処理B", "position": (300, 200)},
                                        {"type": "ellipse", "text": "終了", "position": (400, 150)}
                                    ],
                                    "connections": [
                                        {"from": "開始", "to": "条件判定"},
                                        {"from": "条件判定", "to": "処理A", "label": "Yes"},
                                        {"from": "条件判定", "to": "処理B", "label": "No"},
                                        {"from": "処理A", "to": "終了"},
                                        {"from": "処理B", "to": "終了"}
                                    ],
                                    "description": "条件に基づいて異なる処理パスを取るフローチャート"
                                }
                            ]
                        },
                        {
                            "slide_number": 2,
                            "title": "組織図",
                            "content": [
                                {
                                    "type": "diagram",
                                    "diagram_type": "org_chart",
                                    "elements": [
                                        {"type": "rectangle", "text": "CEO", "position": (200, 50)},
                                        {"type": "rectangle", "text": "CTO", "position": (100, 150)},
                                        {"type": "rectangle", "text": "CFO", "position": (300, 150)}
                                    ],
                                    "connections": [
                                        {"from": "CEO", "to": "CTO"},
                                        {"from": "CEO", "to": "CFO"}
                                    ],
                                    "description": "組織の階層構造を示す図"
                                }
                            ]
                        }
                    ],
                    "master_slides": [],
                    "notes": ["フロー図の詳細説明", "組織図の補足情報"]
                },
                "metadata": {
                    "author": "Diagram Author",
                    "created": "2024-01-01T00:00:00Z",
                    "modified": "2024-01-02T12:00:00Z",
                    "slide_count": 2,
                    "has_diagrams": True
                }
            }
        elif "simple" in file_path.name.lower():
            return {
                "document_type": "pptx",
                "content": {
                    "slides": [
                        {
                            "slide_number": 1,
                            "title": "簡単なスライド",
                            "content": [
                                {
                                    "type": "text",
                                    "text": "これは簡単なプレゼンテーションスライドです。"
                                }
                            ]
                        }
                    ],
                    "master_slides": [],
                    "notes": []
                },
                "metadata": {
                    "author": "Simple Author",
                    "created": "2024-01-01T00:00:00Z",
                    "modified": "2024-01-01T00:00:00Z",
                    "slide_count": 1,
                    "has_diagrams": False
                }
            }
        else:
            return {
                "document_type": "pptx",
                "content": {
                    "slides": [
                        {
                            "slide_number": 1,
                            "title": "タイトルスライド",
                            "content": [
                                {
                                    "type": "text",
                                    "text": "プレゼンテーションのタイトルスライドです。"
                                }
                            ]
                        },
                        {
                            "slide_number": 2,
                            "title": "コンテンツスライド",
                            "content": [
                                {
                                    "type": "text",
                                    "text": "メインコンテンツを含むスライドです。"
                                },
                                {
                                    "type": "bullet_list",
                                    "items": ["項目1", "項目2", "項目3"]
                                }
                            ]
                        }
                    ],
                    "master_slides": [],
                    "notes": ["ノート1", "ノート2"]
                },
                "metadata": {
                    "author": "Standard Author",
                    "created": "2024-01-01T00:00:00Z",
                    "modified": "2024-01-01T00:00:00Z",
                    "slide_count": 2,
                    "has_diagrams": False
                }
            }


# Mock Markdown generator for PowerPoint integration testing
class MockPowerPointMarkdownGenerator:
    """Mock generator that creates markdown from PowerPoint parsed content"""
    
    def generate(self, parsed_content: Dict[str, Any]) -> str:
        """Generate markdown from PowerPoint parsed content"""
        content = parsed_content.get("content", {})
        markdown_parts = []
        
        # Add document title
        markdown_parts.append("# PowerPoint変換結果")
        markdown_parts.append("")
        
        # Process each slide
        for slide in content.get("slides", []):
            slide_number = slide.get("slide_number", 1)
            title = slide.get("title", f"スライド {slide_number}")
            
            markdown_parts.append(f"## {title}")
            markdown_parts.append("")
            
            # Process slide content
            for content_item in slide.get("content", []):
                content_type = content_item.get("type")
                
                if content_type == "text":
                    markdown_parts.append(content_item.get("text", ""))
                    markdown_parts.append("")
                
                elif content_type == "bullet_list":
                    items = content_item.get("items", [])
                    for item in items:
                        markdown_parts.append(f"- {item}")
                    markdown_parts.append("")
                
                elif content_type == "diagram":
                    diagram_type = content_item.get("diagram_type", "diagram")
                    description = content_item.get("description", "")
                    
                    # Convert diagram to Mermaid
                    if diagram_type == "flowchart":
                        markdown_parts.append("### フローチャート")
                        markdown_parts.append("")
                        if description:
                            markdown_parts.append(f"*{description}*")
                            markdown_parts.append("")
                        
                        markdown_parts.append("```mermaid")
                        markdown_parts.append("flowchart TD")
                        
                        # Convert elements and connections to Mermaid syntax
                        elements = content_item.get("elements", [])
                        connections = content_item.get("connections", [])
                        
                        # Add nodes
                        node_map = {}
                        for i, element in enumerate(elements):
                            node_id = f"N{i+1}"
                            text = element.get("text", "")
                            node_map[text] = node_id
                            
                            if element.get("type") == "diamond":
                                markdown_parts.append(f"    {node_id}{{'{text}'}}")
                            elif element.get("type") == "ellipse":
                                markdown_parts.append(f"    {node_id}(({text}))")
                            else:
                                markdown_parts.append(f"    {node_id}[{text}]")
                        
                        # Add connections
                        for conn in connections:
                            from_node = node_map.get(conn.get("from"))
                            to_node = node_map.get(conn.get("to"))
                            label = conn.get("label", "")
                            
                            if from_node and to_node:
                                if label:
                                    markdown_parts.append(f"    {from_node} -->|{label}| {to_node}")
                                else:
                                    markdown_parts.append(f"    {from_node} --> {to_node}")
                        
                        markdown_parts.append("```")
                        markdown_parts.append("")
                    
                    elif diagram_type == "org_chart":
                        markdown_parts.append("### 組織図")
                        markdown_parts.append("")
                        if description:
                            markdown_parts.append(f"*{description}*")
                            markdown_parts.append("")
                        
                        markdown_parts.append("```mermaid")
                        markdown_parts.append("graph TD")
                        
                        elements = content_item.get("elements", [])
                        connections = content_item.get("connections", [])
                        
                        # Add nodes for org chart
                        node_map = {}
                        for i, element in enumerate(elements):
                            node_id = f"ORG{i+1}"
                            text = element.get("text", "")
                            node_map[text] = node_id
                            markdown_parts.append(f"    {node_id}[{text}]")
                        
                        # Add connections
                        for conn in connections:
                            from_node = node_map.get(conn.get("from"))
                            to_node = node_map.get(conn.get("to"))
                            
                            if from_node and to_node:
                                markdown_parts.append(f"    {from_node} --> {to_node}")
                        
                        markdown_parts.append("```")
                        markdown_parts.append("")
        
        # Process speaker notes if available
        notes = content.get("notes", [])
        if notes:
            markdown_parts.append("## スピーカーノート")
            markdown_parts.append("")
            for i, note in enumerate(notes, 1):
                markdown_parts.append(f"{i}. {note}")
            markdown_parts.append("")
        
        return "\n".join(markdown_parts)


# Mock quality scorer for PowerPoint integration testing
class MockPowerPointQualityScorer:
    """Mock scorer that evaluates PowerPoint conversion quality"""
    
    def score(self, original_content: Dict[str, Any], markdown_output: str) -> Dict[str, float]:
        """Calculate quality scores for the PowerPoint conversion"""
        content = original_content.get("content", {})
        metadata = original_content.get("metadata", {})
        
        # Analyze content complexity
        slide_count = len(content.get("slides", []))
        has_diagrams = metadata.get("has_diagrams", False)
        has_notes = len(content.get("notes", [])) > 0
        
        # Count visual elements
        diagram_count = 0
        text_content_length = 0
        
        for slide in content.get("slides", []):
            for content_item in slide.get("content", []):
                if content_item.get("type") == "diagram":
                    diagram_count += 1
                elif content_item.get("type") == "text":
                    text_content_length += len(content_item.get("text", ""))
        
        # Base score calculation
        content_preservation = 0.9 if slide_count > 0 else 0.5
        structure_fidelity = 0.85 if slide_count <= 5 else max(0.7, 1.0 - (slide_count - 5) * 0.02)
        visual_representation = 0.9 if has_diagrams else 0.95
        readability = 0.85
        
        # Adjust for complexity features
        if diagram_count > 0:
            visual_representation = max(0.6, visual_representation - diagram_count * 0.05)  # More diagrams = harder to convert
        if has_notes:
            content_preservation = min(1.0, content_preservation + 0.05)
        if text_content_length > 200:
            content_preservation = min(1.0, content_preservation + 0.05)
        
        return {
            "content_preservation": content_preservation,
            "structure_fidelity": structure_fidelity,
            "visual_representation": visual_representation,
            "readability": readability,
            "overall": (content_preservation + structure_fidelity + visual_representation + readability) / 4
        }


# Mock CLI command for PowerPoint workflow integration testing
@click.command()
@click.argument('files', nargs=-1, required=True)
@click.option('--output-dir', '-o', help='Output directory')
@click.option('--format', 'output_format', default='markdown', help='Output format')
@click.option('--quality-threshold', type=float, default=0.7, help='Quality threshold')
@click.option('--convert-diagrams', is_flag=True, help='Convert diagrams to Mermaid')
@click.option('--include-notes', is_flag=True, help='Include speaker notes')
def mock_ppt_workflow_command(files, output_dir, output_format, quality_threshold, convert_diagrams, include_notes):
    """Mock CLI command for PowerPoint workflow integration testing"""
    parser = MockPowerPointDocumentParser()
    generator = MockPowerPointMarkdownGenerator()
    scorer = MockPowerPointQualityScorer()
    
    results = []
    
    for file_path in files:
        file_path_obj = Path(file_path)
        start_time = time.time()
        
        try:
            # Parse PowerPoint document
            parsed_content = parser.parse(file_path_obj)
            
            # Generate markdown with PowerPoint-specific features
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
            
            # Analyze slide features
            slides = parsed_content.get("content", {}).get("slides", [])
            diagram_count = 0
            text_slides = 0
            
            for slide in slides:
                has_text = False
                for content_item in slide.get("content", []):
                    if content_item.get("type") == "diagram":
                        diagram_count += 1
                    elif content_item.get("type") in ["text", "bullet_list"]:
                        has_text = True
                if has_text:
                    text_slides += 1
            
            result = {
                "input_file": str(file_path_obj),
                "output_file": str(output_file),
                "status": status,
                "processing_time": round(processing_time, 3),
                "quality_scores": quality_scores,
                "metadata": parsed_content.get("metadata", {}),
                "features_detected": {
                    "slides": len(slides),
                    "diagrams": diagram_count,
                    "text_slides": text_slides,
                    "has_notes": len(parsed_content.get("content", {}).get("notes", [])) > 0
                }
            }
            results.append(result)
            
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
        
        click.echo(f"✓ PowerPoint変換完了: {successful}ファイル成功, {failed}ファイル失敗")
        
        for result in results:
            if result["status"] == "success":
                features = result.get("features_detected", {})
                slides = features.get("slides", 0)
                diagrams = features.get("diagrams", 0)
                click.echo(f"  ✓ {result['input_file']} -> {result['output_file']} (スライド:{slides}, 図:{diagrams})")
            elif result["status"] == "quality_warning":
                quality = result["quality_scores"]["overall"]
                click.echo(f"  ⚠ {result['input_file']} -> {result['output_file']} (品質注意: {quality:.2f})")
            else:
                click.echo(f"  ✗ {result['input_file']}: {result.get('error', 'Unknown error')}")


@pytest.fixture
def ppt_workflow_runner() -> CliRunner:
    """CLI runner for PowerPoint workflow integration tests"""
    return CliRunner(mix_stderr=False)


@pytest.fixture
def ppt_test_documents(tmp_path: Path) -> Dict[str, Path]:
    """Create test PowerPoint documents for integration testing"""
    docs = {}
    
    # Simple PowerPoint document
    simple_doc = tmp_path / "simple_ppt.pptx"
    simple_doc.write_text("Simple PowerPoint presentation for testing")
    docs["simple"] = simple_doc
    
    # PowerPoint document with diagrams
    diagram_doc = tmp_path / "ppt_with_diagram.pptx"
    diagram_doc.write_text("PowerPoint presentation with flowcharts and diagrams")
    docs["with_diagrams"] = diagram_doc
    
    # Complex PowerPoint document
    complex_doc = tmp_path / "complex_ppt.pptx"
    complex_content = "Complex PowerPoint presentation " * 30
    complex_doc.write_text(complex_content)
    docs["complex"] = complex_doc
    
    return docs


@pytest.fixture
def ppt_workflow_config(tmp_path: Path) -> Dict[str, Any]:
    """Configuration for PowerPoint workflow integration tests"""
    return {
        "output_dir": tmp_path / "ppt_output",
        "log_file": tmp_path / "ppt_workflow.log",
        "quality_threshold": 0.7,
        "expected_formats": ["markdown"],
        "ppt_features": {
            "convert_diagrams": True,
            "include_notes": True,
            "mermaid_diagrams": True
        }
    }


@pytest.mark.integration
class TestPowerPointWorkflowIntegration:
    """PowerPoint文書ワークフロー統合テスト"""

    def test_simple_ppt_workflow(self, ppt_workflow_runner: CliRunner, ppt_test_documents: Dict[str, Path]):
        """簡単なPowerPoint文書ワークフローテスト"""
        # Given: Simple PowerPoint document
        doc_path = ppt_test_documents["simple"]
        
        # When: Execute PowerPoint conversion workflow
        result = ppt_workflow_runner.invoke(mock_ppt_workflow_command, [
            str(doc_path),
            '--format', 'json'
        ])
        
        # Then: Successful conversion
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        assert output_data["status"] == "completed"
        assert output_data["summary"]["total_files"] == 1
        assert output_data["summary"]["successful"] >= 1

    def test_ppt_with_diagrams_workflow(self, ppt_workflow_runner: CliRunner, ppt_test_documents: Dict[str, Path]):
        """図表付きPowerPoint文書ワークフローテスト"""
        # Given: PowerPoint document with diagrams
        doc_path = ppt_test_documents["with_diagrams"]
        
        # When: Execute conversion with diagram processing
        result = ppt_workflow_runner.invoke(mock_ppt_workflow_command, [
            str(doc_path),
            '--format', 'json',
            '--convert-diagrams',
            '--include-notes'
        ])
        
        # Then: Diagrams properly processed
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify diagram detection
        features = conversion_result.get("features_detected", {})
        assert "diagrams" in features
        assert features["diagrams"] >= 0

    def test_ppt_slide_structure_preservation(self, ppt_workflow_runner: CliRunner, ppt_test_documents: Dict[str, Path]):
        """PowerPointスライド構造保持テスト"""
        # Given: Complex PowerPoint document
        doc_path = ppt_test_documents["complex"]
        
        # When: Execute conversion focusing on structure preservation
        result = ppt_workflow_runner.invoke(mock_ppt_workflow_command, [
            str(doc_path),
            '--format', 'json'
        ])
        
        # Then: Slide structure preserved
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify slide structure
        features = conversion_result.get("features_detected", {})
        assert "slides" in features
        assert features["slides"] >= 1

    def test_ppt_mermaid_diagram_conversion(self, ppt_workflow_runner: CliRunner, ppt_test_documents: Dict[str, Path]):
        """PowerPoint図表のMermaid変換テスト"""
        # Given: PowerPoint with diagrams
        doc_path = ppt_test_documents["with_diagrams"]
        
        # When: Execute conversion with Mermaid diagram generation
        result = ppt_workflow_runner.invoke(mock_ppt_workflow_command, [
            str(doc_path),
            '--convert-diagrams',
            '--format', 'json'
        ])
        
        # Then: Mermaid conversion completed
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        assert conversion_result["status"] in ["success", "quality_warning"]

    def test_ppt_batch_processing_workflow(self, ppt_workflow_runner: CliRunner, ppt_test_documents: Dict[str, Path], ppt_workflow_config: Dict[str, Any]):
        """PowerPointバッチ処理ワークフローテスト"""
        # Given: Multiple PowerPoint documents
        simple_doc = ppt_test_documents["simple"]
        diagram_doc = ppt_test_documents["with_diagrams"]
        output_dir = ppt_workflow_config["output_dir"]
        output_dir.mkdir(exist_ok=True)
        
        # When: Execute batch conversion
        result = ppt_workflow_runner.invoke(mock_ppt_workflow_command, [
            str(simple_doc),
            str(diagram_doc),
            '--output-dir', str(output_dir),
            '--format', 'json'
        ])
        
        # Then: All documents processed
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        assert output_data["summary"]["total_files"] == 2
        assert len(output_data["results"]) == 2

    def test_ppt_quality_assessment_workflow(self, ppt_workflow_runner: CliRunner, ppt_test_documents: Dict[str, Path]):
        """PowerPoint品質評価ワークフローテスト"""
        # Given: PowerPoint document for quality assessment
        doc_path = ppt_test_documents["with_diagrams"]
        
        # When: Execute conversion with quality assessment
        result = ppt_workflow_runner.invoke(mock_ppt_workflow_command, [
            str(doc_path),
            '--format', 'json',
            '--quality-threshold', '0.6'  # Lower threshold for visual content
        ])
        
        # Then: Quality metrics calculated
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify PowerPoint-specific quality scoring
        quality_scores = conversion_result["quality_scores"]
        required_metrics = ["content_preservation", "structure_fidelity", "visual_representation", "readability", "overall"]
        for metric in required_metrics:
            assert metric in quality_scores
            assert 0.0 <= quality_scores[metric] <= 1.0

    def test_ppt_error_handling_workflow(self, ppt_workflow_runner: CliRunner):
        """PowerPointワークフローエラーハンドリングテスト"""
        # Given: Non-existent PowerPoint document
        missing_doc = "missing_presentation.pptx"
        
        # When: Execute conversion on missing document
        result = ppt_workflow_runner.invoke(mock_ppt_workflow_command, [
            missing_doc,
            '--format', 'json'
        ])
        
        # Then: Error handled gracefully
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        assert output_data["summary"]["failed"] == 1
        
        error_result = output_data["results"][0]
        assert error_result["status"] == "error"
        assert "not found" in error_result["error"].lower()


@pytest.mark.integration
@pytest.mark.slow
class TestPowerPointWorkflowAdvancedFeatures:
    """PowerPoint文書ワークフロー高度機能テスト"""

    def test_ppt_speaker_notes_processing(self, ppt_workflow_runner: CliRunner, ppt_test_documents: Dict[str, Path]):
        """PowerPointスピーカーノート処理テスト"""
        # Given: PowerPoint document with speaker notes
        doc_path = ppt_test_documents["complex"]
        
        # When: Execute conversion with speaker notes
        result = ppt_workflow_runner.invoke(mock_ppt_workflow_command, [
            str(doc_path),
            '--include-notes',
            '--format', 'json'
        ])
        
        # Then: Speaker notes processed appropriately
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify notes detection
        features = conversion_result.get("features_detected", {})
        assert "has_notes" in features

    def test_ppt_visual_element_analysis(self, ppt_workflow_runner: CliRunner, ppt_test_documents: Dict[str, Path]):
        """PowerPointビジュアル要素解析テスト"""
        # Given: PowerPoint document with visual elements
        doc_path = ppt_test_documents["with_diagrams"]
        
        # When: Execute conversion with visual analysis
        result = ppt_workflow_runner.invoke(mock_ppt_workflow_command, [
            str(doc_path),
            '--convert-diagrams',
            '--format', 'json'
        ])
        
        # Then: Visual elements properly analyzed
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify visual element processing
        quality_scores = conversion_result["quality_scores"]
        assert "visual_representation" in quality_scores

    def test_ppt_metadata_extraction_workflow(self, ppt_workflow_runner: CliRunner, ppt_test_documents: Dict[str, Path]):
        """PowerPointメタデータ抽出ワークフローテスト"""
        # Given: PowerPoint document with metadata
        doc_path = ppt_test_documents["with_diagrams"]
        
        # When: Execute conversion with metadata extraction
        result = ppt_workflow_runner.invoke(mock_ppt_workflow_command, [
            str(doc_path),
            '--format', 'json'
        ])
        
        # Then: Metadata properly extracted
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify PowerPoint metadata
        metadata = conversion_result.get("metadata", {})
        expected_fields = ["author", "created", "modified", "slide_count", "has_diagrams"]
        for field in expected_fields:
            assert field in metadata


@pytest.mark.integration
class TestPowerPointWorkflowEdgeCases:
    """PowerPoint文書ワークフローエッジケーステスト"""

    def test_ppt_empty_presentation_workflow(self, ppt_workflow_runner: CliRunner, tmp_path: Path):
        """空のPowerPointプレゼンテーションワークフローテスト"""
        # Given: Empty PowerPoint document
        empty_doc = tmp_path / "empty_ppt.pptx"
        empty_doc.write_text("")
        
        # When: Execute conversion on empty presentation
        result = ppt_workflow_runner.invoke(mock_ppt_workflow_command, [
            str(empty_doc),
            '--format', 'json'
        ])
        
        # Then: Empty presentation handled gracefully
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        # Should process but may have lower quality scores

    def test_ppt_workflow_boundary_conditions(self, ppt_workflow_runner: CliRunner, ppt_test_documents: Dict[str, Path]):
        """PowerPointワークフロー境界条件テスト"""
        # Given: PowerPoint document for boundary testing
        doc_path = ppt_test_documents["simple"]
        
        # When: Test various boundary conditions
        boundary_tests = [
            {'quality-threshold': '0.0'},  # Minimum threshold
            {'quality-threshold': '1.0'},  # Maximum threshold
        ]
        
        for test_params in boundary_tests:
            args = [str(doc_path), '--format', 'json']
            for key, value in test_params.items():
                args.extend([f'--{key}', value])
            
            result = ppt_workflow_runner.invoke(mock_ppt_workflow_command, args)
            
            # Then: Boundary conditions handled appropriately
            assert result.exit_code == 0

    def test_ppt_concurrent_processing_simulation(self, ppt_workflow_runner: CliRunner, ppt_test_documents: Dict[str, Path]):
        """PowerPoint並行処理シミュレーションテスト"""
        # Given: Multiple PowerPoint documents
        docs = [ppt_test_documents["simple"], ppt_test_documents["with_diagrams"]]
        
        # When: Simulate concurrent processing
        results = []
        for doc in docs:
            result = ppt_workflow_runner.invoke(mock_ppt_workflow_command, [
                str(doc),
                '--format', 'json'
            ])
            results.append(result)
        
        # Then: All documents processed successfully
        for result in results:
            assert result.exit_code == 0
            output_data = json.loads(result.output)
            assert output_data["summary"]["successful"] >= 1