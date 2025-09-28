#!/usr/bin/env python3
"""
Setup script for document-to-markdown converter.

This package provides a CLI tool for converting Microsoft Office documents
(Word, Excel, PowerPoint) and PDFs to Markdown format with visual element preservation.
"""

from setuptools import setup, find_packages
import os
from pathlib import Path

# Project root directory
PROJECT_ROOT = Path(__file__).parent

# Read long description from README
def read_readme() -> str:
    """Read README.md file for long description."""
    readme_path = PROJECT_ROOT / "README.md"
    try:
        with open(readme_path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return (
            "# Document to Markdown Converter\n\n"
            "A powerful CLI tool for converting Office documents to Markdown format "
            "with visual element preservation, adaptive OCR, and quality scoring."
        )

# Read version from package
def read_version() -> str:
    """Read version from package __init__.py."""
    init_path = PROJECT_ROOT / "src" / "__init__.py"
    try:
        with open(init_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("__version__"):
                    return line.split("=")[1].strip().strip('"\'')
    except FileNotFoundError:
        pass
    return "0.1.0"

# Read requirements from file
def read_requirements(filename: str) -> list[str]:
    """Read requirements from file, filtering comments and includes."""
    requirements = []
    req_path = PROJECT_ROOT / filename
    try:
        with open(req_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                # Skip comments, empty lines, and include directives
                if line and not line.startswith("#") and not line.startswith("-r"):
                    # Handle inline comments
                    req = line.split("#")[0].strip()
                    if req:
                        requirements.append(req)
    except FileNotFoundError:
        print(f"Warning: Requirements file {filename} not found")
    return requirements

setup(
    # ===== PACKAGE IDENTIFICATION =====
    name="document-to-markdown",
    version=read_version(),
    
    # ===== AUTHOR INFORMATION =====
    author="spec-kit development team",
    author_email="team@spec-kit.dev",
    maintainer="spec-kit team",
    maintainer_email="maintainers@spec-kit.dev",
    
    # ===== PACKAGE DESCRIPTION =====
    description="CLI tool for converting Office documents to Markdown with visual element preservation",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    
    # ===== PROJECT URLS =====
    url="https://github.com/spec-kit/document-to-markdown",
    project_urls={
        "Homepage": "https://github.com/spec-kit/document-to-markdown",
        "Documentation": "https://document-to-markdown.readthedocs.io/",
        "Repository": "https://github.com/spec-kit/document-to-markdown.git",
        "Bug Reports": "https://github.com/spec-kit/document-to-markdown/issues",
        "Feature Requests": "https://github.com/spec-kit/document-to-markdown/discussions",
        "Changelog": "https://github.com/spec-kit/document-to-markdown/blob/main/CHANGELOG.md",
        "Funding": "https://github.com/sponsors/spec-kit",
    },
    
    # ===== PACKAGE DISCOVERY =====
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    include_package_data=True,
    
    # ===== CLASSIFICATION =====
    classifiers=[
        # Development Status
        "Development Status :: 3 - Alpha",
        
        # Intended Audience
        "Intended Audience :: Developers",
        "Intended Audience :: End Users/Desktop",
        "Intended Audience :: Information Technology",
        "Intended Audience :: System Administrators",
        
        # License
        "License :: OSI Approved :: MIT License",
        
        # Operating System
        "Operating System :: OS Independent",
        "Operating System :: Microsoft :: Windows",
        "Operating System :: POSIX :: Linux", 
        "Operating System :: MacOS",
        
        # Programming Language
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3 :: Only",
        
        # Topic Classification
        "Topic :: Office/Business :: Office Suites",
        "Topic :: Text Processing :: Markup",
        "Topic :: Text Processing :: Markup :: Markdown", 
        "Topic :: Utilities",
        "Topic :: Documentation",
        "Topic :: Software Development :: Documentation",
        "Topic :: System :: Archiving :: Conversion",
        
        # Natural Language
        "Natural Language :: English",
        "Natural Language :: Japanese",
        
        # Environment
        "Environment :: Console",
        "Environment :: No Input/Output (Daemon)",
    ],
    
    # ===== REQUIREMENTS =====
    python_requires=">=3.11",
    install_requires=read_requirements("requirements/base.txt"),
    extras_require={
        "dev": read_requirements("requirements/dev.txt"),
        "optional": read_requirements("requirements/optional.txt"),
        "all": (
            read_requirements("requirements/dev.txt") +
            read_requirements("requirements/optional.txt")
        ),
        # Feature-specific extras
        "ocr": ["easyocr==1.7.0", "paddleocr==2.7.0.3"],
        "ml": ["torch==2.1.0", "torchvision==0.16.0", "transformers==4.35.0"],
        "cloud": ["boto3==1.29.7", "google-cloud-storage==2.10.0"],
        "performance": ["memory-profiler==0.61.0", "py-spy==0.3.14"],
    },
    
    # ===== ENTRY POINTS =====
    entry_points={
        "console_scripts": [
            "doc2md=cli.main:main",
            "document-to-markdown=cli.main:main",
            "to-markdown=cli.main:main",
        ],
    },
    
    # ===== PACKAGE CONFIGURATION =====
    zip_safe=False,
    keywords=[
        "document", "markdown", "converter", "office", "word", "excel", 
        "powerpoint", "pdf", "cli", "ocr", "mermaid", "diagrams",
        "conversion", "automation", "productivity", "documentation"
    ],
)