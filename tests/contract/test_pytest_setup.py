"""
Sample contract test to verify pytest configuration.

This test validates that the CLI interface contract is maintained.
"""

import pytest
from click.testing import CliRunner


@pytest.mark.contract
def test_pytest_setup():
    """Test that pytest is properly configured."""
    assert True


@pytest.mark.contract
def test_cli_runner_fixture(cli_runner):
    """Test that CLI runner fixture is available."""
    assert isinstance(cli_runner, CliRunner)


@pytest.mark.contract  
def test_temp_dir_fixture(temp_dir):
    """Test that temp directory fixture works."""
    assert temp_dir.exists()
    assert temp_dir.is_dir()


@pytest.mark.contract
def test_mock_config_fixture(mock_config):
    """Test that mock config fixture is available."""
    assert isinstance(mock_config, dict)
    assert "ocr" in mock_config
    assert "quality" in mock_config