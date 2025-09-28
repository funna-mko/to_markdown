"""
契約テスト: CLI変換コマンド

このモジュールは doc-to-md convert コマンドの契約テストを実装します。
cli-convert.md の仕様に基づいて、コマンドの入出力仕様、エラーハンドリング、
オプション処理、バッチ処理、終了コードを検証します。

注意: 実際のCLI実装が完了する前は、モックベースでインターフェース契約を検証します。
"""

import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Any, List
from unittest.mock import Mock, patch, MagicMock

import pytest
from click.testing import CliRunner
from click import Command, Option, Argument


# モックCLIコマンドの定義（実装前テスト用）
@pytest.fixture
def mock_cli_convert_command():
    """モック変換コマンドの作成"""
    import click
    
    @click.command()
    @click.argument('input_files', nargs=-1, required=True)
    @click.option('--output-dir', default='.', help='出力ディレクトリ')
    @click.option('--format', default='text', type=click.Choice(['text', 'json']), help='出力形式')
    @click.option('--config', help='設定ファイルパス')
    @click.option('--log-file', help='ログファイルパス')
    @click.option('--timeout', default=30, type=int, help='最大処理時間')
    @click.option('--max-size', default=512000, type=int, help='最大ファイルサイズ')
    def convert(input_files, output_dir, format, config, log_file, timeout, max_size):
        """Office文書をMarkdown形式に変換します（モック実装）"""
        # 実装前のモック動作
        success_count = 0
        failed_count = 0
        results = []
        
        for input_file in input_files:
            file_path = Path(input_file)
            
            # ファイル存在チェック
            if not file_path.exists():
                if format == 'text':
                    click.echo(f"✗ {file_path.name}: ファイルが見つかりません")
                failed_count += 1
                if format == 'json':
                    results.append({
                        "input_file": str(file_path),
                        "status": "failed",
                        "error": "File not found"
                    })
                continue
            
            # ファイル形式チェック
            if file_path.suffix.lower() not in ['.docx', '.doc', '.xlsx', '.xls', '.pptx', '.ppt', '.pdf']:
                if format == 'text':
                    click.echo(f"✗ {file_path.name}: サポートされていないファイル形式")
                failed_count += 1
                if format == 'json':
                    results.append({
                        "input_file": str(file_path),
                        "status": "failed", 
                        "error": "Unsupported file format"
                    })
                continue
            
            # ファイルサイズチェック
            if file_path.exists() and file_path.stat().st_size > max_size:
                if format == 'text':
                    click.echo(f"✗ {file_path.name}: ファイルサイズが制限を超過")
                failed_count += 1
                if format == 'json':
                    results.append({
                        "input_file": str(file_path),
                        "status": "failed",
                        "error": "File size exceeds limit"
                    })
                continue
            
            # 成功ケース（モック）
            output_file = Path(output_dir) / f"{file_path.stem}.md"
            if format == 'text':
                click.echo(f"✓ {file_path.name} → {output_file.name} (処理時間: 2.3秒)")
            success_count += 1
            
            if format == 'json':
                results.append({
                    "input_file": str(file_path),
                    "output_file": str(output_file),
                    "status": "success",
                    "processing_time": 2.3,
                    "elements_converted": 15,
                    "file_size": 45120
                })
        
        # サマリー出力
        if format == 'text':
            click.echo(f"\n変換完了: {success_count}ファイル成功, {failed_count}ファイル失敗")
        elif format == 'json':
            output_data = {
                "status": "success" if failed_count == 0 else "partial_failure",
                "summary": {
                    "total_files": len(input_files),
                    "successful": success_count,
                    "failed": failed_count,
                    "skipped": 0
                },
                "results": results
            }
            click.echo(json.dumps(output_data, indent=2, ensure_ascii=False))
        
        # 終了コード
        if failed_count > 0:
            raise click.ClickException("一部またはすべてのファイルの変換に失敗しました")
    
    return convert


@pytest.mark.contract
class TestCLIConvertBasicContract:
    """基本契約のテスト"""

    def test_single_file_conversion_contract(self, cli_contract_runner: CliRunner, contract_test_docs: Dict[str, Path], mock_cli_convert_command):
        """単一ファイル変換の契約テスト"""
        # Given: 単一のWord文書
        doc_path = contract_test_docs["word"]
        
        # When: convert コマンドを実行
        result = cli_contract_runner.invoke(mock_cli_convert_command, [str(doc_path)])
        
        # Then: 契約に従った応答
        assert result.exit_code == 0
        
        # 標準出力の形式検証
        output = result.output
        assert "✓" in output  # 成功マーク
        assert doc_path.name in output  # ファイル名表示
        assert ".md" in output  # 出力ファイル名
        assert "処理時間:" in output  # 処理時間表示
        assert "変換完了:" in output  # サマリー表示
        assert "1ファイル成功" in output
        assert "0ファイル失敗" in output

    def test_multiple_files_conversion_contract(self, cli_contract_runner: CliRunner, contract_test_docs: Dict[str, Path], mock_cli_convert_command):
        """複数ファイル変換の契約テスト"""
        # Given: 複数の文書ファイル
        doc_paths = [contract_test_docs["word"], contract_test_docs["excel"], contract_test_docs["ppt"]]
        
        # When: 複数ファイルをconvert
        result = cli_contract_runner.invoke(mock_cli_convert_command, [str(p) for p in doc_paths])
        
        # Then: 契約に従った応答
        assert result.exit_code == 0
        
        output = result.output
        # 各ファイルの処理結果表示
        for doc_path in doc_paths:
            assert doc_path.name in output
            assert "✓" in output  # 成功マーク
        
        # サマリー表示
        assert "変換完了:" in output
        assert "3ファイル成功" in output
        assert "0ファイル失敗" in output

    def test_output_directory_contract(self, cli_contract_runner: CliRunner, contract_test_docs: Dict[str, Path], tmp_path: Path, mock_cli_convert_command):
        """出力ディレクトリ指定の契約テスト"""
        # Given: 出力先ディレクトリとWord文書
        output_dir = tmp_path / "output"
        output_dir.mkdir()
        doc_path = contract_test_docs["word"]
        
        # When: --output-dir オプションでconvert
        result = cli_contract_runner.invoke(mock_cli_convert_command, [
            "--output-dir", str(output_dir),
            str(doc_path)
        ])
        
        # Then: 指定ディレクトリに出力
        assert result.exit_code == 0
        
        # 出力パス表示の確認（ファイル名での確認）
        expected_filename = f"{doc_path.stem}.md"
        assert expected_filename in result.output

    def test_json_format_output_contract(self, cli_contract_runner: CliRunner, contract_test_docs: Dict[str, Path], mock_cli_convert_command):
        """JSON形式出力の契約テスト"""
        # Given: Word文書
        doc_path = contract_test_docs["word"]
        
        # When: --format json でconvert
        result = cli_contract_runner.invoke(mock_cli_convert_command, [
            "--format", "json", 
            str(doc_path)
        ])
        
        # Then: JSON形式で応答
        assert result.exit_code == 0
        
        # JSON形式の検証
        output_data = json.loads(result.output)
        
        # 必須フィールドの検証
        assert output_data["status"] == "success"
        assert "summary" in output_data
        assert "results" in output_data
        
        summary = output_data["summary"]
        assert summary["total_files"] == 1
        assert summary["successful"] == 1
        assert summary["failed"] == 0
        
        results = output_data["results"]
        assert len(results) == 1
        
        result_item = results[0]
        assert result_item["input_file"] == str(doc_path)
        assert result_item["status"] == "success"
        assert "output_file" in result_item
        assert "processing_time" in result_item
        assert result_item["processing_time"] > 0


@pytest.mark.contract
class TestCLIConvertErrorContract:
    """エラー契約のテスト"""

    def test_file_not_found_contract(self, cli_contract_runner: CliRunner, mock_cli_convert_command):
        """ファイル未発見エラーの契約テスト"""
        # Given: 存在しないファイルパス
        non_existent_file = "non_existent.docx"
        
        # When: 存在しないファイルをconvert
        result = cli_contract_runner.invoke(mock_cli_convert_command, [non_existent_file])
        
        # Then: エラー契約に従った応答
        assert result.exit_code == 1  # ClickExceptionによる終了
        
        output = result.output
        assert "✗" in output  # エラーマーク
        assert non_existent_file in output
        assert "ファイルが見つかりません" in output
        
        # サマリー表示
        assert "変換完了:" in output
        assert "0ファイル成功" in output
        assert "1ファイル失敗" in output

    def test_unsupported_format_contract(self, cli_contract_runner: CliRunner, tmp_path: Path, mock_cli_convert_command):
        """非対応ファイル形式エラーの契約テスト"""
        # Given: 非対応形式のファイル
        unsupported_file = tmp_path / "test.txt"
        unsupported_file.write_text("test content")
        
        # When: 非対応形式をconvert
        result = cli_contract_runner.invoke(mock_cli_convert_command, [str(unsupported_file)])
        
        # Then: エラー契約に従った応答
        assert result.exit_code == 1  # 変換失敗エラー
        
        output = result.output
        assert "✗" in output
        assert unsupported_file.name in output
        assert "サポートされていないファイル形式" in output

    def test_file_size_exceeded_contract(self, cli_contract_runner: CliRunner, tmp_path: Path, mock_cli_convert_command):
        """ファイルサイズ超過エラーの契約テスト"""
        # Given: サイズ制限を超過する大きなファイル
        large_file = tmp_path / "large_file.docx"
        # 仮想的に大きなファイルとしてテスト
        large_file.write_bytes(b"x" * (600 * 1024))  # 600KB > 500KB制限
        
        # When: 大きなファイルをconvert（サイズチェックを有効にした場合）
        result = cli_contract_runner.invoke(mock_cli_convert_command, [
            "--max-size", "500000",  # 500KB制限
            str(large_file)
        ])
        
        # Then: サイズエラー契約に従った応答
        assert result.exit_code == 1
        
        output = result.output
        assert "✗" in output
        assert large_file.name in output
        assert "ファイルサイズが制限を超過" in output

    def test_processing_timeout_contract(self, cli_contract_runner: CliRunner, contract_test_docs: Dict[str, Path], mock_cli_convert_command):
        """処理時間超過エラーの契約テスト"""
        # Given: Word文書と短いタイムアウト設定
        doc_path = contract_test_docs["word"]
        
        # When: 極端に短いタイムアウトでconvert
        result = cli_contract_runner.invoke(mock_cli_convert_command, [
            "--timeout", "1",  # 1秒タイムアウト
            str(doc_path)
        ])
        
        # Then: 正常処理（モック実装では実際のタイムアウトは発生しない）
        # 実装時にタイムアウト処理が追加される
        assert result.exit_code == 0


@pytest.mark.contract
class TestCLIConvertOptionsContract:
    """オプション契約のテスト"""

    def test_help_display_contract(self, cli_contract_runner: CliRunner, mock_cli_convert_command):
        """ヘルプ表示の契約テスト"""
        # When: --help オプション
        result = cli_contract_runner.invoke(mock_cli_convert_command, ["--help"])
        
        # Then: ヘルプ契約に従った表示
        assert result.exit_code == 0
        
        help_output = result.output
        # 必須要素の確認
        assert "Usage:" in help_output
        assert "convert" in help_output
        assert "Options:" in help_output
        
        # 主要オプションの表示確認
        expected_options = [
            "--output-dir",
            "--format",
            "--config", 
            "--log-file",
            "--timeout",
            "--max-size",
            "--help"
        ]
        
        for option in expected_options:
            assert option in help_output

    def test_config_file_option_contract(self, cli_contract_runner: CliRunner, contract_test_docs: Dict[str, Path], tmp_path: Path, mock_cli_convert_command):
        """設定ファイル指定オプションの契約テスト"""
        # Given: カスタム設定ファイルとWord文書
        config_file = tmp_path / "custom.yaml"
        config_file.write_text("""
        logging:
          level: DEBUG
        output:
          include_metadata: true
        """)
        doc_path = contract_test_docs["word"]
        
        # When: --config オプションでconvert
        result = cli_contract_runner.invoke(mock_cli_convert_command, [
            "--config", str(config_file),
            str(doc_path)
        ])
        
        # Then: 設定ファイルが使用される（実装依存）
        # 基本的な成功確認
        assert result.exit_code == 0

    def test_log_file_option_contract(self, cli_contract_runner: CliRunner, contract_test_docs: Dict[str, Path], tmp_path: Path, mock_cli_convert_command):
        """ログファイル出力オプションの契約テスト"""
        # Given: ログファイルパスとWord文書
        log_file = tmp_path / "conversion.log"
        doc_path = contract_test_docs["word"]
        
        # When: --log-file オプションでconvert
        result = cli_contract_runner.invoke(mock_cli_convert_command, [
            "--log-file", str(log_file),
            str(doc_path)
        ])
        
        # Then: ログファイルが作成される（実装依存）
        assert result.exit_code == 0
        # ログファイルの存在確認は実装後に有効化


@pytest.mark.contract
class TestCLIConvertBatchContract:
    """バッチ処理契約のテスト"""

    def test_mixed_file_processing_contract(self, cli_contract_runner: CliRunner, contract_test_docs: Dict[str, Path], tmp_path: Path, mock_cli_convert_command):
        """混合ファイル処理の契約テスト"""
        # Given: 成功・失敗が混在するファイル群
        valid_doc = contract_test_docs["word"]
        invalid_file = tmp_path / "invalid.txt"
        invalid_file.write_text("invalid content")
        
        files = [str(valid_doc), str(invalid_file)]
        
        # When: 混在ファイルをbatch convert
        result = cli_contract_runner.invoke(mock_cli_convert_command, files)
        
        # Then: 混在結果の契約に従った応答
        assert result.exit_code == 1  # 一部失敗
        
        output = result.output
        # 成功ファイル
        assert valid_doc.name in output
        assert output.count("✓") >= 1
        
        # 失敗ファイル
        assert invalid_file.name in output
        assert output.count("✗") >= 1
        
        # サマリー
        assert "変換完了:" in output
        assert re.search(r"\d+ファイル成功", output)
        assert re.search(r"\d+ファイル失敗", output)

    def test_wildcard_processing_contract(self, cli_contract_runner: CliRunner, tmp_path: Path, mock_cli_convert_command):
        """ワイルドカード処理の契約テスト"""
        # Given: 複数の.docxファイル
        doc1 = tmp_path / "file1.docx"
        doc2 = tmp_path / "file2.docx"
        doc1.write_text("content1")
        doc2.write_text("content2")
        
        # When: ワイルドカード指定でconvert
        # 注意: シェル展開のテストは実装依存
        result = cli_contract_runner.invoke(mock_cli_convert_command, [
            str(tmp_path / "*.docx")
        ])
        
        # Then: 基本的な応答確認
        # 実際のワイルドカード展開は CLI実装とシェルに依存
        # モックでは字面通りファイル名として処理
        assert result.exit_code in [0, 1]  # 実装に応じた終了コード

    def test_empty_file_list_contract(self, cli_contract_runner: CliRunner, mock_cli_convert_command):
        """空ファイルリストの契約テスト"""
        # When: 引数なしでconvert
        result = cli_contract_runner.invoke(mock_cli_convert_command, [])
        
        # Then: 引数エラー
        assert result.exit_code == 2  # Clickの引数エラー
        
        # エラーメッセージの確認
        # Clickの引数エラーではstderr出力される場合があるため、exitcodeで判断
        assert result.exit_code == 2


@pytest.mark.contract
class TestCLIConvertExitCodes:
    """終了コード契約のテスト"""

    def test_success_exit_code(self, cli_contract_runner: CliRunner, contract_test_docs: Dict[str, Path], mock_cli_convert_command):
        """成功時の終了コード契約テスト"""
        # Given: 有効なWord文書
        doc_path = contract_test_docs["word"]
        
        # When: 正常convert
        result = cli_contract_runner.invoke(mock_cli_convert_command, [str(doc_path)])
        
        # Then: 終了コード 0
        assert result.exit_code == 0

    def test_partial_failure_exit_code(self, cli_contract_runner: CliRunner, contract_test_docs: Dict[str, Path], tmp_path: Path, mock_cli_convert_command):
        """一部失敗時の終了コード契約テスト"""
        # Given: 成功・失敗が混在するファイル
        valid_doc = contract_test_docs["word"]
        invalid_file = tmp_path / "invalid.txt"
        invalid_file.write_text("invalid")
        
        # When: 混在convert
        result = cli_contract_runner.invoke(mock_cli_convert_command, [
            str(valid_doc), 
            str(invalid_file)
        ])
        
        # Then: 終了コード 1
        assert result.exit_code == 1

    def test_argument_error_exit_code(self, cli_contract_runner: CliRunner, mock_cli_convert_command):
        """引数エラー時の終了コード契約テスト"""
        # When: 不正なオプション
        result = cli_contract_runner.invoke(mock_cli_convert_command, [
            "--invalid-option", "value"
        ])
        
        # Then: 終了コード 2
        assert result.exit_code == 2

    def test_file_not_found_exit_code(self, cli_contract_runner: CliRunner, mock_cli_convert_command):
        """ファイル未発見時の終了コード契約テスト"""
        # When: 存在しないファイル
        result = cli_contract_runner.invoke(mock_cli_convert_command, [
            "non_existent.docx"
        ])
        
        # Then: 終了コード 1（モック実装ではClickException）
        assert result.exit_code == 1


@pytest.mark.contract
@pytest.mark.slow
class TestCLIConvertIntegrationContract:
    """統合契約のテスト（実ファイル処理）"""

    def test_full_workflow_contract(self, cli_contract_runner: CliRunner, tmp_path: Path):
        """フルワークフロー契約テスト"""
        # Given: 実際の文書ファイル（テストファイクスチャ）
        # 注意: 実際のOffice文書が必要
        
        # 実装後に有効化：
        # - 実際のOffice文書での変換テスト
        # - Markdown出力の品質検証
        # - メタデータ抽出の確認
        # - パフォーマンス要件の確認
        
        pytest.skip("実装完了後に有効化")

    def test_performance_contract(self, cli_contract_runner: CliRunner, tmp_path: Path):
        """パフォーマンス契約テスト"""
        # Given: サンプル文書ファイル
        
        # 実装後に有効化：
        # - 処理時間の測定
        # - メモリ使用量の確認
        # - 大量ファイル処理のテスト
        
        pytest.skip("実装完了後に有効化")