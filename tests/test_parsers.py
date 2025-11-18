"""Tests for conversation parsers."""

import json
import pytest
from datetime import datetime
from pathlib import Path

from src.parsers import (
    ChatGPTParser,
    ClaudeParser,
    detect_format,
    get_parser
)


@pytest.fixture
def chatgpt_export_data():
    """Sample ChatGPT export data."""
    return [
        {
            "id": "conv-123",
            "title": "Python Tutorial",
            "create_time": 1609459200,  # 2021-01-01 00:00:00
            "mapping": {
                "node1": {
                    "message": {
                        "author": {"role": "user"},
                        "content": {"parts": ["How do I write a Python function?"]},
                        "create_time": 1609459200
                    }
                },
                "node2": {
                    "message": {
                        "author": {"role": "assistant"},
                        "content": {"parts": ["Here's how to write a Python function..."]},
                        "create_time": 1609459260
                    }
                }
            }
        }
    ]


@pytest.fixture
def claude_export_data():
    """Sample Claude export data."""
    return [
        {
            "uuid": "claude-123",
            "name": "Coding Help",
            "created_at": "2021-01-01T00:00:00.000Z",
            "chat_messages": [
                {
                    "sender": "human",
                    "text": "Can you help me with my code?",
                    "created_at": "2021-01-01T00:00:00.000Z"
                },
                {
                    "sender": "assistant",
                    "text": "Of course! What do you need help with?",
                    "created_at": "2021-01-01T00:01:00.000Z"
                }
            ]
        }
    ]


@pytest.fixture
def chatgpt_export_file(tmp_path, chatgpt_export_data):
    """Create a temporary ChatGPT export file."""
    file_path = tmp_path / "chatgpt_export.json"
    with open(file_path, 'w') as f:
        json.dump(chatgpt_export_data, f)
    return file_path


@pytest.fixture
def claude_export_file(tmp_path, claude_export_data):
    """Create a temporary Claude export file."""
    file_path = tmp_path / "claude_export.json"
    with open(file_path, 'w') as f:
        json.dump(claude_export_data, f)
    return file_path


class TestChatGPTParser:
    """Tests for ChatGPT parser."""

    def test_parse_basic(self, chatgpt_export_file):
        """Test basic parsing of ChatGPT export."""
        parser = ChatGPTParser()
        conversations = parser.parse(str(chatgpt_export_file))

        assert len(conversations) == 1
        conv = conversations[0]

        assert conv['id'] == 'conv-123'
        assert conv['title'] == 'Python Tutorial'
        assert isinstance(conv['created_at'], datetime)
        assert len(conv['messages']) == 2

    def test_parse_messages(self, chatgpt_export_file):
        """Test message extraction from ChatGPT export."""
        parser = ChatGPTParser()
        conversations = parser.parse(str(chatgpt_export_file))

        messages = conversations[0]['messages']
        assert messages[0]['role'] == 'user'
        assert 'Python function' in messages[0]['content']
        assert messages[1]['role'] == 'assistant'

    def test_parse_empty_mapping(self, tmp_path):
        """Test parsing with empty mapping."""
        data = [{
            "id": "empty",
            "title": "Empty",
            "create_time": 0,
            "mapping": {}
        }]

        file_path = tmp_path / "empty.json"
        with open(file_path, 'w') as f:
            json.dump(data, f)

        parser = ChatGPTParser()
        conversations = parser.parse(str(file_path))

        # Should not include conversations with no messages
        assert len(conversations) == 0

    def test_parse_invalid_conversation(self, tmp_path):
        """Test parsing with malformed conversation data."""
        data = [
            {"id": "valid", "title": "Valid", "create_time": 0, "mapping": {
                "n1": {"message": {"author": {"role": "user"},
                                  "content": {"parts": ["test"]},
                                  "create_time": 0}}
            }},
            {"invalid": "data"},  # Missing required fields
        ]

        file_path = tmp_path / "mixed.json"
        with open(file_path, 'w') as f:
            json.dump(data, f)

        parser = ChatGPTParser()
        conversations = parser.parse(str(file_path))

        # Should parse valid conversation and skip invalid
        assert len(conversations) == 1
        assert conversations[0]['id'] == 'valid'


class TestClaudeParser:
    """Tests for Claude parser."""

    def test_parse_basic(self, claude_export_file):
        """Test basic parsing of Claude export."""
        parser = ClaudeParser()
        conversations = parser.parse(str(claude_export_file))

        assert len(conversations) == 1
        conv = conversations[0]

        assert conv['id'] == 'claude-123'
        assert conv['title'] == 'Coding Help'
        assert isinstance(conv['created_at'], datetime)
        assert len(conv['messages']) == 2

    def test_parse_messages(self, claude_export_file):
        """Test message extraction from Claude export."""
        parser = ClaudeParser()
        conversations = parser.parse(str(claude_export_file))

        messages = conversations[0]['messages']
        assert messages[0]['role'] == 'human'
        assert 'help me with my code' in messages[0]['content']
        assert messages[1]['role'] == 'assistant'

    def test_parse_empty_messages(self, tmp_path):
        """Test parsing with empty messages."""
        data = [{
            "uuid": "empty",
            "name": "Empty",
            "created_at": "2021-01-01T00:00:00.000Z",
            "chat_messages": []
        }]

        file_path = tmp_path / "empty.json"
        with open(file_path, 'w') as f:
            json.dump(data, f)

        parser = ClaudeParser()
        conversations = parser.parse(str(file_path))

        # Should not include conversations with no messages
        assert len(conversations) == 0

    def test_parse_single_conversation(self, tmp_path):
        """Test parsing single conversation (not in list)."""
        data = {
            "uuid": "single",
            "name": "Single",
            "created_at": "2021-01-01T00:00:00.000Z",
            "chat_messages": [
                {"sender": "human", "text": "Hello", "created_at": "2021-01-01T00:00:00.000Z"}
            ]
        }

        file_path = tmp_path / "single.json"
        with open(file_path, 'w') as f:
            json.dump(data, f)

        parser = ClaudeParser()
        conversations = parser.parse(str(file_path))

        assert len(conversations) == 1
        assert conversations[0]['id'] == 'single'


class TestFormatDetection:
    """Tests for format detection."""

    def test_detect_chatgpt(self, chatgpt_export_file):
        """Test detection of ChatGPT format."""
        format_type = detect_format(str(chatgpt_export_file))
        assert format_type == 'chatgpt'

    def test_detect_claude(self, claude_export_file):
        """Test detection of Claude format."""
        format_type = detect_format(str(claude_export_file))
        assert format_type == 'claude'

    def test_detect_invalid(self, tmp_path):
        """Test detection of invalid format."""
        data = [{"unknown": "format"}]
        file_path = tmp_path / "unknown.json"
        with open(file_path, 'w') as f:
            json.dump(data, f)

        format_type = detect_format(str(file_path))
        assert format_type is None

    def test_detect_nonexistent_file(self):
        """Test detection with non-existent file."""
        format_type = detect_format("/nonexistent/file.json")
        assert format_type is None


class TestGetParser:
    """Tests for parser factory."""

    def test_get_chatgpt_parser(self):
        """Test getting ChatGPT parser."""
        parser = get_parser('chatgpt')
        assert isinstance(parser, ChatGPTParser)

    def test_get_claude_parser(self):
        """Test getting Claude parser."""
        parser = get_parser('claude')
        assert isinstance(parser, ClaudeParser)

    def test_get_parser_case_insensitive(self):
        """Test parser factory is case-insensitive."""
        parser1 = get_parser('ChatGPT')
        parser2 = get_parser('CLAUDE')

        assert isinstance(parser1, ChatGPTParser)
        assert isinstance(parser2, ClaudeParser)

    def test_get_parser_invalid(self):
        """Test getting parser with invalid format."""
        with pytest.raises(ValueError):
            get_parser('invalid')
