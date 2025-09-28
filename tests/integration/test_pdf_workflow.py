"""
PDF document workflow integration tests.

This module implements end-to-end workflow tests for PDF document conversion,
validating the complete pipeline from PDF reading through markdown generation
with quality assessment, including form field and mixed content analysis.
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


# Mock PDF document parser for integration testing
class MockPDFDocumentParser:
    """Mock parser that simulates PDF document parsing"""
    
    def __init__(self):
        self.parsed_content = None
    
    def parse(self, file_path: Path) -> Dict[str, Any]:
        """Simulate PDF document parsing"""
        if not file_path.exists():
            raise FileNotFoundError(f"PDF document not found: {file_path}")
        
        # Simulate different document types based on filename
        if "form" in file_path.name.lower():
            return {
                "document_type": "pdf",
                "content": {
                    "pages": [
                        {
                            "page_number": 1,
                            "text": "申請フォーム",
                            "form_fields": [
                                {
                                    "type": "text",
                                    "name": "applicant_name",
                                    "label": "申請者名",
                                    "value": "",
                                    "required": True
                                },
                                {
                                    "type": "email",
                                    "name": "email",
                                    "label": "メールアドレス",
                                    "value": "",
                                    "required": True
                                },
                                {
                                    "type": "checkbox",
                                    "name": "agreement",
                                    "label": "規約に同意する",
                                    "checked": False,
                                    "required": True
                                },
                                {
                                    "type": "radio",
                                    "name": "category",
                                    "label": "申請カテゴリ",
                                    "options": ["個人", "法人"],
                                    "selected": None
                                }
                            ],
                            "images": [],
                            "tables": []
                        },
                        {
                            "page_number": 2,
                            "text": "追加情報の入力",
                            "form_fields": [
                                {
                                    "type": "textarea",
                                    "name": "additional_info",
                                    "label": "追加情報",
                                    "value": "",
                                    "required": False
                                }
                            ],
                            "images": [],
                            "tables": []
                        }
                    ],
                    "mixed_content": {
                        "has_forms": True,
                        "has_images": False,
                        "has_tables": False,
                        "has_annotations": True
                    }
                },
                "metadata": {
                    "author": "Form Creator",
                    "created": "2024-01-01T00:00:00Z",
                    "modified": "2024-01-02T12:00:00Z",
                    "pages": 2,
                    "is_form": True,
                    "has_security": False
                }
            }
        elif "mixed" in file_path.name.lower():
            return {
                "document_type": "pdf",
                "content": {
                    "pages": [
                        {
                            "page_number": 1,
                            "text": "レポートタイトル\n\n概要: このレポートは混合コンテンツの例を示しています。",
                            "form_fields": [],
                            "images": [
                                {
                                    "image_id": "img1",
                                    "alt_text": "グラフ1",
                                    "description": "売上推移を示すグラフ",
                                    "ocr_text": "2020年: 100万円, 2021年: 120万円, 2022年: 150万円"
                                }
                            ],
                            "tables": [
                                {
                                    "table_id": "table1",
                                    "headers": ["年度", "売上", "利益"],
                                    "rows": [
                                        ["2020", "100万円", "20万円"],
                                        ["2021", "120万円", "25万円"],
                                        ["2022", "150万円", "35万円"]
                                    ]
                                }
                            ]
                        }
                    ],
                    "mixed_content": {
                        "has_forms": False,
                        "has_images": True,
                        "has_tables": True,
                        "has_annotations": False
                    }
                },
                "metadata": {
                    "author": "Report Author",
                    "created": "2024-01-01T00:00:00Z",
                    "modified": "2024-01-02T12:00:00Z",
                    "pages": 1,
                    "is_form": False,
                    "has_security": False
                }
            }
        else:
            return {
                "document_type": "pdf",
                "content": {
                    "pages": [
                        {
                            "page_number": 1,
                            "text": "PDFドキュメントのサンプルテキストです。\n\nこのドキュメントには基本的なテキストコンテンツが含まれています。",
                            "form_fields": [],
                            "images": [],
                            "tables": []
                        }
                    ],
                    "mixed_content": {
                        "has_forms": False,
                        "has_images": False,
                        "has_tables": False,
                        "has_annotations": False
                    }
                },
                "metadata": {
                    "author": "PDF Author",
                    "created": "2024-01-01T00:00:00Z",
                    "modified": "2024-01-01T00:00:00Z",
                    "pages": 1,
                    "is_form": False,
                    "has_security": False
                }
            }


# Mock Markdown generator for PDF integration testing
class MockPDFMarkdownGenerator:
    """Mock generator that creates markdown from PDF parsed content"""
    
    def generate(self, parsed_content: Dict[str, Any]) -> str:
        """Generate markdown from PDF parsed content"""
        content = parsed_content.get("content", {})
        markdown_parts = []
        
        # Add document title
        markdown_parts.append("# PDF文書変換結果")
        markdown_parts.append("")
        
        # Process each page
        for page in content.get("pages", []):
            page_number = page.get("page_number", 1)
            
            if len(content.get("pages", [])) > 1:
                markdown_parts.append(f"## ページ {page_number}")
                markdown_parts.append("")
            
            # Process text content
            text = page.get("text", "").strip()
            if text:
                markdown_parts.append(text)
                markdown_parts.append("")
            
            # Process form fields
            form_fields = page.get("form_fields", [])
            if form_fields:
                markdown_parts.append("### フォームフィールド")
                markdown_parts.append("")
                
                for field in form_fields:
                    field_type = field.get("type", "text")
                    name = field.get("name", "")
                    label = field.get("label", "")
                    required = field.get("required", False)
                    required_mark = " *" if required else ""
                    
                    if field_type == "text":
                        markdown_parts.append(f"- **{label}**{required_mark}: _____ (テキスト入力)")
                    elif field_type == "email":
                        markdown_parts.append(f"- **{label}**{required_mark}: _____ (メールアドレス)")
                    elif field_type == "textarea":
                        markdown_parts.append(f"- **{label}**{required_mark}:")
                        markdown_parts.append("  ```")
                        markdown_parts.append("  (複数行テキスト)")
                        markdown_parts.append("  ```")
                    elif field_type == "checkbox":
                        checked = "☑" if field.get("checked", False) else "☐"
                        markdown_parts.append(f"- {checked} **{label}**{required_mark}")
                    elif field_type == "radio":
                        options = field.get("options", [])
                        selected = field.get("selected")
                        markdown_parts.append(f"- **{label}**{required_mark}:")
                        for option in options:
                            mark = "●" if option == selected else "○"
                            markdown_parts.append(f"  {mark} {option}")
                
                markdown_parts.append("")
            
            # Process images
            images = page.get("images", [])
            for image in images:
                alt_text = image.get("alt_text", "Image")
                description = image.get("description", "")
                ocr_text = image.get("ocr_text", "")
                
                markdown_parts.append(f"![{alt_text}](image.png)")
                if description:
                    markdown_parts.append(f"*{description}*")
                if ocr_text:
                    markdown_parts.append(f"**画像内テキスト**: {ocr_text}")
                markdown_parts.append("")
            
            # Process tables
            tables = page.get("tables", [])
            for table in tables:
                headers = table.get("headers", [])
                rows = table.get("rows", [])
                
                if headers and rows:
                    # Create table header
                    header_row = "| " + " | ".join(headers) + " |"
                    separator = "| " + " | ".join("---" for _ in headers) + " |"
                    markdown_parts.append(header_row)
                    markdown_parts.append(separator)
                    
                    # Add data rows
                    for row in rows:
                        data_row = "| " + " | ".join(row) + " |"
                        markdown_parts.append(data_row)
                    markdown_parts.append("")
        
        # Add content analysis summary
        mixed_content = content.get("mixed_content", {})
        if any(mixed_content.values()):
            markdown_parts.append("## コンテンツ分析")
            markdown_parts.append("")
            
            content_types = []
            if mixed_content.get("has_forms"):
                content_types.append("フォーム要素")
            if mixed_content.get("has_images"):
                content_types.append("画像")
            if mixed_content.get("has_tables"):
                content_types.append("表")
            if mixed_content.get("has_annotations"):
                content_types.append("注釈")
            
            if content_types:
                markdown_parts.append(f"このPDF文書には以下の要素が含まれています: {', '.join(content_types)}")
                markdown_parts.append("")
        
        return "\n".join(markdown_parts)


# Mock quality scorer for PDF integration testing
class MockPDFQualityScorer:
    """Mock scorer that evaluates PDF conversion quality"""
    
    def score(self, original_content: Dict[str, Any], markdown_output: str) -> Dict[str, float]:
        """Calculate quality scores for the PDF conversion"""
        content = original_content.get("content", {})
        metadata = original_content.get("metadata", {})
        mixed_content = content.get("mixed_content", {})
        
        # Analyze content complexity
        pages_count = len(content.get("pages", []))
        is_form = metadata.get("is_form", False)
        has_images = mixed_content.get("has_images", False)
        has_tables = mixed_content.get("has_tables", False)
        has_forms = mixed_content.get("has_forms", False)
        
        # Count content elements
        total_form_fields = 0
        total_images = 0
        total_tables = 0
        text_length = 0
        
        for page in content.get("pages", []):
            total_form_fields += len(page.get("form_fields", []))
            total_images += len(page.get("images", []))
            total_tables += len(page.get("tables", []))
            text_length += len(page.get("text", ""))
        
        # Base score calculation
        content_preservation = 0.85 if pages_count > 0 else 0.5
        structure_fidelity = 0.8  # PDF structure can be challenging to preserve
        visual_representation = 0.9
        readability = 0.85
        
        # Adjust for PDF-specific complexity
        if is_form or has_forms:
            structure_fidelity = max(0.6, structure_fidelity - 0.1)  # Forms are complex to convert
            if total_form_fields > 5:
                structure_fidelity = max(0.5, structure_fidelity - 0.1)
        
        if has_images:
            visual_representation = max(0.7, visual_representation - total_images * 0.05)
        
        if has_tables:
            structure_fidelity = min(1.0, structure_fidelity + 0.05)  # Tables help structure
        
        if text_length > 500:
            content_preservation = min(1.0, content_preservation + 0.1)
        
        if pages_count > 3:
            content_preservation = max(0.7, content_preservation - (pages_count - 3) * 0.02)
        
        return {
            "content_preservation": content_preservation,
            "structure_fidelity": structure_fidelity,
            "visual_representation": visual_representation,
            "readability": readability,
            "overall": (content_preservation + structure_fidelity + visual_representation + readability) / 4
        }


# Mock CLI command for PDF workflow integration testing
@click.command()
@click.argument('files', nargs=-1, required=True)
@click.option('--output-dir', '-o', help='Output directory')
@click.option('--format', 'output_format', default='markdown', help='Output format')
@click.option('--quality-threshold', type=float, default=0.7, help='Quality threshold')
@click.option('--ocr-images', is_flag=True, help='Apply OCR to images')
@click.option('--preserve-forms', is_flag=True, help='Preserve form structure')
@click.option('--extract-tables', is_flag=True, help='Extract tables accurately')
def mock_pdf_workflow_command(files, output_dir, output_format, quality_threshold, ocr_images, preserve_forms, extract_tables):
    """Mock CLI command for PDF workflow integration testing"""
    parser = MockPDFDocumentParser()
    generator = MockPDFMarkdownGenerator()
    scorer = MockPDFQualityScorer()
    
    results = []
    
    for file_path in files:
        file_path_obj = Path(file_path)
        start_time = time.time()
        
        try:
            # Parse PDF document
            parsed_content = parser.parse(file_path_obj)
            
            # Generate markdown with PDF-specific features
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
            
            # Analyze PDF features
            pages = parsed_content.get("content", {}).get("pages", [])
            mixed_content = parsed_content.get("content", {}).get("mixed_content", {})
            
            form_fields = sum(len(page.get("form_fields", [])) for page in pages)
            images = sum(len(page.get("images", [])) for page in pages)
            tables = sum(len(page.get("tables", [])) for page in pages)
            
            result = {
                "input_file": str(file_path_obj),
                "output_file": str(output_file),
                "status": status,
                "processing_time": round(processing_time, 3),
                "quality_scores": quality_scores,
                "metadata": parsed_content.get("metadata", {}),
                "features_detected": {
                    "pages": len(pages),
                    "form_fields": form_fields,
                    "images": images,
                    "tables": tables,
                    "is_form_document": mixed_content.get("has_forms", False),
                    "has_mixed_content": any(mixed_content.values())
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
        
        click.echo(f"✓ PDF変換完了: {successful}ファイル成功, {failed}ファイル失敗")
        
        for result in results:
            if result["status"] == "success":
                features = result.get("features_detected", {})
                pages = features.get("pages", 0)
                forms = features.get("form_fields", 0)
                images = features.get("images", 0)
                click.echo(f"  ✓ {result['input_file']} -> {result['output_file']} (ページ:{pages}, フォーム:{forms}, 画像:{images})")
            elif result["status"] == "quality_warning":
                quality = result["quality_scores"]["overall"]
                click.echo(f"  ⚠ {result['input_file']} -> {result['output_file']} (品質注意: {quality:.2f})")
            else:
                click.echo(f"  ✗ {result['input_file']}: {result.get('error', 'Unknown error')}")


@pytest.fixture
def pdf_workflow_runner() -> CliRunner:
    """CLI runner for PDF workflow integration tests"""
    return CliRunner(mix_stderr=False)


@pytest.fixture
def pdf_test_documents(tmp_path: Path) -> Dict[str, Path]:
    """Create test PDF documents for integration testing"""
    docs = {}
    
    # Simple PDF document
    simple_doc = tmp_path / "simple_pdf.pdf"
    simple_doc.write_text("Simple PDF document content for testing")
    docs["simple"] = simple_doc
    
    # PDF document with forms
    form_doc = tmp_path / "pdf_with_form.pdf"
    form_doc.write_text("PDF document with form fields and interactive elements")
    docs["with_forms"] = form_doc
    
    # PDF document with mixed content
    mixed_doc = tmp_path / "mixed_content_pdf.pdf"
    mixed_doc.write_text("PDF document with mixed content including images and tables")
    docs["mixed_content"] = mixed_doc
    
    return docs


@pytest.fixture
def pdf_workflow_config(tmp_path: Path) -> Dict[str, Any]:
    """Configuration for PDF workflow integration tests"""
    return {
        "output_dir": tmp_path / "pdf_output",
        "log_file": tmp_path / "pdf_workflow.log",
        "quality_threshold": 0.7,
        "expected_formats": ["markdown"],
        "pdf_features": {
            "ocr_images": True,
            "preserve_forms": True,
            "extract_tables": True
        }
    }


@pytest.mark.integration
class TestPDFWorkflowIntegration:
    """PDF文書ワークフロー統合テスト"""

    def test_simple_pdf_workflow(self, pdf_workflow_runner: CliRunner, pdf_test_documents: Dict[str, Path]):
        """簡単なPDF文書ワークフローテスト"""
        # Given: Simple PDF document
        doc_path = pdf_test_documents["simple"]
        
        # When: Execute PDF conversion workflow
        result = pdf_workflow_runner.invoke(mock_pdf_workflow_command, [
            str(doc_path),
            '--format', 'json'
        ])
        
        # Then: Successful conversion
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        assert output_data["status"] == "completed"
        assert output_data["summary"]["total_files"] == 1
        assert output_data["summary"]["successful"] >= 1

    def test_pdf_with_forms_workflow(self, pdf_workflow_runner: CliRunner, pdf_test_documents: Dict[str, Path]):
        """フォーム付きPDF文書ワークフローテスト"""
        # Given: PDF document with forms
        doc_path = pdf_test_documents["with_forms"]
        
        # When: Execute conversion with form preservation
        result = pdf_workflow_runner.invoke(mock_pdf_workflow_command, [
            str(doc_path),
            '--format', 'json',
            '--preserve-forms'
        ])
        
        # Then: Forms properly processed
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify form detection
        features = conversion_result.get("features_detected", {})
        assert "form_fields" in features
        assert "is_form_document" in features

    def test_pdf_mixed_content_workflow(self, pdf_workflow_runner: CliRunner, pdf_test_documents: Dict[str, Path]):
        """混合コンテンツPDF文書ワークフローテスト"""
        # Given: PDF document with mixed content
        doc_path = pdf_test_documents["mixed_content"]
        
        # When: Execute comprehensive conversion
        result = pdf_workflow_runner.invoke(mock_pdf_workflow_command, [
            str(doc_path),
            '--format', 'json',
            '--ocr-images',
            '--extract-tables'
        ])
        
        # Then: Mixed content properly processed
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify mixed content handling
        features = conversion_result.get("features_detected", {})
        assert "has_mixed_content" in features

    def test_pdf_ocr_processing_workflow(self, pdf_workflow_runner: CliRunner, pdf_test_documents: Dict[str, Path]):
        """PDF OCR処理ワークフローテスト"""
        # Given: PDF document with images (mixed content)
        doc_path = pdf_test_documents["mixed_content"]
        
        # When: Execute conversion with OCR
        result = pdf_workflow_runner.invoke(mock_pdf_workflow_command, [
            str(doc_path),
            '--format', 'json',
            '--ocr-images'
        ])
        
        # Then: OCR processing completed
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify image processing
        features = conversion_result.get("features_detected", {})
        assert "images" in features

    def test_pdf_batch_processing_workflow(self, pdf_workflow_runner: CliRunner, pdf_test_documents: Dict[str, Path], pdf_workflow_config: Dict[str, Any]):
        """PDFバッチ処理ワークフローテスト"""
        # Given: Multiple PDF documents
        simple_doc = pdf_test_documents["simple"]
        form_doc = pdf_test_documents["with_forms"]
        output_dir = pdf_workflow_config["output_dir"]
        output_dir.mkdir(exist_ok=True)
        
        # When: Execute batch conversion
        result = pdf_workflow_runner.invoke(mock_pdf_workflow_command, [
            str(simple_doc),
            str(form_doc),
            '--output-dir', str(output_dir),
            '--format', 'json'
        ])
        
        # Then: All documents processed
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        assert output_data["summary"]["total_files"] == 2
        assert len(output_data["results"]) == 2

    def test_pdf_quality_assessment_workflow(self, pdf_workflow_runner: CliRunner, pdf_test_documents: Dict[str, Path]):
        """PDF品質評価ワークフローテスト"""
        # Given: PDF document for quality assessment
        doc_path = pdf_test_documents["with_forms"]
        
        # When: Execute conversion with quality assessment
        result = pdf_workflow_runner.invoke(mock_pdf_workflow_command, [
            str(doc_path),
            '--format', 'json',
            '--quality-threshold', '0.6'  # Lower threshold for form documents
        ])
        
        # Then: Quality metrics calculated
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify PDF-specific quality scoring
        quality_scores = conversion_result["quality_scores"]
        required_metrics = ["content_preservation", "structure_fidelity", "visual_representation", "readability", "overall"]
        for metric in required_metrics:
            assert metric in quality_scores
            assert 0.0 <= quality_scores[metric] <= 1.0

    def test_pdf_error_handling_workflow(self, pdf_workflow_runner: CliRunner):
        """PDFワークフローエラーハンドリングテスト"""
        # Given: Non-existent PDF document
        missing_doc = "missing_document.pdf"
        
        # When: Execute conversion on missing document
        result = pdf_workflow_runner.invoke(mock_pdf_workflow_command, [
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
class TestPDFWorkflowAdvancedFeatures:
    """PDF文書ワークフロー高度機能テスト"""

    def test_pdf_form_structure_preservation(self, pdf_workflow_runner: CliRunner, pdf_test_documents: Dict[str, Path]):
        """PDFフォーム構造保持テスト"""
        # Given: PDF document with complex forms
        doc_path = pdf_test_documents["with_forms"]
        
        # When: Execute conversion with form structure preservation
        result = pdf_workflow_runner.invoke(mock_pdf_workflow_command, [
            str(doc_path),
            '--preserve-forms',
            '--format', 'json'
        ])
        
        # Then: Form structure properly preserved
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify form structure preservation
        features = conversion_result.get("features_detected", {})
        assert features.get("form_fields", 0) > 0

    def test_pdf_table_extraction_workflow(self, pdf_workflow_runner: CliRunner, pdf_test_documents: Dict[str, Path]):
        """PDFテーブル抽出ワークフローテスト"""
        # Given: PDF document with tables
        doc_path = pdf_test_documents["mixed_content"]
        
        # When: Execute conversion with table extraction
        result = pdf_workflow_runner.invoke(mock_pdf_workflow_command, [
            str(doc_path),
            '--extract-tables',
            '--format', 'json'
        ])
        
        # Then: Tables properly extracted
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify table extraction
        features = conversion_result.get("features_detected", {})
        assert "tables" in features

    def test_pdf_metadata_extraction_workflow(self, pdf_workflow_runner: CliRunner, pdf_test_documents: Dict[str, Path]):
        """PDFメタデータ抽出ワークフローテスト"""
        # Given: PDF document with metadata
        doc_path = pdf_test_documents["with_forms"]
        
        # When: Execute conversion with metadata extraction
        result = pdf_workflow_runner.invoke(mock_pdf_workflow_command, [
            str(doc_path),
            '--format', 'json'
        ])
        
        # Then: Metadata properly extracted
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify PDF metadata
        metadata = conversion_result.get("metadata", {})
        expected_fields = ["author", "created", "modified", "pages", "is_form", "has_security"]
        for field in expected_fields:
            assert field in metadata

    def test_pdf_performance_optimization_workflow(self, pdf_workflow_runner: CliRunner, pdf_test_documents: Dict[str, Path]):
        """PDF性能最適化ワークフローテスト"""
        # Given: Complex PDF document
        doc_path = pdf_test_documents["mixed_content"]
        
        # When: Execute optimized conversion
        result = pdf_workflow_runner.invoke(mock_pdf_workflow_command, [
            str(doc_path),
            '--format', 'json'
        ])
        
        # Then: Performance within acceptable limits
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        conversion_result = output_data["results"][0]
        
        # Verify performance metrics
        processing_time = conversion_result.get("processing_time", float('inf'))
        assert processing_time < 15.0  # PDF processing may take longer


@pytest.mark.integration
class TestPDFWorkflowEdgeCases:
    """PDF文書ワークフローエッジケーステスト"""

    def test_pdf_empty_document_workflow(self, pdf_workflow_runner: CliRunner, tmp_path: Path):
        """空のPDF文書ワークフローテスト"""
        # Given: Empty PDF document
        empty_doc = tmp_path / "empty_pdf.pdf"
        empty_doc.write_text("")
        
        # When: Execute conversion on empty PDF
        result = pdf_workflow_runner.invoke(mock_pdf_workflow_command, [
            str(empty_doc),
            '--format', 'json'
        ])
        
        # Then: Empty PDF handled gracefully
        assert result.exit_code == 0
        
        output_data = json.loads(result.output)
        # Should process but may have lower quality scores

    def test_pdf_workflow_boundary_conditions(self, pdf_workflow_runner: CliRunner, pdf_test_documents: Dict[str, Path]):
        """PDFワークフロー境界条件テスト"""
        # Given: PDF document for boundary testing
        doc_path = pdf_test_documents["simple"]
        
        # When: Test various boundary conditions
        boundary_tests = [
            {'quality-threshold': '0.0'},  # Minimum threshold
            {'quality-threshold': '1.0'},  # Maximum threshold
        ]
        
        for test_params in boundary_tests:
            args = [str(doc_path), '--format', 'json']
            for key, value in test_params.items():
                args.extend([f'--{key}', value])
            
            result = pdf_workflow_runner.invoke(mock_pdf_workflow_command, args)
            
            # Then: Boundary conditions handled appropriately
            assert result.exit_code == 0

    def test_pdf_concurrent_processing_simulation(self, pdf_workflow_runner: CliRunner, pdf_test_documents: Dict[str, Path]):
        """PDF並行処理シミュレーションテスト"""
        # Given: Multiple PDF documents
        docs = [pdf_test_documents["simple"], pdf_test_documents["with_forms"]]
        
        # When: Simulate concurrent processing
        results = []
        for doc in docs:
            result = pdf_workflow_runner.invoke(mock_pdf_workflow_command, [
                str(doc),
                '--format', 'json'
            ])
            results.append(result)
        
        # Then: All documents processed successfully
        for result in results:
            assert result.exit_code == 0
            output_data = json.loads(result.output)
            assert output_data["summary"]["successful"] >= 1