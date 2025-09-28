"""
メインCLIアプリケーション

ドキュメントからMarkdownへの変換ツールの
メインエントリーポイントです。

主な機能:
- コマンドライン引数解析
- サブコマンド管理
- 設定システム統合
- ログシステム統合
- エラーハンドリング統合

サポートコマンド:
- convert: ドキュメント変換
- config: 設定管理
- version: バージョン情報
- help: ヘルプ表示

使用例:
  docmark convert input.docx output.md
  docmark convert --batch /path/to/docs /path/to/output
  docmark config show
  docmark config set parser.word.extract_images true
  docmark --verbose convert document.pdf

Author: AI Assistant
Created: 2025年9月28日
"""

import sys
import os
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging
import traceback

import click

# プロジェクトルートをパスに追加
sys.path.insert(0, str(Path(__file__).parent.parent))

from lib.config.config_manager import ConfigurationManager, ConfigProfile, ConfigurationResult
from lib.logging.logging_service import LoggingService, LogLevel, Logger
from lib.error.error_handler import ErrorHandlingService, ErrorSeverity, ErrorCategory
from lib.validation.file_validator import FileValidationService


# バージョン情報
__version__ = "1.0.0"
__author__ = "Document to Markdown Converter"


class CLIContext:
    """CLI実行コンテキスト"""
    
    def __init__(self):
        self.config_manager: Optional[ConfigurationManager] = None
        self.logging_service: Optional[LoggingService] = None
        self.error_service: Optional[ErrorHandlingService] = None
        self.validation_service: Optional[FileValidationService] = None
        self.logger: Optional[Logger] = None
        self.verbose = False
        self.quiet = False
        self.debug = False


# グローバルコンテキスト
cli_context = CLIContext()


def init_services(profile: ConfigProfile = ConfigProfile.PRODUCTION, 
                 verbose: bool = False, 
                 quiet: bool = False,
                 debug: bool = False):
    """サービスの初期化"""
    global cli_context
    
    # CLI設定の保存
    cli_context.verbose = verbose
    cli_context.quiet = quiet
    cli_context.debug = debug
    
    try:
        # 設定マネージャーの初期化
        cli_context.config_manager = ConfigurationManager(
            config_dir="config",
            profile=profile,
            auto_reload=False
        )
        
        # 設定の読み込み
        config_result = cli_context.config_manager.load_configuration()
        if not config_result.success:
            click.echo("Warning: 設定の読み込みに問題があります", err=True)
            for error in config_result.errors:
                click.echo(f"  - {error}", err=True)
        
        # ログサービスの初期化
        cli_context.logging_service = LoggingService()
        
        # ログレベルの決定
        if debug:
            log_level = LogLevel.DEBUG
        elif verbose:
            log_level = LogLevel.INFO
        elif quiet:
            log_level = LogLevel.ERROR
        else:
            log_level = LogLevel.WARNING
        
        # コンソールロガーの作成
        cli_context.logger = cli_context.logging_service.create_console_logger(
            name="docmark.cli",
            level=log_level,
            colored=not quiet
        )
        
        # エラーハンドリングサービスの初期化
        cli_context.error_service = ErrorHandlingService()
        cli_context.error_service.set_debug_mode(debug)
        
        # ファイル検証サービスの初期化
        cli_context.validation_service = FileValidationService()
        
        cli_context.logger.info(f"Services initialized (profile: {profile.value})")
        
    except Exception as e:
        click.echo(f"Error: サービスの初期化に失敗しました: {str(e)}", err=True)
        if debug:
            click.echo(traceback.format_exc(), err=True)
        sys.exit(1)


def cleanup_services():
    """サービスのクリーンアップ"""
    global cli_context
    
    try:
        if cli_context.logging_service:
            cli_context.logging_service.close_all()
        
        if cli_context.logger:
            cli_context.logger.info("Services cleaned up")
            
    except Exception as e:
        click.echo(f"Warning: サービスのクリーンアップに失敗: {str(e)}", err=True)


# Click グループ設定
@click.group(invoke_without_command=True)
@click.option('--version', '-v', is_flag=True, help='バージョン情報を表示')
@click.option('--verbose', is_flag=True, help='詳細な出力を表示')
@click.option('--quiet', '-q', is_flag=True, help='最小限の出力のみ表示')
@click.option('--debug', is_flag=True, help='デバッグ情報を表示')
@click.option('--profile', type=click.Choice(['development', 'testing', 'staging', 'production']), 
              default='production', help='設定プロファイル')
@click.option('--config-dir', type=click.Path(exists=False, file_okay=False, dir_okay=True),
              help='設定ディレクトリのパス')
@click.pass_context
def cli(ctx, version, verbose, quiet, debug, profile, config_dir):
    """
    Document to Markdown Converter
    
    Word、Excel、PowerPoint、PDFファイルをMarkdown形式に変換します。
    
    使用例:
      docmark convert input.docx output.md
      docmark convert --batch /docs /output
      docmark config show
    """
    # コンテキストオブジェクトの設定
    ctx.ensure_object(dict)
    
    # バージョン表示
    if version:
        click.echo(f"docmark version {__version__}")
        click.echo(f"Author: {__author__}")
        sys.exit(0)
    
    # 引数の検証
    if verbose and quiet:
        click.echo("Error: --verbose と --quiet は同時に指定できません", err=True)
        sys.exit(1)
    
    # プロファイルの変換
    profile_enum = {
        'development': ConfigProfile.DEVELOPMENT,
        'testing': ConfigProfile.TESTING,
        'staging': ConfigProfile.STAGING,
        'production': ConfigProfile.PRODUCTION
    }[profile]
    
    # 設定ディレクトリの設定
    if config_dir:
        # TODO: ConfigurationManagerに設定ディレクトリを渡す実装
        pass
    
    # サービスの初期化
    init_services(profile_enum, verbose, quiet, debug)
    
    # コンテキスト情報の保存
    ctx.obj['verbose'] = verbose
    ctx.obj['quiet'] = quiet
    ctx.obj['debug'] = debug
    ctx.obj['profile'] = profile
    
    # サブコマンドが指定されていない場合はヘルプを表示
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


# エラーハンドリング装飾子
def handle_cli_errors(func):
    """CLIエラーハンドリング装飾子"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except KeyboardInterrupt:
            if cli_context.logger:
                cli_context.logger.info("Operation cancelled by user")
            click.echo("\nOperation cancelled by user.", err=True)
            sys.exit(130)  # SIGINT exit code
        except click.ClickException as e:
            # Click例外はそのまま再発生
            raise
        except Exception as e:
            # その他の例外はエラーサービスで処理
            if cli_context.error_service:
                cli_context.error_service.handle_exception(
                    e, 
                    context={'command': func.__name__},
                    severity=ErrorSeverity.HIGH,
                    category=ErrorCategory.APPLICATION
                )
            
            if cli_context.debug:
                click.echo(traceback.format_exc(), err=True)
            else:
                click.echo(f"Error: {str(e)}", err=True)
            
            sys.exit(1)
        finally:
            cleanup_services()
    
    return wrapper


# サブコマンドのインポート（遅延インポート）
def load_commands():
    """サブコマンドの動的読み込み"""
    try:
        # convertコマンドの読み込み
        from .commands.convert import convert
        cli.add_command(convert)
        
        # configコマンドの読み込み
        from .commands.config import config
        cli.add_command(config)
        
        # 他のコマンドは後で追加
        
        if cli_context.logger:
            cli_context.logger.debug("Commands loaded successfully")
        
    except ImportError as e:
        if cli_context.logger:
            cli_context.logger.error(f"Failed to load commands: {e}")
        click.echo(f"Warning: コマンドの読み込みに失敗: {str(e)}", err=True)


# ヘルプコマンド
@cli.command()
@click.argument('command', required=False)
@click.pass_context
def help(ctx, command):
    """コマンドのヘルプを表示"""
    if command:
        cmd = cli.get_command(ctx, command)
        if cmd:
            click.echo(cmd.get_help(click.Context(cmd)))
        else:
            click.echo(f"Unknown command: {command}", err=True)
            sys.exit(1)
    else:
        click.echo(cli.get_help(ctx))


# バージョン情報コマンド
@cli.command()
def version():
    """詳細なバージョン情報を表示"""
    click.echo(f"docmark {__version__}")
    click.echo(f"Author: {__author__}")
    click.echo()
    
    # Python情報
    click.echo(f"Python: {sys.version}")
    
    # 依存関係情報
    dependencies = [
        'click', 'python-docx', 'openpyxl', 'python-pptx', 
        'PyPDF2', 'pillow', 'pyyaml'
    ]
    
    click.echo("\nDependencies:")
    for dep in dependencies:
        try:
            module = __import__(dep.replace('-', '_'))
            version_attr = getattr(module, '__version__', 'unknown')
            click.echo(f"  {dep}: {version_attr}")
        except ImportError:
            click.echo(f"  {dep}: not installed")
    
    # 設定情報
    if cli_context.config_manager:
        config_info = cli_context.config_manager.get_config_info()
        click.echo(f"\nConfiguration:")
        click.echo(f"  Profile: {config_info.get('profile')}")
        click.echo(f"  Config directory: {config_info.get('config_dir')}")
        click.echo(f"  Total configuration keys: {config_info.get('total_keys', 0)}")


# システム情報コマンド
@cli.command()
def info():
    """システム情報を表示"""
    click.echo("System Information:")
    click.echo(f"  Platform: {sys.platform}")
    click.echo(f"  Python executable: {sys.executable}")
    click.echo(f"  Working directory: {os.getcwd()}")
    
    # 環境変数（DOCMARK_*）
    env_vars = {k: v for k, v in os.environ.items() if k.startswith('DOCMARK_')}
    if env_vars:
        click.echo("\nEnvironment variables:")
        for key, value in env_vars.items():
            # 機密情報のマスク
            if 'password' in key.lower() or 'secret' in key.lower() or 'token' in key.lower():
                value = '*' * len(value)
            click.echo(f"  {key}: {value}")
    
    # サービス状態
    click.echo("\nService status:")
    click.echo(f"  Configuration: {'✓' if cli_context.config_manager else '✗'}")
    click.echo(f"  Logging: {'✓' if cli_context.logging_service else '✗'}")
    click.echo(f"  Error handling: {'✓' if cli_context.error_service else '✗'}")
    click.echo(f"  File validation: {'✓' if cli_context.validation_service else '✗'}")


# 設定診断コマンド
@cli.command()
def doctor():
    """システムの健全性をチェック"""
    click.echo("Running system diagnostics...")
    
    issues = []
    
    # 必要なディレクトリの確認
    required_dirs = ['config', 'logs', 'output']
    for dir_name in required_dirs:
        if not Path(dir_name).exists():
            issues.append(f"Missing directory: {dir_name}")
    
    # 必要なPythonパッケージの確認
    required_packages = ['click', 'python-docx', 'openpyxl', 'python-pptx']
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            issues.append(f"Missing package: {package}")
    
    # 設定の検証
    if cli_context.config_manager:
        validation_errors = cli_context.config_manager.validate_configuration()
        for error in validation_errors:
            issues.append(f"Configuration error: {error}")
    
    # 結果の表示
    if issues:
        click.echo("\nIssues found:")
        for issue in issues:
            click.echo(f"  ✗ {issue}")
        click.echo(f"\nFound {len(issues)} issue(s)")
        sys.exit(1)
    else:
        click.echo("  ✓ All checks passed!")
        click.echo("\nSystem is ready!")


def main():
    """メインエントリーポイント"""
    try:
        # コマンドの読み込み
        load_commands()
        
        # CLIの実行
        cli()
        
    except Exception as e:
        click.echo(f"Fatal error: {str(e)}", err=True)
        sys.exit(1)
    finally:
        cleanup_services()


if __name__ == '__main__':
    main()