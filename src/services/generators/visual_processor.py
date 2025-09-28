"""
VisualElementProcessor - 視覚的要素処理サービス

画像、チャート、図表、フローチャートなどの視覚的要素を
適切に処理し、Markdownドキュメントに統合するためのサービスです。

主な機能:
- 画像の処理と最適化
- チャートやグラフの変換
- フローチャートのMermaid変換統合
- 視覚的レイアウトの保持
- アクセシビリティ対応
- レスポンシブ対応

処理対象:
- 静的画像 (PNG, JPEG, GIF, SVG)
- チャートとグラフ
- フローチャートと図表
- 表とデータビジュアライゼーション
- インタラクティブ要素

出力形式:
- Markdown画像記法
- Mermaid図表コード
- HTMLテーブル
- SVG埋め込み
- Base64エンコーディング

Author: AI Assistant
Created: 2025年9月28日
"""

import logging
import re
import base64
from typing import Dict, List, Optional, Tuple, Any, Union
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
import json
import mimetypes

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

from ...models.content_element import ContentElement, ElementType
from ...models.markdown_output import MarkdownOutput
from ...models.quality_score import QualityScore
from .mermaid_converter import MermaidConverter, MermaidConversionOptions


class VisualElementType(Enum):
    """視覚的要素タイプ"""
    STATIC_IMAGE = "static_image"
    DYNAMIC_CHART = "dynamic_chart"
    FLOWCHART = "flowchart"
    DIAGRAM = "diagram"
    TABLE_VISUAL = "table_visual"
    INFOGRAPHIC = "infographic"
    SCREENSHOT = "screenshot"
    ICON = "icon"
    LOGO = "logo"
    BACKGROUND = "background"


class ImageFormat(Enum):
    """画像フォーマット"""
    PNG = "png"
    JPEG = "jpeg"
    JPG = "jpg"
    GIF = "gif"
    SVG = "svg"
    WEBP = "webp"
    BMP = "bmp"
    TIFF = "tiff"


class ProcessingMode(Enum):
    """処理モード"""
    PRESERVE_ORIGINAL = "preserve_original"
    OPTIMIZE_SIZE = "optimize_size"
    ENHANCE_QUALITY = "enhance_quality"
    CONVERT_FORMAT = "convert_format"
    EXTRACT_TEXT = "extract_text"
    GENERATE_DESCRIPTION = "generate_description"


@dataclass
class VisualProcessingOptions:
    """視覚的要素処理オプション"""
    processing_mode: ProcessingMode = ProcessingMode.PRESERVE_ORIGINAL
    max_image_width: int = 800
    max_image_height: int = 600
    image_quality: int = 85
    generate_alt_text: bool = True
    generate_captions: bool = False
    include_dimensions: bool = False
    create_thumbnails: bool = False
    embed_images: bool = False  # Base64埋め込み
    optimize_for_web: bool = True
    preserve_aspect_ratio: bool = True
    add_responsive_classes: bool = False
    include_zoom_functionality: bool = False
    watermark_text: Optional[str] = None
    output_directory: str = "images"
    filename_prefix: str = ""
    custom_attributes: Dict[str, str] = field(default_factory=dict)


@dataclass
class VisualElement:
    """視覚的要素"""
    element_id: str
    element_type: VisualElementType
    source_path: Optional[str] = None
    source_data: Optional[bytes] = None
    mime_type: Optional[str] = None
    dimensions: Optional[Tuple[int, int]] = None
    alt_text: str = ""
    caption: str = ""
    title: str = ""
    description: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    processing_notes: List[str] = field(default_factory=list)


@dataclass
class ProcessingResult:
    """処理結果"""
    success: bool
    processed_element: Optional[VisualElement] = None
    markdown_code: str = ""
    output_files: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    processing_time_ms: float = 0.0
    quality_metrics: Dict[str, float] = field(default_factory=dict)


class VisualProcessor(ABC):
    """視覚的要素プロセッサーの抽象基底クラス"""
    
    @abstractmethod
    def can_process(self, element: ContentElement) -> bool:
        """要素が処理可能かチェック"""
        pass
    
    @abstractmethod
    def process(self, element: ContentElement, options: VisualProcessingOptions) -> ProcessingResult:
        """要素を処理"""
        pass
    
    @abstractmethod
    def get_supported_types(self) -> List[VisualElementType]:
        """サポートされる要素タイプ"""
        pass


class ImageProcessor(VisualProcessor):
    """画像プロセッサー"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.supported_formats = {
            '.png': ImageFormat.PNG,
            '.jpg': ImageFormat.JPEG,
            '.jpeg': ImageFormat.JPEG,
            '.gif': ImageFormat.GIF,
            '.svg': ImageFormat.SVG,
            '.webp': ImageFormat.WEBP,
            '.bmp': ImageFormat.BMP,
            '.tiff': ImageFormat.TIFF
        }
    
    def can_process(self, element: ContentElement) -> bool:
        """画像要素の処理可能性チェック"""
        if element.element_type != ElementType.IMAGE:
            return False
        
        # 画像パスまたはデータの存在確認
        image_path = element.metadata.get('src') or element.metadata.get('path')
        image_data = element.metadata.get('image_data')
        
        return bool(image_path or image_data)
    
    def process(self, element: ContentElement, options: VisualProcessingOptions) -> ProcessingResult:
        """画像要素の処理"""
        start_time = self._get_current_time_ms()
        result = ProcessingResult(success=False)
        
        try:
            # 画像情報の抽出
            visual_element = self._extract_image_info(element)
            
            # 画像データの取得
            if not self._load_image_data(visual_element, element):
                result.errors.append("画像データの読み込みに失敗しました")
                return result
            
            # 画像処理の実行
            if options.processing_mode != ProcessingMode.PRESERVE_ORIGINAL:
                visual_element = self._process_image_data(visual_element, options)
            
            # alt textの生成
            if options.generate_alt_text and not visual_element.alt_text:
                visual_element.alt_text = self._generate_alt_text(visual_element)
            
            # Markdownコードの生成
            markdown_code = self._generate_image_markdown(visual_element, options)
            
            result.success = True
            result.processed_element = visual_element
            result.markdown_code = markdown_code
            result.quality_metrics = self._calculate_quality_metrics(visual_element)
            
        except Exception as e:
            error_msg = f"画像処理中にエラー: {str(e)}"
            self.logger.error(error_msg)
            result.errors.append(error_msg)
        
        finally:
            result.processing_time_ms = self._get_current_time_ms() - start_time
        
        return result
    
    def get_supported_types(self) -> List[VisualElementType]:
        """サポートされる要素タイプ"""
        return [
            VisualElementType.STATIC_IMAGE,
            VisualElementType.SCREENSHOT,
            VisualElementType.ICON,
            VisualElementType.LOGO
        ]
    
    def _extract_image_info(self, element: ContentElement) -> VisualElement:
        """画像情報の抽出"""
        image_path = element.metadata.get('src') or element.metadata.get('path')
        
        return VisualElement(
            element_id=element.element_id,
            element_type=VisualElementType.STATIC_IMAGE,
            source_path=image_path,
            alt_text=element.metadata.get('alt', ''),
            caption=element.metadata.get('caption', ''),
            title=element.metadata.get('title', ''),
            metadata=element.metadata.copy()
        )
    
    def _load_image_data(self, visual_element: VisualElement, element: ContentElement) -> bool:
        """画像データの読み込み"""
        try:
            # メタデータからの直接データ
            if 'image_data' in element.metadata:
                visual_element.source_data = element.metadata['image_data']
                return True
            
            # ファイルパスからの読み込み
            if visual_element.source_path:
                path = Path(visual_element.source_path)
                if path.exists():
                    visual_element.source_data = path.read_bytes()
                    visual_element.mime_type = mimetypes.guess_type(str(path))[0]
                    
                    # PIL利用可能な場合は寸法取得
                    if PIL_AVAILABLE and visual_element.mime_type and 'image' in visual_element.mime_type:
                        try:
                            from PIL import Image as PILImage
                            with PILImage.open(path) as img:
                                visual_element.dimensions = img.size
                        except Exception as e:
                            self.logger.warning(f"画像寸法の取得に失敗: {e}")
                    
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"画像データ読み込みエラー: {e}")
            return False
    
    def _process_image_data(self, visual_element: VisualElement, 
                          options: VisualProcessingOptions) -> VisualElement:
        """画像データの処理"""
        if not PIL_AVAILABLE:
            self.logger.warning("PILが利用できないため、画像処理をスキップします")
            return visual_element
        
        if not visual_element.source_data:
            return visual_element
        
        try:
            from io import BytesIO
            from PIL import Image as PILImage
            
            # 画像を開く
            with PILImage.open(BytesIO(visual_element.source_data)) as img:
                original_size = img.size
                processed_img = img.copy()
                
                # サイズ調整
                if (options.max_image_width > 0 or options.max_image_height > 0):
                    processed_img = self._resize_image(
                        processed_img, 
                        options.max_image_width,
                        options.max_image_height,
                        options.preserve_aspect_ratio
                    )
                
                # フォーマット変換
                if options.processing_mode == ProcessingMode.CONVERT_FORMAT:
                    processed_img = self._convert_image_format(processed_img, options)
                
                # 品質最適化
                if options.optimize_for_web:
                    processed_img = self._optimize_for_web(processed_img, options)
                
                # 透かし追加
                if options.watermark_text:
                    processed_img = self._add_watermark(processed_img, options.watermark_text)
                
                # 処理済み画像データの保存
                output_buffer = BytesIO()
                save_format = self._determine_save_format(processed_img, options)
                
                save_kwargs = {'format': save_format}
                if save_format.upper() in ['JPEG', 'JPG']:
                    save_kwargs['quality'] = options.image_quality  # type: ignore
                    save_kwargs['optimize'] = True  # type: ignore
                
                processed_img.save(output_buffer, **save_kwargs)
                visual_element.source_data = output_buffer.getvalue()
                visual_element.dimensions = processed_img.size
                
                # 処理ノートの追加
                visual_element.processing_notes.append(
                    f"画像を {original_size} から {processed_img.size} にリサイズしました"
                )
        
        except Exception as e:
            self.logger.warning(f"画像処理に失敗: {e}")
        
        return visual_element
    
    def _resize_image(self, img, max_width: int, max_height: int, 
                     preserve_aspect: bool):
        """画像のリサイズ"""
        from PIL import Image as PILImage
        
        if max_width <= 0 and max_height <= 0:
            return img
        
        width, height = img.size
        
        if preserve_aspect:
            # アスペクト比を維持してリサイズ
            if max_width > 0 and max_height > 0:
                img.thumbnail((max_width, max_height), PILImage.Resampling.LANCZOS)
            elif max_width > 0:
                new_height = int((max_width / width) * height)
                img = img.resize((max_width, new_height), PILImage.Resampling.LANCZOS)
            elif max_height > 0:
                new_width = int((max_height / height) * width)
                img = img.resize((new_width, max_height), PILImage.Resampling.LANCZOS)
        else:
            # 強制リサイズ
            new_size = (
                max_width if max_width > 0 else width,
                max_height if max_height > 0 else height
            )
            img = img.resize(new_size, PILImage.Resampling.LANCZOS)
        
        return img
    
    def _convert_image_format(self, img, options: VisualProcessingOptions):
        """画像フォーマットの変換"""
        from PIL import Image as PILImage
        
        # 基本実装: RGB変換（JPEG用）
        if img.mode in ('RGBA', 'LA', 'P'):
            # アルファチャンネルを白背景に合成
            background = PILImage.new('RGB', img.size, (255, 255, 255))
            if img.mode == 'P':
                img = img.convert('RGBA')
            background.paste(img, mask=img.split()[-1] if img.mode in ('RGBA', 'LA') else None)
            img = background
        
        return img
    
    def _optimize_for_web(self, img, options: VisualProcessingOptions):
        """Web用最適化"""
        # プログレッシブJPEGや最適化フラグは保存時に適用
        return img
    
    def _add_watermark(self, img, watermark_text: str):
        """透かしの追加"""
        try:
            from PIL import Image as PILImage, ImageDraw, ImageFont
            
            # 透かし用の透明レイヤー作成
            watermark = PILImage.new('RGBA', img.size, (255, 255, 255, 0))
            draw = ImageDraw.Draw(watermark)
            
            # テキストサイズの計算
            try:
                font = ImageFont.truetype("arial.ttf", 24)
            except:
                font = ImageFont.load_default()
            
            bbox = draw.textbbox((0, 0), watermark_text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # 右下に配置
            x = img.width - text_width - 10
            y = img.height - text_height - 10
            
            # 半透明の白いテキスト
            draw.text((x, y), watermark_text, font=font, fill=(255, 255, 255, 128))
            
            # 元画像と合成
            img = PILImage.alpha_composite(img.convert('RGBA'), watermark)
            
        except Exception as e:
            self.logger.warning(f"透かし追加に失敗: {e}")
        
        return img
    
    def _determine_save_format(self, img, options: VisualProcessingOptions) -> str:
        """保存フォーマットの決定"""
        # アルファチャンネルがある場合はPNG
        if img.mode in ('RGBA', 'LA') or 'transparency' in img.info:
            return 'PNG'
        
        # デフォルトはJPEG（サイズが小さい）
        return 'JPEG'
    
    def _generate_alt_text(self, visual_element: VisualElement) -> str:
        """alt textの自動生成"""
        # 基本的なalt text生成
        if visual_element.title:
            return visual_element.title
        
        if visual_element.caption:
            return visual_element.caption
        
        # ファイル名からの推測
        if visual_element.source_path:
            filename = Path(visual_element.source_path).stem
            # アンダースコアやハイフンをスペースに変換
            alt_text = re.sub(r'[_-]', ' ', filename)
            return alt_text.title()
        
        return "画像"
    
    def _generate_image_markdown(self, visual_element: VisualElement, 
                               options: VisualProcessingOptions) -> str:
        """画像のMarkdownコード生成"""
        alt_text = visual_element.alt_text or "画像"
        
        # Base64埋め込みの場合
        if options.embed_images and visual_element.source_data:
            mime_type = visual_element.mime_type or "image/png"
            encoded_data = base64.b64encode(visual_element.source_data).decode('utf-8')
            src = f"data:{mime_type};base64,{encoded_data}"
        else:
            # ファイルパスの場合
            src = visual_element.source_path or "image.png"
        
        # 基本的なMarkdown画像記法
        markdown = f"![{alt_text}]({src}"
        
        # タイトル追加
        if visual_element.title:
            markdown += f' "{visual_element.title}"'
        
        markdown += ")"
        
        # 寸法情報の追加
        if options.include_dimensions and visual_element.dimensions:
            width, height = visual_element.dimensions
            markdown += f"\n<!-- 画像サイズ: {width}x{height} -->"
        
        # キャプション追加
        if options.generate_captions and visual_element.caption:
            markdown += f"\n\n*{visual_element.caption}*"
        
        # レスポンシブクラス
        if options.add_responsive_classes:
            markdown += "\n{: .img-responsive}"
        
        return markdown
    
    def _calculate_quality_metrics(self, visual_element: VisualElement) -> Dict[str, float]:
        """品質メトリクスの計算"""
        metrics = {}
        
        # alt textの品質
        if visual_element.alt_text:
            alt_length = len(visual_element.alt_text)
            if 10 <= alt_length <= 125:  # 適切な長さ
                metrics['alt_text_quality'] = 1.0
            elif alt_length > 0:
                metrics['alt_text_quality'] = 0.7
            else:
                metrics['alt_text_quality'] = 0.0
        else:
            metrics['alt_text_quality'] = 0.0
        
        # 画像サイズの適切さ
        if visual_element.dimensions:
            width, height = visual_element.dimensions
            total_pixels = width * height
            
            if total_pixels <= 800 * 600:  # 適切なサイズ
                metrics['size_quality'] = 1.0
            elif total_pixels <= 1920 * 1080:
                metrics['size_quality'] = 0.8
            else:
                metrics['size_quality'] = 0.6
        else:
            metrics['size_quality'] = 0.5
        
        # データ品質
        if visual_element.source_data:
            data_size = len(visual_element.source_data)
            if data_size < 100 * 1024:  # 100KB未満
                metrics['data_quality'] = 1.0
            elif data_size < 500 * 1024:  # 500KB未満
                metrics['data_quality'] = 0.8
            else:
                metrics['data_quality'] = 0.6
        else:
            metrics['data_quality'] = 0.0
        
        return metrics
    
    def _get_current_time_ms(self) -> float:
        """現在時刻をミリ秒で取得"""
        import time
        return time.time() * 1000


class ChartProcessor(VisualProcessor):
    """チャートプロセッサー"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.mermaid_converter = MermaidConverter()
    
    def can_process(self, element: ContentElement) -> bool:
        """チャート要素の処理可能性チェック"""
        return element.element_type == ElementType.CHART
    
    def process(self, element: ContentElement, options: VisualProcessingOptions) -> ProcessingResult:
        """チャート要素の処理"""
        start_time = self._get_current_time_ms()
        result = ProcessingResult(success=False)
        
        try:
            # MermaidConverter経由でチャート変換
            mermaid_options = MermaidConversionOptions()
            conversion_result = self.mermaid_converter.convert_content_element(element, mermaid_options)
            
            if conversion_result.success:
                # Mermaidコードブロックとして出力
                markdown_code = f"```mermaid\n{conversion_result.mermaid_code}\n```"
                
                # キャプション追加
                caption = element.metadata.get('caption') or element.metadata.get('title')
                if caption:
                    markdown_code += f"\n\n*{caption}*"
                
                result.success = True
                result.markdown_code = markdown_code
                result.quality_metrics = {'conversion_quality': conversion_result.quality_score or 0.8}
            else:
                result.errors.extend(conversion_result.errors)
                result.warnings.extend(conversion_result.warnings)
        
        except Exception as e:
            error_msg = f"チャート処理中にエラー: {str(e)}"
            self.logger.error(error_msg)
            result.errors.append(error_msg)
        
        finally:
            result.processing_time_ms = self._get_current_time_ms() - start_time
        
        return result
    
    def get_supported_types(self) -> List[VisualElementType]:
        """サポートされる要素タイプ"""
        return [VisualElementType.DYNAMIC_CHART]
    
    def _get_current_time_ms(self) -> float:
        """現在時刻をミリ秒で取得"""
        import time
        return time.time() * 1000


class FlowchartProcessor(VisualProcessor):
    """フローチャートプロセッサー"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.mermaid_converter = MermaidConverter()
    
    def can_process(self, element: ContentElement) -> bool:
        """フローチャート要素の処理可能性チェック"""
        return element.element_type in [ElementType.FLOWCHART, ElementType.DIAGRAM]
    
    def process(self, element: ContentElement, options: VisualProcessingOptions) -> ProcessingResult:
        """フローチャート要素の処理"""
        start_time = self._get_current_time_ms()
        result = ProcessingResult(success=False)
        
        try:
            # MermaidConverter経由でフローチャート変換
            mermaid_options = MermaidConversionOptions()
            conversion_result = self.mermaid_converter.convert_content_element(element, mermaid_options)
            
            if conversion_result.success:
                # Mermaidコードブロックとして出力
                markdown_code = f"```mermaid\n{conversion_result.mermaid_code}\n```"
                
                # タイトルやキャプション追加
                title = element.metadata.get('title')
                if title:
                    markdown_code = f"## {title}\n\n{markdown_code}"
                
                caption = element.metadata.get('caption')
                if caption:
                    markdown_code += f"\n\n*{caption}*"
                
                result.success = True
                result.markdown_code = markdown_code
                result.quality_metrics = {'conversion_quality': conversion_result.quality_score or 0.8}
            else:
                result.errors.extend(conversion_result.errors)
                result.warnings.extend(conversion_result.warnings)
        
        except Exception as e:
            error_msg = f"フローチャート処理中にエラー: {str(e)}"
            self.logger.error(error_msg)
            result.errors.append(error_msg)
        
        finally:
            result.processing_time_ms = self._get_current_time_ms() - start_time
        
        return result
    
    def get_supported_types(self) -> List[VisualElementType]:
        """サポートされる要素タイプ"""
        return [VisualElementType.FLOWCHART, VisualElementType.DIAGRAM]
    
    def _get_current_time_ms(self) -> float:
        """現在時刻をミリ秒で取得"""
        import time
        return time.time() * 1000


class VisualElementProcessor:
    """
    視覚的要素処理サービス
    
    各種視覚的要素を適切に処理し、
    Markdownドキュメントに統合するためのメインサービスです。
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # プロセッサーの登録
        self.processors: List[VisualProcessor] = [
            ImageProcessor(),
            ChartProcessor(),
            FlowchartProcessor()
        ]
        
        # 処理統計
        self._processing_stats = {
            'total_processed': 0,
            'successful_processing': 0,
            'failed_processing': 0,
            'element_types': {}
        }
    
    def process_element(self, element: ContentElement, 
                       options: Optional[VisualProcessingOptions] = None) -> ProcessingResult:
        """
        視覚的要素の処理
        
        Args:
            element: 処理対象の要素
            options: 処理オプション
            
        Returns:
            処理結果
        """
        if options is None:
            options = VisualProcessingOptions()
        
        start_time = self._get_current_time_ms()
        result = ProcessingResult(success=False)
        
        try:
            self.logger.info(f"視覚的要素処理開始: {element.element_type}")
            
            # 適切なプロセッサーを見つける
            processor = self._find_processor(element)
            
            if not processor:
                result.warnings.append(f"要素タイプ '{element.element_type}' 用のプロセッサーが見つかりません")
                # デフォルト処理
                result = self._default_processing(element, options)
            else:
                # 専用プロセッサーで処理
                result = processor.process(element, options)
            
            # 統計更新
            self._update_processing_stats(result, element.element_type)
            
            self.logger.info("視覚的要素処理が完了しました")
            
        except Exception as e:
            error_msg = f"視覚的要素処理中にエラー: {str(e)}"
            self.logger.error(error_msg)
            result.errors.append(error_msg)
            result.success = False
        
        finally:
            result.processing_time_ms = self._get_current_time_ms() - start_time
        
        return result
    
    def process_elements(self, elements: List[ContentElement],
                        options: Optional[VisualProcessingOptions] = None) -> List[ProcessingResult]:
        """
        複数視覚的要素の一括処理
        
        Args:
            elements: 処理対象の要素リスト
            options: 処理オプション
            
        Returns:
            処理結果リスト
        """
        results = []
        
        for element in elements:
            if self._is_visual_element(element):
                result = self.process_element(element, options)
                results.append(result)
            else:
                # 視覚的要素でない場合はスキップ
                skip_result = ProcessingResult(
                    success=True,
                    markdown_code=element.content_text,
                    warnings=[f"要素タイプ '{element.element_type}' は視覚的要素ではありません"]
                )
                results.append(skip_result)
        
        return results
    
    def _find_processor(self, element: ContentElement) -> Optional[VisualProcessor]:
        """適切なプロセッサーを見つける"""
        for processor in self.processors:
            if processor.can_process(element):
                return processor
        return None
    
    def _is_visual_element(self, element: ContentElement) -> bool:
        """要素が視覚的要素かチェック"""
        visual_types = [
            ElementType.IMAGE,
            ElementType.CHART,
            ElementType.FLOWCHART,
            ElementType.DIAGRAM
        ]
        return element.element_type in visual_types
    
    def _default_processing(self, element: ContentElement, 
                          options: VisualProcessingOptions) -> ProcessingResult:
        """デフォルト処理"""
        result = ProcessingResult(success=True)
        
        # 基本的なMarkdown出力
        if element.element_type == ElementType.IMAGE:
            # 画像の基本処理
            src = element.metadata.get('src', 'image.png')
            alt = element.metadata.get('alt', 'Image')
            result.markdown_code = f"![{alt}]({src})"
        
        elif element.element_type in [ElementType.CHART, ElementType.FLOWCHART, ElementType.DIAGRAM]:
            # チャート/図表の基本処理
            title = element.metadata.get('title', 'Chart')
            result.markdown_code = f"<!-- {title}: {element.content_text[:100]}... -->"
        
        else:
            # その他
            result.markdown_code = element.content_text
        
        result.warnings.append("デフォルト処理を使用しました")
        return result
    
    def _update_processing_stats(self, result: ProcessingResult, element_type: ElementType) -> None:
        """処理統計の更新"""
        self._processing_stats['total_processed'] += 1
        
        if result.success:
            self._processing_stats['successful_processing'] += 1
        else:
            self._processing_stats['failed_processing'] += 1
        
        type_name = element_type.value
        if type_name not in self._processing_stats['element_types']:
            self._processing_stats['element_types'][type_name] = 0
        self._processing_stats['element_types'][type_name] += 1
    
    def _get_current_time_ms(self) -> float:
        """現在時刻をミリ秒で取得"""
        import time
        return time.time() * 1000
    
    def register_processor(self, processor: VisualProcessor) -> None:
        """カスタムプロセッサーの登録"""
        self.processors.append(processor)
        self.logger.info(f"プロセッサー '{type(processor).__name__}' を登録しました")
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """処理統計の取得"""
        return self._processing_stats.copy()
    
    def reset_stats(self) -> None:
        """統計のリセット"""
        self._processing_stats = {
            'total_processed': 0,
            'successful_processing': 0,
            'failed_processing': 0,
            'element_types': {}
        }
    
    def get_supported_element_types(self) -> List[ElementType]:
        """サポートされる要素タイプ一覧"""
        supported_types = set()
        
        for processor in self.processors:
            for visual_type in processor.get_supported_types():
                # VisualElementTypeをElementTypeにマッピング
                if visual_type == VisualElementType.STATIC_IMAGE:
                    supported_types.add(ElementType.IMAGE)
                elif visual_type == VisualElementType.DYNAMIC_CHART:
                    supported_types.add(ElementType.CHART)
                elif visual_type in [VisualElementType.FLOWCHART, VisualElementType.DIAGRAM]:
                    supported_types.add(ElementType.FLOWCHART)
                    supported_types.add(ElementType.DIAGRAM)
        
        return list(supported_types)
    
    def validate_processing_options(self, options: VisualProcessingOptions) -> List[str]:
        """処理オプションの検証"""
        issues = []
        
        # サイズ制限の検証
        if options.max_image_width <= 0 and options.max_image_height <= 0:
            issues.append("最大画像サイズが設定されていません")
        
        # 品質設定の検証
        if not (1 <= options.image_quality <= 100):
            issues.append("画像品質は1-100の範囲で設定してください")
        
        # 出力ディレクトリの検証
        if options.output_directory and not Path(options.output_directory).is_absolute():
            # 相対パスの場合は警告
            issues.append("出力ディレクトリには絶対パスを推奨します")
        
        return issues