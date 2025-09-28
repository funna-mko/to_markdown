"""
変換ルールモデル
コンテンツタイプ別の変換ロジックを管理するモデル
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Any, Dict, List, Optional
import uuid
from .content_element import ElementType


class ConversionRuleError(Exception):
    """変換ルール関連のエラー"""
    pass


class TargetFormat(Enum):
    """出力対象形式"""
    MARKDOWN_TEXT = "markdown_text"           # 標準Markdownテキスト
    MARKDOWN_TABLE = "markdown_table"         # Markdownテーブル
    MARKDOWN_IMAGE = "markdown_image"         # Markdown画像参照
    MARKDOWN_LIST = "markdown_list"           # Markdownリスト
    MARKDOWN_CODE = "markdown_code"           # Markdownコードブロック
    MARKDOWN_QUOTE = "markdown_quote"         # Markdown引用
    MARKDOWN_HEADING = "markdown_heading"     # Markdownヘッダー
    MERMAID_DIAGRAM = "mermaid_diagram"       # Mermaid図表
    DESCRIPTIVE_TEXT = "descriptive_text"     # 説明文テキスト
    SKIP = "skip"                            # スキップ（変換なし）


@dataclass
class ConversionRule:
    """
    コンテンツタイプ別の変換ロジックを管理するモデル
    
    各ルールは特定のコンテンツタイプから特定の出力形式への
    変換方法を定義する
    """
    rule_id: str                                    # ルール識別子
    source_type: ElementType                        # ソースコンテンツタイプ
    target_format: TargetFormat                     # 出力Markdown形式
    conversion_logic: Optional[Callable[[Any], str]] = None  # 変換関数
    priority: int = 100                             # 優先度（低い値ほど高優先）
    enabled: bool = True                           # 有効フラグ
    description: str = ""                          # ルールの説明
    parameters: Dict[str, Any] = field(default_factory=dict)  # パラメータ
    
    def __post_init__(self):
        """初期化後の検証処理"""
        self._validate_rule()
        self._set_default_conversion_logic()
    
    def _validate_rule(self) -> None:
        """ルールの検証"""
        if not self.rule_id:
            raise ConversionRuleError("ルールIDは必須です")
        
        if not isinstance(self.source_type, ElementType):
            raise ConversionRuleError(f"無効なソースタイプ: {self.source_type}")
        
        if not isinstance(self.target_format, TargetFormat):
            raise ConversionRuleError(f"無効な出力形式: {self.target_format}")
        
        if self.priority < 0:
            raise ConversionRuleError("優先度は0以上の値である必要があります")
    
    def _set_default_conversion_logic(self) -> None:
        """デフォルト変換ロジックの設定"""
        if self.conversion_logic is None:
            self.conversion_logic = self._get_default_conversion_logic()
    
    def _get_default_conversion_logic(self) -> Callable[[Any], str]:
        """デフォルト変換ロジックを取得"""
        if self.source_type == ElementType.TEXT:
            return self._convert_text_element
        elif self.source_type == ElementType.TABLE:
            return self._convert_table_element
        elif self.source_type == ElementType.IMAGE:
            return self._convert_image_element
        elif self.source_type == ElementType.CHART:
            return self._convert_chart_element
        elif self.source_type == ElementType.FORM:
            return self._convert_form_element
        elif self.source_type == ElementType.DIAGRAM:
            return self._convert_diagram_element
        elif self.source_type == ElementType.FLOWCHART:
            return self._convert_flowchart_element
        else:
            return lambda element: f"<!-- 未対応の要素タイプ: {self.source_type.value} -->"
    
    def _convert_text_element(self, element: Any) -> str:
        """テキスト要素の変換"""
        if not hasattr(element, 'content_text'):
            return ""
        
        content = element.content_text.strip()
        if not content:
            return ""
        
        # 階層レベルに基づいてヘッダーに変換
        if hasattr(element, 'get_hierarchy_level'):
            hierarchy_level = element.get_hierarchy_level()
            if hierarchy_level > 0 and self.target_format == TargetFormat.MARKDOWN_HEADING:
                header_level = min(hierarchy_level, 6)  # Markdownは最大6レベル
                return f"{'#' * header_level} {content}\n\n"
        
        return f"{content}\n\n"
    
    def _convert_table_element(self, element: Any) -> str:
        """表要素の変換"""
        if self.target_format == TargetFormat.SKIP:
            return ""
        
        if self.target_format == TargetFormat.DESCRIPTIVE_TEXT:
            rows = getattr(element, 'metadata', {}).get('rows', 0)
            columns = getattr(element, 'metadata', {}).get('columns', 0)
            return f"表: {rows}行 x {columns}列の表があります。\n\n"
        
        # 標準的なMarkdownテーブル形式
        if self.target_format == TargetFormat.MARKDOWN_TABLE:
            headers = getattr(element, 'metadata', {}).get('headers', [])
            if headers:
                header_row = "| " + " | ".join(headers) + " |"
                separator_row = "|" + "|".join([" --- " for _ in headers]) + "|"
                return f"{header_row}\n{separator_row}\n| データ | データ |\n\n"
            else:
                return "| 列1 | 列2 |\n|-----|-----|\n| データ | データ |\n\n"
        
        return "<!-- 表データ -->\n\n"
    
    def _convert_image_element(self, element: Any) -> str:
        """画像要素の変換"""
        if self.target_format == TargetFormat.SKIP:
            return ""
        
        alt_text = getattr(element, 'metadata', {}).get('alt_text', 'image')
        caption = getattr(element, 'metadata', {}).get('caption', '')
        
        if self.target_format == TargetFormat.DESCRIPTIVE_TEXT:
            if caption:
                return f"画像: {caption}\n\n"
            else:
                return f"画像: {alt_text}\n\n"
        
        # 標準的なMarkdown画像形式
        if self.target_format == TargetFormat.MARKDOWN_IMAGE:
            image_path = f"images/{getattr(element, 'element_id', 'unknown')}.png"
            result = f"![{alt_text}]({image_path})"
            if caption:
                result += f"\n\n*{caption}*"
            return result + "\n\n"
        
        return f"<!-- 画像: {alt_text} -->\n\n"
    
    def _convert_chart_element(self, element: Any) -> str:
        """グラフ要素の変換"""
        if self.target_format == TargetFormat.SKIP:
            return ""
        
        chart_type = getattr(element, 'metadata', {}).get('chart_type', 'unknown')
        
        if self.target_format == TargetFormat.DESCRIPTIVE_TEXT:
            return f"グラフ: {chart_type}グラフが表示されています。\n\n"
        
        if self.target_format == TargetFormat.MERMAID_DIAGRAM:
            # 簡単なMermaid図表として変換
            return f"```mermaid\ngraph TD\n    A[{chart_type}グラフ]\n```\n\n"
        
        return f"<!-- {chart_type}グラフ -->\n\n"
    
    def _convert_form_element(self, element: Any) -> str:
        """フォーム要素の変換"""
        if self.target_format == TargetFormat.SKIP:
            return ""
        
        field_type = getattr(element, 'metadata', {}).get('field_type', 'text')
        
        if self.target_format == TargetFormat.DESCRIPTIVE_TEXT:
            return f"フォーム: {field_type}フィールドがあります。\n\n"
        
        if self.target_format == TargetFormat.MARKDOWN_LIST:
            return f"- フォームフィールド: {field_type}\n\n"
        
        return f"<!-- フォーム: {field_type} -->\n\n"
    
    def _convert_diagram_element(self, element: Any) -> str:
        """図表要素の変換"""
        if self.target_format == TargetFormat.SKIP:
            return ""
        
        layout_type = getattr(element, 'metadata', {}).get('layout_type', 'free')
        
        if self.target_format == TargetFormat.DESCRIPTIVE_TEXT:
            return f"図表: {layout_type}レイアウトの図表があります。\n\n"
        
        if self.target_format == TargetFormat.MERMAID_DIAGRAM:
            return f"```mermaid\ngraph {layout_type.upper()}\n    A[図表要素]\n```\n\n"
        
        return "<!-- 図表 -->\n\n"
    
    def _convert_flowchart_element(self, element: Any) -> str:
        """フローチャート要素の変換"""
        if self.target_format == TargetFormat.SKIP:
            return ""
        
        if self.target_format == TargetFormat.DESCRIPTIVE_TEXT:
            return "フローチャート: 処理の流れを示すフローチャートがあります。\n\n"
        
        if self.target_format == TargetFormat.MERMAID_DIAGRAM:
            return """```mermaid
flowchart TD
    Start([開始])
    Process[処理]
    End([終了])
    Start --> Process
    Process --> End
```

"""
        
        return "<!-- フローチャート -->\n\n"
    
    def apply(self, element: Any) -> str:
        """変換ルールを適用"""
        if not self.enabled:
            return ""
        
        if not self.conversion_logic:
            return ""
        
        try:
            return self.conversion_logic(element)
        except Exception as e:
            # エラーが発生した場合はコメントとして出力
            return f"<!-- 変換エラー: {str(e)} -->\n\n"
    
    def is_applicable(self, element: Any) -> bool:
        """要素に適用可能かどうかチェック"""
        if not self.enabled:
            return False
        
        if not hasattr(element, 'element_type'):
            return False
        
        return element.element_type == self.source_type
    
    def update_parameters(self, **kwargs) -> None:
        """パラメータの更新"""
        self.parameters.update(kwargs)
    
    def get_parameter(self, key: str, default: Any = None) -> Any:
        """パラメータの取得"""
        return self.parameters.get(key, default)
    
    def set_conversion_logic(self, logic: Callable[[Any], str]) -> None:
        """変換ロジックの設定"""
        if not callable(logic):
            raise ConversionRuleError("変換ロジックは呼び出し可能オブジェクトである必要があります")
        self.conversion_logic = logic
    
    def enable(self) -> None:
        """ルールを有効にする"""
        self.enabled = True
    
    def disable(self) -> None:
        """ルールを無効にする"""
        self.enabled = False
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式への変換"""
        return {
            'rule_id': self.rule_id,
            'source_type': self.source_type.value,
            'target_format': self.target_format.value,
            'priority': self.priority,
            'enabled': self.enabled,
            'description': self.description,
            'parameters': self.parameters.copy()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ConversionRule':
        """辞書からの復元"""
        source_type = ElementType(data['source_type'])
        target_format = TargetFormat(data['target_format'])
        
        return cls(
            rule_id=data['rule_id'],
            source_type=source_type,
            target_format=target_format,
            priority=data.get('priority', 100),
            enabled=data.get('enabled', True),
            description=data.get('description', ''),
            parameters=data.get('parameters', {})
        )
    
    @classmethod
    def create_default_text_rule(cls, priority: int = 100) -> 'ConversionRule':
        """デフォルトのテキスト変換ルール作成"""
        return cls(
            rule_id=str(uuid.uuid4()),
            source_type=ElementType.TEXT,
            target_format=TargetFormat.MARKDOWN_TEXT,
            priority=priority,
            description="テキスト要素を標準Markdownテキストに変換"
        )
    
    @classmethod
    def create_default_heading_rule(cls, priority: int = 50) -> 'ConversionRule':
        """デフォルトのヘッダー変換ルール作成"""
        return cls(
            rule_id=str(uuid.uuid4()),
            source_type=ElementType.TEXT,
            target_format=TargetFormat.MARKDOWN_HEADING,
            priority=priority,
            description="階層レベルのあるテキスト要素をMarkdownヘッダーに変換"
        )
    
    @classmethod
    def create_default_table_rule(cls, priority: int = 100) -> 'ConversionRule':
        """デフォルトの表変換ルール作成"""
        return cls(
            rule_id=str(uuid.uuid4()),
            source_type=ElementType.TABLE,
            target_format=TargetFormat.MARKDOWN_TABLE,
            priority=priority,
            description="表要素をMarkdownテーブルに変換"
        )
    
    @classmethod
    def create_default_image_rule(cls, priority: int = 100) -> 'ConversionRule':
        """デフォルトの画像変換ルール作成"""
        return cls(
            rule_id=str(uuid.uuid4()),
            source_type=ElementType.IMAGE,
            target_format=TargetFormat.MARKDOWN_IMAGE,
            priority=priority,
            description="画像要素をMarkdown画像参照に変換"
        )
    
    @classmethod
    def create_flowchart_to_mermaid_rule(cls, priority: int = 80) -> 'ConversionRule':
        """フローチャート→Mermaid変換ルール作成"""
        return cls(
            rule_id=str(uuid.uuid4()),
            source_type=ElementType.FLOWCHART,
            target_format=TargetFormat.MERMAID_DIAGRAM,
            priority=priority,
            description="フローチャートをMermaid図表に変換"
        )
    
    def __str__(self) -> str:
        """文字列表現"""
        return f"ConversionRule({self.rule_id}: {self.source_type.value} -> {self.target_format.value})"
    
    def __repr__(self) -> str:
        """開発者向け文字列表現"""
        return (f"ConversionRule(rule_id='{self.rule_id}', "
                f"source_type={self.source_type}, "
                f"target_format={self.target_format}, "
                f"priority={self.priority}, "
                f"enabled={self.enabled})")


class ConversionRuleManager:
    """変換ルールを管理するクラス"""
    
    def __init__(self):
        self.rules: List[ConversionRule] = []
    
    def add_rule(self, rule: ConversionRule) -> None:
        """ルールを追加"""
        self.rules.append(rule)
        self._sort_rules()
    
    def remove_rule(self, rule_id: str) -> bool:
        """ルールを削除"""
        for i, rule in enumerate(self.rules):
            if rule.rule_id == rule_id:
                del self.rules[i]
                return True
        return False
    
    def get_rule(self, rule_id: str) -> Optional[ConversionRule]:
        """ルールを取得"""
        for rule in self.rules:
            if rule.rule_id == rule_id:
                return rule
        return None
    
    def get_applicable_rules(self, element: Any) -> List[ConversionRule]:
        """要素に適用可能なルール一覧を取得"""
        applicable_rules = []
        for rule in self.rules:
            if rule.is_applicable(element):
                applicable_rules.append(rule)
        return applicable_rules
    
    def get_best_rule(self, element: Any) -> Optional[ConversionRule]:
        """要素に最適なルールを取得（最高優先度）"""
        applicable_rules = self.get_applicable_rules(element)
        if not applicable_rules:
            return None
        
        # 優先度順でソート済みなので最初のルールを返す
        return applicable_rules[0]
    
    def _sort_rules(self) -> None:
        """ルールを優先度順でソート"""
        self.rules.sort(key=lambda rule: rule.priority)
    
    def load_default_rules(self) -> None:
        """デフォルトルールセットを読み込み"""
        default_rules = [
            ConversionRule.create_default_heading_rule(priority=50),  # ヘッダーは高優先度
            ConversionRule.create_default_text_rule(priority=100),
            ConversionRule.create_default_table_rule(priority=100),
            ConversionRule.create_default_image_rule(priority=100),
            ConversionRule.create_flowchart_to_mermaid_rule(priority=80),
        ]
        
        for rule in default_rules:
            self.add_rule(rule)
    
    def clear_rules(self) -> None:
        """すべてのルールをクリア"""
        self.rules.clear()
    
    def get_enabled_rules(self) -> List[ConversionRule]:
        """有効なルール一覧を取得"""
        return [rule for rule in self.rules if rule.enabled]
    
    def count_rules(self) -> int:
        """ルール数を取得"""
        return len(self.rules)
    
    def __len__(self) -> int:
        return len(self.rules)
    
    def __iter__(self):
        return iter(self.rules)