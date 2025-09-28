"""
PowerPointParser - Microsoft PowerPoint文書パーサー

python-pptxライブラリを使用してPowerPoint文書（.pptx）を解析し、
構造化されたContentElementに変換するパーサーです。

依存関係:
- python-pptx: PowerPoint文書の読み込み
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
    from pptx import Presentation
    from pptx.presentation import Presentation as PresentationClass
    from pptx.slide import Slide as SlideType
    from pptx.shapes.base import BaseShape
    from pptx.shapes.picture import Picture
    from pptx.shapes.group import GroupShape
    from pptx.shapes.connector import Connector
    from pptx.shapes.autoshape import Shape
    from pptx.text.text import TextFrame
    PPTX_AVAILABLE = True
except ImportError:
    PPTX_AVAILABLE = False
    # 型ヒント用のダミークラス
    SlideType = object
    Presentation = type(None)
    PresentationClass = object
    Slide = object

from .base_parser import (
    BaseDocumentParser, SupportedFormat, ParseStatus,
    ParseProgress, ParseResult
)
from ...models.source_document import SourceDocument
from ...models.content_element import ContentElement, ElementType


@dataclass
class PowerPointParseOptions:
    """PowerPoint パース固有オプション"""
    extract_images: bool = True          # 画像抽出フラグ
    extract_shapes: bool = True          # 図形抽出フラグ
    extract_notes: bool = True           # ノート抽出フラグ
    extract_comments: bool = True        # コメント抽出フラグ
    extract_animations: bool = False     # アニメーション情報抽出フラグ
    include_slide_layouts: bool = True   # スライドレイアウト情報フラグ
    max_slides: int = 1000               # 最大スライド数
    image_output_dir: Optional[str] = None  # 画像出力ディレクトリ
    extract_master_slides: bool = False  # マスタースライド抽出フラグ


class PowerPointParser(BaseDocumentParser):
    """
    Microsoft PowerPoint文書パーサー
    
    .pptx形式のPowerPoint文書を解析し、構造化されたContentElementに変換します。
    """
    
    def __init__(self):
        """PowerPointParserを初期化"""
        super().__init__("PowerPointParser")
        
        if not PPTX_AVAILABLE:
            self.logger.error("python-pptxライブラリがインストールされていません")
            raise ImportError("python-pptx library is required for PowerPointParser")
    
    def get_supported_formats(self) -> List[SupportedFormat]:
        """サポート対象の形式リストを取得"""
        return [SupportedFormat.PPTX]
    
    def validate_format(self, file_path: Path) -> Tuple[bool, str]:
        """
        PowerPoint文書形式の妥当性を検証
        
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
            if file_path.suffix.lower() != '.pptx':
                return False, f"PowerPoint形式ではありません: {file_path.suffix}"
            
            # MIMEタイプ確認
            mime_type, _ = mimetypes.guess_type(str(file_path))
            expected_mime = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
            
            if mime_type != expected_mime:
                self.logger.warning(f"MIMEタイプが想定と異なります: {mime_type}")
            
            # python-pptxで読み込み可能か確認
            try:
                if not PPTX_AVAILABLE:
                    return False, "python-pptxライブラリがインストールされていません"
                
                from pptx import Presentation as PptxPresentation
                prs = PptxPresentation(str(file_path))
                # 基本情報を取得してみる
                _ = len(prs.slides)
                self.logger.info(f"PowerPoint文書の形式検証成功: {file_path.name}")
                return True, "有効なPowerPoint文書です"
                
            except Exception as e:
                return False, f"PowerPoint文書の読み込みに失敗: {str(e)}"
                
        except Exception as e:
            return False, f"形式検証エラー: {str(e)}"
    
    def parse_document(self, file_path: Path, **options) -> ParseResult:
        """
        PowerPoint文書をパースして構造化データに変換
        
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
            parse_options = PowerPointParseOptions(**options)
            
            # PowerPoint文書を開く
            self._update_progress(current_step="PowerPoint文書読み込み中", steps_completed=1, total_steps=8)
            
            # PowerPoint文書を読み込み
            if not PPTX_AVAILABLE:
                raise ImportError("python-pptxライブラリがインストールされていません")
                
            from pptx import Presentation as PptxPresentation
            prs = PptxPresentation(str(file_path))
            
            # SourceDocument作成
            source_doc = self._create_source_document(file_path, self._extract_presentation_metadata(prs))
            result.source_document = source_doc
            
            # コンテンツ要素を抽出
            content_elements = []
            
            # 1. プレゼンテーションプロパティ
            self._update_progress(current_step="プレゼンテーションプロパティ抽出中", steps_completed=2)
            prs_props = self._extract_presentation_properties(prs)
            if prs_props:
                content_elements.append(prs_props)
            
            # 2. スライド情報概要
            self._update_progress(current_step="スライド情報解析中", steps_completed=3)
            slides_info = self._extract_slides_info(prs, parse_options)
            if slides_info:
                content_elements.append(slides_info)
            
            # 3. 各スライドの処理
            target_slides = self._get_target_slides(prs, parse_options)
            total_slides = len(target_slides)
            
            for slide_idx, slide in enumerate(target_slides):
                self._update_progress(
                    current_step=f"スライド {slide_idx + 1}/{total_slides} 解析中",
                    steps_completed=4 + (slide_idx / total_slides) * 3
                )
                
                # スライドコンテンツを抽出
                slide_elements = self._extract_slide_content(slide, slide_idx, parse_options)
                content_elements.extend(slide_elements)
            
            # 4. マスタースライドの処理
            if parse_options.extract_master_slides:
                self._update_progress(current_step="マスタースライド解析中", steps_completed=7)
                master_elements = self._extract_master_slides(prs)
                content_elements.extend(master_elements)
            
            # 5. 結果設定
            self._update_progress(current_step="結果整理中", steps_completed=8)
            result.content_elements = content_elements
            result.success = True
            
            # メタデータ設定
            result.metadata = {
                'parser_name': self.parser_name,
                'total_slides': len(prs.slides),
                'processed_slides': len(target_slides),
                'total_images': len([e for e in content_elements if e.element_type == ElementType.IMAGE]),
                'total_shapes': len([e for e in content_elements if e.element_type == ElementType.DIAGRAM]),
                'has_notes': any('notes' in e.metadata.get('features', []) 
                               for e in content_elements),
                'has_animations': any('animations' in e.metadata.get('features', []) 
                                    for e in content_elements),
                'parse_options': parse_options.__dict__
            }
            
            self.logger.info(f"PowerPoint文書パース完了: {len(content_elements)}要素を抽出")
            
        except Exception as e:
            self.logger.error(f"PowerPoint文書パースエラー: {str(e)}")
            result.success = False
            result.errors.append(f"パースエラー: {str(e)}")
        
        finally:
            self._complete_parsing(result)
        
        return result
    
    def _extract_presentation_metadata(self, prs: Any) -> Dict[str, Any]:
        """
        プレゼンテーションメタデータを抽出
        
        Args:
            prs: PowerPointプレゼンテーションオブジェクト
            
        Returns:
            メタデータ辞書
        """
        metadata = {}
        
        try:
            # 基本情報
            metadata.update({
                'slides_count': len(prs.slides),
                'slide_width': getattr(prs.slide_width, 'inches', 0) if hasattr(prs, 'slide_width') else 0,
                'slide_height': getattr(prs.slide_height, 'inches', 0) if hasattr(prs, 'slide_height') else 0
            })
            
            # プロパティ情報
            if hasattr(prs, 'core_properties'):
                core_props = prs.core_properties
                metadata.update({
                    'title': getattr(core_props, 'title', ''),
                    'author': getattr(core_props, 'author', ''),
                    'subject': getattr(core_props, 'subject', ''),
                    'keywords': getattr(core_props, 'keywords', ''),
                    'comments': getattr(core_props, 'comments', ''),
                    'last_modified_by': getattr(core_props, 'last_modified_by', ''),
                    'created': str(getattr(core_props, 'created', '')),
                    'modified': str(getattr(core_props, 'modified', '')),
                    'category': getattr(core_props, 'category', '')
                })
            
        except Exception as e:
            self.logger.warning(f"プレゼンテーションメタデータ抽出エラー: {str(e)}")
        
        return metadata
    
    def _extract_presentation_properties(self, prs: Any) -> Optional[ContentElement]:
        """
        プレゼンテーションプロパティをContentElementとして抽出
        
        Args:
            prs: PowerPointプレゼンテーションオブジェクト
            
        Returns:
            プレゼンテーションプロパティ要素
        """
        try:
            property_text = []
            
            # 基本情報
            property_text.append(f"スライド数: {len(prs.slides)}")
            
            if hasattr(prs, 'slide_width') and hasattr(prs, 'slide_height'):
                width = getattr(prs.slide_width, 'inches', 0)
                height = getattr(prs.slide_height, 'inches', 0)
                property_text.append(f"スライドサイズ: {width:.1f}\" × {height:.1f}\"")
            
            # プロパティ情報
            if hasattr(prs, 'core_properties'):
                props = prs.core_properties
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
            
            return ContentElement(
                element_id="presentation_properties",
                element_type=ElementType.TEXT,
                content_text="\n".join(property_text),
                metadata={
                    'element_source': 'presentation_properties',
                    'slides_count': len(prs.slides),
                    'slide_dimensions': {
                        'width': getattr(prs.slide_width, 'inches', 0) if hasattr(prs, 'slide_width') else 0,
                        'height': getattr(prs.slide_height, 'inches', 0) if hasattr(prs, 'slide_height') else 0
                    },
                    'font_style': 'normal',
                    'formatting': {},
                    'hierarchy_level': 0
                }
            )
            
        except Exception as e:
            self.logger.warning(f"プレゼンテーションプロパティ抽出エラー: {str(e)}")
            return None
    
    def _extract_slides_info(self, prs: Any, options: PowerPointParseOptions) -> Optional[ContentElement]:
        """
        スライド一覧情報を抽出
        
        Args:
            prs: PowerPointプレゼンテーションオブジェクト
            options: パースオプション
            
        Returns:
            スライド情報要素
        """
        try:
            slides_info = []
            
            for slide_idx, slide in enumerate(prs.slides):
                slide_info = f"スライド {slide_idx + 1}"
                
                # スライドレイアウト情報
                if hasattr(slide, 'slide_layout') and options.include_slide_layouts:
                    layout = slide.slide_layout
                    if hasattr(layout, 'name'):
                        slide_info += f" (レイアウト: {layout.name})"
                
                # 図形数
                shapes_count = len(slide.shapes) if hasattr(slide, 'shapes') else 0
                slide_info += f" - 図形数: {shapes_count}"
                
                # ノート有無
                if hasattr(slide, 'notes_slide') and slide.notes_slide:
                    if hasattr(slide.notes_slide, 'notes_text_frame'):
                        notes_text = slide.notes_slide.notes_text_frame.text
                        if notes_text.strip():
                            slide_info += " [ノートあり]"
                
                slides_info.append(slide_info)
            
            if not slides_info:
                return None
            
            return ContentElement(
                element_id="slides_information",
                element_type=ElementType.TEXT,
                content_text="\n".join(slides_info),
                metadata={
                    'element_source': 'slides_information',
                    'total_slides': len(prs.slides),
                    'slides_details': [
                        {
                            'slide_number': idx + 1,
                            'layout_name': getattr(slide.slide_layout, 'name', '') if hasattr(slide, 'slide_layout') else '',
                            'shapes_count': len(slide.shapes) if hasattr(slide, 'shapes') else 0,
                            'has_notes': bool(
                                hasattr(slide, 'notes_slide') and 
                                slide.notes_slide and
                                hasattr(slide.notes_slide, 'notes_text_frame') and
                                slide.notes_slide.notes_text_frame.text.strip()
                            )
                        }
                        for idx, slide in enumerate(prs.slides)
                    ],
                    'font_style': 'normal',
                    'formatting': {},
                    'hierarchy_level': 0
                }
            )
            
        except Exception as e:
            self.logger.warning(f"スライド情報抽出エラー: {str(e)}")
            return None
    
    def _get_target_slides(self, prs: Any, options: PowerPointParseOptions) -> List[Any]:
        """
        処理対象スライドを取得
        
        Args:
            prs: PowerPointプレゼンテーションオブジェクト
            options: パースオプション
            
        Returns:
            処理対象スライドのリスト
        """
        slides = list(prs.slides)
        
        # 最大スライド数で制限
        if options.max_slides > 0:
            slides = slides[:options.max_slides]
        
        return slides
    
    def _extract_slide_content(self, slide: Any, slide_index: int, options: PowerPointParseOptions) -> List[ContentElement]:
        """
        スライドコンテンツを抽出
        
        Args:
            slide: スライドオブジェクト
            slide_index: スライドインデックス
            options: パースオプション
            
        Returns:
            スライドコンテンツ要素のリスト
        """
        elements = []
        
        try:
            # スライドヘッダー
            slide_element = self._create_slide_element(slide, slide_index)
            if slide_element:
                elements.append(slide_element)
            
            # テキストシェイプの抽出
            text_elements = self._extract_text_shapes(slide, slide_index)
            elements.extend(text_elements)
            
            # 画像の抽出
            if options.extract_images:
                image_elements = self._extract_images(slide, slide_index, options)
                elements.extend(image_elements)
            
            # 図形の抽出
            if options.extract_shapes:
                shape_elements = self._extract_shapes(slide, slide_index)
                elements.extend(shape_elements)
            
            # ノートの抽出
            if options.extract_notes:
                notes_element = self._extract_slide_notes(slide, slide_index)
                if notes_element:
                    elements.append(notes_element)
            
        except Exception as e:
            self.logger.error(f"スライドコンテンツ抽出エラー (スライド {slide_index + 1}): {str(e)}")
        
        return elements
    
    def _create_slide_element(self, slide: Any, slide_index: int) -> Optional[ContentElement]:
        """スライドヘッダー要素を作成"""
        try:
            content = f"スライド {slide_index + 1}"
            
            # レイアウト情報
            if hasattr(slide, 'slide_layout'):
                layout = slide.slide_layout
                if hasattr(layout, 'name'):
                    content += f"\nレイアウト: {layout.name}"
            
            # 図形数
            shapes_count = len(slide.shapes) if hasattr(slide, 'shapes') else 0
            content += f"\n図形数: {shapes_count}"
            
            return ContentElement(
                element_id=f"slide_{slide_index}",
                element_type=ElementType.TEXT,
                content_text=content,
                metadata={
                    'slide_number': slide_index + 1,
                    'slide_index': slide_index,
                    'layout_name': getattr(slide.slide_layout, 'name', '') if hasattr(slide, 'slide_layout') else '',
                    'shapes_count': shapes_count,
                    'element_source': 'slide_header',
                    'heading_level': 2
                }
            )
            
        except Exception as e:
            self.logger.warning(f"スライド要素作成エラー: {str(e)}")
            return None
    
    def _extract_text_shapes(self, slide: Any, slide_index: int) -> List[ContentElement]:
        """テキストシェイプを抽出"""
        elements = []
        text_count = 0
        
        try:
            for shape in slide.shapes:
                if hasattr(shape, 'has_text_frame') and shape.has_text_frame:
                    text_frame = shape.text_frame
                    if text_frame and text_frame.text.strip():
                        # テキストタイプを判定
                        text_content = text_frame.text.strip()
                        is_title = self._is_title_shape(shape, text_content)
                        
                        element_type = ElementType.TEXT
                        hierarchy_level = 1 if is_title else 2
                        
                        element = ContentElement(
                            element_id=f"slide_{slide_index}_text_{text_count}",
                            element_type=element_type,
                            content_text=text_content,
                            metadata={
                                'slide_number': slide_index + 1,
                                'slide_index': slide_index,
                                'text_index': text_count,
                                'is_title': is_title,
                                'shape_type': getattr(shape, 'shape_type', 'unknown'),
                                'element_source': 'text_shape',
                                'heading_level': 3 if is_title else 0
                            }
                        )
                        
                        elements.append(element)
                        self._notify_element_extracted(element)
                        text_count += 1
                        
        except Exception as e:
            self.logger.error(f"テキストシェイプ抽出エラー: {str(e)}")
        
        return elements
    
    def _extract_images(self, slide: Any, slide_index: int, options: PowerPointParseOptions) -> List[ContentElement]:
        """画像を抽出"""
        elements = []
        image_count = 0
        
        try:
            for shape in slide.shapes:
                if hasattr(shape, 'shape_type'):
                    # 画像シェイプを検出
                    if 'PICTURE' in str(shape.shape_type):
                        image_info = self._analyze_image_shape(shape, image_count)
                        
                        element = ContentElement(
                            element_id=f"slide_{slide_index}_image_{image_count}",
                            element_type=ElementType.IMAGE,
                            content_text=image_info['description'],
                            metadata={
                                'slide_number': slide_index + 1,
                                'slide_index': slide_index,
                                'image_index': image_count,
                                'element_source': 'image_shape',
                                'width': image_info.get('width', 0),
                                'height': image_info.get('height', 0),
                                'format': image_info.get('format', 'unknown')
                            }
                        )
                        
                        elements.append(element)
                        self._notify_element_extracted(element)
                        image_count += 1
                        
        except Exception as e:
            self.logger.error(f"画像抽出エラー: {str(e)}")
        
        return elements
    
    def _extract_shapes(self, slide: Any, slide_index: int) -> List[ContentElement]:
        """図形を抽出"""
        elements = []
        shape_count = 0
        
        try:
            for shape in slide.shapes:
                if hasattr(shape, 'shape_type'):
                    shape_type_str = str(shape.shape_type)
                    
                    # テキストや画像以外の図形
                    if not ('TEXT' in shape_type_str or 'PICTURE' in shape_type_str):
                        shape_info = self._analyze_shape(shape, shape_count)
                        
                        if shape_info:
                            element = ContentElement(
                                element_id=f"slide_{slide_index}_shape_{shape_count}",
                                element_type=ElementType.DIAGRAM,
                                content_text=shape_info['description'],
                                metadata={
                                    'slide_number': slide_index + 1,
                                    'slide_index': slide_index,
                                    'shape_index': shape_count,
                                    'element_source': 'shape',
                                    'shape_type': shape_info.get('type', 'unknown'),
                                    'width': shape_info.get('width', 0),
                                    'height': shape_info.get('height', 0)
                                }
                            )
                            
                            elements.append(element)
                            self._notify_element_extracted(element)
                            shape_count += 1
                        
        except Exception as e:
            self.logger.error(f"図形抽出エラー: {str(e)}")
        
        return elements
    
    def _extract_slide_notes(self, slide: Any, slide_index: int) -> Optional[ContentElement]:
        """スライドノートを抽出"""
        try:
            if hasattr(slide, 'notes_slide') and slide.notes_slide:
                notes_slide = slide.notes_slide
                if hasattr(notes_slide, 'notes_text_frame'):
                    notes_text = notes_slide.notes_text_frame.text
                    if notes_text.strip():
                        return ContentElement(
                            element_id=f"slide_{slide_index}_notes",
                            element_type=ElementType.TEXT,
                            content_text=notes_text.strip(),
                            metadata={
                                'slide_number': slide_index + 1,
                                'slide_index': slide_index,
                                'element_source': 'slide_notes',
                                'features': ['notes']
                            }
                        )
                        
        except Exception as e:
            self.logger.error(f"スライドノート抽出エラー: {str(e)}")
        
        return None
    
    def _extract_master_slides(self, prs: Any) -> List[ContentElement]:
        """マスタースライドを抽出"""
        elements = []
        
        try:
            if hasattr(prs, 'slide_masters'):
                for master_idx, master in enumerate(prs.slide_masters):
                    master_info = f"マスタースライド {master_idx + 1}"
                    
                    if hasattr(master, 'name'):
                        master_info += f": {master.name}"
                    
                    element = ContentElement(
                        element_id=f"master_{master_idx}",
                        element_type=ElementType.TEXT,
                        content_text=master_info,
                        metadata={
                            'master_index': master_idx,
                            'element_source': 'master_slide'
                        }
                    )
                    
                    elements.append(element)
                    self._notify_element_extracted(element)
                    
        except Exception as e:
            self.logger.error(f"マスタースライド抽出エラー: {str(e)}")
        
        return elements
    
    # === ユーティリティメソッド ===
    
    def _is_title_shape(self, shape, text_content: str) -> bool:
        """シェイプがタイトルかどうかを判定"""
        try:
            # シェイプタイプによる判定
            if hasattr(shape, 'shape_type'):
                shape_type_str = str(shape.shape_type)
                if 'TITLE' in shape_type_str:
                    return True
            
            # テキスト内容による判定
            if len(text_content) < 100 and '\n' not in text_content:
                # 短いテキストで改行がない場合はタイトルの可能性
                return True
                
        except Exception:
            pass
        
        return False
    
    def _analyze_image_shape(self, shape, image_index: int) -> Dict[str, Any]:
        """画像シェイプを解析"""
        try:
            image_info = {
                'description': f'画像 #{image_index + 1} (PowerPoint内)',
                'width': 0,
                'height': 0,
                'format': 'unknown'
            }
            
            # サイズ情報
            if hasattr(shape, 'width') and hasattr(shape, 'height'):
                image_info['width'] = getattr(shape.width, 'inches', 0)
                image_info['height'] = getattr(shape.height, 'inches', 0)
            
            # 実際の画像処理（省略）
            # 実装時は shape.image.blob から画像データを抽出
            
            return image_info
            
        except Exception as e:
            self.logger.warning(f"画像シェイプ解析エラー: {str(e)}")
            return {
                'description': f'画像 #{image_index + 1}',
                'width': 0,
                'height': 0,
                'format': 'unknown'
            }
    
    def _analyze_shape(self, shape, shape_index: int) -> Optional[Dict[str, Any]]:
        """図形を解析"""
        try:
            shape_info = {
                'description': f'図形 #{shape_index + 1}',
                'type': 'unknown',
                'width': 0,
                'height': 0
            }
            
            # シェイプタイプ
            if hasattr(shape, 'shape_type'):
                shape_type_str = str(shape.shape_type)
                shape_info['type'] = shape_type_str.split('.')[-1] if '.' in shape_type_str else shape_type_str
                shape_info['description'] = f'図形: {shape_info["type"]} #{shape_index + 1}'
            
            # サイズ情報
            if hasattr(shape, 'width') and hasattr(shape, 'height'):
                shape_info['width'] = getattr(shape.width, 'inches', 0)
                shape_info['height'] = getattr(shape.height, 'inches', 0)
            
            return shape_info
            
        except Exception as e:
            self.logger.warning(f"図形解析エラー: {str(e)}")
            return None
    
    # === クラスメソッド ===
    
    @classmethod
    def create_parser(cls) -> 'PowerPointParser':
        """PowerPointParserインスタンスを作成"""
        return cls()
    
    @classmethod
    def is_available(cls) -> bool:
        """パーサーが利用可能かチェック"""
        return PPTX_AVAILABLE