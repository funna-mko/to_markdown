"""
フローチャート変換モデル
フローチャート変換処理を管理するモデル
"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple
import uuid


class FlowchartType(Enum):
    """フローチャートの種類"""
    BASIC_FLOWCHART = "BASIC_FLOWCHART"         # 基本フローチャート
    DECISION_TREE = "DECISION_TREE"             # 決定木
    PROCESS_FLOW = "PROCESS_FLOW"               # プロセスフロー
    WORKFLOW = "WORKFLOW"                       # ワークフロー
    ORGANIZATIONAL = "ORGANIZATIONAL"           # 組織図
    NETWORK_DIAGRAM = "NETWORK_DIAGRAM"         # ネットワーク図


class NodeType(Enum):
    """ノードの種類"""
    START = "START"             # 開始
    END = "END"                 # 終了
    PROCESS = "PROCESS"         # 処理
    DECISION = "DECISION"       # 判断・分岐
    INPUT_OUTPUT = "INPUT_OUTPUT"  # 入出力
    CONNECTOR = "CONNECTOR"     # 結合子
    DOCUMENT = "DOCUMENT"       # 文書
    DATA = "DATA"              # データ


class ConversionStatus(Enum):
    """変換状態"""
    PENDING = "PENDING"         # 変換待機
    ANALYZING = "ANALYZING"     # 解析中
    CONVERTING = "CONVERTING"   # 変換中
    COMPLETED = "COMPLETED"     # 変換完了
    FAILED = "FAILED"          # 変換失敗


class FlowchartConversionError(Exception):
    """フローチャート変換関連のエラー"""
    pass


@dataclass
class FlowchartNode:
    """フローチャートノード"""
    node_id: str                            # ノードID
    node_type: NodeType                     # ノード種類
    label: str = ""                         # ノードラベル
    position: Tuple[float, float] = (0.0, 0.0)  # 位置（X, Y）
    size: Tuple[float, float] = (100.0, 50.0)   # サイズ（幅, 高さ）
    style: Dict[str, Any] = field(default_factory=dict)  # スタイル情報
    
    def __post_init__(self):
        """初期化後の処理"""
        if not self.node_id:
            self.node_id = str(uuid.uuid4())
    
    def to_mermaid(self) -> str:
        """Mermaid記法に変換"""
        if self.node_type == NodeType.START:
            return f"    {self.node_id}([{self.label}])"
        elif self.node_type == NodeType.END:
            return f"    {self.node_id}([{self.label}])"
        elif self.node_type == NodeType.DECISION:
            return f"    {self.node_id}{{{self.label}}}"
        elif self.node_type == NodeType.PROCESS:
            return f"    {self.node_id}[{self.label}]"
        elif self.node_type == NodeType.INPUT_OUTPUT:
            return f"    {self.node_id}[/{self.label}/]"
        elif self.node_type == NodeType.DOCUMENT:
            return f"    {self.node_id}[{self.label}]"
        else:
            return f"    {self.node_id}[{self.label}]"
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式への変換"""
        return {
            'node_id': self.node_id,
            'node_type': self.node_type.value,
            'label': self.label,
            'position': list(self.position),
            'size': list(self.size),
            'style': self.style.copy()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'FlowchartNode':
        """辞書からの復元"""
        node_type = NodeType(data['node_type'])
        position = tuple(data.get('position', [0.0, 0.0]))
        size = tuple(data.get('size', [100.0, 50.0]))
        
        return cls(
            node_id=data['node_id'],
            node_type=node_type,
            label=data.get('label', ''),
            position=position,
            size=size,
            style=data.get('style', {})
        )


@dataclass
class FlowchartConnection:
    """フローチャート接続"""
    connection_id: str                      # 接続ID
    from_node_id: str                       # 開始ノードID
    to_node_id: str                         # 終了ノードID
    label: str = ""                         # 接続ラベル
    style: Dict[str, Any] = field(default_factory=dict)  # スタイル情報
    
    def __post_init__(self):
        """初期化後の処理"""
        if not self.connection_id:
            self.connection_id = str(uuid.uuid4())
    
    def to_mermaid(self) -> str:
        """Mermaid記法に変換"""
        if self.label:
            return f"    {self.from_node_id} -->|{self.label}| {self.to_node_id}"
        else:
            return f"    {self.from_node_id} --> {self.to_node_id}"
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式への変換"""
        return {
            'connection_id': self.connection_id,
            'from_node_id': self.from_node_id,
            'to_node_id': self.to_node_id,
            'label': self.label,
            'style': self.style.copy()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'FlowchartConnection':
        """辞書からの復元"""
        return cls(
            connection_id=data['connection_id'],
            from_node_id=data['from_node_id'],
            to_node_id=data['to_node_id'],
            label=data.get('label', ''),
            style=data.get('style', {})
        )


@dataclass
class FlowchartConversion:
    """
    フローチャート変換処理を管理するモデル
    
    フローチャートの解析、Mermaid記法への変換、
    処理状況の管理を行う
    """
    conversion_id: str                                      # 変換ID
    source_element_id: str                                  # ソース要素ID
    flowchart_type: FlowchartType                          # フローチャート種類
    nodes: List[FlowchartNode] = field(default_factory=list)  # ノード一覧
    connections: List[FlowchartConnection] = field(default_factory=list)  # 接続一覧
    status: ConversionStatus = ConversionStatus.PENDING     # 変換状態
    created_at: Optional[datetime] = None                   # 作成日時
    completed_at: Optional[datetime] = None                 # 完了日時
    mermaid_output: str = ""                               # Mermaid出力
    conversion_notes: str = ""                             # 変換メモ
    metadata: Dict[str, Any] = field(default_factory=dict)  # メタデータ
    
    def __post_init__(self):
        """初期化後の処理"""
        self._validate_conversion()
        if self.created_at is None:
            self.created_at = datetime.now()
    
    def _validate_conversion(self) -> None:
        """変換情報の検証"""
        if not self.conversion_id:
            raise FlowchartConversionError("変換IDは必須です")
        
        if not self.source_element_id:
            raise FlowchartConversionError("ソース要素IDは必須です")
        
        if not isinstance(self.flowchart_type, FlowchartType):
            raise FlowchartConversionError(f"無効なフローチャート種類: {self.flowchart_type}")
    
    def add_node(self, node: FlowchartNode) -> None:
        """ノードを追加"""
        # 重複チェック
        existing_ids = [n.node_id for n in self.nodes]
        if node.node_id in existing_ids:
            raise FlowchartConversionError(f"ノードID {node.node_id} は既に存在します")
        
        self.nodes.append(node)
    
    def remove_node(self, node_id: str) -> bool:
        """ノードを削除"""
        for i, node in enumerate(self.nodes):
            if node.node_id == node_id:
                # 関連する接続も削除
                self.connections = [conn for conn in self.connections 
                                  if conn.from_node_id != node_id and conn.to_node_id != node_id]
                del self.nodes[i]
                return True
        return False
    
    def get_node(self, node_id: str) -> Optional[FlowchartNode]:
        """ノードを取得"""
        for node in self.nodes:
            if node.node_id == node_id:
                return node
        return None
    
    def add_connection(self, connection: FlowchartConnection) -> None:
        """接続を追加"""
        # ノードの存在チェック
        from_exists = any(n.node_id == connection.from_node_id for n in self.nodes)
        to_exists = any(n.node_id == connection.to_node_id for n in self.nodes)
        
        if not from_exists:
            raise FlowchartConversionError(f"開始ノード {connection.from_node_id} が見つかりません")
        
        if not to_exists:
            raise FlowchartConversionError(f"終了ノード {connection.to_node_id} が見つかりません")
        
        self.connections.append(connection)
    
    def remove_connection(self, connection_id: str) -> bool:
        """接続を削除"""
        for i, connection in enumerate(self.connections):
            if connection.connection_id == connection_id:
                del self.connections[i]
                return True
        return False
    
    def get_connection(self, connection_id: str) -> Optional[FlowchartConnection]:
        """接続を取得"""
        for connection in self.connections:
            if connection.connection_id == connection_id:
                return connection
        return None
    
    def start_conversion(self) -> None:
        """変換を開始"""
        if self.status != ConversionStatus.PENDING:
            raise FlowchartConversionError(f"変換は既に開始されています（状態: {self.status.value}）")
        
        self.status = ConversionStatus.ANALYZING
    
    def complete_conversion(self) -> None:
        """変換を完了"""
        if self.status not in [ConversionStatus.ANALYZING, ConversionStatus.CONVERTING]:
            raise FlowchartConversionError(f"変換中でない状態では完了できません（状態: {self.status.value}）")
        
        self.status = ConversionStatus.COMPLETED
        self.completed_at = datetime.now()
        
        # Mermaid出力を生成
        self._generate_mermaid_output()
    
    def fail_conversion(self, error_message: str = "") -> None:
        """変換を失敗状態にする"""
        self.status = ConversionStatus.FAILED
        self.completed_at = datetime.now()
        if error_message:
            self.conversion_notes = error_message
    
    def _generate_mermaid_output(self) -> None:
        """Mermaid出力を生成"""
        lines = []
        
        # フローチャート種類に応じてヘッダーを設定
        if self.flowchart_type == FlowchartType.BASIC_FLOWCHART:
            lines.append("```mermaid")
            lines.append("flowchart TD")
        elif self.flowchart_type == FlowchartType.DECISION_TREE:
            lines.append("```mermaid")
            lines.append("flowchart TD")
        elif self.flowchart_type == FlowchartType.WORKFLOW:
            lines.append("```mermaid")
            lines.append("flowchart LR")
        else:
            lines.append("```mermaid")
            lines.append("flowchart TD")
        
        # ノードを追加
        for node in self.nodes:
            lines.append(node.to_mermaid())
        
        # 接続を追加
        for connection in self.connections:
            lines.append(connection.to_mermaid())
        
        lines.append("```")
        
        self.mermaid_output = "\n".join(lines)
    
    def get_start_nodes(self) -> List[FlowchartNode]:
        """開始ノードを取得"""
        return [node for node in self.nodes if node.node_type == NodeType.START]
    
    def get_end_nodes(self) -> List[FlowchartNode]:
        """終了ノードを取得"""
        return [node for node in self.nodes if node.node_type == NodeType.END]
    
    def get_decision_nodes(self) -> List[FlowchartNode]:
        """判断ノードを取得"""
        return [node for node in self.nodes if node.node_type == NodeType.DECISION]
    
    def get_connected_nodes(self, node_id: str) -> List[str]:
        """指定ノードに接続されたノードIDを取得"""
        connected_nodes = []
        
        for connection in self.connections:
            if connection.from_node_id == node_id:
                connected_nodes.append(connection.to_node_id)
            elif connection.to_node_id == node_id:
                connected_nodes.append(connection.from_node_id)
        
        return list(set(connected_nodes))  # 重複除去
    
    def validate_structure(self) -> List[str]:
        """フローチャート構造を検証"""
        issues = []
        
        # 開始ノードの検証
        start_nodes = self.get_start_nodes()
        if len(start_nodes) == 0:
            issues.append("開始ノードがありません")
        elif len(start_nodes) > 1:
            issues.append("開始ノードが複数あります")
        
        # 終了ノードの検証
        end_nodes = self.get_end_nodes()
        if len(end_nodes) == 0:
            issues.append("終了ノードがありません")
        
        # 孤立ノードの検証
        for node in self.nodes:
            connected = self.get_connected_nodes(node.node_id)
            if not connected and node.node_type not in [NodeType.START, NodeType.END]:
                issues.append(f"孤立ノード: {node.node_id}")
        
        # 循環の検証（簡易版）
        visited = set()
        
        def has_cycle(node_id: str, path: set) -> bool:
            if node_id in path:
                return True
            if node_id in visited:
                return False
            
            visited.add(node_id)
            path.add(node_id)
            
            for connection in self.connections:
                if connection.from_node_id == node_id:
                    if has_cycle(connection.to_node_id, path):
                        return True
            
            path.remove(node_id)
            return False
        
        for start_node in start_nodes:
            if has_cycle(start_node.node_id, set()):
                issues.append("循環が検出されました")
                break
        
        return issues
    
    def get_node_count(self) -> int:
        """ノード数を取得"""
        return len(self.nodes)
    
    def get_connection_count(self) -> int:
        """接続数を取得"""
        return len(self.connections)
    
    def is_completed(self) -> bool:
        """変換が完了しているかどうか"""
        return self.status == ConversionStatus.COMPLETED
    
    def is_failed(self) -> bool:
        """変換が失敗しているかどうか"""
        return self.status == ConversionStatus.FAILED
    
    def get_conversion_duration(self) -> Optional[float]:
        """変換時間を取得（秒）"""
        if self.created_at and self.completed_at:
            return (self.completed_at - self.created_at).total_seconds()
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式への変換"""
        return {
            'conversion_id': self.conversion_id,
            'source_element_id': self.source_element_id,
            'flowchart_type': self.flowchart_type.value,
            'nodes': [node.to_dict() for node in self.nodes],
            'connections': [conn.to_dict() for conn in self.connections],
            'status': self.status.value,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'mermaid_output': self.mermaid_output,
            'conversion_notes': self.conversion_notes,
            'metadata': self.metadata.copy(),
            'node_count': self.get_node_count(),
            'connection_count': self.get_connection_count()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'FlowchartConversion':
        """辞書からの復元"""
        created_at = None
        if data.get('created_at'):
            created_at = datetime.fromisoformat(data['created_at'])
        
        completed_at = None
        if data.get('completed_at'):
            completed_at = datetime.fromisoformat(data['completed_at'])
        
        flowchart_type = FlowchartType(data['flowchart_type'])
        status = ConversionStatus(data['status'])
        
        nodes = [FlowchartNode.from_dict(node_data) for node_data in data.get('nodes', [])]
        connections = [FlowchartConnection.from_dict(conn_data) for conn_data in data.get('connections', [])]
        
        return cls(
            conversion_id=data['conversion_id'],
            source_element_id=data['source_element_id'],
            flowchart_type=flowchart_type,
            nodes=nodes,
            connections=connections,
            status=status,
            created_at=created_at,
            completed_at=completed_at,
            mermaid_output=data.get('mermaid_output', ''),
            conversion_notes=data.get('conversion_notes', ''),
            metadata=data.get('metadata', {})
        )
    
    @classmethod
    def create_from_element(cls, source_element_id: str, 
                          flowchart_type: FlowchartType = FlowchartType.BASIC_FLOWCHART) -> 'FlowchartConversion':
        """要素からフローチャート変換を作成"""
        conversion_id = str(uuid.uuid4())
        return cls(
            conversion_id=conversion_id,
            source_element_id=source_element_id,
            flowchart_type=flowchart_type
        )
    
    @classmethod
    def create_simple_process_flow(cls, source_element_id: str, 
                                 process_steps: List[str]) -> 'FlowchartConversion':
        """シンプルなプロセスフローを作成"""
        conversion = cls.create_from_element(source_element_id, FlowchartType.PROCESS_FLOW)
        
        # 開始ノード
        start_node = FlowchartNode("start", NodeType.START, "開始")
        conversion.add_node(start_node)
        
        previous_node_id = "start"
        
        # プロセスノードを追加
        for i, step in enumerate(process_steps):
            node_id = f"process_{i+1}"
            process_node = FlowchartNode(node_id, NodeType.PROCESS, step)
            conversion.add_node(process_node)
            
            # 接続を追加
            connection = FlowchartConnection("", previous_node_id, node_id)
            conversion.add_connection(connection)
            
            previous_node_id = node_id
        
        # 終了ノード
        end_node = FlowchartNode("end", NodeType.END, "終了")
        conversion.add_node(end_node)
        
        # 最後の接続
        final_connection = FlowchartConnection("", previous_node_id, "end")
        conversion.add_connection(final_connection)
        
        return conversion
    
    def __str__(self) -> str:
        """文字列表現"""
        return f"FlowchartConversion({self.conversion_id}, {self.status.value})"
    
    def __repr__(self) -> str:
        """開発者向け文字列表現"""
        return (f"FlowchartConversion(conversion_id='{self.conversion_id}', "
                f"type={self.flowchart_type.value}, "
                f"nodes={len(self.nodes)}, "
                f"connections={len(self.connections)}, "
                f"status={self.status.value})")