"""Tests for utility functions."""

import pytest
from pathlib import Path
from datetime import datetime

from src.utils import (
    sanitize_filename,
    create_directory_structure,
    format_conversation_as_markdown,
    save_conversation_to_file,
    get_conversation_stats,
    get_topic_distribution,
    ensure_directory_exists,
    validate_file_path
)


class TestSanitizeFilename:
    """Tests for sanitize_filename function."""

    def test_basic_sanitization(self):
        """Test basic filename sanitization."""
        result = sanitize_filename("Hello World")
        assert result == "Hello World"

    def test_remove_invalid_characters(self):
        """Test removal of invalid characters."""
        result = sanitize_filename('file<>:"/\\|?*name')
        assert '<' not in result
        assert '>' not in result
        assert '"' not in result

    def test_collapse_spaces(self):
        """Test collapsing multiple spaces."""
        result = sanitize_filename("too    many     spaces")
        assert result == "too many spaces"

    def test_limit_length(self):
        """Test filename length limitation."""
        long_name = "a" * 300
        result = sanitize_filename(long_name)
        assert len(result) <= 200

    def test_empty_string(self):
        """Test empty string returns 'untitled'."""
        result = sanitize_filename("")
        assert result == "untitled"

    def test_whitespace_only(self):
        """Test whitespace-only string."""
        result = sanitize_filename("   ")
        assert result == "untitled"


class TestCreateDirectoryStructure:
    """Tests for create_directory_structure function."""

    def test_create_basic_structure(self, tmp_path):
        """Test creating basic directory structure."""
        topics = ["Python", "JavaScript", "Data Science"]
        result = create_directory_structure(str(tmp_path), topics)

        assert len(result) == 3
        for topic in topics:
            assert topic in result
            assert Path(result[topic]).exists()

    def test_create_nested_structure(self, tmp_path):
        """Test creating structure in nested path."""
        base = tmp_path / "nested" / "path"
        topics = ["Topic1"]
        result = create_directory_structure(str(base), topics)

        assert Path(result["Topic1"]).exists()

    def test_duplicate_topics(self, tmp_path):
        """Test handling duplicate topics."""
        topics = ["Python", "Python"]
        result = create_directory_structure(str(tmp_path), topics)

        # Should create both directories (one might have a suffix)
        assert len(result) >= 1


class TestFormatConversationAsMarkdown:
    """Tests for format_conversation_as_markdown function."""

    def test_basic_formatting(self):
        """Test basic markdown formatting."""
        conv = {
            'title': 'Test Conversation',
            'id': 'test-123',
            'created_at': datetime(2021, 1, 1, 12, 0, 0),
            'messages': [
                {
                    'role': 'user',
                    'content': 'Hello',
                    'created_at': datetime(2021, 1, 1, 12, 0, 0)
                }
            ]
        }

        result = format_conversation_as_markdown(conv)

        assert '# Test Conversation' in result
        assert 'test-123' in result
        assert '2021-01-01' in result
        assert 'Hello' in result

    def test_multiple_messages(self):
        """Test formatting with multiple messages."""
        conv = {
            'title': 'Multi Message',
            'id': 'multi-123',
            'created_at': datetime(2021, 1, 1),
            'messages': [
                {'role': 'user', 'content': 'First', 'created_at': datetime(2021, 1, 1)},
                {'role': 'assistant', 'content': 'Second', 'created_at': datetime(2021, 1, 1)},
                {'role': 'user', 'content': 'Third', 'created_at': datetime(2021, 1, 1)}
            ]
        }

        result = format_conversation_as_markdown(conv)

        assert 'First' in result
        assert 'Second' in result
        assert 'Third' in result
        assert result.count('##') >= 3  # At least 3 role headers

    def test_role_formatting(self):
        """Test role name formatting."""
        conv = {
            'title': 'Roles',
            'id': 'roles-123',
            'created_at': datetime(2021, 1, 1),
            'messages': [
                {'role': 'user', 'content': 'Test', 'created_at': datetime(2021, 1, 1)},
                {'role': 'assistant', 'content': 'Test', 'created_at': datetime(2021, 1, 1)}
            ]
        }

        result = format_conversation_as_markdown(conv)

        assert '## User' in result
        assert '## Assistant' in result


class TestSaveConversationToFile:
    """Tests for save_conversation_to_file function."""

    def test_save_basic(self, tmp_path):
        """Test saving a conversation to file."""
        conv = {
            'title': 'Test Save',
            'id': 'save-123',
            'created_at': datetime(2021, 1, 1, 15, 30, 0),
            'messages': [
                {'role': 'user', 'content': 'Save test', 'created_at': datetime(2021, 1, 1)}
            ]
        }

        file_path = save_conversation_to_file(conv, str(tmp_path))

        assert Path(file_path).exists()
        assert '20210101_153000' in file_path
        assert 'Test Save' in file_path

    def test_save_with_sanitization(self, tmp_path):
        """Test saving with filename sanitization."""
        conv = {
            'title': 'Invalid<>Characters',
            'id': 'invalid-123',
            'created_at': datetime(2021, 1, 1),
            'messages': [
                {'role': 'user', 'content': 'Test', 'created_at': datetime(2021, 1, 1)}
            ]
        }

        file_path = save_conversation_to_file(conv, str(tmp_path))

        assert Path(file_path).exists()
        assert '<' not in file_path
        assert '>' not in file_path

    def test_save_duplicate_names(self, tmp_path):
        """Test saving with duplicate names."""
        conv1 = {
            'title': 'Same Title',
            'id': '1',
            'created_at': datetime(2021, 1, 1, 12, 0, 0),
            'messages': [{'role': 'user', 'content': 'A', 'created_at': datetime(2021, 1, 1)}]
        }
        conv2 = {
            'title': 'Same Title',
            'id': '2',
            'created_at': datetime(2021, 1, 1, 12, 0, 0),
            'messages': [{'role': 'user', 'content': 'B', 'created_at': datetime(2021, 1, 1)}]
        }

        path1 = save_conversation_to_file(conv1, str(tmp_path))
        path2 = save_conversation_to_file(conv2, str(tmp_path))

        assert path1 != path2
        assert Path(path1).exists()
        assert Path(path2).exists()


class TestGetConversationStats:
    """Tests for get_conversation_stats function."""

    def test_empty_list(self):
        """Test stats with empty conversation list."""
        stats = get_conversation_stats([])

        assert stats['total_conversations'] == 0
        assert stats['total_messages'] == 0
        assert stats['avg_messages_per_conversation'] == 0

    def test_basic_stats(self):
        """Test basic statistics calculation."""
        convs = [
            {
                'id': '1',
                'created_at': datetime(2021, 1, 1),
                'messages': [{'role': 'user', 'content': 'a'}] * 5
            },
            {
                'id': '2',
                'created_at': datetime(2021, 12, 31),
                'messages': [{'role': 'user', 'content': 'b'}] * 3
            }
        ]

        stats = get_conversation_stats(convs)

        assert stats['total_conversations'] == 2
        assert stats['total_messages'] == 8
        assert stats['avg_messages_per_conversation'] == 4.0
        assert stats['earliest_conversation'] == datetime(2021, 1, 1)
        assert stats['latest_conversation'] == datetime(2021, 12, 31)

    def test_missing_dates(self):
        """Test stats with missing dates."""
        convs = [
            {
                'id': '1',
                'messages': [{'role': 'user', 'content': 'a'}]
            }
        ]

        stats = get_conversation_stats(convs)

        assert stats['earliest_conversation'] is None
        assert stats['latest_conversation'] is None


class TestGetTopicDistribution:
    """Tests for get_topic_distribution function."""

    def test_basic_distribution(self):
        """Test basic topic distribution."""
        mapping = {
            'conv1': 'Python',
            'conv2': 'Python',
            'conv3': 'JavaScript',
            'conv4': 'Python'
        }

        dist = get_topic_distribution(mapping)

        assert dist['Python'] == 3
        assert dist['JavaScript'] == 1

    def test_sorted_by_count(self):
        """Test that distribution is sorted by count."""
        mapping = {
            'c1': 'A',
            'c2': 'B',
            'c3': 'B',
            'c4': 'C',
            'c5': 'C',
            'c6': 'C'
        }

        dist = get_topic_distribution(mapping)
        counts = list(dist.values())

        assert counts == sorted(counts, reverse=True)

    def test_empty_mapping(self):
        """Test with empty mapping."""
        dist = get_topic_distribution({})
        assert len(dist) == 0


class TestEnsureDirectoryExists:
    """Tests for ensure_directory_exists function."""

    def test_create_directory(self, tmp_path):
        """Test creating a new directory."""
        new_dir = tmp_path / "new" / "nested" / "dir"
        ensure_directory_exists(str(new_dir))

        assert new_dir.exists()
        assert new_dir.is_dir()

    def test_existing_directory(self, tmp_path):
        """Test with existing directory."""
        existing = tmp_path / "existing"
        existing.mkdir()

        ensure_directory_exists(str(existing))

        assert existing.exists()


class TestValidateFilePath:
    """Tests for validate_file_path function."""

    def test_valid_file(self, tmp_path):
        """Test with valid file."""
        test_file = tmp_path / "test.txt"
        test_file.write_text("test")

        assert validate_file_path(str(test_file)) is True

    def test_nonexistent_file(self):
        """Test with non-existent file."""
        assert validate_file_path("/nonexistent/file.txt") is False

    def test_directory_not_file(self, tmp_path):
        """Test with directory instead of file."""
        assert validate_file_path(str(tmp_path)) is False

    def test_invalid_path(self):
        """Test with invalid path."""
        assert validate_file_path("") is False
