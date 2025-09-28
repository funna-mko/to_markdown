"""
Output Formatter - CLI出力フォーマッター

コマンドライン出力の統一的な整形とスタイリングを提供します。

主な機能:
- カラー出力（情報、成功、警告、エラー）
- 進捗バー表示
- テーブル形式出力
- ログレベル別出力制御
- 非対話モード対応

出力レベル:
- DEBUG: 詳細な開発情報
- INFO: 一般情報
- SUCCESS: 成功メッセージ
- WARNING: 警告メッセージ  
- ERROR: エラーメッセージ

進捗表示:
- バッチ処理進捗バー
- ファイル単位進捗表示
- パーセンテージ表示
- 残り時間推定

Author: AI Assistant
Created: 2025年9月28日
"""

import os
import sys
import time
from typing import List, Dict, Optional, Any, Union
from datetime import datetime, timedelta
from pathlib import Path
import threading

import click


class OutputLevel:
    """出力レベル定数"""
    DEBUG = 0
    INFO = 1
    SUCCESS = 2
    WARNING = 3
    ERROR = 4


class OutputFormatter:
    """
    CLI出力フォーマッター
    
    統一的な出力スタイリングとレベル制御を提供します。
    """
    
    def __init__(self, 
                 verbose: bool = False,
                 quiet: bool = False, 
                 colored: bool = True,
                 log_level: int = OutputLevel.INFO):
        """
        初期化
        
        Args:
            verbose: 詳細出力モード
            quiet: 静寂モード（エラーのみ）
            colored: カラー出力有効
            log_level: 出力レベル閾値
        """
        self.verbose = verbose
        self.quiet = quiet
        self.colored = colored and not os.environ.get('NO_COLOR')
        self.log_level = log_level
        self._lock = threading.Lock()
        
        # 統計情報
        self.message_counts = {
            'debug': 0,
            'info': 0,
            'success': 0,
            'warning': 0,
            'error': 0
        }
    
    def _should_output(self, level: int) -> bool:
        """出力すべきかの判定"""
        if self.quiet and level < OutputLevel.ERROR:
            return False
        
        if level < self.log_level:
            return False
            
        return True
    
    def _format_message(self, message: str, level: int, 
                       prefix: str = "", color: Optional[str] = None) -> str:
        """メッセージの整形"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        # プレフィックスの追加
        if prefix:
            formatted_message = f"{prefix} {message}"
        else:
            formatted_message = message
        
        # タイムスタンプの追加（DEBUGレベル時）
        if self.verbose and level == OutputLevel.DEBUG:
            formatted_message = f"[{timestamp}] {formatted_message}"
        
        # カラーの適用
        if self.colored and color:
            formatted_message = click.style(formatted_message, fg=color)
        
        return formatted_message
    
    def debug(self, message: str):
        """デバッグメッセージ"""
        with self._lock:
            self.message_counts['debug'] += 1
            
            if not self._should_output(OutputLevel.DEBUG):
                return
                
            formatted = self._format_message(
                message, OutputLevel.DEBUG, "🔍", "cyan"
            )
            click.echo(formatted)
    
    def info(self, message: str):
        """情報メッセージ"""
        with self._lock:
            self.message_counts['info'] += 1
            
            if not self._should_output(OutputLevel.INFO):
                return
                
            formatted = self._format_message(
                message, OutputLevel.INFO, "ℹ️", "blue"
            )
            click.echo(formatted)
    
    def success(self, message: str):
        """成功メッセージ"""
        with self._lock:
            self.message_counts['success'] += 1
            
            if not self._should_output(OutputLevel.SUCCESS):
                return
                
            formatted = self._format_message(
                message, OutputLevel.SUCCESS, "✅", "green"
            )
            click.echo(formatted)
    
    def warning(self, message: str):
        """警告メッセージ"""
        with self._lock:
            self.message_counts['warning'] += 1
            
            if not self._should_output(OutputLevel.WARNING):
                return
                
            formatted = self._format_message(
                message, OutputLevel.WARNING, "⚠️", "yellow"
            )
            click.echo(formatted)
    
    def error(self, message: str):
        """エラーメッセージ"""
        with self._lock:
            self.message_counts['error'] += 1
            
            if not self._should_output(OutputLevel.ERROR):
                return
                
            formatted = self._format_message(
                message, OutputLevel.ERROR, "❌", "red"
            )
            click.echo(formatted, err=True)
    
    def print_table(self, headers: List[str], rows: List[List[str]], 
                   title: Optional[str] = None):
        """テーブル形式出力"""
        if not self._should_output(OutputLevel.INFO):
            return
        
        with self._lock:
            # タイトル
            if title:
                click.echo(f"\n{title}")
                click.echo("=" * len(title))
            
            if not rows:
                click.echo("(データなし)")
                return
            
            # 列幅の計算
            col_widths = []
            for i in range(len(headers)):
                max_width = len(headers[i])
                for row in rows:
                    if i < len(row):
                        max_width = max(max_width, len(str(row[i])))
                col_widths.append(max_width + 2)  # パディング
            
            # ヘッダー行
            header_line = "|"
            separator_line = "|"
            for i, header in enumerate(headers):
                header_line += f" {header:<{col_widths[i]-1}}|"
                separator_line += "-" * col_widths[i] + "|"
            
            if self.colored:
                header_line = click.style(header_line, bold=True)
            
            click.echo(header_line)
            click.echo(separator_line)
            
            # データ行
            for row in rows:
                data_line = "|"
                for i in range(len(headers)):
                    value = str(row[i]) if i < len(row) else ""
                    data_line += f" {value:<{col_widths[i]-1}}|"
                click.echo(data_line)
            
            click.echo("")
    
    def print_key_value(self, data: Dict[str, Any], title: Optional[str] = None):
        """キー・値ペア形式出力"""
        if not self._should_output(OutputLevel.INFO):
            return
        
        with self._lock:
            if title:
                click.echo(f"\n{title}")
                click.echo("-" * len(title))
            
            if not data:
                click.echo("(データなし)")
                return
            
            # キー名の最大長を計算
            max_key_len = max(len(str(key)) for key in data.keys()) if data else 0
            max_key_len = max(max_key_len, 10)  # 最小幅
            
            for key, value in data.items():
                key_str = str(key)
                value_str = str(value)
                
                # 長い値の場合は折り返し
                if len(value_str) > 60:
                    value_str = value_str[:57] + "..."
                
                line = f"  {key_str:<{max_key_len}} : {value_str}"
                
                if self.colored:
                    # キー部分をボールド
                    key_part = click.style(f"  {key_str:<{max_key_len}}", bold=True)
                    line = f"{key_part} : {value_str}"
                
                click.echo(line)
            
            click.echo("")
    
    def print_banner(self, title: str, subtitle: Optional[str] = None):
        """バナー出力"""
        if not self._should_output(OutputLevel.INFO):
            return
        
        with self._lock:
            # バナーの作成
            banner_width = max(len(title) + 4, 50)
            border = "=" * banner_width
            
            if self.colored:
                border = click.style(border, fg="cyan", bold=True)
                title = click.style(f"  {title}  ", fg="cyan", bold=True)
                if subtitle:
                    subtitle = click.style(f"  {subtitle}  ", fg="cyan")
            
            click.echo(f"\n{border}")
            click.echo(title.center(banner_width))
            
            if subtitle:
                click.echo(subtitle.center(banner_width))
            
            click.echo(f"{border}\n")
    
    def print_summary(self):
        """メッセージ統計サマリー"""
        if not self._should_output(OutputLevel.INFO):
            return
        
        with self._lock:
            total = sum(self.message_counts.values())
            if total == 0:
                return
            
            click.echo("\n--- メッセージ統計 ---")
            
            for level, count in self.message_counts.items():
                if count > 0:
                    color = {
                        'debug': 'cyan',
                        'info': 'blue', 
                        'success': 'green',
                        'warning': 'yellow',
                        'error': 'red'
                    }.get(level, 'white')
                    
                    line = f"{level.capitalize()}: {count}"
                    if self.colored:
                        line = click.style(line, fg=color)
                    
                    click.echo(f"  {line}")
            
            click.echo(f"  合計: {total}")
            click.echo("")


class ProgressReporter:
    """
    進捗レポーター
    
    バッチ処理やファイル処理の進捗を表示します。
    """
    
    def __init__(self, formatter: OutputFormatter):
        """
        初期化
        
        Args:
            formatter: 出力フォーマッター
        """
        self.formatter = formatter
        self.total_items = 0
        self.current_item = 0
        self.start_time = None
        self.last_update = None
        self._lock = threading.Lock()
        
        # 進捗情報
        self.current_task = ""
        self.completed_items = 0
        self.failed_items = 0
        
    def start_batch(self, total_items: int, task_name: str = "処理"):
        """バッチ処理開始"""
        with self._lock:
            self.total_items = total_items
            self.current_item = 0
            self.completed_items = 0
            self.failed_items = 0
            self.start_time = time.time()
            self.last_update = self.start_time
            
            self.formatter.info(f"{task_name}開始: {total_items}項目")
    
    def update(self, current: int, message: str = "", success: bool = True):
        """進捗更新"""
        with self._lock:
            self.current_item = current
            
            if success:
                self.completed_items += 1
            else:
                self.failed_items += 1
            
            # 進捗の計算
            if self.total_items > 0:
                progress_percent = (current / self.total_items) * 100
                
                # 残り時間の推定
                elapsed_time = time.time() - self.start_time if self.start_time else 0
                if current > 0 and elapsed_time > 0:
                    items_per_second = current / elapsed_time
                    remaining_items = self.total_items - current
                    estimated_remaining = remaining_items / items_per_second if items_per_second > 0 else 0
                    eta_str = f", 残り約{estimated_remaining:.0f}秒" if estimated_remaining > 0 else ""
                else:
                    eta_str = ""
                
                # 進捗バーの作成
                bar_length = 30
                filled_length = int(bar_length * current // self.total_items)
                bar = "█" * filled_length + "-" * (bar_length - filled_length)
                
                # 進捗メッセージ
                progress_msg = f"[{current}/{self.total_items}] |{bar}| {progress_percent:.1f}%{eta_str}"
                
                if message:
                    progress_msg += f" - {message}"
                
                # 色付け
                if self.formatter.colored:
                    if success:
                        progress_msg = click.style(progress_msg, fg="green")
                    else:
                        progress_msg = click.style(progress_msg, fg="red")
                
                # 進捗表示（上書き表示）
                if not self.formatter.quiet:
                    click.echo(f"\r{progress_msg}", nl=False)
                    sys.stdout.flush()
                
                self.last_update = time.time()
    
    def finish(self, task_name: str = "処理"):
        """バッチ処理完了"""
        with self._lock:
            if not self.formatter.quiet:
                click.echo("")  # 改行
            
            # 完了サマリー
            elapsed_time = time.time() - self.start_time if self.start_time else 0
            elapsed_str = f"{elapsed_time:.2f}秒"
            
            summary_msg = f"{task_name}完了: "
            summary_msg += f"成功 {self.completed_items}件"
            
            if self.failed_items > 0:
                summary_msg += f", 失敗 {self.failed_items}件"
            
            summary_msg += f" ({elapsed_str})"
            
            if self.failed_items > 0:
                self.formatter.warning(summary_msg)
            else:
                self.formatter.success(summary_msg)
            
            # リセット
            self._reset()
    
    def update_task(self, task_description: str):
        """現在のタスク説明を更新"""
        with self._lock:
            self.current_task = task_description
            if not self.formatter.quiet:
                self.formatter.info(f"タスク: {task_description}")
    
    def _reset(self):
        """内部状態のリセット"""
        self.total_items = 0
        self.current_item = 0
        self.completed_items = 0
        self.failed_items = 0
        self.start_time = None
        self.last_update = None
        self.current_task = ""


class StatusReporter:
    """
    ステータスレポーター
    
    システムステータスや診断情報を表示します。
    """
    
    def __init__(self, formatter: OutputFormatter):
        """
        初期化
        
        Args:
            formatter: 出力フォーマッター
        """
        self.formatter = formatter
    
    def report_system_info(self, info: Dict[str, Any]):
        """システム情報レポート"""
        self.formatter.print_key_value(info, "システム情報")
    
    def report_validation_results(self, results: List[Dict[str, Any]]):
        """検証結果レポート"""
        if not results:
            self.formatter.success("検証結果: すべて正常")
            return
        
        # 問題の集計
        errors = [r for r in results if r.get('level') == 'error']
        warnings = [r for r in results if r.get('level') == 'warning']
        
        # サマリー
        self.formatter.warning(f"検証結果: {len(errors)}個のエラー, {len(warnings)}個の警告")
        
        # エラーの表示
        if errors:
            self.formatter.error("エラー:")
            for error in errors[:5]:  # 最初の5件のみ
                self.formatter.error(f"  - {error.get('message', '不明なエラー')}")
            
            if len(errors) > 5:
                self.formatter.error(f"  ... 他 {len(errors) - 5} 件")
        
        # 警告の表示
        if warnings:
            self.formatter.warning("警告:")
            for warning in warnings[:5]:  # 最初の5件のみ
                self.formatter.warning(f"  - {warning.get('message', '不明な警告')}")
            
            if len(warnings) > 5:
                self.formatter.warning(f"  ... 他 {len(warnings) - 5} 件")
    
    def report_conversion_quality(self, quality_data: Dict[str, Any]):
        """変換品質レポート"""
        quality_score = quality_data.get('overall_score', 0.0)
        
        # スコアに応じた表示
        if quality_score >= 0.9:
            self.formatter.success(f"品質スコア: {quality_score:.2f} (優秀)")
        elif quality_score >= 0.7:
            self.formatter.info(f"品質スコア: {quality_score:.2f} (良好)")
        elif quality_score >= 0.5:
            self.formatter.warning(f"品質スコア: {quality_score:.2f} (要改善)")
        else:
            self.formatter.error(f"品質スコア: {quality_score:.2f} (不良)")
        
        # 詳細情報
        details = quality_data.get('details', {})
        if details:
            self.formatter.print_key_value(details, "品質詳細")


# ユーティリティ関数
def create_formatter(verbose: bool = False, 
                    quiet: bool = False,
                    colored: Optional[bool] = None) -> OutputFormatter:
    """
    OutputFormatterの作成
    
    Args:
        verbose: 詳細出力モード
        quiet: 静寂モード
        colored: カラー出力（Noneの場合は自動判定）
        
    Returns:
        設定されたOutputFormatterインスタンス
    """
    if colored is None:
        # 自動判定: TTYでかつNO_COLORが設定されていない
        colored = sys.stdout.isatty() and not os.environ.get('NO_COLOR')
    
    log_level = OutputLevel.DEBUG if verbose else OutputLevel.INFO
    if quiet:
        log_level = OutputLevel.ERROR
    
    return OutputFormatter(
        verbose=verbose,
        quiet=quiet,
        colored=bool(colored),
        log_level=log_level
    )


def create_progress_reporter(formatter: OutputFormatter) -> ProgressReporter:
    """
    ProgressReporterの作成
    
    Args:
        formatter: 出力フォーマッター
        
    Returns:
        ProgressReporterインスタンス
    """
    return ProgressReporter(formatter)


def create_status_reporter(formatter: OutputFormatter) -> StatusReporter:
    """
    StatusReporterの作成
    
    Args:
        formatter: 出力フォーマッター
        
    Returns:
        StatusReporterインスタンス
    """
    return StatusReporter(formatter)


# インタラクティブ関数
def confirm(message: str, default: bool = False) -> bool:
    """
    確認ダイアログ
    
    Args:
        message: 確認メッセージ
        default: デフォルト値
        
    Returns:
        ユーザーの選択結果
    """
    suffix = " [Y/n]" if default else " [y/N]"
    response = click.prompt(f"{message}{suffix}", default="", show_default=False)
    
    if not response:
        return default
    
    return response.lower().startswith('y')


def select_option(message: str, options: List[str], 
                 default_index: int = 0) -> int:
    """
    選択肢ダイアログ
    
    Args:
        message: 選択メッセージ
        options: 選択肢リスト
        default_index: デフォルト選択インデックス
        
    Returns:
        選択されたインデックス
    """
    click.echo(f"\n{message}")
    
    for i, option in enumerate(options):
        marker = "*" if i == default_index else " "
        click.echo(f"  {marker} {i + 1}. {option}")
    
    while True:
        try:
            choice = click.prompt(
                f"選択してください (1-{len(options)})", 
                type=int,
                default=default_index + 1
            )
            
            if 1 <= choice <= len(options):
                return choice - 1
            else:
                click.echo(f"Error: 1から{len(options)}の間で選択してください")
        
        except click.Abort:
            return default_index
        except (ValueError, TypeError):
            click.echo("Error: 数値を入力してください")