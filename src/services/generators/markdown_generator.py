"""
MarkdownGeneratorベースクラス - Markdown生成の基盤

文書変換プロセスの最終段階で、構造化されたコンテンツ要素を
高品質なMarkdownドキュメントに変換するためのベースクラスと
関連ユーティリティを提供します。

主な機能:
- テンプレートベースの生成エンジン
- カスタマイズ可能なフォーマッティング
- メタデータとFront Matterの統合
- 構造化された出力生成
- 品質チェックと検証
- 多様な出力スタイル対応

設計原則:
- 拡張可能な継承階層
- プラグイン形式のフォーマッター
- テンプレートシステムの柔軟性
- 品質重視の生成プロセス

Author: AI Assistant
Created: 2025年9月28日
"""

import logging
import re
from typing import Dict, List, Optional, Tuple, Any, Union, Callable
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
import json
from datetime import datetime
import textwrap

from ...models.content_element import ContentElement, ElementType
from ...models.markdown_output import MarkdownOutput, ConversionStats
from ...models.quality_score import QualityScore, QualityMetric


class MarkdownStyle(Enum):
    """Markdownスタイル"""
    STANDARD = "standard"           # 標準的なMarkdown
    GITHUB = "github"              # GitHub Flavored Markdown
    COMMONMARK = "commonmark"      # CommonMark仕様
    ACADEMIC = "academic"          # 学術文書向け
    TECHNICAL = "technical"        # 技術文書向け
    MINIMAL = "minimal"            # 最小限のスタイル
    RICH = "rich"                 # リッチなスタイル


class OutputFormat(Enum):
    """出力フォーマット"""
    MARKDOWN = "markdown"
    MARKDOWN_WITH_METADATA = "markdown_with_metadata"
    HTML_PREVIEW = "html_preview"
    STRUCTURED_JSON = "structured_json"


class SectionType(Enum):
    """セクションタイプ"""
    FRONT_MATTER = "front_matter"
    TITLE = "title"
    HEADING = "heading"
    PARAGRAPH = "paragraph"
    LIST = "list"
    TABLE = "table"
    CODE_BLOCK = "code_block"
    QUOTE = "quote"
    IMAGE = "image"
    CUSTOM = "custom"


@dataclass
class MarkdownGenerationOptions:
    """Markdown生成オプション"""
    style: MarkdownStyle = MarkdownStyle.STANDARD
    output_format: OutputFormat = OutputFormat.MARKDOWN
    include_front_matter: bool = True
    include_table_of_contents: bool = False
    auto_link_headings: bool = False
    preserve_formatting: bool = True
    optimize_images: bool = True
    validate_links: bool = False
    add_line_breaks: bool = True
    indent_size: int = 2
    max_line_length: int = 80
    heading_prefix: str = ""
    custom_css_classes: Dict[str, str] = field(default_factory=dict)
    template_variables: Dict[str, Any] = field(default_factory=dict)
    quality_checks: bool = True
    debug_mode: bool = False


@dataclass
class MarkdownSection:
    """Markdownセクション"""
    section_id: str
    section_type: SectionType
    title: Optional[str] = None
    content: str = ""
    level: int = 1
    metadata: Dict[str, Any] = field(default_factory=dict)
    children: List['MarkdownSection'] = field(default_factory=list)
    custom_attributes: Dict[str, str] = field(default_factory=dict)
    source_elements: List[ContentElement] = field(default_factory=list)


@dataclass
class MarkdownTemplate:
    """Markdownテンプレート"""
    template_id: str
    template_name: str
    template_content: str
    variables: Dict[str, Any] = field(default_factory=dict)
    style_overrides: Dict[str, Any] = field(default_factory=dict)
    conditional_blocks: Dict[str, str] = field(default_factory=dict)
    validation_rules: List[str] = field(default_factory=list)


@dataclass
class GenerationResult:
    """生成結果"""
    success: bool
    markdown_output: Optional[MarkdownOutput] = None
    sections_generated: int = 0
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    processing_time_ms: float = 0.0
    quality_score: Optional[QualityScore] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class MarkdownFormatter(ABC):
    """
    Markdownフォーマッターの抽象基底クラス
    
    特定の要素タイプや出力スタイル用の
    カスタムフォーマッターを実装するためのベースクラスです。
    """
    
    @abstractmethod
    def format_element(self, element: ContentElement, options: MarkdownGenerationOptions) -> str:
        """要素をフォーマット"""
        pass
    
    @abstractmethod
    def get_supported_types(self) -> List[ElementType]:
        """サポートされる要素タイプ"""
        pass
    
    def validate_output(self, output: str) -> List[str]:
        """出力の検証（デフォルト実装）"""
        return []


class StandardMarkdownFormatter(MarkdownFormatter):
    """標準Markdownフォーマッター"""
    
    def format_element(self, element: ContentElement, options: MarkdownGenerationOptions) -> str:
        """標準的な要素フォーマッティング"""
        if element.element_type == ElementType.TEXT:
            return self._format_text(element, options)
        elif element.element_type == ElementType.TABLE:
            return self._format_table(element, options)
        elif element.element_type == ElementType.IMAGE:
            return self._format_image(element, options)
        elif element.element_type == ElementType.TABLE:
            return self._format_table(element, options)
        elif element.element_type == ElementType.IMAGE:
            return self._format_image(element, options)
        else:
            return element.content_text
    
    def get_supported_types(self) -> List[ElementType]:
        """サポートされる要素タイプ"""
        return [
            ElementType.TEXT,
            ElementType.TABLE,
            ElementType.IMAGE,
            ElementType.CHART,
            ElementType.DIAGRAM,
            ElementType.FLOWCHART
        ]
    
    def _format_text(self, element: ContentElement, options: MarkdownGenerationOptions) -> str:
        """テキストのフォーマット"""
        text = element.content_text.strip()
        
        if not text:
            return ""
        
        # 行長制限の適用
        if options.max_line_length > 0:
            text = self._wrap_text(text, options.max_line_length)
        
        # 段落区切りの追加
        if options.add_line_breaks:
            text += "\n\n"
        
        return text
    
    def _format_heading(self, element: ContentElement, options: MarkdownGenerationOptions) -> str:
        """見出しのフォーマット"""
        text = element.content_text.strip()
        level = element.metadata.get('level', 1)
        
        # レベルの制限
        level = max(1, min(6, level))
        
        heading_marker = "#" * level
        heading_text = f"{options.heading_prefix}{text}"
        
        result = f"{heading_marker} {heading_text}\n\n"
        
        return result
    
    def _format_list(self, element: ContentElement, options: MarkdownGenerationOptions) -> str:
        """リストのフォーマット"""
        # リストデータをメタデータから取得
        list_items = element.metadata.get('list_items', [])
        if not list_items:
            # 単純なリスト項目
            return f"- {element.content_text}\n"
        
        result = []
        list_type = element.metadata.get('list_type', 'unordered')
        
        for i, item_text in enumerate(list_items):
            if list_type == 'ordered':
                marker = f"{i + 1}."
            else:
                marker = "-"
            
            result.append(f"{marker} {item_text.strip()}")
        
        return "\n".join(result) + "\n\n"
    
    def _format_table(self, element: ContentElement, options: MarkdownGenerationOptions) -> str:
        """テーブルのフォーマット"""
        table_data = element.metadata.get('table_data', [])
        
        if not table_data:
            return f"<!-- Table: {element.content_text} -->\n\n"
        
        if len(table_data) < 1:
            return ""
        
        # ヘッダー行
        headers = table_data[0]
        header_row = "| " + " | ".join(str(h) for h in headers) + " |"
        separator_row = "|" + "|".join("---" for _ in headers) + "|"
        
        result = [header_row, separator_row]
        
        # データ行
        for row in table_data[1:]:
            data_row = "| " + " | ".join(str(cell) for cell in row) + " |"
            result.append(data_row)
        
        return "\n".join(result) + "\n\n"
    
    def _format_image(self, element: ContentElement, options: MarkdownGenerationOptions) -> str:
        """画像のフォーマット"""
        src = element.metadata.get('src', element.content_text)
        alt_text = element.metadata.get('alt', 'Image')
        title = element.metadata.get('title', '')
        
        if title:
            return f"![{alt_text}]({src} \"{title}\")\n\n"
        else:
            return f"![{alt_text}]({src})\n\n"
    
    def _format_link(self, element: ContentElement, options: MarkdownGenerationOptions) -> str:
        """リンクのフォーマット"""
        href = element.metadata.get('href', '')
        text = element.content_text or href
        title = element.metadata.get('title', '')
        
        if title:
            return f"[{text}]({href} \"{title}\")"
        else:
            return f"[{text}]({href})"
    
    def _wrap_text(self, text: str, max_length: int) -> str:
        """テキストの行折り返し"""
        return textwrap.fill(text, width=max_length)


class TemplateEngine:
    """テンプレートエンジン"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.templates: Dict[str, MarkdownTemplate] = {}
        self.global_variables: Dict[str, Any] = {}
    
    def register_template(self, template: MarkdownTemplate) -> None:
        """テンプレートの登録"""
        self.templates[template.template_id] = template
        self.logger.debug(f"テンプレート '{template.template_id}' を登録しました")
    
    def render_template(self, template_id: str, variables: Optional[Dict[str, Any]] = None) -> str:
        """テンプレートのレンダリング"""
        if template_id not in self.templates:
            raise ValueError(f"テンプレート '{template_id}' が見つかりません")
        
        template = self.templates[template_id]
        render_variables = {**self.global_variables, **template.variables}
        
        if variables:
            render_variables.update(variables)
        
        try:
            content = template.template_content
            
            # 変数置換
            for key, value in render_variables.items():
                placeholder = f"{{{{{key}}}}}"
                content = content.replace(placeholder, str(value))
            
            # 条件ブロックの処理
            content = self._process_conditional_blocks(content, render_variables, template.conditional_blocks)
            
            return content
            
        except Exception as e:
            self.logger.error(f"テンプレートレンダリングに失敗: {e}")
            raise
    
    def _process_conditional_blocks(self, content: str, variables: Dict[str, Any], 
                                  conditionals: Dict[str, str]) -> str:
        """条件ブロックの処理"""
        for condition, block_content in conditionals.items():
            # 簡単な条件評価（変数の存在チェック）
            condition_met = self._evaluate_condition(condition, variables)
            
            block_pattern = f"{{%\\s*if\\s+{re.escape(condition)}\\s*%}}(.*?){{%\\s*endif\\s*%}}"
            
            if condition_met:
                content = re.sub(block_pattern, block_content, content, flags=re.DOTALL)
            else:
                content = re.sub(block_pattern, "", content, flags=re.DOTALL)
        
        return content
    
    def _evaluate_condition(self, condition: str, variables: Dict[str, Any]) -> bool:
        """条件の評価"""
        # 簡単な実装: 変数の存在と真偽値チェック
        if condition in variables:
            return bool(variables[condition])
        return False


class MarkdownGenerator:
    """
    Markdownジェネレーターベースクラス
    
    構造化されたコンテンツ要素を高品質なMarkdownドキュメントに
    変換するための包括的な生成システムです。
    """
    
    def __init__(self, options: Optional[MarkdownGenerationOptions] = None):
        """ジェネレーター初期化"""
        self.logger = logging.getLogger(__name__)
        self.options = options or MarkdownGenerationOptions()
        
        # コンポーネント初期化
        self.formatters: Dict[ElementType, MarkdownFormatter] = {}
        self.template_engine = TemplateEngine()
        self.sections: List[MarkdownSection] = []
        
        # デフォルトフォーマッターの登録
        self._register_default_formatters()
        
        # デフォルトテンプレートの登録
        self._register_default_templates()
        
        # 品質チェッカーの初期化
        self._quality_checks: List[Callable[[str], List[str]]] = []
        self._register_quality_checks()
    
    def _register_default_formatters(self) -> None:
        """デフォルトフォーマッターの登録"""
        standard_formatter = StandardMarkdownFormatter()
        
        for element_type in standard_formatter.get_supported_types():
            self.formatters[element_type] = standard_formatter
    
    def _register_default_templates(self) -> None:
        """デフォルトテンプレートの登録"""
        # 基本文書テンプレート
        basic_template = MarkdownTemplate(
            template_id="basic_document",
            template_name="Basic Document",
            template_content="""---
title: {{title}}
date: {{date}}
author: {{author}}
---

# {{title}}

{{content}}
""",
            variables={
                'title': 'Untitled Document',
                'date': datetime.now().strftime('%Y-%m-%d'),
                'author': 'Unknown'
            }
        )
        
        self.template_engine.register_template(basic_template)
        
        # 技術文書テンプレート
        technical_template = MarkdownTemplate(
            template_id="technical_document",
            template_name="Technical Document",
            template_content="""---
title: {{title}}
date: {{date}}
author: {{author}}
tags: [{{tags}}]
category: technical
---

# {{title}}

{% if summary %}
## Summary
{{summary}}
{% endif %}

## Table of Contents
- [Overview](#overview)
- [Details](#details)
- [Conclusion](#conclusion)

{{content}}
""",
            variables={
                'title': 'Technical Document',
                'date': datetime.now().strftime('%Y-%m-%d'),
                'author': 'Technical Writer',
                'tags': 'documentation, technical'
            }
        )
        
        self.template_engine.register_template(technical_template)
    
    def _register_quality_checks(self) -> None:
        """品質チェックの登録"""
        self._quality_checks.extend([
            self._check_heading_hierarchy,
            self._check_link_validity,
            self._check_image_alt_text,
            self._check_table_structure,
            self._check_markdown_syntax
        ])
    
    def register_formatter(self, element_type: ElementType, formatter: MarkdownFormatter) -> None:
        """カスタムフォーマッターの登録"""
        self.formatters[element_type] = formatter
        self.logger.debug(f"フォーマッター '{type(formatter).__name__}' を要素タイプ '{element_type}' に登録")
    
    def generate(self, content_elements: List[ContentElement], 
                template_id: Optional[str] = None,
                custom_variables: Optional[Dict[str, Any]] = None) -> GenerationResult:
        """
        Markdown生成のメイン処理
        
        Args:
            content_elements: 変換対象のコンテンツ要素リスト
            template_id: 使用するテンプレートID
            custom_variables: カスタム変数
            
        Returns:
            生成結果
        """
        start_time = self._get_current_time_ms()
        result = GenerationResult(success=False)
        
        try:
            self.logger.info(f"Markdown生成開始: {len(content_elements)}個の要素を処理")
            
            # セクション構築
            self._build_sections(content_elements)
            result.sections_generated = len(self.sections)
            
            # コンテンツ生成
            markdown_content = self._generate_content()
            
            # テンプレート適用
            if template_id:
                template_variables = custom_variables or {}
                template_variables['content'] = markdown_content
                markdown_content = self.template_engine.render_template(template_id, template_variables)
            
            # 品質チェック
            if self.options.quality_checks:
                quality_issues = self._perform_quality_checks(markdown_content)
                result.warnings.extend(quality_issues)
            
            # Markdownアウトプット作成
            result.markdown_output = self._create_markdown_output(
                markdown_content, content_elements, result.warnings
            )
            
            result.success = True
            self.logger.info("Markdown生成が正常に完了しました")
            
        except Exception as e:
            error_msg = f"Markdown生成中にエラーが発生: {str(e)}"
            self.logger.error(error_msg)
            result.errors.append(error_msg)
            result.success = False
        
        finally:
            result.processing_time_ms = self._get_current_time_ms() - start_time
            
        return result
    
    def _build_sections(self, content_elements: List[ContentElement]) -> None:
        """セクション構築"""
        self.sections.clear()
        current_section = None
        section_counter = 0
        
        for element in content_elements:
            if element.element_type == ElementType.TEXT and element.metadata.get('is_heading', False):
                # 新しいセクションの開始
                section_counter += 1
                current_section = MarkdownSection(
                    section_id=f"section_{section_counter}",
                    section_type=SectionType.HEADING,
                    title=element.content_text,
                    level=element.metadata.get('level', 1),
                    source_elements=[element]
                )
                self.sections.append(current_section)
            
            else:
                # 既存セクションにコンテンツ追加
                if current_section is None:
                    # デフォルトセクション作成
                    section_counter += 1
                    current_section = MarkdownSection(
                        section_id=f"section_{section_counter}",
                        section_type=SectionType.PARAGRAPH,
                        source_elements=[]
                    )
                    self.sections.append(current_section)
                
                current_section.source_elements.append(element)
    
    def _generate_content(self) -> str:
        """コンテンツ生成"""
        content_parts = []
        
        for section in self.sections:
            section_content = self._generate_section_content(section)
            if section_content.strip():
                content_parts.append(section_content)
        
        return "\n".join(content_parts)
    
    def _generate_section_content(self, section: MarkdownSection) -> str:
        """セクションコンテンツ生成"""
        content_parts = []
        
        # セクションタイトル
        if section.title and section.section_type == SectionType.HEADING:
            heading_marker = "#" * section.level
            content_parts.append(f"{heading_marker} {section.title}\n")
        
        # セクション要素の処理
        for element in section.source_elements:
            formatted_content = self._format_element(element)
            if formatted_content:
                content_parts.append(formatted_content)
        
        return "\n".join(content_parts)
    
    def _format_element(self, element: ContentElement) -> str:
        """要素のフォーマット"""
        formatter = self.formatters.get(element.element_type)
        
        if formatter:
            return formatter.format_element(element, self.options)
        else:
            # デフォルトフォーマット
            self.logger.warning(f"要素タイプ '{element.element_type}' のフォーマッターが見つかりません")
            return element.content_text
    
    def _perform_quality_checks(self, markdown_content: str) -> List[str]:
        """品質チェック実行"""
        all_issues = []
        
        for check_func in self._quality_checks:
            try:
                issues = check_func(markdown_content)
                all_issues.extend(issues)
            except Exception as e:
                self.logger.warning(f"品質チェックでエラー: {e}")
        
        return all_issues
    
    def _check_heading_hierarchy(self, content: str) -> List[str]:
        """見出し階層チェック"""
        issues = []
        lines = content.split('\n')
        
        previous_level = 0
        for line_num, line in enumerate(lines, 1):
            if line.startswith('#'):
                level = len(line) - len(line.lstrip('#'))
                
                if level > previous_level + 1:
                    issues.append(f"行 {line_num}: 見出しレベルがスキップされています (レベル {level})")
                
                previous_level = level
        
        return issues
    
    def _check_link_validity(self, content: str) -> List[str]:
        """リンクの妥当性チェック"""
        issues = []
        
        # Markdownリンクの検索
        link_pattern = r'\[([^\]]+)\]\(([^)]+)\)'
        matches = re.finditer(link_pattern, content)
        
        for match in matches:
            link_text = match.group(1)
            link_url = match.group(2)
            
            if not link_text.strip():
                issues.append("空のリンクテキストが見つかりました")
            
            if not link_url.strip():
                issues.append("空のリンクURLが見つかりました")
        
        return issues
    
    def _check_image_alt_text(self, content: str) -> List[str]:
        """画像alt textチェック"""
        issues = []
        
        # Markdown画像の検索
        image_pattern = r'!\[([^\]]*)\]\([^)]+\)'
        matches = re.finditer(image_pattern, content)
        
        for match in matches:
            alt_text = match.group(1)
            
            if not alt_text.strip():
                issues.append("alt textが空の画像が見つかりました")
        
        return issues
    
    def _check_table_structure(self, content: str) -> List[str]:
        """テーブル構造チェック"""
        issues = []
        lines = content.split('\n')
        
        in_table = False
        table_columns = 0
        
        for line_num, line in enumerate(lines, 1):
            if '|' in line and line.strip().startswith('|'):
                columns = len([col for col in line.split('|') if col.strip()])
                
                if not in_table:
                    # テーブル開始
                    in_table = True
                    table_columns = columns
                else:
                    # カラム数チェック
                    if columns != table_columns:
                        issues.append(f"行 {line_num}: テーブルのカラム数が不一致です")
            else:
                in_table = False
        
        return issues
    
    def _check_markdown_syntax(self, content: str) -> List[str]:
        """Markdown構文チェック"""
        issues = []
        
        # コードブロックの閉じ忘れチェック
        code_block_count = content.count('```')
        if code_block_count % 2 != 0:
            issues.append("コードブロックが正しく閉じられていません")
        
        # リストの構文チェック
        lines = content.split('\n')
        for line_num, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith('-') or stripped.startswith('*') or stripped.startswith('+'):
                if not re.match(r'^[-*+]\s+', stripped):
                    issues.append(f"行 {line_num}: リストの構文が正しくありません")
        
        return issues
    
    def _create_markdown_output(self, content: str, source_elements: List[ContentElement],
                              warnings: List[str]) -> MarkdownOutput:
        """MarkdownOutput作成"""
        # メタデータ作成
        metadata = {
            'title': self._extract_title(content),
            'author': self.template_engine.global_variables.get('author', 'Unknown'),
            'date_created': datetime.now().isoformat(),
            'source_format': "mixed",
            'conversion_method': "markdown_generator"
        }
        
        # 変換統計作成
        stats = ConversionStats(
            total_elements=len(source_elements),
            converted_elements=len([e for e in source_elements if e.content_text]),
            processing_time=0.0  # 外部で設定される
        )
        
        return MarkdownOutput(
            output_path="generated_output.md",
            content=content,
            metadata=metadata,
            conversion_stats=stats
        )
    
    def _extract_title(self, content: str) -> str:
        """タイトル抽出"""
        lines = content.split('\n')
        
        for line in lines:
            # Front Matterのタイトル
            if line.startswith('title:'):
                return line.split(':', 1)[1].strip().strip('"\'')
            
            # 最初のH1見出し
            if line.startswith('# '):
                return line[2:].strip()
        
        return "Untitled Document"
    
    def _get_current_time_ms(self) -> float:
        """現在時刻をミリ秒で取得"""
        import time
        return time.time() * 1000
    
    def clear_sections(self) -> None:
        """セクションクリア"""
        self.sections.clear()
    
    def add_quality_check(self, check_func: Callable[[str], List[str]]) -> None:
        """品質チェック追加"""
        self._quality_checks.append(check_func)
    
    def get_supported_styles(self) -> List[MarkdownStyle]:
        """サポートされるスタイル一覧"""
        return list(MarkdownStyle)
    
    def get_available_templates(self) -> List[str]:
        """利用可能なテンプレート一覧"""
        return list(self.template_engine.templates.keys())