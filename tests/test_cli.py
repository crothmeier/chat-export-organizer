"""Tests for CLI commands."""

import json
import pytest
from click.testing import CliRunner
from pathlib import Path
from unittest.mock import patch, Mock

from src.cli import cli, organize, stats


@pytest.fixture
def runner():
    """Create a CLI test runner."""
    return CliRunner()


@pytest.fixture
def sample_export_file(tmp_path):
    """Create a sample export file for testing."""
    data = [{
        "id": "test-conv",
        "title": "Test",
        "create_time": 1609459200,
        "mapping": {
            "n1": {
                "message": {
                    "author": {"role": "user"},
                    "content": {"parts": ["Test"]},
                    "create_time": 1609459200
                }
            }
        }
    }]

    file_path = tmp_path / "export.json"
    with open(file_path, 'w') as f:
        json.dump(data, f)

    return str(file_path)


class TestCLI:
    """Tests for CLI commands."""

    def test_cli_version(self, runner):
        """Test CLI version command."""
        result = runner.invoke(cli, ['--version'])
        assert result.exit_code == 0
        assert '0.1.0' in result.output

    def test_cli_help(self, runner):
        """Test CLI help command."""
        result = runner.invoke(cli, ['--help'])
        assert result.exit_code == 0
        assert 'Chat Export Organizer' in result.output


class TestOrganizeCommand:
    """Tests for organize command."""

    @patch('src.cli.ChatExportOrganizer')
    def test_organize_basic(self, mock_organizer_class, runner, sample_export_file, tmp_path):
        """Test basic organize command."""
        # Mock organizer
        mock_organizer = Mock()
        mock_organizer.load_export.return_value = 1
        mock_organizer.extract_topics.return_value = {'test-conv': 'Test Topic'}
        mock_organizer.organize.return_value = {'Test Topic': ['file.md']}
        mock_organizer.get_stats.return_value = {
            'total_conversations': 1,
            'total_messages': 1,
            'avg_messages_per_conversation': 1.0,
            'topic_distribution': {'Test Topic': 1}
        }
        mock_organizer_class.return_value = mock_organizer

        output_dir = str(tmp_path / "output")

        result = runner.invoke(organize, [
            sample_export_file,
            '--output', output_dir,
            '--api-key', 'test-key'
        ])

        assert result.exit_code == 0
        assert 'Successfully organized' in result.output

    @patch('src.cli.ChatExportOrganizer')
    def test_organize_with_format(self, mock_organizer_class, runner, sample_export_file, tmp_path):
        """Test organize with explicit format."""
        mock_organizer = Mock()
        mock_organizer.load_export.return_value = 1
        mock_organizer.extract_topics.return_value = {}
        mock_organizer.organize.return_value = {}
        mock_organizer.get_stats.return_value = {
            'total_conversations': 1,
            'total_messages': 1,
            'avg_messages_per_conversation': 1.0
        }
        mock_organizer_class.return_value = mock_organizer

        output_dir = str(tmp_path / "output")

        result = runner.invoke(organize, [
            sample_export_file,
            '--output', output_dir,
            '--format', 'chatgpt',
            '--api-key', 'test-key'
        ])

        assert result.exit_code == 0
        mock_organizer.load_export.assert_called_once_with(sample_export_file, 'chatgpt')

    def test_organize_no_api_key(self, runner, sample_export_file):
        """Test organize without API key."""
        result = runner.invoke(organize, [sample_export_file])

        assert result.exit_code == 1
        assert 'ANTHROPIC_API_KEY not found' in result.output

    @patch.dict('os.environ', {'ANTHROPIC_API_KEY': 'env-key'})
    @patch('src.cli.ChatExportOrganizer')
    def test_organize_api_key_from_env(self, mock_organizer_class, runner, sample_export_file, tmp_path):
        """Test organize with API key from environment."""
        mock_organizer = Mock()
        mock_organizer.load_export.return_value = 1
        mock_organizer.extract_topics.return_value = {}
        mock_organizer.organize.return_value = {}
        mock_organizer.get_stats.return_value = {
            'total_conversations': 1,
            'total_messages': 1,
            'avg_messages_per_conversation': 1.0
        }
        mock_organizer_class.return_value = mock_organizer

        output_dir = str(tmp_path / "output")

        result = runner.invoke(organize, [
            sample_export_file,
            '--output', output_dir
        ], env={'ANTHROPIC_API_KEY': 'env-key'})

        assert result.exit_code == 0

    @patch('src.cli.ChatExportOrganizer')
    def test_organize_file_not_found(self, mock_organizer_class, runner):
        """Test organize with non-existent file."""
        mock_organizer = Mock()
        mock_organizer.load_export.side_effect = FileNotFoundError("File not found")
        mock_organizer_class.return_value = mock_organizer

        result = runner.invoke(organize, [
            '/nonexistent/file.json',
            '--api-key', 'test-key'
        ])

        assert result.exit_code == 1
        assert 'Error' in result.output

    @patch('src.cli.ChatExportOrganizer')
    def test_organize_invalid_format(self, mock_organizer_class, runner, sample_export_file):
        """Test organize with invalid format."""
        mock_organizer = Mock()
        mock_organizer.load_export.side_effect = ValueError("Invalid format")
        mock_organizer_class.return_value = mock_organizer

        result = runner.invoke(organize, [
            sample_export_file,
            '--api-key', 'test-key'
        ])

        assert result.exit_code == 1
        assert 'Error' in result.output


class TestStatsCommand:
    """Tests for stats command."""

    @patch('src.cli.ChatExportOrganizer')
    def test_stats_basic(self, mock_organizer_class, runner, sample_export_file):
        """Test basic stats command."""
        from datetime import datetime

        mock_organizer = Mock()
        mock_organizer.load_export.return_value = 1
        mock_organizer.get_stats.return_value = {
            'total_conversations': 1,
            'total_messages': 5,
            'avg_messages_per_conversation': 5.0,
            'earliest_conversation': datetime(2021, 1, 1),
            'latest_conversation': datetime(2021, 12, 31)
        }
        mock_organizer_class.return_value = mock_organizer

        result = runner.invoke(stats, [sample_export_file])

        assert result.exit_code == 0
        assert 'Loaded 1 conversations' in result.output
        assert 'Total Conversations' in result.output
        assert 'Total Messages' in result.output

    @patch('src.cli.ChatExportOrganizer')
    def test_stats_with_format(self, mock_organizer_class, runner, sample_export_file):
        """Test stats with explicit format."""
        mock_organizer = Mock()
        mock_organizer.load_export.return_value = 1
        mock_organizer.get_stats.return_value = {
            'total_conversations': 1,
            'total_messages': 1,
            'avg_messages_per_conversation': 1.0,
            'earliest_conversation': None,
            'latest_conversation': None
        }
        mock_organizer_class.return_value = mock_organizer

        result = runner.invoke(stats, [
            sample_export_file,
            '--format', 'claude'
        ])

        assert result.exit_code == 0
        mock_organizer.load_export.assert_called_once_with(sample_export_file, 'claude')

    @patch('src.cli.ChatExportOrganizer')
    def test_stats_file_not_found(self, mock_organizer_class, runner):
        """Test stats with non-existent file."""
        mock_organizer = Mock()
        mock_organizer.load_export.side_effect = FileNotFoundError("File not found")
        mock_organizer_class.return_value = mock_organizer

        result = runner.invoke(stats, ['/nonexistent/file.json'])

        assert result.exit_code == 1
        assert 'Error' in result.output

    def test_stats_no_file(self, runner):
        """Test stats without file argument."""
        result = runner.invoke(stats, [])

        assert result.exit_code != 0  # Should fail due to missing argument


class TestProgressCallbacks:
    """Tests for progress tracking in CLI."""

    @patch('src.cli.ChatExportOrganizer')
    def test_organize_progress_updates(self, mock_organizer_class, runner, sample_export_file, tmp_path):
        """Test that organize command uses progress callbacks."""
        mock_organizer = Mock()
        mock_organizer.load_export.return_value = 2

        # Capture progress callbacks
        extract_callback = None
        organize_callback = None

        def mock_extract_topics(progress_callback=None):
            nonlocal extract_callback
            extract_callback = progress_callback
            if progress_callback:
                progress_callback(1, 2)
                progress_callback(2, 2)
            return {'conv1': 'Topic1', 'conv2': 'Topic2'}

        def mock_organize(output_dir, progress_callback=None):
            nonlocal organize_callback
            organize_callback = progress_callback
            if progress_callback:
                progress_callback(1, 2)
                progress_callback(2, 2)
            return {'Topic1': ['f1.md'], 'Topic2': ['f2.md']}

        mock_organizer.extract_topics.side_effect = mock_extract_topics
        mock_organizer.organize.side_effect = mock_organize
        mock_organizer.get_stats.return_value = {
            'total_conversations': 2,
            'total_messages': 4,
            'avg_messages_per_conversation': 2.0,
            'topic_distribution': {'Topic1': 1, 'Topic2': 1}
        }
        mock_organizer_class.return_value = mock_organizer

        output_dir = str(tmp_path / "output")

        result = runner.invoke(organize, [
            sample_export_file,
            '--output', output_dir,
            '--api-key', 'test-key'
        ])

        assert result.exit_code == 0
        # Verify callbacks were provided
        assert extract_callback is not None
        assert organize_callback is not None
