"""
Contract test specific fixtures and configuration.

Contract tests verify that the CLI interface and API contracts
are maintained across changes.
"""

import pytest
from click.testing import CliRunner
from pathlib import Path
from typing import Dict, Any


@pytest.fixture
def cli_contract_runner() -> CliRunner:
    """CLI runner configured for contract testing."""
    return CliRunner(mix_stderr=False)


@pytest.fixture
def contract_test_docs(tmp_path: Path) -> Dict[str, Path]:
    """Create minimal test documents for contract validation."""
    docs = {}
    
    # Create minimal Word document placeholder
    word_doc = tmp_path / "contract_test.docx"
    word_doc.write_text("Contract test document")
    docs["word"] = word_doc
    
    # Create minimal Excel document placeholder
    excel_doc = tmp_path / "contract_test.xlsx"
    excel_doc.write_text("Contract test spreadsheet")
    docs["excel"] = excel_doc
    
    # Create minimal PowerPoint document placeholder
    ppt_doc = tmp_path / "contract_test.pptx"
    ppt_doc.write_text("Contract test presentation")
    docs["ppt"] = ppt_doc
    
    return docs


@pytest.fixture
def expected_cli_exit_codes() -> Dict[str, int]:
    """Expected exit codes for different CLI scenarios."""
    return {
        "success": 0,
        "file_not_found": 2,
        "invalid_format": 1,
        "permission_error": 1,
        "configuration_error": 1,
    }


@pytest.fixture
def expected_output_structure() -> Dict[str, Any]:
    """Expected structure of CLI outputs."""
    return {
        "json_output": {
            "required_fields": [
                "source_file",
                "output_file", 
                "conversion_time",
                "quality_score",
                "status"
            ],
            "optional_fields": [
                "warnings",
                "metadata",
                "visual_elements"
            ]
        },
        "markdown_output": {
            "required_elements": [
                "# ",  # At least one heading
                "\n"   # Proper line breaks
            ]
        }
    }
