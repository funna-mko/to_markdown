"""
ドキュメント→Markdown変換のSourceDocumentモデル実装。

このモジュールは、処理・変換対象となる入力ドキュメントを表現する
SourceDocumentクラスを定義します。
"""

from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional, Dict, Any
import os
from dataclasses import dataclass, field


class FileType(Enum):
    """ドキュメント変換でサポートするファイル形式。"""
    DOCX = "docx"
    DOC = "doc"
    XLSX = "xlsx"
    XLS = "xls"
    PPTX = "pptx"
    PPT = "ppt"
    PDF = "pdf"
    
    @classmethod
    def from_extension(cls, extension: str) -> 'FileType':
        """ファイル拡張子からFileTypeを作成。"""
        extension = extension.lower().lstrip('.')
        try:
            return cls(extension)
        except ValueError:
            raise ValueError(f"サポートされていないファイル形式: {extension}")
    
    @property
    def is_office_format(self) -> bool:
        """Microsoft Office形式かどうかをチェック。"""
        return self in (FileType.DOCX, FileType.DOC, FileType.XLSX, 
                       FileType.XLS, FileType.PPTX, FileType.PPT)
    
    @property
    def is_legacy_format(self) -> bool:
        """レガシーOffice形式（.doc, .xls, .ppt）かどうかをチェック。"""
        return self in (FileType.DOC, FileType.XLS, FileType.PPT)


class DocumentValidationError(Exception):
    """ドキュメント検証が失敗した際に発生する例外。"""
    pass


@dataclass
class SourceDocument:
    """
    Markdownへの変換対象となるソースドキュメントを表現。
    
    このクラスは、ファイルパス、サイズ、形式、タイムスタンプ、
    セキュリティプロパティなど、入力ドキュメントに関するすべての
    メタデータと情報をカプセル化します。
    """
    
    file_path: str
    file_size: int = 0
    file_type: Optional[FileType] = None
    created_at: Optional[datetime] = None
    last_modified: Optional[datetime] = None
    is_password_protected: bool = False
    encoding: str = "utf-8"
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """作成後のドキュメント初期化と検証。"""
        self._initialize_from_path()
        self._validate()
    
    def _initialize_from_path(self):
        """ファイルパスからドキュメントプロパティを初期化。"""
        path = Path(self.file_path)
        
        if not path.exists():
            raise DocumentValidationError(f"ファイルが見つかりません: {self.file_path}")
        
        # 拡張子からファイル形式を設定（未指定の場合）
        if self.file_type is None:
            try:
                self.file_type = FileType.from_extension(path.suffix)
            except ValueError as e:
                raise DocumentValidationError(str(e))
        
        # ファイル統計情報を取得
        stat = path.stat()
        
        # ファイルサイズを設定（未指定の場合）
        if self.file_size == 0:
            self.file_size = stat.st_size
        
        # タイムスタンプを設定（未指定の場合）
        if self.created_at is None:
            self.created_at = datetime.fromtimestamp(stat.st_ctime)
        
        if self.last_modified is None:
            self.last_modified = datetime.fromtimestamp(stat.st_mtime)
    
    def _validate(self):
        """ビジネスルールに従ってドキュメントプロパティを検証。"""
        # 最大ファイルサイズ: 500KB（data-model.mdの仕様による）
        max_size = 500 * 1024  # 500KB in bytes
        if self.file_size > max_size:
            raise DocumentValidationError(
                f"ファイルサイズ {self.file_size} バイトが最大許可サイズ {max_size} バイトを超過しています"
            )
        
        # ファイル読み取り権限をチェック
        if not os.access(self.file_path, os.R_OK):
            raise DocumentValidationError(f"ファイルが読み取り不可能です: {self.file_path}")
        
        # ファイル形式を検証
        if self.file_type not in FileType:
            raise DocumentValidationError(f"サポートされていないファイル形式: {self.file_type}")
    
    @property
    def file_name(self) -> str:
        """パスを除いたファイル名を取得。"""
        return Path(self.file_path).name
    
    @property
    def file_stem(self) -> str:
        """拡張子を除いたファイル名を取得。"""
        return Path(self.file_path).stem
    
    @property
    def file_extension(self) -> str:
        """ファイル拡張子を取得。"""
        return Path(self.file_path).suffix
    
    @property
    def absolute_path(self) -> str:
        """絶対ファイルパスを取得。"""
        return str(Path(self.file_path).absolute())
    
    @property
    def is_office_document(self) -> bool:
        """Microsoft Officeドキュメントかどうかをチェック。"""
        return self.file_type.is_office_format if self.file_type else False
    
    @property
    def is_legacy_format(self) -> bool:
        """レガシーOffice形式かどうかをチェック。"""
        return self.file_type.is_legacy_format if self.file_type else False
    
    @property
    def size_mb(self) -> float:
        """ファイルサイズをメガバイト単位で取得。"""
        return self.file_size / (1024 * 1024)
    
    @property
    def size_kb(self) -> float:
        """ファイルサイズをキロバイト単位で取得。"""
        return self.file_size / 1024
    
    def check_password_protection(self) -> bool:
        """
        ドキュメントがパスワード保護されているかをチェック。
        
        Returns:
            bool: パスワード保護されている場合True、そうでなければFalse。
            
        Note:
            これはプレースホルダー実装です。実際のシステムでは、
            ファイルを開いて保護状態を検出することになります。
        """
        # プレースホルダー実装
        # 実際には、適切なライブラリでファイルを開き、
        # パスワード保護例外をキャッチすることになります
        return self.is_password_protected
    
    def get_basic_info(self) -> Dict[str, Any]:
        """
        ドキュメントの基本情報を辞書として取得。
        
        Returns:
            ドキュメント基本情報を含む辞書。
        """
        return {
            "file_name": self.file_name,
            "file_path": self.file_path,
            "file_type": self.file_type.value if self.file_type else None,
            "file_size_bytes": self.file_size,
            "file_size_kb": round(self.size_kb, 2),
            "file_size_mb": round(self.size_mb, 2),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_modified": self.last_modified.isoformat() if self.last_modified else None,
            "is_password_protected": self.is_password_protected,
            "encoding": self.encoding,
            "is_office_document": self.is_office_document,
            "is_legacy_format": self.is_legacy_format
        }
    
    def update_metadata(self, key: str, value: Any) -> None:
        """
        ドキュメントメタデータを更新。
        
        Args:
            key: メタデータキー
            value: メタデータ値
        """
        self.metadata[key] = value
    
    def get_metadata(self, key: str, default: Any = None) -> Any:
        """
        キーによりメタデータ値を取得。
        
        Args:
            key: メタデータキー
            default: キーが見つからない場合のデフォルト値
            
        Returns:
            メタデータ値またはデフォルト値
        """
        return self.metadata.get(key, default)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        SourceDocumentを辞書表現に変換。
        
        Returns:
            全ドキュメントプロパティを含む辞書。
        """
        return {
            "file_path": self.file_path,
            "file_size": self.file_size,
            "file_type": self.file_type.value if self.file_type else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_modified": self.last_modified.isoformat() if self.last_modified else None,
            "is_password_protected": self.is_password_protected,
            "encoding": self.encoding,
            "metadata": self.metadata.copy(),
            "basic_info": self.get_basic_info()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SourceDocument':
        """
        Create a SourceDocument from a dictionary representation.
        
        Args:
            data: Dictionary containing document properties
            
        Returns:
            SourceDocument instance
        """
        # Parse datetime strings back to datetime objects
        created_at = None
        if data.get("created_at"):
            created_at = datetime.fromisoformat(data["created_at"])
        
        last_modified = None
        if data.get("last_modified"):
            last_modified = datetime.fromisoformat(data["last_modified"])
        
        # Parse file type
        file_type = None
        if data.get("file_type"):
            file_type = FileType(data["file_type"])
        
        return cls(
            file_path=data["file_path"],
            file_size=data.get("file_size", 0),
            file_type=file_type,
            created_at=created_at,
            last_modified=last_modified,
            is_password_protected=data.get("is_password_protected", False),
            encoding=data.get("encoding", "utf-8"),
            metadata=data.get("metadata", {})
        )
    
    def __str__(self) -> str:
        """String representation of the document."""
        return f"SourceDocument(file_name='{self.file_name}', type={self.file_type.value if self.file_type else None}, size={self.size_kb:.1f}KB)"
    
    def __repr__(self) -> str:
        """Detailed string representation of the document."""
        return (f"SourceDocument(file_path='{self.file_path}', "
                f"file_type={self.file_type}, file_size={self.file_size}, "
                f"created_at={self.created_at}, last_modified={self.last_modified})")