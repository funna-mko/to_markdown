
# 実装計画: ドキュメント→Markdown変換ツール

**ブランチ**: `001-word-excel-ppt` | **日付**: 2025-09-23 | **仕様書**: [spec.md](./spec.md)
**入力**: 機能仕様書 `/specs/001-word-excel-ppt/spec.md`

## 実行フロー (/plan コマンド範囲)
```
1. 入力パスから機能仕様を読み込み
   → ✓ 機能仕様が見つかりました
2. 技術コンテキストを記入（NEEDS CLARIFICATION をスキャン）
   → ✓ プロジェクトタイプ検出: single（独立型CLIツール）
   → ✓ 構造決定: Option 1 (デフォルト)
3. 憲法文書の内容に基づいて憲法チェックセクションを記入
   → ✓ 完了
4. 憲法チェックセクションを評価
   → ✓ 違反なし
   → ✓ プログレス追跡更新: 初期憲法チェック
5. フェーズ 0 → research.md を実行
   → ✓ 実行中
6. フェーズ 1 → contracts, data-model.md, quickstart.md, エージェント専用ファイル
   → ✓ 実行中  
7. 憲法チェックセクションを再評価
   → ✓ 実行中
8. フェーズ 2 計画 → タスク生成アプローチを記述（tasks.md は作成しない）
   → ✓ 実行中
9. 停止 - /tasks コマンドの準備完了
```

**重要**: /plan コマンドはステップ8で停止します。フェーズ 2-4 は他のコマンドで実行されます：
- フェーズ 2: /tasks コマンドが tasks.md を作成
- フェーズ 3-4: 実装実行（手動またはツール経由）

## サマリー
Office文書（Word、Excel、PowerPoint）およびPDFファイルを意味保持したMarkdown形式に変換するCLIツール。
図表、フォーム、視覚的要素を平文記述に変換し、バッチ処理、エラーハンドリング、処理時間制限機能を提供。

**主要価値**:
- 適応的OCR戦略でパフォーマンスと品質を両立
- 図形オブジェクトのMermaid記法変換で視覚情報保持
- 4軸品質スコアリングで客観的品質管理

**主要価値**:
- 適応的OCR戦略でパフォーマンスと品質を両立
- 図形オブジェクトのMermaid記法変換で視覚情報保持
- 4軸品質スコアリングで客観的品質管理

**技術コンテキスト**
**言語/バージョン**: Python 3.11  
**パッケージ管理**: pip + venv（標準）、Poetry対応（オプション）、requirements.txt + setup.py  
**主要依存関係**: python-docx, openpyxl, python-pptx, PyPDF2, click, pathlib, **pytesseract (OCR), Pillow (画像処理)**  
**出力フォーマット**: Markdown + **Mermaid記法（フローチャート・図表）**  
**ストレージ**: ファイルベース（入力文書、出力Markdown、設定ファイル、ログ、**OCRキャッシュ**）  
**テスト**: pytest, unittest.mock  
**対象プラットフォーム**: クロスプラットフォーム（Windows、macOS、Linux）
**プロジェクトタイプ**: single（独立型プロジェクト）  
**パフォーマンス目標**: 500KB以下のファイルを30秒以内で処理（**適応的OCR含む**）、1000ファイル/時間のバッチ処理  
**制約**: 最大ファイルサイズ500KB、処理時間30秒制限（**OCR使用時は画像単位で10秒制限**）、メモリ使用量100MB以下  
**規模/スコープ**: 4つのファイル形式サポート、**22の機能要件**、適応的画像処理、**Mermaid図表変換**、**4軸品質スコアリング**、設定可能なオプション

## Constitution Check
*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Library-First Architecture**: ✅ Feature designed as standalone library with clear boundaries
**CLI Interface Contract**: ✅ Library exposes CLI with text I/O (stdin/args → stdout, stderr)
**Test-First Development**: ✅ Test strategy defined before implementation planning
**Performance & Reliability**: ✅ Performance targets and error handling requirements specified
**Documentation & Simplicity**: ✅ Feature scope is minimal and well-documented

*Any violations must be documented in Complexity Tracking section with justification*

## プロジェクト構造

### Pythonパッケージ管理戦略

**依存関係管理ファイル構成**:
```
# 標準的な構成（pip + venv）
requirements/
├── base.txt              # 基本依存関係
├── dev.txt               # 開発用依存関係（テスト、リント等）
├── prod.txt              # 本番用依存関係
└── optional.txt          # オプション機能（OCR等）

setup.py                  # パッケージ配布設定
pyproject.toml            # モダンPython設定（Poetry対応）
requirements.txt          # 基本依存関係（下位互換）
```

**依存関係分類**:
```python
# requirements/base.txt - 必須依存関係
python-docx>=0.8.11
openpyxl>=3.1.0
python-pptx>=0.6.21
PyPDF2>=3.0.0
click>=8.0.0
PyYAML>=6.0
pathlib2>=2.3.0 ; python_version < "3.4"

# requirements/optional.txt - オプション機能
pytesseract>=0.3.10     # OCR機能用
Pillow>=9.0.0           # 画像処理用

# requirements/dev.txt - 開発環境用
pytest>=7.0.0
pytest-cov>=4.0.0
black>=22.0.0
flake8>=5.0.0
mypy>=1.0.0
pre-commit>=2.20.0
```

**パッケージ管理手法サポート**:

**重要**: 以下は**併用可能**な手法です。開発者・チームの好みや環境に応じて選択できます。

1. **pip + venv（従来手法・広く対応）**:
```bash
# 仮想環境作成（手動）
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# 依存関係インストール（requirements.txtベース）
pip install -r requirements/base.txt
pip install -r requirements/dev.txt    # 開発時
pip install -r requirements/optional.txt  # OCR機能使用時

# パッケージインストール（開発モード）
pip install -e .
```

2. **Poetry（モダン手法・統合管理）**:
```bash
# 仮想環境自動作成・依存関係自動解決
poetry install
poetry install --extras ocr  # OCR機能含む
poetry run pytest           # テスト実行
poetry run doc-to-md input.docx  # アプリ実行
```

**両手法対応のプロジェクト構造**:
```
# Poetry用設定
pyproject.toml           # Poetry統合設定ファイル

# pip用設定（下位互換・CI/CD対応）
requirements/
├── base.txt
├── dev.txt
└── optional.txt
setup.py                 # pip install -e . 対応
requirements.txt         # requirements/base.txt へのリンク
```

**選択指針**:
- **Poetry**: モダン開発、依存関係が複雑、新規プロジェクト
- **pip + venv**: 既存ワークフロー維持、企業制約、CI/CD互換性重視
- **併用**: 開発者間で手法が異なる場合

3. **PyInstaller配布**:
```bash
# スタンドアロン実行ファイル作成
pyinstaller --onefile --name doc-to-md src/cli/main.py
```

### ドキュメント（この機能）
```
specs/001-word-excel-ppt/
├── plan.md              # このファイル (/plan コマンド出力)
├── research.md          # フェーズ 0 出力 (/plan コマンド)
├── data-model.md        # フェーズ 1 出力 (/plan コマンド)
├── quickstart.md        # フェーズ 1 出力 (/plan コマンド)
├── contracts/           # フェーズ 1 出力 (/plan コマンド)
└── tasks.md             # フェーズ 2 出力 (/tasks コマンド - /plan では作成されない)
```

### ソースコード（リポジトリルート）
```
# オプション 1: 単一プロジェクト（デフォルト）
src/
├── models/              # データモデル（SourceDocument、ContentElement等）
├── services/            # 変換サービス（DocumentParser、MarkdownGenerator等）
├── cli/                 # CLIインターフェース（Click commands）
└── lib/                 # 共通ライブラリ（設定管理、ログ、ユーティリティ）

tests/
├── contract/            # 契約テスト（CLI入出力検証）
├── integration/         # 統合テスト（E2Eワークフロー）
└── unit/                # 単体テスト（個別関数・クラス）

config.yaml              # デフォルト設定ファイル
```

**構造決定**: オプション 1（デフォルト） - 単一プロジェクト構造
**根拠**: CLIツールのため、webやmobileアプリケーション構造は不要

## フェーズ 0: 概要と調査
**完了済み** - `research.md` にすべての技術決定と根拠を記録

## フェーズ 1: 設計と契約
**完了済み** - 以下のアーティファクトを生成：

1. **データモデル抽出**: `data-model.md`
   - エンティティ: SourceDocument、ContentElement、ConversionRule、MarkdownOutput、ProcessingLog、ConfigSettings、BatchJob、**QualityScore、FlowchartConversion、OCRProcessing** (計9エンティティ)
   - 検証ルール: ファイルサイズ、形式、権限チェック、**品質闾値管理**
   - 状態遷移: 文書処理フロー定義、**適応的OCRフロー、品質評価フロー**

2. **CLI契約生成**: `/contracts/`
   - `cli-convert.md`: ファイル変換コマンドのI/O仕様
   - `cli-config.md`: 設定管理コマンドの契約定義
   - 正常・エラー・エッジケースを網羅

3. **統合テストシナリオ**: `quickstart.md`
   - 基本使用方法からエラー対処まで
   - 実用的ユースケース（技術文書、会議資料、Excelレポート）
   - フルワークフローテスト手順

4. **エージェントファイル更新**: `CLAUDE.md`
   - Python 3.11 + 文書処理ライブラリの技術スタック追加
   - プロジェクト構造とコマンド情報更新

## テスト戦略・評価方針

### 多層テスト構造
```
tests/
├── contract/            # CLI契約テスト（I/O検証）
│   ├── test_cli_convert.py      # 変換コマンド契約
│   ├── test_cli_config.py       # 設定コマンド契約
│   └── test_error_scenarios.py  # エラーケース検証
├── integration/         # E2E統合テスト
│   ├── test_word_workflow.py    # Word文書変換フロー
│   ├── test_excel_workflow.py   # Excel文書変換フロー
│   ├── test_ppt_workflow.py     # PowerPoint変換フロー
│   ├── test_pdf_workflow.py     # PDF変換フロー
│   └── test_batch_processing.py # バッチ処理テスト
└── unit/                # 単体テスト
    ├── test_models.py           # データモデル検証
    ├── test_parsers.py          # 各形式パーサー
    ├── test_generators.py       # Markdown生成器
    └── test_utilities.py        # 共通ユーティリティ
```

### テスト実行戦略
**1. TDD実装サイクル**:
```
契約テスト作成 → 実装 → 単体テスト → 統合テスト → リファクタリング
```

**2. 品質ゲート**:
- **カバレッジ目標**: 90%以上（重要機能）、80%以上（全体）
- **パフォーマンス基準**: 500KB/30秒以内の処理時間
- **信頼性基準**: 1000回実行で失敗率1%未満

**3. テストデータ管理**:
```
tests/fixtures/
├── word/                # Word文書サンプル
│   ├── simple_text.docx        # 基本テキスト
│   ├── with_images.docx        # 画像含有
│   ├── complex_tables.docx     # 複雑表組み
│   └── flowchart_shapes.docx   # 図形フロー
├── excel/               # Excelサンプル
│   ├── basic_data.xlsx         # データのみ
│   ├── charts_graphs.xlsx      # グラフ・チャート
│   └── callout_annotations.xlsx # 吹き出し注釈
├── powerpoint/          # PowerPointサンプル
└── pdf/                 # PDFサンプル
```

### テストデータ調達戦略

**1. 自動生成データセット**:
```python
# tests/data_generation/generate_test_docs.py
def create_word_samples():
    """標準化されたWord文書サンプルを生成"""
    samples = [
        {
            'name': 'simple_text.docx',
            'content': ['見出し1', '段落テキスト', '箇条書き項目'],
            'features': ['basic_formatting', 'lists', 'headers']
        },
        {
            'name': 'with_tables.docx', 
            'content': ['表組み', '結合セル', '罫線スタイル'],
            'features': ['tables', 'merged_cells', 'borders']
        },
        # ... 他のパターン
    ]
    
    for sample in samples:
        doc = create_docx_from_template(sample)
        doc.save(f"tests/fixtures/word/{sample['name']}")

def create_excel_samples():
    """Excel文書サンプルを自動生成"""
    # チャート、画像、図形オブジェクトを含むサンプル
    
def create_powerpoint_samples():
    """PowerPoint文書サンプルを自動生成"""
    # フローチャート、画像、アニメーションを含むサンプル
```

**2. オープンソース・パブリックドメインデータ**:
- **政府公開文書**: 内閣府、総務省等の公開PDF/Word文書
- **学術論文サンプル**: arXiv、PubMed等の研究文書
- **企業公開資料**: 年次報告書、技術仕様書（著作権クリア済み）
- **Wikipedia添付ファイル**: CC-BY-SA等のオープンライセンス文書

**3. 合成テストケース**:
```
# 意図的な問題ケース生成
test_cases/
├── edge_cases/
│   ├── very_large_file.docx     # サイズ制限テスト
│   ├── password_protected.xlsx  # 権限エラーテスト
│   ├── corrupted_file.pptx      # 破損ファイルテスト
│   └── unsupported_version.pdf  # 古いバージョンテスト
├── performance/
│   ├── 1000_pages.docx          # 大容量文書
│   ├── 500_images.xlsx          # 大量画像
│   └── complex_animations.pptx  # 複雑オブジェクト
└── quality/
    ├── golden_standard/         # 正解データセット
    │   ├── input.docx
    │   └── expected_output.md   # 人手で作成した期待値
    └── edge_formatting/         # フォーマット境界ケース
```

**4. クラウドソーシング品質評価**:
```yaml
# quality_evaluation/crowdsourcing_config.yaml
evaluation_tasks:
  - task_type: "document_meaning_preservation"
    input: "converted_markdown"
    reference: "original_document" 
    questions:
      - "元文書の主要情報が保持されているか？(1-5点)"
      - "図表の意味が理解できるか？(1-5点)"
      - "全体の構造が維持されているか？(1-5点)"
  
  - task_type: "conversion_accuracy"
    sample_size: 100
    evaluators_per_sample: 3
    quality_threshold: 4.0  # 5点満点中4点以上
```

**5. データ品質管理**:
```python
# tests/data_validation/validate_test_data.py
def validate_test_suite():
    """テストデータの品質・完全性を検証"""
    
    # カバレッジ確認
    required_features = [
        'text_formatting', 'tables', 'images', 'charts',
        'flowcharts', 'forms', 'headers_footers', 'hyperlinks'
    ]
    
    # ファイルサイズ分布確認
    size_distribution = {
        'small': (0, 50*1024),      # ~50KB
        'medium': (50*1024, 200*1024),  # 50-200KB  
        'large': (200*1024, 500*1024)   # 200-500KB
    }
    
    # 形式バリエーション確認
    format_versions = {
        'docx': ['2007', '2010', '2013', '2016', '2019'],
        'xlsx': ['2007', '2010', '2013', '2016', '2019'],
        'pptx': ['2007', '2010', '2013', '2016', '2019'],
        'pdf': ['1.4', '1.5', '1.6', '1.7', '2.0']
    }
    
    return validation_report

def generate_missing_test_cases():
    """不足しているテストケースを特定・生成"""
    # ギャップ分析に基づく自動生成
```

**6. 継続的データ更新**:
```bash
# scripts/update_test_data.sh
#!/bin/bash

# 週次でテストデータを更新
echo "新しい公開文書をスキャン..."
python scripts/scan_public_documents.py

echo "不足ケースを特定..."
python tests/data_validation/gap_analysis.py

echo "新しいテストケースを生成..."
python tests/data_generation/generate_missing_cases.py

echo "品質バリデーション実行..."
python tests/data_validation/validate_test_data.py
```

### データ調達の優先順位

**Phase 1: 基本機能テスト（開発初期）**
- 自動生成による標準的なサンプル
- 各ファイル形式の基本機能網羅
- エラーケース・境界値テスト

**Phase 2: 品質評価（アルファ版）**
- オープンデータからの実際文書
- 人手による期待値作成（golden standard）
- 複雑度・サイズのバリエーション

**Phase 3: 実用性検証（ベータ版）**
- クラウドソーシング品質評価
- 実ユーザーからのフィードバック
- 業務文書パターンの追加

**データ調達コスト見積もり**:
- 自動生成: 開発工数のみ（無料）
- オープンデータ: 収集・整理工数（低コスト）
- 人手評価: 1文書あたり500-1000円
- クラウドソーシング: 1評価あたり50-100円

### パフォーマンス評価指標
**処理速度測定**:
- ファイルサイズ別処理時間（10KB, 100KB, 500KB）
- 画像数による処理時間変動
- OCR使用率と平均処理時間の関係

**リソース使用量**:
- メモリ使用量ピーク値
- CPU使用率プロファイル
- 一時ファイル作成量

### 変換品質スコアリングシステム

**総合品質スコア = 加重平均(構造保持 × 0.3 + 内容正確性 × 0.4 + 視覚要素 × 0.2 + 可読性 × 0.1)**

#### 1. 構造保持スコア (Structure Preservation Score)

**自動評価指標**:
```python
def calculate_structure_score(original_doc, converted_md):
    """文書構造の保持度を定量評価"""
    
    # 見出し階層の一致度
    original_headers = extract_headers(original_doc)
    converted_headers = extract_md_headers(converted_md)
    header_score = calculate_hierarchy_similarity(original_headers, converted_headers)
    
    # リスト構造の保持度  
    original_lists = extract_lists(original_doc)
    converted_lists = extract_md_lists(converted_md)
    list_score = calculate_list_preservation(original_lists, converted_lists)
    
    # 表構造の保持度
    original_tables = extract_tables(original_doc) 
    converted_tables = extract_md_tables(converted_md)
    table_score = calculate_table_preservation(original_tables, converted_tables)
    
    # セクション分割の一致度
    section_score = calculate_section_similarity(original_doc, converted_md)
    
    return {
        'header_preservation': header_score,      # 0-100点
        'list_preservation': list_score,          # 0-100点  
        'table_preservation': table_score,        # 0-100点
        'section_preservation': section_score,    # 0-100点
        'overall_structure': (header_score + list_score + table_score + section_score) / 4
    }
```

**評価基準**:
- **90-100点**: 完全な構造保持（階層・順序・関係性すべて維持）
- **70-89点**: 高品質（主要構造維持、軽微な順序変更）
- **50-69点**: 許容範囲（基本構造維持、一部情報欠落）
- **30-49点**: 要改善（構造破綻、情報整理不十分）
- **0-29点**: 不合格（構造認識失敗）

#### 2. 内容正確性スコア (Content Accuracy Score)

**テキスト類似度評価**:
```python
def calculate_content_accuracy(original_text, converted_text):
    """内容の正確性を多角的に評価"""
    
    # 1. BLEU スコア（n-gram一致度）
    bleu_score = calculate_bleu(original_text, converted_text)
    
    # 2. セマンティック類似度（文意保持）
    semantic_score = calculate_semantic_similarity(original_text, converted_text)
    
    # 3. 重要キーワード保持率
    important_terms = extract_important_terms(original_text)
    keyword_retention = calculate_keyword_retention(important_terms, converted_text)
    
    # 4. 数値・固有名詞の正確性
    numerical_accuracy = validate_numerical_data(original_text, converted_text)
    proper_noun_accuracy = validate_proper_nouns(original_text, converted_text)
    
    return {
        'bleu_score': bleu_score * 100,                    # 0-100点
        'semantic_similarity': semantic_score * 100,       # 0-100点
        'keyword_retention': keyword_retention * 100,      # 0-100点
        'numerical_accuracy': numerical_accuracy * 100,    # 0-100点
        'proper_noun_accuracy': proper_noun_accuracy * 100, # 0-100点
        'overall_accuracy': weighted_average([
            (bleu_score, 0.2),
            (semantic_score, 0.3), 
            (keyword_retention, 0.2),
            (numerical_accuracy, 0.15),
            (proper_noun_accuracy, 0.15)
        ]) * 100
    }
```

#### 3. 視覚要素スコア (Visual Elements Score)

**図表・画像処理評価**:
```python
def calculate_visual_elements_score(original_doc, converted_md):
    """視覚要素の処理品質を評価"""
    
    # 画像認識・説明生成の品質
    image_scores = []
    for img in extract_images(original_doc):
        original_context = get_image_context(img, original_doc)
        converted_desc = get_image_description(img, converted_md)
        
        # 文脈適合度評価
        context_match = evaluate_context_match(original_context, converted_desc)
        
        # 情報完全性評価  
        info_completeness = evaluate_info_completeness(img, converted_desc)
        
        image_scores.append({
            'context_match': context_match,
            'info_completeness': info_completeness,
            'overall': (context_match + info_completeness) / 2
        })
    
    # 図表変換品質（Mermaid等）
    chart_scores = []
    for chart in extract_charts(original_doc):
        converted_chart = find_converted_chart(chart, converted_md)
        
        if converted_chart:
            # 論理構造の保持度
            logic_preservation = evaluate_chart_logic(chart, converted_chart)
            
            # 可読性・理解容易性
            readability = evaluate_chart_readability(converted_chart)
            
            chart_scores.append({
                'logic_preservation': logic_preservation,
                'readability': readability,
                'overall': (logic_preservation + readability) / 2
            })
    
    return {
        'image_processing': average([s['overall'] for s in image_scores]) if image_scores else 100,
        'chart_conversion': average([s['overall'] for s in chart_scores]) if chart_scores else 100,
        'visual_info_retention': calculate_visual_info_retention(original_doc, converted_md),
        'overall_visual': weighted_average([
            (image_processing, 0.4),
            (chart_conversion, 0.4), 
            (visual_info_retention, 0.2)
        ])
    }
```

#### 4. 可読性スコア (Readability Score)

**Markdown品質評価**:
```python
def calculate_readability_score(converted_md):
    """生成されたMarkdownの可読性を評価"""
    
    # Markdown記法の正確性
    syntax_score = validate_markdown_syntax(converted_md)
    
    # 論理的なフロー・構成
    flow_score = evaluate_logical_flow(converted_md)
    
    # 適切な改行・空白の使用
    formatting_score = evaluate_formatting_quality(converted_md)
    
    # レンダリング品質（HTML変換テスト）
    rendering_score = test_markdown_rendering(converted_md)
    
    return {
        'syntax_correctness': syntax_score,      # 0-100点
        'logical_flow': flow_score,              # 0-100点
        'formatting_quality': formatting_score,  # 0-100点
        'rendering_quality': rendering_score,    # 0-100点
        'overall_readability': (syntax_score + flow_score + formatting_score + rendering_score) / 4
    }
```

#### 5. 人間評価との相関検証

**品質評価の校正**:
```python
def validate_scoring_system():
    """自動スコアと人間評価の相関を検証"""
    
    # 人間評価データセット
    human_evaluations = load_human_evaluations()
    
    for sample in human_evaluations:
        auto_score = calculate_total_quality_score(sample.original, sample.converted)
        human_score = sample.human_rating
        
        correlation = calculate_correlation(auto_score, human_score)
        
    # 目標: 相関係数 0.8以上
    return correlation_analysis
```

### スコアリング実装戦略

**Phase 1: 基本指標実装**
- 構造保持・内容正確性の自動評価
- 基本的な統計指標（BLEU、類似度）
- 単純な閾値ベース判定

**Phase 2: 高度な評価実装**  
- セマンティック類似度（BERT等）
- 視覚要素の詳細評価
- 人間評価との相関検証

**Phase 3: 適応的品質制御**
- ファイル特性別の重み調整
- ユーザー要求レベル別評価
- 継続学習による精度向上

### 品質保証閾値

**リリース基準**:
- **総合品質スコア**: 80点以上
- **構造保持**: 85点以上  
- **内容正確性**: 80点以上
- **視覚要素**: 75点以上（OCR使用時）
- **可読性**: 90点以上

**継続的改善目標**:
- 月次でのスコア向上: +2点
- 人間評価相関: 0.85以上維持
- エラー率: 5%以下（1000サンプル評価）

### 継続的評価プロセス
**自動化範囲**:
- 全テスト実行（CI/CD連携）
- パフォーマンス回帰検証
- サンプルファイル結果比較

**手動評価範囲**:
- 複雑図表の意味抽出品質
- 新しいファイル形式への対応
- エッジケース・例外処理の妥当性

## フェーズ 2: タスク計画アプローチ
*このセクションは /tasks コマンドが実行する内容を説明 - /plan では実行しない*

### 重要な技術的制約の明記

**画像内容解析の適応的アプローチ**:
- ✅ **高速処理**: メタデータ解析（必須・0.1秒/画像）
- ✅ **文脈判定**: 自動的な情報充足性評価
- ✅ **適応的OCR**: 必要時のみ実行（2-5秒/画像）
- ✅ **並列最適化**: バッチ処理時のOCR並列実行
- ✅ **キャッシュ機能**: 同一画像の結果再利用

**文意抽出の品質レベル**:
```
Level 3 (最高品質): メタデータ + OCR補完
- 画像内テキスト・図表の詳細読み取り
- 高い文脈理解・意味保持

Level 2 (高品質): メタデータ + 周辺テキスト
- alt_text、説明文からの情報統合
- 十分な文脈理解

Level 1 (基本品質): メタデータのみ
- ファイル名、基本属性からの推測
- 最低限の情報保持
```

**処理判定フロー**:
```
画像検出 → メタデータ抽出 → 文脈充足性判定
                                    ↓
                               充足度≥70% → Level 2処理
                                    ↓
                               充足度<70% → OCR実行 → Level 3処理
```

### 図形オブジェクトによるフロー図解析

**想定シナリオ**: Excel/PowerPoint内のテキストボックス + 矢印によるプロセスフロー図

**メタデータから抽出可能な情報**:
```python
def analyze_flowchart_elements(worksheet):
    """フローチャート要素の構造解析"""
    elements = []
    
    for drawing in worksheet._drawings:
        for shape in drawing:
            if shape.shapeType in ['textBox', 'rectangle', 'roundedRectangle']:
                # プロセスボックス
                element = {
                    'type': 'process_box',
                    'text': shape.text,
                    'position': get_shape_position(shape),
                    'size': get_shape_size(shape),
                    'style': shape.style
                }
                elements.append(element)
                
            elif shape.shapeType in ['arrow', 'connector', 'line']:
                # 矢印・接続線
                element = {
                    'type': 'connector',
                    'start_point': shape.connectionSites[0] if shape.connectionSites else None,
                    'end_point': shape.connectionSites[-1] if shape.connectionSites else None,
                    'text': getattr(shape, 'text', ''),  # 矢印上のラベル
                    'style': shape.style
                }
                elements.append(element)
    
    return elements

def reconstruct_flow_logic(elements):
    """空間配置から論理フローを再構築"""
    process_boxes = [e for e in elements if e['type'] == 'process_box']
    connectors = [e for e in elements if e['type'] == 'connector']
    
    # 1. ボックス間の接続関係を特定
    connections = []
    for connector in connectors:
        source_box = find_nearest_box(connector['start_point'], process_boxes)
        target_box = find_nearest_box(connector['end_point'], process_boxes)
        
        if source_box and target_box:
            connections.append({
                'from': source_box,
                'to': target_box,
                'label': connector.get('text', ''),
                'connector_type': connector['style']
            })
    
    # 2. フロー開始点を特定（入力矢印が無いボックス）
    targets = {conn['to']['text'] for conn in connections}
    sources = {conn['from']['text'] for conn in connections}
    start_nodes = sources - targets
    
    # 3. フロー順序を構築
    flow_sequence = build_flow_sequence(connections, start_nodes)
    
    return flow_sequence

def generate_markdown_flowchart(flow_sequence):
    """Markdown形式のフローチャート記述を生成"""
    markdown_parts = []
    
    markdown_parts.append("### プロセスフロー")
    markdown_parts.append("")
    
    # Mermaid記法での表現
    markdown_parts.append("```mermaid")
    markdown_parts.append("flowchart TD")
    
    node_id = 1
    node_mapping = {}
    
    # ノード定義
    for step in flow_sequence:
        node_key = f"A{node_id}"
        node_mapping[step['text']] = node_key
        markdown_parts.append(f"    {node_key}[{step['text']}]")
        node_id += 1
    
    # 接続関係
    for connection in flow_sequence.get('connections', []):
        source_id = node_mapping[connection['from']]
        target_id = node_mapping[connection['to']]
        label = connection.get('label', '')
        
        if label:
            markdown_parts.append(f"    {source_id} -->|{label}| {target_id}")
        else:
            markdown_parts.append(f"    {source_id} --> {target_id}")
    
    markdown_parts.append("```")
    markdown_parts.append("")
    
    # テキスト形式での説明
    markdown_parts.append("### フローステップ")
    for i, step in enumerate(flow_sequence['steps'], 1):
        markdown_parts.append(f"{i}. **{step['text']}**")
        if step.get('description'):
            markdown_parts.append(f"   - {step['description']}")
    
    return '\n'.join(markdown_parts)
```

**実現可能性評価**:

✅ **確実に抽出可能**:
- テキストボックス内のテキスト内容
- 各図形の位置・サイズ情報
- 矢印の開始点・終了点座標
- 図形のスタイル情報（色、線種等）

✅ **高精度で推定可能**:
- 図形間の接続関係（近接度・重複計算）
- フローの開始点・終了点
- 処理順序の論理構造
- 分岐・合流パターンの特定

⚠️ **条件付きで実現可能**:
- 複雑に重なった図形の関係性
- 暗黙的な接続（視覚的だが物理的接続なし）
- 色や形状による意味区分（スタイル情報活用）

**具体例での検証**:
```
想定フロー図:
[開始] → [データ入力] → [検証処理] → [承認] → [終了]
         ↓              ↓
    [エラー処理] ← [修正要求]
```

**抽出結果**:
```markdown
### プロセスフロー

```mermaid
flowchart TD
    A1[開始]
    A2[データ入力]
    A3[検証処理]
    A4[承認]
    A5[終了]
    A6[エラー処理]
    A7[修正要求]
    
    A1 --> A2
    A2 --> A3
    A3 --> A4
    A4 --> A5
    A3 -->|エラー時| A6
    A6 --> A7
    A7 --> A2
```

### フローステップ
1. **開始** - プロセス開始点
2. **データ入力** - 必要情報の入力
3. **検証処理** - データの妥当性確認
4. **承認** - 上位者による承認
5. **終了** - プロセス完了
```

**技術的制約**:
- 図形オブジェクトの論理的意味（開始/終了/判定等）は形状・色から推測
- 複雑な条件分岐の詳細ロジックは図形配置からの推測に限定
- 手書き風の図や非標準的な配置は精度低下の可能性

**品質保証戦略**:
1. **適応的処理パイプライン**: 
   ```
   Step 1: メタデータ解析（高速・必須）
   ↓
   Step 2: 文脈充足性判定（自動）
   ↓
   Step 3a: 充足 → メタデータベース処理で完了
   Step 3b: 不足 → OCR処理を追加実行
   ```

2. **文脈充足性判定アルゴリズム**:
   ```python
   def assess_context_sufficiency(image_metadata, surrounding_text):
       score = 0
       
       # メタデータ評価
       if image_metadata.get('alt_text'): score += 40
       if image_metadata.get('description'): score += 30
       if meaningful_filename(image_metadata.get('name', '')): score += 20
       
       # 周辺テキスト評価
       if has_explicit_reference(surrounding_text, image_metadata): score += 30
       if has_descriptive_context(surrounding_text): score += 20
       
       # 判定基準
       return {
           'sufficient': score >= 70,  # OCR不要
           'score': score,
           'recommendation': 'metadata_only' if score >= 70 else 'ocr_required'
       }
   ```

3. **パフォーマンス最適化**:
   - **高速パス**: メタデータのみ（平均0.1秒/画像）
   - **精密パス**: メタデータ + OCR（平均2-5秒/画像）
   - **バッチ最適化**: OCR対象を事前特定し並列処理
   - **キャッシュ機能**: 同一画像のOCR結果を保存

4. **品質制御オプション**:
   ```yaml
   # config.yaml
   image_processing:
     mode: "adaptive"  # "metadata_only", "adaptive", "always_ocr"
     ocr_threshold: 70  # 文脈充足性スコア閾値
     ocr_timeout: 10    # OCR処理タイムアウト（秒）
     enable_cache: true # OCR結果キャッシュ
   ```

**タスク生成戦略**:
- `.specify/templates/tasks-template.md` をベースとして読み込み
- フェーズ 1 設計文書からタスクを生成（契約、データモデル、クイックスタート）
- 上記制約を踏まえた現実的な実装タスクを計画
- 画像処理の段階的実装（基本メタデータ抽出 → 拡張機能）
- 各契約 → 契約テストタスク [P]
- 各エンティティ → モデル作成タスク [P]
- 各ユーザーストーリー → 統合テストタスク
- テストを成功させるための実装タスク

**順序戦略**:
- TDD順序: 実装前にテスト
- 依存関係順序: モデル → サービス → CLI
- 画像処理: 基本機能 → 高度な関連付け機能
- 並列実行のために [P] マーク（独立ファイル）

**予想出力**: tasks.md に 25-30 個の番号付き順序タスク（画像処理制約を考慮）

**重要**: このフェーズは /tasks コマンドで実行される、/plan ではない

## フェーズ 3+: 将来の実装
*これらのフェーズは /plan コマンドの範囲を超えている*

**フェーズ 3**: タスク実行 (/tasks コマンドが tasks.md を作成)
**フェーズ 4**: 実装 (憲法原則に従って tasks.md を実行)
**フェーズ 5**: 検証 (テスト実行、quickstart.md 実行、パフォーマンス検証)

## 複雑性追跡
*憲法チェックで違反があり正当化が必要な場合のみ記入*

違反はありません - すべての憲法要件が満たされています。

## 進捗追跡
*このチェックリストは実行フロー中に更新される*

**フェーズステータス**:
- [x] フェーズ 0: 調査完了 (/plan コマンド)
- [x] フェーズ 1: 設計完了 (/plan コマンド)
- [x] フェーズ 2: タスク計画完了 (/plan コマンド - アプローチ説明のみ)
- [ ] フェーズ 3: タスク生成 (/tasks コマンド)
- [ ] フェーズ 4: 実装完了
- [ ] フェーズ 5: 検証合格

**ゲートステータス**:
- [x] 初期憲法チェック: 合格
- [x] 設計後憲法チェック: 合格
- [x] すべての NEEDS CLARIFICATION 解決済み
- [x] 複雑性違反文書化済み

---
*憲法 v1.0.0 に基づく - `/memory/constitution.md` を参照*
