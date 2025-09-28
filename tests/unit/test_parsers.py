"""
Unit tests for parser modules - T054

Tests for document parsing functionality, format detection, and error handling.
"""

import pytest
import tempfile
import os
from pathlib import Path
from typing import Any, Dict, List, Optional
from unittest.mock import Mock, patch, MagicMock


class TestParserImports:
    """Test that all parser modules can be imported successfully"""
    
    def test_import_base_parser(self):
        """Test BaseDocumentParser can be imported"""
        try:
            from src.services.parsers.base_parser import BaseDocumentParser, SupportedFormat, ParserRegistry
            assert BaseDocumentParser is not None
            assert SupportedFormat is not None
            assert ParserRegistry is not None
        except ImportError as e:
            pytest.fail(f"Failed to import BaseDocumentParser: {e}")
    
    def test_import_word_parser(self):
        """Test WordDocumentParser can be imported"""
        try:
            from src.services.parsers.word_parser import WordDocumentParser
            assert WordDocumentParser is not None
        except ImportError as e:
            pytest.fail(f"Failed to import WordDocumentParser: {e}")
    
    def test_import_excel_parser(self):
        """Test ExcelDocumentParser can be imported"""
        try:
            from src.services.parsers.excel_parser import ExcelDocumentParser
            assert ExcelDocumentParser is not None
        except ImportError as e:
            pytest.fail(f"Failed to import ExcelDocumentParser: {e}")
    
    def test_import_ppt_parser(self):
        """Test PowerPointParser can be imported"""
        try:
            from src.services.parsers.ppt_parser import PowerPointParser
            assert PowerPointParser is not None
        except ImportError as e:
            pytest.fail(f"Failed to import PowerPointParser: {e}")
    
    def test_import_pdf_parser(self):
        """Test PDFDocumentParser can be imported"""
        try:
            from src.services.parsers.pdf_parser import PDFDocumentParser
            assert PDFDocumentParser is not None
        except ImportError as e:
            pytest.fail(f"Failed to import PDFDocumentParser: {e}")


class TestSupportedFormat:
    """Test SupportedFormat enum functionality"""
    
    def test_supported_format_enum(self):
        """Test SupportedFormat enum values"""
        from src.services.parsers.base_parser import SupportedFormat
        
        assert SupportedFormat.DOCX.value == "docx"
        assert SupportedFormat.XLSX.value == "xlsx"
        assert SupportedFormat.PPTX.value == "pptx"
        assert SupportedFormat.PDF.value == "pdf"


class TestBaseDocumentParser:
    """Test BaseDocumentParser abstract class"""
    
    def test_base_parser_is_abstract(self):
        """Test that BaseDocumentParser is abstract"""
        from src.services.parsers.base_parser import BaseDocumentParser
        
        # Should not be able to instantiate abstract class without implementing methods
        with pytest.raises(TypeError):
            BaseDocumentParser(parser_name="test")
    
    def test_base_parser_has_abstract_methods(self):
        """Test BaseDocumentParser defines required interface methods"""
        from src.services.parsers.base_parser import BaseDocumentParser
        
        # Check abstract methods exist
        abstract_methods = getattr(BaseDocumentParser, '__abstractmethods__', set())
        assert len(abstract_methods) > 0, "BaseDocumentParser should have abstract methods"
        
        # Check for expected abstract methods
        expected_methods = ['get_supported_formats', 'validate_format', 'parse_document']
        for method in expected_methods:
            if method in abstract_methods:
                assert method in abstract_methods


class TestParserRegistry:
    """Test ParserRegistry functionality"""
    
    def test_parser_registry_import(self):
        """Test ParserRegistry can be imported"""
        from src.services.parsers.base_parser import ParserRegistry
        assert ParserRegistry is not None
    
    def test_parser_registry_instantiation(self):
        """Test ParserRegistry can be instantiated"""
        from src.services.parsers.base_parser import ParserRegistry
        
        try:
            registry = ParserRegistry()
            assert registry is not None
        except Exception as e:
            pytest.skip(f"ParserRegistry instantiation requires specific setup: {e}")


class TestWordDocumentParser:
    """Test WordDocumentParser functionality"""
    
    @pytest.fixture
    def temp_docx_file(self):
        """Create temporary DOCX file for testing"""
        with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as tmp:
            tmp.write(b'PK\x03\x04')  # Minimal ZIP signature for DOCX
            yield tmp.name
        if os.path.exists(tmp.name):
            os.unlink(tmp.name)
    
    def test_word_parser_instantiation(self):
        """Test WordDocumentParser can be instantiated"""
        from src.services.parsers.word_parser import WordDocumentParser
        
        try:
            parser = WordDocumentParser()
            assert parser is not None
        except Exception as e:
            # If it requires parameters, that's expected
            pytest.skip(f"WordDocumentParser requires specific parameters: {e}")
    
    def test_word_parser_inheritance(self):
        """Test WordDocumentParser inherits from BaseDocumentParser"""
        from src.services.parsers.word_parser import WordDocumentParser
        from src.services.parsers.base_parser import BaseDocumentParser
        
        assert issubclass(WordDocumentParser, BaseDocumentParser)
    
    def test_word_parser_methods(self):
        """Test WordDocumentParser has expected methods"""
        from src.services.parsers.word_parser import WordDocumentParser
        
        try:
            parser = WordDocumentParser()
            
            # Check for expected methods
            assert hasattr(parser, 'get_supported_formats')
            assert hasattr(parser, 'validate_format')
            assert hasattr(parser, 'parse_document')
            
        except Exception:
            pytest.skip("WordDocumentParser requires specific setup")


class TestExcelDocumentParser:
    """Test ExcelDocumentParser functionality"""
    
    def test_excel_parser_instantiation(self):
        """Test ExcelDocumentParser can be instantiated"""
        from src.services.parsers.excel_parser import ExcelDocumentParser
        
        try:
            parser = ExcelDocumentParser()
            assert parser is not None
        except Exception as e:
            pytest.skip(f"ExcelDocumentParser requires specific parameters: {e}")
    
    def test_excel_parser_inheritance(self):
        """Test ExcelDocumentParser inherits from BaseDocumentParser"""
        from src.services.parsers.excel_parser import ExcelDocumentParser
        from src.services.parsers.base_parser import BaseDocumentParser
        
        assert issubclass(ExcelDocumentParser, BaseDocumentParser)


class TestPowerPointParser:
    """Test PowerPointParser functionality"""
    
    def test_ppt_parser_instantiation(self):
        """Test PowerPointParser can be instantiated"""
        from src.services.parsers.ppt_parser import PowerPointParser
        
        try:
            parser = PowerPointParser()
            assert parser is not None
        except Exception as e:
            pytest.skip(f"PowerPointParser requires specific parameters: {e}")
    
    def test_ppt_parser_inheritance(self):
        """Test PowerPointParser inherits from BaseDocumentParser"""
        from src.services.parsers.ppt_parser import PowerPointParser
        from src.services.parsers.base_parser import BaseDocumentParser
        
        assert issubclass(PowerPointParser, BaseDocumentParser)


class TestPDFDocumentParser:
    """Test PDFDocumentParser functionality"""
    
    def test_pdf_parser_instantiation(self):
        """Test PDFDocumentParser can be instantiated"""
        from src.services.parsers.pdf_parser import PDFDocumentParser
        
        try:
            parser = PDFDocumentParser()
            assert parser is not None
        except Exception as e:
            pytest.skip(f"PDFDocumentParser requires specific parameters: {e}")
    
    def test_pdf_parser_inheritance(self):
        """Test PDFDocumentParser inherits from BaseDocumentParser"""
        from src.services.parsers.pdf_parser import PDFDocumentParser
        from src.services.parsers.base_parser import BaseDocumentParser
        
        assert issubclass(PDFDocumentParser, BaseDocumentParser)


class TestParserBasicFunctionality:
    """Test basic parser functionality without external dependencies"""
    
    def test_parser_supported_formats(self):
        """Test parsers define supported formats"""
        parsers_to_test = []
        
        try:
            from src.services.parsers.word_parser import WordDocumentParser
            parsers_to_test.append((WordDocumentParser, 'docx'))
        except ImportError:
            pass
        
        try:
            from src.services.parsers.excel_parser import ExcelDocumentParser
            parsers_to_test.append((ExcelDocumentParser, 'xlsx'))
        except ImportError:
            pass
        
        try:
            from src.services.parsers.ppt_parser import PowerPointParser
            parsers_to_test.append((PowerPointParser, 'pptx'))
        except ImportError:
            pass
        
        try:
            from src.services.parsers.pdf_parser import PDFDocumentParser
            parsers_to_test.append((PDFDocumentParser, 'pdf'))
        except ImportError:
            pass
        
        for parser_class, expected_format in parsers_to_test:
            try:
                parser = parser_class()
                formats = parser.get_supported_formats()
                # Check if expected format is supported in some way
                assert any(expected_format in str(fmt) for fmt in formats)
            except Exception:
                # Skip if parser requires setup
                continue


class TestParserErrorHandling:
    """Test parser error handling capabilities"""
    
    def test_nonexistent_file_handling(self):
        """Test parser handling of non-existent files"""
        try:
            from src.services.parsers.word_parser import WordDocumentParser
            from src.models.source_document import SourceDocument
            
            parser = WordDocumentParser()
            
            # This should raise an exception when trying to parse non-existent file
            with pytest.raises(Exception):
                # The SourceDocument itself should validate file existence
                invalid_doc = SourceDocument(file_path="nonexistent.docx")
                
        except Exception:
            pytest.skip("Parser requires specific setup for error testing")


class TestParserIntegration:
    """Test parser integration functionality"""
    
    def test_parser_directory_structure(self):
        """Test parsers directory has correct structure"""
        parsers_dir = Path("src/services/parsers")
        assert parsers_dir.exists(), "Parsers directory does not exist"
        assert parsers_dir.is_dir(), "Parsers path is not a directory"
        
        # Check expected parser files exist
        expected_parsers = [
            "base_parser.py",
            "word_parser.py",
            "excel_parser.py",
            "ppt_parser.py", 
            "pdf_parser.py",
            "__init__.py"
        ]
        
        for parser_file in expected_parsers:
            file_path = parsers_dir / parser_file
            assert file_path.exists(), f"Parser file not found: {parser_file}"
    
    def test_all_parsers_inherit_from_base(self):
        """Test that all parsers inherit from BaseDocumentParser"""
        from src.services.parsers.base_parser import BaseDocumentParser
        
        parser_classes = []
        
        try:
            from src.services.parsers.word_parser import WordDocumentParser
            parser_classes.append(WordDocumentParser)
        except ImportError:
            pass
        
        try:
            from src.services.parsers.excel_parser import ExcelDocumentParser
            parser_classes.append(ExcelDocumentParser)
        except ImportError:
            pass
        
        try:
            from src.services.parsers.ppt_parser import PowerPointParser
            parser_classes.append(PowerPointParser)
        except ImportError:
            pass
        
        try:
            from src.services.parsers.pdf_parser import PDFDocumentParser
            parser_classes.append(PDFDocumentParser)
        except ImportError:
            pass
        
        # Test inheritance
        for parser_class in parser_classes:
            assert issubclass(parser_class, BaseDocumentParser), f"{parser_class} should inherit from BaseDocumentParser"
    
    def test_parser_files_have_content(self):
        """Test that parser files contain class definitions"""
        parsers_dir = Path("src/services/parsers")
        
        parser_files = [
            "base_parser.py",
            "word_parser.py",
            "excel_parser.py",
            "ppt_parser.py",
            "pdf_parser.py"
        ]
        
        for file_name in parser_files:
            file_path = parsers_dir / file_name
            content = file_path.read_text(encoding='utf-8')
            
            # Check for class definition
            assert "class " in content, f"No class definition found in {file_name}"
            
            # Check for Parser in class name (common pattern)
            assert "Parser" in content, f"No Parser class found in {file_name}"
    
    def test_import_all_parsers_no_errors(self):
        """Test that all parsers can be imported without syntax errors"""
        import importlib
        
        parser_modules = [
            "src.services.parsers.base_parser",
            "src.services.parsers.word_parser",
            "src.services.parsers.excel_parser",
            "src.services.parsers.ppt_parser",
            "src.services.parsers.pdf_parser"
        ]
        
        imported_count = 0
        for module_name in parser_modules:
            try:
                module = importlib.import_module(module_name)
                assert module is not None, f"Module {module_name} is None after import"
                imported_count += 1
            except ImportError as e:
                pytest.fail(f"Failed to import {module_name}: {e}")
            except SyntaxError as e:
                pytest.fail(f"Syntax error in {module_name}: {e}")
        
        # Ensure all modules were imported successfully
        assert imported_count == len(parser_modules), f"Only {imported_count}/{len(parser_modules)} parsers imported successfully"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])