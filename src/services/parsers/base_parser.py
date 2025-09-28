"""
BaseDocumentParser - ドキュメントパーサーの基底抽象クラス

このモジュールは、すべてのドキュメントパーサーが実装すべき
共通インターフェースを定義します。

Author: AI Assistant
Created: 2025年9月28日
"""

import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Union, Any, Tuple
from pathlib import Path
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from ...models.source_document import SourceDocument
from ...models.content_element import ContentElement


class SupportedFormat(Enum):
    """サポート対象ドキュメント形式"""
    DOCX = "docx"           # Word文書
    XLSX = "xlsx"           # Excel文書
    PPTX = "pptx"           # PowerPoint文書
    PDF = "pdf"             # PDF文書
    RTF = "rtf"             # リッチテキスト
    HTML = "html"           # HTML文書
    TXT = "txt"             # プレーンテキスト
    MD = "md"               # Markdown文書


class ParseStatus(Enum):
    """パース処理状態"""
    INITIALIZED = "initialized"    # 初期化完了
    VALIDATING = "validating"     # 形式検証中
    PARSING = "parsing"           # パース処理中  
    EXTRACTING = "extracting"     # コンテンツ抽出中
    COMPLETED = "completed"       # 処理完了
    FAILED = "failed"             # 処理失敗
    CANCELLED = "cancelled"       # 処理キャンセル


@dataclass
class ParseProgress:
    """パース進捗情報"""
    current_step: str = ""          # 現在のステップ
    steps_completed: int = 0        # 完了ステップ数
    total_steps: int = 0            # 総ステップ数
    elements_extracted: int = 0     # 抽出済み要素数
    total_elements: int = 0         # 総要素数
    processing_time: float = 0.0    # 処理時間（秒）
    
    @property
    def completion_percentage(self) -> float:
        """完了率を取得（0-100%）"""
        if self.total_steps == 0:
            return 0.0
        return (self.steps_completed / self.total_steps) * 100.0
    
    @property
    def elements_percentage(self) -> float:
        """要素抽出率を取得（0-100%）"""
        if self.total_elements == 0:
            return 0.0
        return (self.elements_extracted / self.total_elements) * 100.0


@dataclass
class ParseResult:
    """パース処理結果"""
    success: bool = False                    # 成功フラグ
    source_document: Optional[SourceDocument] = None  # ソース文書
    content_elements: List[ContentElement] = field(default_factory=list)  # 抽出要素
    metadata: Dict[str, Any] = field(default_factory=dict)  # メタデータ
    errors: List[str] = field(default_factory=list)        # エラーメッセージ
    warnings: List[str] = field(default_factory=list)      # 警告メッセージ
    processing_time: float = 0.0             # 処理時間
    
    @property
    def has_errors(self) -> bool:
        """エラーの有無を確認"""
        return len(self.errors) > 0
    
    @property 
    def has_warnings(self) -> bool:
        """警告の有無を確認"""
        return len(self.warnings) > 0
    
    @property
    def element_count(self) -> int:
        """抽出要素数を取得"""
        return len(self.content_elements)


class BaseDocumentParser(ABC):
    """
    ドキュメントパーサーの基底抽象クラス
    
    すべての具象パーサーはこのクラスを継承し、
    抽象メソッドを実装する必要があります。
    """
    
    def __init__(self, parser_name: str):
        """
        ベースパーサーを初期化
        
        Args:
            parser_name: パーサー名
        """
        self.parser_name = parser_name
        self.status = ParseStatus.INITIALIZED
        self.progress = ParseProgress()
        self.logger = logging.getLogger(f"{__name__}.{parser_name}")
        self._start_time: Optional[datetime] = None
        self._callbacks: Dict[str, List[callable]] = {
            'on_progress': [],
            'on_element_extracted': [],
            'on_error': [],
            'on_complete': []
        }
    
    # === 抽象メソッド（サブクラスで実装必須） ===
    
    @abstractmethod
    def get_supported_formats(self) -> List[SupportedFormat]:
        """
        サポート対象の形式リストを取得
        
        Returns:
            サポート形式のリスト
        """
        pass
    
    @abstractmethod
    def validate_format(self, file_path: Path) -> Tuple[bool, str]:
        """
        ファイル形式の妥当性を検証
        
        Args:
            file_path: 検証対象ファイルパス
            
        Returns:
            (妥当性フラグ, メッセージ)
        """
        pass
    
    @abstractmethod
    def parse_document(self, file_path: Path, **options) -> ParseResult:
        """
        ドキュメントをパースして構造化データに変換
        
        Args:
            file_path: パース対象ファイルパス
            **options: パーサー固有オプション
            
        Returns:
            パース結果
        """
        pass
    
    # === 共通機能メソッド ===
    
    def can_parse(self, file_path: Path) -> bool:
        """
        指定されたファイルをパース可能かチェック
        
        Args:
            file_path: チェック対象ファイルパス
            
        Returns:
            パース可能フラグ
        """
        if not file_path.exists():
            self.logger.warning(f"ファイルが存在しません: {file_path}")
            return False
            
        # 拡張子チェック
        suffix = file_path.suffix.lower().lstrip('.')
        supported_extensions = [fmt.value for fmt in self.get_supported_formats()]
        
        if suffix not in supported_extensions:
            self.logger.warning(f"サポート外の形式: {suffix}")
            return False
            
        # 形式検証
        is_valid, message = self.validate_format(file_path)
        if not is_valid:
            self.logger.warning(f"形式検証失敗: {message}")
            return False
            
        return True
    
    def get_parser_info(self) -> Dict[str, Any]:
        """
        パーサー情報を取得
        
        Returns:
            パーサー情報辞書
        """
        return {
            'name': self.parser_name,
            'supported_formats': [fmt.value for fmt in self.get_supported_formats()],
            'status': self.status.value,
            'progress': {
                'current_step': self.progress.current_step,
                'completion_percentage': self.progress.completion_percentage,
                'elements_extracted': self.progress.elements_extracted,
                'processing_time': self.progress.processing_time
            }
        }
    
    def add_callback(self, event_type: str, callback: callable) -> None:
        """
        イベントコールバックを追加
        
        Args:
            event_type: イベント種別（on_progress, on_element_extracted, on_error, on_complete）
            callback: コールバック関数
        """
        if event_type in self._callbacks:
            self._callbacks[event_type].append(callback)
        else:
            self.logger.warning(f"未知のイベント種別: {event_type}")
    
    def remove_callback(self, event_type: str, callback: callable) -> bool:
        """
        イベントコールバックを削除
        
        Args:
            event_type: イベント種別
            callback: 削除対象コールバック
            
        Returns:
            削除成功フラグ
        """
        if event_type in self._callbacks and callback in self._callbacks[event_type]:
            self._callbacks[event_type].remove(callback)
            return True
        return False
    
    # === 保護されたメソッド（サブクラス用） ===
    
    def _update_status(self, new_status: ParseStatus) -> None:
        """
        パース状態を更新
        
        Args:
            new_status: 新しい状態
        """
        old_status = self.status
        self.status = new_status
        self.logger.info(f"状態変更: {old_status.value} -> {new_status.value}")
    
    def _update_progress(self, **updates) -> None:
        """
        進捗情報を更新
        
        Args:
            **updates: 更新する進捗項目
        """
        for key, value in updates.items():
            if hasattr(self.progress, key):
                setattr(self.progress, key, value)
        
        # 処理時間を更新
        if self._start_time:
            self.progress.processing_time = (datetime.now() - self._start_time).total_seconds()
        
        # 進捗コールバックを実行
        for callback in self._callbacks['on_progress']:
            try:
                callback(self.progress)
            except Exception as e:
                self.logger.error(f"進捗コールバックエラー: {e}")
    
    def _notify_element_extracted(self, element: ContentElement) -> None:
        """
        要素抽出通知
        
        Args:
            element: 抽出された要素
        """
        self.progress.elements_extracted += 1
        
        # 要素抽出コールバックを実行
        for callback in self._callbacks['on_element_extracted']:
            try:
                callback(element)
            except Exception as e:
                self.logger.error(f"要素抽出コールバックエラー: {e}")
    
    def _notify_error(self, error_message: str) -> None:
        """
        エラー通知
        
        Args:
            error_message: エラーメッセージ
        """
        self.logger.error(error_message)
        
        # エラーコールバックを実行
        for callback in self._callbacks['on_error']:
            try:
                callback(error_message)
            except Exception as e:
                self.logger.error(f"エラーコールバックエラー: {e}")
    
    def _notify_complete(self, result: ParseResult) -> None:
        """
        完了通知
        
        Args:
            result: パース結果
        """
        # 完了コールバックを実行
        for callback in self._callbacks['on_complete']:
            try:
                callback(result)
            except Exception as e:
                self.logger.error(f"完了コールバックエラー: {e}")
    
    def _start_parsing(self) -> None:
        """パース処理開始"""
        self._start_time = datetime.now()
        self._update_status(ParseStatus.PARSING)
        self.logger.info(f"パース処理開始: {self.parser_name}")
    
    def _complete_parsing(self, result: ParseResult) -> None:
        """
        パース処理完了
        
        Args:
            result: パース結果
        """
        if result.success:
            self._update_status(ParseStatus.COMPLETED)
        else:
            self._update_status(ParseStatus.FAILED)
        
        # 最終処理時間を設定
        if self._start_time:
            result.processing_time = (datetime.now() - self._start_time).total_seconds()
            
        self._notify_complete(result)
        self.logger.info(f"パース処理完了: 成功={result.success}, 要素数={result.element_count}")
    
    def _create_source_document(self, file_path: Path, metadata: Dict[str, Any] = None) -> SourceDocument:
        """
        SourceDocumentインスタンスを作成
        
        Args:
            file_path: ソースファイルパス
            metadata: 追加メタデータ
            
        Returns:
            SourceDocument インスタンス
        """
        return SourceDocument.create_from_file(
            file_path=str(file_path),
            content_type=file_path.suffix.lower().lstrip('.'),
            metadata=metadata or {}
        )
    
    # === クラスメソッド ===
    
    @classmethod
    def get_file_format(cls, file_path: Path) -> Optional[SupportedFormat]:
        """
        ファイルパスから形式を判定
        
        Args:
            file_path: ファイルパス
            
        Returns:
            判定された形式（不明な場合はNone）
        """
        suffix = file_path.suffix.lower().lstrip('.')
        for fmt in SupportedFormat:
            if fmt.value == suffix:
                return fmt
        return None


class ParserRegistry:
    """パーサー登録・管理クラス"""
    
    _parsers: Dict[str, BaseDocumentParser] = {}
    _format_mapping: Dict[SupportedFormat, List[str]] = {}
    
    @classmethod
    def register_parser(cls, parser: BaseDocumentParser) -> None:
        """
        パーサーを登録
        
        Args:
            parser: 登録するパーサー
        """
        cls._parsers[parser.parser_name] = parser
        
        # 形式マッピングを更新
        for fmt in parser.get_supported_formats():
            if fmt not in cls._format_mapping:
                cls._format_mapping[fmt] = []
            if parser.parser_name not in cls._format_mapping[fmt]:
                cls._format_mapping[fmt].append(parser.parser_name)
    
    @classmethod
    def get_parser(cls, parser_name: str) -> Optional[BaseDocumentParser]:
        """
        パーサーを取得
        
        Args:
            parser_name: パーサー名
            
        Returns:
            パーサーインスタンス
        """
        return cls._parsers.get(parser_name)
    
    @classmethod
    def get_parsers_for_format(cls, format_type: SupportedFormat) -> List[BaseDocumentParser]:
        """
        指定形式をサポートするパーサーを取得
        
        Args:
            format_type: ドキュメント形式
            
        Returns:
            対応パーサーのリスト
        """
        parser_names = cls._format_mapping.get(format_type, [])
        return [cls._parsers[name] for name in parser_names if name in cls._parsers]
    
    @classmethod
    def get_best_parser(cls, file_path: Path) -> Optional[BaseDocumentParser]:
        """
        ファイルに最適なパーサーを取得
        
        Args:
            file_path: ファイルパス
            
        Returns:
            最適パーサー（見つからない場合はNone）
        """
        file_format = BaseDocumentParser.get_file_format(file_path)
        if not file_format:
            return None
            
        parsers = cls.get_parsers_for_format(file_format)
        for parser in parsers:
            if parser.can_parse(file_path):
                return parser
                
        return None
    
    @classmethod
    def list_parsers(cls) -> Dict[str, Dict[str, Any]]:
        """
        登録済みパーサーの一覧を取得
        
        Returns:
            パーサー情報の辞書
        """
        return {
            name: parser.get_parser_info() 
            for name, parser in cls._parsers.items()
        }
    
    @classmethod
    def clear_registry(cls) -> None:
        """パーサー登録を全て削除"""
        cls._parsers.clear()
        cls._format_mapping.clear()