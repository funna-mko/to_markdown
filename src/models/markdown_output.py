"""
Markdown出力モデル
変換後のMarkdown文書を管理するモデル
"""
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
import uuid


class MarkdownOutputError(Exception):
    """Markdown出力関連のエラー"""
    pass


@dataclass
class ConversionStats:
    """変換統計情報"""
    total_elements: int = 0           # 要素総数
    converted_elements: int = 0       # 変換済み要素数
    skipped_elements: int = 0         # スキップ要素数
    processing_time: float = 0.0      # 処理時間（秒）
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式への変換"""
        return {
            'total_elements': self.total_elements,
            'converted_elements': self.converted_elements,
            'skipped_elements': self.skipped_elements,
            'processing_time': self.processing_time
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ConversionStats':
        """辞書からの復元"""
        return cls(
            total_elements=data.get('total_elements', 0),
            converted_elements=data.get('converted_elements', 0),
            skipped_elements=data.get('skipped_elements', 0),
            processing_time=data.get('processing_time', 0.0)
        )
    
    def get_conversion_rate(self) -> float:
        """変換率を取得"""
        if self.total_elements == 0:
            return 0.0
        return (self.converted_elements / self.total_elements) * 100
    
    def get_skip_rate(self) -> float:
        """スキップ率を取得"""
        if self.total_elements == 0:
            return 0.0
        return (self.skipped_elements / self.total_elements) * 100
    
    def add_converted(self, count: int = 1) -> None:
        """変換済み要素数を追加"""
        self.converted_elements += count
    
    def add_skipped(self, count: int = 1) -> None:
        """スキップ要素数を追加"""
        self.skipped_elements += count
    
    def set_total(self, count: int) -> None:
        """総要素数を設定"""
        self.total_elements = count
    
    def set_processing_time(self, time_seconds: float) -> None:
        """処理時間を設定"""
        self.processing_time = time_seconds


@dataclass
class MarkdownOutput:
    """
    変換後のMarkdown文書を管理するモデル
    
    変換結果のMarkdown内容、メタデータ、統計情報を含む
    """
    output_path: str                                    # 出力ファイルパス
    content: str = ""                                   # Markdown内容
    metadata: Dict[str, Any] = field(default_factory=dict)  # 文書メタデータ
    source_reference: str = ""                          # 元文書パス
    conversion_timestamp: Optional[datetime] = None     # 変換日時
    conversion_stats: ConversionStats = field(default_factory=ConversionStats)  # 変換統計
    
    def __post_init__(self):
        """初期化後の処理"""
        self._validate_output()
        if self.conversion_timestamp is None:
            self.conversion_timestamp = datetime.now()
    
    def _validate_output(self) -> None:
        """出力情報の検証"""
        if not self.output_path:
            raise MarkdownOutputError("出力パスは必須です")
        
        # パスの正規化
        self.output_path = str(Path(self.output_path).resolve())
        
        # 拡張子チェック
        path_obj = Path(self.output_path)
        if path_obj.suffix.lower() != '.md':
            self.output_path = str(path_obj.with_suffix('.md'))
    
    def append_content(self, content: str) -> None:
        """コンテンツの追加"""
        if content:
            self.content += content
    
    def prepend_content(self, content: str) -> None:
        """コンテンツの前方追加"""
        if content:
            self.content = content + self.content
    
    def clear_content(self) -> None:
        """コンテンツのクリア"""
        self.content = ""
    
    def get_content_length(self) -> int:
        """コンテンツ長を取得"""
        return len(self.content)
    
    def get_line_count(self) -> int:
        """行数を取得"""
        return len(self.content.splitlines())
    
    def get_word_count(self) -> int:
        """単語数を取得（概算）"""
        import re
        # 日本語と英語の単語をカウント
        japanese_chars = len(re.findall(r'[\u4e00-\u9faf\u3040-\u309f\u30a0-\u30ff]', self.content))
        english_words = len(re.findall(r'\b[a-zA-Z]+\b', self.content))
        return japanese_chars + english_words
    
    def add_frontmatter(self, **kwargs) -> None:
        """フロントマター（YAML header）の追加"""
        frontmatter_lines = ["---"]
        
        # デフォルト値の設定
        if 'title' not in kwargs and self.source_reference:
            source_path = Path(self.source_reference)
            kwargs['title'] = source_path.stem
        
        if 'date' not in kwargs and self.conversion_timestamp:
            kwargs['date'] = self.conversion_timestamp.strftime('%Y-%m-%d')
        
        if 'generated_by' not in kwargs:
            kwargs['generated_by'] = 'document-to-markdown-converter'
        
        # フロントマターの生成
        for key, value in kwargs.items():
            if isinstance(value, str):
                frontmatter_lines.append(f"{key}: '{value}'")
            elif isinstance(value, list):
                frontmatter_lines.append(f"{key}:")
                for item in value:
                    frontmatter_lines.append(f"  - '{item}'")
            else:
                frontmatter_lines.append(f"{key}: {value}")
        
        frontmatter_lines.append("---")
        frontmatter_lines.append("")
        
        frontmatter_content = "\n".join(frontmatter_lines)
        self.prepend_content(frontmatter_content)
    
    def add_table_of_contents(self) -> None:
        """目次の追加"""
        import re
        
        # Markdownのヘッダーを抽出
        headers = re.findall(r'^(#{1,6})\s+(.+)$', self.content, re.MULTILINE)
        
        if not headers:
            return
        
        toc_lines = ["## 目次", ""]
        
        for level_str, title in headers:
            level = len(level_str)
            indent = "  " * (level - 1)
            # リンク用のアンカーを生成（簡易版）
            anchor = re.sub(r'[^\w\s-]', '', title).strip().lower().replace(' ', '-')
            toc_lines.append(f"{indent}- [{title}](#{anchor})")
        
        toc_lines.append("")
        toc_content = "\n".join(toc_lines)
        
        # フロントマターの後に挿入
        if self.content.startswith("---"):
            # フロントマターがある場合
            parts = self.content.split("---", 2)
            if len(parts) >= 3:
                self.content = f"---{parts[1]}---\n\n{toc_content}\n{parts[2]}"
            else:
                self.prepend_content(toc_content)
        else:
            self.prepend_content(toc_content)
    
    def save(self, encoding: str = 'utf-8') -> None:
        """ファイルに保存"""
        try:
            output_path_obj = Path(self.output_path)
            output_path_obj.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path_obj, 'w', encoding=encoding) as f:
                f.write(self.content)
                
        except Exception as e:
            raise MarkdownOutputError(f"ファイル保存エラー: {e}")
    
    def load(self, encoding: str = 'utf-8') -> None:
        """ファイルから読み込み"""
        try:
            with open(self.output_path, 'r', encoding=encoding) as f:
                self.content = f.read()
        except Exception as e:
            raise MarkdownOutputError(f"ファイル読み込みエラー: {e}")
    
    def backup(self, backup_suffix: str = '.bak') -> str:
        """バックアップファイルの作成"""
        backup_path = self.output_path + backup_suffix
        try:
            with open(backup_path, 'w', encoding='utf-8') as f:
                f.write(self.content)
            return backup_path
        except Exception as e:
            raise MarkdownOutputError(f"バックアップ作成エラー: {e}")
    
    def validate_markdown(self) -> List[str]:
        """Markdown構文の簡易検証"""
        issues = []
        lines = self.content.splitlines()
        
        in_code_block = False
        for i, line in enumerate(lines):
            line_num = i + 1
            
            # コードブロックの開始/終了を追跡
            if line.startswith('```'):
                in_code_block = not in_code_block
                continue
            
            # コードブロック内はチェックしない
            if in_code_block:
                continue
            
            # リンクの構文チェック
            import re
            if '[' in line and ']' in line:
                # 不完全なリンク構文をチェック
                incomplete_links = re.findall(r'\[[^\]]*\](?!\()', line)
                for link in incomplete_links:
                    issues.append(f"行{line_num}: 不完全なリンク構文: {link}")
            
            # ヘッダーの構文チェック
            if line.startswith('#'):
                if not re.match(r'^#{1,6}\s+.+', line):
                    issues.append(f"行{line_num}: 不正なヘッダー構文: {line}")
        
        # 未閉じのコードブロック
        if in_code_block:
            issues.append("未閉じのコードブロックがあります")
        
        return issues
    
    def get_file_size(self) -> int:
        """出力ファイルサイズを取得（バイト単位）"""
        return len(self.content.encode('utf-8'))
    
    def update_metadata(self, **kwargs) -> None:
        """メタデータの更新"""
        self.metadata.update(kwargs)
    
    def get_metadata(self, key: str, default: Any = None) -> Any:
        """メタデータの取得"""
        return self.metadata.get(key, default)
    
    def set_conversion_stats(self, stats: ConversionStats) -> None:
        """変換統計の設定"""
        self.conversion_stats = stats
    
    def update_conversion_timestamp(self) -> None:
        """変換日時を現在時刻に更新"""
        self.conversion_timestamp = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式への変換"""
        return {
            'output_path': self.output_path,
            'content': self.content,
            'metadata': self.metadata.copy(),
            'source_reference': self.source_reference,
            'conversion_timestamp': self.conversion_timestamp.isoformat() if self.conversion_timestamp else None,
            'conversion_stats': self.conversion_stats.to_dict(),
            'content_length': self.get_content_length(),
            'line_count': self.get_line_count(),
            'word_count': self.get_word_count(),
            'file_size_bytes': self.get_file_size()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MarkdownOutput':
        """辞書からの復元"""
        conversion_timestamp = None
        if data.get('conversion_timestamp'):
            conversion_timestamp = datetime.fromisoformat(data['conversion_timestamp'])
        
        stats_data = data.get('conversion_stats', {})
        conversion_stats = ConversionStats.from_dict(stats_data)
        
        return cls(
            output_path=data['output_path'],
            content=data.get('content', ''),
            metadata=data.get('metadata', {}),
            source_reference=data.get('source_reference', ''),
            conversion_timestamp=conversion_timestamp,
            conversion_stats=conversion_stats
        )
    
    @classmethod
    def create_from_source(cls, source_path: str, output_dir: str = "output") -> 'MarkdownOutput':
        """ソースファイルパスから出力オブジェクトを生成"""
        source_path_obj = Path(source_path)
        output_filename = source_path_obj.stem + '.md'
        output_path = Path(output_dir) / output_filename
        
        return cls(
            output_path=str(output_path),
            source_reference=source_path,
            metadata={
                'original_filename': source_path_obj.name,
                'original_extension': source_path_obj.suffix,
                'creation_id': str(uuid.uuid4())
            }
        )
    
    def is_empty(self) -> bool:
        """コンテンツが空かどうか"""
        return len(self.content.strip()) == 0
    
    def has_frontmatter(self) -> bool:
        """フロントマターがあるかどうか"""
        return self.content.startswith('---')
    
    def __str__(self) -> str:
        """文字列表現"""
        return f"MarkdownOutput({Path(self.output_path).name}, {self.get_content_length()} chars)"
    
    def __repr__(self) -> str:
        """開発者向け文字列表現"""
        return (f"MarkdownOutput(output_path='{self.output_path}', "
                f"content_length={self.get_content_length()}, "
                f"source_reference='{self.source_reference}', "
                f"converted_elements={self.conversion_stats.converted_elements})")