"""
設定情報モデル
システム動作設定を管理するモデル
"""
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Any, List, Optional
import json

try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False


class ConfigSettingsError(Exception):
    """設定情報関連のエラー"""
    pass


@dataclass
class ConfigSettings:
    """
    システム動作設定を管理するモデル
    
    ログ出力、処理時間制限、ファイルサイズ制限、
    出力形式オプションなどの設定を管理する
    """
    config_file_path: str                                           # 設定ファイルパス
    log_output_destination: str = "stdout"                          # ログ出力先
    max_processing_time: int = 30                                   # 最大処理時間（秒）
    max_file_size: int = 512000                                     # 最大ファイルサイズ（バイト）
    output_format_options: Dict[str, Any] = field(default_factory=dict)  # 出力形式オプション
    enabled_file_types: List[str] = field(default_factory=list)     # 有効ファイル形式
    
    def __post_init__(self):
        """初期化後の処理"""
        self._set_defaults()
        self._validate_settings()
    
    def _set_defaults(self) -> None:
        """デフォルト値の設定"""
        if not self.enabled_file_types:
            self.enabled_file_types = ["docx", "doc", "xlsx", "xls", "pptx", "ppt", "pdf"]
        
        if not self.output_format_options:
            self.output_format_options = {
                'include_frontmatter': True,
                'include_toc': False,
                'preserve_formatting': True,
                'convert_tables': True,
                'convert_images': True,
                'convert_charts_to_mermaid': True,
                'skip_empty_elements': True,
                'markdown_dialect': 'github',
                'image_output_dir': 'images',
                'backup_original': False,
                'output_encoding': 'utf-8'
            }
    
    def _validate_settings(self) -> None:
        """設定値の検証"""
        if not self.config_file_path:
            raise ConfigSettingsError("設定ファイルパスは必須です")
        
        if self.max_processing_time <= 0:
            raise ConfigSettingsError("最大処理時間は正の数である必要があります")
        
        if self.max_file_size <= 0:
            raise ConfigSettingsError("最大ファイルサイズは正の数である必要があります")
        
        # ログ出力先の検証
        valid_log_destinations = ["stdout", "stderr", "file", "both"]
        if self.log_output_destination not in valid_log_destinations:
            if not (self.log_output_destination.startswith("file://") or 
                   Path(self.log_output_destination).suffix in ['.log', '.txt']):
                raise ConfigSettingsError(f"無効なログ出力先: {self.log_output_destination}")
        
        # ファイル形式の検証
        valid_file_types = {"docx", "doc", "xlsx", "xls", "pptx", "ppt", "pdf"}
        invalid_types = set(self.enabled_file_types) - valid_file_types
        if invalid_types:
            raise ConfigSettingsError(f"サポートされていないファイル形式: {invalid_types}")
    
    def get_max_file_size_mb(self) -> float:
        """最大ファイルサイズをMB単位で取得"""
        return self.max_file_size / (1024 * 1024)
    
    def set_max_file_size_mb(self, size_mb: float) -> None:
        """最大ファイルサイズをMB単位で設定"""
        self.max_file_size = int(size_mb * 1024 * 1024)
    
    def is_file_type_enabled(self, file_type: str) -> bool:
        """ファイル形式が有効かどうか"""
        return file_type.lower() in [ft.lower() for ft in self.enabled_file_types]
    
    def enable_file_type(self, file_type: str) -> None:
        """ファイル形式を有効にする"""
        file_type_lower = file_type.lower()
        if file_type_lower not in [ft.lower() for ft in self.enabled_file_types]:
            self.enabled_file_types.append(file_type)
    
    def disable_file_type(self, file_type: str) -> None:
        """ファイル形式を無効にする"""
        self.enabled_file_types = [ft for ft in self.enabled_file_types 
                                  if ft.lower() != file_type.lower()]
    
    def get_output_option(self, key: str, default: Any = None) -> Any:
        """出力形式オプションを取得"""
        return self.output_format_options.get(key, default)
    
    def set_output_option(self, key: str, value: Any) -> None:
        """出力形式オプションを設定"""
        self.output_format_options[key] = value
    
    def update_output_options(self, **options) -> None:
        """出力形式オプションを一括更新"""
        self.output_format_options.update(options)
    
    def is_logging_to_file(self) -> bool:
        """ファイルにログ出力するかどうか"""
        return (self.log_output_destination == "file" or 
                self.log_output_destination == "both" or
                self.log_output_destination.startswith("file://") or
                Path(self.log_output_destination).suffix in ['.log', '.txt'])
    
    def get_log_file_path(self) -> Optional[str]:
        """ログファイルパスを取得"""
        if self.log_output_destination.startswith("file://"):
            return self.log_output_destination[7:]  # "file://" を除去
        elif Path(self.log_output_destination).suffix in ['.log', '.txt']:
            return self.log_output_destination
        else:
            return None
    
    def save(self, file_path: Optional[str] = None) -> None:
        """設定をファイルに保存"""
        save_path = file_path or self.config_file_path
        save_path_obj = Path(save_path)
        
        # ディレクトリを作成
        save_path_obj.parent.mkdir(parents=True, exist_ok=True)
        
        config_data = self.to_dict()
        
        try:
            if save_path_obj.suffix.lower() == '.json' or not YAML_AVAILABLE:
                # JSON形式で保存
                with open(save_path_obj, 'w', encoding='utf-8') as f:
                    json.dump(config_data, f, ensure_ascii=False, indent=2)
            else:
                # YAML形式で保存（デフォルト）
                with open(save_path_obj, 'w', encoding='utf-8') as f:
                    yaml.dump(config_data, f, 
                            default_flow_style=False, 
                            allow_unicode=True,
                            sort_keys=False)
        except Exception as e:
            raise ConfigSettingsError(f"設定ファイル保存エラー: {e}")
    
    @classmethod
    def load(cls, file_path: str) -> 'ConfigSettings':
        """設定をファイルから読み込み"""
        file_path_obj = Path(file_path)
        
        if not file_path_obj.exists():
            raise ConfigSettingsError(f"設定ファイルが見つかりません: {file_path}")
        
        try:
            with open(file_path_obj, 'r', encoding='utf-8') as f:
                if file_path_obj.suffix.lower() == '.json' or not YAML_AVAILABLE:
                    config_data = json.load(f)
                else:
                    config_data = yaml.safe_load(f)
            
            return cls.from_dict(config_data, file_path)
            
        except Exception as e:
            raise ConfigSettingsError(f"設定ファイル読み込みエラー: {e}")
    
    @classmethod
    def create_default(cls, config_file_path: str = "config.yaml") -> 'ConfigSettings':
        """デフォルト設定を作成"""
        return cls(config_file_path=config_file_path)
    
    @classmethod
    def create_development_config(cls, config_file_path: str = "config_dev.yaml") -> 'ConfigSettings':
        """開発用設定を作成"""
        config = cls(config_file_path=config_file_path)
        config.log_output_destination = "stdout"
        config.max_processing_time = 60  # 開発時は長めに設定
        config.update_output_options(
            include_frontmatter=True,
            include_toc=True,
            preserve_formatting=True,
            backup_original=True
        )
        return config
    
    @classmethod
    def create_production_config(cls, config_file_path: str = "config_prod.yaml") -> 'ConfigSettings':
        """本番用設定を作成"""
        config = cls(config_file_path=config_file_path)
        config.log_output_destination = "file://logs/converter.log"
        config.max_processing_time = 30
        config.max_file_size = 1024000  # 1MB
        config.update_output_options(
            include_frontmatter=False,
            include_toc=False,
            backup_original=False,
            skip_empty_elements=True
        )
        return config
    
    def to_dict(self) -> Dict[str, Any]:
        """辞書形式への変換"""
        return {
            'config_file_path': self.config_file_path,
            'log_output_destination': self.log_output_destination,
            'max_processing_time': self.max_processing_time,
            'max_file_size': self.max_file_size,
            'output_format_options': self.output_format_options.copy(),
            'enabled_file_types': self.enabled_file_types.copy()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any], config_file_path: Optional[str] = None) -> 'ConfigSettings':
        """辞書からの復元"""
        file_path = config_file_path or data.get('config_file_path', 'config.yaml')
        
        return cls(
            config_file_path=file_path,
            log_output_destination=data.get('log_output_destination', 'stdout'),
            max_processing_time=data.get('max_processing_time', 30),
            max_file_size=data.get('max_file_size', 512000),
            output_format_options=data.get('output_format_options', {}),
            enabled_file_types=data.get('enabled_file_types', [])
        )
    
    def create_backup(self, backup_suffix: str = '.bak') -> str:
        """設定ファイルのバックアップを作成"""
        backup_path = self.config_file_path + backup_suffix
        
        if Path(self.config_file_path).exists():
            try:
                import shutil
                shutil.copy2(self.config_file_path, backup_path)
                return backup_path
            except Exception as e:
                raise ConfigSettingsError(f"バックアップ作成エラー: {e}")
        else:
            raise ConfigSettingsError("元の設定ファイルが存在しません")
    
    def restore_from_backup(self, backup_path: str) -> None:
        """バックアップから設定を復元"""
        if not Path(backup_path).exists():
            raise ConfigSettingsError(f"バックアップファイルが見つかりません: {backup_path}")
        
        try:
            import shutil
            shutil.copy2(backup_path, self.config_file_path)
            
            # 設定を再読み込み
            restored_config = self.load(self.config_file_path)
            self.__dict__.update(restored_config.__dict__)
            
        except Exception as e:
            raise ConfigSettingsError(f"復元エラー: {e}")
    
    def validate_file_access(self, file_path: str) -> bool:
        """ファイルアクセス可能性を検証"""
        try:
            file_path_obj = Path(file_path)
            
            # ファイルサイズチェック
            if file_path_obj.exists():
                file_size = file_path_obj.stat().st_size
                if file_size > self.max_file_size:
                    return False
            
            # ファイル形式チェック
            file_extension = file_path_obj.suffix.lstrip('.').lower()
            if not self.is_file_type_enabled(file_extension):
                return False
            
            return True
            
        except Exception:
            return False
    
    def get_timeout_seconds(self) -> int:
        """タイムアウト秒数を取得"""
        return self.max_processing_time
    
    def is_debug_mode(self) -> bool:
        """デバッグモードかどうか"""
        return self.get_output_option('debug_mode', False)
    
    def enable_debug_mode(self) -> None:
        """デバッグモードを有効にする"""
        self.set_output_option('debug_mode', True)
        if self.log_output_destination == "file":
            self.log_output_destination = "stdout"
    
    def disable_debug_mode(self) -> None:
        """デバッグモードを無効にする"""
        self.set_output_option('debug_mode', False)
    
    def __str__(self) -> str:
        """文字列表現"""
        return f"ConfigSettings({Path(self.config_file_path).name})"
    
    def __repr__(self) -> str:
        """開発者向け文字列表現"""
        return (f"ConfigSettings(config_file_path='{self.config_file_path}', "
                f"max_processing_time={self.max_processing_time}, "
                f"max_file_size={self.max_file_size}, "
                f"enabled_file_types={len(self.enabled_file_types)})")