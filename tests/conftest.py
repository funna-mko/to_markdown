"""
Pytest configuration and shared fixtures for document-to-markdown tests.

This module provides shared test fixtures, markers, and configuration
for the entire test suite.
"""

import os
import tempfile
from pathlib import Path
from typing import Any, Dict, Generator, List

import pytest
from click.testing import CliRunner

# Test data directory
TEST_DATA_DIR = Path(__file__).parent / "fixtures"
SAMPLE_DOCS_DIR = TEST_DATA_DIR / "sample_documents"
EXPECTED_OUTPUTS_DIR = TEST_DATA_DIR / "expected_outputs"


# ===== PYTEST CONFIGURATION =====

def pytest_configure(config: pytest.Config) -> None:
    """Configure pytest with custom settings."""
    # Register custom markers
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "contract: marks tests as contract tests"
    )
    config.addinivalue_line(
        "markers", "unit: marks tests as unit tests"
    )
    config.addinivalue_line(
        "markers", "performance: marks tests as performance tests"
    )
    config.addinivalue_line(
        "markers", "requires_ocr: marks tests that require OCR tools"
    )
    config.addinivalue_line(
        "markers", "requires_internet: marks tests that require internet"
    )


def pytest_collection_modifyitems(config: pytest.Config, items: List[pytest.Item]) -> None:
    """Modify test collection to add markers based on test location."""
    for item in items:
        # Auto-mark tests based on directory structure
        test_path = str(item.fspath)
        
        if "integration" in test_path:
            item.add_marker(pytest.mark.integration)
        elif "contract" in test_path:
            item.add_marker(pytest.mark.contract)
        elif "unit" in test_path:
            item.add_marker(pytest.mark.unit)
        elif "performance" in test_path:
            item.add_marker(pytest.mark.performance)
            item.add_marker(pytest.mark.slow)


# ===== SHARED FIXTURES =====

@pytest.fixture(scope="session")
def test_data_dir() -> Path:
    """Path to test data directory."""
    return TEST_DATA_DIR


@pytest.fixture(scope="session")
def sample_docs_dir() -> Path:
    """Path to sample documents directory."""
    return SAMPLE_DOCS_DIR


@pytest.fixture(scope="session")
def expected_outputs_dir() -> Path:
    """Path to expected outputs directory."""
    return EXPECTED_OUTPUTS_DIR


@pytest.fixture
def temp_dir() -> Generator[Path, None, None]:
    """Create temporary directory for test outputs."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        yield Path(tmp_dir)


@pytest.fixture
def cli_runner() -> CliRunner:
    """Click CLI test runner."""
    return CliRunner()


@pytest.fixture
def mock_config() -> Dict[str, Any]:
    """Mock configuration for testing."""
    return {
        "ocr": {
            "enabled": True,
            "language": "eng",
            "confidence_threshold": 60,
        },
        "quality": {
            "min_score": 0.7,
            "include_visual_elements": True,
        },
        "output": {
            "format": "markdown",
            "include_metadata": True,
        },
        "mermaid": {
            "enabled": True,
            "diagram_types": ["flowchart", "sequence", "class"],
        },
    }


@pytest.fixture
def sample_word_doc(sample_docs_dir: Path) -> Path:
    """Path to sample Word document."""
    doc_path = sample_docs_dir / "sample.docx"
    if not doc_path.exists():
        pytest.skip(f"Sample Word document not found: {doc_path}")
    return doc_path


@pytest.fixture
def sample_excel_doc(sample_docs_dir: Path) -> Path:
    """Path to sample Excel document."""
    doc_path = sample_docs_dir / "sample.xlsx"
    if not doc_path.exists():
        pytest.skip(f"Sample Excel document not found: {doc_path}")
    return doc_path


@pytest.fixture
def sample_ppt_doc(sample_docs_dir: Path) -> Path:
    """Path to sample PowerPoint document."""
    doc_path = sample_docs_dir / "sample.pptx"
    if not doc_path.exists():
        pytest.skip(f"Sample PowerPoint document not found: {doc_path}")
    return doc_path


@pytest.fixture
def sample_pdf_doc(sample_docs_dir: Path) -> Path:
    """Path to sample PDF document."""
    doc_path = sample_docs_dir / "sample.pdf"
    if not doc_path.exists():
        pytest.skip(f"Sample PDF document not found: {doc_path}")
    return doc_path


# ===== HELPER FUNCTIONS =====

def skip_if_no_tesseract() -> None:
    """Skip test if Tesseract is not available."""
    try:
        import pytesseract
        pytesseract.get_tesseract_version()
    except Exception:
        pytest.skip("Tesseract OCR not available")


def skip_if_no_internet() -> None:
    """Skip test if internet connection is not available."""
    import socket
    try:
        socket.create_connection(("8.8.8.8", 53), timeout=3)
    except OSError:
        pytest.skip("Internet connection not available")


# ===== PERFORMANCE TESTING HELPERS =====

@pytest.fixture
def performance_threshold() -> Dict[str, float]:
    """Performance thresholds for different operations."""
    return {
        "word_conversion_mb_per_sec": 1.0,  # MB per second
        "excel_conversion_mb_per_sec": 0.5,
        "ppt_conversion_mb_per_sec": 0.8,
        "pdf_conversion_mb_per_sec": 0.3,
        "ocr_processing_mb_per_sec": 0.1,
        "max_memory_mb": 512,  # Maximum memory usage in MB
    }


@pytest.fixture
def memory_profiler():
    """Memory profiling fixture."""
    try:
        from memory_profiler import profile
        return profile
    except ImportError:
        pytest.skip("memory-profiler not available")