"""
FlowchartAnalyzer - フローチャート解析サービス

文書内のフローチャート図表を解析し、構造化されたデータとして抽出・変換するサービスです。

主な機能:
- フローチャート要素の自動検出
- ノード（決定点、処理、開始/終了）の識別
- フロー接続関係の抽出
- Mermaid記法への変換
- フローチャート品質評価

解析対象:
- 手描きフローチャート
- デジタルフローチャート
- プロセス図
- 決定木
- ワークフロー図

依存関係:
- opencv-python: 図形検出・画像処理
- PIL (Pillow): 画像操作
- numpy: 数値計算
- scikit-image: 高度な画像解析 (オプション)

Author: AI Assistant
Created: 2025年9月28日
"""

import logging
import re
from typing import Dict, List, Optional, Tuple, Any, Union, Set
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
import json
import math

try:
    import cv2
    import numpy as np
    OPENCV_AVAILABLE = True
except ImportError:
    OPENCV_AVAILABLE = False

try:
    from PIL import Image, ImageDraw, ImageFont
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    from skimage import measure, morphology, filters
    SKIMAGE_AVAILABLE = True
except ImportError:
    SKIMAGE_AVAILABLE = False

from ...models.content_element import ContentElement, ElementType
from ...models.flowchart_conversion import (
    FlowchartConversion, FlowchartType, NodeType, ConversionStatus,
    FlowchartNode, FlowchartConnection
)
from ...models.quality_score import QualityScore, QualityMetric, MetricScore


class ShapeType(Enum):
    """検出される図形タイプ"""
    RECTANGLE = "rectangle"        # 長方形（処理）
    DIAMOND = "diamond"           # ひし形（決定）
    OVAL = "oval"                 # 楕円（開始/終了）
    CIRCLE = "circle"             # 円
    PARALLELOGRAM = "parallelogram"  # 平行四辺形（入出力）
    TRAPEZOID = "trapezoid"       # 台形
    TRIANGLE = "triangle"         # 三角形
    LINE = "line"                 # 線（フロー）
    ARROW = "arrow"               # 矢印
    TEXT = "text"                 # テキスト
    UNKNOWN = "unknown"           # 不明


class FlowDirection(Enum):
    """フロー方向"""
    TOP_DOWN = "top_down"
    LEFT_RIGHT = "left_right"
    BOTTOM_UP = "bottom_up"
    RIGHT_LEFT = "right_left"
    MIXED = "mixed"


@dataclass
class DetectedShape:
    """検出された図形"""
    shape_id: str
    shape_type: ShapeType
    bounding_box: Tuple[int, int, int, int]  # (x, y, width, height)
    center: Tuple[int, int]
    area: float
    confidence: float
    contour: Optional[np.ndarray] = None
    text_content: str = ""
    properties: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FlowConnection:
    """フロー接続情報"""
    connection_id: str
    source_shape_id: str
    target_shape_id: str
    connection_points: List[Tuple[int, int]]
    direction: FlowDirection
    confidence: float
    label: str = ""
    properties: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FlowchartAnalysisOptions:
    """フローチャート解析オプション"""
    min_shape_area: int = 100
    max_shape_area: int = 50000
    edge_detection_threshold: Tuple[int, int] = (50, 150)
    contour_approximation_epsilon: float = 0.02
    text_extraction: bool = True
    ocr_confidence_threshold: float = 0.6
    connection_detection: bool = True
    max_connection_distance: int = 200
    shape_similarity_threshold: float = 0.7
    generate_mermaid: bool = True
    validate_flow_logic: bool = True


@dataclass
class FlowchartAnalysisResult:
    """フローチャート解析結果"""
    analysis_id: str
    detected_shapes: List[DetectedShape] = field(default_factory=list)
    connections: List[FlowConnection] = field(default_factory=list)
    flowchart_type: FlowchartType = FlowchartType.PROCESS_FLOW
    flow_direction: FlowDirection = FlowDirection.TOP_DOWN
    mermaid_code: str = ""
    quality_score: Optional[QualityScore] = None
    processing_errors: List[str] = field(default_factory=list)
    analysis_time_ms: float = 0.0
    conversion_result: Optional[FlowchartConversion] = None


class FlowchartAnalyzer:
    """
    フローチャート解析サービス
    
    画像内のフローチャート要素を検出・解析し、
    構造化されたデータとMermaid記法に変換します。
    """
    
    def __init__(self):
        """サービス初期化"""
        self.logger = logging.getLogger(__name__)
        self._shape_templates: Dict[ShapeType, np.ndarray] = {}
        self._analysis_cache: Dict[str, FlowchartAnalysisResult] = {}
        
        # 依存関係チェック
        self._check_dependencies()
        
        # 図形テンプレートの初期化
        self._initialize_shape_templates()
    
    def _check_dependencies(self) -> None:
        """依存関係の確認"""
        deps = {
            'OpenCV': OPENCV_AVAILABLE,
            'PIL': PIL_AVAILABLE,
            'scikit-image': SKIMAGE_AVAILABLE
        }
        
        missing_deps = [name for name, available in deps.items() if not available]
        if missing_deps:
            self.logger.warning(f"以下の依存関係が利用できません: {', '.join(missing_deps)}")
        
        if not OPENCV_AVAILABLE:
            self.logger.error("OpenCVが利用できません。フローチャート解析機能が制限されます。")
    
    def _initialize_shape_templates(self) -> None:
        """図形テンプレートの初期化"""
        if not OPENCV_AVAILABLE:
            return
        
        # 基本的な図形テンプレートを作成
        template_size = 100
        
        # 長方形テンプレート
        rect_template = np.zeros((template_size, template_size), dtype=np.uint8)
        cv2.rectangle(rect_template, (20, 30), (80, 70), 255, 2)
        self._shape_templates[ShapeType.RECTANGLE] = rect_template
        
        # ひし形テンプレート
        diamond_template = np.zeros((template_size, template_size), dtype=np.uint8)
        points = np.array([[50, 20], [80, 50], [50, 80], [20, 50]], dtype=np.int32)
        cv2.fillPoly(diamond_template, [points], 255)
        self._shape_templates[ShapeType.DIAMOND] = diamond_template
        
        # 楕円テンプレート
        oval_template = np.zeros((template_size, template_size), dtype=np.uint8)
        cv2.ellipse(oval_template, (50, 50), (30, 20), 0, 0, 360, 255, 2)
        self._shape_templates[ShapeType.OVAL] = oval_template
    
    def analyze_flowchart(self, image_source: Union[Path, bytes, np.ndarray, ContentElement],
                         options: Optional[FlowchartAnalysisOptions] = None) -> FlowchartAnalysisResult:
        """
        フローチャートを解析
        
        Args:
            image_source: 画像ソース
            options: 解析オプション
            
        Returns:
            解析結果
        """
        if options is None:
            options = FlowchartAnalysisOptions()
        
        result = FlowchartAnalysisResult(
            analysis_id=f"flowchart_{self._generate_id()}"
        )
        start_time = self._get_current_time_ms()
        
        try:
            # 画像データの準備
            cv_image = self._prepare_cv_image(image_source)
            if cv_image is None:
                result.processing_errors.append("画像データの準備に失敗しました")
                return result
            
            # 前処理
            processed_image = self._preprocess_image(cv_image)
            
            # 図形検出
            shapes = self._detect_shapes(processed_image, options)
            result.detected_shapes = shapes
            
            # テキスト抽出（オプション）
            if options.text_extraction:
                self._extract_text_from_shapes(cv_image, shapes)
            
            # 接続関係の検出
            if options.connection_detection:
                connections = self._detect_connections(processed_image, shapes, options)
                result.connections = connections
            
            # フローチャートタイプの判定
            result.flowchart_type = self._determine_flowchart_type(shapes, result.connections)
            
            # フロー方向の判定
            result.flow_direction = self._determine_flow_direction(shapes, result.connections)
            
            # Mermaid記法の生成
            if options.generate_mermaid:
                result.mermaid_code = self._generate_mermaid_code(shapes, result.connections, result.flowchart_type)
            
            # FlowchartConversionオブジェクトの作成
            result.conversion_result = self._create_flowchart_conversion(result)
            
            # 品質評価
            result.quality_score = self._evaluate_flowchart_quality(result)
            
        except Exception as e:
            error_msg = f"フローチャート解析中にエラーが発生しました: {str(e)}"
            self.logger.error(error_msg)
            result.processing_errors.append(error_msg)
        
        finally:
            result.analysis_time_ms = self._get_current_time_ms() - start_time
        
        return result
    
    def _prepare_cv_image(self, image_source: Union[Path, bytes, np.ndarray, ContentElement]) -> Optional[np.ndarray]:
        """OpenCV画像データの準備"""
        if not OPENCV_AVAILABLE:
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
            self.logger.error(f"OpenCV画像データの準備に失敗: {e}")
            return None
    
    def _preprocess_image(self, cv_image: np.ndarray) -> np.ndarray:
        """画像の前処理"""
        # グレースケール変換
        if len(cv_image.shape) == 3:
            gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
        else:
            gray = cv_image.copy()
        
        # ノイズ除去
        denoised = cv2.medianBlur(gray, 3)
        
        # コントラスト強化
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(denoised)
        
        return enhanced
    
    def _detect_shapes(self, processed_image: np.ndarray, options: FlowchartAnalysisOptions) -> List[DetectedShape]:
        """図形の検出"""
        shapes = []
        
        # エッジ検出
        edges = cv2.Canny(processed_image, *options.edge_detection_threshold)
        
        # 輪郭検出
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        shape_id_counter = 0
        
        for contour in contours:
            area = cv2.contourArea(contour)
            
            # 面積によるフィルタリング
            if area < options.min_shape_area or area > options.max_shape_area:
                continue
            
            # 近似輪郭の計算
            epsilon = options.contour_approximation_epsilon * cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, epsilon, True)
            
            # バウンディングボックス
            x, y, w, h = cv2.boundingRect(contour)
            center = (x + w // 2, y + h // 2)
            
            # 図形タイプの分類
            shape_type, confidence = self._classify_shape(contour, approx)
            
            if confidence > 0.5:  # 最小信頼度
                shape = DetectedShape(
                    shape_id=f"shape_{shape_id_counter}",
                    shape_type=shape_type,
                    bounding_box=(x, y, w, h),
                    center=center,
                    area=area,
                    confidence=confidence,
                    contour=contour,
                    properties={
                        'vertex_count': len(approx),
                        'perimeter': cv2.arcLength(contour, True),
                        'aspect_ratio': w / h if h > 0 else 1.0
                    }
                )
                shapes.append(shape)
                shape_id_counter += 1
        
        return shapes
    
    def _classify_shape(self, contour: np.ndarray, approx: np.ndarray) -> Tuple[ShapeType, float]:
        """図形の分類"""
        vertex_count = len(approx)
        area = cv2.contourArea(contour)
        perimeter = cv2.arcLength(contour, True)
        
        # 基本的な形状分類
        if vertex_count == 3:
            return ShapeType.TRIANGLE, 0.8
        elif vertex_count == 4:
            # 長方形かひし形の判定
            x, y, w, h = cv2.boundingRect(contour)
            aspect_ratio = w / h if h > 0 else 1.0
            
            # 回転角度による判定
            rect = cv2.minAreaRect(contour)
            angle = rect[2]
            
            if abs(angle) > 30:  # 回転している場合はひし形の可能性
                return ShapeType.DIAMOND, 0.7
            else:
                return ShapeType.RECTANGLE, 0.8
        elif vertex_count > 8:
            # 円形度の計算
            circularity = 4 * np.pi * area / (perimeter * perimeter)
            if circularity > 0.7:
                return ShapeType.CIRCLE, 0.8
            else:
                return ShapeType.OVAL, 0.7
        else:
            # その他の多角形
            if vertex_count == 5:
                return ShapeType.PARALLELOGRAM, 0.6
            elif vertex_count == 6:
                return ShapeType.TRAPEZOID, 0.6
        
        return ShapeType.UNKNOWN, 0.3
    
    def _extract_text_from_shapes(self, cv_image: np.ndarray, shapes: List[DetectedShape]) -> None:
        """図形からテキストを抽出"""
        try:
            import pytesseract
            
            for shape in shapes:
                x, y, w, h = shape.bounding_box
                
                # 図形領域のROIを抽出
                roi = cv_image[y:y+h, x:x+w]
                
                # OCR実行
                text = pytesseract.image_to_string(roi, lang='jpn+eng').strip()
                if text:
                    shape.text_content = text
                    
        except ImportError:
            self.logger.warning("pytesseractが利用できないため、テキスト抽出をスキップします")
        except Exception as e:
            self.logger.warning(f"テキスト抽出中にエラー: {e}")
    
    def _detect_connections(self, processed_image: np.ndarray, shapes: List[DetectedShape], 
                          options: FlowchartAnalysisOptions) -> List[FlowConnection]:
        """接続関係の検出"""
        connections = []
        
        # 線検出（Hough変換）
        edges = cv2.Canny(processed_image, *options.edge_detection_threshold)
        lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=50, minLineLength=30, maxLineGap=10)
        
        if lines is None:
            return connections
        
        connection_id = 0
        
        for line in lines:
            x1, y1, x2, y2 = line[0]
            line_length = np.sqrt((x2-x1)**2 + (y2-y1)**2)
            
            if line_length < 20:  # 短すぎる線は除外
                continue
            
            # この線に近い図形を探す
            source_shape = self._find_nearest_shape(shapes, (x1, y1), options.max_connection_distance)
            target_shape = self._find_nearest_shape(shapes, (x2, y2), options.max_connection_distance)
            
            if source_shape and target_shape and source_shape != target_shape:
                # 方向の判定
                direction = self._determine_line_direction(x1, y1, x2, y2)
                
                connection = FlowConnection(
                    connection_id=f"conn_{connection_id}",
                    source_shape_id=source_shape.shape_id,
                    target_shape_id=target_shape.shape_id,
                    connection_points=[(x1, y1), (x2, y2)],
                    direction=direction,
                    confidence=0.7,
                    properties={
                        'line_length': line_length,
                        'line_angle': math.degrees(math.atan2(y2-y1, x2-x1))
                    }
                )
                connections.append(connection)
                connection_id += 1
        
        return connections
    
    def _find_nearest_shape(self, shapes: List[DetectedShape], point: Tuple[int, int], max_distance: int) -> Optional[DetectedShape]:
        """指定点に最も近い図形を検索"""
        px, py = point
        nearest_shape = None
        min_distance = float('inf')
        
        for shape in shapes:
            cx, cy = shape.center
            distance = np.sqrt((px - cx)**2 + (py - cy)**2)
            
            if distance < max_distance and distance < min_distance:
                min_distance = distance
                nearest_shape = shape
        
        return nearest_shape
    
    def _determine_line_direction(self, x1: int, y1: int, x2: int, y2: int) -> FlowDirection:
        """線の方向判定"""
        dx = x2 - x1
        dy = y2 - y1
        
        if abs(dx) > abs(dy):
            return FlowDirection.LEFT_RIGHT if dx > 0 else FlowDirection.RIGHT_LEFT
        else:
            return FlowDirection.TOP_DOWN if dy > 0 else FlowDirection.BOTTOM_UP
    
    def _determine_flowchart_type(self, shapes: List[DetectedShape], connections: List[FlowConnection]) -> FlowchartType:
        """フローチャートタイプの判定"""
        shape_types = [shape.shape_type for shape in shapes]
        
        # 決定ノードの存在をチェック
        has_decisions = any(shape_type == ShapeType.DIAMOND for shape_type in shape_types)
        
        # 開始/終了ノードの存在をチェック
        has_terminals = any(shape_type == ShapeType.OVAL for shape_type in shape_types)
        
        if has_decisions and has_terminals:
            return FlowchartType.DECISION_TREE
        elif has_decisions:
            return FlowchartType.DECISION_FLOW
        elif len(shapes) > 5 and len(connections) > 3:
            return FlowchartType.PROCESS_FLOW
        else:
            return FlowchartType.SIMPLE_DIAGRAM
    
    def _determine_flow_direction(self, shapes: List[DetectedShape], connections: List[FlowConnection]) -> FlowDirection:
        """フロー方向の判定"""
        if not connections:
            return FlowDirection.TOP_DOWN
        
        directions = [conn.direction for conn in connections]
        
        # 最も多い方向を採用
        direction_counts = {}
        for direction in directions:
            direction_counts[direction] = direction_counts.get(direction, 0) + 1
        
        if len(direction_counts) == 1:
            return list(direction_counts.keys())[0]
        else:
            return FlowDirection.MIXED
    
    def _generate_mermaid_code(self, shapes: List[DetectedShape], connections: List[FlowConnection], 
                              flowchart_type: FlowchartType) -> str:
        """Mermaid記法の生成"""
        mermaid_lines = ["flowchart TD"]
        
        # ノードの定義
        for shape in shapes:
            node_id = shape.shape_id
            text = shape.text_content or f"Node {node_id}"
            
            # 図形タイプに応じた記法
            if shape.shape_type == ShapeType.DIAMOND:
                mermaid_lines.append(f"    {node_id}{{{text}}}")
            elif shape.shape_type == ShapeType.OVAL:
                mermaid_lines.append(f"    {node_id}([{text}])")
            elif shape.shape_type == ShapeType.RECTANGLE:
                mermaid_lines.append(f"    {node_id}[{text}]")
            else:
                mermaid_lines.append(f"    {node_id}[{text}]")
        
        # 接続の定義
        for connection in connections:
            source_id = connection.source_shape_id
            target_id = connection.target_shape_id
            label = connection.label or ""
            
            if label:
                mermaid_lines.append(f"    {source_id} -->|{label}| {target_id}")
            else:
                mermaid_lines.append(f"    {source_id} --> {target_id}")
        
        return "\n".join(mermaid_lines)
    
    def _create_flowchart_conversion(self, result: FlowchartAnalysisResult) -> FlowchartConversion:
        """FlowchartConversionオブジェクトの作成"""
        # FlowchartNodeの作成
        nodes = []
        for shape in result.detected_shapes:
            node_type = self._map_shape_to_node_type(shape.shape_type)
            node = FlowchartNode(
                node_id=shape.shape_id,
                node_type=node_type,
                label=shape.text_content or f"Node {shape.shape_id}",
                position=shape.center,
                properties=shape.properties
            )
            nodes.append(node)
        
        # FlowchartConnectionの作成
        connections = []
        for conn in result.connections:
            flow_conn = FlowchartConnection(
                connection_id=conn.connection_id,
                source_node_id=conn.source_shape_id,
                target_node_id=conn.target_shape_id,
                label=conn.label,
                connection_type="direct"
            )
            connections.append(flow_conn)
        
        return FlowchartConversion(
            conversion_id=result.analysis_id,
            source_image="analysis_result",
            flowchart_type=result.flowchart_type,
            nodes=nodes,
            connections=connections,
            mermaid_code=result.mermaid_code,
            status=ConversionStatus.COMPLETED if not result.processing_errors else ConversionStatus.PARTIAL_SUCCESS
        )
    
    def _map_shape_to_node_type(self, shape_type: ShapeType) -> NodeType:
        """ShapeTypeをNodeTypeにマッピング"""
        mapping = {
            ShapeType.OVAL: NodeType.START_END,
            ShapeType.RECTANGLE: NodeType.PROCESS,
            ShapeType.DIAMOND: NodeType.DECISION,
            ShapeType.PARALLELOGRAM: NodeType.INPUT_OUTPUT,
            ShapeType.CIRCLE: NodeType.CONNECTOR
        }
        return mapping.get(shape_type, NodeType.PROCESS)
    
    def _evaluate_flowchart_quality(self, result: FlowchartAnalysisResult) -> QualityScore:
        """フローチャート品質の評価"""
        metrics = []
        
        # 検出精度の評価
        detection_score = min(1.0, len(result.detected_shapes) / 10.0)  # 10個を最適とする
        metrics.append(MetricScore(
            metric=QualityMetric.COMPLETENESS,
            score=detection_score,
            weight=0.3
        ))
        
        # 接続関係の評価
        connection_ratio = len(result.connections) / max(1, len(result.detected_shapes))
        connection_score = min(1.0, connection_ratio)
        metrics.append(MetricScore(
            metric=QualityMetric.CONSISTENCY,
            score=connection_score,
            weight=0.3
        ))
        
        # 信頼度の評価
        if result.detected_shapes:
            avg_confidence = sum(shape.confidence for shape in result.detected_shapes) / len(result.detected_shapes)
            metrics.append(MetricScore(
                metric=QualityMetric.ACCURACY,
                score=avg_confidence,
                weight=0.4
            ))
        
        return QualityScore(
            score_id=f"flowchart_quality_{result.analysis_id}",
            element_id=result.analysis_id,
            metrics=metrics
        )
    
    def _generate_id(self) -> str:
        """IDの生成"""
        import uuid
        return str(uuid.uuid4())[:8]
    
    def _get_current_time_ms(self) -> float:
        """現在時刻をミリ秒で取得"""
        import time
        return time.time() * 1000
    
    def clear_cache(self) -> None:
        """キャッシュをクリア"""
        self._analysis_cache.clear()
        self.logger.info("フローチャート解析キャッシュをクリアしました")
    
    def get_supported_formats(self) -> List[str]:
        """サポートされている画像形式を取得"""
        return ['.png', '.jpg', '.jpeg', '.bmp', '.tiff']
    
    def validate_flowchart_logic(self, result: FlowchartAnalysisResult) -> List[str]:
        """フローチャートロジックの検証"""
        validation_errors = []
        
        # 開始ノードの確認
        start_nodes = [s for s in result.detected_shapes if s.shape_type == ShapeType.OVAL]
        if not start_nodes:
            validation_errors.append("開始ノードが見つかりません")
        
        # 決定ノードの出力確認
        for shape in result.detected_shapes:
            if shape.shape_type == ShapeType.DIAMOND:
                outgoing_connections = [c for c in result.connections if c.source_shape_id == shape.shape_id]
                if len(outgoing_connections) < 2:
                    validation_errors.append(f"決定ノード {shape.shape_id} の出力が不足しています")
        
        # 孤立ノードの確認
        connected_shapes = set()
        for conn in result.connections:
            connected_shapes.add(conn.source_shape_id)
            connected_shapes.add(conn.target_shape_id)
        
        for shape in result.detected_shapes:
            if shape.shape_id not in connected_shapes:
                validation_errors.append(f"孤立したノード {shape.shape_id} が検出されました")
        
        return validation_errors