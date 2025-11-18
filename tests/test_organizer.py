"""Tests for ChatExportOrganizer."""

import json
import pytest
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from src.organizer import ChatExportOrganizer


@pytest.fixture
def sample_conversations():
    """Sample parsed conversations."""
    return [
        {
            'id': 'conv1',
            'title': 'Python Help',
            'created_at': datetime(2021, 1, 1),
            'messages': [
                {'role': 'user', 'content': 'How do I use Python?', 'created_at': datetime(2021, 1, 1)},
                {'role': 'assistant', 'content': 'Python is...', 'created_at': datetime(2021, 1, 1)}
            ]
        },
        {
            'id': 'conv2',
            'title': 'JavaScript Question',
            'created_at': datetime(2021, 1, 2),
            'messages': [
                {'role': 'user', 'content': 'What is async?', 'created_at': datetime(2021, 1, 2)},
                {'role': 'assistant', 'content': 'Async allows...', 'created_at': datetime(2021, 1, 2)}
            ]
        }
    ]


@pytest.fixture
def chatgpt_export_file(tmp_path):
    """Create a sample ChatGPT export file."""
    data = [{
        "id": "test-conv",
        "title": "Test Conversation",
        "create_time": 1609459200,
        "mapping": {
            "node1": {
                "message": {
                    "author": {"role": "user"},
                    "content": {"parts": ["Test message"]},
                    "create_time": 1609459200
                }
            }
        }
    }]

    file_path = tmp_path / "export.json"
    with open(file_path, 'w') as f:
        json.dump(data, f)

    return str(file_path)


class TestChatExportOrganizer:
    """Tests for ChatExportOrganizer class."""

    def test_init_no_api_key(self):
        """Test initialization without API key."""
        organizer = ChatExportOrganizer()
        assert organizer.api_key is None
        assert organizer.conversations == []
        assert organizer.topic_mapping == {}

    def test_init_with_api_key(self):
        """Test initialization with API key."""
        organizer = ChatExportOrganizer(api_key="test-key")
        assert organizer.api_key == "test-key"

    def test_load_export_basic(self, chatgpt_export_file):
        """Test loading export file."""
        organizer = ChatExportOrganizer()
        num_loaded = organizer.load_export(chatgpt_export_file, format_type='chatgpt')

        assert num_loaded == 1
        assert len(organizer.conversations) == 1
        assert organizer.conversations[0]['id'] == 'test-conv'

    def test_load_export_auto_detect(self, chatgpt_export_file):
        """Test loading with auto-detection."""
        organizer = ChatExportOrganizer()
        num_loaded = organizer.load_export(chatgpt_export_file)

        assert num_loaded == 1

    def test_load_export_file_not_found(self):
        """Test loading non-existent file."""
        organizer = ChatExportOrganizer()

        with pytest.raises(FileNotFoundError):
            organizer.load_export("/nonexistent/file.json")

    def test_load_export_invalid_format(self, tmp_path):
        """Test loading file with invalid format."""
        data = [{"invalid": "format"}]
        file_path = tmp_path / "invalid.json"
        with open(file_path, 'w') as f:
            json.dump(data, f)

        organizer = ChatExportOrganizer()

        with pytest.raises(ValueError):
            organizer.load_export(str(file_path))

    @patch('src.organizer.TopicExtractor')
    def test_extract_topics(self, mock_extractor_class, sample_conversations):
        """Test topic extraction."""
        # Mock the topic extractor
        mock_extractor = Mock()
        mock_extractor.extract_topics_batch.return_value = {
            'conv1': 'Python Programming',
            'conv2': 'JavaScript Async'
        }
        mock_extractor_class.return_value = mock_extractor

        organizer = ChatExportOrganizer(api_key="test-key")
        organizer.conversations = sample_conversations

        topics = organizer.extract_topics()

        assert len(topics) == 2
        assert topics['conv1'] == 'Python Programming'
        assert topics['conv2'] == 'JavaScript Async'

    def test_extract_topics_no_conversations(self):
        """Test extracting topics without loaded conversations."""
        organizer = ChatExportOrganizer(api_key="test-key")

        with pytest.raises(RuntimeError):
            organizer.extract_topics()

    @patch('src.organizer.TopicExtractor')
    def test_extract_topics_with_progress(self, mock_extractor_class, sample_conversations):
        """Test topic extraction with progress callback."""
        mock_extractor = Mock()
        mock_extractor.extract_topics_batch.return_value = {
            'conv1': 'Topic 1',
            'conv2': 'Topic 2'
        }
        mock_extractor_class.return_value = mock_extractor

        organizer = ChatExportOrganizer(api_key="test-key")
        organizer.conversations = sample_conversations

        progress_calls = []

        def progress_callback(current, total):
            progress_calls.append((current, total))

        organizer.extract_topics(progress_callback=progress_callback)

        # Verify progress callback was passed to extractor
        mock_extractor.extract_topics_batch.assert_called_once()

    @patch('src.organizer.save_conversation_to_file')
    @patch('src.organizer.create_directory_structure')
    def test_organize(self, mock_create_dirs, mock_save_file, sample_conversations):
        """Test organizing conversations."""
        mock_create_dirs.return_value = {
            'Python Programming': '/tmp/output/Python Programming',
            'JavaScript Async': '/tmp/output/JavaScript Async'
        }
        mock_save_file.side_effect = [
            '/tmp/output/Python Programming/conv1.md',
            '/tmp/output/JavaScript Async/conv2.md'
        ]

        organizer = ChatExportOrganizer()
        organizer.conversations = sample_conversations
        organizer.topic_mapping = {
            'conv1': 'Python Programming',
            'conv2': 'JavaScript Async'
        }

        saved_files = organizer.organize('/tmp/output')

        assert len(saved_files) == 2
        assert len(saved_files['Python Programming']) == 1
        assert len(saved_files['JavaScript Async']) == 1

    def test_organize_no_topics(self):
        """Test organizing without extracted topics."""
        organizer = ChatExportOrganizer()
        organizer.conversations = []

        with pytest.raises(RuntimeError):
            organizer.organize('/tmp/output')

    def test_get_stats(self, sample_conversations):
        """Test getting conversation statistics."""
        organizer = ChatExportOrganizer()
        organizer.conversations = sample_conversations

        stats = organizer.get_stats()

        assert stats['total_conversations'] == 2
        assert stats['total_messages'] == 4
        assert stats['avg_messages_per_conversation'] == 2.0
        assert stats['earliest_conversation'] == datetime(2021, 1, 1)
        assert stats['latest_conversation'] == datetime(2021, 1, 2)

    def test_get_stats_with_topics(self, sample_conversations):
        """Test getting stats with topic distribution."""
        organizer = ChatExportOrganizer()
        organizer.conversations = sample_conversations
        organizer.topic_mapping = {
            'conv1': 'Python',
            'conv2': 'Python'  # Both in same topic
        }

        stats = organizer.get_stats()

        assert 'topic_distribution' in stats
        assert stats['topic_distribution']['Python'] == 2

    def test_get_stats_empty(self):
        """Test getting stats with no conversations."""
        organizer = ChatExportOrganizer()

        stats = organizer.get_stats()

        assert stats['total_conversations'] == 0
        assert stats['total_messages'] == 0

    @patch('src.organizer.TopicExtractor')
    @patch('src.organizer.save_conversation_to_file')
    @patch('src.organizer.create_directory_structure')
    def test_organize_all(self, mock_create_dirs, mock_save_file,
                         mock_extractor_class, chatgpt_export_file):
        """Test complete workflow."""
        # Mock topic extractor
        mock_extractor = Mock()
        mock_extractor.extract_topics_batch.return_value = {'test-conv': 'Test Topic'}
        mock_extractor_class.return_value = mock_extractor

        # Mock file operations
        mock_create_dirs.return_value = {'Test Topic': '/tmp/output/Test Topic'}
        mock_save_file.return_value = '/tmp/output/Test Topic/conv.md'

        organizer = ChatExportOrganizer(api_key="test-key")

        result = organizer.organize_all(
            chatgpt_export_file,
            '/tmp/output',
            format_type='chatgpt'
        )

        assert result['num_conversations'] == 1
        assert 'stats' in result
        assert 'saved_files' in result

    @patch('src.organizer.TopicExtractor')
    @patch('src.organizer.save_conversation_to_file')
    @patch('src.organizer.create_directory_structure')
    def test_organize_all_with_progress(self, mock_create_dirs, mock_save_file,
                                       mock_extractor_class, chatgpt_export_file):
        """Test complete workflow with progress callback."""
        mock_extractor = Mock()
        mock_extractor.extract_topics_batch.return_value = {'test-conv': 'Test'}
        mock_extractor_class.return_value = mock_extractor

        mock_create_dirs.return_value = {'Test': '/tmp/output/Test'}
        mock_save_file.return_value = '/tmp/output/Test/conv.md'

        organizer = ChatExportOrganizer(api_key="test-key")

        progress_calls = []

        def progress_callback(current, total, message=None):
            progress_calls.append((current, total, message))

        result = organizer.organize_all(
            chatgpt_export_file,
            '/tmp/output',
            progress_callback=progress_callback
        )

        assert len(progress_calls) == 3  # load, extract, organize
