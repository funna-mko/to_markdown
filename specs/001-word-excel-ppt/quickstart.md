# クイックスタートガイド: ドキュメント→Markdown変換ツール

## インストール

### 方法1: pip経由（推奨）
```bash
pip install doc-to-markdown
```

### 方法2: ソースから
```bash
git clone https://github.com/your-org/doc-to-markdown.git
cd doc-to-markdown
pip install -e .
```

### 動作確認
```bash
doc-to-md --version
# 期待出力: doc-to-markdown version 1.0.0
```

## 基本的な使用方法

### 1. 単一ファイル変換
```bash
# Word文書を変換
doc-to-md convert example.docx
# 結果: example.md が作成される

# Excel文書を変換  
doc-to-md convert spreadsheet.xlsx
# 結果: spreadsheet.md が作成される

# PowerPoint文書を変換
doc-to-md convert presentation.pptx
# 結果: presentation.md が作成される

# PDF文書を変換
doc-to-md convert document.pdf
# 結果: document.md が作成される
```

### 2. 複数ファイル変換
```bash
# 複数ファイルを一度に変換
doc-to-md convert file1.docx file2.xlsx file3.pptx

# ワイルドカードを使用
doc-to-md convert *.docx
doc-to-md convert documents/*.pdf
```

### 3. 出力先指定
```bash
# 出力ディレクトリを指定
doc-to-md convert --output-dir ./converted document.docx
# 結果: ./converted/document.md が作成される
```

## 設定ファイルの使用

### 設定ファイル作成
```bash
doc-to-md config --init
# config.yaml が作成される
```

### 設定の確認と変更
```bash
# 現在の設定を表示
doc-to-md config --show

# 処理時間制限を60秒に変更
doc-to-md config --set limits.max_processing_time=60

# ログをファイルに出力
doc-to-md config --set logging.output_destination=conversion.log
```

## 実用的なユースケース

### ユースケース1: 技術文書の変換
```bash
# 技術仕様書ディレクトリの一括変換
doc-to-md convert --output-dir ./markdown-docs specs/*.docx

# 期待結果:
# - 図表は平文で説明される
# - 表はMarkdown形式に変換
# - 文書構造（見出し階層）が保持される
```

**変換例**:
```markdown
# システム仕様書

## 概要
本システムは...

## システム構成図
システム構成は以下の通りです：
- Webサーバー: ユーザーリクエストを処理
- データベースサーバー: データ永続化を担当  
- ロードバランサー: トラフィック分散

| コンポーネント | 役割 | 技術 |
|---|---|---|
| Webサーバー | HTTP処理 | Nginx |
| アプリサーバー | ビジネスロジック | Python/Django |
```

### ユースケース2: 会議資料の変換
```bash
# PowerPoint資料を変換
doc-to-md convert meeting-slides.pptx

# 期待結果:
# - スライド毎にセクション分割
# - グラフ・図表は内容説明に変換
# - 箇条書きはMarkdown形式に変換
```

**変換例**:
```markdown
# 四半期売上報告

## スライド1: 売上概要
今四半期の売上は前年同期比15%増となりました。

## スライド2: 売上推移グラフ
売上推移グラフ: 1月から3月にかけて段階的に売上が増加。
1月: 100万円、2月: 120万円、3月: 140万円

## スライド3: 課題と対策
### 課題
- 新規顧客獲得率の低下
- 既存顧客の満足度向上

### 対策
- マーケティング強化
- カスタマーサポート改善
```

### ユースケース3: Excelレポートの変換
```bash
# Excel分析レポートを変換
doc-to-md convert analysis-report.xlsx

# 期待結果:
# - データ表はMarkdown表形式
# - グラフは傾向説明に変換
# - 計算式は結果値で表示
```

**変換例**:
```markdown
# 売上分析レポート

## 月別売上データ

| 月 | 売上金額 | 前年同月比 |
|---|---|---|
| 1月 | 1,000,000円 | +5% |
| 2月 | 1,200,000円 | +8% |
| 3月 | 1,400,000円 | +15% |

## 売上傾向グラフ分析
売上傾向: 四半期を通じて右肩上がりの成長を示している。
特に3月は前年同月比15%増と好調な結果となった。
```

## エラー対処

### よくあるエラーと対処法

#### ファイルサイズ超過
```bash
doc-to-md convert large-file.docx
# エラー: ファイルサイズが制限を超過 (1.2MB > 500KB)

# 対処法: ファイルサイズ制限を変更
doc-to-md config --set limits.max_file_size=2097152  # 2MB
```

#### 処理時間超過
```bash
doc-to-md convert complex-document.pptx
# エラー: 処理時間が制限を超過 (タイムアウト: 30秒)

# 対処法: 処理時間制限を延長
doc-to-md config --set limits.max_processing_time=120  # 2分
```

#### パスワード保護ファイル
```bash
doc-to-md convert protected.docx
# エラー: ファイルがパスワードで保護されています

# 対処法: パスワードを解除してから変換実行
```

### ログの確認
```bash
# ログファイル出力設定
doc-to-md config --set logging.output_destination=debug.log
doc-to-md config --set logging.level=DEBUG

# 詳細ログを確認
doc-to-md convert problematic-file.docx
cat debug.log
```

## パフォーマンス最適化

### 大量ファイル処理
```bash
# バッチ処理の推奨方法
find ./documents -name "*.docx" | head -20 | xargs doc-to-md convert --output-dir ./converted

# メモリ使用量を監視しながら実行
doc-to-md config --set limits.memory_limit=209715200  # 200MB制限
```

### 処理時間短縮
```bash
# 詳細な図表説明を簡略化（処理高速化）
doc-to-md config --set conversion.chart_description_detail=low

# 不要なメタデータ出力を無効化
doc-to-md config --set output.include_metadata=false
```

## 統合テスト実行例

### フルワークフローテスト
```bash
# 1. 設定初期化
doc-to-md config --init

# 2. 設定カスタマイズ
doc-to-md config --set logging.output_destination=test.log
doc-to-md config --set limits.max_processing_time=60

# 3. サンプルファイル変換
doc-to-md convert sample.docx sample.xlsx sample.pptx sample.pdf

# 4. 結果確認
ls -la *.md
cat test.log

# 5. 期待結果:
# - 4つの.mdファイルが作成される
# - test.logに処理ログが記録される  
# - 全ファイル正常変換（終了コード0）
```

このクイックスタートガイドにより、ユーザーは基本的な使用方法から実用的なユースケースまで段階的に学習できます。