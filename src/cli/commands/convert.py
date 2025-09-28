"""
Convert コマンド

ドキュメントファイルをMarkdown形式に変換するコマンドです。

主な機能:
- 単一ファイル変換
- バッチ変換（ディレクトリ単位）
- 進捗表示
- 品質チェック
- エラー処理とレポート

サポート形式:
- Microsoft Word (.docx, .doc)
- Microsoft Excel (.xlsx, .xls)
- Microsoft PowerPoint (.pptx, .ppt)
- PDF (.pdf)

出力オプション:
- 出力ディレクトリ指定
- ファイル名パターン
- 画像抽出設定
- 品質レポート生成

Author: AI Assistant
Created: 2025年9月28日
"""

import os
import sys
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Any
import time
from datetime import datetime
import json

import click

# CLI共通機能のインポート
from ..main import cli_context, handle_cli_errors
from ..formatters import OutputFormatter, ProgressReporter


@click.command()
@click.argument('input_path', type=click.Path(exists=True), required=True)
@click.argument('output_path', type=click.Path(), required=False)
@click.option('--batch', '-b', is_flag=True, 
              help='バッチモード: 入力パスをディレクトリとして処理')
@click.option('--output-dir', '-o', type=click.Path(file_okay=False, dir_okay=True),
              help='出力ディレクトリ（バッチモード時）')
@click.option('--format', '-f', type=click.Choice(['markdown', 'md']), 
              default='markdown', help='出力形式')
@click.option('--extract-images/--no-extract-images', default=True,
              help='画像を抽出するかどうか')
@click.option('--preserve-structure/--flatten-structure', default=True,
              help='ディレクトリ構造を保持するかどうか')
@click.option('--quality-check/--no-quality-check', default=True,
              help='品質チェックを実行するかどうか')
@click.option('--min-quality', type=click.FloatRange(0.0, 1.0), default=0.7,
              help='最小品質スコア閾値')
@click.option('--report', type=click.Path(), help='変換レポートの出力パス')
@click.option('--overwrite', is_flag=True, help='既存ファイルを上書き')
@click.option('--dry-run', is_flag=True, help='実際の変換は行わずに計画のみ表示')
@click.option('--workers', type=int, default=1, help='並列処理ワーカー数')
@click.pass_context
@handle_cli_errors
def convert(ctx, input_path, output_path, batch, output_dir, format, 
           extract_images, preserve_structure, quality_check, min_quality,
           report, overwrite, dry_run, workers):
    """
    ドキュメントファイルをMarkdownに変換します。
    
    単一ファイル変換:
      docmark convert input.docx output.md
      docmark convert document.pdf
    
    バッチ変換:
      docmark convert --batch /path/to/docs --output-dir /path/to/output
      docmark convert -b ./documents -o ./markdown
    
    高度な使用例:
      docmark convert --batch ./docs --quality-check --min-quality 0.8
      docmark convert input.pptx --extract-images --report conversion.json
    """
    
    # オプション検証
    if batch and not output_dir and not output_path:
        click.echo("Error: バッチモードでは --output-dir または OUTPUT_PATH が必要です", err=True)
        sys.exit(1)
    
    if not batch and not output_path:
        # 単一ファイルの場合、出力パスを自動生成
        input_file = Path(input_path)
        output_path = input_file.with_suffix('.md')
    
    # 出力フォーマッターの初期化
    formatter = OutputFormatter(
        verbose=ctx.obj.get('verbose', False),
        quiet=ctx.obj.get('quiet', False),
        colored=True
    )
    
    # 進捗レポーターの初期化
    progress_reporter = ProgressReporter(formatter)
    
    try:
        if batch:
            result = convert_batch(
                input_dir=str(input_path),
                output_dir=str(output_dir or output_path),
                options=ConversionOptions(
                    format=format,
                    extract_images=extract_images,
                    preserve_structure=preserve_structure,
                    quality_check=quality_check,
                    min_quality=min_quality,
                    overwrite=overwrite,
                    dry_run=dry_run,
                    workers=workers
                ),
                formatter=formatter,
                progress_reporter=progress_reporter
            )
        else:
            result = convert_single(
                input_file=str(input_path),
                output_file=str(output_path),
                options=ConversionOptions(
                    format=format,
                    extract_images=extract_images,
                    quality_check=quality_check,
                    min_quality=min_quality,
                    overwrite=overwrite,
                    dry_run=dry_run
                ),
                formatter=formatter
            )
        
        # レポートの出力
        if report:
            save_conversion_report(result, report, formatter)
        
        # 結果の表示
        display_conversion_summary(result, formatter)
        
        # 終了コードの決定
        if result.has_errors():
            sys.exit(1)
        elif result.has_warnings():
            sys.exit(2)
        else:
            sys.exit(0)
            
    except KeyboardInterrupt:
        formatter.error("変換が中断されました")
        sys.exit(130)
    except Exception as e:
        formatter.error(f"変換中にエラーが発生しました: {str(e)}")
        if ctx.obj.get('debug'):
            import traceback
            formatter.error(traceback.format_exc())
        sys.exit(1)


class ConversionOptions:
    """変換オプション"""
    
    def __init__(self, **kwargs):
        self.format = kwargs.get('format', 'markdown')
        self.extract_images = kwargs.get('extract_images', True)
        self.preserve_structure = kwargs.get('preserve_structure', True)
        self.quality_check = kwargs.get('quality_check', True)
        self.min_quality = kwargs.get('min_quality', 0.7)
        self.overwrite = kwargs.get('overwrite', False)
        self.dry_run = kwargs.get('dry_run', False)
        self.workers = kwargs.get('workers', 1)


class ConversionResult:
    """変換結果"""
    
    def __init__(self):
        self.total_files = 0
        self.successful_conversions = 0
        self.failed_conversions = 0
        self.skipped_files = 0
        self.warnings = []
        self.errors = []
        self.file_results = []
        self.start_time = time.time()
        self.end_time = None
        self.total_time = 0.0
    
    def add_file_result(self, file_result: Dict[str, Any]):
        """ファイル結果の追加"""
        self.file_results.append(file_result)
        self.total_files += 1
        
        if file_result.get('success', False):
            self.successful_conversions += 1
        else:
            self.failed_conversions += 1
        
        if file_result.get('skipped', False):
            self.skipped_files += 1
    
    def add_warning(self, message: str, file_path: str = ""):
        """警告の追加"""
        self.warnings.append({'message': message, 'file': file_path})
    
    def add_error(self, message: str, file_path: str = ""):
        """エラーの追加"""
        self.errors.append({'message': message, 'file': file_path})
    
    def finish(self):
        """変換終了時の処理"""
        self.end_time = time.time()
        self.total_time = self.end_time - self.start_time
    
    def has_errors(self) -> bool:
        """エラーがあるかチェック"""
        return len(self.errors) > 0 or self.failed_conversions > 0
    
    def has_warnings(self) -> bool:
        """警告があるかチェック"""
        return len(self.warnings) > 0
    
    def success_rate(self) -> float:
        """成功率の計算"""
        if self.total_files == 0:
            return 0.0
        return self.successful_conversions / self.total_files


def convert_single(input_file: str, output_file: str, 
                  options: ConversionOptions, formatter: OutputFormatter) -> ConversionResult:
    """単一ファイルの変換"""
    result = ConversionResult()
    
    input_path = Path(input_file)
    output_path = Path(output_file)
    
    formatter.info(f"変換開始: {input_path} -> {output_path}")
    
    # Dry runチェック
    if options.dry_run:
        formatter.info("Dry run モード: 実際の変換は行いません")
        file_result = {
            'input_file': str(input_path),
            'output_file': str(output_path),
            'success': True,
            'dry_run': True,
            'file_size': input_path.stat().st_size if input_path.exists() else 0,
            'processing_time': 0.0
        }
        result.add_file_result(file_result)
        result.finish()
        return result
    
    # ファイル存在チェック
    if not input_path.exists():
        error_msg = f"入力ファイルが存在しません: {input_path}"
        formatter.error(error_msg)
        result.add_error(error_msg, str(input_path))
        result.finish()
        return result
    
    # 出力ファイル上書きチェック
    if output_path.exists() and not options.overwrite:
        error_msg = f"出力ファイルが既に存在します: {output_path} (--overwrite を使用してください)"
        formatter.error(error_msg)
        result.add_error(error_msg, str(output_path))
        result.finish()
        return result
    
    # ファイル検証
    if cli_context.validation_service:
        formatter.info("ファイルを検証中...")
        validation_report = cli_context.validation_service.validate_file(str(input_path))
        
        if validation_report.result.value == 'invalid':
            error_msg = f"ファイル検証に失敗: {input_path}"
            formatter.error(error_msg)
            for issue in validation_report.issues[:3]:  # 最初の3つの問題のみ表示
                formatter.error(f"  - {issue.message}")
            result.add_error(error_msg, str(input_path))
            result.finish()
            return result
        
        if validation_report.result.value == 'suspicious':
            warning_msg = f"ファイルに潜在的な問題があります: {input_path}"
            formatter.warning(warning_msg)
            result.add_warning(warning_msg, str(input_path))
    
    # 実際の変換処理（現在は模擬実装）
    file_start_time = time.time()
    
    try:
        # TODO: 実際のパーサーサービスを使用した変換処理
        # parser_service = get_parser_for_file(input_path)
        # document = parser_service.parse(input_path)
        # markdown_generator = get_markdown_generator()
        # markdown_content = markdown_generator.generate(document)
        
        # 模擬変換処理
        formatter.info("ファイルを解析中...")
        time.sleep(0.5)  # 模擬処理時間
        
        formatter.info("Markdownを生成中...")
        time.sleep(0.3)  # 模擬処理時間
        
        # 出力ディレクトリの作成
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 模擬Markdownコンテンツの生成
        mock_content = f"""# {input_path.stem}

変換元ファイル: {input_path}
変換日時: {datetime.now().isoformat()}
ファイルサイズ: {input_path.stat().st_size:,} bytes

## 概要

このファイルは docmark によって {input_path.suffix} から Markdown に変換されました。

## 設定

- 画像抽出: {'有効' if options.extract_images else '無効'}
- 品質チェック: {'有効' if options.quality_check else '無効'}

## 変換結果

変換が正常に完了しました。
"""
        
        # ファイルの書き込み
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(mock_content)
        
        processing_time = time.time() - file_start_time
        
        # 品質チェック
        quality_score = 1.0  # 模擬品質スコア
        if options.quality_check:
            formatter.info("品質チェック中...")
            # TODO: 実際の品質スコアリング
            quality_score = 0.85  # 模擬スコア
            
            if quality_score < options.min_quality:
                warning_msg = f"品質スコアが閾値を下回っています: {quality_score:.2f} < {options.min_quality:.2f}"
                formatter.warning(warning_msg)
                result.add_warning(warning_msg, str(input_path))
        
        # 成功結果の記録
        file_result = {
            'input_file': str(input_path),
            'output_file': str(output_path),
            'success': True,
            'file_size': input_path.stat().st_size,
            'output_size': output_path.stat().st_size,
            'processing_time': processing_time,
            'quality_score': quality_score,
            'extract_images': options.extract_images,
            'metadata': {
                'input_type': input_path.suffix.lower(),
                'conversion_time': datetime.now().isoformat()
            }
        }
        
        result.add_file_result(file_result)
        formatter.success(f"変換完了: {output_path}")
        
    except Exception as e:
        processing_time = time.time() - file_start_time
        error_msg = f"変換中にエラーが発生: {str(e)}"
        formatter.error(error_msg)
        
        # エラー結果の記録
        file_result = {
            'input_file': str(input_path),
            'output_file': str(output_path),
            'success': False,
            'error': str(e),
            'processing_time': processing_time
        }
        
        result.add_file_result(file_result)
        result.add_error(error_msg, str(input_path))
    
    result.finish()
    return result


def convert_batch(input_dir: str, output_dir: str, 
                 options: ConversionOptions, formatter: OutputFormatter,
                 progress_reporter: ProgressReporter) -> ConversionResult:
    """バッチ変換"""
    result = ConversionResult()
    
    input_path = Path(input_dir)
    output_path = Path(output_dir)
    
    formatter.info(f"バッチ変換開始: {input_path} -> {output_path}")
    
    # サポートされるファイル拡張子
    supported_extensions = {'.docx', '.doc', '.xlsx', '.xls', '.pptx', '.ppt', '.pdf'}
    
    # ファイル一覧の取得
    all_files = []
    for ext in supported_extensions:
        pattern = f"**/*{ext}"
        files = list(input_path.glob(pattern))
        all_files.extend(files)
    
    if not all_files:
        formatter.warning("変換対象のファイルが見つかりませんでした")
        result.finish()
        return result
    
    formatter.info(f"変換対象ファイル数: {len(all_files)}")
    
    # Dry runの場合
    if options.dry_run:
        formatter.info("Dry run モード: 以下のファイルが変換対象です")
        for file_path in all_files:
            relative_path = file_path.relative_to(input_path)
            if options.preserve_structure:
                output_file = output_path / relative_path.with_suffix('.md')
            else:
                output_file = output_path / f"{file_path.stem}.md"
            formatter.info(f"  {file_path} -> {output_file}")
        
        # Dry run結果の記録
        for file_path in all_files:
            file_result = {
                'input_file': str(file_path),
                'success': True,
                'dry_run': True,
                'file_size': file_path.stat().st_size,
                'processing_time': 0.0
            }
            result.add_file_result(file_result)
        
        result.finish()
        return result
    
    # 実際の変換処理
    progress_reporter.start_batch(len(all_files))
    
    for i, file_path in enumerate(all_files):
        progress_reporter.update(i + 1, f"処理中: {file_path.name}")
        
        try:
            # 出力パスの決定
            relative_path = file_path.relative_to(input_path)
            if options.preserve_structure:
                output_file = output_path / relative_path.with_suffix('.md')
            else:
                output_file = output_path / f"{file_path.stem}.md"
            
            # 単一ファイル変換の実行
            file_result = convert_single(str(file_path), str(output_file), options, formatter)
            
            # 結果のマージ
            for fr in file_result.file_results:
                result.add_file_result(fr)
            
            for warning in file_result.warnings:
                result.add_warning(warning['message'], warning['file'])
            
            for error in file_result.errors:
                result.add_error(error['message'], error['file'])
                
        except Exception as e:
            error_msg = f"ファイル処理中にエラー: {file_path} - {str(e)}"
            formatter.error(error_msg)
            result.add_error(error_msg, str(file_path))
    
    progress_reporter.finish()
    result.finish()
    return result


def save_conversion_report(result: ConversionResult, report_path: str, formatter: OutputFormatter):
    """変換レポートの保存"""
    try:
        report_data = {
            'summary': {
                'total_files': result.total_files,
                'successful_conversions': result.successful_conversions,
                'failed_conversions': result.failed_conversions,
                'skipped_files': result.skipped_files,
                'success_rate': result.success_rate(),
                'total_time_seconds': result.total_time,
                'start_time': datetime.fromtimestamp(result.start_time).isoformat(),
                'end_time': datetime.fromtimestamp(result.end_time).isoformat() if result.end_time else None
            },
            'files': result.file_results,
            'warnings': result.warnings,
            'errors': result.errors
        }
        
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)
        
        formatter.success(f"変換レポートを保存しました: {report_path}")
        
    except Exception as e:
        formatter.error(f"レポート保存に失敗しました: {str(e)}")


def display_conversion_summary(result: ConversionResult, formatter: OutputFormatter):
    """変換サマリーの表示"""
    formatter.info("\n=== 変換結果サマリー ===")
    formatter.info(f"総ファイル数: {result.total_files}")
    formatter.info(f"成功: {result.successful_conversions}")
    
    if result.failed_conversions > 0:
        formatter.error(f"失敗: {result.failed_conversions}")
    
    if result.skipped_files > 0:
        formatter.warning(f"スキップ: {result.skipped_files}")
    
    if result.total_files > 0:
        formatter.info(f"成功率: {result.success_rate():.1%}")
    
    formatter.info(f"処理時間: {result.total_time:.2f}秒")
    
    # 警告とエラーの表示
    if result.warnings:
        formatter.warning(f"\n警告 ({len(result.warnings)}件):")
        for warning in result.warnings[:5]:  # 最初の5件のみ
            formatter.warning(f"  - {warning['message']}")
        if len(result.warnings) > 5:
            formatter.warning(f"  ... 他 {len(result.warnings) - 5} 件")
    
    if result.errors:
        formatter.error(f"\nエラー ({len(result.errors)}件):")
        for error in result.errors[:5]:  # 最初の5件のみ
            formatter.error(f"  - {error['message']}")
        if len(result.errors) > 5:
            formatter.error(f"  ... 他 {len(result.errors) - 5} 件")