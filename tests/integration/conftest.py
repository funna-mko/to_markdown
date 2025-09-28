"""
Integration test specific fixtures and configuration.

Integration tests verify complete workflows from document input
to markdown output with all components working together.
"""

import pytest
from pathlib import Path
from typing import Dict, List, Any
import tempfile
import shutil


@pytest.fixture(scope="session")
def integration_test_workspace(tmp_path_factory) -> Path:
    """Create a temporary workspace for integration tests."""
    workspace = tmp_path_factory.mktemp("integration_workspace")
    
    # Create subdirectories
    (workspace / "input").mkdir()
    (workspace / "output").mkdir()
    (workspace / "config").mkdir()
    (workspace / "temp").mkdir()
    
    return workspace


@pytest.fixture
def integration_config(integration_test_workspace: Path) -> Dict[str, Any]:
    """Integration test configuration."""
    config_file = integration_test_workspace / "config" / "test_config.yaml"
    
    config = {
        "input_dir": str(integration_test_workspace / "input"),
        "output_dir": str(integration_test_workspace / "output"),
        "temp_dir": str(integration_test_workspace / "temp"),
        "ocr": {
            "enabled": True,
            "language": "eng",
            "confidence_threshold": 60,
        },
        "quality": {
            "enabled": True,
            "min_score": 0.5,
        },
        "mermaid": {
            "enabled": True,
            "output_format": "svg",
        },
        "logging": {
            "level": "DEBUG",
            "file": str(integration_test_workspace / "test.log"),
        }
    }
    
    return config


@pytest.fixture
def workflow_test_scenarios() -> List[Dict[str, Any]]:
    """Test scenarios for workflow validation."""
    return [
        {
            "name": "simple_word_conversion",
            "input_type": "docx",
            "expected_outputs": ["markdown"],
            "quality_threshold": 0.8,
        },
        {
            "name": "excel_with_charts",
            "input_type": "xlsx",
            "expected_outputs": ["markdown", "csv"],
            "quality_threshold": 0.7,
        },
        {
            "name": "powerpoint_with_images",
            "input_type": "pptx",
            "expected_outputs": ["markdown"],
            "requires_ocr": True,
            "quality_threshold": 0.6,
        },
        {
            "name": "pdf_with_mixed_content",
            "input_type": "pdf",
            "expected_outputs": ["markdown"],
            "requires_ocr": True,
            "quality_threshold": 0.5,
        },
        {
            "name": "batch_processing",
            "input_type": "mixed",
            "input_count": 5,
            "expected_outputs": ["markdown"],
            "parallel_processing": True,
        }
    ]


@pytest.fixture
def performance_benchmarks() -> Dict[str, Any]:
    """Performance benchmarks for integration tests."""
    return {
        "conversion_speed": {
            "word_small": {"max_time": 5.0, "size_mb": 0.1},
            "word_large": {"max_time": 30.0, "size_mb": 10.0},
            "excel_small": {"max_time": 3.0, "size_mb": 0.1},
            "excel_large": {"max_time": 60.0, "size_mb": 20.0},
            "ppt_small": {"max_time": 10.0, "size_mb": 1.0},
            "ppt_large": {"max_time": 120.0, "size_mb": 50.0},
        },
        "memory_usage": {
            "max_memory_mb": 512,
            "memory_leak_threshold": 0.1,  # 10% growth
        },
        "quality_scores": {
            "min_structure_score": 0.8,
            "min_content_score": 0.7,
            "min_visual_score": 0.6,
            "min_readability_score": 0.7,
        }
    }


@pytest.fixture
def cleanup_integration_artifacts():
    """Cleanup fixture for integration test artifacts."""
    artifacts = []
    
    def register_artifact(path: Path):
        """Register an artifact for cleanup."""
        artifacts.append(path)
    
    yield register_artifact
    
    # Cleanup
    for artifact in artifacts:
        if artifact.exists():
            if artifact.is_dir():
                shutil.rmtree(artifact)
            else:
                artifact.unlink()
