"""
PDFDocumentParser - PDF文書パーサー

PyPDF2ライブラリを使用してPDF文書（.pdf）を解析し、
構造化されたContentElementに変換するパーサーです。

依存関係:
- PyPDF2: PDF文書の読み込み
- pymupdf (fitz): 高度なPDF処理 (オプション)

Author: AI Assistant
Created: 2025年9月28日
"""

import logging
import re
from typing import Dict, List, Optional, Tuple, Any, Union
from pathlib import Path
from dataclasses import dataclass
import mimetypes

try:
    import PyPDF2
    PYPDF2_AVAILABLE = True
except ImportError:
    PyPDF2 = None
    PYPDF2_AVAILABLE = False

try:
    import fitz  # pymupdf
    PYMUPDF_AVAILABLE = True
except ImportError:
    fitz = None
    PYMUPDF_AVAILABLE = False

from .base_parser import (
    BaseDocumentParser, SupportedFormat, ParseStatus,
    ParseProgress, ParseResult
)
from ...models.source_document import SourceDocument
from ...models.content_element import ContentElement, ElementType


@dataclass
class PDFParseOptions:
    """PDF パース固有オプション"""
    extract_images: bool = True          # 画像抽出フラグ
    extract_links: bool = True           # リンク抽出フラグ
    extract_bookmarks: bool = True       # ブックマーク抽出フラグ
    extract_annotations: bool = True     # 注釈抽出フラグ
    extract_forms: bool = True           # フォーム抽出フラグ
    use_pymupdf: bool = True            # PyMuPDF使用フラグ（高精度）
    max_pages: int = 1000                # 最大ページ数
    text_extraction_method: str = "layout"  # テキスト抽出方法: "simple", "layout"
    image_output_dir: Optional[str] = None  # 画像出力ディレクトリ
    min_text_length: int = 10            # 最小テキスト長（短すぎるテキストを除外）


class PDFDocumentParser(BaseDocumentParser):
    """
    PDF文書パーサー
    
    .pdf形式のPDF文書を解析し、構造化されたContentElementに変換します。
    """
    
    def __init__(self):
        """PDFDocumentParserを初期化"""
        super().__init__("PDFDocumentParser")
        
        if not PYPDF2_AVAILABLE and not PYMUPDF_AVAILABLE:
            self.logger.error("PyPDF2またはPyMuPDFライブラリがインストールされていません")
            raise ImportError("PyPDF2 or PyMuPDF library is required for PDFDocumentParser")
    
    def get_supported_formats(self) -> List[SupportedFormat]:
        """サポート対象の形式リストを取得"""
        return [SupportedFormat.PDF]
    
    def validate_format(self, file_path: Path) -> Tuple[bool, str]:
        """
        PDF文書形式の妥当性を検証
        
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
            if file_path.suffix.lower() != '.pdf':
                return False, f"PDF形式ではありません: {file_path.suffix}"
            
            # MIMEタイプ確認
            mime_type, _ = mimetypes.guess_type(str(file_path))
            expected_mime = "application/pdf"
            
            if mime_type != expected_mime:
                self.logger.warning(f"MIMEタイプが想定と異なります: {mime_type}")
            
            # PDF読み込み可能か確認
            try:
                if PYMUPDF_AVAILABLE:
                    # PyMuPDFで確認
                    doc = fitz.open(str(file_path))
                    _ = doc.page_count
                    doc.close()
                elif PYPDF2_AVAILABLE:
                    # PyPDF2で確認
                    with open(file_path, 'rb') as file:
                        reader = PyPDF2.PdfReader(file)
                        _ = len(reader.pages)
                
                self.logger.info(f"PDF文書の形式検証成功: {file_path.name}")
                return True, "有効なPDF文書です"
                
            except Exception as e:
                return False, f"PDF文書の読み込みに失敗: {str(e)}"
                
        except Exception as e:
            return False, f"形式検証エラー: {str(e)}"
    
    def parse_document(self, file_path: Path, **options) -> ParseResult:
        """
        PDF文書をパースして構造化データに変換
        
        Args:
            file_path: パース対象ファイルパス
            **options: パーサー固有オプション
            
        Returns:
            パース結果
        """
        result = ParseResult()
        pdf_doc = None
        
        try:
            self._start_parsing()
            
            # オプション設定
            parse_options = PDFParseOptions(**options)
            
            # PDF文書を開く
            self._update_progress(current_step="PDF文書読み込み中", steps_completed=1, total_steps=8)
            
            if parse_options.use_pymupdf and PYMUPDF_AVAILABLE:
                pdf_doc = fitz.open(str(file_path))
                parse_method = "pymupdf"
            elif PYPDF2_AVAILABLE:
                pdf_file = open(file_path, 'rb')
                pdf_doc = PyPDF2.PdfReader(pdf_file)
                parse_method = "pypdf2"
            else:
                raise ImportError("PDF読み込みライブラリが利用できません")
            
            # SourceDocument作成
            source_doc = self._create_source_document(file_path, self._extract_pdf_metadata(pdf_doc, parse_method))
            result.source_document = source_doc
            
            # コンテンツ要素を抽出
            content_elements = []
            
            # 1. PDF文書プロパティ
            self._update_progress(current_step="PDF文書プロパティ抽出中", steps_completed=2)
            pdf_props = self._extract_pdf_properties(pdf_doc, parse_method)
            if pdf_props:
                content_elements.append(pdf_props)
            
            # 2. ブックマーク
            if parse_options.extract_bookmarks:
                self._update_progress(current_step="ブックマーク解析中", steps_completed=3)
                bookmark_elements = self._extract_bookmarks(pdf_doc, parse_method)
                content_elements.extend(bookmark_elements)
            
            # 3. ページ処理
            pages_info = self._get_pages_info(pdf_doc, parse_method)
            total_pages = min(pages_info['page_count'], parse_options.max_pages)
            
            for page_num in range(total_pages):
                self._update_progress(
                    current_step=f"ページ {page_num + 1}/{total_pages} 解析中",
                    steps_completed=4 + (page_num / total_pages) * 3
                )
                
                # ページコンテンツを抽出
                page_elements = self._extract_page_content(pdf_doc, page_num, parse_method, parse_options)
                content_elements.extend(page_elements)
            
            # 4. リンクの抽出
            if parse_options.extract_links:
                self._update_progress(current_step="リンク解析中", steps_completed=7)
                link_elements = self._extract_links(pdf_doc, parse_method, total_pages)
                content_elements.extend(link_elements)
            
            # 5. 結果設定
            self._update_progress(current_step="結果整理中", steps_completed=8)
            result.content_elements = content_elements
            result.success = True
            
            # メタデータ設定
            result.metadata = {
                'parser_name': self.parser_name,
                'parse_method': parse_method,
                'total_pages': pages_info['page_count'],
                'processed_pages': total_pages,
                'total_text_blocks': len([e for e in content_elements if e.element_type == ElementType.PARAGRAPH]),
                'total_images': len([e for e in content_elements if e.element_type == ElementType.IMAGE]),
                'has_bookmarks': any('bookmarks' in e.metadata.get('features', []) 
                                   for e in content_elements),
                'has_links': any('links' in e.metadata.get('features', []) 
                               for e in content_elements),
                'parse_options': parse_options.__dict__
            }
            
            self.logger.info(f"PDF文書パース完了: {len(content_elements)}要素を抽出")
            
        except Exception as e:
            self.logger.error(f"PDF文書パースエラー: {str(e)}")
            result.success = False
            result.errors.append(f"パースエラー: {str(e)}")
        
        finally:
            # リソースを解放
            if pdf_doc:
                if hasattr(pdf_doc, 'close'):
                    pdf_doc.close()
                elif hasattr(pdf_doc, '_objects'):  # PyPDF2
                    if hasattr(pdf_doc, 'stream') and hasattr(pdf_doc.stream, 'close'):
                        pdf_doc.stream.close()
            
            self._complete_parsing(result)
        
        return result
    
    def _extract_pdf_metadata(self, pdf_doc, parse_method: str) -> Dict[str, Any]:
        """
        PDF文書メタデータを抽出
        
        Args:
            pdf_doc: PDF文書オブジェクト
            parse_method: パース方法
            
        Returns:
            メタデータ辞書
        """
        metadata = {}
        
        try:
            if parse_method == "pymupdf":
                # PyMuPDF
                metadata.update({
                    'page_count': pdf_doc.page_count,
                    'needs_pass': pdf_doc.needs_pass,
                    'is_pdf': pdf_doc.is_pdf
                })
                
                # 文書情報
                doc_metadata = pdf_doc.metadata
                if doc_metadata:
                    metadata.update({
                        'title': doc_metadata.get('title', ''),
                        'author': doc_metadata.get('author', ''),
                        'subject': doc_metadata.get('subject', ''),
                        'keywords': doc_metadata.get('keywords', ''),
                        'creator': doc_metadata.get('creator', ''),
                        'producer': doc_metadata.get('producer', ''),
                        'creation_date': str(doc_metadata.get('creationDate', '')),
                        'modification_date': str(doc_metadata.get('modDate', ''))
                    })
                    
            elif parse_method == "pypdf2":
                # PyPDF2
                metadata.update({
                    'page_count': len(pdf_doc.pages)
                })
                
                # 文書情報
                if hasattr(pdf_doc, 'metadata') and pdf_doc.metadata:
                    doc_info = pdf_doc.metadata
                    metadata.update({
                        'title': doc_info.get('/Title', ''),
                        'author': doc_info.get('/Author', ''),
                        'subject': doc_info.get('/Subject', ''),
                        'keywords': doc_info.get('/Keywords', ''),
                        'creator': doc_info.get('/Creator', ''),
                        'producer': doc_info.get('/Producer', ''),
                        'creation_date': str(doc_info.get('/CreationDate', '')),
                        'modification_date': str(doc_info.get('/ModDate', ''))
                    })
            
        except Exception as e:
            self.logger.warning(f"PDFメタデータ抽出エラー: {str(e)}")
        
        return metadata
    
    def _extract_pdf_properties(self, pdf_doc, parse_method: str) -> Optional[ContentElement]:
        """
        PDF文書プロパティをContentElementとして抽出
        
        Args:
            pdf_doc: PDF文書オブジェクト
            parse_method: パース方法
            
        Returns:
            PDF文書プロパティ要素
        """
        try:
            property_text = []
            
            # ページ数
            if parse_method == "pymupdf":
                page_count = pdf_doc.page_count
            else:  # pypdf2
                page_count = len(pdf_doc.pages)
                
            property_text.append(f"ページ数: {page_count}")
            
            # メタデータ
            metadata_dict = self._extract_pdf_metadata(pdf_doc, parse_method)
            
            if metadata_dict.get('title'):
                property_text.append(f"タイトル: {metadata_dict['title']}")
            if metadata_dict.get('author'):
                property_text.append(f"作成者: {metadata_dict['author']}")
            if metadata_dict.get('subject'):
                property_text.append(f"件名: {metadata_dict['subject']}")
            if metadata_dict.get('creator'):
                property_text.append(f"作成アプリケーション: {metadata_dict['creator']}")
                
            if not property_text:
                return None
            
            return ContentElement.create_metadata(
                content="\n".join(property_text),
                metadata={
                    'element_source': 'pdf_properties',
                    'page_count': page_count,
                    'parse_method': parse_method,
                    'pdf_metadata': metadata_dict
                }
            )
            
        except Exception as e:
            self.logger.warning(f"PDF文書プロパティ抽出エラー: {str(e)}")
            return None
    
    def _extract_bookmarks(self, pdf_doc, parse_method: str) -> List[ContentElement]:
        """ブックマークを抽出"""
        elements = []
        
        try:
            bookmarks = []
            
            if parse_method == "pymupdf":
                # PyMuPDF
                toc = pdf_doc.get_toc()
                for item in toc:
                    level, title, page_num = item
                    bookmarks.append({
                        'level': level,
                        'title': title,
                        'page': page_num
                    })
                    
            elif parse_method == "pypdf2":
                # PyPDF2
                if hasattr(pdf_doc, 'outline') and pdf_doc.outline:
                    bookmarks = self._parse_pypdf2_outline(pdf_doc.outline)
            
            if bookmarks:
                bookmark_text = []
                for bookmark in bookmarks:
                    indent = "  " * (bookmark.get('level', 1) - 1)
                    title = bookmark.get('title', '')
                    page = bookmark.get('page', '')
                    bookmark_text.append(f"{indent}{title} (ページ {page})")
                
                element = ContentElement(
                    element_id="pdf_bookmarks",
                    element_type=ElementType.METADATA,
                    content="\n".join(bookmark_text),
                    metadata={
                        'element_source': 'bookmarks',
                        'bookmarks_count': len(bookmarks),
                        'bookmarks': bookmarks,
                        'features': ['bookmarks']
                    }
                )
                
                elements.append(element)
                self._notify_element_extracted(element)
                
        except Exception as e:
            self.logger.error(f"ブックマーク抽出エラー: {str(e)}")
        
        return elements
    
    def _get_pages_info(self, pdf_doc, parse_method: str) -> Dict[str, Any]:
        """ページ情報を取得"""
        if parse_method == "pymupdf":
            return {'page_count': pdf_doc.page_count}
        else:  # pypdf2
            return {'page_count': len(pdf_doc.pages)}
    
    def _extract_page_content(self, pdf_doc, page_num: int, parse_method: str, options: PDFParseOptions) -> List[ContentElement]:
        """
        ページコンテンツを抽出
        
        Args:
            pdf_doc: PDF文書オブジェクト
            page_num: ページ番号（0ベース）
            parse_method: パース方法
            options: パースオプション
            
        Returns:
            ページコンテンツ要素のリスト
        """
        elements = []
        
        try:
            # ページヘッダー
            page_element = self._create_page_element(page_num)
            if page_element:
                elements.append(page_element)
            
            # テキスト抽出
            text_elements = self._extract_page_text(pdf_doc, page_num, parse_method, options)
            elements.extend(text_elements)
            
            # 画像抽出
            if options.extract_images:
                image_elements = self._extract_page_images(pdf_doc, page_num, parse_method, options)
                elements.extend(image_elements)
            
            # 注釈抽出
            if options.extract_annotations:
                annotation_elements = self._extract_page_annotations(pdf_doc, page_num, parse_method)
                elements.extend(annotation_elements)
            
        except Exception as e:
            self.logger.error(f"ページコンテンツ抽出エラー (ページ {page_num + 1}): {str(e)}")
        
        return elements
    
    def _create_page_element(self, page_num: int) -> ContentElement:
        """ページヘッダー要素を作成"""
        return ContentElement(
            element_id=f"page_{page_num}",
            element_type=ElementType.HEADING,
            content=f"ページ {page_num + 1}",
            metadata={
                'page_number': page_num + 1,
                'page_index': page_num,
                'element_source': 'page_header',
                'heading_level': 2
            }
        )
    
    def _extract_page_text(self, pdf_doc, page_num: int, parse_method: str, options: PDFParseOptions) -> List[ContentElement]:
        """ページからテキストを抽出"""
        elements = []
        
        try:
            text_content = ""
            
            if parse_method == "pymupdf":
                # PyMuPDF
                page = pdf_doc.load_page(page_num)
                if options.text_extraction_method == "layout":
                    # レイアウト保持抽出
                    text_content = page.get_text("text")
                else:
                    # シンプル抽出
                    text_content = page.get_text()
                    
            elif parse_method == "pypdf2":
                # PyPDF2
                page = pdf_doc.pages[page_num]
                text_content = page.extract_text()
            
            # テキストを段落に分割
            if text_content and len(text_content.strip()) >= options.min_text_length:
                paragraphs = self._split_text_to_paragraphs(text_content)
                
                for para_idx, paragraph in enumerate(paragraphs):
                    if len(paragraph.strip()) >= options.min_text_length:
                        element = ContentElement(
                            element_id=f"page_{page_num}_text_{para_idx}",
                            element_type=ElementType.PARAGRAPH,
                            content=paragraph.strip(),
                            metadata={
                                'page_number': page_num + 1,
                                'page_index': page_num,
                                'paragraph_index': para_idx,
                                'element_source': 'page_text',
                                'extraction_method': options.text_extraction_method
                            }
                        )
                        
                        elements.append(element)
                        self._notify_element_extracted(element)
                        
        except Exception as e:
            self.logger.error(f"ページテキスト抽出エラー: {str(e)}")
        
        return elements
    
    def _extract_page_images(self, pdf_doc, page_num: int, parse_method: str, options: PDFParseOptions) -> List[ContentElement]:
        """ページから画像を抽出"""
        elements = []
        
        try:
            if parse_method == "pymupdf":
                # PyMuPDF
                page = pdf_doc.load_page(page_num)
                image_list = page.get_images()
                
                for img_idx, img in enumerate(image_list):
                    image_info = self._analyze_pdf_image(img, img_idx, page_num)
                    
                    element = ContentElement(
                        element_id=f"page_{page_num}_image_{img_idx}",
                        element_type=ElementType.IMAGE,
                        content=image_info['description'],
                        metadata={
                            'page_number': page_num + 1,
                            'page_index': page_num,
                            'image_index': img_idx,
                            'element_source': 'page_image',
                            'width': image_info.get('width', 0),
                            'height': image_info.get('height', 0),
                            'format': image_info.get('format', 'unknown')
                        }
                    )
                    
                    elements.append(element)
                    self._notify_element_extracted(element)
                    
        except Exception as e:
            self.logger.error(f"画像抽出エラー: {str(e)}")
        
        return elements
    
    def _extract_page_annotations(self, pdf_doc, page_num: int, parse_method: str) -> List[ContentElement]:
        """ページから注釈を抽出"""
        elements = []
        
        try:
            if parse_method == "pymupdf":
                # PyMuPDF
                page = pdf_doc.load_page(page_num)
                annotations = page.annots()
                
                annot_count = 0
                for annot in annotations:
                    annot_info = annot.info
                    content = annot_info.get('content', '')
                    
                    if content.strip():
                        element = ContentElement(
                            element_id=f"page_{page_num}_annotation_{annot_count}",
                            element_type=ElementType.METADATA,
                            content=content.strip(),
                            metadata={
                                'page_number': page_num + 1,
                                'page_index': page_num,
                                'annotation_index': annot_count,
                                'element_source': 'page_annotation',
                                'annotation_type': annot_info.get('type', 'unknown'),
                                'features': ['annotations']
                            }
                        )
                        
                        elements.append(element)
                        self._notify_element_extracted(element)
                        annot_count += 1
                        
        except Exception as e:
            self.logger.error(f"注釈抽出エラー: {str(e)}")
        
        return elements
    
    def _extract_links(self, pdf_doc, parse_method: str, total_pages: int) -> List[ContentElement]:
        """リンクを抽出"""
        elements = []
        
        try:
            if parse_method == "pymupdf":
                all_links = []
                
                for page_num in range(total_pages):
                    page = pdf_doc.load_page(page_num)
                    links = page.get_links()
                    
                    for link in links:
                        link_info = {
                            'page': page_num + 1,
                            'uri': link.get('uri', ''),
                            'type': link.get('kind', ''),
                            'rect': link.get('from', {})
                        }
                        all_links.append(link_info)
                
                if all_links:
                    link_text = []
                    for link in all_links:
                        uri = link.get('uri', '')
                        page = link.get('page', '')
                        link_text.append(f"ページ {page}: {uri}")
                    
                    element = ContentElement(
                        element_id="pdf_links",
                        element_type=ElementType.METADATA,
                        content="\n".join(link_text),
                        metadata={
                            'element_source': 'pdf_links',
                            'links_count': len(all_links),
                            'links': all_links,
                            'features': ['links']
                        }
                    )
                    
                    elements.append(element)
                    self._notify_element_extracted(element)
                    
        except Exception as e:
            self.logger.error(f"リンク抽出エラー: {str(e)}")
        
        return elements
    
    # === ユーティリティメソッド ===
    
    def _parse_pypdf2_outline(self, outline, level: int = 1) -> List[Dict[str, Any]]:
        """PyPDF2のアウトラインを解析"""
        bookmarks = []
        
        try:
            for item in outline:
                if hasattr(item, 'title'):
                    # 通常のブックマーク項目
                    bookmark = {
                        'level': level,
                        'title': str(item.title),
                        'page': self._get_pypdf2_page_number(item)
                    }
                    bookmarks.append(bookmark)
                elif isinstance(item, list):
                    # ネストしたブックマーク
                    nested_bookmarks = self._parse_pypdf2_outline(item, level + 1)
                    bookmarks.extend(nested_bookmarks)
                    
        except Exception as e:
            self.logger.warning(f"PyPDF2アウトライン解析エラー: {str(e)}")
        
        return bookmarks
    
    def _get_pypdf2_page_number(self, bookmark) -> str:
        """PyPDF2ブックマークからページ番号を取得"""
        try:
            if hasattr(bookmark, 'page'):
                page = bookmark.page
                if hasattr(page, 'idnum'):
                    return str(page.idnum + 1)
            return "不明"
        except Exception:
            return "不明"
    
    def _split_text_to_paragraphs(self, text: str) -> List[str]:
        """テキストを段落に分割"""
        # 改行で分割し、空行で段落を区切る
        lines = text.split('\n')
        paragraphs = []
        current_paragraph = []
        
        for line in lines:
            line = line.strip()
            if line:
                current_paragraph.append(line)
            else:
                if current_paragraph:
                    paragraphs.append(' '.join(current_paragraph))
                    current_paragraph = []
        
        # 最後の段落を追加
        if current_paragraph:
            paragraphs.append(' '.join(current_paragraph))
        
        return paragraphs
    
    def _analyze_pdf_image(self, img_info, img_index: int, page_num: int) -> Dict[str, Any]:
        """PDF画像情報を解析"""
        try:
            image_data = {
                'description': f'画像 #{img_index + 1} (ページ {page_num + 1})',
                'width': 0,
                'height': 0,
                'format': 'unknown'
            }
            
            if isinstance(img_info, (list, tuple)) and len(img_info) >= 7:
                # PyMuPDF image info format
                image_data.update({
                    'width': img_info[2] if len(img_info) > 2 else 0,
                    'height': img_info[3] if len(img_info) > 3 else 0,
                    'format': img_info[8] if len(img_info) > 8 else 'unknown'
                })
            
            return image_data
            
        except Exception as e:
            self.logger.warning(f"PDF画像解析エラー: {str(e)}")
            return {
                'description': f'画像 #{img_index + 1}',
                'width': 0,
                'height': 0,
                'format': 'unknown'
            }
    
    # === クラスメソッド ===
    
    @classmethod
    def create_parser(cls) -> 'PDFDocumentParser':
        """PDFDocumentParserインスタンスを作成"""
        return cls()
    
    @classmethod
    def is_available(cls) -> bool:
        """パーサーが利用可能かチェック"""
        return PYPDF2_AVAILABLE or PYMUPDF_AVAILABLE
    
    @classmethod
    def get_available_libraries(cls) -> Dict[str, bool]:
        """利用可能なライブラリを確認"""
        return {
            'PyPDF2': PYPDF2_AVAILABLE,
            'PyMuPDF': PYMUPDF_AVAILABLE
        }