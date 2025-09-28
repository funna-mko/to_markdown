"""
ExcelDocumentParser - Microsoft Excel文書パーサー

openpyxlライブラリを使用してExcel文書（.xlsx）を解析し、
構造化されたContentElementに変換するパーサーです。

依存関係:
- openpyxl: Excel文書の読み込み

Author: AI Assistant
Created: 2025年9月28日
"""

import logging
import re
from typing import Dict, List, Optional, Tuple, Any, Union
from pathlib import Path
from dataclasses import dataclass
import mimetypes
from datetime import datetime

try:
    import openpyxl
    from openpyxl import Workbook
    from openpyxl.worksheet.worksheet import Worksheet
    from openpyxl.cell.cell import Cell
    from openpyxl.chart import Chart
    from openpyxl.comments import Comment
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False
    Workbook = None
    Worksheet = None

from .base_parser import (
    BaseDocumentParser, SupportedFormat, ParseStatus,
    ParseProgress, ParseResult
)
from ...models.source_document import SourceDocument
from ...models.content_element import ContentElement, ElementType


@dataclass
class ExcelParseOptions:
    """Excel パース固有オプション"""
    extract_formulas: bool = True        # 数式抽出フラグ
    extract_comments: bool = True        # コメント抽出フラグ
    extract_charts: bool = True          # グラフ抽出フラグ
    extract_hidden_sheets: bool = False  # 隠しシート抽出フラグ
    max_rows_per_sheet: int = 10000      # シート毎の最大行数
    max_cols_per_sheet: int = 100        # シート毎の最大列数
    include_empty_cells: bool = False    # 空セル含有フラグ
    sheet_filter: Optional[List[str]] = None  # 処理対象シート名フィルター


class ExcelDocumentParser(BaseDocumentParser):
    """
    Microsoft Excel文書パーサー
    
    .xlsx形式のExcel文書を解析し、構造化されたContentElementに変換します。
    """
    
    def __init__(self):
        """ExcelDocumentParserを初期化"""
        super().__init__("ExcelDocumentParser")
        
        if not OPENPYXL_AVAILABLE:
            self.logger.error("openpyxlライブラリがインストールされていません")
            raise ImportError("openpyxl library is required for ExcelDocumentParser")
    
    def get_supported_formats(self) -> List[SupportedFormat]:
        """サポート対象の形式リストを取得"""
        return [SupportedFormat.XLSX]
    
    def validate_format(self, file_path: Path) -> Tuple[bool, str]:
        """
        Excel文書形式の妥当性を検証
        
        Args:
            file_path: 検証対象ファイルパス
            
        Returns:
            (妥当性フラグ, メッセージ)
        """
        try:
            # ファイル存在確認
            if not file_path.exists():
                return False, f"ファイルが存在しません: {file_path}"
            
            # 拡張子確認
            if file_path.suffix.lower() != '.xlsx':
                return False, f"Excel形式ではありません: {file_path.suffix}"
            
            # MIMEタイプ確認
            mime_type, _ = mimetypes.guess_type(str(file_path))
            expected_mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            
            if mime_type != expected_mime:
                self.logger.warning(f"MIMEタイプが想定と異なります: {mime_type}")
            
            # openpyxlで読み込み可能か確認
            try:
                workbook = openpyxl.load_workbook(str(file_path), read_only=True)
                # 基本情報を取得してみる
                _ = workbook.sheetnames
                workbook.close()
                self.logger.info(f"Excel文書の形式検証成功: {file_path.name}")
                return True, "有効なExcel文書です"
                
            except Exception as e:
                return False, f"Excel文書の読み込みに失敗: {str(e)}"
                
        except Exception as e:
            return False, f"形式検証エラー: {str(e)}"
    
    def parse_document(self, file_path: Path, **options) -> ParseResult:
        """
        Excel文書をパースして構造化データに変換
        
        Args:
            file_path: パース対象ファイルパス
            **options: パーサー固有オプション
            
        Returns:
            パース結果
        """
        result = ParseResult()
        workbook = None
        
        try:
            self._start_parsing()
            
            # オプション設定
            parse_options = ExcelParseOptions(**options)
            
            # Excel文書を開く
            self._update_progress(current_step="Excel文書読み込み中", steps_completed=1, total_steps=8)
            workbook = openpyxl.load_workbook(str(file_path), data_only=False)
            
            # SourceDocument作成
            source_doc = self._create_source_document(file_path, self._extract_workbook_metadata(workbook))
            result.source_document = source_doc
            
            # コンテンツ要素を抽出
            content_elements = []
            
            # 1. ワークブックプロパティ
            self._update_progress(current_step="ワークブックプロパティ抽出中", steps_completed=2)
            workbook_props = self._extract_workbook_properties(workbook)
            if workbook_props:
                content_elements.append(workbook_props)
            
            # 2. シート一覧情報
            self._update_progress(current_step="シート情報解析中", steps_completed=3)
            sheet_info = self._extract_sheet_info(workbook, parse_options)
            if sheet_info:
                content_elements.append(sheet_info)
            
            # 3. 各シートの処理
            target_sheets = self._get_target_sheets(workbook, parse_options)
            total_sheets = len(target_sheets)
            
            for sheet_idx, sheet in enumerate(target_sheets):
                self._update_progress(
                    current_step=f"シート '{sheet.title}' 解析中",
                    steps_completed=4 + (sheet_idx / total_sheets) * 3
                )
                
                # シートコンテンツを抽出
                sheet_elements = self._extract_sheet_content(sheet, sheet_idx, parse_options)
                content_elements.extend(sheet_elements)
            
            # 4. 名前付き範囲の処理
            self._update_progress(current_step="名前付き範囲解析中", steps_completed=7)
            named_ranges = self._extract_named_ranges(workbook)
            content_elements.extend(named_ranges)
            
            # 5. 結果設定
            self._update_progress(current_step="結果整理中", steps_completed=8)
            result.content_elements = content_elements
            result.success = True
            
            # メタデータ設定
            result.metadata = {
                'parser_name': self.parser_name,
                'total_sheets': len(workbook.sheetnames),
                'processed_sheets': len(target_sheets),
                'total_tables': len([e for e in content_elements if e.element_type == ElementType.TABLE]),
                'total_charts': len([e for e in content_elements if e.element_type == ElementType.CHART]),
                'has_formulas': any('formula' in e.metadata.get('features', []) 
                                  for e in content_elements),
                'has_comments': any('comments' in e.metadata.get('features', []) 
                                  for e in content_elements),
                'parse_options': parse_options.__dict__
            }
            
            self.logger.info(f"Excel文書パース完了: {len(content_elements)}要素を抽出")
            
        except Exception as e:
            self.logger.error(f"Excel文書パースエラー: {str(e)}")
            result.success = False
            result.errors.append(f"パースエラー: {str(e)}")
        
        finally:
            if workbook:
                workbook.close()
            self._complete_parsing(result)
        
        return result
    
    def _extract_workbook_metadata(self, workbook: Workbook) -> Dict[str, Any]:
        """
        ワークブックメタデータを抽出
        
        Args:
            workbook: Excelワークブックオブジェクト
            
        Returns:
            メタデータ辞書
        """
        metadata = {}
        
        try:
            # ワークブック基本情報
            metadata.update({
                'sheet_names': workbook.sheetnames,
                'sheet_count': len(workbook.sheetnames),
                'active_sheet': workbook.active.title if workbook.active else '',
                'has_defined_names': len(workbook.defined_names) > 0,
                'defined_names_count': len(workbook.defined_names)
            })
            
            # プロパティ情報
            if hasattr(workbook, 'properties') and workbook.properties:
                props = workbook.properties
                if hasattr(props, 'core'):
                    core_props = props.core
                    metadata.update({
                        'title': getattr(core_props, 'title', ''),
                        'creator': getattr(core_props, 'creator', ''),
                        'subject': getattr(core_props, 'subject', ''),
                        'description': getattr(core_props, 'description', ''),
                        'keywords': getattr(core_props, 'keywords', ''),
                        'category': getattr(core_props, 'category', ''),
                        'created': str(getattr(core_props, 'created', '')),
                        'modified': str(getattr(core_props, 'modified', ''))
                    })
            
        except Exception as e:
            self.logger.warning(f"ワークブックメタデータ抽出エラー: {str(e)}")
        
        return metadata
    
    def _extract_workbook_properties(self, workbook: Workbook) -> Optional[ContentElement]:
        """
        ワークブックプロパティをContentElementとして抽出
        
        Args:
            workbook: Excelワークブックオブジェクト
            
        Returns:
            ワークブックプロパティ要素
        """
        try:
            property_text = []
            
            # シート情報
            property_text.append(f"シート数: {len(workbook.sheetnames)}")
            property_text.append(f"シート名: {', '.join(workbook.sheetnames)}")
            
            # プロパティ情報
            if hasattr(workbook, 'properties') and workbook.properties:
                props = workbook.properties
                if hasattr(props, 'core') and props.core:
                    core_props = props.core
                    if core_props.title:
                        property_text.append(f"タイトル: {core_props.title}")
                    if core_props.creator:
                        property_text.append(f"作成者: {core_props.creator}")
                    if core_props.subject:
                        property_text.append(f"件名: {core_props.subject}")
            
            # 名前付き範囲
            if workbook.defined_names:
                property_text.append(f"名前付き範囲数: {len(workbook.defined_names)}")
            
            if not property_text:
                return None
            
            return ContentElement.create_metadata(
                content="\n".join(property_text),
                metadata={
                    'element_source': 'workbook_properties',
                    'sheet_count': len(workbook.sheetnames),
                    'sheet_names': workbook.sheetnames,
                    'defined_names_count': len(workbook.defined_names)
                }
            )
            
        except Exception as e:
            self.logger.warning(f"ワークブックプロパティ抽出エラー: {str(e)}")
            return None
    
    def _extract_sheet_info(self, workbook: Workbook, options: ExcelParseOptions) -> Optional[ContentElement]:
        """
        シート一覧情報を抽出
        
        Args:
            workbook: Excelワークブックオブジェクト
            options: パースオプション
            
        Returns:
            シート情報要素
        """
        try:
            sheet_info = []
            
            for sheet in workbook.worksheets:
                info = f"シート: {sheet.title}"
                
                # シート状態
                if hasattr(sheet, 'sheet_state'):
                    state = sheet.sheet_state
                    if state != 'visible':
                        info += f" ({state})"
                
                # データ範囲
                if sheet.max_row > 1 or sheet.max_column > 1:
                    info += f" - データ範囲: {sheet.max_column}列×{sheet.max_row}行"
                else:
                    info += " - 空のシート"
                
                sheet_info.append(info)
            
            if not sheet_info:
                return None
            
            return ContentElement.create_metadata(
                content="\n".join(sheet_info),
                metadata={
                    'element_source': 'sheet_information',
                    'total_sheets': len(workbook.worksheets),
                    'sheet_details': [
                        {
                            'name': sheet.title,
                            'state': getattr(sheet, 'sheet_state', 'visible'),
                            'max_row': sheet.max_row,
                            'max_column': sheet.max_column,
                            'has_data': sheet.max_row > 1 or sheet.max_column > 1
                        }
                        for sheet in workbook.worksheets
                    ]
                }
            )
            
        except Exception as e:
            self.logger.warning(f"シート情報抽出エラー: {str(e)}")
            return None
    
    def _get_target_sheets(self, workbook: Workbook, options: ExcelParseOptions) -> List[Worksheet]:
        """
        処理対象シートを取得
        
        Args:
            workbook: Excelワークブックオブジェクト
            options: パースオプション
            
        Returns:
            処理対象シートのリスト
        """
        target_sheets = []
        
        for sheet in workbook.worksheets:
            # 隠しシートをスキップするかチェック
            if not options.extract_hidden_sheets:
                if hasattr(sheet, 'sheet_state') and sheet.sheet_state != 'visible':
                    continue
            
            # シートフィルターをチェック
            if options.sheet_filter:
                if sheet.title not in options.sheet_filter:
                    continue
            
            target_sheets.append(sheet)
        
        return target_sheets
    
    def _extract_sheet_content(self, sheet: Worksheet, sheet_index: int, options: ExcelParseOptions) -> List[ContentElement]:
        """
        シートコンテンツを抽出
        
        Args:
            sheet: ワークシートオブジェクト
            sheet_index: シートインデックス
            options: パースオプション
            
        Returns:
            シートコンテンツ要素のリスト
        """
        elements = []
        
        try:
            # シート基本情報
            sheet_element = self._create_sheet_element(sheet, sheet_index)
            if sheet_element:
                elements.append(sheet_element)
            
            # データテーブルとして抽出
            table_element = self._extract_sheet_as_table(sheet, sheet_index, options)
            if table_element:
                elements.append(table_element)
            
            # 数式の抽出
            if options.extract_formulas:
                formula_elements = self._extract_formulas(sheet, sheet_index)
                elements.extend(formula_elements)
            
            # コメントの抽出
            if options.extract_comments:
                comment_elements = self._extract_comments(sheet, sheet_index)
                elements.extend(comment_elements)
            
            # グラフの抽出
            if options.extract_charts:
                chart_elements = self._extract_charts(sheet, sheet_index)
                elements.extend(chart_elements)
            
        except Exception as e:
            self.logger.error(f"シートコンテンツ抽出エラー ('{sheet.title}'): {str(e)}")
        
        return elements
    
    def _create_sheet_element(self, sheet: Worksheet, sheet_index: int) -> Optional[ContentElement]:
        """シート基本情報要素を作成"""
        try:
            content = f"シート名: {sheet.title}\n"
            content += f"データ範囲: {sheet.max_column}列×{sheet.max_row}行"
            
            # シート状態情報
            state = getattr(sheet, 'sheet_state', 'visible')
            if state != 'visible':
                content += f"\n状態: {state}"
            
            return ContentElement(
                element_id=f"sheet_{sheet_index}",
                element_type=ElementType.METADATA,
                content=content,
                metadata={
                    'sheet_name': sheet.title,
                    'sheet_index': sheet_index,
                    'sheet_state': state,
                    'max_row': sheet.max_row,
                    'max_column': sheet.max_column,
                    'element_source': 'sheet_header'
                }
            )
            
        except Exception as e:
            self.logger.warning(f"シート要素作成エラー: {str(e)}")
            return None
    
    def _extract_sheet_as_table(self, sheet: Worksheet, sheet_index: int, options: ExcelParseOptions) -> Optional[ContentElement]:
        """
        シートをテーブルデータとして抽出
        
        Args:
            sheet: ワークシートオブジェクト
            sheet_index: シートインデックス  
            options: パースオプション
            
        Returns:
            テーブル要素
        """
        try:
            if sheet.max_row <= 1 and sheet.max_column <= 1:
                return None  # 空のシート
            
            # データ範囲を制限
            max_row = min(sheet.max_row, options.max_rows_per_sheet)
            max_col = min(sheet.max_column, options.max_cols_per_sheet)
            
            # データを抽出
            table_data = []
            for row_idx in range(1, max_row + 1):
                row_data = []
                has_data = False
                
                for col_idx in range(1, max_col + 1):
                    cell = sheet.cell(row=row_idx, column=col_idx)
                    cell_value = self._get_cell_display_value(cell)
                    
                    if cell_value or options.include_empty_cells:
                        row_data.append(cell_value)
                        if cell_value:
                            has_data = True
                    else:
                        row_data.append("")
                
                # 空行をスキップするかどうか
                if has_data or options.include_empty_cells:
                    table_data.append(row_data)
            
            if not table_data:
                return None
            
            # テーブル文字列表現を作成
            table_content = self._format_table_as_markdown(table_data)
            
            return ContentElement(
                element_id=f"sheet_table_{sheet_index}",
                element_type=ElementType.TABLE,
                content=table_content,
                metadata={
                    'sheet_name': sheet.title,
                    'sheet_index': sheet_index,
                    'rows_count': len(table_data),
                    'columns_count': len(table_data[0]) if table_data else 0,
                    'table_data': table_data[:100] if len(table_data) > 100 else table_data,  # 大きすぎる場合は制限
                    'has_header': self._detect_table_header(table_data),
                    'data_range': f"A1:{self._get_excel_column_name(max_col)}{max_row}"
                }
            )
            
        except Exception as e:
            self.logger.error(f"テーブル抽出エラー: {str(e)}")
            return None
    
    def _extract_formulas(self, sheet: Worksheet, sheet_index: int) -> List[ContentElement]:
        """数式を抽出"""
        elements = []
        formulas_found = []
        
        try:
            for row in sheet.iter_rows():
                for cell in row:
                    if cell.data_type == 'f' and cell.value:  # 数式セル
                        formula_info = {
                            'cell_address': cell.coordinate,
                            'formula': cell.value,
                            'calculated_value': self._get_cell_display_value(cell)
                        }
                        formulas_found.append(formula_info)
            
            if formulas_found:
                formula_text = []
                for formula in formulas_found:
                    formula_text.append(
                        f"{formula['cell_address']}: {formula['formula']} = {formula['calculated_value']}"
                    )
                
                element = ContentElement(
                    element_id=f"sheet_formulas_{sheet_index}",
                    element_type=ElementType.CODE,
                    content="\n".join(formula_text),
                    metadata={
                        'sheet_name': sheet.title,
                        'sheet_index': sheet_index,
                        'element_source': 'formulas',
                        'formulas_count': len(formulas_found),
                        'formulas': formulas_found,
                        'features': ['formula']
                    }
                )
                elements.append(element)
                self._notify_element_extracted(element)
                
        except Exception as e:
            self.logger.error(f"数式抽出エラー: {str(e)}")
        
        return elements
    
    def _extract_comments(self, sheet: Worksheet, sheet_index: int) -> List[ContentElement]:
        """コメントを抽出"""
        elements = []
        comments_found = []
        
        try:
            for row in sheet.iter_rows():
                for cell in row:
                    if cell.comment:
                        comment_info = {
                            'cell_address': cell.coordinate,
                            'comment_text': cell.comment.text,
                            'cell_value': self._get_cell_display_value(cell)
                        }
                        comments_found.append(comment_info)
            
            if comments_found:
                comment_text = []
                for comment in comments_found:
                    comment_text.append(
                        f"{comment['cell_address']}: {comment['comment_text']}"
                    )
                
                element = ContentElement(
                    element_id=f"sheet_comments_{sheet_index}",
                    element_type=ElementType.METADATA,
                    content="\n".join(comment_text),
                    metadata={
                        'sheet_name': sheet.title,
                        'sheet_index': sheet_index,
                        'element_source': 'comments',
                        'comments_count': len(comments_found),
                        'comments': comments_found,
                        'features': ['comments']
                    }
                )
                elements.append(element)
                self._notify_element_extracted(element)
                
        except Exception as e:
            self.logger.error(f"コメント抽出エラー: {str(e)}")
        
        return elements
    
    def _extract_charts(self, sheet: Worksheet, sheet_index: int) -> List[ContentElement]:
        """グラフを抽出"""
        elements = []
        
        try:
            if hasattr(sheet, '_charts') and sheet._charts:
                for chart_idx, chart in enumerate(sheet._charts):
                    chart_info = self._analyze_chart(chart, chart_idx)
                    
                    if chart_info:
                        element = ContentElement(
                            element_id=f"sheet_chart_{sheet_index}_{chart_idx}",
                            element_type=ElementType.CHART,
                            content=chart_info['description'],
                            metadata={
                                'sheet_name': sheet.title,
                                'sheet_index': sheet_index,
                                'chart_index': chart_idx,
                                'element_source': 'charts',
                                'chart_type': chart_info.get('type', 'unknown'),
                                'chart_title': chart_info.get('title', ''),
                                'features': ['charts']
                            }
                        )
                        elements.append(element)
                        self._notify_element_extracted(element)
                        
        except Exception as e:
            self.logger.error(f"グラフ抽出エラー: {str(e)}")
        
        return elements
    
    def _extract_named_ranges(self, workbook: Workbook) -> List[ContentElement]:
        """名前付き範囲を抽出"""
        elements = []
        
        try:
            if workbook.defined_names:
                named_ranges = []
                
                for defined_name in workbook.defined_names.definedName:
                    if hasattr(defined_name, 'name') and hasattr(defined_name, 'attr_text'):
                        range_info = {
                            'name': defined_name.name,
                            'reference': defined_name.attr_text,
                            'scope': getattr(defined_name, 'localSheetId', 'workbook')
                        }
                        named_ranges.append(range_info)
                
                if named_ranges:
                    range_text = []
                    for range_info in named_ranges:
                        range_text.append(f"{range_info['name']}: {range_info['reference']}")
                    
                    element = ContentElement(
                        element_id="workbook_named_ranges",
                        element_type=ElementType.METADATA,
                        content="\n".join(range_text),
                        metadata={
                            'element_source': 'named_ranges',
                            'named_ranges_count': len(named_ranges),
                            'named_ranges': named_ranges
                        }
                    )
                    elements.append(element)
                    self._notify_element_extracted(element)
                    
        except Exception as e:
            self.logger.error(f"名前付き範囲抽出エラー: {str(e)}")
        
        return elements
    
    # === ユーティリティメソッド ===
    
    def _get_cell_display_value(self, cell: Cell) -> str:
        """セルの表示値を取得"""
        try:
            if cell.value is None:
                return ""
            
            # 日付型の場合
            if isinstance(cell.value, datetime):
                return cell.value.strftime("%Y-%m-%d %H:%M:%S")
            
            # 数値型の場合
            if isinstance(cell.value, (int, float)):
                if isinstance(cell.value, float) and cell.value.is_integer():
                    return str(int(cell.value))
                return str(cell.value)
            
            # 文字列型
            return str(cell.value)
            
        except Exception:
            return str(cell.value) if cell.value is not None else ""
    
    def _format_table_as_markdown(self, table_data: List[List[str]]) -> str:
        """テーブルデータをMarkdown形式にフォーマット"""
        if not table_data:
            return ""
        
        # 列幅を計算
        max_cols = max(len(row) for row in table_data) if table_data else 0
        col_widths = [0] * max_cols
        
        for row in table_data:
            for i, cell in enumerate(row):
                if i < max_cols:
                    col_widths[i] = max(col_widths[i], len(str(cell)))
        
        # Markdownテーブルとして構築
        lines = []
        for row_idx, row in enumerate(table_data):
            cells = []
            for col_idx in range(max_cols):
                cell = row[col_idx] if col_idx < len(row) else ""
                cells.append(str(cell).ljust(col_widths[col_idx]))
            lines.append("| " + " | ".join(cells) + " |")
            
            # ヘッダー行の後に区切り線を追加
            if row_idx == 0 and len(table_data) > 1:
                separator = "| " + " | ".join("-" * width for width in col_widths) + " |"
                lines.append(separator)
        
        return "\n".join(lines)
    
    def _detect_table_header(self, table_data: List[List[str]]) -> bool:
        """テーブルにヘッダー行があるかを検出"""
        if len(table_data) < 2:
            return False
        
        # 1行目がすべて非空白で、データ型が文字列中心の場合はヘッダーと判定
        first_row = table_data[0]
        if not all(str(cell).strip() for cell in first_row):
            return False
        
        # 1行目が短い文字列で構成されていればヘッダー
        first_row_lengths = [len(str(cell).split()) for cell in first_row]
        avg_length_first = sum(first_row_lengths) / len(first_row_lengths) if first_row_lengths else 0
        
        if avg_length_first <= 2:  # 平均2単語以下
            return True
        
        return False
    
    def _get_excel_column_name(self, col_num: int) -> str:
        """列番号をExcel列名に変換（1->A, 26->Z, 27->AA）"""
        result = ""
        while col_num > 0:
            col_num -= 1
            result = chr(65 + (col_num % 26)) + result
            col_num //= 26
        return result
    
    def _analyze_chart(self, chart, chart_index: int) -> Optional[Dict[str, Any]]:
        """グラフ情報を解析"""
        try:
            chart_info = {
                'type': getattr(chart, 'tagname', 'unknown') if hasattr(chart, 'tagname') else 'unknown',
                'title': '',
                'description': f"グラフ #{chart_index + 1}"
            }
            
            # タイトルがある場合
            if hasattr(chart, 'title') and chart.title:
                if hasattr(chart.title, 'text') and chart.title.text:
                    chart_info['title'] = chart.title.text
                    chart_info['description'] = f"グラフ: {chart.title.text}"
            
            # チャートタイプの詳細
            if hasattr(chart, 'tagname'):
                chart_type = chart.tagname.split(':')[-1] if ':' in chart.tagname else chart.tagname
                chart_info['description'] += f" ({chart_type})"
            
            return chart_info
            
        except Exception as e:
            self.logger.warning(f"グラフ解析エラー: {str(e)}")
            return {
                'type': 'unknown',
                'title': '',
                'description': f"グラフ #{chart_index + 1}"
            }
    
    # === クラスメソッド ===
    
    @classmethod
    def create_parser(cls) -> 'ExcelDocumentParser':
        """ExcelDocumentParserインスタンスを作成"""
        return cls()
    
    @classmethod
    def is_available(cls) -> bool:
        """パーサーが利用可能かチェック"""
        return OPENPYXL_AVAILABLE