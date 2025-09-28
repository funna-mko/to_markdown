# Document Conversion Test Fixtures

このディレクトリには、文書変換システムのテスト用フィクスチャが格納されています。

## 構造

### documents/
テスト用のサンプル文書ファイル:
- `sample_simple.txt` - 基本的な文書構造のテスト用
- `sample_complex.txt` - 複雑な文書構造のテスト用（表、コードブロック、図表など）
- `sample_word.docx` - Word文書テスト用（未実装）
- `sample_excel.xlsx` - Excel文書テスト用（未実装）
- `sample_powerpoint.pptx` - PowerPoint文書テスト用（未実装）
- `sample_pdf.pdf` - PDF文書テスト用（未実装）

### expected_outputs/
期待される出力結果:
- `sample_simple.md` - sample_simple.txt の期待されるMarkdown出力
- `sample_complex.md` - sample_complex.txt の期待されるMarkdown出力
- `sample_word.md` - sample_word.docx の期待される出力（未実装）
- `sample_excel.md` - sample_excel.xlsx の期待される出力（未実装）
- `sample_powerpoint.md` - sample_powerpoint.pptx の期待される出力（未実装）
- `sample_pdf.md` - sample_pdf.pdf の期待される出力（未実装）

### config/
テスト用設定ファイル:
- `test_config.yaml` - 標準的なテスト設定
- `minimal_config.json` - 最小限の設定でのテスト用
- `advanced_config.yaml` - 高度な機能を有効にしたテスト設定（未実装）

### templates/
テスト用テンプレートファイル:
- `basic_template.md` - 基本的なMarkdownテンプレート（未実装）
- `report_template.md` - レポート形式のテンプレート（未実装）
- `presentation_template.md` - プレゼンテーション形式のテンプレート（未実装）

## 使用方法

テストフィクスチャの使用例：

```python
import pytest
from pathlib import Path

@pytest.fixture
def fixtures_dir():
    """テストフィクスチャディレクトリのパス"""
    return Path(__file__).parent / "fixtures"

@pytest.fixture  
def sample_documents(fixtures_dir):
    """サンプル文書ファイルのパス"""
    return {
        'simple': fixtures_dir / "documents" / "sample_simple.txt",
        'complex': fixtures_dir / "documents" / "sample_complex.txt"
    }

@pytest.fixture
def expected_outputs(fixtures_dir):
    """期待される出力ファイルのパス"""
    return {
        'simple': fixtures_dir / "expected_outputs" / "sample_simple.md",
        'complex': fixtures_dir / "expected_outputs" / "sample_complex.md"
    }

def test_document_conversion(sample_documents, expected_outputs):
    # テスト実装
    pass
```

## テストデータの特徴

### sample_simple.txt
- 基本的な見出し構造（H1, H2, H3）
- 段落テキスト
- 箇条書きリスト
- 番号付きリスト
- 簡単な表

### sample_complex.txt
- 複雑な見出し階層
- ネストした箇条書き
- 複数列の表
- コードブロック
- 引用ブロック
- インラインフォーマット（太字、斜体）
- リンクとURL
- 特殊文字とエンコーディングテスト

## 追加の考慮事項

1. **エンコーディング**: すべてのテキストファイルはUTF-8エンコーディング
2. **改行コード**: Unix形式（LF）で統一
3. **ファイルサイズ**: テスト実行時間を考慮した適切なサイズ
4. **カバレッジ**: 様々な文書構造パターンをカバー

## 拡張計画

将来的に追加予定のフィクスチャ:
- 多言語文書サンプル
- 画像を含む文書
- 大容量ファイルのテスト用サンプル
- エラー条件テスト用の不正な文書

1. `sample_documents/`に新しいサンプル文書を追加
2. `expected_outputs/`に対応する期待結果を追加
3. テストファイルでfixture名を更新

## 注意事項

- サンプル文書は著作権に注意して作成してください
- ファイルサイズは可能な限り小さく保ってください
- バイナリファイルはGitLFS の使用を検討してください