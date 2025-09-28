"""
WordDocumentParser - Microsoft Word文書パーサー

python-docxライブラリを使用してWord文書（.docx）を解析し、
構造化されたContentElementに変換するパーサーです。

依存関係:
- python-docx: Word文書の読み込み
- Pillow: 画像処理

Author: AI Assistant
Created: 2025年9月28日
"""

import logging
import re
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path
from dataclasses import dataclass
import mimetypes

try:
    from docx import Document
    from docx.shared import Inches
    from docx.document import Document as DocxDocument
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    from docx.shape import InlineShape
    from docx.oxml.ns import qn
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    Document = None
    DocxDocument = None

from .base_parser import (
    BaseDocumentParser, SupportedFormat, ParseStatus,
    ParseProgress, ParseResult
)
from ...models.source_document import SourceDocument
from ...models.content_element import ContentElement, ElementType


@dataclass
class WordParseOptions:
    """Word パース固有オプション"""
    extract_images: bool = True          # 画像抽出フラグ
    extract_tables: bool = True          # テーブル抽出フラグ
    extract_headers_footers: bool = True # ヘッダー/フッター抽出フラグ
    preserve_formatting: bool = True     # 書式保持フラグ
    image_output_dir: Optional[str] = None  # 画像出力ディレクトリ
    max_image_size: int = 5 * 1024 * 1024   # 最大画像サイズ（5MB）


class WordDocumentParser(BaseDocumentParser):
    """
    Microsoft Word文書パーサー
    
    .docx形式のWord文書を解析し、構造化されたContentElementに変換します。
    """
    
    def __init__(self):
        """WordDocumentParserを初期化"""
        super().__init__("WordDocumentParser")
        
        if not DOCX_AVAILABLE:
            self.logger.error("python-docxライブラリがインストールされていません")
            raise ImportError("python-docx library is required for WordDocumentParser")
    
    def get_supported_formats(self) -> List[SupportedFormat]:
        """サポート対象の形式リストを取得"""
        return [SupportedFormat.DOCX]
    
    def validate_format(self, file_path: Path) -> Tuple[bool, str]:
        """
        Word文書形式の妥当性を検証
        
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
            if file_path.suffix.lower() != '.docx':
                return False, f"Word形式ではありません: {file_path.suffix}"
            
            # MIMEタイプ確認
            mime_type, _ = mimetypes.guess_type(str(file_path))
            expected_mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            
            if mime_type != expected_mime:
                self.logger.warning(f"MIMEタイプが想定と異なります: {mime_type}")
            
            # python-docxで読み込み可能か確認
            try:
                doc = Document(str(file_path))
                # 基本情報を取得してみる
                _ = len(doc.paragraphs)
                self.logger.info(f"Word文書の形式検証成功: {file_path.name}")
                return True, "有効なWord文書です"
                
            except Exception as e:
                return False, f"Word文書の読み込みに失敗: {str(e)}"
                
        except Exception as e:
            return False, f"形式検証エラー: {str(e)}"
    
    def parse_document(self, file_path: Path, **options) -> ParseResult:
        """
        Word文書をパースして構造化データに変換
        
        Args:
            file_path: パース対象ファイルパス
            **options: パーサー固有オプション
            
        Returns:
            パース結果
        """
        result = ParseResult()
        
        try:
            self._start_parsing()
            
            # オプション設定
            parse_options = WordParseOptions(**options)
            
            # Word文書を開く
            self._update_progress(current_step="Word文書読み込み中", steps_completed=1, total_steps=8)
            doc = Document(str(file_path))
            
            # SourceDocument作成
            source_doc = self._create_source_document(file_path, self._extract_document_metadata(doc))
            result.source_document = source_doc
            
            # コンテンツ要素を抽出
            content_elements = []
            
            # 1. 文書プロパティ
            self._update_progress(current_step="文書プロパティ抽出中", steps_completed=2)
            doc_props = self._extract_document_properties(doc)
            if doc_props:
                content_elements.append(doc_props)
            
            # 2. パラグラフ処理
            self._update_progress(current_step="パラグラフ解析中", steps_completed=3)
            paragraph_elements = self._extract_paragraphs(doc, parse_options)
            content_elements.extend(paragraph_elements)
            
            # 3. テーブル処理
            if parse_options.extract_tables:
                self._update_progress(current_step="テーブル解析中", steps_completed=4)
                table_elements = self._extract_tables(doc, parse_options)
                content_elements.extend(table_elements)
            
            # 4. 画像処理
            if parse_options.extract_images:
                self._update_progress(current_step="画像解析中", steps_completed=5)
                image_elements = self._extract_images(doc, file_path, parse_options)
                content_elements.extend(image_elements)
            
            # 5. ヘッダー・フッター処理
            if parse_options.extract_headers_footers:
                self._update_progress(current_step="ヘッダー・フッター解析中", steps_completed=6)
                header_footer_elements = self._extract_headers_footers(doc, parse_options)
                content_elements.extend(header_footer_elements)
            
            # 6. スタイル情報抽出
            self._update_progress(current_step="スタイル情報解析中", steps_completed=7)
            style_elements = self._extract_styles(doc)
            content_elements.extend(style_elements)
            
            # 7. 結果設定
            self._update_progress(current_step="結果整理中", steps_completed=8)
            result.content_elements = content_elements
            result.success = True
            
            # メタデータ設定
            result.metadata = {
                'parser_name': self.parser_name,
                'total_paragraphs': len([e for e in content_elements if e.element_type == ElementType.PARAGRAPH]),
                'total_tables': len([e for e in content_elements if e.element_type == ElementType.TABLE]),
                'total_images': len([e for e in content_elements if e.element_type == ElementType.IMAGE]),
                'has_headers_footers': any(e.element_type in [ElementType.HEADER, ElementType.FOOTER] 
                                         for e in content_elements),
                'word_count': self._estimate_word_count(content_elements),
                'parse_options': parse_options.__dict__
            }
            
            self.logger.info(f"Word文書パース完了: {len(content_elements)}要素を抽出")
            
        except Exception as e:
            self.logger.error(f"Word文書パースエラー: {str(e)}")
            result.success = False
            result.errors.append(f"パースエラー: {str(e)}")
        
        finally:
            self._complete_parsing(result)
        
        return result
    
    def _extract_document_metadata(self, doc: DocxDocument) -> Dict[str, Any]:
        """
        文書メタデータを抽出
        
        Args:
            doc: Word文書オブジェクト
            
        Returns:
            メタデータ辞書
        """
        metadata = {}
        
        try:
            # 基本プロパティ
            core_props = doc.core_properties
            if core_props:
                metadata.update({
                    'title': getattr(core_props, 'title', ''),
                    'author': getattr(core_props, 'author', ''),
                    'subject': getattr(core_props, 'subject', ''),
                    'keywords': getattr(core_props, 'keywords', ''),
                    'comments': getattr(core_props, 'comments', ''),
                    'last_modified_by': getattr(core_props, 'last_modified_by', ''),
                    'created': str(getattr(core_props, 'created', '')),
                    'modified': str(getattr(core_props, 'modified', '')),
                    'category': getattr(core_props, 'category', ''),
                    'language': getattr(core_props, 'language', '')
                })
            
            # 統計情報
            metadata.update({
                'total_paragraphs': len(doc.paragraphs),
                'total_tables': len(doc.tables),
                'sections_count': len(doc.sections)
            })
            
        except Exception as e:
            self.logger.warning(f"メタデータ抽出エラー: {str(e)}")
        
        return metadata
    
    def _extract_document_properties(self, doc: DocxDocument) -> Optional[ContentElement]:
        """
        文書プロパティをContentElementとして抽出
        
        Args:
            doc: Word文書オブジェクト
            
        Returns:
            文書プロパティ要素
        """
        try:
            props = doc.core_properties
            if not props:
                return None
            
            # プロパティ情報をまとめる
            property_text = []
            if props.title:
                property_text.append(f"タイトル: {props.title}")
            if props.author:
                property_text.append(f"作成者: {props.author}")
            if props.subject:
                property_text.append(f"件名: {props.subject}")
            if props.keywords:
                property_text.append(f"キーワード: {props.keywords}")
            
            if not property_text:
                return None
            
            return ContentElement.create_metadata(
                content="\n".join(property_text),
                metadata={
                    'element_source': 'document_properties',
                    'title': props.title or '',
                    'author': props.author or '',
                    'subject': props.subject or '',
                    'keywords': props.keywords or ''
                }
            )
            
        except Exception as e:
            self.logger.warning(f"文書プロパティ抽出エラー: {str(e)}")
            return None
    
    def _extract_paragraphs(self, doc: DocxDocument, options: WordParseOptions) -> List[ContentElement]:
        """
        パラグラフを抽出
        
        Args:
            doc: Word文書オブジェクト
            options: パースオプション
            
        Returns:
            パラグラフ要素のリスト
        """
        elements = []
        
        try:
            for i, paragraph in enumerate(doc.paragraphs):
                if not paragraph.text.strip():
                    continue
                
                # パラグラフのスタイル情報を取得
                style_info = self._get_paragraph_style(paragraph)
                
                # 見出しかどうかを判定
                is_heading = self._is_heading_paragraph(paragraph, style_info)
                element_type = ElementType.HEADING if is_heading else ElementType.PARAGRAPH
                
                # フォーマット情報
                formatting = {}
                if options.preserve_formatting:
                    formatting = self._extract_paragraph_formatting(paragraph)
                
                # ContentElement作成
                element = ContentElement(
                    element_id=f"paragraph_{i}",
                    element_type=element_type,
                    content=paragraph.text.strip(),
                    metadata={
                        'paragraph_index': i,
                        'style_name': style_info.get('name', ''),
                        'style_type': style_info.get('type', ''),
                        'formatting': formatting,
                        'is_heading': is_heading,
                        'heading_level': style_info.get('heading_level', 0) if is_heading else 0
                    }
                )
                
                elements.append(element)
                self._notify_element_extracted(element)
                
        except Exception as e:
            self.logger.error(f"パラグラフ抽出エラー: {str(e)}")
        
        return elements
    
    def _extract_tables(self, doc: DocxDocument, options: WordParseOptions) -> List[ContentElement]:
        """
        テーブルを抽出
        
        Args:
            doc: Word文書オブジェクト
            options: パースオプション
            
        Returns:
            テーブル要素のリスト
        """
        elements = []
        
        try:
            for i, table in enumerate(doc.tables):
                # テーブルデータを抽出
                table_data = []
                for row_idx, row in enumerate(table.rows):
                    row_data = []
                    for cell_idx, cell in enumerate(row.cells):
                        cell_text = cell.text.strip()
                        row_data.append(cell_text)
                    table_data.append(row_data)
                
                if not table_data or not any(any(cell for cell in row) for row in table_data):
                    continue  # 空のテーブルをスキップ
                
                # テーブル文字列表現を作成
                table_content = self._format_table_as_text(table_data)
                
                # ContentElement作成
                element = ContentElement(
                    element_id=f"table_{i}",
                    element_type=ElementType.TABLE,
                    content=table_content,
                    metadata={
                        'table_index': i,
                        'rows_count': len(table_data),
                        'columns_count': len(table_data[0]) if table_data else 0,
                        'table_data': table_data,
                        'has_header': self._detect_table_header(table_data)
                    }
                )
                
                elements.append(element)
                self._notify_element_extracted(element)
                
        except Exception as e:
            self.logger.error(f"テーブル抽出エラー: {str(e)}")
        
        return elements
    
    def _extract_images(self, doc: DocxDocument, file_path: Path, options: WordParseOptions) -> List[ContentElement]:
        """
        画像を抽出
        
        Args:
            doc: Word文書オブジェクト
            file_path: 文書ファイルパス
            options: パースオプション
            
        Returns:
            画像要素のリスト
        """
        elements = []
        
        try:
            # インライン画像を検索
            image_count = 0
            
            for paragraph in doc.paragraphs:
                for run in paragraph.runs:
                    if run._element.xpath('.//w:drawing'):
                        # 画像を含むランを発見
                        image_info = self._extract_image_from_run(run, image_count, file_path, options)
                        if image_info:
                            element = ContentElement(
                                element_id=f"image_{image_count}",
                                element_type=ElementType.IMAGE,
                                content=image_info['description'],
                                metadata={
                                    'image_index': image_count,
                                    'image_path': image_info.get('path', ''),
                                    'width': image_info.get('width', 0),
                                    'height': image_info.get('height', 0),
                                    'format': image_info.get('format', ''),
                                    'size_bytes': image_info.get('size_bytes', 0)
                                }
                            )
                            
                            elements.append(element)
                            self._notify_element_extracted(element)
                            image_count += 1
            
        except Exception as e:
            self.logger.error(f"画像抽出エラー: {str(e)}")
        
        return elements
    
    def _extract_headers_footers(self, doc: DocxDocument, options: WordParseOptions) -> List[ContentElement]:
        """
        ヘッダー・フッターを抽出
        
        Args:
            doc: Word文書オブジェクト
            options: パースオプション
            
        Returns:
            ヘッダー・フッター要素のリスト
        """
        elements = []
        
        try:
            for section_idx, section in enumerate(doc.sections):
                # ヘッダー処理
                if section.header:
                    header_text = self._extract_header_footer_text(section.header)
                    if header_text.strip():
                        element = ContentElement(
                            element_id=f"header_{section_idx}",
                            element_type=ElementType.HEADER,
                            content=header_text.strip(),
                            metadata={
                                'section_index': section_idx,
                                'header_type': 'default'
                            }
                        )
                        elements.append(element)
                        self._notify_element_extracted(element)
                
                # フッター処理
                if section.footer:
                    footer_text = self._extract_header_footer_text(section.footer)
                    if footer_text.strip():
                        element = ContentElement(
                            element_id=f"footer_{section_idx}",
                            element_type=ElementType.FOOTER,
                            content=footer_text.strip(),
                            metadata={
                                'section_index': section_idx,
                                'footer_type': 'default'
                            }
                        )
                        elements.append(element)
                        self._notify_element_extracted(element)
                        
        except Exception as e:
            self.logger.error(f"ヘッダー・フッター抽出エラー: {str(e)}")
        
        return elements
    
    def _extract_styles(self, doc: DocxDocument) -> List[ContentElement]:
        """
        スタイル情報を抽出
        
        Args:
            doc: Word文書オブジェクト
            
        Returns:
            スタイル要素のリスト
        """
        elements = []
        
        try:
            # 使用されているスタイルを収集
            used_styles = set()
            for paragraph in doc.paragraphs:
                if paragraph.style:
                    used_styles.add(paragraph.style.name)
            
            if used_styles:
                styles_text = "使用されているスタイル:\n" + "\n".join(f"- {style}" for style in sorted(used_styles))
                
                element = ContentElement(
                    element_id="document_styles",
                    element_type=ElementType.METADATA,
                    content=styles_text,
                    metadata={
                        'element_source': 'document_styles',
                        'used_styles': list(used_styles),
                        'styles_count': len(used_styles)
                    }
                )
                
                elements.append(element)
                self._notify_element_extracted(element)
                
        except Exception as e:
            self.logger.error(f"スタイル情報抽出エラー: {str(e)}")
        
        return elements
    
    # === ユーティリティメソッド ===
    
    def _get_paragraph_style(self, paragraph: Paragraph) -> Dict[str, Any]:
        """パラグラフのスタイル情報を取得"""
        style_info = {
            'name': '',
            'type': '',
            'heading_level': 0
        }
        
        try:
            if paragraph.style:
                style_info['name'] = paragraph.style.name
                style_info['type'] = getattr(paragraph.style, 'type', '')
                
                # 見出しレベルを判定
                if 'heading' in paragraph.style.name.lower():
                    # "Heading 1", "見出し 2" などからレベルを抽出
                    level_match = re.search(r'(\d+)', paragraph.style.name)
                    if level_match:
                        style_info['heading_level'] = int(level_match.group(1))
                        
        except Exception as e:
            self.logger.warning(f"スタイル情報取得エラー: {str(e)}")
        
        return style_info
    
    def _is_heading_paragraph(self, paragraph: Paragraph, style_info: Dict[str, Any]) -> bool:
        """パラグラフが見出しかどうかを判定"""
        # スタイル名による判定
        style_name = style_info.get('name', '').lower()
        if any(keyword in style_name for keyword in ['heading', '見出し', 'title', 'タイトル']):
            return True
        
        # フォントサイズと太字による判定
        try:
            if paragraph.runs:
                first_run = paragraph.runs[0]
                if first_run.bold and first_run.font.size:
                    # 14pt以上で太字なら見出しと判定
                    size_pt = first_run.font.size.pt
                    if size_pt >= 14:
                        return True
        except:
            pass
        
        return False
    
    def _extract_paragraph_formatting(self, paragraph: Paragraph) -> Dict[str, Any]:
        """パラグラフの書式情報を抽出"""
        formatting = {}
        
        try:
            # 段落レベルの書式
            if paragraph.alignment is not None:
                formatting['alignment'] = str(paragraph.alignment)
            
            # 文字レベルの書式（最初のランから）
            if paragraph.runs:
                first_run = paragraph.runs[0]
                run_formatting = {}
                
                if first_run.bold is not None:
                    run_formatting['bold'] = first_run.bold
                if first_run.italic is not None:
                    run_formatting['italic'] = first_run.italic
                if first_run.underline is not None:
                    run_formatting['underline'] = str(first_run.underline)
                
                if first_run.font:
                    if first_run.font.name:
                        run_formatting['font_name'] = first_run.font.name
                    if first_run.font.size:
                        run_formatting['font_size'] = first_run.font.size.pt
                    if first_run.font.color and first_run.font.color.rgb:
                        run_formatting['font_color'] = str(first_run.font.color.rgb)
                
                if run_formatting:
                    formatting['text_formatting'] = run_formatting
                    
        except Exception as e:
            self.logger.warning(f"書式情報抽出エラー: {str(e)}")
        
        return formatting
    
    def _format_table_as_text(self, table_data: List[List[str]]) -> str:
        """テーブルデータをテキスト形式にフォーマット"""
        if not table_data:
            return ""
        
        # 列幅を計算
        max_cols = max(len(row) for row in table_data) if table_data else 0
        col_widths = [0] * max_cols
        
        for row in table_data:
            for i, cell in enumerate(row):
                if i < max_cols:
                    col_widths[i] = max(col_widths[i], len(str(cell)))
        
        # テーブルを文字列として構築
        lines = []
        for row_idx, row in enumerate(table_data):
            cells = []
            for col_idx in range(max_cols):
                cell = row[col_idx] if col_idx < len(row) else ""
                cells.append(str(cell).ljust(col_widths[col_idx]))
            lines.append(" | ".join(cells))
            
            # ヘッダー行の後に区切り線を追加
            if row_idx == 0 and len(table_data) > 1:
                separator = " | ".join("-" * width for width in col_widths)
                lines.append(separator)
        
        return "\n".join(lines)
    
    def _detect_table_header(self, table_data: List[List[str]]) -> bool:
        """テーブルにヘッダー行があるかを検出"""
        if len(table_data) < 2:
            return False
        
        # 1行目がすべて非空白で、2行目以降と比較して特徴が異なる場合はヘッダーと判定
        first_row = table_data[0]
        if not all(cell.strip() for cell in first_row):
            return False
        
        # 簡単なヒューリスティック：1行目が短い単語で構成されていればヘッダー
        avg_length_first = sum(len(cell.split()) for cell in first_row) / len(first_row)
        if avg_length_first <= 2:  # 平均2単語以下
            return True
        
        return False
    
    def _extract_image_from_run(self, run, image_index: int, file_path: Path, options: WordParseOptions) -> Optional[Dict[str, Any]]:
        """ランから画像情報を抽出"""
        try:
            # 簡単な画像情報を返す（実際の画像抽出は省略）
            return {
                'description': f'画像 #{image_index + 1} (Word文書内)',
                'path': '',  # 実際の実装では画像を保存してパスを返す
                'width': 0,
                'height': 0,
                'format': 'unknown',
                'size_bytes': 0
            }
        except Exception as e:
            self.logger.warning(f"画像情報抽出エラー: {str(e)}")
            return None
    
    def _extract_header_footer_text(self, header_footer) -> str:
        """ヘッダー・フッターのテキストを抽出"""
        text_parts = []
        
        try:
            for paragraph in header_footer.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text.strip())
        except Exception as e:
            self.logger.warning(f"ヘッダー・フッターテキスト抽出エラー: {str(e)}")
        
        return "\n".join(text_parts)
    
    def _estimate_word_count(self, elements: List[ContentElement]) -> int:
        """要素から単語数を推定"""
        total_words = 0
        
        for element in elements:
            if element.element_type in [ElementType.PARAGRAPH, ElementType.HEADING]:
                # 日本語と英語の両方に対応した単語数カウント
                text = element.content
                # 英語単語数（空白区切り）
                english_words = len(re.findall(r'\b[a-zA-Z]+\b', text))
                # 日本語文字数（ひらがな、カタカナ、漢字）÷2を単語数として近似
                japanese_chars = len(re.findall(r'[ひらがなカタカナ漢字]', text))
                japanese_words = japanese_chars // 2
                
                total_words += english_words + japanese_words
        
        return total_words
    
    # === クラスメソッド ===
    
    @classmethod
    def create_parser(cls) -> 'WordDocumentParser':
        """WordDocumentParserインスタンスを作成"""
        return cls()
    
    @classmethod
    def is_available(cls) -> bool:
        """パーサーが利用可能かチェック"""
        return DOCX_AVAILABLE