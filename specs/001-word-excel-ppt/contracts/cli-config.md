# CLI契約テスト: 設定管理

## エンドポイント
**コマンド**: `doc-to-md config [OPTIONS]`

## 基本契約

### 設定ファイル生成
```bash
doc-to-md config --init
```

**期待動作**: 
- カレントディレクトリに `config.yaml` を作成
- デフォルト設定値でファイルを初期化

**期待レスポンス**:
```
✓ 設定ファイルを作成しました: config.yaml
```

**生成される設定ファイル例**:
```yaml
# ドキュメント→Markdown変換ツール設定

# ログ設定
logging:
  output_destination: "stdout"  # "stdout" または ファイルパス
  level: "INFO"  # DEBUG, INFO, WARNING, ERROR
  format: "text"  # "text" または "json"

# 処理制限
limits:
  max_file_size: 512000  # バイト（500KB）
  max_processing_time: 30  # 秒
  memory_limit: 104857600  # バイト（100MB）

# 対応ファイル形式
supported_formats:
  - "docx"
  - "doc" 
  - "xlsx"
  - "xls"
  - "pptx"
  - "ppt"
  - "pdf"

# 出力オプション
output:
  default_directory: "."
  markdown_extension: ".md"
  preserve_structure: true
  include_metadata: false

# 変換オプション
conversion:
  chart_description_detail: "medium"  # "low", "medium", "high"
  table_format: "github"  # "github", "grid", "simple"
  image_alt_text: true
  form_field_details: true
```

### 設定表示
```bash
doc-to-md config --show
```

**期待レスポンス**:
```
現在の設定:

ログ設定:
  出力先: stdout
  レベル: INFO
  形式: text

処理制限:
  最大ファイルサイズ: 500KB
  最大処理時間: 30秒
  メモリ制限: 100MB

対応ファイル形式: docx, doc, xlsx, xls, pptx, ppt, pdf
```

### JSON形式設定表示
```bash
doc-to-md config --show --format json
```

**期待レスポンス**:
```json
{
  "config_file": "config.yaml",
  "settings": {
    "logging": {
      "output_destination": "stdout",
      "level": "INFO",
      "format": "text"
    },
    "limits": {
      "max_file_size": 512000,
      "max_processing_time": 30,
      "memory_limit": 104857600
    },
    "supported_formats": ["docx", "doc", "xlsx", "xls", "pptx", "ppt", "pdf"],
    "output": {
      "default_directory": ".",
      "markdown_extension": ".md",
      "preserve_structure": true,
      "include_metadata": false
    }
  }
}
```

## 設定更新契約

### 個別設定更新
```bash
doc-to-md config --set limits.max_processing_time=60
```

**期待レスポンス**:
```
✓ 設定を更新しました: limits.max_processing_time = 60
```

### 複数設定更新
```bash
doc-to-md config --set limits.max_file_size=1048576 --set logging.level=DEBUG
```

**期待レスポンス**:
```
✓ 設定を更新しました: limits.max_file_size = 1048576
✓ 設定を更新しました: logging.level = DEBUG
```

### ログ出力先変更
```bash
doc-to-md config --set logging.output_destination=conversion.log
```

**期待レスポンス**:
```
✓ 設定を更新しました: logging.output_destination = conversion.log
```

## 設定検証契約

### 無効な設定値
```bash
doc-to-md config --set limits.max_processing_time=-10
```

**期待レスポンス**:
```
✗ 無効な設定値: limits.max_processing_time は正の数である必要があります
```

**終了コード**: 1

### 存在しない設定キー
```bash
doc-to-md config --set invalid.setting=value
```

**期待レスポンス**:
```
✗ 未知の設定キー: invalid.setting
```

**終了コード**: 1

### 設定ファイル破損
```bash
doc-to-md config --show  # 破損したconfig.yamlが存在
```

**期待レスポンス**:
```
✗ 設定ファイルが破損しています: config.yaml
デフォルト設定を使用します

現在の設定: [デフォルト値表示]
```

**終了コード**: 0（警告だがデフォルト値で継続）

## ヘルプ契約

```bash
doc-to-md config --help
```

**期待出力**:
```
Usage: doc-to-md config [OPTIONS]

  設定ファイルの管理

Options:
  --init                 設定ファイルを初期化
  --show                 現在の設定を表示
  --set KEY=VALUE        設定値を更新
  --config PATH          設定ファイルパス [default: config.yaml]
  --format [text|json]   出力形式 [default: text]
  --help                 このメッセージを表示

Examples:
  doc-to-md config --init                    # 設定ファイル作成
  doc-to-md config --show                    # 設定表示
  doc-to-md config --set logging.level=DEBUG # ログレベル変更
```

## 終了コード定義

- **0**: 正常終了
- **1**: 設定エラー（無効な値、未知のキー等）
- **2**: コマンドライン引数エラー  
- **3**: 設定ファイルアクセスエラー（権限、パス等）