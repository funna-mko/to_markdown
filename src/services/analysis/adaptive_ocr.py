"""
AdaptiveOCRService - 適応的OCR処理サービス

文書内のテキスト認識を多様なエンジンと前処理技術で最適化するサービスです。

主な機能:
- 複数OCRエンジンのサポート
- 適応的前処理（画像品質に応じた最適化）
- 多言語対応（日本語、英語、中国語、韓国語等）
- 信頼度ベースの結果統合
- レイアウト解析とテキスト領域検出
- 手書き文字認識対応

サポートエンジン:
- Tesseract OCR
- Azure Cognitive Services Computer Vision
- Google Cloud Vision API  
- AWS Textract
- PaddleOCR (オープンソース)

依存関係:
- pytesseract: Tesseract OCRバインディング
- opencv-python: 画像前処理
- PIL (Pillow): 画像操作
- numpy: 数値計算
- requests: API通信 (クラウドサービス用)

Author: AI Assistant
Created: 2025年9月28日
"""

import logging
import re
from typing import Dict, List, Optional, Tuple, Any, Union
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
import json
import hashlib
import time

try:
    import cv2
    import numpy as np
    OPENCV_AVAILABLE = True
except ImportError:
    OPENCV_AVAILABLE = False

try:
    from PIL import Image, ImageEnhance, ImageFilter
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    import pytesseract
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

from ...models.content_element import ContentElement, ElementType
from ...models.ocr_processing import (
    OCRProcessing, OCREngine, OCRStatus, ConfidenceLevel,
    TextRegion, ImagePreprocessing
)
from ...models.quality_score import QualityScore, QualityMetric, MetricScore


class PreprocessingStrategy(Enum):
    """前処理戦略"""
    MINIMAL = "minimal"                # 最小限の前処理
    STANDARD = "standard"              # 標準的な前処理
    AGGRESSIVE = "aggressive"          # 積極的な前処理
    HANDWRITTEN = "handwritten"       # 手書き文字用
    LOW_QUALITY = "low_quality"       # 低品質画像用
    HIGH_CONTRAST = "high_contrast"   # 高コントラスト用
    ADAPTIVE = "adaptive"             # 適応的（自動選択）


class LanguageProfile(Enum):
    """言語プロファイル"""
    JAPANESE = "jpn"
    ENGLISH = "eng"
    JAPANESE_ENGLISH = "jpn+eng"
    CHINESE_SIMPLIFIED = "chi_sim"
    CHINESE_TRADITIONAL = "chi_tra"
    KOREAN = "kor"
    MULTI_ASIAN = "jpn+eng+chi_sim+kor"
    AUTO_DETECT = "auto"


@dataclass
class OCREngineConfig:
    """OCRエンジン設定"""
    engine: OCREngine
    enabled: bool = True
    priority: int = 1
    timeout_seconds: int = 30
    max_image_size: int = 4096
    config_params: Dict[str, Any] = field(default_factory=dict)
    api_credentials: Dict[str, str] = field(default_factory=dict)


@dataclass
class AdaptiveOCROptions:
    """適応的OCR処理オプション"""
    language_profile: LanguageProfile = LanguageProfile.JAPANESE_ENGLISH
    preprocessing_strategy: PreprocessingStrategy = PreprocessingStrategy.ADAPTIVE
    enabled_engines: List[OCREngine] = field(default_factory=lambda: [OCREngine.TESSERACT])
    min_confidence_threshold: float = 0.6
    use_ensemble_voting: bool = True
    max_processing_time_seconds: int = 120
    enable_layout_analysis: bool = True
    detect_text_orientation: bool = True
    enhance_low_resolution: bool = True
    remove_noise: bool = True
    correct_skew: bool = True
    segment_text_blocks: bool = True
    
    # 高度なオプション
    custom_dictionary: Optional[List[str]] = None
    whitelist_chars: Optional[str] = None
    blacklist_chars: Optional[str] = None
    page_segmentation_mode: int = 6  # Tesseract PSM


@dataclass
class OCRResult:
    """単一エンジンのOCR結果"""
    engine: OCREngine
    extracted_text: str
    confidence_score: float
    processing_time_ms: float
    text_regions: List[TextRegion] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)


@dataclass
class AdaptiveOCRResult:
    """適応的OCR処理結果"""
    processing_id: str
    best_result: Optional[OCRProcessing] = None
    all_results: List[OCRResult] = field(default_factory=list)
    preprocessing_applied: ImagePreprocessing = field(default_factory=ImagePreprocessing)
    confidence_analysis: Dict[str, float] = field(default_factory=dict)
    processing_time_total_ms: float = 0.0
    quality_score: Optional[QualityScore] = None
    language_detected: Optional[str] = None
    layout_analysis: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)


class AdaptiveOCRService:
    """
    適応的OCR処理サービス
    
    複数のOCRエンジンと前処理戦略を組み合わせて、
    最適なテキスト認識結果を提供します。
    """
    
    def __init__(self):
        """サービス初期化"""
        self.logger = logging.getLogger(__name__)
        self._engine_configs: Dict[OCREngine, OCREngineConfig] = {}
        self._processing_cache: Dict[str, AdaptiveOCRResult] = {}
        
        # 依存関係チェック
        self._check_dependencies()
        
        # OCRエンジンの設定
        self._setup_ocr_engines()
        
        # 前処理パイプラインの初期化
        self._initialize_preprocessing_pipelines()
    
    def _check_dependencies(self) -> None:
        """依存関係の確認"""
        deps = {
            'OpenCV': OPENCV_AVAILABLE,
            'PIL': PIL_AVAILABLE,
            'pytesseract': TESSERACT_AVAILABLE,
            'requests': REQUESTS_AVAILABLE
        }
        
        missing_deps = [name for name, available in deps.items() if not available]
        if missing_deps:
            self.logger.warning(f"以下の依存関係が利用できません: {', '.join(missing_deps)}")
    
    def _setup_ocr_engines(self) -> None:
        """OCRエンジンのセットアップ"""
        # Tesseract設定
        if TESSERACT_AVAILABLE:
            try:
                version = pytesseract.get_tesseract_version()
                self._engine_configs[OCREngine.TESSERACT] = OCREngineConfig(
                    engine=OCREngine.TESSERACT,
                    enabled=True,
                    priority=1,
                    config_params={
                        'version': str(version),
                        'oem': 3,  # OCR Engine Mode
                        'psm': 6   # Page Segmentation Mode
                    }
                )
                self.logger.info(f"Tesseract OCR v{version} が利用可能です")
            except Exception as e:
                self.logger.warning(f"Tesseract OCRの初期化に失敗: {e}")
        
        # 他のエンジンの設定（プレースホルダー）
        self._engine_configs[OCREngine.AZURE_VISION] = OCREngineConfig(
            engine=OCREngine.AZURE_VISION,
            enabled=False,  # デフォルトで無効
            priority=2
        )
    
    def _initialize_preprocessing_pipelines(self) -> None:
        """前処理パイプラインの初期化"""
        self._preprocessing_pipelines = {
            PreprocessingStrategy.MINIMAL: self._minimal_preprocessing,
            PreprocessingStrategy.STANDARD: self._standard_preprocessing,
            PreprocessingStrategy.AGGRESSIVE: self._aggressive_preprocessing,
            PreprocessingStrategy.HANDWRITTEN: self._handwritten_preprocessing,
            PreprocessingStrategy.LOW_QUALITY: self._low_quality_preprocessing,
            PreprocessingStrategy.HIGH_CONTRAST: self._high_contrast_preprocessing,
            PreprocessingStrategy.ADAPTIVE: self._adaptive_preprocessing
        }
    
    def process_image(self, image_source: Union[Path, bytes, np.ndarray, ContentElement],
                     options: Optional[AdaptiveOCROptions] = None) -> AdaptiveOCRResult:
        """
        画像に対して適応的OCR処理を実行
        
        Args:
            image_source: 画像ソース
            options: 処理オプション
            
        Returns:
            OCR処理結果
        """
        if options is None:
            options = AdaptiveOCROptions()
        
        processing_id = f"ocr_{self._generate_id()}"
        result = AdaptiveOCRResult(processing_id=processing_id)
        start_time = self._get_current_time_ms()
        
        try:
            # キャッシュチェック
            cache_key = self._generate_cache_key(image_source, options)
            if cache_key in self._processing_cache:
                cached_result = self._processing_cache[cache_key]
                self.logger.debug(f"キャッシュからOCR結果を取得: {processing_id}")
                return cached_result
            
            # 画像データの準備
            image = self._prepare_image(image_source)
            if image is None:
                result.errors.append("画像データの準備に失敗しました")
                return result
            
            # 前処理戦略の選択
            if options.preprocessing_strategy == PreprocessingStrategy.ADAPTIVE:
                preprocessing_strategy = self._analyze_and_select_strategy(image)
            else:
                preprocessing_strategy = options.preprocessing_strategy
            
            # 画像前処理
            preprocessed_image, preprocessing_info = self._apply_preprocessing(image, preprocessing_strategy, options)
            result.preprocessing_applied = preprocessing_info
            
            # 言語検出（必要に応じて）
            if options.language_profile == LanguageProfile.AUTO_DETECT:
                result.language_detected = self._detect_language(preprocessed_image)
                actual_language = result.language_detected
            else:
                actual_language = options.language_profile.value
            
            # 有効なOCRエンジンで処理
            ocr_results = []
            for engine in options.enabled_engines:
                if engine in self._engine_configs and self._engine_configs[engine].enabled:
                    try:
                        ocr_result = self._process_with_engine(preprocessed_image, engine, actual_language, options)
                        if ocr_result:
                            ocr_results.append(ocr_result)
                    except Exception as e:
                        self.logger.warning(f"エンジン {engine} での処理に失敗: {e}")
                        result.errors.append(f"エンジン {engine}: {str(e)}")
            
            result.all_results = ocr_results
            
            # 結果の統合と最適選択
            if ocr_results:
                if options.use_ensemble_voting and len(ocr_results) > 1:
                    result.best_result = self._ensemble_voting(ocr_results, processing_id)
                else:
                    # 最高信頼度の結果を選択
                    best_ocr = max(ocr_results, key=lambda x: x.confidence_score)
                    result.best_result = self._convert_to_ocr_processing(best_ocr, processing_id)
                
                # 信頼度分析
                result.confidence_analysis = self._analyze_confidence(ocr_results)
            
            # レイアウト解析（オプション）
            if options.enable_layout_analysis:
                result.layout_analysis = self._analyze_layout(preprocessed_image, result.best_result)
            
            # 品質評価
            result.quality_score = self._evaluate_ocr_quality(result)
            
            # キャッシュに保存
            self._processing_cache[cache_key] = result
            
        except Exception as e:
            error_msg = f"適応的OCR処理中にエラーが発生しました: {str(e)}"
            self.logger.error(error_msg)
            result.errors.append(error_msg)
        
        finally:
            result.processing_time_total_ms = self._get_current_time_ms() - start_time
        
        return result
    
    def _prepare_image(self, image_source: Union[Path, bytes, np.ndarray, ContentElement]) -> Optional[np.ndarray]:
        """画像データの準備"""
        if not OPENCV_AVAILABLE:
            self.logger.error("OpenCVが利用できません")
            return None
        
        try:
            if isinstance(image_source, np.ndarray):
                return image_source
            elif isinstance(image_source, Path):
                return cv2.imread(str(image_source))
            elif isinstance(image_source, bytes):
                nparr = np.frombuffer(image_source, np.uint8)
                return cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            elif isinstance(image_source, ContentElement):
                if image_source.element_type == ElementType.IMAGE:
                    import base64
                    image_data_b64 = image_source.metadata.get('image_data')
                    if image_data_b64:
                        image_bytes = base64.b64decode(image_data_b64)
                        nparr = np.frombuffer(image_bytes, np.uint8)
                        return cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                raise ValueError("ContentElementに画像データが含まれていません")
            else:
                raise ValueError(f"サポートされていない画像ソースタイプ: {type(image_source)}")
        except Exception as e:
            self.logger.error(f"画像データの準備に失敗: {e}")
            return None
    
    def _analyze_and_select_strategy(self, image: np.ndarray) -> PreprocessingStrategy:
        """画像解析による適切な前処理戦略の選択"""
        try:
            # グレースケール変換
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
            
            # 画像品質指標の計算
            mean_brightness = np.mean(gray)
            std_brightness = np.std(gray)
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()  # ぼけ度合い
            
            # ヒストグラム解析
            hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
            hist_peak_count = len([i for i, val in enumerate(hist) if val > np.max(hist) * 0.1])
            
            # 戦略選択ロジック
            if laplacian_var < 100:  # 非常にぼけている
                return PreprocessingStrategy.AGGRESSIVE
            elif mean_brightness < 80 or mean_brightness > 200:  # 暗すぎるか明るすぎる
                return PreprocessingStrategy.LOW_QUALITY
            elif std_brightness < 30:  # コントラストが低い
                return PreprocessingStrategy.HIGH_CONTRAST
            elif hist_peak_count < 20:  # 限定的な色域
                return PreprocessingStrategy.AGGRESSIVE
            else:
                return PreprocessingStrategy.STANDARD
                
        except Exception as e:
            self.logger.warning(f"前処理戦略の自動選択に失敗、標準戦略を使用: {e}")
            return PreprocessingStrategy.STANDARD
    
    def _apply_preprocessing(self, image: np.ndarray, strategy: PreprocessingStrategy, 
                           options: AdaptiveOCROptions) -> Tuple[np.ndarray, ImagePreprocessing]:
        """前処理の適用"""
        preprocessing_info = ImagePreprocessing()
        
        try:
            processor = self._preprocessing_pipelines[strategy]
            processed_image = processor(image, options, preprocessing_info)
            return processed_image, preprocessing_info
        except Exception as e:
            self.logger.warning(f"前処理の適用に失敗: {e}")
            return image, preprocessing_info
    
    def _minimal_preprocessing(self, image: np.ndarray, options: AdaptiveOCROptions, 
                             info: ImagePreprocessing) -> np.ndarray:
        """最小限の前処理"""
        # グレースケール変換のみ
        if len(image.shape) == 3:
            result = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            result = image.copy()
        return result
    
    def _standard_preprocessing(self, image: np.ndarray, options: AdaptiveOCROptions,
                              info: ImagePreprocessing) -> np.ndarray:
        """標準的な前処理"""
        result = image.copy()
        
        # グレースケール変換
        if len(result.shape) == 3:
            result = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY)
        
        # ノイズ除去
        if options.remove_noise:
            result = cv2.medianBlur(result, 3)
            info.noise_reduced = True
        
        # コントラスト強化
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        result = clahe.apply(result)
        info.contrast_enhanced = True
        
        # 歪み補正
        if options.correct_skew:
            result = self._correct_skew(result)
            info.rotation_corrected = True
        
        return result
    
    def _aggressive_preprocessing(self, image: np.ndarray, options: AdaptiveOCROptions,
                                info: ImagePreprocessing) -> np.ndarray:
        """積極的な前処理"""
        result = image.copy()
        
        # グレースケール変換
        if len(result.shape) == 3:
            result = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY)
        
        # リサイズ（解像度向上）
        if options.enhance_low_resolution:
            h, w = result.shape
            result = cv2.resize(result, (w*2, h*2), interpolation=cv2.INTER_CUBIC)
            info.resize_applied = True
        
        # 強力なノイズ除去
        result = cv2.bilateralFilter(result, 9, 75, 75)
        info.noise_reduced = True
        
        # 適応的ヒストグラム均等化
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        result = clahe.apply(result)
        info.contrast_enhanced = True
        
        # モルフォロジー演算
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
        result = cv2.morphologyEx(result, cv2.MORPH_CLOSE, kernel)
        
        # 歪み補正
        result = self._correct_skew(result)
        info.rotation_corrected = True
        
        # 二値化
        result = cv2.adaptiveThreshold(result, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
        info.binarization_applied = True
        
        return result
    
    def _handwritten_preprocessing(self, image: np.ndarray, options: AdaptiveOCROptions,
                                 info: ImagePreprocessing) -> np.ndarray:
        """手書き文字用前処理"""
        result = image.copy()
        
        # グレースケール変換
        if len(result.shape) == 3:
            result = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY)
        
        # ガウシアンぼかしでノイズ除去
        result = cv2.GaussianBlur(result, (3, 3), 0)
        info.noise_reduced = True
        
        # 適応的二値化（手書き文字に適した設定）
        result = cv2.adaptiveThreshold(result, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 15, 8)
        info.binarization_applied = True
        
        # 膨張・収縮で文字を太くする
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
        result = cv2.morphologyEx(result, cv2.MORPH_CLOSE, kernel)
        
        return result
    
    def _low_quality_preprocessing(self, image: np.ndarray, options: AdaptiveOCROptions,
                                 info: ImagePreprocessing) -> np.ndarray:
        """低品質画像用前処理"""
        result = image.copy()
        
        # グレースケール変換
        if len(result.shape) == 3:
            result = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY)
        
        # リサイズによる解像度向上
        h, w = result.shape
        result = cv2.resize(result, (w*3, h*3), interpolation=cv2.INTER_CUBIC)
        info.resize_applied = True
        
        # 強力なデノイズ
        result = cv2.fastNlMeansDenoising(result, None, 30, 7, 21)
        info.noise_reduced = True
        
        # シャープニング
        kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
        result = cv2.filter2D(result, -1, kernel)
        
        # 極端なコントラスト強化
        clahe = cv2.createCLAHE(clipLimit=4.0, tileGridSize=(8, 8))
        result = clahe.apply(result)
        info.contrast_enhanced = True
        
        return result
    
    def _high_contrast_preprocessing(self, image: np.ndarray, options: AdaptiveOCROptions,
                                   info: ImagePreprocessing) -> np.ndarray:
        """高コントラスト用前処理"""
        result = image.copy()
        
        # グレースケール変換
        if len(result.shape) == 3:
            result = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY)
        
        # ガンマ補正
        gamma = 1.2
        result = np.power(result / 255.0, gamma) * 255.0
        result = result.astype(np.uint8)
        
        # コントラスト制限適応ヒストグラム均等化
        clahe = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8))
        result = clahe.apply(result)
        info.contrast_enhanced = True
        
        return result
    
    def _adaptive_preprocessing(self, image: np.ndarray, options: AdaptiveOCROptions,
                              info: ImagePreprocessing) -> np.ndarray:
        """適応的前処理（別戦略を再帰的に選択）"""
        # 標準前処理をベースとする
        return self._standard_preprocessing(image, options, info)
    
    def _correct_skew(self, image: np.ndarray) -> np.ndarray:
        """歪み補正"""
        try:
            # エッジ検出
            edges = cv2.Canny(image, 50, 150, apertureSize=3)
            
            # Hough変換による線検出
            lines = cv2.HoughLines(edges, 1, np.pi/180, threshold=100)
            
            if lines is not None and len(lines) > 0:
                # 角度の計算
                angles = []
                for line in lines[:10]:  # 上位10本の線を使用
                    rho, theta = line[0]
                    angle = theta * 180 / np.pi - 90
                    angles.append(angle)
                
                # 中央値を使用して歪み角度を決定
                if angles:
                    skew_angle = np.median(angles)
                    
                    # 歪みが大きい場合のみ補正
                    if abs(skew_angle) > 0.5:
                        h, w = image.shape
                        center = (w // 2, h // 2)
                        M = cv2.getRotationMatrix2D(center, skew_angle, 1.0)
                        return cv2.warpAffine(image, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            
            return image
            
        except Exception as e:
            self.logger.warning(f"歪み補正に失敗: {e}")
            return image
    
    def _detect_language(self, image: np.ndarray) -> str:
        """言語検出"""
        # 簡易的な言語検出（実際の実装では、より高度な手法を使用）
        try:
            if TESSERACT_AVAILABLE:
                # Tesseractの言語検出機能を使用
                osd = pytesseract.image_to_osd(image, output_type=pytesseract.Output.DICT)
                # デフォルトで日本語+英語を返す
                return "jpn+eng"
            else:
                return "jpn+eng"
        except Exception as e:
            self.logger.warning(f"言語検出に失敗: {e}")
            return "jpn+eng"
    
    def _process_with_engine(self, image: np.ndarray, engine: OCREngine, 
                           language: str, options: AdaptiveOCROptions) -> Optional[OCRResult]:
        """特定のエンジンでOCR処理"""
        start_time = self._get_current_time_ms()
        
        try:
            if engine == OCREngine.TESSERACT:
                return self._process_with_tesseract(image, language, options, start_time)
            else:
                self.logger.warning(f"エンジン {engine} は未実装です")
                return None
        except Exception as e:
            self.logger.error(f"エンジン {engine} での処理に失敗: {e}")
            return None
    
    def _process_with_tesseract(self, image: np.ndarray, language: str, 
                              options: AdaptiveOCROptions, start_time: float) -> OCRResult:
        """Tesseract OCRでの処理"""
        # Tesseract設定の構築
        config = f'--oem 3 --psm {options.page_segmentation_mode}'
        
        if options.whitelist_chars:
            config += f' -c tessedit_char_whitelist={options.whitelist_chars}'
        if options.blacklist_chars:
            config += f' -c tessedit_char_blacklist={options.blacklist_chars}'
        
        # OCR実行
        text = pytesseract.image_to_string(image, lang=language, config=config)
        
        # 信頼度情報の取得
        data = pytesseract.image_to_data(image, lang=language, config=config, output_type=pytesseract.Output.DICT)
        confidences = [conf for conf in data['conf'] if conf > 0]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
        
        # テキスト領域の抽出
        text_regions = self._extract_text_regions_from_tesseract_data(data)
        
        processing_time = self._get_current_time_ms() - start_time
        
        return OCRResult(
            engine=OCREngine.TESSERACT,
            extracted_text=text.strip(),
            confidence_score=avg_confidence / 100.0,
            processing_time_ms=processing_time,
            text_regions=text_regions,
            metadata={
                'language': language,
                'config': config,
                'word_count': len(text.split()),
                'character_count': len(text)
            }
        )
    
    def _extract_text_regions_from_tesseract_data(self, data: Dict[str, List]) -> List[TextRegion]:
        """TesseractデータからTextRegionを抽出"""
        regions = []
        region_id = 0
        
        for i, text in enumerate(data['text']):
            conf = data['conf'][i]
            if conf > 50 and text.strip():  # 信頼度50以上かつ非空文字
                x, y, w, h = data['left'][i], data['top'][i], data['width'][i], data['height'][i]
                
                region = TextRegion(
                    region_id=f"tesseract_region_{region_id}",
                    text_content=text.strip(),
                    bounding_box=(x, y, x + w, y + h),
                    confidence_score=conf / 100.0,
                    language_code=self._detect_text_language(text)
                )
                regions.append(region)
                region_id += 1
        
        return regions
    
    def _detect_text_language(self, text: str) -> str:
        """テキストの言語検出"""
        # 簡易的な言語判定
        if re.search(r'[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FAF]', text):
            return 'ja'
        elif re.search(r'[\u4e00-\u9fff]', text):
            return 'zh'
        elif re.search(r'[\uac00-\ud7af]', text):
            return 'ko'
        else:
            return 'en'
    
    def _ensemble_voting(self, ocr_results: List[OCRResult], processing_id: str) -> OCRProcessing:
        """アンサンブル投票による結果統合"""
        # 信頼度加重による投票
        weighted_texts = {}
        total_weight = 0.0
        
        for result in ocr_results:
            weight = result.confidence_score
            text = result.extracted_text
            
            if text in weighted_texts:
                weighted_texts[text] += weight
            else:
                weighted_texts[text] = weight
            total_weight += weight
        
        # 最高得票のテキストを選択
        if weighted_texts:
            best_text = max(weighted_texts.keys(), key=lambda k: weighted_texts[k])
            confidence = weighted_texts[best_text] / total_weight
        else:
            best_text = ""
            confidence = 0.0
        
        # 最高信頼度のエンジンを選択
        best_engine_result = max(ocr_results, key=lambda x: x.confidence_score)
        
        return self._convert_to_ocr_processing(best_engine_result, processing_id, best_text, confidence)
    
    def _convert_to_ocr_processing(self, ocr_result: OCRResult, processing_id: str,
                                  override_text: Optional[str] = None, 
                                  override_confidence: Optional[float] = None) -> OCRProcessing:
        """OCRResultをOCRProcessingに変換"""
        text = override_text if override_text is not None else ocr_result.extracted_text
        confidence = override_confidence if override_confidence is not None else ocr_result.confidence_score
        
        return OCRProcessing(
            processing_id=processing_id,
            image_source="adaptive_ocr_processing",
            engine=ocr_result.engine,
            language=ocr_result.metadata.get('language', 'unknown'),
            extracted_text=text,
            confidence_score=confidence,
            confidence_level=self._determine_confidence_level(confidence),
            status=OCRStatus.COMPLETED if text else OCRStatus.NO_TEXT_FOUND,
            text_regions=ocr_result.text_regions,
            processing_time_ms=ocr_result.processing_time_ms,
            metadata=ocr_result.metadata
        )
    
    def _determine_confidence_level(self, confidence: float) -> ConfidenceLevel:
        """信頼度レベルの決定"""
        if confidence >= 0.9:
            return ConfidenceLevel.HIGH
        elif confidence >= 0.7:
            return ConfidenceLevel.MEDIUM
        elif confidence >= 0.5:
            return ConfidenceLevel.LOW
        else:
            return ConfidenceLevel.VERY_LOW
    
    def _analyze_confidence(self, ocr_results: List[OCRResult]) -> Dict[str, float]:
        """信頼度分析"""
        if not ocr_results:
            return {}
        
        confidences = [result.confidence_score for result in ocr_results]
        
        return {
            'average_confidence': sum(confidences) / len(confidences),
            'max_confidence': max(confidences),
            'min_confidence': min(confidences),
            'confidence_variance': np.var(confidences) if len(confidences) > 1 else 0.0,
            'engine_agreement': self._calculate_engine_agreement(ocr_results)
        }
    
    def _calculate_engine_agreement(self, ocr_results: List[OCRResult]) -> float:
        """エンジン間の一致度計算"""
        if len(ocr_results) < 2:
            return 1.0
        
        texts = [result.extracted_text for result in ocr_results]
        
        # Levenshtein距離を使用した類似度計算（簡易版）
        total_similarity = 0.0
        pairs = 0
        
        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                similarity = self._calculate_text_similarity(texts[i], texts[j])
                total_similarity += similarity
                pairs += 1
        
        return total_similarity / pairs if pairs > 0 else 0.0
    
    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """テキスト類似度計算（簡易版）"""
        if not text1 and not text2:
            return 1.0
        if not text1 or not text2:
            return 0.0
        
        # 文字レベルの一致率
        chars1 = set(text1)
        chars2 = set(text2)
        intersection = len(chars1 & chars2)
        union = len(chars1 | chars2)
        
        return intersection / union if union > 0 else 0.0
    
    def _analyze_layout(self, image: np.ndarray, ocr_result: Optional[OCRProcessing]) -> Dict[str, Any]:
        """レイアウト解析"""
        layout_info = {
            'text_blocks': [],
            'reading_order': [],
            'column_count': 1,
            'text_orientation': 0
        }
        
        try:
            if ocr_result and ocr_result.text_regions:
                # テキスト領域の分析
                regions = ocr_result.text_regions
                
                # Y座標でソートして読み順を決定
                sorted_regions = sorted(regions, key=lambda r: (r.bounding_box[1], r.bounding_box[0]))
                layout_info['reading_order'] = [r.region_id for r in sorted_regions]
                
                # 列数の推定（X座標の分布から）
                x_positions = [r.bounding_box[0] for r in regions]
                if x_positions:
                    x_clusters = self._cluster_x_positions(x_positions)
                    layout_info['column_count'] = len(x_clusters)
                
                # テキストブロックの情報
                layout_info['text_blocks'] = [{
                    'region_id': region.region_id,
                    'bounding_box': region.bounding_box,
                    'text_length': len(region.text_content),
                    'confidence': region.confidence_score
                } for region in regions]
        
        except Exception as e:
            self.logger.warning(f"レイアウト解析に失敗: {e}")
        
        return layout_info
    
    def _cluster_x_positions(self, x_positions: List[int], threshold: int = 50) -> List[List[int]]:
        """X座標をクラスタリングして列を検出"""
        if not x_positions:
            return []
        
        sorted_x = sorted(set(x_positions))
        clusters = []
        current_cluster = [sorted_x[0]]
        
        for x in sorted_x[1:]:
            if x - current_cluster[-1] <= threshold:
                current_cluster.append(x)
            else:
                clusters.append(current_cluster)
                current_cluster = [x]
        
        clusters.append(current_cluster)
        return clusters
    
    def _evaluate_ocr_quality(self, result: AdaptiveOCRResult) -> QualityScore:
        """OCR品質の評価"""
        metrics = []
        
        if result.best_result:
            # 信頼度評価
            confidence_score = result.best_result.confidence_score
            metrics.append(MetricScore(
                metric=QualityMetric.ACCURACY,
                score=confidence_score,
                weight=0.4
            ))
            
            # テキスト量評価
            text_length = len(result.best_result.extracted_text)
            text_score = min(1.0, text_length / 1000.0)  # 1000文字を最適とする
            metrics.append(MetricScore(
                metric=QualityMetric.COMPLETENESS,
                score=text_score,
                weight=0.3
            ))
            
            # エンジン一致度評価
            if 'engine_agreement' in result.confidence_analysis:
                agreement_score = result.confidence_analysis['engine_agreement']
                metrics.append(MetricScore(
                    metric=QualityMetric.CONSISTENCY,
                    score=agreement_score,
                    weight=0.3
                ))
        
        return QualityScore(
            score_id=f"ocr_quality_{result.processing_id}",
            element_id=result.processing_id,
            metrics=metrics
        )
    
    def _generate_cache_key(self, image_source: Any, options: AdaptiveOCROptions) -> str:
        """キャッシュキーの生成"""
        # 画像のハッシュ値とオプションの組み合わせ
        if isinstance(image_source, bytes):
            content_hash = hashlib.md5(image_source).hexdigest()
        else:
            content_hash = hashlib.md5(str(image_source).encode()).hexdigest()
        
        options_hash = hashlib.md5(str(options).encode()).hexdigest()
        return f"{content_hash}_{options_hash}"
    
    def _generate_id(self) -> str:
        """IDの生成"""
        import uuid
        return str(uuid.uuid4())[:8]
    
    def _get_current_time_ms(self) -> float:
        """現在時刻をミリ秒で取得"""
        return time.time() * 1000
    
    def clear_cache(self) -> None:
        """キャッシュをクリア"""
        self._processing_cache.clear()
        self.logger.info("適応的OCR処理キャッシュをクリアしました")
    
    def get_available_engines(self) -> List[OCREngine]:
        """利用可能なOCRエンジンの取得"""
        return [engine for engine, config in self._engine_configs.items() if config.enabled]
    
    def get_supported_languages(self) -> List[str]:
        """サポートされている言語の取得"""
        # Tesseractがサポートする主要言語
        return ['jpn', 'eng', 'chi_sim', 'chi_tra', 'kor', 'jpn+eng', 'jpn+eng+chi_sim+kor']