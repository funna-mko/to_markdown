"""
モデルパッケージ初期化。

このモジュールは、ドキュメント→Markdown変換システムの
コアデータモデルを提供します。
"""

from .source_document import SourceDocument, FileType, DocumentValidationError
from .content_element import ContentElement, ElementType, ContentElementError, PositionInfo
from .conversion_rule import ConversionRule, TargetFormat, ConversionRuleError, ConversionRuleManager
from .markdown_output import MarkdownOutput, MarkdownOutputError, ConversionStats
from .processing_log import ProcessingLog, LogLevel, ProcessingLogError, LogManager
from .config_settings import ConfigSettings, ConfigSettingsError
from .batch_job import BatchJob, JobStatus, BatchJobError, ProgressInfo
from .quality_score import (
    QualityScore, QualityMetric, QualityLevel, QualityScoreError, 
    MetricScore, QualityScoreManager
)
from .flowchart_conversion import (
    FlowchartConversion, FlowchartType, NodeType, ConversionStatus,
    FlowchartConversionError, FlowchartNode, FlowchartConnection
)
from .ocr_processing import (
    OCRProcessing, OCREngine, OCRStatus, ConfidenceLevel,
    OCRProcessingError, TextRegion, ImagePreprocessing
)

__all__ = [
    # ソース文書関連
    'SourceDocument',
    'FileType', 
    'DocumentValidationError',
    
    # コンテンツ要素関連
    'ContentElement',
    'ElementType',
    'ContentElementError',
    'PositionInfo',
    
    # 変換ルール関連
    'ConversionRule',
    'TargetFormat',
    'ConversionRuleError',
    'ConversionRuleManager',
    
    # Markdown出力関連
    'MarkdownOutput',
    'MarkdownOutputError',
    'ConversionStats',
    
    # 処理ログ関連
    'ProcessingLog',
    'LogLevel',
    'ProcessingLogError',
    'LogManager',
    
    # 設定関連
    'ConfigSettings',
    'ConfigSettingsError',
    
    # バッチジョブ関連
    'BatchJob',
    'JobStatus',
    'BatchJobError',
    'ProgressInfo',
    
    # 品質スコア関連
    'QualityScore',
    'QualityMetric',
    'QualityLevel',
    'QualityScoreError',
    'MetricScore',
    'QualityScoreManager',
    
    # フローチャート変換関連
    'FlowchartConversion',
    'FlowchartType',
    'NodeType',
    'ConversionStatus',
    'FlowchartConversionError',
    'FlowchartNode',
    'FlowchartConnection',
    
    # OCR処理関連
    'OCRProcessing',
    'OCREngine',
    'OCRStatus',
    'ConfidenceLevel',
    'OCRProcessingError',
    'TextRegion',
    'ImagePreprocessing'
]
