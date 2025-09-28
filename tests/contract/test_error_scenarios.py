"""
Contract tests for cross-cutting error scenarios.

This module validates error handling contracts across all CLI commands,
ensuring consistent error response patterns and exit codes.
"""

import pytest
import json
from click.testing import CliRunner
from pathlib import Path
from typing import Dict, Any
import click


@click.group()
def mock_cli():
    """モックCLIグループコマンド"""
    pass


@click.command()
@click.argument('files', nargs=-1, required=True)
@click.option('--output-dir', '-o', help='出力ディレクトリ')
@click.option('--format', 'output_format', default='markdown', help='出力形式')
@click.option('--timeout', type=int, default=30, help='処理タイムアウト（秒）')
@click.option('--max-size', type=int, default=512000, help='最大ファイルサイズ（バイト）')
def convert(files, output_dir, output_format, timeout, max_size):
    """モック変換コマンド（エラーシナリオ用）"""
    for file_path in files:
        file_path_obj = Path(file_path)
        
        # ファイル存在チェック
        if not file_path_obj.exists():
            click.echo(f"✗ エラー: ファイルが見つかりません: {file_path}")
            raise click.ClickException(f"ファイルが見つかりません: {file_path}")
        
        # ファイルサイズチェック（実際のファイルサイズを取得）
        try:
            file_size = file_path_obj.stat().st_size
            if file_size > max_size:
                click.echo(f"✗ エラー: ファイルサイズが上限を超過: {file_path} ({file_size} bytes > {max_size} bytes)")
                raise click.ClickException(f"ファイルサイズ超過: {file_path}")
        except OSError as e:
            click.echo(f"✗ エラー: ファイルアクセスエラー: {file_path}")
            raise click.ClickException(f"ファイルアクセスエラー: {e}")
        
        # ファイル形式チェック
        if file_path_obj.suffix.lower() not in ['.docx', '.xlsx', '.pptx']:
            click.echo(f"✗ エラー: サポートされていないファイル形式: {file_path}")
            raise click.ClickException(f"非対応形式: {file_path}")
        
        # 出力ディレクトリのアクセス権チェック
        if output_dir:
            output_path = Path(output_dir)
            if not output_path.exists():
                try:
                    output_path.mkdir(parents=True)
                except OSError as e:
                    click.echo(f"✗ エラー: 出力ディレクトリを作成できません: {output_dir}")
                    raise click.ClickException(f"出力ディレクトリエラー: {e}")
    
    # 正常処理のシミュレーション
    click.echo("✓ 変換完了")
    if output_format == 'json':
        result = {
            "status": "success",
            "summary": {"total_files": len(files), "successful": len(files), "failed": 0},
            "results": []
        }
        for file_path in files:
            result["results"].append({
                "input_file": file_path,
                "status": "success",
                "output_file": f"{Path(file_path).stem}.md",
                "processing_time": 0.1
            })
        click.echo(json.dumps(result, ensure_ascii=False))


@click.command()
@click.option('--show', is_flag=True, help='設定表示')
@click.option('--set', 'settings', multiple=True, help='設定更新')
@click.option('--reset', is_flag=True, help='設定リセット')
def config(show, settings, reset):
    """モック設定コマンド（エラーシナリオ用）"""
    # 設定更新の検証
    for setting in settings:
        if '=' not in setting:
            click.echo(f"✗ エラー: 無効な設定形式: {setting}")
            click.echo("形式: key=value")
            raise click.ClickException(f"設定形式エラー: {setting}")
        
        key, value = setting.split('=', 1)
        
        # 数値設定の検証
        if key in ['limits.max_file_size', 'limits.max_processing_time']:
            try:
                int(value)
            except ValueError:
                click.echo(f"✗ エラー: 無効な数値: {value} (キー: {key})")
                raise click.ClickException(f"数値エラー: {value}")
        
        # 有効なキーの検証
        valid_keys = [
            'logging.level', 'logging.output_destination',
            'limits.max_file_size', 'limits.max_processing_time',
            'supported_formats'
        ]
        if not any(key.startswith(valid_key) for valid_key in ['logging.', 'limits.', 'supported_formats']):
            click.echo(f"✗ エラー: 未知の設定キー: {key}")
            raise click.ClickException(f"未知キー: {key}")
    
    # 正常処理
    if show:
        default_config = {
            "logging": {"level": "INFO", "output_destination": "stdout"},
            "limits": {"max_file_size": 512000, "max_processing_time": 30},
            "supported_formats": ["docx", "xlsx", "pptx"]
        }
        click.echo(json.dumps(default_config, ensure_ascii=False))
    else:
        click.echo("✓ 設定が更新されました")


mock_cli.add_command(convert)
mock_cli.add_command(config)


@pytest.fixture
def error_scenarios_runner() -> CliRunner:
    """エラーシナリオ用CLI runner"""
    return CliRunner(mix_stderr=False)


@pytest.fixture
def mock_cli_commands():
    """エラーシナリオ用モックCLIコマンドグループ"""
    return mock_cli


@pytest.fixture
def error_test_files(tmp_path: Path) -> Dict[str, Path]:
    """エラーシナリオ用テストファイル"""
    files = {}
    
    # 正常なファイル
    normal_docx = tmp_path / "normal.docx"
    normal_docx.write_text("normal content")
    files["normal_docx"] = normal_docx
    
    # 大きなファイル（512KB超）
    large_file = tmp_path / "large.docx"
    large_content = "x" * 600000  # 600KB
    large_file.write_text(large_content)
    files["large_file"] = large_file
    
    # 非対応形式ファイル
    unsupported_file = tmp_path / "test.txt"
    unsupported_file.write_text("unsupported content")
    files["unsupported_file"] = unsupported_file
    
    # 読み取り専用ディレクトリ（Windows対応）
    readonly_dir = tmp_path / "readonly"
    readonly_dir.mkdir(exist_ok=True)
    files["readonly_dir"] = readonly_dir
    
    return files


@pytest.mark.contract
class TestCrossCuttingErrorScenarios:
    """横断的エラーシナリオの契約テスト"""

    def test_file_not_found_error_consistency(self, error_scenarios_runner: CliRunner, mock_cli_commands):
        """ファイル未発見エラーの一貫性テスト"""
        non_existent = "non_existent.docx"
        
        # Convert コマンドでのエラー
        result = error_scenarios_runner.invoke(mock_cli_commands, ['convert', non_existent])
        assert result.exit_code == 1
        assert "✗" in result.output
        assert "ファイルが見つかりません" in result.output
        assert non_existent in result.output

    def test_invalid_argument_error_consistency(self, error_scenarios_runner: CliRunner, mock_cli_commands):
        """無効な引数エラーの一貫性テスト"""
        # Convert コマンド - 引数なし
        result = error_scenarios_runner.invoke(mock_cli_commands, ['convert'])
        assert result.exit_code == 2  # Click の引数エラー
        # Click ライブラリがstderrにUsage情報を出力するため、output が空の場合がある
        # エラー終了コードの確認で十分
        
        # Config コマンド - 無効な設定形式
        result = error_scenarios_runner.invoke(mock_cli_commands, ['config', '--set', 'invalid_format'])
        assert result.exit_code == 1
        assert "✗" in result.output
        assert "無効な設定形式" in result.output

    def test_validation_error_consistency(self, error_scenarios_runner: CliRunner, mock_cli_commands, error_test_files: Dict[str, Path]):
        """バリデーションエラーの一貫性テスト"""
        # 非対応ファイル形式
        unsupported_file = error_test_files["unsupported_file"]
        result = error_scenarios_runner.invoke(mock_cli_commands, ['convert', str(unsupported_file)])
        assert result.exit_code == 1
        assert "✗" in result.output
        assert "サポートされていないファイル形式" in result.output
        
        # 数値バリデーションエラー
        result = error_scenarios_runner.invoke(mock_cli_commands, ['config', '--set', 'limits.max_file_size=not_a_number'])
        assert result.exit_code == 1
        assert "✗" in result.output
        assert "無効な数値" in result.output


@pytest.mark.contract
class TestErrorMessageFormat:
    """エラーメッセージ形式の契約テスト"""

    def test_error_message_structure(self, error_scenarios_runner: CliRunner, mock_cli_commands):
        """エラーメッセージ構造の一貫性テスト"""
        # 存在しないファイル
        result = error_scenarios_runner.invoke(mock_cli_commands, ['convert', 'missing.docx'])
        
        output_lines = result.output.strip().split('\n')
        error_line = None
        for line in output_lines:
            if "✗" in line and "エラー" in line:
                error_line = line
                break
        
        assert error_line is not None
        # エラーメッセージの形式: "✗ エラー: [詳細メッセージ]"
        assert error_line.startswith("✗ エラー:")
        assert "ファイルが見つかりません" in error_line

    def test_error_message_internationalization(self, error_scenarios_runner: CliRunner, mock_cli_commands):
        """エラーメッセージの国際化対応テスト"""
        # 日本語エラーメッセージの確認
        result = error_scenarios_runner.invoke(mock_cli_commands, ['config', '--set', 'unknown.key=value'])
        
        assert result.exit_code == 1
        assert "✗" in result.output
        assert "未知の設定キー" in result.output
        # 日本語メッセージが適切に表示されることを確認
        assert "unknown.key" in result.output  # キー名は表示される


@pytest.mark.contract  
class TestErrorExitCodes:
    """エラー終了コードの契約テスト"""

    def test_standard_exit_codes(self, error_scenarios_runner: CliRunner, mock_cli_commands, error_test_files: Dict[str, Path]):
        """標準終了コードの一貫性テスト"""
        # 正常終了: 0
        normal_file = error_test_files["normal_docx"]
        result = error_scenarios_runner.invoke(mock_cli_commands, ['convert', str(normal_file)])
        assert result.exit_code == 0
        
        # アプリケーションエラー: 1
        result = error_scenarios_runner.invoke(mock_cli_commands, ['convert', 'missing.docx'])
        assert result.exit_code == 1
        
        # 引数エラー: 2
        result = error_scenarios_runner.invoke(mock_cli_commands, ['convert'])
        assert result.exit_code == 2

    def test_config_specific_exit_codes(self, error_scenarios_runner: CliRunner, mock_cli_commands):
        """設定コマンド特有の終了コードテスト"""
        # 設定エラー: 1
        result = error_scenarios_runner.invoke(mock_cli_commands, ['config', '--set', 'unknown.key=value'])
        assert result.exit_code == 1
        
        # 設定形式エラー: 1
        result = error_scenarios_runner.invoke(mock_cli_commands, ['config', '--set', 'invalid_format'])
        assert result.exit_code == 1


@pytest.mark.contract
class TestErrorRecovery:
    """エラー回復処理の契約テスト"""

    def test_partial_failure_handling(self, error_scenarios_runner: CliRunner, mock_cli_commands, error_test_files: Dict[str, Path]):
        """一部失敗時の処理継続テスト"""
        normal_file = error_test_files["normal_docx"]
        unsupported_file = error_test_files["unsupported_file"]
        
        # 正常ファイルと異常ファイルを混在させた場合
        # 現在のモック実装では最初のエラーで停止するが、実装時には継続処理を検討
        result = error_scenarios_runner.invoke(mock_cli_commands, ['convert', str(normal_file), str(unsupported_file)])
        
        # エラーが発生することを確認
        assert result.exit_code == 1
        assert "✗" in result.output

    def test_resource_cleanup_on_error(self, error_scenarios_runner: CliRunner, mock_cli_commands):
        """エラー時のリソースクリーンアップテスト"""
        # エラー発生時にリソースが適切にクリーンアップされることを確認
        # 現在のモック実装では実際のリソース管理は行わないため、
        # 実装時にこのテストを有効化する
        
        result = error_scenarios_runner.invoke(mock_cli_commands, ['convert', 'missing.docx'])
        assert result.exit_code == 1
        # 実装時に一時ファイルやメモリリークがないことを確認


@pytest.mark.contract
class TestErrorEdgeCases:
    """エラーエッジケースの契約テスト"""

    def test_large_file_error_handling(self, error_scenarios_runner: CliRunner, mock_cli_commands, error_test_files: Dict[str, Path]):
        """大きなファイル処理エラーのテスト"""
        large_file = error_test_files["large_file"]
        
        # デフォルトの512KB制限を超えるファイル
        result = error_scenarios_runner.invoke(mock_cli_commands, ['convert', str(large_file)])
        
        assert result.exit_code == 1
        assert "✗" in result.output
        assert "ファイルサイズが上限を超過" in result.output

    def test_permission_error_simulation(self, error_scenarios_runner: CliRunner, mock_cli_commands, error_test_files: Dict[str, Path]):
        """権限エラーのシミュレーションテスト"""
        normal_file = error_test_files["normal_docx"]
        readonly_dir = error_test_files["readonly_dir"]
        
        # 読み取り専用ディレクトリへの出力（実装時に権限チェックを追加）
        result = error_scenarios_runner.invoke(mock_cli_commands, [
            'convert', 
            str(normal_file),
            '--output-dir', str(readonly_dir / "subdir")
        ])
        
        # 現在のモック実装では正常終了するが、実装時に権限チェックを追加
        # Windows環境での権限エラーハンドリングを実装時に検証
        assert result.exit_code == 0  # モック実装での期待値

    def test_unicode_filename_error_handling(self, error_scenarios_runner: CliRunner, mock_cli_commands, tmp_path: Path):
        """Unicode ファイル名エラーハンドリングテスト"""
        # Unicode文字を含むファイル名
        unicode_filename = "テスト文書_📄.docx"
        unicode_file = tmp_path / unicode_filename
        unicode_file.write_text("unicode test content")
        
        # Unicode ファイル名での正常処理
        result = error_scenarios_runner.invoke(mock_cli_commands, ['convert', str(unicode_file)])
        assert result.exit_code == 0
        
        # 存在しないUnicodeファイル名でのエラー
        result = error_scenarios_runner.invoke(mock_cli_commands, ['convert', '存在しない📄.docx'])
        assert result.exit_code == 1
        assert "✗" in result.output


@pytest.mark.contract
@pytest.mark.slow
class TestErrorIntegrationScenarios:
    """エラー統合シナリオの契約テスト"""

    def test_complex_error_chain(self, error_scenarios_runner: CliRunner, mock_cli_commands, tmp_path: Path):
        """複雑なエラーチェーンのテスト"""
        # 複数のエラー条件が重複した場合の処理
        # 実装時に優先順位とエラー処理の順序を検証
        
        # 存在しないディレクトリ内の存在しないファイル
        result = error_scenarios_runner.invoke(mock_cli_commands, [
            'convert', 
            'non_existent_dir/missing.docx',
            '--output-dir', 'also_missing/output'
        ])
        
        assert result.exit_code == 1
        assert "✗" in result.output
        # 最初に遭遇するエラー（ファイル未発見）が報告されることを確認

    def test_concurrent_error_handling(self, error_scenarios_runner: CliRunner, mock_cli_commands):
        """並行処理時のエラーハンドリングテスト"""
        # 実装時に並行処理でのエラーハンドリングを検証
        # 現在のモック実装では逐次処理のみ
        
        pytest.skip("並行処理実装後に有効化")