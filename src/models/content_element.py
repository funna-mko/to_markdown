"""
コンテンツ要素モデル
文書内の個別コンテンツ要素（段落、画像、表、図表、リスト等）を管理するモデル
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Any, Optional
import uuid


class ElementType(Enum):
    """コンテンツ要素のタイプ"""
    TEXT = "TEXT"                  # テキスト段落
    TABLE = "TABLE"               # 表
    IMAGE = "IMAGE"               # 画像
    CHART = "CHART"               # グラフ
    FORM = "FORM"                 # フォーム
    DIAGRAM = "DIAGRAM"           # 図表
    FLOWCHART = "FLOWCHART"       # フローチャート


class ContentElementError(Exception):
    """コンテンツ要素関連のエラー"""
    pass


@dataclass
class PositionInfo:
    """要素の位置情報"""
    page_number: Optional[int] = None      # ページ番号
    section: Optional[str] = None          # セクション名
    x_coordinate: Optional[float] = None   # X座標
    y_coordinate: Optional[float] = None   # Y座標
    width: Optional[float] = None          # 幅
    height: Optional[float] = None         # 高さ
    z_index: Optional[int] = None          # 重なり順序


@dataclass
class ContentElement:
    """
    文書内の個別コンテンツ要素を表すモデル
    
    各要素は固有のIDを持ち、タイプ別のメタデータと位置情報を含む
    他の要素との関係性も管理する
    """
    element_id: str                              # 要素識別子
    element_type: ElementType                    # 要素タイプ
    content_text: str = ""                       # テキスト内容
    metadata: Dict[str, Any] = field(default_factory=dict)  # メタデータ
    position_info: Optional[PositionInfo] = None # 位置情報
    relationships: List[str] = field(default_factory=list)  # 関連要素ID
    
    def __post_init__(self):
        """初期化後の検証処理"""
        self._validate_element()
    
    def _validate_element(self) -> None:
        """要素の検証"""
        if not self.element_id:
            raise ContentElementError("要素IDは必須です")
        
        if not isinstance(self.element_type, ElementType):
            raise ContentElementError(f"無効な要素タイプ: {self.element_type}")
        
        # タイプ別のメタデータ検証
        self._validate_type_specific_metadata()
    
    def _validate_type_specific_metadata(self) -> None:
        """タイプ別メタデータの検証"""
        if self.element_type == ElementType.TEXT:
            self._validate_text_metadata()
        elif self.element_type == ElementType.TABLE:
            self._validate_table_metadata()
        elif self.element_type == ElementType.IMAGE:
            self._validate_image_metadata()
        elif self.element_type == ElementType.CHART:
            self._validate_chart_metadata()
        elif self.element_type == ElementType.FORM:
            self._validate_form_metadata()
        elif self.element_type == ElementType.DIAGRAM:
            self._validate_diagram_metadata()
        elif self.element_type == ElementType.FLOWCHART:
            self._validate_flowchart_metadata()
    
    def _validate_text_metadata(self) -> None:
        """TEXTタイプのメタデータ検証"""
        # フォントスタイル、書式設定、階層レベル
        required_fields = ['font_style', 'formatting', 'hierarchy_level']
        for field_name in required_fields:
            if field_name not in self.metadata:
                # デフォルト値を設定
                if field_name == 'font_style':
                    self.metadata[field_name] = 'normal'
                elif field_name == 'formatting':
                    self.metadata[field_name] = {}
                elif field_name == 'hierarchy_level':
                    self.metadata[field_name] = 0
    
    def _validate_table_metadata(self) -> None:
        """TABLEタイプのメタデータ検証"""
        # 行数、列数、ヘッダー、セルタイプ
        required_fields = ['rows', 'columns', 'headers', 'cell_types']
        for field_name in required_fields:
            if field_name not in self.metadata:
                if field_name in ['rows', 'columns']:
                    self.metadata[field_name] = 0
                elif field_name in ['headers', 'cell_types']:
                    self.metadata[field_name] = []
    
    def _validate_image_metadata(self) -> None:
        """IMAGEタイプのメタデータ検証"""
        # 代替テキスト、キャプション、サイズ、形式
        required_fields = ['alt_text', 'caption', 'dimensions', 'format']
        for field_name in required_fields:
            if field_name not in self.metadata:
                if field_name == 'alt_text':
                    self.metadata[field_name] = ''
                elif field_name == 'caption':
                    self.metadata[field_name] = ''
                elif field_name == 'dimensions':
                    self.metadata[field_name] = {'width': 0, 'height': 0}
                elif field_name == 'format':
                    self.metadata[field_name] = 'unknown'
    
    def _validate_chart_metadata(self) -> None:
        """CHARTタイプのメタデータ検証"""
        # グラフ種類、データ範囲、軸情報、系列
        required_fields = ['chart_type', 'data_range', 'axes_info', 'series']
        for field_name in required_fields:
            if field_name not in self.metadata:
                if field_name == 'chart_type':
                    self.metadata[field_name] = 'unknown'
                elif field_name == 'data_range':
                    self.metadata[field_name] = ''
                elif field_name == 'axes_info':
                    self.metadata[field_name] = {}
                elif field_name == 'series':
                    self.metadata[field_name] = []
    
    def _validate_form_metadata(self) -> None:
        """FORMタイプのメタデータ検証"""
        # フィールドタイプ、検証ルール、オプション
        required_fields = ['field_type', 'validation_rules', 'options']
        for field_name in required_fields:
            if field_name not in self.metadata:
                if field_name == 'field_type':
                    self.metadata[field_name] = 'text'
                elif field_name in ['validation_rules', 'options']:
                    self.metadata[field_name] = []
    
    def _validate_diagram_metadata(self) -> None:
        """DIAGRAMタイプのメタデータ検証"""
        # 形状タイプ、接続、レイアウトタイプ
        required_fields = ['shape_types', 'connections', 'layout_type']
        for field_name in required_fields:
            if field_name not in self.metadata:
                if field_name in ['shape_types', 'connections']:
                    self.metadata[field_name] = []
                elif field_name == 'layout_type':
                    self.metadata[field_name] = 'free'
    
    def _validate_flowchart_metadata(self) -> None:
        """FLOWCHARTタイプのメタデータ検証"""
        # 開始終了点、決定ノード、処理フロー
        required_fields = ['start_end_points', 'decision_nodes', 'process_flow']
        for field_name in required_fields:
            if field_name not in self.metadata:
                self.metadata[field_name] = []
    
    def add_relationship(self, element_id: str) -> None:
        """関連要素を追加"""
        if element_id not in self.relationships:
            self.relationships.append(element_id)
    
    def remove_relationship(self, element_id: str) -> None:
        """関連要素を削除"""
        if element_id in self.relationships:
            self.relationships.remove(element_id)
    
    def has_relationship(self, element_id: str) -> bool:
        """関連要素の存在確認"""
        return element_id in self.relationships
    
    def update_metadata(self, **kwargs) -> None:
        """メタデータの更新"""
        self.metadata.update(kwargs)
        # 更新後に再検証
        self._validate_type_specific_metadata()
    
    def get_metadata_field(self, field_name: str, default: Any = None) -> Any:
        """メタデータフィールドの取得"""
        return self.metadata.get(field_name, default)
    
    def set_position(self, page_number: Optional[int] = None, 
                    section: Optional[str] = None,
                    x: Optional[float] = None, 
                    y: Optional[float] = None,
                    width: Optional[float] = None, 
                    height: Optional[float] = None,
                    z_index: Optional[int] = None) -> None:
        """位置情報の設定"""
        if self.position_info is None:
            self.position_info = PositionInfo()
        
        if page_number is not None:
            self.position_info.page_number = page_number
        if section is not None:
            self.position_info.section = section
        if x is not None:
            self.position_info.x_coordinate = x
        if y is not None:
            self.position_info.y_coordinate = y
        if width is not None:
            self.position_info.width = width
        if height is not None:
            self.position_info.height = height
        if z_index is not None:
            self.position_info.z_index = z_index
    
    def is_text_element(self) -> bool:
        """テキスト要素かどうか"""
        return self.element_type == ElementType.TEXT
    
    def is_visual_element(self) -> bool:
        """視覚要素（画像、図表等）かどうか"""
        return self.element_type in [
            ElementType.IMAGE, 
            ElementType.CHART, 
            ElementType.DIAGRAM, 
            ElementType.FLOWCHART
        ]
    
    def is_structured_element(self) -> bool:
        """構造化要素（表、フォーム）かどうか"""
        return self.element_type in [ElementType.TABLE, ElementType.FORM]
    
    def get_hierarchy_level(self) -> int:
        """階層レベルの取得（TEXTタイプのみ）"""
        if self.element_type == ElementType.TEXT:
            return self.get_metadata_field('hierarchy_level', 0)
        return 0
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式への変換"""
        result = {
            'element_id': self.element_id,
            'element_type': self.element_type.value,
            'content_text': self.content_text,
            'metadata': self.metadata,
            'relationships': self.relationships.copy()
        }
        
        if self.position_info:
            result['position_info'] = {
                'page_number': self.position_info.page_number,
                'section': self.position_info.section,
                'x_coordinate': self.position_info.x_coordinate,
                'y_coordinate': self.position_info.y_coordinate,
                'width': self.position_info.width,
                'height': self.position_info.height,
                'z_index': self.position_info.z_index
            }
        
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ContentElement':
        """辞書からの復元"""
        element_type = ElementType(data['element_type'])
        
        # 位置情報の復元
        position_info = None
        if 'position_info' in data and data['position_info']:
            pos_data = data['position_info']
            position_info = PositionInfo(
                page_number=pos_data.get('page_number'),
                section=pos_data.get('section'),
                x_coordinate=pos_data.get('x_coordinate'),
                y_coordinate=pos_data.get('y_coordinate'),
                width=pos_data.get('width'),
                height=pos_data.get('height'),
                z_index=pos_data.get('z_index')
            )
        
        return cls(
            element_id=data['element_id'],
            element_type=element_type,
            content_text=data.get('content_text', ''),
            metadata=data.get('metadata', {}),
            position_info=position_info,
            relationships=data.get('relationships', [])
        )
    
    @classmethod
    def create_text_element(cls, content: str, hierarchy_level: int = 0, 
                           font_style: str = 'normal') -> 'ContentElement':
        """テキスト要素の生成"""
        element_id = str(uuid.uuid4())
        metadata = {
            'font_style': font_style,
            'formatting': {},
            'hierarchy_level': hierarchy_level
        }
        
        return cls(
            element_id=element_id,
            element_type=ElementType.TEXT,
            content_text=content,
            metadata=metadata
        )
    
    @classmethod
    def create_table_element(cls, rows: int, columns: int, 
                            headers: Optional[List[str]] = None) -> 'ContentElement':
        """表要素の生成"""
        element_id = str(uuid.uuid4())
        metadata = {
            'rows': rows,
            'columns': columns,
            'headers': headers or [],
            'cell_types': []
        }
        
        return cls(
            element_id=element_id,
            element_type=ElementType.TABLE,
            metadata=metadata
        )
    
    @classmethod
    def create_image_element(cls, alt_text: str = '', caption: str = '', 
                            width: int = 0, height: int = 0, 
                            format_type: str = 'unknown') -> 'ContentElement':
        """画像要素の生成"""
        element_id = str(uuid.uuid4())
        metadata = {
            'alt_text': alt_text,
            'caption': caption,
            'dimensions': {'width': width, 'height': height},
            'format': format_type
        }
        
        return cls(
            element_id=element_id,
            element_type=ElementType.IMAGE,
            metadata=metadata
        )
    
    def __str__(self) -> str:
        """文字列表現"""
        return f"ContentElement({self.element_id}, {self.element_type.value})"
    
    def __repr__(self) -> str:
        """開発者向け文字列表現"""
        return (f"ContentElement(element_id='{self.element_id}', "
                f"element_type={self.element_type}, "
                f"content_length={len(self.content_text)}, "
                f"relationships={len(self.relationships)})")