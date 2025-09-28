# データモデル: ドキュメント→Markdown変換ツール

## エンティティ定義

### SourceDocument（ソース文書）
**説明**: 変換対象となる入力文書
**属性**:
- file_path: str（ファイルパス）
- file_size: int（バイト単位）
- file_type: enum（DOCX, DOC, XLSX, XLS, PPTX, PPT, PDF）
- created_at: datetime（作成日時）
- last_modified: datetime（最終更新日時）
- is_password_protected: bool（パスワード保護フラグ）
- encoding: str（文字エンコーディング）

**検証ルール**:
- file_size <= 500KB
- サポートされたファイル拡張子
- ファイル存在確認
- 読み取り権限確認

### ContentElement（コンテンツ要素）
**説明**: 文書内の個別コンテンツ要素
**属性**:
- element_id: str（要素識別子）
- element_type: enum（TEXT, TABLE, IMAGE, CHART, FORM, DIAGRAM, FLOWCHART）
- content_text: str（テキスト内容）
- metadata: dict（メタデータ）
- position_info: dict（位置情報）
- relationships: list[str]（関連要素ID）

**タイプ別メタデータ**:
- TEXT: font_style, formatting, hierarchy_level
- TABLE: rows, columns, headers, cell_types
- IMAGE: alt_text, caption, dimensions, format
- CHART: chart_type, data_range, axes_info, series
- FORM: field_type, validation_rules, options
- DIAGRAM: shape_types, connections, layout_type
- FLOWCHART: start_end_points, decision_nodes, process_flow

### ConversionRule（変換ルール）
**説明**: コンテンツタイプ別の変換ロジック
**属性**:
- rule_id: str（ルール識別子）
- source_type: enum（コンテンツタイプ）
- target_format: str（出力Markdown形式）
- conversion_logic: callable（変換関数）
- priority: int（優先度）
- enabled: bool（有効フラグ）

**変換ルール例**:
- TABLE → Markdown table syntax
- CHART → "グラフタイトル: データ傾向の説明"
- FORM → "フォーム名: フィールド列挙"
- DIAGRAM → "図表説明: 構造と関係性"

### MarkdownOutput（Markdown出力）
**説明**: 変換後のMarkdown文書
**属性**:
- output_path: str（出力ファイルパス）
- content: str（Markdown内容）
- metadata: dict（文書メタデータ）
- source_reference: str（元文書パス）
- conversion_timestamp: datetime（変換日時）
- conversion_stats: dict（変換統計）

**変換統計**:
- total_elements: int（要素総数）
- converted_elements: int（変換済み要素数）
- skipped_elements: int（スキップ要素数）
- processing_time: float（処理時間秒）

### ProcessingLog（処理ログ）
**説明**: 変換処理の記録
**属性**:
- log_id: str（ログ識別子）
- timestamp: datetime（記録日時）
- log_level: enum（DEBUG, INFO, WARNING, ERROR）
- message: str（ログメッセージ）
- source_file: str（対象ファイル）
- error_code: str（エラーコード、該当時）
- details: dict（詳細情報）

**ログレベル定義**:
- DEBUG: 詳細な処理情報
- INFO: 処理開始・完了・進捗
- WARNING: 非致命的問題（スキップ要素等）
- ERROR: 処理失敗・タイムアウト

### ConfigSettings（設定情報）
**説明**: システム動作設定
**属性**:
- config_file_path: str（設定ファイルパス）
- log_output_destination: str（ログ出力先）
- max_processing_time: int（最大処理時間秒）
- max_file_size: int（最大ファイルサイズバイト）
- output_format_options: dict（出力形式オプション）
- enabled_file_types: list[str]（有効ファイル形式）

**デフォルト値**:
- max_processing_time: 30秒
- max_file_size: 512000バイト（500KB）
- log_output_destination: "stdout"
- enabled_file_types: ["docx", "doc", "xlsx", "xls", "pptx", "ppt", "pdf"]

### BatchJob（バッチジョブ）
**説明**: 複数ファイル処理ジョブ
**属性**:
- job_id: str（ジョブ識別子）
- input_pattern: str（入力パターン）
- file_list: list[str]（処理対象ファイル）
- output_directory: str（出力ディレクトリ）
- started_at: datetime（開始日時）
- completed_at: datetime（完了日時）
- status: enum（PENDING, RUNNING, COMPLETED, FAILED）
- progress: dict（進捗情報）

**進捗情報**:
- total_files: int（総ファイル数）
- processed_files: int（処理済みファイル数）
- failed_files: int（失敗ファイル数）
- skipped_files: int（スキップファイル数）

## エンティティ関係

### 1:N 関係
- SourceDocument → ContentElement（1つの文書に複数の要素）
- SourceDocument → ProcessingLog（1つの文書に複数のログ）
- BatchJob → SourceDocument（1つのジョブで複数の文書）

### N:M 関係  
- ContentElement ↔ ConversionRule（要素は複数ルール適用可能）

### 1:1 関係
- SourceDocument → MarkdownOutput（1文書に1出力）

## 状態遷移

### SourceDocument状態
1. DISCOVERED（発見） → ファイル検出
2. VALIDATED（検証済み） → サイズ・形式チェック完了  
3. PROCESSING（処理中） → 変換実行中
4. COMPLETED（完了） → 正常変換完了
5. FAILED（失敗） → エラーで変換失敗
6. TIMEOUT（タイムアウト） → 処理時間超過
7. SKIPPED（スキップ） → 条件不適合でスキップ

### BatchJob状態
1. PENDING（待機） → ジョブ作成済み
2. RUNNING（実行中） → ファイル処理中
3. COMPLETED（完了） → 全ファイル処理完了
4. FAILED（失敗） → 致命的エラーで中断

## データ永続化

### ファイルベース
- 設定: YAML形式（config.yaml）
- ログ: テキストファイル またはJSON行区切り
- 出力: Markdownファイル（.md）

### メモリ内
- 処理中の文書データ
- 変換ルールキャッシュ
- バッチジョブ進捗状況