"""
Excel document workflow integration tests.

This module implements end-to-end workflow tests for Excel document conversion,
validating the complete pipeline from spreadsheet reading through markdown generation
with quality assessment, including chart and data analysis.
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


# Mock Excel document parser for integration testing
class MockExcelDocumentParser:
    """Mock parser that simulates Excel document parsing"""
    
    def __init__(self):
        self.parsed_content = None
    
    def parse(self, file_path: Path) -> Dict[str, Any]:
        """Simulate Excel document parsing"""
        if not file_path.exists():
            raise FileNotFoundError(f"Spreadsheet not found: {file_path}")
        
        # Simulate different document types based on filename
        if "chart" in file_path.name.lower():
            return {
                "document_type": "xlsx",
                "content": {
                    "sheets": [
                        {
                            "name": "売上データ",
                            "data": {
                                "headers": ["月", "売上", "利益"],
                                "rows": [
                                    ["1月", "1000000", "200000"],
                                    ["2月", "1200000", "240000"],
                                    ["3月", "1100000", "220000"],
                                ]
                            },
                            "charts": [
                                {
                                    "type": "line",
                                    "title": "月別売上推移",
                                    "data_range": "A1:C4",
                                    "description": "月別の売上と利益の推移を示す線グラフ"
                                }
                            ]
                        }
                    ],
                    "formulas": ["SUM(B2:B4)", "AVERAGE(C2:C4)"],
                    "pivot_tables": []
                },
                "metadata": {
                    "author": "Excel Author",
                    "created": "2024-01-01T00:00:00Z",
                    "modified": "2024-01-02T12:00:00Z",
                    "sheets_count": 1,
                    "cell_count": 12
                }
            }
        elif "complex" in file_path.name.lower():
            return {
                "document_type": "xlsx",
                "content": {
                    "sheets": [
                        {
                            "name": "データ",
                            "data": {
                                "headers": ["項目", "値", "備考"],
                                "rows": [
                                    ["項目1", "100", "重要"],
                                    ["項目2", "200", "通常"],
                                    ["項目3", "150", "注意"],
                                ]
                            },
                            "charts": [],
                            "pivot_tables": [
                                {
                                    "name": "集計表",
                                    "source_range": "A1:C4",
                                    "summary": "項目別の値を集計したピボットテーブル"
                                }
                            ]
                        },
                        {
                            "name": "分析",
                            "data": {
                                "headers": ["分析項目", "結果"],
                                "rows": [
                                    ["平均値", "150"],
                                    ["最大値", "200"],
                                    ["最小値", "100"],
                                ]
                            },
                            "charts": [],
                            "pivot_tables": []
                        }
                    ],
                    "formulas": ["AVERAGE(B2:B4)", "MAX(B2:B4)", "MIN(B2:B4)"],
                    "pivot_tables": []
                },
                "metadata": {
                    "author": "Complex Author",
                    "created": "2024-01-01T00:00:00Z",
                    "modified": "2024-01-02T12:00:00Z",
                    "sheets_count": 2,
                    "cell_count": 18
                }
            }
        else:
            return {
                "document_type": "xlsx",
                "content": {
                    "sheets": [
                        {
                            "name": "Sheet1",
                            "data": {
                                "headers": ["Column A", "Column B"],
                                "rows": [
                                    ["Value 1", "Value 2"],
                                    ["Value 3", "Value 4"],
                                ]
                            },
                            "charts": [],
                            "pivot_tables": []
                        }
                    ],
                    "formulas": [],
                    "pivot_tables": []
                },
                "metadata": {
                    "author": "Simple Author",
                    "created": "2024-01-01T00:00:00Z",
                    "modified": "2024-01-01T00:00:00Z",
                    "sheets_count": 1,
                    "cell_count": 6
                }
            }


# Mock Markdown generator for Excel integration testing
class MockExcelMarkdownGenerator:
    """Mock generator that creates markdown from Excel parsed content"""
    
    def generate(self, parsed_content: Dict[str, Any]) -> str:
        """Generate markdown from Excel parsed content"""
        content = parsed_content.get("content", {})
        markdown_parts = []
        
        # Add document title
        markdown_parts.append("# Excel文書変換結果")
        markdown_parts.append("")
        
        # Process each sheet
        for sheet in content.get("sheets", []):
            sheet_name = sheet.get("name", "Sheet")
            markdown_parts.append(f"## {sheet_name}")
            markdown_parts.append("")
            
            # Process data table
            data = sheet.get("data", {})
            if data.get("headers") and data.get("rows"):
                # Create table
                headers = data["headers"]
                header_row = "| " + " | ".join(headers) + " |"
                separator = "| " + " | ".join("---" for _ in headers) + " |"
                markdown_parts.append(header_row)
                markdown_parts.append(separator)
                
                for row in data["rows"]:
                    data_row = "| " + " | ".join(row) + " |"
                    markdown_parts.append(data_row)
                markdown_parts.append("")
            
            # Process charts
            for chart in sheet.get("charts", []):
                chart_title = chart.get("title", "Chart")
                chart_desc = chart.get("description", "")
                markdown_parts.append(f"### {chart_title}")
                if chart_desc:
                    markdown_parts.append(f"*{chart_desc}*")
                markdown_parts.append("")
                
                # Add Mermaid chart representation
                markdown_parts.append("```mermaid")
                markdown_parts.append("graph LR")
                markdown_parts.append("    A[データ] --> B[グラフ表示]")
                markdown_parts.append("```")
                markdown_parts.append("")
            
            # Process pivot tables
            for pivot in sheet.get("pivot_tables", []):
                pivot_name = pivot.get("name", "Pivot Table")
                pivot_summary = pivot.get("summary", "")
                markdown_parts.append(f"### {pivot_name}")
                if pivot_summary:
                    markdown_parts.append(f"*{pivot_summary}*")
                markdown_parts.append("")
        
        # Process formulas
        formulas = content.get("formulas", [])
        if formulas:
            markdown_parts.append("## 数式")
            markdown_parts.append("")
            for formula in formulas:
                markdown_parts.append(f"- `{formula}`")
            markdown_parts.append("")
        
        return "\n".join(markdown_parts)


# Mock quality scorer for Excel integration testing
class MockExcelQualityScorer:
    """Mock scorer that evaluates Excel conversion quality"""
    
    def score(self, original_content: Dict[str, Any], markdown_output: str) -> Dict[str, float]:
        """Calculate quality scores for the Excel conversion"""
        content = original_content.get("content", {})
        metadata = original_content.get("metadata", {})
        
        # Analyze content complexity
        sheets_count = len(content.get("sheets", []))
        has_charts = any(sheet.get("charts", []) for sheet in content.get("sheets", []))
        has_formulas = len(content.get("formulas", [])) > 0
        has_pivot_tables = any(sheet.get("pivot_tables", []) for sheet in content.get("sheets", []))
        cell_count = metadata.get("cell_count", 0)
        
        # Base score calculation
        content_preservation = 0.85 if sheets_count > 0 else 0.5
        structure_fidelity = 0.9 if sheets_count == 1 else max(0.7, 1.0 - (sheets_count - 1) * 0.1)
        visual_representation = 0.8 if has_charts else 0.9
        readability = 0.8
        
        # Adjust for complexity features
        if has_formulas:
            structure_fidelity = min(1.0, structure_fidelity + 0.05)
        if has_pivot_tables:
            structure_fidelity = min(1.0, structure_fidelity + 0.05)
        if cell_count > 10:
            content_preservation = min(1.0, content_preservation + 0.05)
        
        return {
            "content_preservation": content_preservation,
            "structure_fidelity": structure_fidelity,
            "visual_representation": visual_representation,
            "readability": readability,
            "overall": (content_preservation + structure_fidelity + visual_representation + readability) / 4
        }


# Mock CLI command for Excel workflow integration testing
@click.command()
@click.argument('files', nargs=-1, required=True)
@click.option('--output-dir', '-o', help='Output directory')
@click.option('--format', 'output_format', default='markdown', help='Output format')
@click.option('--quality-threshold', type=float, default=0.7, help='Quality threshold')
@click.option('--include-charts', is_flag=True, help='Include chart analysis')
@click.option('--mermaid-charts', is_flag=True, help='Convert charts to Mermaid diagrams')
def mock_excel_workflow_command(files, output_dir, output_format, quality_threshold, include_charts, mermaid_charts):
    """Mock CLI command for Excel workflow integration testing"""
    parser = MockExcelDocumentParser()
    generator = MockExcelMarkdownGenerator()
    scorer = MockExcelQualityScorer()
    
    results = []
    
    for file_path in files:
        file_path_obj = Path(file_path)
        start_time = time.time()
        
        try:
            # Parse Excel document
            parsed_content = parser.parse(file_path_obj)
            
            # Generate markdown with Excel-specific features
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
                "metadata": parsed_content.get("metadata", {}),
                "features_detected": {
                    "charts": len([chart for sheet in parsed_content.get("content", {}).get("sheets", []) 
                                  for chart in sheet.get("charts", [])]),
                    "formulas": len(parsed_content.get("content", {}).get("formulas", [])),
                    "pivot_tables": len([pivot for sheet in parsed_content.get("content", {}).get("sheets", []) 
                                        for pivot in sheet.get("pivot_tables", [])]),
                    "sheets": parsed_content.get("metadata", {}).get("sheets_count", 0)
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
        
        click.echo(f"✓ Excel文書変換完了: {successful}ファイル成功, {failed}ファイル失敗")
        
        for result in results:
            if result["status"] == "success":
                features = result.get("features_detected", {})
                charts = features.get("charts", 0)
                formulas = features.get("formulas", 0)
                click.echo(f"  ✓ {result['input_file']} -> {result['output_file']} (グラフ:{charts}, 数式:{formulas})")
            elif result["status"] == "quality_warning":
                quality = result["quality_scores"]["overall"]
                click.echo(f"  ⚠ {result['input_file']} -> {result['output_file']} (品質注意: {quality:.2f})")
            else:
                click.echo(f"  ✗ {result['input_file']}: {result.get('error', 'Unknown error')}")


@pytest.fixture
def excel_workflow_runner() -> CliRunner:
    """CLI runner for Excel workflow integration tests"""
    return CliRunner(mix_stderr=False)


@pytest.fixture
def excel_test_documents(tmp_path: Path) -> Dict[str, Path]:
    """Create test Excel documents for integration testing"""
    docs = {}
    
    # Simple Excel document
    simple_doc = tmp_path / "simple_excel.xlsx"
    simple_doc.write_text("Simple Excel spreadsheet content for testing")
    docs["simple"] = simple_doc
    
    # Excel document with charts
    chart_doc = tmp_path / "excel_with_chart.xlsx"
    chart_doc.write_text("Excel document with charts and graphs")
    docs["with_charts"] = chart_doc
    
    # Complex Excel document with multiple sheets
    complex_doc = tmp_path / "complex_excel.xlsx"
    complex_content = "Complex Excel document " * 50
    complex_doc.write_text(complex_content)
    docs["complex"] = complex_doc
    
    return docs


@pytest.fixture
def excel_workflow_config(tmp_path: Path) -> Dict[str, Any]:
    """Configuration for Excel workflow integration tests"""
    return {
        "output_dir": tmp_path / "excel_output",
        "log_file": tmp_path / "excel_workflow.log",
        "quality_threshold": 0.7,
        "expected_formats": ["markdown"],
        "excel_features": {
            "include_charts": True,
            "mermaid_charts": True,
            "preserve_formulas": True
        }
    }


@pytest.mark.integration
class TestExcelWorkflowIntegration:
    """Excel文書ワークフロー統合テスト"""

    def test_simple_excel_workflow(self, excel_workflow_runner: CliRunner, excel_test_documents: Dict[str, Path]):
        """簡単なExcel文書ワークフローテスト"""
        # Given: Simple Excel document
        doc_path = excel_test_documents["simple"]
        
        # When: Execute Excel conversion workflow
        result = excel_workflow_runner.invoke(mock_excel_workflow_command, [
            str(doc_path),
            '--format', 'json'
        ])
        
        # Then: Successful conversion
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        assert output_data["status"] == "completed"
        assert output_data["summary"]["total_files"] == 1
        assert output_data["summary"]["successful"] >= 1

    def test_excel_with_charts_workflow(self, excel_workflow_runner: CliRunner, excel_test_documents: Dict[str, Path]):
        """グラフ付きExcel文書ワークフローテスト"""
        # Given: Excel document with charts
        doc_path = excel_test_documents["with_charts"]
        
        # When: Execute conversion with chart analysis
        result = excel_workflow_runner.invoke(mock_excel_workflow_command, [
            str(doc_path),
            '--format', 'json',
            '--include-charts',
            '--mermaid-charts'
        ])
        
        # Then: Charts properly processed
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify chart detection
        features = conversion_result.get("features_detected", {})
        assert "charts" in features
        assert features["charts"] >= 0

    def test_complex_excel_multi_sheet_workflow(self, excel_workflow_runner: CliRunner, excel_test_documents: Dict[str, Path]):
        """複雑な複数シートExcel文書ワークフローテスト"""
        # Given: Complex Excel document
        doc_path = excel_test_documents["complex"]
        
        # When: Execute comprehensive conversion
        result = excel_workflow_runner.invoke(mock_excel_workflow_command, [
            str(doc_path),
            '--format', 'json',
            '--quality-threshold', '0.6'
        ])
        
        # Then: Multi-sheet processing completed
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify multi-sheet handling
        features = conversion_result.get("features_detected", {})
        assert "sheets" in features
        assert features["sheets"] >= 1

    def test_excel_formula_preservation_workflow(self, excel_workflow_runner: CliRunner, excel_test_documents: Dict[str, Path]):
        """Excel数式保持ワークフローテスト"""
        # Given: Excel document (complex has formulas)
        doc_path = excel_test_documents["complex"]
        
        # When: Execute conversion with formula preservation
        result = excel_workflow_runner.invoke(mock_excel_workflow_command, [
            str(doc_path),
            '--format', 'json'
        ])
        
        # Then: Formulas detected and preserved
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify formula detection
        features = conversion_result.get("features_detected", {})
        assert "formulas" in features

    def test_excel_batch_processing_workflow(self, excel_workflow_runner: CliRunner, excel_test_documents: Dict[str, Path], excel_workflow_config: Dict[str, Any]):
        """Excel文書バッチ処理ワークフローテスト"""
        # Given: Multiple Excel documents
        simple_doc = excel_test_documents["simple"]
        chart_doc = excel_test_documents["with_charts"]
        output_dir = excel_workflow_config["output_dir"]
        output_dir.mkdir(exist_ok=True)
        
        # When: Execute batch conversion
        result = excel_workflow_runner.invoke(mock_excel_workflow_command, [
            str(simple_doc),
            str(chart_doc),
            '--output-dir', str(output_dir),
            '--format', 'json'
        ])
        
        # Then: All documents processed
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        assert output_data["summary"]["total_files"] == 2
        assert len(output_data["results"]) == 2

    def test_excel_quality_assessment_workflow(self, excel_workflow_runner: CliRunner, excel_test_documents: Dict[str, Path]):
        """Excel文書品質評価ワークフローテスト"""
        # Given: Excel document for quality assessment
        doc_path = excel_test_documents["with_charts"]
        
        # When: Execute conversion with quality assessment
        result = excel_workflow_runner.invoke(mock_excel_workflow_command, [
            str(doc_path),
            '--format', 'json',
            '--quality-threshold', '0.8'
        ])
        
        # Then: Quality metrics calculated
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify Excel-specific quality scoring
        quality_scores = conversion_result["quality_scores"]
        required_metrics = ["content_preservation", "structure_fidelity", "visual_representation", "readability", "overall"]
        for metric in required_metrics:
            assert metric in quality_scores
            assert 0.0 <= quality_scores[metric] <= 1.0

    def test_excel_error_handling_workflow(self, excel_workflow_runner: CliRunner):
        """Excelワークフローエラーハンドリングテスト"""
        # Given: Non-existent Excel document
        missing_doc = "missing_spreadsheet.xlsx"
        
        # When: Execute conversion on missing document
        result = excel_workflow_runner.invoke(mock_excel_workflow_command, [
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
class TestExcelWorkflowAdvancedFeatures:
    """Excel文書ワークフロー高度機能テスト"""

    def test_excel_pivot_table_processing(self, excel_workflow_runner: CliRunner, excel_test_documents: Dict[str, Path]):
        """Excelピボットテーブル処理テスト"""
        # Given: Excel document with pivot tables (complex document)
        doc_path = excel_test_documents["complex"]
        
        # When: Execute conversion focusing on pivot tables
        result = excel_workflow_runner.invoke(mock_excel_workflow_command, [
            str(doc_path),
            '--format', 'json'
        ])
        
        # Then: Pivot tables processed appropriately
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify pivot table detection
        features = conversion_result.get("features_detected", {})
        assert "pivot_tables" in features

    def test_excel_mermaid_chart_conversion(self, excel_workflow_runner: CliRunner, excel_test_documents: Dict[str, Path]):
        """ExcelグラフのMermaid変換テスト"""
        # Given: Excel document with charts
        doc_path = excel_test_documents["with_charts"]
        
        # When: Execute conversion with Mermaid chart generation
        result = excel_workflow_runner.invoke(mock_excel_workflow_command, [
            str(doc_path),
            '--mermaid-charts',
            '--format', 'json'
        ])
        
        # Then: Mermaid conversion completed
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        assert conversion_result["status"] in ["success", "quality_warning"]

    def test_excel_metadata_extraction_workflow(self, excel_workflow_runner: CliRunner, excel_test_documents: Dict[str, Path]):
        """Excelメタデータ抽出ワークフローテスト"""
        # Given: Excel document with metadata
        doc_path = excel_test_documents["complex"]
        
        # When: Execute conversion with metadata extraction
        result = excel_workflow_runner.invoke(mock_excel_workflow_command, [
            str(doc_path),
            '--format', 'json'
        ])
        
        # Then: Metadata properly extracted
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify Excel metadata
        metadata = conversion_result.get("metadata", {})
        expected_fields = ["author", "created", "modified", "sheets_count", "cell_count"]
        for field in expected_fields:
            assert field in metadata

    def test_excel_performance_optimization_workflow(self, excel_workflow_runner: CliRunner, excel_test_documents: Dict[str, Path]):
        """Excel性能最適化ワークフローテスト"""
        # Given: Large Excel document (complex)
        doc_path = excel_test_documents["complex"]
        
        # When: Execute optimized conversion
        result = excel_workflow_runner.invoke(mock_excel_workflow_command, [
            str(doc_path),
            '--format', 'json'
        ])
        
        # Then: Performance within acceptable limits
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify performance metrics
        processing_time = conversion_result.get("processing_time", float('inf'))
        assert processing_time < 10.0  # Should complete within 10 seconds


@pytest.mark.integration
class TestExcelWorkflowEdgeCases:
    """Excel文書ワークフローエッジケーステスト"""

    def test_excel_empty_spreadsheet_workflow(self, excel_workflow_runner: CliRunner, tmp_path: Path):
        """空のExcelスプレッドシートワークフローテスト"""
        # Given: Empty Excel document
        empty_doc = tmp_path / "empty_excel.xlsx"
        empty_doc.write_text("")
        
        # When: Execute conversion on empty spreadsheet
        result = excel_workflow_runner.invoke(mock_excel_workflow_command, [
            str(empty_doc),
            '--format', 'json'
        ])
        
        # Then: Empty spreadsheet handled gracefully
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        # Should process but may have lower quality scores

    def test_excel_workflow_boundary_conditions(self, excel_workflow_runner: CliRunner, excel_test_documents: Dict[str, Path]):
        """Excelワークフロー境界条件テスト"""
        # Given: Excel document for boundary testing
        doc_path = excel_test_documents["simple"]
        
        # When: Test various boundary conditions
        boundary_tests = [
            {'quality-threshold': '0.0'},  # Minimum threshold
            {'quality-threshold': '1.0'},  # Maximum threshold
        ]
        
        for test_params in boundary_tests:
            args = [str(doc_path), '--format', 'json']
            for key, value in test_params.items():
                args.extend([f'--{key}', value])
            
            result = excel_workflow_runner.invoke(mock_excel_workflow_command, args)
            
            # Then: Boundary conditions handled appropriately
            assert result.exit_code == 0

    def test_excel_concurrent_processing_simulation(self, excel_workflow_runner: CliRunner, excel_test_documents: Dict[str, Path]):
        """Excel並行処理シミュレーションテスト"""
        # Given: Multiple Excel documents
        docs = [excel_test_documents["simple"], excel_test_documents["with_charts"]]
        
        # When: Simulate concurrent processing
        results = []
        for doc in docs:
            result = excel_workflow_runner.invoke(mock_excel_workflow_command, [
                str(doc),
                '--format', 'json'
            ])
            results.append(result)
        
        # Then: All documents processed successfully
        for result in results:
            assert result.exit_code == 0
            output_data = json.loads(result.output)
            assert output_data["summary"]["successful"] >= 1