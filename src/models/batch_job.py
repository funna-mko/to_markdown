"""
バッチジョブモデル
複数ファイル処理ジョブを管理するモデル
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, Any, List, Optional
import uuid
import glob


class JobStatus(Enum):
    """バッチジョブの状態"""
    PENDING = "PENDING"       # 待機中
    RUNNING = "RUNNING"       # 実行中
    COMPLETED = "COMPLETED"   # 完了
    FAILED = "FAILED"         # 失敗


class BatchJobError(Exception):
    """バッチジョブ関連のエラー"""
    pass


@dataclass
class ProgressInfo:
    """進捗情報"""
    total_files: int = 0           # 総ファイル数
    processed_files: int = 0       # 処理済みファイル数
    failed_files: int = 0          # 失敗ファイル数
    skipped_files: int = 0         # スキップファイル数
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式への変換"""
        return {
            'total_files': self.total_files,
            'processed_files': self.processed_files,
            'failed_files': self.failed_files,
            'skipped_files': self.skipped_files
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ProgressInfo':
        """辞書からの復元"""
        return cls(
            total_files=data.get('total_files', 0),
            processed_files=data.get('processed_files', 0),
            failed_files=data.get('failed_files', 0),
            skipped_files=data.get('skipped_files', 0)
        )
    
    def get_completion_rate(self) -> float:
        """完了率を取得（0.0-100.0）"""
        if self.total_files == 0:
            return 0.0
        return (self.processed_files / self.total_files) * 100
    
    def get_failure_rate(self) -> float:
        """失敗率を取得（0.0-100.0）"""
        if self.total_files == 0:
            return 0.0
        return (self.failed_files / self.total_files) * 100
    
    def get_skip_rate(self) -> float:
        """スキップ率を取得（0.0-100.0）"""
        if self.total_files == 0:
            return 0.0
        return (self.skipped_files / self.total_files) * 100
    
    def add_processed(self, count: int = 1) -> None:
        """処理済みファイル数を追加"""
        self.processed_files += count
    
    def add_failed(self, count: int = 1) -> None:
        """失敗ファイル数を追加"""
        self.failed_files += count
    
    def add_skipped(self, count: int = 1) -> None:
        """スキップファイル数を追加"""
        self.skipped_files += count
    
    def set_total(self, count: int) -> None:
        """総ファイル数を設定"""
        self.total_files = count
    
    def get_remaining_files(self) -> int:
        """残りファイル数を取得"""
        return self.total_files - self.processed_files - self.failed_files - self.skipped_files
    
    def is_completed(self) -> bool:
        """すべてのファイルが処理済みかどうか"""
        return self.get_remaining_files() == 0
    
    def reset(self) -> None:
        """進捗情報をリセット"""
        self.processed_files = 0
        self.failed_files = 0
        self.skipped_files = 0


@dataclass
class BatchJob:
    """
    複数ファイル処理ジョブを管理するモデル
    
    入力パターンに基づいてファイルを収集し、
    バッチ処理の進捗と結果を管理する
    """
    job_id: str                                    # ジョブ識別子
    input_pattern: str                             # 入力パターン
    file_list: List[str] = field(default_factory=list)  # 処理対象ファイル
    output_directory: str = "output"               # 出力ディレクトリ
    started_at: Optional[datetime] = None          # 開始日時
    completed_at: Optional[datetime] = None        # 完了日時
    status: JobStatus = JobStatus.PENDING          # ジョブ状態
    progress: ProgressInfo = field(default_factory=ProgressInfo)  # 進捗情報
    
    def __post_init__(self):
        """初期化後の処理"""
        self._validate_job()
        if not self.file_list:
            self._collect_files()
    
    def _validate_job(self) -> None:
        """ジョブ情報の検証"""
        if not self.job_id:
            raise BatchJobError("ジョブIDは必須です")
        
        # 入力パターンまたはファイルリストのどちらかが必要
        if not self.input_pattern and not self.file_list:
            raise BatchJobError("入力パターンまたはファイルリストが必要です")
        
        if not self.output_directory:
            raise BatchJobError("出力ディレクトリは必須です")
        
        if not isinstance(self.status, JobStatus):
            raise BatchJobError(f"無効なジョブ状態: {self.status}")
    
    def _collect_files(self) -> None:
        """入力パターンに基づいてファイルを収集"""
        try:
            # globパターンでファイルを検索
            matched_files = glob.glob(self.input_pattern, recursive=True)
            
            # パスを正規化して重複を除去
            normalized_files = []
            for file_path in matched_files:
                path_obj = Path(file_path)
                if path_obj.is_file():
                    normalized_files.append(str(path_obj.resolve()))
            
            self.file_list = list(set(normalized_files))  # 重複除去
            self.progress.set_total(len(self.file_list))
            
        except Exception as e:
            raise BatchJobError(f"ファイル収集エラー: {e}")
    
    def add_file(self, file_path: str) -> None:
        """ファイルを手動で追加"""
        file_path_normalized = str(Path(file_path).resolve())
        if file_path_normalized not in self.file_list:
            self.file_list.append(file_path_normalized)
            self.progress.set_total(len(self.file_list))
    
    def remove_file(self, file_path: str) -> bool:
        """ファイルを削除"""
        file_path_normalized = str(Path(file_path).resolve())
        if file_path_normalized in self.file_list:
            self.file_list.remove(file_path_normalized)
            self.progress.set_total(len(self.file_list))
            return True
        return False
    
    def start(self) -> None:
        """ジョブを開始"""
        if self.status != JobStatus.PENDING:
            raise BatchJobError(f"ジョブは既に開始されています（状態: {self.status.value}）")
        
        self.status = JobStatus.RUNNING
        self.started_at = datetime.now()
        self.progress.reset()  # 進捗をリセット
        self.progress.set_total(len(self.file_list))
    
    def complete(self) -> None:
        """ジョブを完了"""
        if self.status != JobStatus.RUNNING:
            raise BatchJobError(f"実行中ではないジョブは完了できません（状態: {self.status.value}）")
        
        self.status = JobStatus.COMPLETED
        self.completed_at = datetime.now()
    
    def fail(self) -> None:
        """ジョブを失敗状態にする"""
        if self.status not in [JobStatus.PENDING, JobStatus.RUNNING]:
            raise BatchJobError(f"ジョブは既に終了しています（状態: {self.status.value}）")
        
        self.status = JobStatus.FAILED
        self.completed_at = datetime.now()
    
    def reset(self) -> None:
        """ジョブをリセット"""
        self.status = JobStatus.PENDING
        self.started_at = None
        self.completed_at = None
        self.progress.reset()
        self.progress.set_total(len(self.file_list))
    
    def is_running(self) -> bool:
        """実行中かどうか"""
        return self.status == JobStatus.RUNNING
    
    def is_completed(self) -> bool:
        """完了しているかどうか"""
        return self.status == JobStatus.COMPLETED
    
    def is_failed(self) -> bool:
        """失敗しているかどうか"""
        return self.status == JobStatus.FAILED
    
    def is_finished(self) -> bool:
        """終了しているかどうか（完了または失敗）"""
        return self.status in [JobStatus.COMPLETED, JobStatus.FAILED]
    
    def get_duration(self) -> Optional[timedelta]:
        """実行時間を取得"""
        if self.started_at is None:
            return None
        
        end_time = self.completed_at or datetime.now()
        return end_time - self.started_at
    
    def get_duration_seconds(self) -> float:
        """実行時間を秒単位で取得"""
        duration = self.get_duration()
        return duration.total_seconds() if duration else 0.0
    
    def get_estimated_completion_time(self) -> Optional[datetime]:
        """完了予想時刻を取得"""
        if not self.is_running() or self.progress.processed_files == 0:
            return None
        
        elapsed_time = self.get_duration_seconds()
        avg_time_per_file = elapsed_time / self.progress.processed_files
        remaining_files = self.progress.get_remaining_files()
        
        if remaining_files > 0:
            estimated_seconds = remaining_files * avg_time_per_file
            return datetime.now() + timedelta(seconds=estimated_seconds)
        
        return datetime.now()  # 完了間近
    
    def get_processing_speed(self) -> float:
        """処理速度を取得（ファイル/秒）"""
        duration_seconds = self.get_duration_seconds()
        if duration_seconds == 0:
            return 0.0
        
        return self.progress.processed_files / duration_seconds
    
    def mark_file_processed(self, file_path: str) -> None:
        """ファイルを処理済みとしてマーク"""
        self.progress.add_processed()
    
    def mark_file_failed(self, file_path: str) -> None:
        """ファイルを失敗としてマーク"""
        self.progress.add_failed()
    
    def mark_file_skipped(self, file_path: str) -> None:
        """ファイルをスキップとしてマーク"""
        self.progress.add_skipped()
    
    def get_output_path(self, input_file_path: str) -> str:
        """入力ファイルパスから出力パスを生成"""
        input_path = Path(input_file_path)
        output_filename = input_path.stem + '.md'
        return str(Path(self.output_directory) / output_filename)
    
    def create_output_directory(self) -> None:
        """出力ディレクトリを作成"""
        Path(self.output_directory).mkdir(parents=True, exist_ok=True)
    
    def get_file_count(self) -> int:
        """ファイル総数を取得"""
        return len(self.file_list)
    
    def get_next_file(self) -> Optional[str]:
        """次に処理すべきファイルを取得（簡易実装）"""
        if self.progress.processed_files + self.progress.failed_files + self.progress.skipped_files < len(self.file_list):
            index = self.progress.processed_files + self.progress.failed_files + self.progress.skipped_files
            return self.file_list[index]
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式への変換"""
        return {
            'job_id': self.job_id,
            'input_pattern': self.input_pattern,
            'file_list': self.file_list.copy(),
            'output_directory': self.output_directory,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'status': self.status.value,
            'progress': self.progress.to_dict(),
            'duration_seconds': self.get_duration_seconds(),
            'file_count': self.get_file_count()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BatchJob':
        """辞書からの復元"""
        started_at = None
        if data.get('started_at'):
            started_at = datetime.fromisoformat(data['started_at'])
        
        completed_at = None
        if data.get('completed_at'):
            completed_at = datetime.fromisoformat(data['completed_at'])
        
        status = JobStatus(data['status'])
        progress = ProgressInfo.from_dict(data.get('progress', {}))
        
        return cls(
            job_id=data['job_id'],
            input_pattern=data['input_pattern'],
            file_list=data.get('file_list', []),
            output_directory=data.get('output_directory', 'output'),
            started_at=started_at,
            completed_at=completed_at,
            status=status,
            progress=progress
        )
    
    @classmethod
    def create_from_pattern(cls, input_pattern: str, 
                          output_directory: str = "output") -> 'BatchJob':
        """入力パターンからバッチジョブを作成"""
        job_id = str(uuid.uuid4())
        return cls(
            job_id=job_id,
            input_pattern=input_pattern,
            output_directory=output_directory
        )
    
    @classmethod
    def create_from_file_list(cls, file_list: List[str], 
                            output_directory: str = "output") -> 'BatchJob':
        """ファイルリストからバッチジョブを作成"""
        job_id = str(uuid.uuid4())
        return cls(
            job_id=job_id,
            input_pattern="",  # パターンは空
            file_list=file_list,
            output_directory=output_directory
        )
    
    def save_state(self, state_file_path: str) -> None:
        """ジョブ状態をファイルに保存"""
        import json
        
        state_path = Path(state_file_path)
        state_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            with open(state_path, 'w', encoding='utf-8') as f:
                json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
        except Exception as e:
            raise BatchJobError(f"状態保存エラー: {e}")
    
    @classmethod
    def load_state(cls, state_file_path: str) -> 'BatchJob':
        """ファイルからジョブ状態を読み込み"""
        import json
        
        state_path = Path(state_file_path)
        if not state_path.exists():
            raise BatchJobError(f"状態ファイルが見つかりません: {state_file_path}")
        
        try:
            with open(state_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return cls.from_dict(data)
        except Exception as e:
            raise BatchJobError(f"状態読み込みエラー: {e}")
    
    def __str__(self) -> str:
        """文字列表現"""
        return f"BatchJob({self.job_id}, {self.status.value}, {self.get_file_count()} files)"
    
    def __repr__(self) -> str:
        """開発者向け文字列表現"""
        return (f"BatchJob(job_id='{self.job_id}', "
                f"status={self.status.value}, "
                f"file_count={self.get_file_count()}, "
                f"processed={self.progress.processed_files}, "
                f"failed={self.progress.failed_files})")