# Makefile for document-to-markdown project
.PHONY: help install install-dev clean lint format type-check test test-cov test-quick docs build

# Default target
help:
	@echo "Available targets:"
	@echo "  install      - Install production dependencies"
	@echo "  install-dev  - Install development dependencies"
	@echo "  clean        - Clean build artifacts and cache"
	@echo "  lint         - Run all linting tools"
	@echo "  format       - Format code with black and isort"
	@echo "  type-check   - Run mypy type checking"
	@echo "  test         - Run all tests"
	@echo "  test-cov     - Run tests with coverage"
	@echo "  test-quick   - Run tests without coverage"
	@echo "  docs         - Build documentation"
	@echo "  build        - Build package"

# Installation targets
install:
	pip install -r requirements.txt

install-dev:
	pip install -r requirements/dev.txt
	pip install -e .

# Clean up
clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	rm -rf .coverage
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

# Code quality
lint:
	flake8 src tests
	mypy src tests
	black --check src tests
	isort --check-only src tests

format:
	black src tests
	isort src tests

type-check:
	mypy src tests

# Testing
test:
	pytest tests/ -v --cov=src --cov-report=html --cov-report=term

test-cov:
	pytest tests/ -v --cov=src --cov-report=html --cov-report=term --cov-fail-under=80

test-quick:
	pytest tests/ -v

# Documentation
docs:
	cd docs && make html

# Build
build:
	python -m build

# Development workflow
dev-setup: install-dev
	pre-commit install

# CI workflow
ci: lint test-cov