# CLI契約テスト: ファイル変換

## エンドポイント
**コマンド**: `doc-to-md convert [OPTIONS] INPUT_FILES...`

## 基本契約

### 正常ケース
```bash
# 単一ファイル変換
doc-to-md convert document.docx
# 期待結果: document.md が作成され、変換成功メッセージが標準出力

# 複数ファイル変換
doc-to-md convert file1.docx file2.xlsx file3.pptx
# 期待結果: 各ファイルに対応する .md ファイルが作成

# ワイルドカード指定
doc-to-md convert *.docx
# 期待結果: 該当する全ての .docx ファイルが変換

# 出力先指定
doc-to-md convert --output-dir ./output document.docx
# 期待結果: ./output/document.md が作成
```

### レスポンス形式

#### 成功時（標準出力）
```
✓ document.docx → document.md (処理時間: 2.3秒)
✓ file2.xlsx → file2.md (処理時間: 1.8秒)

変換完了: 2ファイル成功, 0ファイル失敗
```

#### JSON形式出力
```bash
doc-to-md convert --format json document.docx
```

```json
{
  "status": "success",
  "summary": {
    "total_files": 1,
    "successful": 1,
    "failed": 0,
    "skipped": 0
  },
  "results": [
    {
      "input_file": "document.docx",
      "output_file": "document.md",
      "status": "success",
      "processing_time": 2.3,
      "elements_converted": 15,
      "file_size": 45120
    }
  ]
}
```

## エラー契約

### ファイルサイズ超過
```bash
doc-to-md convert large_file.docx  # 500KB超過
```

**期待レスポンス**:
```
✗ large_file.docx: ファイルサイズが制限を超過 (1.2MB > 500KB)

変換完了: 0ファイル成功, 1ファイル失敗
```

**終了コード**: 1

### 処理時間超過
```bash
doc-to-md convert complex_document.pptx  # 30秒超過
```

**期待レスポンス**:
```
✗ complex_document.pptx: 処理時間が制限を超過 (タイムアウト: 30秒)

変換完了: 0ファイル成功, 1ファイル失敗
```

**終了コード**: 1

### 非対応ファイル形式
```bash
doc-to-md convert image.jpg
```

**期待レスポンス**:
```
✗ image.jpg: サポートされていないファイル形式

変換完了: 0ファイル成功, 1ファイル失敗
```

**終了コード**: 1

### ファイル未発見
```bash
doc-to-md convert nonexistent.docx
```

**期待レスポンス**:
```
✗ nonexistent.docx: ファイルが見つかりません

変換完了: 0ファイル成功, 1ファイル失敗
```

**終了コード**: 1

## オプション契約

### ヘルプ表示
```bash
doc-to-md convert --help
```

**期待出力**:
```
Usage: doc-to-md convert [OPTIONS] INPUT_FILES...

  Office文書をMarkdown形式に変換します

Arguments:
  INPUT_FILES...  変換対象ファイル（ワイルドカード可） [required]

Options:
  --output-dir PATH    出力ディレクトリ [default: current directory]
  --format [text|json] 出力形式 [default: text]
  --config PATH        設定ファイルパス [default: config.yaml]
  --log-file PATH      ログファイルパス
  --timeout INTEGER    最大処理時間（秒） [default: 30]
  --max-size INTEGER   最大ファイルサイズ（バイト） [default: 512000]
  --help               このメッセージを表示
```

### 設定ファイル指定
```bash
doc-to-md convert --config custom.yaml document.docx
```

**期待動作**: custom.yaml の設定を使用して変換実行

### ログファイル出力
```bash
doc-to-md convert --log-file conversion.log document.docx
```

**期待動作**: ログが conversion.log に出力される

## バッチ処理契約

### 混合ファイル処理
```bash
doc-to-md convert file1.docx invalid.txt file2.xlsx large.pdf
```

**期待レスポンス**:
```
✓ file1.docx → file1.md (処理時間: 2.1秒)
✗ invalid.txt: サポートされていないファイル形式
✓ file2.xlsx → file2.md (処理時間: 1.5秒)
✗ large.pdf: ファイルサイズが制限を超過 (800KB > 500KB)

変換完了: 2ファイル成功, 2ファイル失敗
```

**終了コード**: 1（一部失敗）

### 空のワイルドカード
```bash
doc-to-md convert *.docx  # 該当ファイルなし
```

**期待レスポンス**:
```
✗ 変換対象ファイルが見つかりません

変換完了: 0ファイル成功, 0ファイル失敗
```

**終了コード**: 1

## 終了コード定義

- **0**: 全ファイル正常変換完了
- **1**: 一部または全ファイル変換失敗
- **2**: コマンドライン引数エラー
- **3**: 設定ファイルエラー
- **4**: システムエラー（権限、ディスク容量等）