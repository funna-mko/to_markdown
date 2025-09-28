"""
ImageAnalysisService - 画像解析サービス

文書内の画像を解析し、適切な代替テキスト、キャプション、および
OCR処理を提供するサービスです。

主な機能:
- 画像メタデータ解析
- OCR処理による文字認識
- 代替テキスト自動生成
- 画像品質評価
- フォーマット最適化提案

依存関係:
- PIL (Pillow): 画像処理
- pytesseract: OCR処理 (オプション)
- opencv-python: 画像解析 (オプション)

Author: AI Assistant
Created: 2025年9月28日
"""

import logging
import re
from typing import Dict, List, Optional, Tuple, Any, Union
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
import base64
import hashlib
import mimetypes

try:
    from PIL import Image, ImageStat, ExifTags
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    import pytesseract
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False

try:
    import cv2
    import numpy as np
    OPENCV_AVAILABLE = True
except ImportError:
    OPENCV_AVAILABLE = False

from ...models.content_element import ContentElement, ElementType
from ...models.ocr_processing import (
    OCRProcessing, OCREngine, OCRStatus, ConfidenceLevel,
    TextRegion, ImagePreprocessing
)
from ...models.quality_score import QualityScore, QualityMetric, MetricScore


class ImageFormat(Enum):
    """サポート画像フォーマット"""
    JPEG = "jpeg"
    PNG = "png"
    GIF = "gif"
    BMP = "bmp"
    TIFF = "tiff"
    WEBP = "webp"
    SVG = "svg"
    UNKNOWN = "unknown"


class ImageAnalysisType(Enum):
    """画像解析タイプ"""
    BASIC_METADATA = "basic_metadata"      # 基本メタデータのみ
    OCR_TEXT = "ocr_text"                  # OCR処理を含む
    COMPREHENSIVE = "comprehensive"        # 包括的解析
    QUALITY_ONLY = "quality_only"         # 品質評価のみ


@dataclass
class ImageAnalysisOptions:
    """画像解析オプション"""
    analysis_type: ImageAnalysisType = ImageAnalysisType.COMPREHENSIVE
    enable_ocr: bool = True
    ocr_language: str = 'jpn+eng'
    generate_alt_text: bool = True
    analyze_quality: bool = True
    extract_text_regions: bool = True
    min_confidence: float = 0.6
    max_image_size: int = 10 * 1024 * 1024  # 10MB
    preferred_dpi: int = 300
    
    # OCR前処理オプション
    enhance_contrast: bool = True
    denoise: bool = True
    auto_rotate: bool = True
    binarize: bool = True


@dataclass
class ImageAnalysisResult:
    """画像解析結果"""
    image_path: Optional[Path] = None
    format_info: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    ocr_result: Optional[OCRProcessing] = None
    quality_score: Optional[QualityScore] = None
    text_regions: List[TextRegion] = field(default_factory=list)
    alt_text_suggestions: List[str] = field(default_factory=list)
    processing_errors: List[str] = field(default_factory=list)
    analysis_time_ms: float = 0.0


class ImageAnalysisService:
    """
    画像解析サービス
    
    文書内の画像に対して包括的な解析を実行し、
    Markdown変換に必要な情報を提供します。
    """
    
    def __init__(self):
        """サービス初期化"""
        self.logger = logging.getLogger(__name__)
        self._analysis_cache: Dict[str, ImageAnalysisResult] = {}
        
        # 利用可能なライブラリをチェック
        self._check_dependencies()
        
        # OCRエンジン設定
        self._setup_ocr_engines()
    
    def _check_dependencies(self) -> None:
        """依存関係の確認"""
        deps_status = {
            'PIL': PIL_AVAILABLE,
            'pytesseract': TESSERACT_AVAILABLE,
            'opencv': OPENCV_AVAILABLE
        }
        
        missing_deps = [name for name, available in deps_status.items() if not available]
        if missing_deps:
            self.logger.warning(f"以下の依存関係が利用できません: {', '.join(missing_deps)}")
        
        if not PIL_AVAILABLE:
            self.logger.error("PIL(Pillow)が利用できません。画像解析機能が制限されます。")
    
    def _setup_ocr_engines(self) -> None:
        """OCRエンジンのセットアップ"""
        self.available_ocr_engines = []
        
        if TESSERACT_AVAILABLE:
            try:
                # Tesseractの動作確認
                pytesseract.get_tesseract_version()
                self.available_ocr_engines.append(OCREngine.TESSERACT)
                self.logger.info("Tesseract OCRエンジンが利用可能です")
            except Exception as e:
                self.logger.warning(f"Tesseract OCRエンジンの初期化に失敗: {e}")
        
        if not self.available_ocr_engines:
            self.logger.warning("利用可能なOCRエンジンがありません")
    
    def analyze_image(self, image_source: Union[Path, bytes, ContentElement], 
                     options: Optional[ImageAnalysisOptions] = None) -> ImageAnalysisResult:
        """
        画像を解析
        
        Args:
            image_source: 画像ソース（ファイルパス、バイトデータ、ContentElement）
            options: 解析オプション
            
        Returns:
            解析結果
        """
        if options is None:
            options = ImageAnalysisOptions()
        
        result = ImageAnalysisResult()
        start_time = self._get_current_time_ms()
        
        try:
            # 画像データの準備
            image_data, image_path = self._prepare_image_data(image_source)
            result.image_path = image_path
            
            # キャッシュチェック
            cache_key = self._generate_cache_key(image_data, options)
            if cache_key in self._analysis_cache:
                cached_result = self._analysis_cache[cache_key]
                self.logger.debug(f"キャッシュから画像解析結果を取得: {image_path}")
                return cached_result
            
            # 画像の基本検証
            if not self._validate_image_data(image_data, options):
                result.processing_errors.append("画像データの検証に失敗しました")
                return result
            
            # PIL画像オブジェクトの作成
            pil_image = self._create_pil_image(image_data)
            if pil_image is None:
                result.processing_errors.append("PIL画像オブジェクトの作成に失敗しました")
                return result
            
            # 基本メタデータ抽出
            result.format_info = self._extract_format_info(pil_image)
            result.metadata = self._extract_basic_metadata(pil_image)
            
            # 解析タイプに応じた処理
            if options.analysis_type in [ImageAnalysisType.OCR_TEXT, ImageAnalysisType.COMPREHENSIVE]:
                if options.enable_ocr and self.available_ocr_engines:
                    result.ocr_result = self._perform_ocr_analysis(pil_image, options)
                    result.text_regions = self._extract_text_regions(pil_image, options)
            
            if options.analysis_type in [ImageAnalysisType.COMPREHENSIVE, ImageAnalysisType.QUALITY_ONLY]:
                if options.analyze_quality:
                    result.quality_score = self._evaluate_image_quality(pil_image)
            
            if options.analysis_type == ImageAnalysisType.COMPREHENSIVE:
                if options.generate_alt_text:
                    result.alt_text_suggestions = self._generate_alt_text(pil_image, result.ocr_result)
            
            # キャッシュに保存
            self._analysis_cache[cache_key] = result
            
        except Exception as e:
            error_msg = f"画像解析中にエラーが発生しました: {str(e)}"
            self.logger.error(error_msg)
            result.processing_errors.append(error_msg)
        
        finally:
            result.analysis_time_ms = self._get_current_time_ms() - start_time
        
        return result
    
    def _prepare_image_data(self, image_source: Union[Path, bytes, ContentElement]) -> Tuple[bytes, Optional[Path]]:
        """画像データの準備"""
        if isinstance(image_source, Path):
            with open(image_source, 'rb') as f:
                return f.read(), image_source
        elif isinstance(image_source, bytes):
            return image_source, None
        elif isinstance(image_source, ContentElement):
            # ContentElementから画像データを抽出
            if image_source.element_type == ElementType.IMAGE:
                image_data_b64 = image_source.metadata.get('image_data')
                if image_data_b64:
                    return base64.b64decode(image_data_b64), None
            raise ValueError("ContentElementに画像データが含まれていません")
        else:
            raise ValueError(f"サポートされていない画像ソースタイプ: {type(image_source)}")
    
    def _validate_image_data(self, image_data: bytes, options: ImageAnalysisOptions) -> bool:
        """画像データの検証"""
        if not image_data:
            return False
        
        if len(image_data) > options.max_image_size:
            self.logger.warning(f"画像サイズが上限を超えています: {len(image_data)} > {options.max_image_size}")
            return False
        
        # 基本的なファイル形式チェック
        if not self._detect_image_format(image_data[:20]):
            return False
        
        return True
    
    def _detect_image_format(self, header: bytes) -> ImageFormat:
        """画像形式の検出"""
        if header.startswith(b'\xFF\xD8\xFF'):
            return ImageFormat.JPEG
        elif header.startswith(b'\x89PNG\r\n\x1a\n'):
            return ImageFormat.PNG
        elif header.startswith(b'GIF8'):
            return ImageFormat.GIF
        elif header.startswith(b'BM'):
            return ImageFormat.BMP
        elif header.startswith(b'II\x2A\x00') or header.startswith(b'MM\x00\x2A'):
            return ImageFormat.TIFF
        elif header.startswith(b'RIFF') and b'WEBP' in header:
            return ImageFormat.WEBP
        else:
            return ImageFormat.UNKNOWN
    
    def _create_pil_image(self, image_data: bytes) -> Optional[Image.Image]:
        """PIL画像オブジェクトの作成"""
        if not PIL_AVAILABLE:
            return None
        
        try:
            from io import BytesIO
            return Image.open(BytesIO(image_data))
        except Exception as e:
            self.logger.error(f"PIL画像オブジェクトの作成に失敗: {e}")
            return None
    
    def _extract_format_info(self, pil_image: Image.Image) -> Dict[str, Any]:
        """画像フォーマット情報の抽出"""
        return {
            'format': pil_image.format or 'unknown',
            'mode': pil_image.mode,
            'size': pil_image.size,
            'width': pil_image.width,
            'height': pil_image.height,
            'has_transparency': 'transparency' in pil_image.info or pil_image.mode in ('RGBA', 'LA'),
            'color_depth': len(pil_image.getbands()) * 8 if hasattr(pil_image, 'getbands') else 'unknown'
        }
    
    def _extract_basic_metadata(self, pil_image: Image.Image) -> Dict[str, Any]:
        """基本メタデータの抽出"""
        metadata = {}
        
        # EXIF情報の抽出
        if hasattr(pil_image, '_getexif'):
            try:
                exif_data = pil_image._getexif()
                if exif_data:
                    for tag_id, value in exif_data.items():
                        tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
                        # 文字列化可能な値のみ保存
                        try:
                            metadata[f'exif_{tag_name}'] = str(value)
                        except:
                            pass
            except Exception:
                pass
        
        # 色統計の計算
        try:
            stat = ImageStat.Stat(pil_image)
            metadata.update({
                'mean_colors': stat.mean,
                'stddev_colors': stat.stddev,
                'pixel_count': pil_image.width * pil_image.height
            })
        except Exception:
            pass
        
        return metadata
    
    def _perform_ocr_analysis(self, pil_image: Image.Image, options: ImageAnalysisOptions) -> Optional[OCRProcessing]:
        """OCR解析の実行"""
        if not TESSERACT_AVAILABLE:
            return None
        
        try:
            # 前処理画像の準備
            processed_image = self._preprocess_image_for_ocr(pil_image, options)
            
            # Tesseract OCR実行
            ocr_data = pytesseract.image_to_data(
                processed_image, 
                lang=options.ocr_language,
                output_type=pytesseract.Output.DICT
            )
            
            # OCRProcessingオブジェクトの作成
            extracted_text = pytesseract.image_to_string(
                processed_image, 
                lang=options.ocr_language
            ).strip()
            
            # 信頼度の計算
            confidences = [conf for conf in ocr_data['conf'] if conf > 0]
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
            confidence_level = self._determine_confidence_level(avg_confidence)
            
            return OCRProcessing(
                processing_id=f"ocr_{self._generate_short_id()}",
                image_source=str(pil_image.filename) if hasattr(pil_image, 'filename') else 'unknown',
                engine=OCREngine.TESSERACT,
                language=options.ocr_language,
                extracted_text=extracted_text,
                confidence_score=avg_confidence / 100.0,
                confidence_level=confidence_level,
                status=OCRStatus.COMPLETED if extracted_text else OCRStatus.NO_TEXT_FOUND,
                preprocessing=ImagePreprocessing(
                    resize_applied=False,
                    contrast_enhanced=options.enhance_contrast,
                    noise_reduced=options.denoise,
                    rotation_corrected=options.auto_rotate,
                    binarization_applied=options.binarize
                )
            )
            
        except Exception as e:
            self.logger.error(f"OCR処理に失敗: {e}")
            return None
    
    def _preprocess_image_for_ocr(self, pil_image: Image.Image, options: ImageAnalysisOptions) -> Image.Image:
        """OCR用画像前処理"""
        processed = pil_image.copy()
        
        try:
            # グレースケール変換
            if processed.mode != 'L':
                processed = processed.convert('L')
            
            # OpenCV利用可能な場合の高度な前処理
            if OPENCV_AVAILABLE and options.enhance_contrast:
                # PIL → OpenCV変換
                cv_image = np.array(processed)
                
                # コントラスト強化
                if options.enhance_contrast:
                    cv_image = cv2.equalizeHist(cv_image)
                
                # ノイズ除去
                if options.denoise:
                    cv_image = cv2.medianBlur(cv_image, 3)
                
                # 二値化
                if options.binarize:
                    _, cv_image = cv2.threshold(cv_image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                
                # OpenCV → PIL変換
                processed = Image.fromarray(cv_image)
            
        except Exception as e:
            self.logger.warning(f"画像前処理に失敗、元画像を使用: {e}")
        
        return processed
    
    def _extract_text_regions(self, pil_image: Image.Image, options: ImageAnalysisOptions) -> List[TextRegion]:
        """テキスト領域の抽出"""
        if not TESSERACT_AVAILABLE:
            return []
        
        try:
            processed_image = self._preprocess_image_for_ocr(pil_image, options)
            
            # 領域データの取得
            data = pytesseract.image_to_data(
                processed_image,
                lang=options.ocr_language,
                output_type=pytesseract.Output.DICT
            )
            
            regions = []
            current_text = ""
            current_bbox = None
            current_confidence = 0.0
            
            for i, text in enumerate(data['text']):
                conf = data['conf'][i]
                if conf > options.min_confidence * 100 and text.strip():
                    x, y, w, h = data['left'][i], data['top'][i], data['width'][i], data['height'][i]
                    
                    if current_text and current_bbox:
                        # 既存の領域と統合するかチェック
                        if self._should_merge_regions(current_bbox, (x, y, w, h)):
                            current_text += " " + text.strip()
                            current_bbox = self._merge_bboxes(current_bbox, (x, y, w, h))
                            current_confidence = (current_confidence + conf) / 2
                        else:
                            # 現在の領域を保存
                            regions.append(self._create_text_region(current_text, current_bbox, current_confidence))
                            current_text = text.strip()
                            current_bbox = (x, y, w, h)
                            current_confidence = conf
                    else:
                        current_text = text.strip()
                        current_bbox = (x, y, w, h)
                        current_confidence = conf
            
            # 最後の領域を追加
            if current_text and current_bbox:
                regions.append(self._create_text_region(current_text, current_bbox, current_confidence))
            
            return regions
            
        except Exception as e:
            self.logger.error(f"テキスト領域抽出に失敗: {e}")
            return []
    
    def _should_merge_regions(self, bbox1: Tuple[int, int, int, int], bbox2: Tuple[int, int, int, int]) -> bool:
        """領域統合の判定"""
        x1, y1, w1, h1 = bbox1
        x2, y2, w2, h2 = bbox2
        
        # 垂直方向の重なりをチェック
        vertical_overlap = not (y1 + h1 < y2 or y2 + h2 < y1)
        
        # 水平方向の距離をチェック
        horizontal_distance = abs((x1 + w1) - x2) if x1 + w1 < x2 else abs((x2 + w2) - x1)
        
        # 同じ行で近い位置にあるかチェック
        return vertical_overlap and horizontal_distance < max(w1, w2) * 0.5
    
    def _merge_bboxes(self, bbox1: Tuple[int, int, int, int], bbox2: Tuple[int, int, int, int]) -> Tuple[int, int, int, int]:
        """バウンディングボックスの統合"""
        x1, y1, w1, h1 = bbox1
        x2, y2, w2, h2 = bbox2
        
        min_x = min(x1, x2)
        min_y = min(y1, y2)
        max_x = max(x1 + w1, x2 + w2)
        max_y = max(y1 + h1, y2 + h2)
        
        return (min_x, min_y, max_x - min_x, max_y - min_y)
    
    def _create_text_region(self, text: str, bbox: Tuple[int, int, int, int], confidence: float) -> TextRegion:
        """TextRegionオブジェクトの作成"""
        x, y, w, h = bbox
        return TextRegion(
            region_id=f"region_{self._generate_short_id()}",
            text_content=text,
            bounding_box=(x, y, x + w, y + h),
            confidence_score=confidence / 100.0,
            language_code='ja' if self._contains_japanese(text) else 'en'
        )
    
    def _contains_japanese(self, text: str) -> bool:
        """日本語文字の検出"""
        japanese_pattern = re.compile(r'[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FAF]')
        return bool(japanese_pattern.search(text))
    
    def _evaluate_image_quality(self, pil_image: Image.Image) -> QualityScore:
        """画像品質の評価"""
        metrics = []
        
        try:
            # 解像度評価
            width, height = pil_image.size
            resolution_score = min(1.0, (width * height) / (1920 * 1080))  # Full HDを基準
            metrics.append(MetricScore(
                metric=QualityMetric.RESOLUTION,
                score=resolution_score,
                weight=0.3
            ))
            
            # 明度評価
            if PIL_AVAILABLE:
                gray_image = pil_image.convert('L')
                stat = ImageStat.Stat(gray_image)
                brightness = stat.mean[0] / 255.0
                brightness_score = 1.0 - abs(brightness - 0.5) * 2  # 0.5を最適とする
                metrics.append(MetricScore(
                    metric=QualityMetric.BRIGHTNESS,
                    score=brightness_score,
                    weight=0.2
                ))
                
                # コントラスト評価
                contrast_score = min(1.0, stat.stddev[0] / 64.0)  # 標準偏差をコントラスト指標とする
                metrics.append(MetricScore(
                    metric=QualityMetric.CONTRAST,
                    score=contrast_score,
                    weight=0.2
                ))
            
            # ファイルサイズ評価（推定）
            estimated_size = width * height * 3  # RGB推定
            size_score = 1.0 if estimated_size > 500000 else estimated_size / 500000
            metrics.append(MetricScore(
                metric=QualityMetric.SHARPNESS,  # サイズを鮮明度の代用とする
                score=size_score,
                weight=0.3
            ))
            
        except Exception as e:
            self.logger.warning(f"画像品質評価中にエラー: {e}")
        
        return QualityScore(
            score_id=f"quality_{self._generate_short_id()}",
            element_id="image_analysis",
            metrics=metrics
        )
    
    def _generate_alt_text(self, pil_image: Image.Image, ocr_result: Optional[OCRProcessing]) -> List[str]:
        """代替テキストの生成"""
        suggestions = []
        
        try:
            # OCRテキストベースの提案
            if ocr_result and ocr_result.extracted_text:
                text_summary = self._summarize_text(ocr_result.extracted_text)
                if text_summary:
                    suggestions.append(f"テキストが含まれる画像: {text_summary}")
            
            # 画像属性ベースの提案
            width, height = pil_image.size
            aspect_ratio = width / height
            
            if aspect_ratio > 2:
                suggestions.append("横長の画像")
            elif aspect_ratio < 0.5:
                suggestions.append("縦長の画像")
            else:
                suggestions.append("画像")
            
            # フォーマット情報を含む提案
            format_name = pil_image.format or "unknown"
            suggestions.append(f"{format_name.lower()}形式の画像 ({width}x{height})")
            
        except Exception as e:
            self.logger.warning(f"代替テキスト生成中にエラー: {e}")
            suggestions.append("画像")
        
        return suggestions[:3]  # 上位3つの提案を返す
    
    def _summarize_text(self, text: str, max_length: int = 50) -> str:
        """テキストの要約"""
        text = text.strip()
        if not text:
            return ""
        
        # 改行や多重スペースを正規化
        text = re.sub(r'\s+', ' ', text)
        
        if len(text) <= max_length:
            return text
        
        # 文末で区切って要約
        sentences = re.split(r'[。．.!?]', text)
        result = ""
        for sentence in sentences:
            if len(result + sentence) > max_length:
                break
            result += sentence
        
        return result.strip()
    
    def _determine_confidence_level(self, confidence: float) -> ConfidenceLevel:
        """信頼度レベルの決定"""
        if confidence >= 90:
            return ConfidenceLevel.HIGH
        elif confidence >= 70:
            return ConfidenceLevel.MEDIUM
        elif confidence >= 50:
            return ConfidenceLevel.LOW
        else:
            return ConfidenceLevel.VERY_LOW
    
    def _generate_cache_key(self, image_data: bytes, options: ImageAnalysisOptions) -> str:
        """キャッシュキーの生成"""
        content_hash = hashlib.md5(image_data).hexdigest()
        options_hash = hashlib.md5(str(options).encode()).hexdigest()
        return f"{content_hash}_{options_hash}"
    
    def _generate_short_id(self) -> str:
        """短いIDの生成"""
        import uuid
        return str(uuid.uuid4())[:8]
    
    def _get_current_time_ms(self) -> float:
        """現在時刻をミリ秒で取得"""
        import time
        return time.time() * 1000
    
    def clear_cache(self) -> None:
        """キャッシュをクリア"""
        self._analysis_cache.clear()
        self.logger.info("画像解析キャッシュをクリアしました")
    
    def get_cache_stats(self) -> Dict[str, int]:
        """キャッシュ統計の取得"""
        return {
            'cached_results': len(self._analysis_cache),
            'available_ocr_engines': len(self.available_ocr_engines)
        }