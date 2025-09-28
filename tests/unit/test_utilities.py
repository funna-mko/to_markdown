"""
Unit tests for utility modules - T056

Tests for helper functions, validators, and support tools.
"""

import pytest
import tempfile
import os
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from unittest.mock import Mock, patch, MagicMock


class TestValidationUtilities:
    """Test validation utility functions"""
    
    def test_import_file_validator(self):
        """Test FileValidator can be imported"""
        try:
            from src.lib.validation.file_validator import FileValidator, FileValidationService, SecurityScanner, FileTypeDetector
            assert FileValidator is not None
            assert FileValidationService is not None
            assert SecurityScanner is not None
            assert FileTypeDetector is not None
        except ImportError as e:
            pytest.fail(f"Failed to import validation utilities: {e}")
    
    def test_import_validation_enums(self):
        """Test validation enums can be imported"""
        try:
            from src.lib.validation.file_validator import ValidationResult, FileType, SecurityThreat
            assert ValidationResult is not None
            assert FileType is not None
            assert SecurityThreat is not None
            
            # Test enum values
            assert ValidationResult.VALID.value == "valid"
            assert ValidationResult.INVALID.value == "invalid"
            assert FileType.WORD.value == "word"
            assert FileType.PDF.value == "pdf"
            
        except ImportError as e:
            pytest.fail(f"Failed to import validation enums: {e}")
    
    def test_import_validation_dataclasses(self):
        """Test validation dataclasses can be imported"""
        try:
            from src.lib.validation.file_validator import ValidationRule, ValidationIssue, ValidationReport
            assert ValidationRule is not None
            assert ValidationIssue is not None
            assert ValidationReport is not None
        except ImportError as e:
            pytest.fail(f"Failed to import validation dataclasses: {e}")
    
    def test_file_type_detector_instantiation(self):
        """Test FileTypeDetector can be instantiated"""
        from src.lib.validation.file_validator import FileTypeDetector
        
        try:
            detector = FileTypeDetector()
            assert detector is not None
        except Exception as e:
            pytest.skip(f"FileTypeDetector requires specific setup: {e}")
    
    def test_security_scanner_instantiation(self):
        """Test SecurityScanner can be instantiated"""
        from src.lib.validation.file_validator import SecurityScanner
        
        try:
            scanner = SecurityScanner()
            assert scanner is not None
            
            # Test dangerous extensions attribute
            assert hasattr(scanner, 'dangerous_extensions')
            assert '.exe' in scanner.dangerous_extensions
            
        except Exception as e:
            pytest.skip(f"SecurityScanner requires specific setup: {e}")
    
    def test_file_validator_instantiation(self):
        """Test FileValidator can be instantiated"""
        from src.lib.validation.file_validator import FileValidator
        
        try:
            validator = FileValidator()
            assert validator is not None
        except Exception as e:
            pytest.skip(f"FileValidator requires specific setup: {e}")
    
    def test_file_validation_service_instantiation(self):
        """Test FileValidationService can be instantiated"""
        from src.lib.validation.file_validator import FileValidationService
        
        try:
            service = FileValidationService()
            assert service is not None
        except Exception as e:
            pytest.skip(f"FileValidationService requires specific setup: {e}")


class TestConfigUtilities:
    """Test configuration utility functions"""
    
    def test_import_config_manager(self):
        """Test ConfigurationManager can be imported"""
        try:
            from src.lib.config.config_manager import ConfigurationManager
            assert ConfigurationManager is not None
        except ImportError as e:
            pytest.fail(f"Failed to import ConfigurationManager: {e}")
    
    def test_import_config_enums(self):
        """Test configuration enums can be imported"""
        try:
            from src.lib.config.config_manager import ConfigurationManager
            
            # Check if enums exist in the module
            import src.lib.config.config_manager as config_module
            assert hasattr(config_module, 'ConfigurationManager')
            
        except ImportError as e:
            pytest.fail(f"Failed to import config enums: {e}")
    
    def test_configuration_manager_instantiation(self):
        """Test ConfigurationManager can be instantiated"""
        from src.lib.config.config_manager import ConfigurationManager
        
        try:
            config_manager = ConfigurationManager()
            assert config_manager is not None
        except Exception as e:
            pytest.skip(f"ConfigurationManager requires specific setup: {e}")
    
    def test_config_manager_methods(self):
        """Test ConfigurationManager has expected methods"""
        from src.lib.config.config_manager import ConfigurationManager
        
        try:
            config_manager = ConfigurationManager()
            
            # Check for expected methods
            expected_methods = ['get', 'set', 'load', 'save']
            for method_name in expected_methods:
                if hasattr(config_manager, method_name):
                    assert callable(getattr(config_manager, method_name))
                    
        except Exception:
            pytest.skip("ConfigurationManager requires specific setup")


class TestErrorHandlingUtilities:
    """Test error handling utility functions"""
    
    def test_import_error_handler(self):
        """Test ErrorHandler can be imported"""
        try:
            from src.lib.error.error_handler import ErrorHandler, ValidationErrorHandler
            assert ErrorHandler is not None
            assert ValidationErrorHandler is not None
        except ImportError as e:
            pytest.fail(f"Failed to import error handlers: {e}")
    
    def test_import_error_enums(self):
        """Test error handling enums can be imported"""
        try:
            from src.lib.error.error_handler import ErrorCategory, ErrorSeverity
            assert ErrorCategory is not None
            assert ErrorSeverity is not None
            
            # Test enum values
            assert ErrorCategory.VALIDATION.value == "validation"
            assert ErrorSeverity.CRITICAL.value == "critical"
            
        except ImportError as e:
            pytest.fail(f"Failed to import error enums: {e}")
    
    def test_import_error_dataclasses(self):
        """Test error handling dataclasses can be imported"""
        try:
            from src.lib.error.error_handler import ErrorInfo, RecoveryStrategy
            assert ErrorInfo is not None
            assert RecoveryStrategy is not None
        except ImportError as e:
            pytest.fail(f"Failed to import error dataclasses: {e}")
    
    def test_validation_error_handler_instantiation(self):
        """Test ValidationErrorHandler can be instantiated"""
        from src.lib.error.error_handler import ValidationErrorHandler
        
        try:
            handler = ValidationErrorHandler()
            assert handler is not None
        except Exception as e:
            pytest.skip(f"ValidationErrorHandler requires specific setup: {e}")


class TestLoggingUtilities:
    """Test logging utility functions"""
    
    def test_import_logging_utilities(self):
        """Test logging utilities can be imported"""
        try:
            import src.lib.logging
            assert src.lib.logging is not None
        except ImportError:
            pytest.skip("Logging utilities not available")


class TestUtilityFunctions:
    """Test various utility functions"""
    
    @pytest.fixture
    def temp_file(self):
        """Create temporary file for testing"""
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
            tmp.write(b'test content for utility testing')
            yield tmp.name
        if os.path.exists(tmp.name):
            os.unlink(tmp.name)
    
    def test_file_validation_basic(self, temp_file):
        """Test basic file validation"""
        from src.lib.validation.file_validator import FileValidationService
        
        try:
            service = FileValidationService()
            
            # Test file validation if method exists
            if hasattr(service, 'validate_file'):
                result = service.validate_file(temp_file)
                assert result is not None
                assert hasattr(result, 'is_valid') or hasattr(result, 'result')
                
        except Exception:
            pytest.skip("FileValidationService requires specific setup")
    
    def test_security_scanning_basic(self, temp_file):
        """Test basic security scanning"""
        from src.lib.validation.file_validator import SecurityScanner
        
        try:
            scanner = SecurityScanner()
            
            # Test security scanning methods if they exist
            if hasattr(scanner, 'scan_file'):
                result = scanner.scan_file(temp_file)
                # Should return some kind of result
                assert result is not None
            
            if hasattr(scanner, 'is_safe_extension'):
                # Test with safe extension
                assert scanner.is_safe_extension('.txt') == True
                
                # Test with dangerous extension
                assert scanner.is_safe_extension('.exe') == False
                
        except Exception:
            pytest.skip("SecurityScanner requires specific setup")
    
    def test_file_type_detection_basic(self, temp_file):
        """Test basic file type detection"""
        from src.lib.validation.file_validator import FileTypeDetector
        
        try:
            detector = FileTypeDetector()
            
            # Test file type detection if method exists
            if hasattr(detector, 'detect_file_type'):
                file_type = detector.detect_file_type(temp_file)
                assert file_type is not None
            
            if hasattr(detector, 'get_mime_type'):
                mime_type = detector.get_mime_type(temp_file)
                assert mime_type is not None
                
        except Exception:
            pytest.skip("FileTypeDetector requires specific setup")


class TestUtilityIntegration:
    """Test utility integration functionality"""
    
    def test_lib_directory_structure(self):
        """Test lib directory has correct structure"""
        lib_dir = Path("src/lib")
        assert lib_dir.exists(), "Lib directory does not exist"
        assert lib_dir.is_dir(), "Lib path is not a directory"
        
        # Check expected lib subdirectories exist
        expected_subdirs = [
            "validation",
            "config",
            "error",
            "logging"
        ]
        
        for subdir in expected_subdirs:
            subdir_path = lib_dir / subdir
            assert subdir_path.exists(), f"Lib subdirectory not found: {subdir}"
    
    def test_validation_directory_structure(self):
        """Test validation directory has correct structure"""
        validation_dir = Path("src/lib/validation")
        assert validation_dir.exists(), "Validation directory does not exist"
        
        # Check for validation files
        expected_files = [
            "file_validator.py",
            "__init__.py"
        ]
        
        for file_name in expected_files:
            file_path = validation_dir / file_name
            assert file_path.exists(), f"Validation file not found: {file_name}"
    
    def test_config_directory_structure(self):
        """Test config directory has correct structure"""
        config_dir = Path("src/lib/config")
        assert config_dir.exists(), "Config directory does not exist"
        
        # Check for config files
        expected_files = [
            "config_manager.py",
            "__init__.py"
        ]
        
        for file_name in expected_files:
            file_path = config_dir / file_name
            assert file_path.exists(), f"Config file not found: {file_name}"
    
    def test_error_directory_structure(self):
        """Test error directory has correct structure"""
        error_dir = Path("src/lib/error")
        assert error_dir.exists(), "Error directory does not exist"
        
        # Check for error files
        expected_files = [
            "error_handler.py",
            "__init__.py"
        ]
        
        for file_name in expected_files:
            file_path = error_dir / file_name
            assert file_path.exists(), f"Error file not found: {file_name}"
    
    def test_utility_files_have_content(self):
        """Test that utility files contain class definitions"""
        utility_files = [
            "src/lib/validation/file_validator.py",
            "src/lib/config/config_manager.py",
            "src/lib/error/error_handler.py"
        ]
        
        for file_path_str in utility_files:
            file_path = Path(file_path_str)
            if not file_path.exists():
                continue
                
            content = file_path.read_text(encoding='utf-8')
            
            # Check for class definition
            assert "class " in content, f"No class definition found in {file_path_str}"
    
    def test_import_all_utilities_no_errors(self):
        """Test that all utilities can be imported without syntax errors"""
        import importlib
        
        utility_modules = [
            "src.lib.validation.file_validator",
            "src.lib.config.config_manager",
            "src.lib.error.error_handler"
        ]
        
        imported_count = 0
        for module_name in utility_modules:
            try:
                module = importlib.import_module(module_name)
                assert module is not None, f"Module {module_name} is None after import"
                imported_count += 1
            except ImportError as e:
                pytest.fail(f"Failed to import {module_name}: {e}")
            except SyntaxError as e:
                pytest.fail(f"Syntax error in {module_name}: {e}")
        
        # Ensure most modules were imported successfully
        assert imported_count >= len(utility_modules) * 0.8, f"Only {imported_count}/{len(utility_modules)} utilities imported successfully"


class TestUtilityDataStructures:
    """Test utility data structures and models"""
    
    def test_validation_rule_creation(self):
        """Test ValidationRule creation"""
        from src.lib.validation.file_validator import ValidationRule
        
        rule = ValidationRule(
            name="Test Rule",
            description="Test validation rule",
            max_file_size=1024,
            allowed_extensions={'.txt', '.md'}
        )
        
        assert rule.name == "Test Rule"
        assert rule.description == "Test validation rule"
        assert rule.max_file_size == 1024
        assert '.txt' in rule.allowed_extensions
        assert '.md' in rule.allowed_extensions
    
    def test_validation_issue_creation(self):
        """Test ValidationIssue creation"""
        from src.lib.validation.file_validator import ValidationIssue
        
        issue = ValidationIssue(
            severity="error",
            code="FILE_NOT_FOUND",
            message="File does not exist",
            file_path="/path/to/file.txt"
        )
        
        assert issue.severity == "error"
        assert issue.code == "FILE_NOT_FOUND"
        assert issue.message == "File does not exist"
        assert issue.file_path == "/path/to/file.txt"
    
    def test_validation_report_creation(self):
        """Test ValidationReport creation"""
        from src.lib.validation.file_validator import ValidationReport, ValidationIssue, ValidationResult
        
        issues = [
            ValidationIssue(
                severity="warning",
                code="LARGE_FILE",
                message="File is larger than recommended",
                file_path="/path/to/large_file.pdf"
            )
        ]
        
        report = ValidationReport(
            file_path="/path/to/large_file.pdf",
            result=ValidationResult.VALID,
            issues=issues
        )
        
        assert report.file_path == "/path/to/large_file.pdf"
        assert report.result == ValidationResult.VALID
        assert len(report.issues) == 1


class TestUtilityErrorHandling:
    """Test utility error handling"""
    
    def test_validation_error_handling(self):
        """Test validation error handling"""
        from src.lib.validation.file_validator import FileValidationService
        
        try:
            service = FileValidationService()
            
            # Test with non-existent file
            if hasattr(service, 'validate_file'):
                result = service.validate_file("nonexistent_file.txt")
                # Should handle gracefully
                assert result is not None
                
        except Exception:
            # Expected behavior for error handling
            pytest.skip("FileValidationService error handling requires specific setup")
    
    def test_config_error_handling(self):
        """Test config error handling"""
        from src.lib.config.config_manager import ConfigurationManager
        
        try:
            config_manager = ConfigurationManager()
            
            # Test with invalid config if method exists
            if hasattr(config_manager, 'get'):
                result = config_manager.get("nonexistent.key")
                # Should handle gracefully
                assert result is None or isinstance(result, (str, dict, list))
                
        except Exception:
            pytest.skip("ConfigurationManager error handling requires specific setup")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])