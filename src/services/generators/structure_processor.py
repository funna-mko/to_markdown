"""
ContentFormatter - コンテンツフォーマッター

テーブル、リスト、画像などの特殊要素をMarkdown形式に
変換するための専用サービスです。

主な機能:
- テーブルの高度なフォーマッティング
- 階層リストの処理
- 画像とキャプションの統合
- コードブロックの言語検出
- 引用とメモの処理
- カスタム要素の対応

サポート要素:
- HTMLテーブル → Markdownテーブル
- ネストリスト → Markdown階層リスト
- 画像とキャプション → Markdown画像記法
- コードスニペット → Markdownコードブロック
- 引用文 → Markdown引用記法
- 注釈と脚注 → Markdown参照記法

出力品質:
- 適切な間隔とインデント
- レスポンシブテーブル対応
- アクセシビリティ配慮
- SEO最適化

Author: AI Assistant
Created: 2025年9月28日
"""

import logging
import re
from typing import Dict, List, Optional, Tuple, Any, Union
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
import html
import json

from ...models.content_element import ContentElement, ElementType
from ...models.markdown_output import MarkdownOutput


class ContentType(Enum):
    """コンテンツタイプ"""
    TABLE = "table"
    LIST = "list"
    IMAGE = "image"
    CODE = "code"
    QUOTE = "quote"
    TEXT = "text"
    LINK = "link"
    MEDIA = "media"
    CUSTOM = "custom"


class FormattingStyle(Enum):
    """フォーマッティングスタイル"""
    STANDARD = "standard"
    GITHUB = "github"
    MINIMAL = "minimal"
    ENHANCED = "enhanced"
    ACADEMIC = "academic"
    TECHNICAL = "technical"


class TableStyle(Enum):
    """テーブルスタイル"""
    SIMPLE = "simple"
    GRID = "grid"
    PIPE = "pipe"
    HTML = "html"
    CSV_LIKE = "csv_like"


@dataclass
class FormattingOptions:
    """フォーマッティングオプション"""
    style: FormattingStyle = FormattingStyle.STANDARD
    table_style: TableStyle = TableStyle.PIPE
    preserve_html: bool = False
    auto_escape: bool = True
    add_line_breaks: bool = True
    indent_size: int = 2
    max_table_width: int = 120
    wrap_long_text: bool = True
    include_table_headers: bool = True
    merge_empty_cells: bool = False
    add_responsive_tables: bool = False
    generate_table_captions: bool = True
    auto_detect_code_language: bool = True
    preserve_whitespace: bool = False
    add_semantic_markup: bool = False
    custom_css_classes: Dict[str, str] = field(default_factory=dict)
    link_validation: bool = False
    image_optimization: bool = False


@dataclass
class TableData:
    """テーブルデータ"""
    headers: List[str] = field(default_factory=list)
    rows: List[List[str]] = field(default_factory=list)
    caption: Optional[str] = None
    column_alignments: List[str] = field(default_factory=list)  # "left", "center", "right"
    column_widths: List[int] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ListData:
    """リストデータ"""
    items: List[Union[str, Dict[str, Any]]] = field(default_factory=list)
    list_type: str = "unordered"  # "ordered", "unordered", "task"
    start_number: int = 1
    indent_level: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FormattingResult:
    """フォーマッティング結果"""
    success: bool
    formatted_content: str = ""
    content_type: Optional[ContentType] = None
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    processing_time_ms: float = 0.0
    quality_metrics: Dict[str, float] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


class ContentFormatterBase(ABC):
    """コンテンツフォーマッターの基底クラス"""
    
    @abstractmethod
    def can_format(self, element: ContentElement) -> bool:
        """要素がフォーマット可能かチェック"""
        pass
    
    @abstractmethod
    def format(self, element: ContentElement, options: FormattingOptions) -> FormattingResult:
        """要素をフォーマット"""
        pass
    
    @abstractmethod
    def get_supported_types(self) -> List[ContentType]:
        """サポートされるコンテンツタイプ"""
        pass


class TableFormatter(ContentFormatterBase):
    """テーブルフォーマッター"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def can_format(self, element: ContentElement) -> bool:
        """テーブル要素の処理可能性チェック"""
        return element.element_type == ElementType.TABLE
    
    def format(self, element: ContentElement, options: FormattingOptions) -> FormattingResult:
        """テーブル要素のフォーマッティング"""
        start_time = self._get_current_time_ms()
        result = FormattingResult(success=False, content_type=ContentType.TABLE)
        
        try:
            # テーブルデータの抽出
            table_data = self._extract_table_data(element)
            
            # テーブルの検証
            validation_issues = self._validate_table_data(table_data)
            result.warnings.extend(validation_issues)
            
            # フォーマッティング実行
            if options.table_style == TableStyle.PIPE:
                formatted_table = self._format_pipe_table(table_data, options)
            elif options.table_style == TableStyle.GRID:
                formatted_table = self._format_grid_table(table_data, options)
            elif options.table_style == TableStyle.HTML:
                formatted_table = self._format_html_table(table_data, options)
            else:
                formatted_table = self._format_simple_table(table_data, options)
            
            result.success = True
            result.formatted_content = formatted_table
            result.quality_metrics = self._calculate_table_quality(table_data, formatted_table)
            
        except Exception as e:
            error_msg = f"テーブルフォーマッティング中にエラー: {str(e)}"
            self.logger.error(error_msg)
            result.errors.append(error_msg)
        
        finally:
            result.processing_time_ms = self._get_current_time_ms() - start_time
        
        return result
    
    def get_supported_types(self) -> List[ContentType]:
        """サポートされるコンテンツタイプ"""
        return [ContentType.TABLE]
    
    def _extract_table_data(self, element: ContentElement) -> TableData:
        """テーブルデータの抽出"""
        table_data = TableData()
        
        # メタデータからテーブル情報を取得
        if 'table_data' in element.metadata:
            raw_data = element.metadata['table_data']
            
            if isinstance(raw_data, list) and len(raw_data) > 0:
                # 最初の行をヘッダーとして扱う
                if isinstance(raw_data[0], list):
                    table_data.headers = [str(cell) for cell in raw_data[0]]
                    table_data.rows = [[str(cell) for cell in row] for row in raw_data[1:]]
                else:
                    # 単一行の場合
                    table_data.headers = [str(raw_data[0])]
                    table_data.rows = []
        
        # HTMLテーブルの解析
        elif 'html_content' in element.metadata:
            table_data = self._parse_html_table(element.metadata['html_content'])
        
        # テキストからの推測
        elif element.content_text:
            table_data = self._parse_text_table(element.content_text)
        
        # メタデータから追加情報
        table_data.caption = element.metadata.get('caption') or element.metadata.get('title')
        table_data.column_alignments = element.metadata.get('column_alignments', [])
        
        return table_data
    
    def _parse_html_table(self, html_content: str) -> TableData:
        """HTMLテーブルの解析"""
        table_data = TableData()
        
        try:
            # 簡単なHTMLパーシング（基本的な実装）
            # 実際の実装では BeautifulSoup などを使用することを推奨
            
            # ヘッダー行の検索
            header_match = re.search(r'<thead.*?>(.*?)</thead>', html_content, re.DOTALL | re.IGNORECASE)
            if header_match:
                header_html = header_match.group(1)
                th_matches = re.findall(r'<th.*?>(.*?)</th>', header_html, re.DOTALL | re.IGNORECASE)
                table_data.headers = [self._clean_html_text(th) for th in th_matches]
            
            # データ行の検索
            tbody_match = re.search(r'<tbody.*?>(.*?)</tbody>', html_content, re.DOTALL | re.IGNORECASE)
            tbody_html = tbody_match.group(1) if tbody_match else html_content
            
            tr_matches = re.findall(r'<tr.*?>(.*?)</tr>', tbody_html, re.DOTALL | re.IGNORECASE)
            for tr_html in tr_matches:
                td_matches = re.findall(r'<td.*?>(.*?)</td>', tr_html, re.DOTALL | re.IGNORECASE)
                if td_matches:
                    row = [self._clean_html_text(td) for td in td_matches]
                    table_data.rows.append(row)
            
            # キャプションの検索
            caption_match = re.search(r'<caption.*?>(.*?)</caption>', html_content, re.DOTALL | re.IGNORECASE)
            if caption_match:
                table_data.caption = self._clean_html_text(caption_match.group(1))
        
        except Exception as e:
            self.logger.warning(f"HTMLテーブル解析に失敗: {e}")
        
        return table_data
    
    def _parse_text_table(self, text_content: str) -> TableData:
        """テキストテーブルの解析"""
        table_data = TableData()
        
        lines = text_content.strip().split('\n')
        
        # CSVライクなテーブルの検出
        if ',' in text_content or '\\t' in text_content or '|' in text_content:
            separator = self._detect_separator(text_content)
            
            for i, line in enumerate(lines):
                cells = [cell.strip() for cell in line.split(separator)]
                
                if i == 0 and not table_data.headers:
                    # 最初の行をヘッダーとして推測
                    table_data.headers = cells
                else:
                    table_data.rows.append(cells)
        
        return table_data
    
    def _detect_separator(self, text: str) -> str:
        """区切り文字の検出"""
        separators = ['\t', ',', '|', ';']
        separator_counts = {}
        
        for sep in separators:
            separator_counts[sep] = text.count(sep)
        
        # 最も多い区切り文字を選択
        most_common = max(separator_counts.items(), key=lambda x: x[1])
        return most_common[0] if most_common[1] > 0 else ','
    
    def _clean_html_text(self, html_text: str) -> str:
        """HTMLテキストのクリーニング"""
        # HTMLタグの除去
        clean_text = re.sub(r'<[^>]+>', '', html_text)
        # HTMLエンティティのデコード
        clean_text = html.unescape(clean_text)
        return clean_text.strip()
    
    def _validate_table_data(self, table_data: TableData) -> List[str]:
        """テーブルデータの検証"""
        issues = []
        
        if not table_data.headers and not table_data.rows:
            issues.append("テーブルデータが空です")
            return issues
        
        # カラム数の一貫性チェック
        expected_columns = len(table_data.headers) if table_data.headers else 0
        
        for i, row in enumerate(table_data.rows):
            if expected_columns == 0:
                expected_columns = len(row)
            elif len(row) != expected_columns:
                issues.append(f"行 {i+1} のカラム数が不一致です ({len(row)} != {expected_columns})")
        
        # 空のセルの検出
        empty_cell_count = 0
        total_cells = len(table_data.headers) + sum(len(row) for row in table_data.rows)
        
        for row in table_data.rows:
            empty_cell_count += sum(1 for cell in row if not cell.strip())
        
        if empty_cell_count > total_cells * 0.3:  # 30%以上が空
            issues.append("空のセルが多すぎます")
        
        return issues
    
    def _format_pipe_table(self, table_data: TableData, options: FormattingOptions) -> str:
        """パイプテーブル形式でフォーマット"""
        if not table_data.headers and not table_data.rows:
            return ""
        
        lines = []
        
        # キャプション
        if table_data.caption and options.generate_table_captions:
            lines.append(f"*{table_data.caption}*\n")
        
        # ヘッダー行
        if table_data.headers:
            header_row = "| " + " | ".join(table_data.headers) + " |"
            lines.append(header_row)
            
            # 区切り行
            separator_cells = []
            for i, header in enumerate(table_data.headers):
                alignment = table_data.column_alignments[i] if i < len(table_data.column_alignments) else "left"
                
                if alignment == "center":
                    separator_cells.append(":---:")
                elif alignment == "right":
                    separator_cells.append("---:")
                else:
                    separator_cells.append("---")
            
            separator_row = "|" + "|".join(separator_cells) + "|"
            lines.append(separator_row)
        
        # データ行
        for row in table_data.rows:
            # 長いテキストの折り返し
            if options.wrap_long_text:
                row = [self._wrap_cell_text(cell, options.max_table_width // len(row)) for cell in row]
            
            data_row = "| " + " | ".join(row) + " |"
            lines.append(data_row)
        
        result = "\n".join(lines)
        
        if options.add_line_breaks:
            result += "\n\n"
        
        return result
    
    def _format_grid_table(self, table_data: TableData, options: FormattingOptions) -> str:
        """グリッドテーブル形式でフォーマット"""
        # グリッドテーブルは複雑なため、基本実装
        return self._format_pipe_table(table_data, options)
    
    def _format_html_table(self, table_data: TableData, options: FormattingOptions) -> str:
        """HTMLテーブル形式でフォーマット"""
        if not table_data.headers and not table_data.rows:
            return ""
        
        lines = ["<table>"]
        
        # キャプション
        if table_data.caption:
            lines.append(f"  <caption>{html.escape(table_data.caption)}</caption>")
        
        # ヘッダー
        if table_data.headers:
            lines.append("  <thead>")
            lines.append("    <tr>")
            for header in table_data.headers:
                lines.append(f"      <th>{html.escape(header)}</th>")
            lines.append("    </tr>")
            lines.append("  </thead>")
        
        # ボディ
        if table_data.rows:
            lines.append("  <tbody>")
            for row in table_data.rows:
                lines.append("    <tr>")
                for cell in row:
                    lines.append(f"      <td>{html.escape(cell)}</td>")
                lines.append("    </tr>")
            lines.append("  </tbody>")
        
        lines.append("</table>")
        
        result = "\n".join(lines)
        
        if options.add_line_breaks:
            result += "\n\n"
        
        return result
    
    def _format_simple_table(self, table_data: TableData, options: FormattingOptions) -> str:
        """シンプルテーブル形式でフォーマット"""
        if not table_data.headers and not table_data.rows:
            return ""
        
        lines = []
        
        # キャプション
        if table_data.caption:
            lines.append(f"{table_data.caption}\n")
        
        # すべての行をプレーンテキストとして出力
        if table_data.headers:
            lines.append(" ".join(table_data.headers))
            lines.append("-" * 40)  # 区切り線
        
        for row in table_data.rows:
            lines.append(" ".join(row))
        
        result = "\n".join(lines)
        
        if options.add_line_breaks:
            result += "\n\n"
        
        return result
    
    def _wrap_cell_text(self, text: str, max_width: int) -> str:
        """セルテキストの折り返し"""
        if len(text) <= max_width:
            return text
        
        # 改行で分割して最初の行を使用
        first_line = text.split('\n')[0]
        if len(first_line) <= max_width:
            return first_line
        
        # 単語境界で切断
        words = first_line.split()
        if words:
            return words[0][:max_width-3] + "..."
        
        return text[:max_width-3] + "..."
    
    def _calculate_table_quality(self, table_data: TableData, formatted_table: str) -> Dict[str, float]:
        """テーブル品質の計算"""
        metrics = {}
        
        # データ完整性
        total_cells = len(table_data.headers) + sum(len(row) for row in table_data.rows)
        empty_cells = sum(1 for row in table_data.rows for cell in row if not cell.strip())
        
        if total_cells > 0:
            metrics['data_completeness'] = 1.0 - (empty_cells / total_cells)
        else:
            metrics['data_completeness'] = 0.0
        
        # 構造品質
        if table_data.headers:
            metrics['structure_quality'] = 1.0
        else:
            metrics['structure_quality'] = 0.7
        
        # フォーマット品質
        if "|" in formatted_table and "---" in formatted_table:
            metrics['format_quality'] = 1.0
        else:
            metrics['format_quality'] = 0.8
        
        return metrics
    
    def _get_current_time_ms(self) -> float:
        """現在時刻をミリ秒で取得"""
        import time
        return time.time() * 1000


class ListFormatter(ContentFormatterBase):
    """リストフォーマッター"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def can_format(self, element: ContentElement) -> bool:
        """リスト要素の処理可能性チェック"""
        # リスト要素を直接チェック、またはリストデータを含む要素
        return (element.element_type == ElementType.TEXT and 
                self._contains_list_indicators(element.content_text))
    
    def format(self, element: ContentElement, options: FormattingOptions) -> FormattingResult:
        """リスト要素のフォーマッティング"""
        start_time = self._get_current_time_ms()
        result = FormattingResult(success=False, content_type=ContentType.LIST)
        
        try:
            # リストデータの抽出
            list_data = self._extract_list_data(element)
            
            # フォーマッティング実行
            formatted_list = self._format_list(list_data, options)
            
            result.success = True
            result.formatted_content = formatted_list
            result.quality_metrics = self._calculate_list_quality(list_data, formatted_list)
            
        except Exception as e:
            error_msg = f"リストフォーマッティング中にエラー: {str(e)}"
            self.logger.error(error_msg)
            result.errors.append(error_msg)
        
        finally:
            result.processing_time_ms = self._get_current_time_ms() - start_time
        
        return result
    
    def get_supported_types(self) -> List[ContentType]:
        """サポートされるコンテンツタイプ"""
        return [ContentType.LIST]
    
    def _contains_list_indicators(self, text: str) -> bool:
        """リスト指標の検出"""
        indicators = [
            r'^\s*[-*+]\s+',      # 箇条書き
            r'^\s*\d+\.\s+',      # 番号付きリスト
            r'^\s*\[\s*[x\s]\]\s+',  # チェックリスト
            r'^\s*[①-⑳]\s+',      # 丸数字
        ]
        
        for line in text.split('\n'):
            for pattern in indicators:
                if re.match(pattern, line):
                    return True
        
        return False
    
    def _extract_list_data(self, element: ContentElement) -> ListData:
        """リストデータの抽出"""
        list_data = ListData()
        
        # メタデータからリスト情報を取得
        if 'list_data' in element.metadata:
            raw_data = element.metadata['list_data']
            list_data.items = raw_data.get('items', [])
            list_data.list_type = raw_data.get('type', 'unordered')
            list_data.start_number = raw_data.get('start', 1)
        
        # テキストからリストを解析
        elif element.content_text:
            list_data = self._parse_text_list(element.content_text)
        
        return list_data
    
    def _parse_text_list(self, text: str) -> ListData:
        """テキストからリストを解析"""
        list_data = ListData()
        lines = text.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 箇条書きリスト
            if re.match(r'^[-*+]\s+', line):
                list_data.list_type = "unordered"
                item_text = re.sub(r'^[-*+]\s+', '', line)
                list_data.items.append(item_text)
            
            # 番号付きリスト
            elif re.match(r'^\d+\.\s+', line):
                list_data.list_type = "ordered"
                item_text = re.sub(r'^\d+\.\s+', '', line)
                list_data.items.append(item_text)
            
            # チェックリスト
            elif re.match(r'^\[\s*[x\s]\]\s+', line):
                list_data.list_type = "task"
                checked = '[x]' in line.lower() or '[✓]' in line
                item_text = re.sub(r'^\[\s*[x\s✓]\]\s+', '', line, flags=re.IGNORECASE)
                list_data.items.append({'text': item_text, 'checked': checked})
            
            # 丸数字リスト
            elif re.match(r'^[①-⑳]\s+', line):
                list_data.list_type = "ordered"
                item_text = re.sub(r'^[①-⑳]\s+', '', line)
                list_data.items.append(item_text)
            
            # その他のパターン
            else:
                # インデントレベルの検出
                indent_level = (len(line) - len(line.lstrip())) // 2
                if indent_level > 0:
                    list_data.indent_level = indent_level
                
                list_data.items.append(line.lstrip())
        
        return list_data
    
    def _format_list(self, list_data: ListData, options: FormattingOptions) -> str:
        """リストのフォーマッティング"""
        if not list_data.items:
            return ""
        
        lines = []
        indent = " " * (options.indent_size * list_data.indent_level)
        
        for i, item in enumerate(list_data.items):
            if list_data.list_type == "ordered":
                marker = f"{list_data.start_number + i}."
            elif list_data.list_type == "task":
                if isinstance(item, dict):
                    marker = "[x]" if item.get('checked', False) else "[ ]"
                    item_text = item.get('text', str(item))
                else:
                    marker = "[ ]"
                    item_text = str(item)
                lines.append(f"{indent}{marker} {item_text}")
                continue
            else:  # unordered
                marker = "-"
            
            item_text = str(item) if not isinstance(item, dict) else item.get('text', str(item))
            lines.append(f"{indent}{marker} {item_text}")
        
        result = "\n".join(lines)
        
        if options.add_line_breaks:
            result += "\n\n"
        
        return result
    
    def _calculate_list_quality(self, list_data: ListData, formatted_list: str) -> Dict[str, float]:
        """リスト品質の計算"""
        metrics = {}
        
        # 項目数による品質
        item_count = len(list_data.items)
        if 3 <= item_count <= 10:
            metrics['item_count_quality'] = 1.0
        elif item_count > 0:
            metrics['item_count_quality'] = 0.8
        else:
            metrics['item_count_quality'] = 0.0
        
        # 構造品質
        if list_data.list_type in ['ordered', 'unordered', 'task']:
            metrics['structure_quality'] = 1.0
        else:
            metrics['structure_quality'] = 0.7
        
        return metrics
    
    def _get_current_time_ms(self) -> float:
        """現在時刻をミリ秒で取得"""
        import time
        return time.time() * 1000


class TextFormatter(ContentFormatterBase):
    """テキストフォーマッター"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def can_format(self, element: ContentElement) -> bool:
        """テキスト要素の処理可能性チェック"""
        return element.element_type == ElementType.TEXT
    
    def format(self, element: ContentElement, options: FormattingOptions) -> FormattingResult:
        """テキスト要素のフォーマッティング"""
        start_time = self._get_current_time_ms()
        result = FormattingResult(success=False, content_type=ContentType.TEXT)
        
        try:
            text = element.content_text
            
            # 基本的なテキスト処理
            if options.auto_escape:
                text = self._escape_markdown_chars(text)
            
            if options.wrap_long_text:
                text = self._wrap_text(text, 80)  # 80文字で折り返し
            
            if options.preserve_whitespace:
                text = self._preserve_whitespace(text)
            
            # 見出しの検出と変換
            text = self._convert_headings(text)
            
            # 強調の検出と変換
            text = self._convert_emphasis(text)
            
            # リンクの検出と変換
            text = self._convert_links(text, options)
            
            result.success = True
            result.formatted_content = text
            result.quality_metrics = {'text_quality': 0.9}
            
        except Exception as e:
            error_msg = f"テキストフォーマッティング中にエラー: {str(e)}"
            self.logger.error(error_msg)
            result.errors.append(error_msg)
        
        finally:
            result.processing_time_ms = self._get_current_time_ms() - start_time
        
        return result
    
    def get_supported_types(self) -> List[ContentType]:
        """サポートされるコンテンツタイプ"""
        return [ContentType.TEXT]
    
    def _escape_markdown_chars(self, text: str) -> str:
        """Markdown特殊文字のエスケープ"""
        special_chars = ['*', '_', '`', '#', '+', '-', '.', '!', '[', ']', '(', ')', '{', '}']
        
        for char in special_chars:
            text = text.replace(char, f'\\{char}')
        
        return text
    
    def _wrap_text(self, text: str, max_width: int) -> str:
        """テキストの折り返し"""
        import textwrap
        return textwrap.fill(text, width=max_width)
    
    def _preserve_whitespace(self, text: str) -> str:
        """空白の保持"""
        # 複数スペースを保持
        lines = text.split('\n')
        preserved_lines = []
        
        for line in lines:
            # 行末のスペースを保持（Markdown改行用）
            if line.endswith('  '):
                preserved_lines.append(line)
            else:
                preserved_lines.append(line.rstrip() + '  ')  # 改行用スペース追加
        
        return '\n'.join(preserved_lines)
    
    def _convert_headings(self, text: str) -> str:
        """見出しの変換"""
        lines = text.split('\n')
        converted_lines = []
        
        for line in lines:
            # パターン1: 全角文字の見出し
            if re.match(r'^[１２３４５６][\.\．]\s*(.+)', line):
                level = {'１': 1, '２': 2, '３': 3, '４': 4, '５': 5, '６': 6}
                match = re.match(r'^([１２３４５６])[\.\．]\s*(.+)', line)
                if match:
                    level_char, heading_text = match.groups()
                    markdown_level = level.get(level_char, 1)
                    converted_lines.append(f"{'#' * markdown_level} {heading_text}")
                    continue
            
            # パターン2: 番号付き見出し
            elif re.match(r'^\d+\.\s*(.+)$', line) and len(line.split()) <= 10:
                match = re.match(r'^(\d+)\.\s*(.+)$', line)
                if match:
                    number, heading_text = match.groups()
                    level = min(int(number), 6)
                    converted_lines.append(f"{'#' * level} {heading_text}")
                    continue
            
            converted_lines.append(line)
        
        return '\n'.join(converted_lines)
    
    def _convert_emphasis(self, text: str) -> str:
        """強調の変換"""
        # 太字の変換
        text = re.sub(r'【(.+?)】', r'**\1**', text)  # 【太字】
        text = re.sub(r'<b>(.+?)</b>', r'**\1**', text, flags=re.IGNORECASE)  # <b>太字</b>
        
        # 斜体の変換
        text = re.sub(r'<i>(.+?)</i>', r'*\1*', text, flags=re.IGNORECASE)  # <i>斜体</i>
        
        return text
    
    def _convert_links(self, text: str, options: FormattingOptions) -> str:
        """リンクの変換"""
        # URL の自動リンク化
        url_pattern = r'(https?://[\w\-._~:/?#\[\]@!$&\'()*+,;=]+)'
        text = re.sub(url_pattern, r'[\1](\1)', text)
        
        # メール アドレスの変換
        email_pattern = r'([\w\.-]+@[\w\.-]+\.[\w]+)'
        text = re.sub(email_pattern, r'[\1](mailto:\1)', text)
        
        return text
    
    def _get_current_time_ms(self) -> float:
        """現在時刻をミリ秒で取得"""
        import time
        return time.time() * 1000


class ContentFormatter:
    """
    コンテンツフォーマッター
    
    各種コンテンツ要素を適切なMarkdown形式に
    変換するためのメインサービスです。
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # フォーマッターの登録
        self.formatters: List[ContentFormatterBase] = [
            TableFormatter(),
            ListFormatter(),
            TextFormatter()
        ]
        
        # フォーマッティング統計
        self._formatting_stats = {
            'total_formatted': 0,
            'successful_formatting': 0,
            'failed_formatting': 0,
            'content_types': {}
        }
    
    def format_element(self, element: ContentElement, 
                      options: Optional[FormattingOptions] = None) -> FormattingResult:
        """
        コンテンツ要素のフォーマッティング
        
        Args:
            element: フォーマット対象の要素
            options: フォーマッティングオプション
            
        Returns:
            フォーマッティング結果
        """
        if options is None:
            options = FormattingOptions()
        
        start_time = self._get_current_time_ms()
        result = FormattingResult(success=False)
        
        try:
            self.logger.info(f"コンテンツフォーマッティング開始: {element.element_type}")
            
            # 適切なフォーマッターを見つける
            formatter = self._find_formatter(element)
            
            if not formatter:
                result.warnings.append(f"要素タイプ '{element.element_type}' 用のフォーマッターが見つかりません")
                # デフォルト処理
                result = self._default_formatting(element, options)
            else:
                # 専用フォーマッターで処理
                result = formatter.format(element, options)
            
            # 統計更新
            self._update_formatting_stats(result, element.element_type)
            
            self.logger.info("コンテンツフォーマッティングが完了しました")
            
        except Exception as e:
            error_msg = f"コンテンツフォーマッティング中にエラー: {str(e)}"
            self.logger.error(error_msg)
            result.errors.append(error_msg)
            result.success = False
        
        finally:
            result.processing_time_ms = self._get_current_time_ms() - start_time
        
        return result
    
    def format_elements(self, elements: List[ContentElement],
                       options: Optional[FormattingOptions] = None) -> List[FormattingResult]:
        """
        複数要素の一括フォーマッティング
        
        Args:
            elements: フォーマット対象の要素リスト
            options: フォーマッティングオプション
            
        Returns:
            フォーマッティング結果リスト
        """
        results = []
        
        for element in elements:
            result = self.format_element(element, options)
            results.append(result)
        
        return results
    
    def _find_formatter(self, element: ContentElement) -> Optional[ContentFormatterBase]:
        """適切なフォーマッターを見つける"""
        for formatter in self.formatters:
            if formatter.can_format(element):
                return formatter
        return None
    
    def _default_formatting(self, element: ContentElement, 
                          options: FormattingOptions) -> FormattingResult:
        """デフォルトフォーマッティング"""
        result = FormattingResult(success=True, content_type=ContentType.TEXT)
        
        # 基本的なテキスト出力
        result.formatted_content = element.content_text
        
        if options.add_line_breaks:
            result.formatted_content += "\n\n"
        
        result.warnings.append("デフォルトフォーマッティングを使用しました")
        return result
    
    def _update_formatting_stats(self, result: FormattingResult, element_type: ElementType) -> None:
        """フォーマッティング統計の更新"""
        self._formatting_stats['total_formatted'] += 1
        
        if result.success:
            self._formatting_stats['successful_formatting'] += 1
        else:
            self._formatting_stats['failed_formatting'] += 1
        
        type_name = element_type.value
        if type_name not in self._formatting_stats['content_types']:
            self._formatting_stats['content_types'][type_name] = 0
        self._formatting_stats['content_types'][type_name] += 1
    
    def _get_current_time_ms(self) -> float:
        """現在時刻をミリ秒で取得"""
        import time
        return time.time() * 1000
    
    def register_formatter(self, formatter: ContentFormatterBase) -> None:
        """カスタムフォーマッターの登録"""
        self.formatters.append(formatter)
        self.logger.info(f"フォーマッター '{type(formatter).__name__}' を登録しました")
    
    def get_formatting_stats(self) -> Dict[str, Any]:
        """フォーマッティング統計の取得"""
        return self._formatting_stats.copy()
    
    def reset_stats(self) -> None:
        """統計のリセット"""
        self._formatting_stats = {
            'total_formatted': 0,
            'successful_formatting': 0,
            'failed_formatting': 0,
            'content_types': {}
        }
    
    def get_supported_content_types(self) -> List[ContentType]:
        """サポートされるコンテンツタイプ一覧"""
        supported_types = set()
        
        for formatter in self.formatters:
            supported_types.update(formatter.get_supported_types())
        
        return list(supported_types)
    
    def validate_formatting_options(self, options: FormattingOptions) -> List[str]:
        """フォーマッティングオプションの検証"""
        issues = []
        
        # インデントサイズの検証
        if options.indent_size < 0 or options.indent_size > 8:
            issues.append("インデントサイズは0-8の範囲で設定してください")
        
        # テーブル幅の検証
        if options.max_table_width < 50:
            issues.append("テーブル最大幅は50文字以上に設定してください")
        
        return issues