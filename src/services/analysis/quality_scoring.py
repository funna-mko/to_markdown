"""
QualityScoringService - 品質スコアリングサービス

文書変換プロセスの各段階で品質を評価し、信頼性指標を提供するサービスです。

主な機能:
- 多次元品質評価（正確性、完全性、一貫性、可読性）
- コンテンツタイプ別品質基準
- 段階的品質追跡
- 品質劣化の検出
- 改善提案の生成
- 品質レポートの作成

評価対象:
- ソース文書の品質
- パース処理の品質
- OCR処理の品質
- 画像解析の品質
- Markdown変換の品質
- 最終出力の品質

依存関係:
- numpy: 統計計算
- scipy: 高度な統計解析 (オプション)

Author: AI Assistant
Created: 2025年9月28日
"""

import logging
import re
from typing import Dict, List, Optional, Tuple, Any, Union
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
import statistics
import math
import json
from datetime import datetime

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False

try:
    from scipy import stats
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False

from ...models.content_element import ContentElement, ElementType
from ...models.quality_score import (
    QualityScore, QualityMetric, QualityLevel, MetricScore, QualityScoreManager
)
from ...models.processing_log import ProcessingLog, LogLevel
from ...models.markdown_output import MarkdownOutput


class QualityDimension(Enum):
    """品質評価の次元"""
    ACCURACY = "accuracy"               # 正確性
    COMPLETENESS = "completeness"       # 完全性
    CONSISTENCY = "consistency"         # 一貫性
    READABILITY = "readability"         # 可読性
    FIDELITY = "fidelity"              # 忠実性
    EFFICIENCY = "efficiency"           # 効率性
    ROBUSTNESS = "robustness"          # 堅牢性


class QualityContext(Enum):
    """品質評価のコンテキスト"""
    SOURCE_DOCUMENT = "source_document"
    PARSING_PROCESS = "parsing_process"
    OCR_PROCESS = "ocr_process"
    IMAGE_ANALYSIS = "image_analysis"
    CONTENT_EXTRACTION = "content_extraction"
    MARKDOWN_CONVERSION = "markdown_conversion"
    FINAL_OUTPUT = "final_output"
    OVERALL_PIPELINE = "overall_pipeline"


@dataclass
class QualityBenchmark:
    """品質ベンチマーク"""
    context: QualityContext
    content_type: Optional[ElementType] = None
    minimum_thresholds: Dict[QualityMetric, float] = field(default_factory=dict)
    target_thresholds: Dict[QualityMetric, float] = field(default_factory=dict)
    weight_adjustments: Dict[QualityMetric, float] = field(default_factory=dict)
    custom_criteria: Dict[str, Any] = field(default_factory=dict)


@dataclass
class QualityAnalysisOptions:
    """品質解析オプション"""
    enable_detailed_analysis: bool = True
    generate_improvement_suggestions: bool = True
    compare_with_benchmarks: bool = True
    track_quality_trends: bool = True
    include_statistical_analysis: bool = True
    confidence_interval: float = 0.95
    outlier_detection: bool = True
    cross_validation: bool = False
    weight_by_content_importance: bool = True


@dataclass
class QualityInsight:
    """品質インサイト"""
    insight_id: str
    insight_type: str  # "strength", "weakness", "trend", "anomaly"
    description: str
    affected_metrics: List[QualityMetric]
    severity: str  # "low", "medium", "high", "critical"
    confidence: float
    recommendations: List[str] = field(default_factory=list)
    evidence: Dict[str, Any] = field(default_factory=dict)


@dataclass
class QualityTrend:
    """品質傾向情報"""
    metric: QualityMetric
    trend_direction: str  # "improving", "declining", "stable"
    trend_magnitude: float
    data_points: List[Tuple[datetime, float]] = field(default_factory=list)
    statistical_significance: Optional[float] = None


@dataclass
class QualityAssessmentResult:
    """品質評価結果"""
    assessment_id: str
    overall_score: QualityScore
    dimension_scores: Dict[QualityDimension, QualityScore] = field(default_factory=dict)
    context_scores: Dict[QualityContext, QualityScore] = field(default_factory=dict)
    quality_insights: List[QualityInsight] = field(default_factory=list)
    quality_trends: List[QualityTrend] = field(default_factory=list)
    benchmark_comparison: Dict[str, Any] = field(default_factory=dict)
    improvement_suggestions: List[str] = field(default_factory=list)
    statistical_summary: Dict[str, Any] = field(default_factory=dict)
    processing_time_ms: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


class QualityScoringService:
    """
    品質スコアリングサービス
    
    文書変換プロセス全体の品質を多次元的に評価し、
    改善のためのインサイトと提案を提供します。
    """
    
    def __init__(self):
        """サービス初期化"""
        self.logger = logging.getLogger(__name__)
        self.quality_manager = QualityScoreManager()
        self._quality_history: Dict[str, List[QualityScore]] = {}
        self._benchmarks: Dict[str, QualityBenchmark] = {}
        
        # 依存関係チェック
        self._check_dependencies()
        
        # デフォルトベンチマークの設定
        self._setup_default_benchmarks()
        
        # 統計分析エンジンの初期化
        self._initialize_statistical_engine()
    
    def _check_dependencies(self) -> None:
        """依存関係の確認"""
        deps = {
            'numpy': NUMPY_AVAILABLE,
            'scipy': SCIPY_AVAILABLE
        }
        
        missing_deps = [name for name, available in deps.items() if not available]
        if missing_deps:
            self.logger.warning(f"以下の依存関係が利用できません: {', '.join(missing_deps)}")
    
    def _setup_default_benchmarks(self) -> None:
        """デフォルトベンチマークの設定"""
        # ソース文書品質ベンチマーク
        self._benchmarks["source_document_text"] = QualityBenchmark(
            context=QualityContext.SOURCE_DOCUMENT,
            content_type=ElementType.TEXT,
            minimum_thresholds={
                QualityMetric.COMPLETENESS: 0.8,
                QualityMetric.ACCURACY: 0.9,
                QualityMetric.CONSISTENCY: 0.7
            },
            target_thresholds={
                QualityMetric.COMPLETENESS: 0.95,
                QualityMetric.ACCURACY: 0.98,
                QualityMetric.CONSISTENCY: 0.9
            }
        )
        
        # OCR処理品質ベンチマーク
        self._benchmarks["ocr_process"] = QualityBenchmark(
            context=QualityContext.OCR_PROCESS,
            minimum_thresholds={
                QualityMetric.ACCURACY: 0.7,
                QualityMetric.COMPLETENESS: 0.8,
                QualityMetric.CONSISTENCY: 0.6
            },
            target_thresholds={
                QualityMetric.ACCURACY: 0.9,
                QualityMetric.COMPLETENESS: 0.95,
                QualityMetric.CONSISTENCY: 0.85
            }
        )
        
        # 最終出力品質ベンチマーク
        self._benchmarks["final_output"] = QualityBenchmark(
            context=QualityContext.FINAL_OUTPUT,
            minimum_thresholds={
                QualityMetric.COMPLETENESS: 0.85,
                QualityMetric.ACCURACY: 0.9,
                QualityMetric.CONSISTENCY: 0.8,
                QualityMetric.READABILITY: 0.75
            },
            target_thresholds={
                QualityMetric.COMPLETENESS: 0.98,
                QualityMetric.ACCURACY: 0.95,
                QualityMetric.CONSISTENCY: 0.92,
                QualityMetric.READABILITY: 0.9
            }
        )
    
    def _initialize_statistical_engine(self) -> None:
        """統計分析エンジンの初期化"""
        self._stats_cache: Dict[str, Any] = {}
        self._trend_analysis_window = 10  # 傾向分析用のデータポイント数
    
    def assess_quality(self, assessment_target: Union[ContentElement, List[ContentElement], 
                                                   QualityScore, MarkdownOutput, ProcessingLog],
                      context: QualityContext,
                      options: Optional[QualityAnalysisOptions] = None) -> QualityAssessmentResult:
        """
        品質評価を実行
        
        Args:
            assessment_target: 評価対象
            context: 評価コンテキスト
            options: 評価オプション
            
        Returns:
            品質評価結果
        """
        if options is None:
            options = QualityAnalysisOptions()
        
        assessment_id = f"quality_assessment_{self._generate_id()}"
        start_time = self._get_current_time_ms()
        
        result = QualityAssessmentResult(
            assessment_id=assessment_id,
            overall_score=QualityScore(
                score_id=f"overall_{assessment_id}",
                element_id=assessment_id,
                metrics=[]
            )
        )
        
        try:
            # 評価対象の解析
            analysis_data = self._analyze_assessment_target(assessment_target, context)
            
            # 基本品質メトリクスの計算
            base_metrics = self._calculate_base_metrics(analysis_data, context)
            
            # 次元別品質スコアの計算
            if options.enable_detailed_analysis:
                result.dimension_scores = self._calculate_dimension_scores(analysis_data, base_metrics)
            
            # 統合品質スコアの計算
            result.overall_score = self._calculate_overall_quality_score(base_metrics, result.dimension_scores, assessment_id)
            
            # ベンチマーク比較
            if options.compare_with_benchmarks:
                result.benchmark_comparison = self._compare_with_benchmarks(result.overall_score, context)
            
            # 品質インサイトの生成
            if options.generate_improvement_suggestions:
                result.quality_insights = self._generate_quality_insights(result, analysis_data)
                result.improvement_suggestions = self._generate_improvement_suggestions(result.quality_insights)
            
            # 品質傾向の分析
            if options.track_quality_trends:
                result.quality_trends = self._analyze_quality_trends(result.overall_score, context)
            
            # 統計分析
            if options.include_statistical_analysis and NUMPY_AVAILABLE:
                result.statistical_summary = self._perform_statistical_analysis(result, options)
            
            # 品質履歴の更新
            self._update_quality_history(result.overall_score, context)
            
        except Exception as e:
            error_msg = f"品質評価中にエラーが発生しました: {str(e)}"
            self.logger.error(error_msg)
            result.metadata['errors'] = [error_msg]
        
        finally:
            result.processing_time_ms = self._get_current_time_ms() - start_time
        
        return result
    
    def _analyze_assessment_target(self, target: Union[ContentElement, List[ContentElement], 
                                                    QualityScore, MarkdownOutput, ProcessingLog],
                                 context: QualityContext) -> Dict[str, Any]:
        """評価対象の解析"""
        analysis = {
            'target_type': type(target).__name__,
            'context': context,
            'content_elements': [],
            'text_content': "",
            'metadata': {},
            'complexity_metrics': {},
            'structural_metrics': {}
        }
        
        try:
            if isinstance(target, ContentElement):
                analysis['content_elements'] = [target]
                analysis['text_content'] = target.content_text
                analysis['metadata'] = target.metadata
                analysis['structural_metrics'] = self._analyze_content_structure(target)
                
            elif isinstance(target, list) and all(isinstance(item, ContentElement) for item in target):
                analysis['content_elements'] = target
                analysis['text_content'] = '\n'.join(elem.content_text for elem in target if elem.content_text)
                analysis['structural_metrics'] = self._analyze_multi_content_structure(target)
                
            elif isinstance(target, QualityScore):
                analysis['existing_quality_score'] = target
                analysis['metadata'] = target.metadata
                
            elif isinstance(target, MarkdownOutput):
                analysis['markdown_content'] = target.content
                analysis['text_content'] = target.content
                analysis['metadata'] = target.metadata
                analysis['conversion_stats'] = target.conversion_stats
                analysis['structural_metrics'] = self._analyze_markdown_structure(target.content)
                
            elif isinstance(target, ProcessingLog):
                analysis['log_entries'] = target.get_entries()
                analysis['processing_metadata'] = {
                    'total_entries': len(target.get_entries()),
                    'error_count': len([e for e in target.get_entries() if e.level == LogLevel.ERROR]),
                    'warning_count': len([e for e in target.get_entries() if e.level == LogLevel.WARNING])
                }
            
            # 複雑度メトリクスの計算
            analysis['complexity_metrics'] = self._calculate_complexity_metrics(analysis)
            
        except Exception as e:
            self.logger.warning(f"評価対象の解析に失敗: {e}")
            analysis['analysis_errors'] = [str(e)]
        
        return analysis
    
    def _calculate_base_metrics(self, analysis_data: Dict[str, Any], context: QualityContext) -> List[MetricScore]:
        """基本品質メトリクスの計算"""
        metrics = []
        
        try:
            # 正確性メトリクス
            accuracy_score = self._calculate_accuracy(analysis_data, context)
            metrics.append(MetricScore(
                metric=QualityMetric.ACCURACY,
                score=accuracy_score,
                weight=0.3
            ))
            
            # 完全性メトリクス
            completeness_score = self._calculate_completeness(analysis_data, context)
            metrics.append(MetricScore(
                metric=QualityMetric.COMPLETENESS,
                score=completeness_score,
                weight=0.25
            ))
            
            # 一貫性メトリクス
            consistency_score = self._calculate_consistency(analysis_data, context)
            metrics.append(MetricScore(
                metric=QualityMetric.CONSISTENCY,
                score=consistency_score,
                weight=0.2
            ))
            
            # 可読性メトリクス
            readability_score = self._calculate_readability(analysis_data, context)
            metrics.append(MetricScore(
                metric=QualityMetric.READABILITY,
                score=readability_score,
                weight=0.15
            ))
            
            # その他のメトリクス
            additional_metrics = self._calculate_context_specific_metrics(analysis_data, context)
            metrics.extend(additional_metrics)
            
        except Exception as e:
            self.logger.warning(f"基本メトリクス計算に失敗: {e}")
        
        return metrics
    
    def _calculate_accuracy(self, analysis_data: Dict[str, Any], context: QualityContext) -> float:
        """正確性の計算"""
        if context == QualityContext.OCR_PROCESS:
            # OCRの場合は信頼度スコアを使用
            if 'existing_quality_score' in analysis_data:
                existing_score = analysis_data['existing_quality_score']
                accuracy_metrics = [m for m in existing_score.metrics if m.metric == QualityMetric.ACCURACY]
                if accuracy_metrics:
                    return accuracy_metrics[0].score
            return 0.8  # デフォルト値
            
        elif context == QualityContext.SOURCE_DOCUMENT:
            # ソース文書の場合は構造完整性を評価
            structural_metrics = analysis_data.get('structural_metrics', {})
            element_completeness = structural_metrics.get('element_completeness', 0.9)
            return element_completeness
            
        elif context == QualityContext.MARKDOWN_CONVERSION:
            # Markdown変換の場合は構文正確性を評価
            markdown_content = analysis_data.get('markdown_content', '')
            syntax_score = self._evaluate_markdown_syntax(markdown_content)
            return syntax_score
            
        else:
            # デフォルト計算
            complexity = analysis_data.get('complexity_metrics', {}).get('overall_complexity', 0.5)
            return max(0.0, min(1.0, 1.0 - complexity * 0.2))
    
    def _calculate_completeness(self, analysis_data: Dict[str, Any], context: QualityContext) -> float:
        """完全性の計算"""
        if context == QualityContext.CONTENT_EXTRACTION:
            # コンテンツ抽出の場合は要素カバレッジを評価
            content_elements = analysis_data.get('content_elements', [])
            if not content_elements:
                return 0.0
            
            element_types = set(elem.element_type for elem in content_elements)
            expected_types = {ElementType.TEXT, ElementType.IMAGE, ElementType.TABLE}
            coverage = len(element_types & expected_types) / len(expected_types)
            return coverage
            
        elif context == QualityContext.FINAL_OUTPUT:
            # 最終出力の場合は情報保持率を評価
            conversion_stats = analysis_data.get('conversion_stats')
            if conversion_stats:
                processed_elements = getattr(conversion_stats, 'processed_elements', 0)
                total_elements = getattr(conversion_stats, 'total_elements', 1)
                return processed_elements / total_elements if total_elements > 0 else 0.0
            return 0.8
            
        else:
            # テキスト量ベースの完全性
            text_content = analysis_data.get('text_content', '')
            text_length = len(text_content.strip())
            if text_length == 0:
                return 0.0
            # 長さに基づく完全性（1000文字を基準）
            return min(1.0, text_length / 1000.0)
    
    def _calculate_consistency(self, analysis_data: Dict[str, Any], context: QualityContext) -> float:
        """一貫性の計算"""
        if context == QualityContext.MARKDOWN_CONVERSION:
            # Markdown形式の一貫性
            markdown_content = analysis_data.get('markdown_content', '')
            consistency_score = self._evaluate_markdown_consistency(markdown_content)
            return consistency_score
            
        else:
            # 構造的一貫性
            structural_metrics = analysis_data.get('structural_metrics', {})
            structure_consistency = structural_metrics.get('consistency_score', 0.8)
            return structure_consistency
    
    def _calculate_readability(self, analysis_data: Dict[str, Any], context: QualityContext) -> float:
        """可読性の計算"""
        text_content = analysis_data.get('text_content', '')
        
        if not text_content:
            return 0.0
        
        # 基本的な可読性指標
        sentences = re.split(r'[。．.!?]', text_content)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            return 0.5
        
        # 平均文長（文字数）
        avg_sentence_length = sum(len(s) for s in sentences) / len(sentences)
        
        # 可読性スコア（日本語向け簡易版）
        if avg_sentence_length < 20:
            length_score = 1.0
        elif avg_sentence_length < 50:
            length_score = 0.8
        elif avg_sentence_length < 100:
            length_score = 0.6
        else:
            length_score = 0.4
        
        # 特殊文字の割合
        special_chars = len(re.findall(r'[^\w\s\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FAF]', text_content))
        total_chars = len(text_content)
        special_ratio = special_chars / total_chars if total_chars > 0 else 0
        special_score = max(0.0, 1.0 - special_ratio * 2)
        
        return (length_score + special_score) / 2
    
    def _calculate_context_specific_metrics(self, analysis_data: Dict[str, Any], 
                                          context: QualityContext) -> List[MetricScore]:
        """コンテキスト固有メトリクスの計算"""
        metrics = []
        
        if context == QualityContext.IMAGE_ANALYSIS:
            # 画像解析固有のメトリクス
            sharpness_score = analysis_data.get('complexity_metrics', {}).get('image_sharpness', 0.8)
            metrics.append(MetricScore(
                metric=QualityMetric.SHARPNESS,
                score=sharpness_score,
                weight=0.1
            ))
        
        elif context == QualityContext.PARSING_PROCESS:
            # パース処理固有のメトリクス
            parsing_errors = analysis_data.get('processing_metadata', {}).get('error_count', 0)
            error_score = max(0.0, 1.0 - parsing_errors * 0.1)
            metrics.append(MetricScore(
                metric=QualityMetric.RELIABILITY,
                score=error_score,
                weight=0.1
            ))
        
        return metrics
    
    def _calculate_dimension_scores(self, analysis_data: Dict[str, Any], 
                                  base_metrics: List[MetricScore]) -> Dict[QualityDimension, QualityScore]:
        """次元別品質スコアの計算"""
        dimension_scores = {}
        
        # メトリクスを次元にグループ化
        dimension_mapping = {
            QualityDimension.ACCURACY: [QualityMetric.ACCURACY, QualityMetric.PRECISION],
            QualityDimension.COMPLETENESS: [QualityMetric.COMPLETENESS, QualityMetric.COVERAGE],
            QualityDimension.CONSISTENCY: [QualityMetric.CONSISTENCY, QualityMetric.UNIFORMITY],
            QualityDimension.READABILITY: [QualityMetric.READABILITY, QualityMetric.CLARITY],
            QualityDimension.FIDELITY: [QualityMetric.FIDELITY, QualityMetric.PRESERVATION],
            QualityDimension.EFFICIENCY: [QualityMetric.EFFICIENCY, QualityMetric.PERFORMANCE],
            QualityDimension.ROBUSTNESS: [QualityMetric.ROBUSTNESS, QualityMetric.RELIABILITY]
        }
        
        for dimension, dimension_metrics in dimension_mapping.items():
            relevant_metrics = [m for m in base_metrics if m.metric in dimension_metrics]
            
            if relevant_metrics:
                dimension_score = QualityScore(
                    score_id=f"dimension_{dimension.value}_{self._generate_id()}",
                    element_id=f"dimension_{dimension.value}",
                    metrics=relevant_metrics
                )
                dimension_scores[dimension] = dimension_score
        
        return dimension_scores
    
    def _calculate_overall_quality_score(self, base_metrics: List[MetricScore],
                                       dimension_scores: Dict[QualityDimension, QualityScore],
                                       assessment_id: str) -> QualityScore:
        """統合品質スコアの計算"""
        return QualityScore(
            score_id=f"overall_{assessment_id}",
            element_id=assessment_id,
            metrics=base_metrics
        )
    
    def _compare_with_benchmarks(self, quality_score: QualityScore, 
                               context: QualityContext) -> Dict[str, Any]:
        """ベンチマークとの比較"""
        comparison = {
            'benchmark_met': {},
            'benchmark_gaps': {},
            'relative_performance': {}
        }
        
        # 適用可能なベンチマークを検索
        applicable_benchmarks = [
            (name, benchmark) for name, benchmark in self._benchmarks.items()
            if benchmark.context == context
        ]
        
        for benchmark_name, benchmark in applicable_benchmarks:
            # 各メトリクスをベンチマークと比較
            for metric_score in quality_score.metrics:
                metric = metric_score.metric
                score = metric_score.score
                
                # 最小閾値チェック
                if metric in benchmark.minimum_thresholds:
                    min_threshold = benchmark.minimum_thresholds[metric]
                    comparison['benchmark_met'][f'{benchmark_name}_{metric.value}_min'] = score >= min_threshold
                    if score < min_threshold:
                        comparison['benchmark_gaps'][f'{benchmark_name}_{metric.value}_min'] = min_threshold - score
                
                # 目標閾値チェック
                if metric in benchmark.target_thresholds:
                    target_threshold = benchmark.target_thresholds[metric]
                    comparison['benchmark_met'][f'{benchmark_name}_{metric.value}_target'] = score >= target_threshold
                    comparison['relative_performance'][f'{benchmark_name}_{metric.value}'] = score / target_threshold
        
        return comparison
    
    def _generate_quality_insights(self, assessment_result: QualityAssessmentResult,
                                 analysis_data: Dict[str, Any]) -> List[QualityInsight]:
        """品質インサイトの生成"""
        insights = []
        insight_counter = 0
        
        try:
            overall_score = assessment_result.overall_score
            
            # 低スコアメトリクスの特定
            low_metrics = [m for m in overall_score.metrics if m.score < 0.7]
            if low_metrics:
                for metric in low_metrics:
                    insight = QualityInsight(
                        insight_id=f"insight_{insight_counter}",
                        insight_type="weakness",
                        description=f"{metric.metric.value}のスコアが低く、改善が必要です（{metric.score:.2f}）",
                        affected_metrics=[metric.metric],
                        severity="medium" if metric.score > 0.5 else "high",
                        confidence=0.8,
                        recommendations=[f"{metric.metric.value}の向上を図る必要があります"]
                    )
                    insights.append(insight)
                    insight_counter += 1
            
            # 高スコアメトリクスの特定
            high_metrics = [m for m in overall_score.metrics if m.score > 0.9]
            if high_metrics:
                best_metric = max(high_metrics, key=lambda m: m.score)
                insight = QualityInsight(
                    insight_id=f"insight_{insight_counter}",
                    insight_type="strength",
                    description=f"{best_metric.metric.value}が優秀です（{best_metric.score:.2f}）",
                    affected_metrics=[best_metric.metric],
                    severity="low",
                    confidence=0.9,
                    recommendations=["現在のレベルを維持してください"]
                )
                insights.append(insight)
                insight_counter += 1
            
            # ベンチマーク比較に基づくインサイト
            benchmark_comparison = assessment_result.benchmark_comparison
            unmet_benchmarks = [k for k, v in benchmark_comparison.get('benchmark_met', {}).items() if not v]
            if unmet_benchmarks:
                insight = QualityInsight(
                    insight_id=f"insight_{insight_counter}",
                    insight_type="weakness",
                    description=f"{len(unmet_benchmarks)}個のベンチマーク基準を満たしていません",
                    affected_metrics=[QualityMetric.OVERALL],
                    severity="medium",
                    confidence=0.85,
                    recommendations=["ベンチマーク基準を満たすよう改善してください"]
                )
                insights.append(insight)
                insight_counter += 1
        
        except Exception as e:
            self.logger.warning(f"品質インサイト生成に失敗: {e}")
        
        return insights
    
    def _generate_improvement_suggestions(self, quality_insights: List[QualityInsight]) -> List[str]:
        """改善提案の生成"""
        suggestions = []
        
        # インサイトから提案を抽出
        for insight in quality_insights:
            suggestions.extend(insight.recommendations)
        
        # 重複を除去
        unique_suggestions = list(set(suggestions))
        
        # 汎用的な改善提案を追加
        if not unique_suggestions:
            unique_suggestions = [
                "文書の構造と内容を再確認してください",
                "処理パラメータの調整を検討してください",
                "品質基準の見直しを行ってください"
            ]
        
        return unique_suggestions
    
    def _analyze_quality_trends(self, quality_score: QualityScore, 
                              context: QualityContext) -> List[QualityTrend]:
        """品質傾向の分析"""
        trends = []
        
        try:
            # 履歴データの取得
            context_key = context.value
            historical_scores = self._quality_history.get(context_key, [])
            
            if len(historical_scores) < 3:  # 傾向分析には最低3データポイント必要
                return trends
            
            # メトリクス別の傾向分析
            for metric_score in quality_score.metrics:
                metric = metric_score.metric
                
                # 同じメトリクスの履歴データを抽出
                metric_values = []
                for historical_score in historical_scores[-self._trend_analysis_window:]:
                    for historical_metric in historical_score.metrics:
                        if historical_metric.metric == metric:
                            metric_values.append(historical_metric.score)
                            break
                
                if len(metric_values) >= 3:
                    trend = self._calculate_trend(metric, metric_values)
                    if trend:
                        trends.append(trend)
        
        except Exception as e:
            self.logger.warning(f"品質傾向分析に失敗: {e}")
        
        return trends
    
    def _calculate_trend(self, metric: QualityMetric, values: List[float]) -> Optional[QualityTrend]:
        """特定メトリクスの傾向計算"""
        if len(values) < 3:
            return None
        
        try:
            # 線形回帰による傾向分析
            if NUMPY_AVAILABLE:
                x = np.array(range(len(values)))
                y = np.array(values)
                
                # 線形回帰
                slope, intercept = np.polyfit(x, y, 1)
                
                # 傾向の判定
                if abs(slope) < 0.01:
                    direction = "stable"
                elif slope > 0:
                    direction = "improving"
                else:
                    direction = "declining"
                
                return QualityTrend(
                    metric=metric,
                    trend_direction=direction,
                    trend_magnitude=abs(slope),
                    statistical_significance=self._calculate_trend_significance(values) if SCIPY_AVAILABLE else None
                )
            else:
                # NumPyが利用できない場合の簡易計算
                recent_avg = statistics.mean(values[-3:])
                early_avg = statistics.mean(values[:3])
                
                if abs(recent_avg - early_avg) < 0.05:
                    direction = "stable"
                elif recent_avg > early_avg:
                    direction = "improving"
                else:
                    direction = "declining"
                
                return QualityTrend(
                    metric=metric,
                    trend_direction=direction,
                    trend_magnitude=abs(recent_avg - early_avg)
                )
        
        except Exception as e:
            self.logger.warning(f"傾向計算に失敗: {e}")
            return None
    
    def _calculate_trend_significance(self, values: List[float]) -> Optional[float]:
        """傾向の統計的有意性計算"""
        if not SCIPY_AVAILABLE or len(values) < 5:
            return None
        
        try:
            x = list(range(len(values)))
            slope, intercept, r_value, p_value, std_err = stats.linregress(x, values)
            return p_value
        except Exception:
            return None
    
    def _perform_statistical_analysis(self, assessment_result: QualityAssessmentResult,
                                    options: QualityAnalysisOptions) -> Dict[str, Any]:
        """統計分析の実行"""
        stats_summary = {}
        
        try:
            if not NUMPY_AVAILABLE:
                return stats_summary
            
            scores = [m.score for m in assessment_result.overall_score.metrics]
            
            if scores:
                stats_summary.update({
                    'mean_score': float(np.mean(scores)),
                    'median_score': float(np.median(scores)),
                    'std_deviation': float(np.std(scores)),
                    'min_score': float(np.min(scores)),
                    'max_score': float(np.max(scores)),
                    'score_range': float(np.max(scores) - np.min(scores))
                })
                
                # 信頼区間の計算
                if options.confidence_interval > 0 and SCIPY_AVAILABLE:
                    confidence_level = options.confidence_interval
                    mean_score = np.mean(scores)
                    se = stats.sem(scores)  # 標準誤差
                    ci = stats.t.interval(confidence_level, len(scores)-1, loc=mean_score, scale=se)
                    stats_summary['confidence_interval'] = {
                        'level': confidence_level,
                        'lower_bound': float(ci[0]),
                        'upper_bound': float(ci[1])
                    }
                
                # 外れ値検出
                if options.outlier_detection:
                    q1 = np.percentile(scores, 25)
                    q3 = np.percentile(scores, 75)
                    iqr = q3 - q1
                    lower_bound = q1 - 1.5 * iqr
                    upper_bound = q3 + 1.5 * iqr
                    
                    outliers = [s for s in scores if s < lower_bound or s > upper_bound]
                    stats_summary['outliers'] = {
                        'count': len(outliers),
                        'values': outliers,
                        'detection_method': 'iqr'
                    }
        
        except Exception as e:
            self.logger.warning(f"統計分析に失敗: {e}")
            stats_summary['analysis_error'] = str(e)
        
        return stats_summary
    
    def _update_quality_history(self, quality_score: QualityScore, context: QualityContext) -> None:
        """品質履歴の更新"""
        context_key = context.value
        
        if context_key not in self._quality_history:
            self._quality_history[context_key] = []
        
        self._quality_history[context_key].append(quality_score)
        
        # 履歴サイズの制限（最新100件のみ保持）
        if len(self._quality_history[context_key]) > 100:
            self._quality_history[context_key] = self._quality_history[context_key][-100:]
    
    def _analyze_content_structure(self, element: ContentElement) -> Dict[str, Any]:
        """単一コンテンツ要素の構造解析"""
        return {
            'element_type': element.element_type.value,
            'content_length': len(element.content_text),
            'has_metadata': bool(element.metadata),
            'metadata_richness': len(element.metadata),
            'has_position_info': bool(element.position_info),
            'relationship_count': len(element.relationships),
            'element_completeness': 1.0 if element.content_text else 0.5,
            'consistency_score': 0.9  # デフォルト値
        }
    
    def _analyze_multi_content_structure(self, elements: List[ContentElement]) -> Dict[str, Any]:
        """複数コンテンツ要素の構造解析"""
        if not elements:
            return {}
        
        element_types = [elem.element_type for elem in elements]
        type_counts = {}
        for elem_type in element_types:
            type_counts[elem_type.value] = type_counts.get(elem_type.value, 0) + 1
        
        return {
            'total_elements': len(elements),
            'element_type_diversity': len(set(element_types)),
            'element_type_distribution': type_counts,
            'average_content_length': sum(len(elem.content_text) for elem in elements) / len(elements),
            'elements_with_metadata': sum(1 for elem in elements if elem.metadata),
            'consistency_score': self._calculate_multi_element_consistency(elements)
        }
    
    def _calculate_multi_element_consistency(self, elements: List[ContentElement]) -> float:
        """複数要素の一貫性計算"""
        if len(elements) < 2:
            return 1.0
        
        # メタデータ構造の一貫性
        metadata_keys_sets = [set(elem.metadata.keys()) for elem in elements if elem.metadata]
        if len(metadata_keys_sets) > 1:
            common_keys = set.intersection(*metadata_keys_sets)
            all_keys = set.union(*metadata_keys_sets)
            metadata_consistency = len(common_keys) / len(all_keys) if all_keys else 1.0
        else:
            metadata_consistency = 1.0
        
        return metadata_consistency
    
    def _analyze_markdown_structure(self, markdown_content: str) -> Dict[str, Any]:
        """Markdown構造の解析"""
        lines = markdown_content.split('\n')
        
        header_count = len([line for line in lines if line.strip().startswith('#')])
        list_count = len([line for line in lines if re.match(r'^\s*[-*+]\s', line)])
        link_count = len(re.findall(r'\[([^\]]+)\]\([^)]+\)', markdown_content))
        code_block_count = markdown_content.count('```')
        
        return {
            'total_lines': len(lines),
            'header_count': header_count,
            'list_item_count': list_count,
            'link_count': link_count,
            'code_block_count': code_block_count // 2,  # 開始と終了で2つカウントされるため
            'average_line_length': sum(len(line) for line in lines) / len(lines) if lines else 0,
            'consistency_score': 0.8  # デフォルト値
        }
    
    def _calculate_complexity_metrics(self, analysis_data: Dict[str, Any]) -> Dict[str, Any]:
        """複雑度メトリクスの計算"""
        complexity_metrics = {}
        
        try:
            text_content = analysis_data.get('text_content', '')
            
            if text_content:
                # テキスト複雑度
                sentence_count = len(re.split(r'[。．.!?]', text_content))
                word_count = len(text_content.split())
                char_count = len(text_content)
                
                complexity_metrics.update({
                    'text_length_complexity': min(1.0, char_count / 10000),  # 10000文字を基準
                    'sentence_complexity': min(1.0, sentence_count / 100),    # 100文を基準
                    'vocabulary_complexity': min(1.0, word_count / 1000),     # 1000語を基準
                    'overall_complexity': 0.5  # デフォルト中程度
                })
            
            # 構造複雑度
            structural_metrics = analysis_data.get('structural_metrics', {})
            if structural_metrics:
                element_diversity = structural_metrics.get('element_type_diversity', 1)
                complexity_metrics['structural_complexity'] = min(1.0, element_diversity / 5.0)
        
        except Exception as e:
            self.logger.warning(f"複雑度メトリクス計算に失敗: {e}")
            complexity_metrics['overall_complexity'] = 0.5
        
        return complexity_metrics
    
    def _evaluate_markdown_syntax(self, markdown_content: str) -> float:
        """Markdown構文の正確性評価"""
        if not markdown_content:
            return 0.0
        
        errors = 0
        total_elements = 0
        
        lines = markdown_content.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            total_elements += 1
            
            # ヘッダーの検証
            if line.startswith('#'):
                if not re.match(r'^#+\s+.+', line):
                    errors += 1
            
            # リストの検証
            elif re.match(r'^[-*+]\s', line):
                if not re.match(r'^[-*+]\s+.+', line):
                    errors += 1
            
            # リンクの検証
            if '[' in line and ']' in line:
                # 不完全なリンクをカウント
                if line.count('[') != line.count(']'):
                    errors += 1
        
        # コードブロックの検証
        code_block_markers = markdown_content.count('```')
        if code_block_markers % 2 != 0:
            errors += 1
            total_elements += 1
        
        if total_elements == 0:
            return 1.0
        
        return max(0.0, 1.0 - errors / total_elements)
    
    def _evaluate_markdown_consistency(self, markdown_content: str) -> float:
        """Markdown形式の一貫性評価"""
        if not markdown_content:
            return 1.0
        
        lines = markdown_content.split('\n')
        
        # ヘッダー記法の一貫性
        header_styles = set()
        list_styles = set()
        
        for line in lines:
            line = line.strip()
            
            # ヘッダースタイルの収集
            if line.startswith('#'):
                header_match = re.match(r'^(#+)\s', line)
                if header_match:
                    header_styles.add(len(header_match.group(1)))
            
            # リストスタイルの収集
            list_match = re.match(r'^([-*+])\s', line)
            if list_match:
                list_styles.add(list_match.group(1))
        
        # 一貫性スコアの計算
        consistency_factors = []
        
        # リストマーカーの一貫性（単一のマーカーを使用しているか）
        if list_styles:
            list_consistency = 1.0 if len(list_styles) == 1 else 0.5
            consistency_factors.append(list_consistency)
        
        if not consistency_factors:
            return 1.0
        
        return sum(consistency_factors) / len(consistency_factors)
    
    def _generate_id(self) -> str:
        """IDの生成"""
        import uuid
        return str(uuid.uuid4())[:8]
    
    def _get_current_time_ms(self) -> float:
        """現在時刻をミリ秒で取得"""
        import time
        return time.time() * 1000
    
    def clear_quality_history(self, context: Optional[QualityContext] = None) -> None:
        """品質履歴のクリア"""
        if context:
            context_key = context.value
            if context_key in self._quality_history:
                del self._quality_history[context_key]
                self.logger.info(f"{context.value}の品質履歴をクリアしました")
        else:
            self._quality_history.clear()
            self.logger.info("すべての品質履歴をクリアしました")
    
    def get_quality_summary(self, context: QualityContext, limit: int = 10) -> Dict[str, Any]:
        """品質サマリーの取得"""
        context_key = context.value
        historical_scores = self._quality_history.get(context_key, [])
        
        if not historical_scores:
            return {'message': '履歴データがありません'}
        
        recent_scores = historical_scores[-limit:]
        
        summary = {
            'total_assessments': len(historical_scores),
            'recent_assessments': len(recent_scores),
            'average_scores': {},
            'trend_summary': {}
        }
        
        # 平均スコアの計算
        if recent_scores:
            all_metrics = {}
            for score in recent_scores:
                for metric in score.metrics:
                    metric_name = metric.metric.value
                    if metric_name not in all_metrics:
                        all_metrics[metric_name] = []
                    all_metrics[metric_name].append(metric.score)
            
            for metric_name, scores in all_metrics.items():
                summary['average_scores'][metric_name] = {
                    'mean': statistics.mean(scores),
                    'min': min(scores),
                    'max': max(scores)
                }
        
        return summary