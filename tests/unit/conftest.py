"""
Unit test specific fixtures and configuration.

Unit tests verify individual components in isolation.
"""

import pytest
from unittest.mock import Mock, MagicMock
from typing import Dict, Any, List
from pathlib import Path


@pytest.fixture
def mock_document():
    """Mock document object for unit testing."""
    mock_doc = Mock()
    mock_doc.content = "Sample document content"
    mock_doc.metadata = {
        "title": "Test Document",
        "author": "Test Author",
        "created": "2025-01-01",
        "modified": "2025-01-02",
    }
    mock_doc.elements = []
    return mock_doc


@pytest.fixture
def mock_parser():
    """Mock document parser for unit testing."""
    parser = Mock()
    parser.parse.return_value = Mock()
    parser.extract_text.return_value = "Extracted text"
    parser.extract_images.return_value = []
    parser.extract_tables.return_value = []
    return parser


@pytest.fixture
def mock_ocr_service():
    """Mock OCR service for unit testing."""
    ocr = Mock()
    ocr.extract_text.return_value = "OCR extracted text"
    ocr.confidence = 85.0
    ocr.is_available.return_value = True
    return ocr


@pytest.fixture
def mock_quality_scorer():
    """Mock quality scoring service."""
    scorer = Mock()
    scorer.calculate_score.return_value = {
        "overall": 0.8,
        "structure": 0.9,
        "content": 0.8,
        "visual": 0.7,
        "readability": 0.8,
    }
    return scorer


@pytest.fixture
def mock_markdown_generator():
    """Mock markdown generator."""
    generator = Mock()
    generator.generate.return_value = "# Generated Markdown\n\nContent here."
    generator.format_table.return_value = "| Col1 | Col2 |\n|------|------|\n| A | B |"
    return generator


@pytest.fixture
def mock_config_manager():
    """Mock configuration manager."""
    config = Mock()
    config.get.return_value = "default_value"
    config.set.return_value = None
    config.load.return_value = {
        "ocr": {"enabled": True},
        "quality": {"min_score": 0.7}
    }
    return config


@pytest.fixture
def mock_logger():
    """Mock logger for unit testing."""
    logger = Mock()
    logger.info.return_value = None
    logger.warning.return_value = None
    logger.error.return_value = None
    logger.debug.return_value = None
    return logger


@pytest.fixture
def sample_content_elements() -> List[Dict[str, Any]]:
    """Sample content elements for testing."""
    return [
        {
            "type": "heading",
            "level": 1,
            "text": "Main Title",
            "style": {"bold": True, "size": 18}
        },
        {
            "type": "paragraph",
            "text": "This is a sample paragraph with some content.",
            "style": {"alignment": "left"}
        },
        {
            "type": "table",
            "rows": 3,
            "columns": 2,
            "data": [["A", "B"], ["C", "D"], ["E", "F"]],
            "headers": ["Column 1", "Column 2"]
        },
        {
            "type": "image",
            "path": "/path/to/image.png",
            "alt_text": "Sample image",
            "dimensions": {"width": 400, "height": 300}
        },
        {
            "type": "list",
            "list_type": "unordered",
            "items": ["Item 1", "Item 2", "Item 3"]
        }
    ]


@pytest.fixture
def sample_document_metadata() -> Dict[str, Any]:
    """Sample document metadata for testing."""
    return {
        "title": "Test Document",
        "author": "Test Author",
        "subject": "Unit Testing",
        "keywords": ["test", "document", "sample"],
        "created": "2025-01-01T10:00:00Z",
        "modified": "2025-01-02T15:30:00Z",
        "language": "en-US",
        "page_count": 5,
        "word_count": 1500,
        "file_size": 1024000,  # 1MB
    }


@pytest.fixture
def error_scenarios() -> List[Dict[str, Any]]:
    """Common error scenarios for testing."""
    return [
        {
            "name": "file_not_found",
            "exception": FileNotFoundError,
            "message": "File not found"
        },
        {
            "name": "permission_denied",
            "exception": PermissionError,
            "message": "Permission denied"
        },
        {
            "name": "invalid_format",
            "exception": ValueError,
            "message": "Invalid file format"
        },
        {
            "name": "corrupted_file",
            "exception": IOError,
            "message": "Corrupted file"
        },
        {
            "name": "out_of_memory",
            "exception": MemoryError,
            "message": "Out of memory"
        }
    ]
