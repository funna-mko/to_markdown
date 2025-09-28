# 技術調査: ドキュメント→Markdown変換ツール

## 調査結果サマリー

### Python 3.11 選択理由
- **決定**: Python 3.11を採用
- **根拠**: 文書処理ライブラリの豊富さ、クロスプラットフォーム対応、CLIツール開発の容易さ
- **検討した代替案**: Node.js（ライブラリ制限）、Java（配布複雑さ）、Go（文書処理ライブラリ不足）

### 文書処理ライブラリ
- **決定**: 各形式専用ライブラリの組み合わせ
- **根拠**: 
  - python-docx: Word文書の構造化アクセス、テーブル・画像メタデータ取得可能
  - openpyxl: Excel データ・チャート情報の詳細取得、数式サポート
  - python-pptx: PowerPoint スライド構造・図形情報の取得
  - PyPDF2/pdfplumber: PDF テキスト・構造の抽出、フォーム解析
- **検討した代替案**: 統合ライブラリ（機能制限）、OCR（精度・性能問題）

### CLIフレームワーク
- **決定**: Click ライブラリ
- **根拠**: 
  - 憲法要件のJSON/人間可読形式出力サポート
  - ワイルドカード・リスト指定の実装容易性
  - プログレス表示、カラー出力対応
- **検討した代替案**: argparse（機能不足）、typer（新しすぎる）

### 設定管理
- **決定**: YAML設定ファイル + デフォルト値
- **根拠**: 
  - 人間可読、階層構造サポート
  - ログ出力先、処理時間閾値の設定
  - 環境変数オーバーライド対応
- **検討した代替案**: JSON（コメント不可）、TOML（普及度）、INI（機能制限）

### 図表出力フォーマット
- **決定**: Mermaid記法による図表テキスト化
- **根拠**: 
  - 図形オブジェクト（フローチャート、組織図等）の意味保持
  - GitHubやVS Code等での標準サポート
  - PlantUMLより軽量、記法が直感的
  - レンダリング環境に依存しない可搬性
- **検討した代替案**: PlantUML（記法複雑）、ASCII図（表現力制限）、SVG埋め込み（サイズ増大）

### ログ機能
- **決定**: Python標準logging + 構造化ログ
- **根拠**: 
  - 標準出力/ファイル出力の切り替え
  - ログレベル制御、フォーマット設定
  - JSON形式でのエラー詳細記録
- **検討した代替案**: サードパーティログライブラリ（依存性増加）

### エラーハンドリング戦略
- **決定**: 段階的エラーハンドリング
- **根拠**: 
  - ファイルレベル: サイズ、形式、破損チェック
  - 処理レベル: タイムアウト、メモリ制限
  - 内容レベル: パスワード保護、権限エラー
  - 各段階で継続可能性を判定
- **検討した代替案**: 単純なtry-catch（情報不足）

### パフォーマンス最適化
- **決定**: ストリーミング処理 + 遅延評価
- **根拠**: 
  - 大きなファイルのメモリ効率
  - 中間ファイル生成回避
  - 処理時間監視とタイムアウト制御
- **検討した代替案**: 全ファイル読み込み（メモリ問題）、並列処理（複雑性増加）

### 図表・視覚要素処理
- **決定**: メタデータベース記述生成 + 専用ライブラリ組み合わせ
- **根拠**: 
  - **チャート処理**: openpyxl.chart + python-pptx.chart でデータ範囲、タイプ、軸情報から意味抽出
  - **図形・ダイアグラム**: python-pptx.shapes で位置関係、接続情報から構造記述
  - **画像処理**: Pillow (PIL) + pytesseract でOCR補完、代替テキスト、キャプション活用
  - **フォーム処理**: PyPDF2.PdfFileReader でフィールド名、タイプ、制約から構造化
  - **表構造**: python-docx.table + openpyxl.worksheet で複雑な表構造の解析
- **検討した代替案**: 
  - OCR単体（精度問題、日本語対応限界）
  - AI画像解析API（Azure Computer Vision、Google Vision API - コスト・依存性・オフライン処理不可）
  - 統合画像処理ライブラリ（機能制限、特定形式偏重）

#### メタデータベース解析の具体的手法

**定義**: 文書ファイルの内部構造化データ（XML、オブジェクトモデル）から直接情報を抽出する手法

**1. Excel での画像・図形解析実装例**:
```python
from openpyxl import load_workbook
from openpyxl.drawing.image import Image
from openpyxl.drawing.shapes import Shape, ConnectorShape
from openpyxl.workbook.defined_name import DefinedName

def analyze_excel_visual_elements(filepath):
    wb = load_workbook(filepath, data_only=False)
    ws = wb.active
    
    visual_elements = []
    
    # 1. 埋め込み画像の抽出
    for image in ws._images:
        image_info = {
            'type': 'image',
            'anchor': image.anchor,  # セル位置 (例: 'B2:D8')
            'width': image.width,
            'height': image.height,
            'name': getattr(image, 'name', ''),
            'description': getattr(image, 'description', ''),
            'alt_text': getattr(image, 'alt_text', ''),
            'position': {
                'col_start': image.anchor._from.col,
                'row_start': image.anchor._from.row,
                'col_end': image.anchor.to.col, 
                'row_end': image.anchor.to.row
            }
        }
        visual_elements.append(image_info)
    
    # 2. 図形オブジェクト（吹き出し線含む）の抽出
    for drawing in ws._drawings:
        for shape in drawing:
            if hasattr(shape, 'shapeType'):
                shape_info = {
                    'type': 'shape',
                    'shape_type': shape.shapeType,
                    'text': getattr(shape, 'text', ''),
                    'style': getattr(shape, 'style', {}),
                    'transform': getattr(shape, 'transform', {}),
                    'position': {
                        'x': getattr(shape.transform, 'x', 0),
                        'y': getattr(shape.transform, 'y', 0),
                        'width': getattr(shape.transform, 'width', 0),
                        'height': getattr(shape.transform, 'height', 0)
                    }
                }
                
                # 吹き出し線・コネクタの特定
                if 'connector' in str(shape.shapeType).lower() or \
                   'callout' in str(shape.shapeType).lower():
                    shape_info['is_callout'] = True
                    shape_info['connection_points'] = extract_connection_points(shape)
                
                visual_elements.append(shape_info)
    
    return visual_elements

def extract_connection_points(shape):
    """吹き出し線の接続点を特定"""
    connections = []
    if hasattr(shape, 'connectionSites'):
        for site in shape.connectionSites:
            connections.append({
                'x': site.x,
                'y': site.y, 
                'direction': site.dir  # 接続方向
            })
    return connections
```

**2. 空間的関係性解析**:
```python
def analyze_spatial_relationships(visual_elements):
    """画像と吹き出しオブジェクトの空間的関係を解析"""
    relationships = []
    
    images = [e for e in visual_elements if e['type'] == 'image']
    callouts = [e for e in visual_elements if e.get('is_callout', False)]
    
    for image in images:
        for callout in callouts:
            # 距離計算
            distance = calculate_distance(
                image['position'], 
                callout['position']
            )
            
            # 重複領域チェック
            overlap = calculate_overlap(
                image['position'],
                callout['position'] 
            )
            
            # 方向性判定
            direction = calculate_direction(
                image['position'],
                callout['position']
            )
            
            if distance < PROXIMITY_THRESHOLD or overlap > 0:
                relationships.append({
                    'image': image,
                    'callout': callout,
                    'distance': distance,
                    'overlap_ratio': overlap,
                    'direction': direction,
                    'confidence': calculate_confidence(distance, overlap)
                })
    
    return relationships

def calculate_distance(pos1, pos2):
    """中心点間の距離を計算"""
    center1_x = pos1['x'] + pos1['width'] / 2
    center1_y = pos1['y'] + pos1['height'] / 2
    center2_x = pos2['x'] + pos2['width'] / 2  
    center2_y = pos2['y'] + pos2['height'] / 2
    
    return ((center2_x - center1_x)**2 + (center2_y - center1_y)**2)**0.5
```

**3. 文意抽出アルゴリズム**:
```python
def extract_semantic_meaning(relationships, worksheet_data):
    """空間関係から文意を抽出"""
    semantic_descriptions = []
    
    for rel in relationships:
        image = rel['image']
        callout = rel['callout']
        
        # 吹き出し内テキスト取得
        callout_text = callout.get('text', '')
        
        # 画像の説明情報統合
        image_context = {
            'alt_text': image.get('alt_text', ''),
            'description': image.get('description', ''),
            'filename': image.get('name', ''),
            'location_cell': f"セル{image['anchor']}"
        }
        
        # 周辺セルのテキスト取得
        surrounding_text = get_surrounding_cell_text(
            worksheet_data, 
            image['position']
        )
        
        # 文脈統合
        description = generate_contextual_description(
            image_context,
            callout_text, 
            surrounding_text,
            rel['direction']
        )
        
        semantic_descriptions.append(description)
    
    return semantic_descriptions

def generate_contextual_description(image_ctx, callout_text, surrounding_text, direction):
    """文脈を統合した説明文を生成"""
    description_parts = []
    
    # 基本構造
    if image_ctx['alt_text']:
        description_parts.append(f"画像: {image_ctx['alt_text']}")
    elif image_ctx['filename']:
        description_parts.append(f"画像: {image_ctx['filename']}")
    else:
        description_parts.append("画像")
    
    # 位置関係記述
    direction_map = {
        'right': '右側に',
        'left': '左側に', 
        'above': '上部に',
        'below': '下部に',
        'overlay': '上に重ねて'
    }
    
    if callout_text:
        direction_desc = direction_map.get(direction, '近接して')
        description_parts.append(f"{direction_desc}「{callout_text}」という説明がある")
    
    # 周辺文脈追加
    if surrounding_text:
        description_parts.append(f"周辺には「{surrounding_text}」という関連情報がある")
    
    return '。'.join(description_parts) + '。'
```

#### 複雑文書での検証例

**想定文書**: Excelシート内に製品画像が貼り付けられ、その特定部位に吹き出し線で機能説明が記載された技術仕様書

**検証シナリオ**:
```
画像: smartphone_model_x.jpg (セル B3:E8)
吹き出し1: "防水機能 IPX7対応" (画像上部に配置)
吹き出し2: "指紋認証センサー" (画像右側に配置) 
吹き出し3: "USB-C充電ポート" (画像下部に配置)
周辺セル: A2="スマートフォン Model X 仕様", F3="カメラ性能: 48MP"
```

**メタデータ解析による抽出結果**:
```markdown
## スマートフォン Model X 仕様

### 製品画像と機能説明
スマートフォン Model X の画像。上部に「防水機能 IPX7対応」という説明がある。
右側に「指紋認証センサー」という説明がある。下部に「USB-C充電ポート」という説明がある。
周辺には「カメラ性能: 48MP」という関連情報がある。

### 主要機能
- 防水機能: IPX7対応
- 認証: 指紋認証センサー搭載
- 充電: USB-C充電ポート
- カメラ: 48MP高性能カメラ
```

#### 技術的制約と対応策

**制約1: 画像内容の自動認識**
- **現状**: 画像ファイル名、alt_text、説明フィールドに依存
- **対応**: OCR補完（pytesseract）で画像内テキスト抽出
- **限界**: 複雑な図形、手書き文字は困難

**制約2: 吹き出し線の接続先特定**
- **現状**: 座標ベース近接判定
- **対応**: 重複領域計算、方向性解析による確度向上
- **限界**: 複雑に重なった要素は誤認の可能性

**制約3: 文脈理解の深度**
- **現状**: 空間的関係性による機械的統合
- **対応**: 周辺セルテキスト、文書全体構造の参照
- **限界**: 業務固有の専門知識は人間による確認必要

#### 実現可能性評価

**✅ 実現可能**:
- 画像と吹き出しオブジェクトの位置関係特定
- 吹き出し内テキストの抽出・関連付け
- 周辺セル情報を含む文脈統合
- 構造化されたMarkdown出力

**⚠️ 制限付き実現**:
- 画像内容の詳細な自動認識（補助的にOCR活用）
- 複雑に重なったオブジェクトの正確な関係性判定
- 業務ドメイン固有の意味解釈

**結論**: メタデータベース解析により、提示された文書タイプ（Excel + 画像 + 吹き出し線）からの基本的な文意抽出は**実現可能**です。ただし、画像の詳細内容理解については補助技術（OCR、alt_text等）との組み合わせが必要です。

**Word文書の図表処理**:
```python
# python-docx による図形・画像抽出
from docx import Document
from docx.shared import Inches
from docx.enum.shape import WD_INLINE_SHAPE

# 図形情報取得: 位置、サイズ、タイプ
# 表構造解析: セル結合、階層、スタイル
# 画像メタデータ: alt_text、caption、embedded_object_info
```

**Excel チャート処理**:
```python
# openpyxl によるチャート解析
from openpyxl import load_workbook
from openpyxl.chart import BarChart, LineChart, PieChart

# データ範囲特定: chart.series[0].values.ranges
# チャートタイプ判定: isinstance(chart, BarChart/LineChart/PieChart)
# 軸情報抽出: chart.x_axis.title, chart.y_axis.title
# 系列データ: chart.series[].title, chart.series[].values
```

**PowerPoint 図表処理**:
```python
# python-pptx による図形・接続解析  
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

# 図形関係性: shape.left, shape.top, shape.width, shape.height
# 接続線検出: MSO_SHAPE_TYPE.CONNECTOR
# SmartArt解析: shape.element.xml (構造化要素)
# テキストボックス: shape.text_frame.text
```

**PDF フォーム・画像処理**:
```python
# PyPDF2 + pdfplumber でフォーム解析
import PyPDF2
import pdfplumber
from PIL import Image
import pytesseract

# フォームフィールド: pdf.getFormTextFields()
# ページレイアウト: pdfplumber.open().pages[0].extract_tables()
# 画像抽出: page.images, Image.open() + pytesseract.image_to_string()
```

#### 処理アルゴリズム

**1. 図表要素識別**:
```
1. ファイル形式別パーサーで要素列挙
2. 要素タイプ分類（TEXT, TABLE, IMAGE, CHART, FORM, DIAGRAM）
3. 位置情報・サイズ情報取得
4. 関連要素（キャプション、説明文）の特定
```

**2. 意味解析・記述生成**:
```
チャート → データ傾向分析:
  - 系列データの増減傾向
  - 最大値・最小値・特異点
  - 比較対象の相対関係
  
ダイアグラム → 構造記述:
  - 要素間の接続関係
  - 階層構造（親子関係）
  - フロー方向（開始→終了）
  
フォーム → 項目列挙:
  - フィールド名と入力タイプ
  - 選択肢・制約条件
  - 必須/任意の区別
```

**3. Markdown変換ルール**:
```markdown
# チャート例
## 売上推移グラフ
売上推移: 2023年1月から12月にかけて右肩上がりの成長を示している。
- 最高値: 12月 (150万円)
- 最低値: 2月 (80万円)  
- 成長率: 前年同期比+25%

# ダイアグラム例
## システム構成図
システム構成は以下の要素で構成される：
1. ユーザー → Webブラウザ → ロードバランサー
2. ロードバランサー → Webサーバー (複数台)
3. Webサーバー → データベースサーバー
4. データベースサーバー → バックアップストレージ

# フォーム例  
## 申請フォーム
以下の情報を入力してください：
- 氏名 (必須): テキスト入力
- 連絡先 (必須): メール形式
- 部署: 選択肢 (営業/開発/総務)
- 申請理由 (任意): 長文テキスト
```

### テスト戦略
- **決定**: 多層テスト + サンプルファイル
- **根拠**: 
  - 単体テスト: 各変換関数の入出力検証
  - 統合テスト: ファイル形式別E2Eテスト
  - 契約テスト: CLI インターフェース検証
  - パフォーマンステスト: サイズ・時間制限検証
- **検討した代替案**: 手動テストのみ（回帰リスク）

### 配布戦略
- **決定**: PyPI パッケージ + スタンドアロン実行ファイル
- **根拠**: 
  - pip インストール（開発者向け）
  - PyInstaller バイナリ（エンドユーザー向け）
  - Docker イメージ（サーバー環境向け）
- **検討した代替案**: ソースコードのみ（インストール困難）

## 技術リスク評価

### 高リスク
- **複雑な図表の意味抽出**: 自動解析限界、手動ルール作成必要
- **PDF構造解析**: レイアウト多様性、精度問題

### 中リスク  
- **メモリ使用量**: 大きなファイル処理時の制限
- **処理時間予測**: ファイル複雑性による変動

### 低リスク
- **ライブラリ互換性**: 成熟したライブラリ使用
- **クロスプラットフォーム**: Python標準機能活用

## 開発環境推奨事項

### 必須ツール
- Python 3.11+
- pip, venv
- pytest
- black, flake8（コード品質）

### 推奨ツール  
- VS Code + Python拡張
- pre-commit hooks
- coverage.py（テストカバレッジ）

### サンプルファイル準備
- 各形式の典型的文書（10-50KB）
- エッジケース文書（複雑な図表、フォーム）
- エラーケース文書（破損、パスワード保護）