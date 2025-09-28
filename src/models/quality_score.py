"""
品質スコアモデル
変換品質評価を管理するモデル
"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple
import uuid


class QualityMetric(Enum):
    """品質評価指標"""
    COMPLETENESS = "COMPLETENESS"       # 完全性（変換漏れの少なさ）
    ACCURACY = "ACCURACY"               # 正確性（変換の正しさ）
    READABILITY = "READABILITY"         # 可読性（Markdownとしての見やすさ）
    STRUCTURE = "STRUCTURE"             # 構造性（文書構造の保持）


class QualityLevel(Enum):
    """品質レベル"""
    EXCELLENT = "EXCELLENT"     # 優秀（90-100%）
    GOOD = "GOOD"              # 良好（70-89%）
    FAIR = "FAIR"              # 普通（50-69%）
    POOR = "POOR"              # 不良（0-49%）


class QualityScoreError(Exception):
    """品質スコア関連のエラー"""
    pass


@dataclass
class MetricScore:
    """個別指標スコア"""
    metric: QualityMetric                  # 評価指標
    score: float = 0.0                     # スコア（0.0-100.0）
    weight: float = 1.0                    # 重み（計算時の重要度）
    details: Dict[str, Any] = field(default_factory=dict)  # 詳細情報
    
    def __post_init__(self):
        """初期化後の検証"""
        if not (0.0 <= self.score <= 100.0):
            raise QualityScoreError(f"スコアは0.0-100.0の範囲である必要があります: {self.score}")
        
        if self.weight < 0.0:
            raise QualityScoreError(f"重みは0以上である必要があります: {self.weight}")
    
    def get_level(self) -> QualityLevel:
        """品質レベルを取得"""
        if self.score >= 90.0:
            return QualityLevel.EXCELLENT
        elif self.score >= 70.0:
            return QualityLevel.GOOD
        elif self.score >= 50.0:
            return QualityLevel.FAIR
        else:
            return QualityLevel.POOR
    
    def get_weighted_score(self) -> float:
        """重み付きスコアを取得"""
        return self.score * self.weight
    
    def add_detail(self, key: str, value: Any) -> None:
        """詳細情報を追加"""
        self.details[key] = value
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式への変換"""
        return {
            'metric': self.metric.value,
            'score': self.score,
            'weight': self.weight,
            'level': self.get_level().value,
            'details': self.details.copy()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MetricScore':
        """辞書からの復元"""
        metric = QualityMetric(data['metric'])
        return cls(
            metric=metric,
            score=data.get('score', 0.0),
            weight=data.get('weight', 1.0),
            details=data.get('details', {})
        )


@dataclass  
class QualityScore:
    """
    変換品質評価を管理するモデル
    
    4軸品質スコアリング（完全性、正確性、可読性、構造性）を実装
    """
    score_id: str                                           # スコア識別子
    source_document_id: str                                 # ソース文書ID
    evaluation_timestamp: Optional[datetime] = None        # 評価日時
    metrics: List[MetricScore] = field(default_factory=list)  # 指標スコア一覧
    overall_score: float = 0.0                             # 総合スコア
    evaluation_notes: str = ""                             # 評価メモ
    automatic_evaluation: bool = True                       # 自動評価フラグ
    
    def __post_init__(self):
        """初期化後の処理"""
        self._validate_score()
        if self.evaluation_timestamp is None:
            self.evaluation_timestamp = datetime.now()
        
        # デフォルト指標の追加
        if not self.metrics:
            self._initialize_default_metrics()
        
        # 総合スコアの計算
        self._calculate_overall_score()
    
    def _validate_score(self) -> None:
        """スコア情報の検証"""
        if not self.score_id:
            raise QualityScoreError("スコアIDは必須です")
        
        if not self.source_document_id:
            raise QualityScoreError("ソース文書IDは必須です")
    
    def _initialize_default_metrics(self) -> None:
        """デフォルト指標を初期化"""
        default_metrics = [
            MetricScore(QualityMetric.COMPLETENESS, weight=1.5),  # 完全性は重要
            MetricScore(QualityMetric.ACCURACY, weight=1.5),      # 正確性も重要
            MetricScore(QualityMetric.READABILITY, weight=1.0),   # 可読性は標準
            MetricScore(QualityMetric.STRUCTURE, weight=1.2)      # 構造性もやや重要
        ]
        self.metrics.extend(default_metrics)
    
    def get_metric(self, metric_type: QualityMetric) -> Optional[MetricScore]:
        """指定された指標スコアを取得"""
        for metric in self.metrics:
            if metric.metric == metric_type:
                return metric
        return None
    
    def set_metric_score(self, metric_type: QualityMetric, score: float, **details) -> None:
        """指標スコアを設定"""
        metric = self.get_metric(metric_type)
        if metric:
            metric.score = score
            metric.details.update(details)
        else:
            # 新しい指標を追加
            new_metric = MetricScore(metric_type, score=score, details=details)
            self.metrics.append(new_metric)
        
        # 総合スコアを再計算
        self._calculate_overall_score()
    
    def _calculate_overall_score(self) -> None:
        """総合スコアを計算"""
        if not self.metrics:
            self.overall_score = 0.0
            return
        
        total_weighted_score = sum(metric.get_weighted_score() for metric in self.metrics)
        total_weight = sum(metric.weight for metric in self.metrics)
        
        if total_weight > 0:
            self.overall_score = total_weighted_score / total_weight
        else:
            self.overall_score = 0.0
    
    def get_overall_level(self) -> QualityLevel:
        """総合品質レベルを取得"""
        if self.overall_score >= 90.0:
            return QualityLevel.EXCELLENT
        elif self.overall_score >= 70.0:
            return QualityLevel.GOOD
        elif self.overall_score >= 50.0:
            return QualityLevel.FAIR
        else:
            return QualityLevel.POOR
    
    def evaluate_completeness(self, total_elements: int, converted_elements: int, 
                            skipped_elements: int = 0) -> None:
        """完全性を評価"""
        if total_elements == 0:
            score = 100.0
            conversion_rate = 100.0
        else:
            conversion_rate = (converted_elements / total_elements) * 100
            skip_penalty = (skipped_elements / total_elements) * 20  # スキップにペナルティ
            score = max(0.0, conversion_rate - skip_penalty)
        
        self.set_metric_score(
            QualityMetric.COMPLETENESS, 
            score,
            total_elements=total_elements,
            converted_elements=converted_elements,
            skipped_elements=skipped_elements,
            conversion_rate=conversion_rate
        )
    
    def evaluate_accuracy(self, correct_conversions: int, total_conversions: int,
                         formatting_errors: int = 0) -> None:
        """正確性を評価"""
        if total_conversions == 0:
            score = 100.0
            accuracy_rate = 100.0
        else:
            accuracy_rate = (correct_conversions / total_conversions) * 100
            error_penalty = (formatting_errors / total_conversions) * 10
            score = max(0.0, accuracy_rate - error_penalty)
        
        self.set_metric_score(
            QualityMetric.ACCURACY,
            score,
            correct_conversions=correct_conversions,
            total_conversions=total_conversions,
            formatting_errors=formatting_errors,
            accuracy_rate=accuracy_rate
        )
    
    def evaluate_readability(self, markdown_content: str) -> None:
        """可読性を評価"""
        score = 100.0
        issues = []
        
        # 基本的な可読性チェック
        lines = markdown_content.splitlines()
        
        # 長い行のペナルティ
        long_lines = sum(1 for line in lines if len(line) > 120)
        if long_lines > 0:
            penalty = min(20.0, (long_lines / len(lines)) * 50)
            score -= penalty
            issues.append(f"長い行: {long_lines}行")
        
        # 空行の適切な使用
        empty_lines = sum(1 for line in lines if not line.strip())
        if empty_lines / len(lines) > 0.3:
            score -= 10.0
            issues.append("空行が多すぎます")
        
        # ヘッダー階層のチェック
        import re
        headers = re.findall(r'^(#{1,6})', markdown_content, re.MULTILINE)
        if headers:
            header_levels = [len(h) for h in headers]
            # 階層の飛びをチェック
            for i in range(1, len(header_levels)):
                if header_levels[i] - header_levels[i-1] > 1:
                    score -= 5.0
                    issues.append("ヘッダー階層に飛びがあります")
                    break
        
        self.set_metric_score(
            QualityMetric.READABILITY,
            max(0.0, score),
            line_count=len(lines),
            long_lines=long_lines,
            empty_lines=empty_lines,
            issues=issues
        )
    
    def evaluate_structure(self, original_structure: List[str], 
                          converted_structure: List[str]) -> None:
        """構造性を評価"""
        if not original_structure:
            score = 100.0
            matched_elements = 0
            structure_preservation = 100.0
        else:
            # 構造要素の一致率を計算
            matched_elements = sum(1 for elem in original_structure 
                                 if elem in converted_structure)
            structure_preservation = (matched_elements / len(original_structure)) * 100
            
            # 順序の保持を評価
            order_score = 100.0
            for i, elem in enumerate(original_structure):
                if elem in converted_structure:
                    original_pos = i / len(original_structure)
                    converted_pos = converted_structure.index(elem) / len(converted_structure)
                    position_diff = abs(original_pos - converted_pos)
                    order_score -= position_diff * 20
            
            score = (structure_preservation + max(0.0, order_score)) / 2
        
        self.set_metric_score(
            QualityMetric.STRUCTURE,
            max(0.0, score),
            original_elements=len(original_structure),
            preserved_elements=matched_elements,
            preservation_rate=structure_preservation
        )
    
    def auto_evaluate(self, conversion_stats: Dict[str, Any], 
                     markdown_content: str = "") -> None:
        """自動評価を実行"""
        # 完全性の評価
        total_elements = conversion_stats.get('total_elements', 0)
        converted_elements = conversion_stats.get('converted_elements', 0)
        skipped_elements = conversion_stats.get('skipped_elements', 0)
        
        self.evaluate_completeness(total_elements, converted_elements, skipped_elements)
        
        # 正確性の評価（基本的な推定）
        formatting_errors = conversion_stats.get('formatting_errors', 0)
        self.evaluate_accuracy(converted_elements, converted_elements, formatting_errors)
        
        # 可読性の評価
        if markdown_content:
            self.evaluate_readability(markdown_content)
        
        # 構造性の評価（基本的な推定）
        original_structure = conversion_stats.get('original_structure', [])
        converted_structure = conversion_stats.get('converted_structure', [])
        self.evaluate_structure(original_structure, converted_structure)
        
        self.automatic_evaluation = True
        self.evaluation_timestamp = datetime.now()
    
    def get_recommendations(self) -> List[str]:
        """改善推奨事項を取得"""
        recommendations = []
        
        for metric in self.metrics:
            if metric.score < 70.0:
                if metric.metric == QualityMetric.COMPLETENESS:
                    recommendations.append("変換処理の見直しを検討してください（要素の変換漏れがあります）")
                elif metric.metric == QualityMetric.ACCURACY:
                    recommendations.append("変換ルールの精度向上を検討してください")
                elif metric.metric == QualityMetric.READABILITY:
                    recommendations.append("Markdown形式の可読性向上を検討してください")
                elif metric.metric == QualityMetric.STRUCTURE:
                    recommendations.append("文書構造の保持方法を見直してください")
        
        if self.overall_score < 50.0:
            recommendations.append("総合的な変換品質の大幅な改善が必要です")
        
        return recommendations
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式への変換"""
        return {
            'score_id': self.score_id,
            'source_document_id': self.source_document_id,
            'evaluation_timestamp': self.evaluation_timestamp.isoformat() if self.evaluation_timestamp else None,
            'metrics': [metric.to_dict() for metric in self.metrics],
            'overall_score': self.overall_score,
            'overall_level': self.get_overall_level().value,
            'evaluation_notes': self.evaluation_notes,
            'automatic_evaluation': self.automatic_evaluation
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'QualityScore':
        """辞書からの復元"""
        evaluation_timestamp = None
        if data.get('evaluation_timestamp'):
            evaluation_timestamp = datetime.fromisoformat(data['evaluation_timestamp'])
        
        metrics = [MetricScore.from_dict(metric_data) 
                  for metric_data in data.get('metrics', [])]
        
        return cls(
            score_id=data['score_id'],
            source_document_id=data['source_document_id'],
            evaluation_timestamp=evaluation_timestamp,
            metrics=metrics,
            overall_score=data.get('overall_score', 0.0),
            evaluation_notes=data.get('evaluation_notes', ''),
            automatic_evaluation=data.get('automatic_evaluation', True)
        )
    
    @classmethod
    def create_for_document(cls, source_document_id: str) -> 'QualityScore':
        """文書用品質スコアを作成"""
        score_id = str(uuid.uuid4())
        return cls(
            score_id=score_id,
            source_document_id=source_document_id
        )
    
    def __str__(self) -> str:
        """文字列表現"""
        return f"QualityScore({self.overall_score:.1f}%, {self.get_overall_level().value})"
    
    def __repr__(self) -> str:
        """開発者向け文字列表現"""
        return (f"QualityScore(score_id='{self.score_id}', "
                f"overall_score={self.overall_score:.1f}, "
                f"level={self.get_overall_level().value}, "
                f"metrics={len(self.metrics)})")


class QualityScoreManager:
    """品質スコア管理クラス"""
    
    def __init__(self):
        self.scores: Dict[str, QualityScore] = {}
    
    def add_score(self, quality_score: QualityScore) -> None:
        """品質スコアを追加"""
        self.scores[quality_score.score_id] = quality_score
    
    def get_score(self, score_id: str) -> Optional[QualityScore]:
        """品質スコアを取得"""
        return self.scores.get(score_id)
    
    def get_scores_by_document(self, document_id: str) -> List[QualityScore]:
        """文書IDで品質スコアを取得"""
        return [score for score in self.scores.values() 
                if score.source_document_id == document_id]
    
    def get_average_score(self) -> float:
        """平均総合スコアを取得"""
        if not self.scores:
            return 0.0
        
        total_score = sum(score.overall_score for score in self.scores.values())
        return total_score / len(self.scores)
    
    def get_score_distribution(self) -> Dict[QualityLevel, int]:
        """スコア分布を取得"""
        distribution = {level: 0 for level in QualityLevel}
        
        for score in self.scores.values():
            level = score.get_overall_level()
            distribution[level] += 1
        
        return distribution
    
    def clear_scores(self) -> None:
        """すべてのスコアをクリア"""
        self.scores.clear()
    
    def count_scores(self) -> int:
        """スコア数を取得"""
        return len(self.scores)
    
    def __len__(self) -> int:
        return len(self.scores)