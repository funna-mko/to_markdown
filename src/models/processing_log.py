"""
処理ログモデル
変換処理の記録を管理するモデル
"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, Any, List, Optional
import uuid


class LogLevel(Enum):
    """ログレベル"""
    DEBUG = "DEBUG"       # 詳細な処理情報
    INFO = "INFO"         # 処理開始・完了・進捗
    WARNING = "WARNING"   # 非致命的問題（スキップ要素等）
    ERROR = "ERROR"       # 処理失敗・タイムアウト


class ProcessingLogError(Exception):
    """処理ログ関連のエラー"""
    pass


@dataclass
class ProcessingLog:
    """
    変換処理の記録を管理するモデル
    
    各処理段階でのログ情報、エラー情報、詳細情報を記録する
    """
    log_id: str                                        # ログ識別子
    timestamp: datetime                                # 記録日時
    log_level: LogLevel                               # ログレベル
    message: str                                      # ログメッセージ
    source_file: str = ""                             # 対象ファイル
    error_code: str = ""                              # エラーコード（該当時）
    details: Dict[str, Any] = field(default_factory=dict)  # 詳細情報
    
    def __post_init__(self):
        """初期化後の検証処理"""
        self._validate_log()
    
    def _validate_log(self) -> None:
        """ログエントリの検証"""
        if not self.log_id:
            raise ProcessingLogError("ログIDは必須です")
        
        if not self.message:
            raise ProcessingLogError("ログメッセージは必須です")
        
        if not isinstance(self.log_level, LogLevel):
            raise ProcessingLogError(f"無効なログレベル: {self.log_level}")
        
        if not isinstance(self.timestamp, datetime):
            raise ProcessingLogError("タイムスタンプは datetime オブジェクトである必要があります")
    
    def is_error(self) -> bool:
        """エラーレベルかどうか"""
        return self.log_level == LogLevel.ERROR
    
    def is_warning(self) -> bool:
        """警告レベルかどうか"""
        return self.log_level == LogLevel.WARNING
    
    def is_info(self) -> bool:
        """情報レベルかどうか"""
        return self.log_level == LogLevel.INFO
    
    def is_debug(self) -> bool:
        """デバッグレベルかどうか"""
        return self.log_level == LogLevel.DEBUG
    
    def has_error_code(self) -> bool:
        """エラーコードが設定されているかどうか"""
        return bool(self.error_code)
    
    def add_detail(self, key: str, value: Any) -> None:
        """詳細情報を追加"""
        self.details[key] = value
    
    def get_detail(self, key: str, default: Any = None) -> Any:
        """詳細情報を取得"""
        return self.details.get(key, default)
    
    def remove_detail(self, key: str) -> bool:
        """詳細情報を削除"""
        if key in self.details:
            del self.details[key]
            return True
        return False
    
    def update_details(self, **kwargs) -> None:
        """詳細情報を一括更新"""
        self.details.update(kwargs)
    
    def get_formatted_message(self) -> str:
        """フォーマットされたログメッセージを取得"""
        timestamp_str = self.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        base_message = f"[{timestamp_str}] {self.log_level.value}: {self.message}"
        
        if self.source_file:
            base_message += f" (ファイル: {self.source_file})"
        
        if self.error_code:
            base_message += f" (エラーコード: {self.error_code})"
        
        return base_message
    
    def get_formatted_details(self) -> str:
        """フォーマットされた詳細情報を取得"""
        if not self.details:
            return ""
        
        detail_lines = []
        for key, value in self.details.items():
            detail_lines.append(f"  {key}: {value}")
        
        return "\n".join(detail_lines)
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式への変換"""
        return {
            'log_id': self.log_id,
            'timestamp': self.timestamp.isoformat(),
            'log_level': self.log_level.value,
            'message': self.message,
            'source_file': self.source_file,
            'error_code': self.error_code,
            'details': self.details.copy()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ProcessingLog':
        """辞書からの復元"""
        timestamp = datetime.fromisoformat(data['timestamp'])
        log_level = LogLevel(data['log_level'])
        
        return cls(
            log_id=data['log_id'],
            timestamp=timestamp,
            log_level=log_level,
            message=data['message'],
            source_file=data.get('source_file', ''),
            error_code=data.get('error_code', ''),
            details=data.get('details', {})
        )
    
    @classmethod
    def create_debug(cls, message: str, source_file: str = "", **details) -> 'ProcessingLog':
        """デバッグログを作成"""
        return cls(
            log_id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            log_level=LogLevel.DEBUG,
            message=message,
            source_file=source_file,
            details=details
        )
    
    @classmethod
    def create_info(cls, message: str, source_file: str = "", **details) -> 'ProcessingLog':
        """情報ログを作成"""
        return cls(
            log_id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            log_level=LogLevel.INFO,
            message=message,
            source_file=source_file,
            details=details
        )
    
    @classmethod
    def create_warning(cls, message: str, source_file: str = "", **details) -> 'ProcessingLog':
        """警告ログを作成"""
        return cls(
            log_id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            log_level=LogLevel.WARNING,
            message=message,
            source_file=source_file,
            details=details
        )
    
    @classmethod
    def create_error(cls, message: str, source_file: str = "", 
                    error_code: str = "", **details) -> 'ProcessingLog':
        """エラーログを作成"""
        return cls(
            log_id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            log_level=LogLevel.ERROR,
            message=message,
            source_file=source_file,
            error_code=error_code,
            details=details
        )
    
    def __str__(self) -> str:
        """文字列表現"""
        return self.get_formatted_message()
    
    def __repr__(self) -> str:
        """開発者向け文字列表現"""
        return (f"ProcessingLog(log_id='{self.log_id}', "
                f"level={self.log_level.value}, "
                f"timestamp='{self.timestamp.isoformat()}', "
                f"message='{self.message}')")


class LogManager:
    """ログ管理クラス"""
    
    def __init__(self, max_logs: int = 10000):
        self.logs: List[ProcessingLog] = []
        self.max_logs = max_logs
    
    def add_log(self, log: ProcessingLog) -> None:
        """ログを追加"""
        self.logs.append(log)
        
        # 最大ログ数を超えた場合、古いログを削除
        if len(self.logs) > self.max_logs:
            self.logs = self.logs[-self.max_logs:]
    
    def debug(self, message: str, source_file: str = "", **details) -> ProcessingLog:
        """デバッグログを記録"""
        log = ProcessingLog.create_debug(message, source_file, **details)
        self.add_log(log)
        return log
    
    def info(self, message: str, source_file: str = "", **details) -> ProcessingLog:
        """情報ログを記録"""
        log = ProcessingLog.create_info(message, source_file, **details)
        self.add_log(log)
        return log
    
    def warning(self, message: str, source_file: str = "", **details) -> ProcessingLog:
        """警告ログを記録"""
        log = ProcessingLog.create_warning(message, source_file, **details)
        self.add_log(log)
        return log
    
    def error(self, message: str, source_file: str = "", 
             error_code: str = "", **details) -> ProcessingLog:
        """エラーログを記録"""
        log = ProcessingLog.create_error(message, source_file, error_code, **details)
        self.add_log(log)
        return log
    
    def get_logs(self, level: Optional[LogLevel] = None, 
                source_file: Optional[str] = None) -> List[ProcessingLog]:
        """ログを取得（フィルタリング可能）"""
        filtered_logs = self.logs
        
        if level is not None:
            filtered_logs = [log for log in filtered_logs if log.log_level == level]
        
        if source_file is not None:
            filtered_logs = [log for log in filtered_logs if log.source_file == source_file]
        
        return filtered_logs
    
    def get_error_logs(self) -> List[ProcessingLog]:
        """エラーログのみを取得"""
        return self.get_logs(LogLevel.ERROR)
    
    def get_warning_logs(self) -> List[ProcessingLog]:
        """警告ログのみを取得"""
        return self.get_logs(LogLevel.WARNING)
    
    def get_recent_logs(self, count: int) -> List[ProcessingLog]:
        """最新のログを取得"""
        return self.logs[-count:] if count <= len(self.logs) else self.logs
    
    def get_logs_by_time_range(self, start_time: datetime, 
                              end_time: datetime) -> List[ProcessingLog]:
        """時間範囲でログを取得"""
        return [log for log in self.logs 
                if start_time <= log.timestamp <= end_time]
    
    def clear_logs(self) -> None:
        """すべてのログをクリア"""
        self.logs.clear()
    
    def export_logs(self, output_path: str, format_type: str = 'text') -> None:
        """ログをファイルにエクスポート"""
        from pathlib import Path
        import json
        
        output_path_obj = Path(output_path)
        output_path_obj.parent.mkdir(parents=True, exist_ok=True)
        
        if format_type.lower() == 'json':
            # JSON形式でエクスポート
            logs_data = [log.to_dict() for log in self.logs]
            with open(output_path_obj, 'w', encoding='utf-8') as f:
                json.dump(logs_data, f, ensure_ascii=False, indent=2)
        else:
            # テキスト形式でエクスポート
            with open(output_path_obj, 'w', encoding='utf-8') as f:
                for log in self.logs:
                    f.write(log.get_formatted_message() + "\n")
                    if log.details:
                        f.write(log.get_formatted_details() + "\n")
                    f.write("\n")
    
    def import_logs(self, input_path: str, format_type: str = 'json') -> int:
        """ログをファイルからインポート"""
        import json
        from pathlib import Path
        
        input_path_obj = Path(input_path)
        if not input_path_obj.exists():
            raise ProcessingLogError(f"ログファイルが見つかりません: {input_path}")
        
        imported_count = 0
        
        if format_type.lower() == 'json':
            with open(input_path_obj, 'r', encoding='utf-8') as f:
                logs_data = json.load(f)
                for log_data in logs_data:
                    log = ProcessingLog.from_dict(log_data)
                    self.add_log(log)
                    imported_count += 1
        
        return imported_count
    
    def get_log_summary(self) -> Dict[str, Any]:
        """ログの概要統計を取得"""
        if not self.logs:
            return {
                'total_logs': 0,
                'debug_count': 0,
                'info_count': 0,
                'warning_count': 0,
                'error_count': 0,
                'earliest_log': None,
                'latest_log': None,
                'unique_source_files': 0
            }
        
        debug_count = len([log for log in self.logs if log.is_debug()])
        info_count = len([log for log in self.logs if log.is_info()])
        warning_count = len([log for log in self.logs if log.is_warning()])
        error_count = len([log for log in self.logs if log.is_error()])
        
        source_files = set(log.source_file for log in self.logs if log.source_file)
        
        earliest_log = min(self.logs, key=lambda log: log.timestamp)
        latest_log = max(self.logs, key=lambda log: log.timestamp)
        
        return {
            'total_logs': len(self.logs),
            'debug_count': debug_count,
            'info_count': info_count,
            'warning_count': warning_count,
            'error_count': error_count,
            'earliest_log': earliest_log.timestamp.isoformat(),
            'latest_log': latest_log.timestamp.isoformat(),
            'unique_source_files': len(source_files)
        }
    
    def has_errors(self) -> bool:
        """エラーログが存在するかどうか"""
        return any(log.is_error() for log in self.logs)
    
    def has_warnings(self) -> bool:
        """警告ログが存在するかどうか"""
        return any(log.is_warning() for log in self.logs)
    
    def count_logs(self) -> int:
        """ログ総数を取得"""
        return len(self.logs)
    
    def __len__(self) -> int:
        return len(self.logs)
    
    def __iter__(self):
        return iter(self.logs)