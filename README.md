# Document Converter - 文書変換システム

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Tests](https://img.shields.io/badge/tests-passing-green.svg)](https://github.com/spec-kit/to_markdown)

多様な文書形式をMarkdownに変換する包括的なシステムです。Word、Excel、PowerPoint、PDF等の文書を高品質でMarkdownに変換し、文書の構造や書式を可能な限り保持します。

## 🌟 特徴

### 📄 サポート文書形式
- **Word文書 (.docx)**: テキスト、表、画像、スタイル、書式
- **Excelスプレッドシート (.xlsx)**: データ、数式、グラフ、複数シート
- **PowerPointプレゼンテーション (.pptx)**: スライド、テキスト、画像、ノート
- **PDF文書 (.pdf)**: レイアウト保持テキスト抽出

### 🤖 インテリジェント処理
- **適応的OCR**: メタデータ分析とTesseractフォールバック
- **Mermaid図表**: 自動フローチャートと図表変換
- **品質スコアリング**: 4軸評価（構造、内容、視覚、可読性）
- **バッチ処理**: 複数文書の効率的処理

### 🎯 出力オプション
- **純粋Markdown**: クリーンで読みやすいmarkdown出力
- **JSON形式**: プログラム処理用構造化データ
- **品質レポート**: 詳細な変換評価
- **設定可能**: YAML設定管理

## 🚀 クイックスタート

### インストール

```bash
# PyPIからインストール（利用可能になったら）
pip install document-converter

# またはソースからインストール
git clone https://github.com/spec-kit/to_markdown.git
cd to_markdown
pip install -e .
```

### 基本的な使用方法

```bash
# Word文書の変換
doc2md convert document.docx

# 品質スコアリング付きで変換
doc2md convert document.docx --quality-score

# Batch conversion
doc2md convert *.docx --output-dir ./markdown

# JSON output format
doc2md convert document.xlsx --format json
```

### Configuration

```bash
# Initialize configuration
doc2md config init

# Show current settings
doc2md config show

# Update OCR settings
doc2md config set ocr.enabled true
doc2md config set ocr.language eng+jpn
```

## 📋 Requirements

### System Requirements
- **Python**: 3.11 or higher
- **Operating System**: Windows, macOS, or Linux
- **Memory**: 512MB RAM minimum (2GB recommended for large documents)
- **Storage**: 100MB free space

### Optional Dependencies
- **Tesseract OCR**: For image text extraction
- **Graphviz**: For enhanced diagram processing
- **ImageMagick**: For advanced image manipulation

## 🛠️ Development

### Development Setup

```bash
# Clone repository
git clone https://github.com/spec-kit/document-to-markdown.git
cd document-to-markdown

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install development dependencies
pip install -r requirements/dev.txt
pip install -e .

# Setup pre-commit hooks
pre-commit install
```

### Development Commands

```bash
# Format code
make format

# Run linting
make lint

# Run tests
make test

# Run tests with coverage
make test-cov

# Build package
make build

# On Windows, use PowerShell scripts:
.\dev-tools.ps1 format
.\dev-tools.ps1 test
```

### Project Structure

```
document-to-markdown/
├── src/                    # Source code
│   ├── models/            # Data models
│   ├── services/          # Business logic
│   │   ├── parsers/       # Document parsers
│   │   ├── analysis/      # Content analysis
│   │   └── generators/    # Markdown generators
│   ├── cli/               # Command-line interface
│   └── lib/               # Utilities and configuration
├── tests/                 # Test suite
│   ├── contract/          # Contract tests
│   ├── integration/       # Integration tests
│   ├── unit/             # Unit tests
│   └── fixtures/         # Test data
├── requirements/          # Dependency specifications
└── docs/                 # Documentation
```

## 🧪 Testing

We use a comprehensive testing strategy:

- **Contract Tests**: Verify CLI behavior and API contracts
- **Integration Tests**: Test complete workflows
- **Unit Tests**: Test individual components
- **Performance Tests**: Benchmark conversion speed and memory usage

```bash
# Run all tests
pytest

# Run specific test categories
pytest tests/contract/     # Contract tests
pytest tests/integration/  # Integration tests
pytest tests/unit/         # Unit tests

# Run with coverage
pytest --cov=src --cov-report=html
```

## 📚 Documentation

- **[User Guide](docs/user-guide.md)**: Comprehensive usage documentation
- **[API Reference](docs/api-reference.md)**: Developer API documentation
- **[Configuration](docs/configuration.md)**: Configuration options and examples
- **[Contributing](docs/contributing.md)**: Development and contribution guidelines
- **[Changelog](CHANGELOG.md)**: Version history and changes

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](docs/contributing.md) for details.

### Quick Contribution Steps

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Add tests for your changes
5. Ensure all tests pass (`make test`)
6. Commit your changes (`git commit -m 'Add amazing feature'`)
7. Push to the branch (`git push origin feature/amazing-feature`)
8. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [python-docx](https://github.com/python-openxml/python-docx) for Word document processing
- [openpyxl](https://openpyxl.readthedocs.io/) for Excel spreadsheet handling
- [python-pptx](https://github.com/scanny/python-pptx) for PowerPoint processing
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) for optical character recognition
- [Click](https://click.palletsprojects.com/) for the CLI framework

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/spec-kit/document-to-markdown/issues)
- **Discussions**: [GitHub Discussions](https://github.com/spec-kit/document-to-markdown/discussions)
- **Email**: [team@spec-kit.dev](mailto:team@spec-kit.dev)

---

<div align="center">
  <sub>Built with ❤️ by the spec-kit team</sub>
</div>