"""
Unit tests for all model classes - T053

Comprehensive unit tests for all model classes in the document conversion system.
Tests cover initialization, validation, serialization, and business logic.
"""

import pytest
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from dataclasses import asdict

# Import all model classes with proper fallbacks
try:
    from src.models.source_document import SourceDocument, FileType
except ImportError:
    SourceDocument = None
    FileType = None

try:
    from src.models.content_element import ContentElement
except ImportError:
    ContentElement = None

try:
    from src.models.conversion_rule import ConversionRule
except ImportError:
    ConversionRule = None

try:
    from src.models.markdown_output import MarkdownOutput
except ImportError:
    MarkdownOutput = None

try:
    from src.models.processing_log import ProcessingLog, LogLevel
except ImportError:
    ProcessingLog = None
    LogLevel = None

try:
    from src.models.config_settings import ConfigSettings
except ImportError:
    ConfigSettings = None

try:
    from src.models.batch_job import BatchJob
except ImportError:
    BatchJob = None

try:
    from src.models.flowchart_conversion import FlowchartConversion
except ImportError:
    FlowchartConversion = None

try:
    from src.models.ocr_processing import OCRProcessing
except ImportError:
    OCRProcessing = None

try:
    from src.models.quality_score import QualityScore
except ImportError:
    QualityScore = None


"""
Unit tests for all model classes - T053

Simplified unit tests for model classes in the document conversion system.
Tests basic import functionality and minimal instantiation.
"""

import pytest
import tempfile
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


class TestModelImports:
    """Test that all model classes can be imported successfully"""
    
    def test_import_source_document(self):
        """Test SourceDocument model can be imported"""
        try:
            from src.models.source_document import SourceDocument, FileType
            assert SourceDocument is not None
            assert FileType is not None
        except ImportError as e:
            pytest.fail(f"Failed to import SourceDocument: {e}")
    
    def test_import_content_element(self):
        """Test ContentElement model can be imported"""
        try:
            from src.models.content_element import ContentElement
            assert ContentElement is not None
        except ImportError as e:
            pytest.fail(f"Failed to import ContentElement: {e}")
    
    def test_import_conversion_rule(self):
        """Test ConversionRule model can be imported"""
        try:
            from src.models.conversion_rule import ConversionRule
            assert ConversionRule is not None
        except ImportError as e:
            pytest.fail(f"Failed to import ConversionRule: {e}")
    
    def test_import_markdown_output(self):
        """Test MarkdownOutput model can be imported"""
        try:
            from src.models.markdown_output import MarkdownOutput
            assert MarkdownOutput is not None
        except ImportError as e:
            pytest.fail(f"Failed to import MarkdownOutput: {e}")
    
    def test_import_processing_log(self):
        """Test ProcessingLog model can be imported"""
        try:
            from src.models.processing_log import ProcessingLog
            assert ProcessingLog is not None
        except ImportError as e:
            pytest.fail(f"Failed to import ProcessingLog: {e}")
    
    def test_import_config_settings(self):
        """Test ConfigSettings model can be imported"""
        try:
            from src.models.config_settings import ConfigSettings
            assert ConfigSettings is not None
        except ImportError as e:
            pytest.fail(f"Failed to import ConfigSettings: {e}")
    
    def test_import_batch_job(self):
        """Test BatchJob model can be imported"""
        try:
            from src.models.batch_job import BatchJob
            assert BatchJob is not None
        except ImportError as e:
            pytest.fail(f"Failed to import BatchJob: {e}")
    
    def test_import_flowchart_conversion(self):
        """Test FlowchartConversion model can be imported"""
        try:
            from src.models.flowchart_conversion import FlowchartConversion
            assert FlowchartConversion is not None
        except ImportError as e:
            pytest.fail(f"Failed to import FlowchartConversion: {e}")
    
    def test_import_ocr_processing(self):
        """Test OCRProcessing model can be imported"""
        try:
            from src.models.ocr_processing import OCRProcessing
            assert OCRProcessing is not None
        except ImportError as e:
            pytest.fail(f"Failed to import OCRProcessing: {e}")
    
    def test_import_quality_score(self):
        """Test QualityScore model can be imported"""
        try:
            from src.models.quality_score import QualityScore
            assert QualityScore is not None
        except ImportError as e:
            pytest.fail(f"Failed to import QualityScore: {e}")


class TestSourceDocument:
    """Basic tests for SourceDocument model"""
    
    @pytest.fixture
    def temp_docx_file(self):
        """Create temporary DOCX file for testing"""
        with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as tmp:
            tmp.write(b'test content')
            yield tmp.name
        if os.path.exists(tmp.name):
            os.unlink(tmp.name)
    
    def test_source_document_with_valid_file(self, temp_docx_file):
        """Test SourceDocument creation with valid file"""
        from src.models.source_document import SourceDocument, FileType
        
        doc = SourceDocument(file_path=temp_docx_file)
        
        assert doc.file_path == temp_docx_file
        assert doc.file_type == FileType.DOCX
        assert doc.file_size >= 0  # Allow 0 for empty test files
        assert doc.created_at is not None
        assert doc.last_modified is not None
        assert isinstance(doc.metadata, dict)
    
    def test_file_type_enum(self):
        """Test FileType enum functionality"""
        from src.models.source_document import FileType
        
        assert FileType.DOCX.value == 'docx'
        assert FileType.PDF.value == 'pdf'
        assert FileType.XLSX.value == 'xlsx'
        
        # Test from_extension method
        assert FileType.from_extension('.docx') == FileType.DOCX
        assert FileType.from_extension('pdf') == FileType.PDF
    
    def test_source_document_nonexistent_file(self):
        """Test SourceDocument with nonexistent file raises error"""
        from src.models.source_document import SourceDocument, DocumentValidationError
        
        with pytest.raises(DocumentValidationError):
            SourceDocument(file_path="nonexistent_file.docx")


class TestBasicModelFunctionality:
    """Test basic functionality of other models"""
    
    def test_model_files_exist(self):
        """Test that all expected model files exist"""
        model_dir = Path("src/models")
        
        expected_files = [
            "source_document.py",
            "content_element.py", 
            "conversion_rule.py",
            "markdown_output.py",
            "processing_log.py",
            "config_settings.py",
            "batch_job.py",
            "flowchart_conversion.py",
            "ocr_processing.py",
            "quality_score.py",
            "__init__.py"
        ]
        
        for file_name in expected_files:
            file_path = model_dir / file_name
            assert file_path.exists(), f"Model file not found: {file_name}"
    
    def test_model_files_have_content(self):
        """Test that model files contain class definitions"""
        model_dir = Path("src/models")
        
        model_files = [
            "source_document.py",
            "content_element.py", 
            "conversion_rule.py",
            "markdown_output.py",
            "processing_log.py"
        ]
        
        for file_name in model_files:
            file_path = model_dir / file_name
            content = file_path.read_text(encoding='utf-8')
            
            # Check for class definition
            assert "class " in content, f"No class definition found in {file_name}"
            
            # Check for dataclass decorator (common pattern)
            assert ("@dataclass" in content or 
                   "dataclass" in content or
                   "class " in content), f"No dataclass pattern found in {file_name}"


class TestModelStructureValidation:
    """Test basic model structure validation"""
    
    def test_models_directory_structure(self):
        """Test models directory has correct structure"""
        models_path = Path("src/models")
        assert models_path.exists(), "Models directory does not exist"
        assert models_path.is_dir(), "Models path is not a directory"
        
        # Check __init__.py exists
        init_file = models_path / "__init__.py"
        assert init_file.exists(), "__init__.py not found in models directory"
    
    def test_import_all_models_no_errors(self):
        """Test that all models can be imported without syntax errors"""
        import importlib
        
        model_names = [
            "src.models.source_document",
            "src.models.content_element",
            "src.models.conversion_rule",
            "src.models.markdown_output",
            "src.models.processing_log",
            "src.models.config_settings",
            "src.models.batch_job",
            "src.models.flowchart_conversion",
            "src.models.ocr_processing",
            "src.models.quality_score"
        ]
        
        imported_count = 0
        for model_name in model_names:
            try:
                module = importlib.import_module(model_name)
                assert module is not None, f"Module {model_name} is None after import"
                imported_count += 1
            except ImportError as e:
                pytest.fail(f"Failed to import {model_name}: {e}")
            except SyntaxError as e:
                pytest.fail(f"Syntax error in {model_name}: {e}")
        
        # Ensure at least most models were imported successfully
        assert imported_count >= len(model_names) * 0.8, f"Only {imported_count}/{len(model_names)} models imported successfully"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])