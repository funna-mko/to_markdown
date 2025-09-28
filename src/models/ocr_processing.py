"""
OCR処理モデル
OCR処理情報を管理するモデル
"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import uuid


class OCREngine(Enum):
    """OCRエンジンの種類"""
    TESSERACT = "TESSERACT"         # Tesseract OCR
    AZURE_COGNITIVE = "AZURE_COGNITIVE"  # Azure Cognitive Services
    GOOGLE_VISION = "GOOGLE_VISION"     # Google Cloud Vision API
    AWS_TEXTRACT = "AWS_TEXTRACT"      # Amazon Textract
    PADDLEOCR = "PADDLEOCR"           # PaddleOCR
    EASYOCR = "EASYOCR"              # EasyOCR


class OCRStatus(Enum):
    """OCR処理状態"""
    PENDING = "PENDING"             # 処理待機
    PREPROCESSING = "PREPROCESSING"  # 前処理中
    PROCESSING = "PROCESSING"       # OCR処理中
    POSTPROCESSING = "POSTPROCESSING"  # 後処理中
    COMPLETED = "COMPLETED"         # 処理完了
    FAILED = "FAILED"              # 処理失敗


class ConfidenceLevel(Enum):
    """信頼度レベル"""
    VERY_HIGH = "VERY_HIGH"         # 非常に高い（90-100%）
    HIGH = "HIGH"                   # 高い（75-89%）
    MEDIUM = "MEDIUM"              # 中程度（50-74%）
    LOW = "LOW"                    # 低い（25-49%）
    VERY_LOW = "VERY_LOW"          # 非常に低い（0-24%）


class OCRProcessingError(Exception):
    """OCR処理関連のエラー"""
    pass


@dataclass
class TextRegion:
    """テキスト領域"""
    region_id: str                          # 領域ID
    text: str                               # 認識されたテキスト
    confidence: float = 0.0                 # 信頼度（0.0-100.0）
    bounding_box: Tuple[int, int, int, int] = (0, 0, 0, 0)  # 境界ボックス（x, y, width, height）
    language: str = "ja"                    # 言語コード
    
    def __post_init__(self):
        """初期化後の処理"""
        if not self.region_id:
            self.region_id = str(uuid.uuid4())
    
    def get_confidence_level(self) -> ConfidenceLevel:
        """信頼度レベルを取得"""
        if self.confidence >= 90.0:
            return ConfidenceLevel.VERY_HIGH
        elif self.confidence >= 75.0:
            return ConfidenceLevel.HIGH
        elif self.confidence >= 50.0:
            return ConfidenceLevel.MEDIUM
        elif self.confidence >= 25.0:
            return ConfidenceLevel.LOW
        else:
            return ConfidenceLevel.VERY_LOW
    
    def get_area(self) -> int:
        """境界ボックスの面積を取得"""
        x, y, width, height = self.bounding_box
        return width * height
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式への変換"""
        return {
            'region_id': self.region_id,
            'text': self.text,
            'confidence': self.confidence,
            'confidence_level': self.get_confidence_level().value,
            'bounding_box': list(self.bounding_box),
            'language': self.language,
            'area': self.get_area()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TextRegion':
        """辞書からの復元"""
        bounding_box = tuple(data.get('bounding_box', [0, 0, 0, 0]))
        
        return cls(
            region_id=data['region_id'],
            text=data.get('text', ''),
            confidence=data.get('confidence', 0.0),
            bounding_box=bounding_box,
            language=data.get('language', 'ja')
        )


@dataclass
class ImagePreprocessing:
    """画像前処理情報"""
    applied_filters: List[str] = field(default_factory=list)  # 適用したフィルタ
    original_size: Tuple[int, int] = (0, 0)                  # 元サイズ
    processed_size: Tuple[int, int] = (0, 0)                 # 処理後サイズ
    dpi: int = 0                                            # DPI
    color_space: str = "RGB"                                # 色空間
    enhancement_applied: bool = False                        # 拡張処理適用フラグ
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式への変換"""
        return {
            'applied_filters': self.applied_filters.copy(),
            'original_size': list(self.original_size),
            'processed_size': list(self.processed_size),
            'dpi': self.dpi,
            'color_space': self.color_space,
            'enhancement_applied': self.enhancement_applied
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ImagePreprocessing':
        """辞書からの復元"""
        original_size = tuple(data.get('original_size', [0, 0]))
        processed_size = tuple(data.get('processed_size', [0, 0]))
        
        return cls(
            applied_filters=data.get('applied_filters', []),
            original_size=original_size,
            processed_size=processed_size,
            dpi=data.get('dpi', 0),
            color_space=data.get('color_space', 'RGB'),
            enhancement_applied=data.get('enhancement_applied', False)
        )


@dataclass
class OCRProcessing:
    """
    OCR処理情報を管理するモデル
    
    画像からのテキスト認識処理、前処理・後処理、
    信頼度評価、適応的OCR戦略を管理する
    """
    processing_id: str                                      # 処理ID
    source_image_path: str                                  # ソース画像パス
    ocr_engine: OCREngine                                   # 使用OCRエンジン
    status: OCRStatus = OCRStatus.PENDING                   # 処理状態
    text_regions: List[TextRegion] = field(default_factory=list)  # テキスト領域一覧
    preprocessing: Optional[ImagePreprocessing] = None       # 前処理情報
    started_at: Optional[datetime] = None                   # 開始日時
    completed_at: Optional[datetime] = None                 # 完了日時
    extracted_text: str = ""                               # 抽出されたテキスト
    overall_confidence: float = 0.0                        # 全体信頼度
    processing_options: Dict[str, Any] = field(default_factory=dict)  # 処理オプション
    error_message: str = ""                                # エラーメッセージ
    metadata: Dict[str, Any] = field(default_factory=dict)  # メタデータ
    
    def __post_init__(self):
        """初期化後の処理"""
        self._validate_processing()
        self._set_default_options()
    
    def _validate_processing(self) -> None:
        """処理情報の検証"""
        if not self.processing_id:
            raise OCRProcessingError("処理IDは必須です")
        
        if not self.source_image_path:
            raise OCRProcessingError("ソース画像パスは必須です")
        
        if not isinstance(self.ocr_engine, OCREngine):
            raise OCRProcessingError(f"無効なOCRエンジン: {self.ocr_engine}")
        
        # 画像ファイルの存在確認
        image_path = Path(self.source_image_path)
        if not image_path.exists():
            # ファイルが存在しない場合は警告のみ（テスト環境対応）
            pass
    
    def _set_default_options(self) -> None:
        """デフォルトオプションを設定"""
        if not self.processing_options:
            self.processing_options = {
                'language': 'jpn+eng',          # 日本語+英語
                'page_segmentation_mode': 6,     # 単一ブロック
                'ocr_engine_mode': 3,           # デフォルト+LSTM
                'min_confidence': 30.0,         # 最小信頼度
                'preprocessing_enabled': True,   # 前処理有効
                'postprocessing_enabled': True,  # 後処理有効
                'adaptive_threshold': True       # 適応的閾値処理
            }
    
    def start_processing(self) -> None:
        """処理を開始"""
        if self.status != OCRStatus.PENDING:
            raise OCRProcessingError(f"処理は既に開始されています（状態: {self.status.value}）")
        
        self.status = OCRStatus.PREPROCESSING
        self.started_at = datetime.now()
    
    def start_ocr_processing(self) -> None:
        """OCR処理段階を開始"""
        self.status = OCRStatus.PROCESSING
    
    def start_postprocessing(self) -> None:
        """後処理段階を開始"""
        self.status = OCRStatus.POSTPROCESSING
    
    def complete_processing(self) -> None:
        """処理を完了"""
        if self.status not in [OCRStatus.PROCESSING, OCRStatus.POSTPROCESSING]:
            raise OCRProcessingError(f"処理中でない状態では完了できません（状態: {self.status.value}）")
        
        self.status = OCRStatus.COMPLETED
        self.completed_at = datetime.now()
        
        # 全体信頼度を計算
        self._calculate_overall_confidence()
        
        # 抽出テキストを統合
        self._consolidate_extracted_text()
    
    def fail_processing(self, error_message: str) -> None:
        """処理を失敗状態にする"""
        self.status = OCRStatus.FAILED
        self.completed_at = datetime.now()
        self.error_message = error_message
    
    def add_text_region(self, text_region: TextRegion) -> None:
        """テキスト領域を追加"""
        self.text_regions.append(text_region)
    
    def remove_text_region(self, region_id: str) -> bool:
        """テキスト領域を削除"""
        for i, region in enumerate(self.text_regions):
            if region.region_id == region_id:
                del self.text_regions[i]
                return True
        return False
    
    def get_text_region(self, region_id: str) -> Optional[TextRegion]:
        """テキスト領域を取得"""
        for region in self.text_regions:
            if region.region_id == region_id:
                return region
        return None
    
    def _calculate_overall_confidence(self) -> None:
        """全体信頼度を計算"""
        if not self.text_regions:
            self.overall_confidence = 0.0
            return
        
        # 面積重み付き平均を計算
        total_weighted_confidence = 0.0
        total_area = 0
        
        for region in self.text_regions:
            area = region.get_area()
            if area > 0:
                total_weighted_confidence += region.confidence * area
                total_area += area
        
        if total_area > 0:
            self.overall_confidence = total_weighted_confidence / total_area
        else:
            # 面積情報がない場合は単純平均
            confidences = [region.confidence for region in self.text_regions]
            self.overall_confidence = sum(confidences) / len(confidences)
    
    def _consolidate_extracted_text(self) -> None:
        """抽出テキストを統合"""
        if not self.text_regions:
            self.extracted_text = ""
            return
        
        # Y座標で領域をソート（上から下へ）
        sorted_regions = sorted(self.text_regions, 
                              key=lambda r: r.bounding_box[1])
        
        text_lines = []
        current_line_y = None
        current_line_texts = []
        
        for region in sorted_regions:
            x, y, width, height = region.bounding_box
            
            # 同一行判定（Y座標の差が小さい）
            if current_line_y is None or abs(y - current_line_y) <= height * 0.5:
                current_line_texts.append((x, region.text))
                current_line_y = y
            else:
                # 新しい行
                if current_line_texts:
                    # X座標でソート（左から右へ）
                    current_line_texts.sort(key=lambda t: t[0])
                    line_text = " ".join(t[1] for t in current_line_texts)
                    text_lines.append(line_text)
                
                current_line_texts = [(x, region.text)]
                current_line_y = y
        
        # 最後の行を追加
        if current_line_texts:
            current_line_texts.sort(key=lambda t: t[0])
            line_text = " ".join(t[1] for t in current_line_texts)
            text_lines.append(line_text)
        
        self.extracted_text = "\n".join(text_lines)
    
    def apply_confidence_filter(self, min_confidence: float) -> None:
        """信頼度フィルタを適用"""
        self.text_regions = [region for region in self.text_regions 
                           if region.confidence >= min_confidence]
        
        # 再統合
        if self.status == OCRStatus.COMPLETED:
            self._calculate_overall_confidence()
            self._consolidate_extracted_text()
    
    def get_low_confidence_regions(self, threshold: float = 50.0) -> List[TextRegion]:
        """低信頼度領域を取得"""
        return [region for region in self.text_regions 
                if region.confidence < threshold]
    
    def get_high_confidence_regions(self, threshold: float = 80.0) -> List[TextRegion]:
        """高信頼度領域を取得"""
        return [region for region in self.text_regions 
                if region.confidence >= threshold]
    
    def get_processing_duration(self) -> Optional[float]:
        """処理時間を取得（秒）"""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None
    
    def get_text_region_count(self) -> int:
        """テキスト領域数を取得"""
        return len(self.text_regions)
    
    def get_extracted_text_length(self) -> int:
        """抽出テキスト長を取得"""
        return len(self.extracted_text)
    
    def is_completed(self) -> bool:
        """処理が完了しているかどうか"""
        return self.status == OCRStatus.COMPLETED
    
    def is_failed(self) -> bool:
        """処理が失敗しているかどうか"""
        return self.status == OCRStatus.FAILED
    
    def get_confidence_distribution(self) -> Dict[ConfidenceLevel, int]:
        """信頼度分布を取得"""
        distribution = {level: 0 for level in ConfidenceLevel}
        
        for region in self.text_regions:
            level = region.get_confidence_level()
            distribution[level] += 1
        
        return distribution
    
    def set_preprocessing_info(self, preprocessing: ImagePreprocessing) -> None:
        """前処理情報を設定"""
        self.preprocessing = preprocessing
    
    def update_processing_options(self, **options) -> None:
        """処理オプションを更新"""
        self.processing_options.update(options)
    
    def get_processing_option(self, key: str, default: Any = None) -> Any:
        """処理オプションを取得"""
        return self.processing_options.get(key, default)
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式への変換"""
        result = {
            'processing_id': self.processing_id,
            'source_image_path': self.source_image_path,
            'ocr_engine': self.ocr_engine.value,
            'status': self.status.value,
            'text_regions': [region.to_dict() for region in self.text_regions],
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'extracted_text': self.extracted_text,
            'overall_confidence': self.overall_confidence,
            'processing_options': self.processing_options.copy(),
            'error_message': self.error_message,
            'metadata': self.metadata.copy(),
            'region_count': self.get_text_region_count(),
            'text_length': self.get_extracted_text_length(),
            'processing_duration': self.get_processing_duration()
        }
        
        if self.preprocessing:
            result['preprocessing'] = self.preprocessing.to_dict()
        
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'OCRProcessing':
        """辞書からの復元"""
        started_at = None
        if data.get('started_at'):
            started_at = datetime.fromisoformat(data['started_at'])
        
        completed_at = None
        if data.get('completed_at'):
            completed_at = datetime.fromisoformat(data['completed_at'])
        
        ocr_engine = OCREngine(data['ocr_engine'])
        status = OCRStatus(data['status'])
        
        text_regions = [TextRegion.from_dict(region_data) 
                       for region_data in data.get('text_regions', [])]
        
        preprocessing = None
        if data.get('preprocessing'):
            preprocessing = ImagePreprocessing.from_dict(data['preprocessing'])
        
        return cls(
            processing_id=data['processing_id'],
            source_image_path=data['source_image_path'],
            ocr_engine=ocr_engine,
            status=status,
            text_regions=text_regions,
            preprocessing=preprocessing,
            started_at=started_at,
            completed_at=completed_at,
            extracted_text=data.get('extracted_text', ''),
            overall_confidence=data.get('overall_confidence', 0.0),
            processing_options=data.get('processing_options', {}),
            error_message=data.get('error_message', ''),
            metadata=data.get('metadata', {})
        )
    
    @classmethod
    def create_for_image(cls, image_path: str, 
                        ocr_engine: OCREngine = OCREngine.TESSERACT) -> 'OCRProcessing':
        """画像用OCR処理を作成"""
        processing_id = str(uuid.uuid4())
        return cls(
            processing_id=processing_id,
            source_image_path=image_path,
            ocr_engine=ocr_engine
        )
    
    def __str__(self) -> str:
        """文字列表現"""
        return f"OCRProcessing({self.processing_id}, {self.status.value})"
    
    def __repr__(self) -> str:
        """開発者向け文字列表現"""
        return (f"OCRProcessing(processing_id='{self.processing_id}', "
                f"engine={self.ocr_engine.value}, "
                f"status={self.status.value}, "
                f"regions={len(self.text_regions)}, "
                f"confidence={self.overall_confidence:.1f}%)")