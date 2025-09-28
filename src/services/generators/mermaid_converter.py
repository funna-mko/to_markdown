"""
MermaidConverter - Mermaid図表変換サービス

フローチャート、ダイアグラム、チャートなどの視覚的要素を
Mermaid記法に変換するための包括的なサービスです。

主な機能:
- フローチャートのMermaid変換
- ダイアグラムの構造解析と変換
- チャートデータのMermaid記法生成
- 視覚的レイアウトの保持
- インタラクティブ要素の対応
- 複数図表タイプのサポート

サポート対象:
- フローチャート (flowchart)
- シーケンス図 (sequenceDiagram)
- クラス図 (classDiagram)
- 状態図 (stateDiagram)
- ガントチャート (gantt)
- パイチャート (pie)
- ジャーニーマップ (journey)
- Git グラフ (gitgraph)

依存関係:
- numpy: 数値計算 (オプション)
- scipy: グラフ理論計算 (オプション)

Author: AI Assistant
Created: 2025年9月28日
"""

import logging
import re
from typing import Dict, List, Optional, Tuple, Any, Union, Set
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
import json
import math

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False

from ...models.content_element import ContentElement, ElementType
from ...models.flowchart_conversion import FlowchartConversion, FlowchartNode, FlowchartConnection
from ...models.quality_score import QualityScore, QualityMetric


class MermaidDiagramType(Enum):
    """Mermaid図表タイプ"""
    FLOWCHART = "flowchart"
    SEQUENCE_DIAGRAM = "sequenceDiagram"
    CLASS_DIAGRAM = "classDiagram"
    STATE_DIAGRAM = "stateDiagram"
    GANTT = "gantt"
    PIE = "pie"
    JOURNEY = "journey"
    GITGRAPH = "gitgraph"
    ENTITY_RELATIONSHIP = "erDiagram"
    USER_JOURNEY = "journey"
    REQUIREMENT = "requirementDiagram"
    MINDMAP = "mindmap"


class FlowchartDirection(Enum):
    """フローチャート方向"""
    TOP_DOWN = "TD"
    BOTTOM_UP = "BU"
    LEFT_RIGHT = "LR"
    RIGHT_LEFT = "RL"


class NodeShape(Enum):
    """ノード形状"""
    RECTANGLE = "rect"
    ROUNDED_RECT = "round"
    STADIUM = "stadium"
    CIRCLE = "circle"
    DIAMOND = "diamond"
    HEXAGON = "hexagon"
    PARALLELOGRAM = "parallelogram"
    TRAPEZOID = "trapezoid"
    DOUBLE_CIRCLE = "double_circle"


@dataclass
class MermaidConversionOptions:
    """Mermaid変換オプション"""
    diagram_type: MermaidDiagramType = MermaidDiagramType.FLOWCHART
    direction: FlowchartDirection = FlowchartDirection.TOP_DOWN
    include_styling: bool = True
    include_interactions: bool = False
    optimize_layout: bool = True
    preserve_colors: bool = True
    add_tooltips: bool = False
    generate_links: bool = False
    compact_mode: bool = False
    theme: str = "default"
    custom_styles: Dict[str, str] = field(default_factory=dict)
    node_prefix: str = "node"
    max_label_length: int = 50
    auto_wrap_text: bool = True
    include_metadata: bool = False


@dataclass
class MermaidNode:
    """Mermaidノード"""
    node_id: str
    label: str
    shape: NodeShape = NodeShape.RECTANGLE
    style_class: Optional[str] = None
    url: Optional[str] = None
    tooltip: Optional[str] = None
    custom_attributes: Dict[str, str] = field(default_factory=dict)
    position: Optional[Tuple[float, float]] = None


@dataclass
class MermaidEdge:
    """Mermaidエッジ（接続線）"""
    source_id: str
    target_id: str
    label: Optional[str] = None
    edge_type: str = "arrow"  # "arrow", "line", "dotted", "thick"
    style_class: Optional[str] = None
    length: int = 1  # 接続線の長さ（表示用）


@dataclass
class MermaidDiagram:
    """Mermaid図表"""
    diagram_id: str
    diagram_type: MermaidDiagramType
    title: Optional[str] = None
    nodes: List[MermaidNode] = field(default_factory=list)
    edges: List[MermaidEdge] = field(default_factory=list)
    styles: Dict[str, str] = field(default_factory=dict)
    interactions: Dict[str, str] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ConversionResult:
    """変換結果"""
    success: bool
    mermaid_code: str = ""
    diagram: Optional[MermaidDiagram] = None
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    processing_time_ms: float = 0.0
    quality_score: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class MermaidCodeGenerator:
    """Mermaidコードジェネレータ"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def generate_flowchart(self, diagram: MermaidDiagram, options: MermaidConversionOptions) -> str:
        """フローチャートコード生成"""
        lines = []
        
        # 図表宣言
        lines.append(f"flowchart {options.direction.value}")
        
        # タイトル
        if diagram.title:
            lines.append(f"    %%{{config: {{\"theme\": \"{options.theme}\"}}}}%%")
            lines.append(f"    title[\"{diagram.title}\"]")
        
        # ノード定義
        for node in diagram.nodes:
            node_def = self._format_node_definition(node)
            lines.append(f"    {node_def}")
        
        # エッジ定義
        for edge in diagram.edges:
            edge_def = self._format_edge_definition(edge)
            lines.append(f"    {edge_def}")
        
        # スタイル定義
        if options.include_styling and diagram.styles:
            lines.append("")
            for style_name, style_def in diagram.styles.items():
                lines.append(f"    classDef {style_name} {style_def}")
        
        # インタラクション
        if options.include_interactions and diagram.interactions:
            lines.append("")
            for node_id, interaction in diagram.interactions.items():
                lines.append(f"    click {node_id} \"{interaction}\"")
        
        return "\n".join(lines)
    
    def generate_sequence_diagram(self, diagram: MermaidDiagram, options: MermaidConversionOptions) -> str:
        """シーケンス図コード生成"""
        lines = ["sequenceDiagram"]
        
        if diagram.title:
            lines.append(f"    title {diagram.title}")
        
        # 参加者の抽出と宣言
        participants = set()
        for edge in diagram.edges:
            participants.add(edge.source_id)
            participants.add(edge.target_id)
        
        for participant in sorted(participants):
            lines.append(f"    participant {participant}")
        
        # メッセージ定義
        for edge in diagram.edges:
            arrow_type = self._get_sequence_arrow_type(edge.edge_type)
            message = edge.label or ""
            lines.append(f"    {edge.source_id}{arrow_type}{edge.target_id}: {message}")
        
        return "\n".join(lines)
    
    def generate_class_diagram(self, diagram: MermaidDiagram, options: MermaidConversionOptions) -> str:
        """クラス図コード生成"""
        lines = ["classDiagram"]
        
        if diagram.title:
            lines.append(f"    title {diagram.title}")
        
        # クラス定義
        for node in diagram.nodes:
            class_def = f"    class {node.node_id}"
            if node.custom_attributes:
                attributes = []
                methods = []
                
                for key, value in node.custom_attributes.items():
                    if key.startswith("attr_"):
                        attributes.append(value)
                    elif key.startswith("method_"):
                        methods.append(value)
                
                if attributes or methods:
                    class_def += " {"
                    lines.append(class_def)
                    
                    for attr in attributes:
                        lines.append(f"        {attr}")
                    
                    for method in methods:
                        lines.append(f"        {method}")
                    
                    lines.append("    }")
                else:
                    lines.append(class_def)
            else:
                lines.append(class_def)
        
        # 関係定義
        for edge in diagram.edges:
            relationship = self._get_class_relationship_type(edge.edge_type)
            label = f" : {edge.label}" if edge.label else ""
            lines.append(f"    {edge.source_id} {relationship} {edge.target_id}{label}")
        
        return "\n".join(lines)
    
    def generate_state_diagram(self, diagram: MermaidDiagram, options: MermaidConversionOptions) -> str:
        """状態図コード生成"""
        lines = ["stateDiagram-v2"]
        
        if diagram.title:
            lines.append(f"    title {diagram.title}")
        
        # 状態定義
        for node in diagram.nodes:
            if node.node_id == "start":
                lines.append("    [*] --> start")
            elif node.node_id == "end":
                lines.append("    end --> [*]")
            else:
                lines.append(f"    state \"{node.label}\" as {node.node_id}")
        
        # 遷移定義
        for edge in diagram.edges:
            transition_label = f" : {edge.label}" if edge.label else ""
            lines.append(f"    {edge.source_id} --> {edge.target_id}{transition_label}")
        
        return "\n".join(lines)
    
    def generate_gantt_chart(self, diagram: MermaidDiagram, options: MermaidConversionOptions) -> str:
        """ガントチャートコード生成"""
        lines = ["gantt"]
        
        if diagram.title:
            lines.append(f"    title {diagram.title}")
        
        lines.append("    dateFormat  YYYY-MM-DD")
        lines.append("    axisFormat  %m/%d")
        
        # セクションとタスク
        current_section = None
        for node in diagram.nodes:
            section = node.custom_attributes.get('section')
            if section and section != current_section:
                lines.append(f"    section {section}")
                current_section = section
            
            start_date = node.custom_attributes.get('start', '2024-01-01')
            duration = node.custom_attributes.get('duration', '1d')
            status = node.custom_attributes.get('status', '')
            
            task_line = f"    {node.label} :{status} {node.node_id}, {start_date}, {duration}"
            lines.append(task_line)
        
        return "\n".join(lines)
    
    def generate_pie_chart(self, diagram: MermaidDiagram, options: MermaidConversionOptions) -> str:
        """パイチャートコード生成"""
        lines = ["pie"]
        
        if diagram.title:
            lines.append(f"    title {diagram.title}")
        
        # データ項目
        for node in diagram.nodes:
            value = node.custom_attributes.get('value', 0)
            lines.append(f"    \"{node.label}\" : {value}")
        
        return "\n".join(lines)
    
    def _format_node_definition(self, node: MermaidNode) -> str:
        """ノード定義のフォーマット"""
        shape_start, shape_end = self._get_shape_delimiters(node.shape)
        label = self._wrap_text_if_needed(node.label, 50)
        
        node_def = f"{node.node_id}{shape_start}\"{label}\"{shape_end}"
        
        return node_def
    
    def _format_edge_definition(self, edge: MermaidEdge) -> str:
        """エッジ定義のフォーマット"""
        arrow = self._get_arrow_type(edge.edge_type)
        
        if edge.label:
            label = self._wrap_text_if_needed(edge.label, 30)
            return f"{edge.source_id} {arrow}|\"{label}\"| {edge.target_id}"
        else:
            return f"{edge.source_id} {arrow} {edge.target_id}"
    
    def _get_shape_delimiters(self, shape: NodeShape) -> Tuple[str, str]:
        """形状の区切り文字を取得"""
        delimiters = {
            NodeShape.RECTANGLE: ("[", "]"),
            NodeShape.ROUNDED_RECT: ("(", ")"),
            NodeShape.STADIUM: ("([", "])"),
            NodeShape.CIRCLE: ("((", "))"),
            NodeShape.DIAMOND: ("{", "}"),
            NodeShape.HEXAGON: ("{{", "}}"),
            NodeShape.PARALLELOGRAM: ("[/", "/]"),
            NodeShape.TRAPEZOID: ("[\\", "\\]"),
            NodeShape.DOUBLE_CIRCLE: ("(((", ")))")
        }
        return delimiters.get(shape, ("[", "]"))
    
    def _get_arrow_type(self, edge_type: str) -> str:
        """矢印タイプを取得"""
        arrow_types = {
            "arrow": "-->",
            "line": "---",
            "dotted": "-.-",
            "thick": "==>",
            "bidirectional": "<-->"
        }
        return arrow_types.get(edge_type, "-->")
    
    def _get_sequence_arrow_type(self, edge_type: str) -> str:
        """シーケンス図の矢印タイプを取得"""
        arrow_types = {
            "arrow": "->",
            "dotted": "-->>",
            "return": "-->>",
            "note": "->>"
        }
        return arrow_types.get(edge_type, "->")
    
    def _get_class_relationship_type(self, edge_type: str) -> str:
        """クラス図の関係タイプを取得"""
        relationships = {
            "inheritance": "<|--",
            "composition": "*--",
            "aggregation": "o--",
            "association": "-->",
            "dependency": "..>",
            "realization": "..|>"
        }
        return relationships.get(edge_type, "-->")
    
    def _wrap_text_if_needed(self, text: str, max_length: int) -> str:
        """必要に応じてテキストを折り返し"""
        if len(text) <= max_length:
            return text
        
        # 単語境界で折り返し
        words = text.split()
        lines = []
        current_line = []
        current_length = 0
        
        for word in words:
            if current_length + len(word) + 1 <= max_length:
                current_line.append(word)
                current_length += len(word) + 1
            else:
                if current_line:
                    lines.append(" ".join(current_line))
                    current_line = [word]
                    current_length = len(word)
                else:
                    # 単語が長すぎる場合は強制的に分割
                    lines.append(word[:max_length])
                    current_line = [word[max_length:]] if len(word) > max_length else []
                    current_length = len(word) - max_length if len(word) > max_length else 0
        
        if current_line:
            lines.append(" ".join(current_line))
        
        return "<br>".join(lines)


class FlowchartConverter:
    """フローチャート変換器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def convert_from_flowchart_conversion(self, flowchart_conversion: FlowchartConversion,
                                        options: MermaidConversionOptions) -> MermaidDiagram:
        """FlowchartConversionからMermaidDiagramに変換"""
        diagram = MermaidDiagram(
            diagram_id=flowchart_conversion.conversion_id,
            diagram_type=MermaidDiagramType.FLOWCHART,
            title=flowchart_conversion.metadata.get('title', 'Flowchart')
        )
        
        # ノード変換
        for node in flowchart_conversion.nodes:
            mermaid_node = self._convert_flowchart_node(node, options)
            diagram.nodes.append(mermaid_node)
        
        # 接続変換
        for connection in flowchart_conversion.connections:
            mermaid_edge = self._convert_flowchart_connection(connection, options)
            diagram.edges.append(mermaid_edge)
        
        # スタイル設定
        if options.include_styling:
            diagram.styles = self._generate_default_styles()
        
        return diagram
    
    def _convert_flowchart_node(self, node: FlowchartNode, options: MermaidConversionOptions) -> MermaidNode:
        """FlowchartNodeをMermaidNodeに変換"""
        # ノード形状の判定
        shape = self._determine_node_shape(node.node_type.value)
        
        # ラベルの処理
        label = node.label or node.node_id
        if options.auto_wrap_text:
            label = self._wrap_node_label(label, options.max_label_length)
        
        return MermaidNode(
            node_id=self._sanitize_node_id(node.node_id),
            label=label,
            shape=shape,
            position=node.position,
            custom_attributes={}
        )
    
    def _convert_flowchart_connection(self, connection: FlowchartConnection,
                                    options: MermaidConversionOptions) -> MermaidEdge:
        """FlowchartConnectionをMermaidEdgeに変換"""
        edge_type = "arrow"  # デフォルト値
        
        return MermaidEdge(
            source_id=self._sanitize_node_id(connection.from_node_id),
            target_id=self._sanitize_node_id(connection.to_node_id),
            label=connection.label,
            edge_type=edge_type
        )
    
    def _determine_node_shape(self, node_type: str) -> NodeShape:
        """ノードタイプから形状を決定"""
        shape_mapping = {
            'process': NodeShape.RECTANGLE,
            'decision': NodeShape.DIAMOND,
            'start': NodeShape.CIRCLE,
            'end': NodeShape.CIRCLE,
            'subprocess': NodeShape.ROUNDED_RECT,
            'data': NodeShape.PARALLELOGRAM,
            'document': NodeShape.ROUNDED_RECT,
            'terminal': NodeShape.STADIUM
        }
        return shape_mapping.get(node_type.lower(), NodeShape.RECTANGLE)
    
    def _determine_edge_type(self, connection_type: str) -> str:
        """接続タイプからエッジタイプを決定"""
        type_mapping = {
            'flow': 'arrow',
            'decision_yes': 'arrow',
            'decision_no': 'arrow',
            'data_flow': 'arrow',
            'control_flow': 'thick',
            'dotted': 'dotted',
            'bidirectional': 'bidirectional'
        }
        return type_mapping.get(connection_type.lower(), 'arrow')
    
    def _generate_default_styles(self) -> Dict[str, str]:
        """デフォルトスタイルを生成"""
        return {
            'startEnd': 'fill:#e1f5fe,stroke:#01579b,stroke-width:2px',
            'process': 'fill:#f3e5f5,stroke:#4a148c,stroke-width:2px',
            'decision': 'fill:#fff3e0,stroke:#e65100,stroke-width:2px',
            'data': 'fill:#e8f5e8,stroke:#2e7d32,stroke-width:2px'
        }
    
    def _wrap_node_label(self, label: str, max_length: int) -> str:
        """ノードラベルの折り返し"""
        if len(label) <= max_length:
            return label
        
        # 改行で分割
        words = label.split()
        lines = []
        current_line = []
        current_length = 0
        
        for word in words:
            if current_length + len(word) + 1 <= max_length:
                current_line.append(word)
                current_length += len(word) + 1
            else:
                if current_line:
                    lines.append(" ".join(current_line))
                current_line = [word]
                current_length = len(word)
        
        if current_line:
            lines.append(" ".join(current_line))
        
        return "\\n".join(lines)
    
    def _sanitize_node_id(self, node_id: str) -> str:
        """ノードIDのサニタイズ"""
        # 英数字とアンダースコアのみ許可
        sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', node_id)
        
        # 先頭が数字の場合はプレフィックスを追加
        if sanitized and sanitized[0].isdigit():
            sanitized = f"node_{sanitized}"
        
        return sanitized or "node"


class MermaidConverter:
    """
    Mermaid変換サービス
    
    各種図表やダイアグラムをMermaid記法に変換する
    包括的なサービスです。
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.code_generator = MermaidCodeGenerator()
        self.flowchart_converter = FlowchartConverter()
        
        # 変換統計
        self._conversion_stats = {
            'total_conversions': 0,
            'successful_conversions': 0,
            'failed_conversions': 0,
            'diagram_types': {}
        }
    
    def convert_content_element(self, element: ContentElement,
                              options: Optional[MermaidConversionOptions] = None) -> ConversionResult:
        """
        ContentElementからMermaidコードを生成
        
        Args:
            element: 変換対象のコンテンツ要素
            options: 変換オプション
            
        Returns:
            変換結果
        """
        if options is None:
            options = MermaidConversionOptions()
        
        start_time = self._get_current_time_ms()
        result = ConversionResult(success=False)
        
        try:
            self.logger.info(f"Mermaid変換開始: 要素タイプ {element.element_type}")
            
            # 要素タイプに応じた変換
            if element.element_type == ElementType.FLOWCHART:
                result = self._convert_flowchart_element(element, options)
            elif element.element_type == ElementType.DIAGRAM:
                result = self._convert_diagram_element(element, options)
            elif element.element_type == ElementType.CHART:
                result = self._convert_chart_element(element, options)
            else:
                result = self._convert_generic_element(element, options)
            
            # 品質評価
            if result.success and result.mermaid_code:
                result.quality_score = self._evaluate_mermaid_quality(result.mermaid_code)
            
            # 統計更新
            self._update_conversion_stats(result, options.diagram_type)
            
            self.logger.info("Mermaid変換が完了しました")
            
        except Exception as e:
            error_msg = f"Mermaid変換中にエラーが発生: {str(e)}"
            self.logger.error(error_msg)
            result.errors.append(error_msg)
            result.success = False
        
        finally:
            result.processing_time_ms = self._get_current_time_ms() - start_time
        
        return result
    
    def convert_flowchart_conversion(self, flowchart_conversion: FlowchartConversion,
                                   options: Optional[MermaidConversionOptions] = None) -> ConversionResult:
        """
        FlowchartConversionからMermaidコードを生成
        
        Args:
            flowchart_conversion: フローチャート変換データ
            options: 変換オプション
            
        Returns:
            変換結果
        """
        if options is None:
            options = MermaidConversionOptions()
        
        start_time = self._get_current_time_ms()
        result = ConversionResult(success=False)
        
        try:
            self.logger.info(f"FlowchartConversion変換開始: {flowchart_conversion.conversion_id}")
            
            # MermaidDiagramに変換
            diagram = self.flowchart_converter.convert_from_flowchart_conversion(
                flowchart_conversion, options
            )
            
            # Mermaidコード生成
            mermaid_code = self.code_generator.generate_flowchart(diagram, options)
            
            result.success = True
            result.mermaid_code = mermaid_code
            result.diagram = diagram
            
            # 品質評価
            result.quality_score = self._evaluate_mermaid_quality(mermaid_code)
            
            self.logger.info("FlowchartConversion変換が完了しました")
            
        except Exception as e:
            error_msg = f"FlowchartConversion変換中にエラーが発生: {str(e)}"
            self.logger.error(error_msg)
            result.errors.append(error_msg)
            result.success = False
        
        finally:
            result.processing_time_ms = self._get_current_time_ms() - start_time
        
        return result
    
    def _convert_flowchart_element(self, element: ContentElement,
                                 options: MermaidConversionOptions) -> ConversionResult:
        """フローチャート要素の変換"""
        result = ConversionResult(success=False)
        
        try:
            # フローチャートデータの抽出
            flowchart_data = element.metadata.get('flowchart_data')
            
            if not flowchart_data:
                # テキストからフローチャートを推測
                result = self._convert_text_to_flowchart(element.content_text, options)
            else:
                # 構造化データから変換
                result = self._convert_structured_flowchart(flowchart_data, options)
            
        except Exception as e:
            result.errors.append(f"フローチャート変換エラー: {str(e)}")
        
        return result
    
    def _convert_diagram_element(self, element: ContentElement,
                               options: MermaidConversionOptions) -> ConversionResult:
        """ダイアグラム要素の変換"""
        result = ConversionResult(success=False)
        
        try:
            diagram_type = element.metadata.get('diagram_type', 'flowchart')
            
            # 図表タイプに応じた変換
            if diagram_type.lower() in ['sequence', 'sequence_diagram']:
                result = self._convert_to_sequence_diagram(element, options)
            elif diagram_type.lower() in ['class', 'class_diagram']:
                result = self._convert_to_class_diagram(element, options)
            elif diagram_type.lower() in ['state', 'state_diagram']:
                result = self._convert_to_state_diagram(element, options)
            else:
                result = self._convert_text_to_flowchart(element.content_text, options)
            
        except Exception as e:
            result.errors.append(f"ダイアグラム変換エラー: {str(e)}")
        
        return result
    
    def _convert_chart_element(self, element: ContentElement,
                             options: MermaidConversionOptions) -> ConversionResult:
        """チャート要素の変換"""
        result = ConversionResult(success=False)
        
        try:
            chart_type = element.metadata.get('chart_type', 'pie')
            chart_data = element.metadata.get('chart_data', [])
            
            if chart_type.lower() == 'pie':
                result = self._convert_to_pie_chart(chart_data, element.content_text, options)
            elif chart_type.lower() == 'gantt':
                result = self._convert_to_gantt_chart(chart_data, element.content_text, options)
            else:
                result.warnings.append(f"サポートされていないチャートタイプ: {chart_type}")
                result = self._convert_generic_element(element, options)
            
        except Exception as e:
            result.errors.append(f"チャート変換エラー: {str(e)}")
        
        return result
    
    def _convert_generic_element(self, element: ContentElement,
                               options: MermaidConversionOptions) -> ConversionResult:
        """汎用要素の変換"""
        result = ConversionResult(success=False)
        
        try:
            # テキストコンテンツからフローチャートを推測
            result = self._convert_text_to_flowchart(element.content_text, options)
            
            if not result.success:
                # 単純なダイアグラムとして処理
                diagram = MermaidDiagram(
                    diagram_id="generic_diagram",
                    diagram_type=MermaidDiagramType.FLOWCHART,
                    title=element.metadata.get('title', 'Diagram')
                )
                
                # 単一ノード作成
                node = MermaidNode(
                    node_id="content",
                    label=element.content_text[:50] + "..." if len(element.content_text) > 50 else element.content_text,
                    shape=NodeShape.RECTANGLE
                )
                diagram.nodes.append(node)
                
                result.diagram = diagram
                result.mermaid_code = self.code_generator.generate_flowchart(diagram, options)
                result.success = True
            
        except Exception as e:
            result.errors.append(f"汎用変換エラー: {str(e)}")
        
        return result
    
    def _convert_text_to_flowchart(self, text: str, options: MermaidConversionOptions) -> ConversionResult:
        """テキストからフローチャートを推測変換"""
        result = ConversionResult(success=False)
        
        try:
            # キーワードベースのフローチャート抽出
            lines = text.split('\n')
            nodes = []
            edges = []
            node_counter = 1
            
            # ステップやプロセスを探す
            step_patterns = [
                r'^\d+\.\s*(.+)',
                r'^ステップ\s*\d+[：:]\s*(.+)',
                r'^[①-⑳]\s*(.+)',
                r'^・\s*(.+)',
                r'^-\s*(.+)'
            ]
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                for pattern in step_patterns:
                    match = re.match(pattern, line)
                    if match:
                        step_text = match.group(1).strip()
                        
                        node = MermaidNode(
                            node_id=f"step_{node_counter}",
                            label=step_text,
                            shape=NodeShape.RECTANGLE
                        )
                        nodes.append(node)
                        
                        # 前のノードとの接続を作成
                        if node_counter > 1:
                            edge = MermaidEdge(
                                source_id=f"step_{node_counter - 1}",
                                target_id=f"step_{node_counter}"
                            )
                            edges.append(edge)
                        
                        node_counter += 1
                        break
            
            if nodes:
                diagram = MermaidDiagram(
                    diagram_id="text_flowchart",
                    diagram_type=MermaidDiagramType.FLOWCHART,
                    title="Text-based Flowchart",
                    nodes=nodes,
                    edges=edges
                )
                
                result.diagram = diagram
                result.mermaid_code = self.code_generator.generate_flowchart(diagram, options)
                result.success = True
            
        except Exception as e:
            result.errors.append(f"テキスト解析エラー: {str(e)}")
        
        return result
    
    def _convert_to_sequence_diagram(self, element: ContentElement,
                                   options: MermaidConversionOptions) -> ConversionResult:
        """シーケンス図への変換"""
        result = ConversionResult(success=False)
        
        # 簡単な実装例
        diagram = MermaidDiagram(
            diagram_id="sequence_diagram",
            diagram_type=MermaidDiagramType.SEQUENCE_DIAGRAM,
            title=element.metadata.get('title', 'Sequence Diagram')
        )
        
        result.diagram = diagram
        result.mermaid_code = self.code_generator.generate_sequence_diagram(diagram, options)
        result.success = True
        
        return result
    
    def _convert_to_class_diagram(self, element: ContentElement,
                                options: MermaidConversionOptions) -> ConversionResult:
        """クラス図への変換"""
        result = ConversionResult(success=False)
        
        # 簡単な実装例
        diagram = MermaidDiagram(
            diagram_id="class_diagram",
            diagram_type=MermaidDiagramType.CLASS_DIAGRAM,
            title=element.metadata.get('title', 'Class Diagram')
        )
        
        result.diagram = diagram
        result.mermaid_code = self.code_generator.generate_class_diagram(diagram, options)
        result.success = True
        
        return result
    
    def _convert_to_state_diagram(self, element: ContentElement,
                                options: MermaidConversionOptions) -> ConversionResult:
        """状態図への変換"""
        result = ConversionResult(success=False)
        
        # 簡単な実装例
        diagram = MermaidDiagram(
            diagram_id="state_diagram",
            diagram_type=MermaidDiagramType.STATE_DIAGRAM,
            title=element.metadata.get('title', 'State Diagram')
        )
        
        result.diagram = diagram
        result.mermaid_code = self.code_generator.generate_state_diagram(diagram, options)
        result.success = True
        
        return result
    
    def _convert_to_pie_chart(self, chart_data: List[Dict], title: str,
                            options: MermaidConversionOptions) -> ConversionResult:
        """パイチャートへの変換"""
        result = ConversionResult(success=False)
        
        try:
            diagram = MermaidDiagram(
                diagram_id="pie_chart",
                diagram_type=MermaidDiagramType.PIE,
                title=title or "Pie Chart"
            )
            
            for item in chart_data:
                node = MermaidNode(
                    node_id=f"item_{len(diagram.nodes)}",
                    label=item.get('label', 'Item'),
                    custom_attributes={'value': item.get('value', 0)}
                )
                diagram.nodes.append(node)
            
            result.diagram = diagram
            result.mermaid_code = self.code_generator.generate_pie_chart(diagram, options)
            result.success = True
            
        except Exception as e:
            result.errors.append(f"パイチャート変換エラー: {str(e)}")
        
        return result
    
    def _convert_to_gantt_chart(self, chart_data: List[Dict], title: str,
                              options: MermaidConversionOptions) -> ConversionResult:
        """ガントチャートへの変換"""
        result = ConversionResult(success=False)
        
        try:
            diagram = MermaidDiagram(
                diagram_id="gantt_chart",
                diagram_type=MermaidDiagramType.GANTT,
                title=title or "Gantt Chart"
            )
            
            for item in chart_data:
                node = MermaidNode(
                    node_id=f"task_{len(diagram.nodes)}",
                    label=item.get('label', 'Task'),
                    custom_attributes={
                        'section': item.get('section', 'Default'),
                        'start': item.get('start', '2024-01-01'),
                        'duration': item.get('duration', '1d'),
                        'status': item.get('status', '')
                    }
                )
                diagram.nodes.append(node)
            
            result.diagram = diagram
            result.mermaid_code = self.code_generator.generate_gantt_chart(diagram, options)
            result.success = True
            
        except Exception as e:
            result.errors.append(f"ガントチャート変換エラー: {str(e)}")
        
        return result
    
    def _convert_structured_flowchart(self, flowchart_data: Dict,
                                    options: MermaidConversionOptions) -> ConversionResult:
        """構造化フローチャートデータの変換"""
        result = ConversionResult(success=False)
        
        try:
            diagram = MermaidDiagram(
                diagram_id="structured_flowchart",
                diagram_type=MermaidDiagramType.FLOWCHART,
                title=flowchart_data.get('title', 'Flowchart')
            )
            
            # ノード変換
            for node_data in flowchart_data.get('nodes', []):
                node = MermaidNode(
                    node_id=node_data.get('id', f"node_{len(diagram.nodes)}"),
                    label=node_data.get('label', ''),
                    shape=NodeShape(node_data.get('shape', 'rect'))
                )
                diagram.nodes.append(node)
            
            # エッジ変換
            for edge_data in flowchart_data.get('edges', []):
                edge = MermaidEdge(
                    source_id=edge_data.get('source', ''),
                    target_id=edge_data.get('target', ''),
                    label=edge_data.get('label', ''),
                    edge_type=edge_data.get('type', 'arrow')
                )
                diagram.edges.append(edge)
            
            result.diagram = diagram
            result.mermaid_code = self.code_generator.generate_flowchart(diagram, options)
            result.success = True
            
        except Exception as e:
            result.errors.append(f"構造化データ変換エラー: {str(e)}")
        
        return result
    
    def _evaluate_mermaid_quality(self, mermaid_code: str) -> float:
        """Mermaidコードの品質評価"""
        quality_score = 1.0
        
        try:
            lines = mermaid_code.split('\n')
            
            # 基本的な構文チェック
            if not any(line.strip().startswith(('flowchart', 'sequenceDiagram', 'classDiagram')) 
                      for line in lines):
                quality_score -= 0.3
            
            # ノード数チェック（適切な複雑さ）
            node_count = len([line for line in lines if '-->' in line or '---' in line])
            if node_count == 0:
                quality_score -= 0.2
            elif node_count > 20:
                quality_score -= 0.1  # 複雑すぎる
            
            # ラベルの存在チェック
            has_labels = any('|' in line for line in lines)
            if not has_labels:
                quality_score -= 0.1
            
            # インデント整合性
            indented_lines = [line for line in lines if line.startswith('    ')]
            if len(indented_lines) == 0:
                quality_score -= 0.1
            
        except Exception as e:
            self.logger.warning(f"品質評価中にエラー: {e}")
            quality_score = 0.5
        
        return max(0.0, min(1.0, quality_score))
    
    def _update_conversion_stats(self, result: ConversionResult, diagram_type: MermaidDiagramType) -> None:
        """変換統計の更新"""
        self._conversion_stats['total_conversions'] += 1
        
        if result.success:
            self._conversion_stats['successful_conversions'] += 1
        else:
            self._conversion_stats['failed_conversions'] += 1
        
        diagram_type_name = diagram_type.value
        if diagram_type_name not in self._conversion_stats['diagram_types']:
            self._conversion_stats['diagram_types'][diagram_type_name] = 0
        self._conversion_stats['diagram_types'][diagram_type_name] += 1
    
    def _get_current_time_ms(self) -> float:
        """現在時刻をミリ秒で取得"""
        import time
        return time.time() * 1000
    
    def get_conversion_stats(self) -> Dict[str, Any]:
        """変換統計の取得"""
        return self._conversion_stats.copy()
    
    def reset_stats(self) -> None:
        """統計のリセット"""
        self._conversion_stats = {
            'total_conversions': 0,
            'successful_conversions': 0,
            'failed_conversions': 0,
            'diagram_types': {}
        }
    
    def get_supported_diagram_types(self) -> List[MermaidDiagramType]:
        """サポートされる図表タイプ一覧"""
        return list(MermaidDiagramType)
    
    def validate_mermaid_syntax(self, mermaid_code: str) -> List[str]:
        """Mermaid構文の検証"""
        issues = []
        
        lines = mermaid_code.split('\n')
        
        # 図表宣言の確認
        if not lines or not any(line.strip().startswith(('flowchart', 'sequenceDiagram', 'classDiagram', 'stateDiagram', 'gantt', 'pie')) for line in lines):
            issues.append("図表タイプの宣言が見つかりません")
        
        # インデントの確認
        for i, line in enumerate(lines, 1):
            if line.strip() and not line.startswith('    ') and not line.strip().startswith(('flowchart', 'sequenceDiagram', 'classDiagram')):
                if '-->' in line or '---' in line:
                    issues.append(f"行 {i}: インデントが正しくありません")
        
        return issues