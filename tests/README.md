# テストディレクトリ構造

## 概要
このテストスイートは、Office文書からMarkdown変換CLIツールの品質を保証するための包括的なテストを提供します。

## テストカテゴリ

### Contract Tests (`contract/`)
- CLI インターフェースの仕様テスト
- APIコントラクトの検証
- 入出力形式の検証
- エラーハンドリングの仕様確認

### Integration Tests (`integration/`)  
- エンドツーエンドワークフローテスト
- 複数コンポーネント間の連携確認
- 実際の文書ファイルを使用した変換テスト
- パフォーマンス要件の検証

### Unit Tests (`unit/`)
- 個別コンポーネントの単体テスト
- モックを使用した分離テスト
- エラーケースの詳細テスト
- エッジケースの検証

### Performance Tests (`performance/`)
- レスポンス時間の測定
- メモリ使用量の監視
- スループットの測定
- ストレステスト

## 実行方法

### 全テスト実行
```bash
pytest
```

### カテゴリ別実行
```bash
# 単体テストのみ
pytest tests/unit/

# 統合テストのみ  
pytest tests/integration/

# コントラクトテストのみ
pytest tests/contract/

# パフォーマンステストのみ
pytest tests/performance/
```

### マーカー別実行
```bash
# 高速テストのみ
pytest -m "fast"

# 遅いテストを除外
pytest -m "not slow"

# OCRが必要なテストのみ
pytest -m "requires_ocr"
```

## テスト設定

### pytest.ini
プロジェクトルートの `pytest.ini` でテスト設定を管理

### conftest.py ファイル
- `tests/conftest.py` - 全体共通フィクスチャ
- `tests/contract/conftest.py` - コントラクトテスト専用
- `tests/integration/conftest.py` - 統合テスト専用  
- `tests/unit/conftest.py` - 単体テスト専用
- `tests/performance/conftest.py` - パフォーマンステスト専用

## テストフィクスチャ

### 共通フィクスチャ
- `cli_runner` - Click CLI テストランナー
- `temp_dir` - 一時ディレクトリ
- `mock_config` - モック設定
- `sample_*_doc` - サンプル文書ファイル

### テストデータ
`fixtures/` ディレクトリにテスト用データを配置：
- `sample_documents/` - テスト用文書
- `expected_outputs/` - 期待される出力

## 品質基準

### カバレッジ目標
- 単体テスト: 90%以上
- 統合テスト: 主要ワークフロー100%
- エラーケース: 80%以上

### パフォーマンス基準
- Word文書変換: 1MB/秒以上
- Excel文書変換: 0.5MB/秒以上  
- PowerPoint文書変換: 0.8MB/秒以上
- メモリ使用量: 512MB以下

## CI/CD 統合

### GitHub Actions
```yaml
- name: Run tests
  run: |
    pytest --cov=src --cov-report=xml
    pytest -m "not slow" --tb=short
```

### 継続的品質監視
- テストカバレッジレポート
- パフォーマンス回帰検知
- セキュリティテスト結果