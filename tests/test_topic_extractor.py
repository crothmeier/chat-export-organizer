"""Tests for topic extraction."""

import pytest
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

from src.topic_extractor import TopicExtractor


@pytest.fixture
def sample_conversation():
    """Sample conversation for testing."""
    return {
        'id': 'test-123',
        'title': 'Python Programming',
        'created_at': datetime(2021, 1, 1),
        'messages': [
            {
                'role': 'user',
                'content': 'How do I write a Python function?',
                'created_at': datetime(2021, 1, 1)
            },
            {
                'role': 'assistant',
                'content': 'Here is how you write a Python function...',
                'created_at': datetime(2021, 1, 1)
            }
        ]
    }


@pytest.fixture
def mock_anthropic_client():
    """Mock Anthropic client."""
    with patch('src.topic_extractor.Anthropic') as mock:
        yield mock


class TestTopicExtractor:
    """Tests for TopicExtractor class."""

    def test_init_with_api_key(self, mock_anthropic_client):
        """Test initialization with API key."""
        extractor = TopicExtractor(api_key="test-key")

        assert extractor.api_key == "test-key"
        assert extractor.model == "claude-3-5-haiku-20241022"

    def test_init_without_api_key(self, mock_anthropic_client):
        """Test initialization without API key raises error."""
        with pytest.raises(ValueError, match="ANTHROPIC_API_KEY"):
            TopicExtractor()

    @patch.dict('os.environ', {'ANTHROPIC_API_KEY': 'env-key'})
    def test_init_from_env(self, mock_anthropic_client):
        """Test initialization from environment variable."""
        extractor = TopicExtractor()

        assert extractor.api_key == "env-key"

    def test_init_custom_model(self, mock_anthropic_client):
        """Test initialization with custom model."""
        extractor = TopicExtractor(api_key="test-key", model="custom-model")

        assert extractor.model == "custom-model"

    def test_extract_topic_basic(self, mock_anthropic_client, sample_conversation):
        """Test basic topic extraction."""
        # Mock the API response
        mock_content = Mock()
        mock_content.text = "Python Programming"

        mock_response = Mock()
        mock_response.content = [mock_content]

        mock_client = Mock()
        mock_client.messages.create.return_value = mock_response
        mock_anthropic_client.return_value = mock_client

        extractor = TopicExtractor(api_key="test-key")
        topic = extractor.extract_topic(sample_conversation)

        assert topic == "Python Programming"
        mock_client.messages.create.assert_called_once()

    def test_extract_topic_empty_conversation(self, mock_anthropic_client):
        """Test topic extraction with empty conversation."""
        conv = {
            'id': 'empty',
            'messages': []
        }

        extractor = TopicExtractor(api_key="test-key")
        topic = extractor.extract_topic(conv)

        assert topic == "Empty Conversation"

    def test_extract_topic_max_messages(self, mock_anthropic_client):
        """Test topic extraction respects max_messages."""
        conv = {
            'id': 'many-msgs',
            'messages': [
                {'role': 'user', 'content': f'Message {i}', 'created_at': datetime(2021, 1, 1)}
                for i in range(10)
            ]
        }

        mock_content = Mock()
        mock_content.text = "Test Topic"
        mock_response = Mock()
        mock_response.content = [mock_content]
        mock_client = Mock()
        mock_client.messages.create.return_value = mock_response
        mock_anthropic_client.return_value = mock_client

        extractor = TopicExtractor(api_key="test-key")
        topic = extractor.extract_topic(conv, max_messages=2)

        # Verify the prompt only includes first 2 messages
        call_args = mock_client.messages.create.call_args
        messages_arg = call_args.kwargs['messages']
        prompt = messages_arg[0]['content']

        assert 'Message 0' in prompt
        assert 'Message 1' in prompt
        assert 'Message 2' not in prompt

    def test_format_messages_for_prompt(self, mock_anthropic_client):
        """Test message formatting for prompt."""
        messages = [
            {'role': 'user', 'content': 'Hello', 'created_at': datetime(2021, 1, 1)},
            {'role': 'assistant', 'content': 'Hi there', 'created_at': datetime(2021, 1, 1)}
        ]

        extractor = TopicExtractor(api_key="test-key")
        formatted = extractor._format_messages_for_prompt(messages)

        assert 'user: Hello' in formatted
        assert 'assistant: Hi there' in formatted

    def test_format_messages_truncates_long_content(self, mock_anthropic_client):
        """Test that very long messages are truncated."""
        long_content = 'a' * 1000
        messages = [
            {'role': 'user', 'content': long_content, 'created_at': datetime(2021, 1, 1)}
        ]

        extractor = TopicExtractor(api_key="test-key")
        formatted = extractor._format_messages_for_prompt(messages)

        assert '...' in formatted
        assert len(formatted) < len(long_content)

    def test_clean_topic_basic(self, mock_anthropic_client):
        """Test basic topic cleaning."""
        extractor = TopicExtractor(api_key="test-key")

        assert extractor._clean_topic('"Python Programming"') == "Python Programming"
        assert extractor._clean_topic("'JavaScript'") == "Javascript"

    def test_clean_topic_removes_special_chars(self, mock_anthropic_client):
        """Test removal of special characters."""
        extractor = TopicExtractor(api_key="test-key")

        result = extractor._clean_topic("Python & JavaScript!")
        assert '&' not in result
        assert '!' not in result

    def test_clean_topic_collapses_spaces(self, mock_anthropic_client):
        """Test collapsing multiple spaces."""
        extractor = TopicExtractor(api_key="test-key")

        result = extractor._clean_topic("Too    Many     Spaces")
        assert result == "Too Many Spaces"

    def test_clean_topic_title_case(self, mock_anthropic_client):
        """Test title case conversion."""
        extractor = TopicExtractor(api_key="test-key")

        result = extractor._clean_topic("python programming")
        assert result == "Python Programming"

    def test_clean_topic_length_limit(self, mock_anthropic_client):
        """Test topic length limitation."""
        extractor = TopicExtractor(api_key="test-key")

        long_topic = " ".join(["word"] * 20)
        result = extractor._clean_topic(long_topic)

        assert len(result) <= 50

    def test_call_api_with_retry_success(self, mock_anthropic_client, sample_conversation):
        """Test API call succeeds on first try."""
        mock_content = Mock()
        mock_content.text = "Test Topic"
        mock_response = Mock()
        mock_response.content = [mock_content]

        mock_client = Mock()
        mock_client.messages.create.return_value = mock_response
        mock_anthropic_client.return_value = mock_client

        extractor = TopicExtractor(api_key="test-key")
        result = extractor._call_api_with_retry("test prompt")

        assert result == "Test Topic"
        assert mock_client.messages.create.call_count == 1

    def test_call_api_with_retry_eventual_success(self, mock_anthropic_client):
        """Test API call succeeds after retries."""
        mock_content = Mock()
        mock_content.text = "Success"
        mock_response = Mock()
        mock_response.content = [mock_content]

        mock_client = Mock()
        # Fail twice, then succeed
        mock_client.messages.create.side_effect = [
            Exception("API Error 1"),
            Exception("API Error 2"),
            mock_response
        ]
        mock_anthropic_client.return_value = mock_client

        extractor = TopicExtractor(api_key="test-key")

        with patch('time.sleep'):  # Mock sleep to speed up test
            result = extractor._call_api_with_retry("test prompt")

        assert result == "Success"
        assert mock_client.messages.create.call_count == 3

    def test_call_api_with_retry_max_retries(self, mock_anthropic_client):
        """Test API call fails after max retries."""
        mock_client = Mock()
        mock_client.messages.create.side_effect = Exception("API Error")
        mock_anthropic_client.return_value = mock_client

        extractor = TopicExtractor(api_key="test-key")

        with patch('time.sleep'):  # Mock sleep to speed up test
            with pytest.raises(Exception, match="API Error"):
                extractor._call_api_with_retry("test prompt")

        assert mock_client.messages.create.call_count == 3

    def test_call_api_empty_response(self, mock_anthropic_client):
        """Test API call with empty response."""
        mock_response = Mock()
        mock_response.content = []

        mock_client = Mock()
        mock_client.messages.create.return_value = mock_response
        mock_anthropic_client.return_value = mock_client

        extractor = TopicExtractor(api_key="test-key")
        result = extractor._call_api_with_retry("test prompt")

        assert result == ""

    def test_extract_topics_batch(self, mock_anthropic_client):
        """Test batch topic extraction."""
        conversations = [
            {
                'id': 'conv1',
                'messages': [
                    {'role': 'user', 'content': 'Python question', 'created_at': datetime(2021, 1, 1)}
                ]
            },
            {
                'id': 'conv2',
                'messages': [
                    {'role': 'user', 'content': 'JavaScript question', 'created_at': datetime(2021, 1, 1)}
                ]
            }
        ]

        mock_content1 = Mock()
        mock_content1.text = "Python Programming"
        mock_response1 = Mock()
        mock_response1.content = [mock_content1]

        mock_content2 = Mock()
        mock_content2.text = "JavaScript Development"
        mock_response2 = Mock()
        mock_response2.content = [mock_content2]

        mock_client = Mock()
        mock_client.messages.create.side_effect = [mock_response1, mock_response2]
        mock_anthropic_client.return_value = mock_client

        extractor = TopicExtractor(api_key="test-key")
        topics = extractor.extract_topics_batch(conversations)

        assert len(topics) == 2
        assert topics['conv1'] == "Python Programming"
        # Note: title() converts to title case (Javascript not JavaScript)
        assert topics['conv2'] == "Javascript Development"

    def test_extract_topics_batch_with_progress(self, mock_anthropic_client):
        """Test batch extraction with progress callback."""
        conversations = [
            {'id': 'c1', 'messages': [{'role': 'user', 'content': 'Q1', 'created_at': datetime(2021, 1, 1)}]},
            {'id': 'c2', 'messages': [{'role': 'user', 'content': 'Q2', 'created_at': datetime(2021, 1, 1)}]}
        ]

        mock_content = Mock()
        mock_content.text = "Topic"
        mock_response = Mock()
        mock_response.content = [mock_content]

        mock_client = Mock()
        mock_client.messages.create.return_value = mock_response
        mock_anthropic_client.return_value = mock_client

        extractor = TopicExtractor(api_key="test-key")

        progress_calls = []

        def progress_callback(current, total):
            progress_calls.append((current, total))

        extractor.extract_topics_batch(conversations, progress_callback=progress_callback)

        assert len(progress_calls) == 2
        assert progress_calls[0] == (1, 2)
        assert progress_calls[1] == (2, 2)

    def test_extract_topics_batch_with_errors(self, mock_anthropic_client):
        """Test batch extraction handles individual failures."""
        conversations = [
            {'id': 'c1', 'title': 'Fallback Title 1', 'messages': [{'role': 'user', 'content': 'Q', 'created_at': datetime(2021, 1, 1)}]},
            {'id': 'c2', 'title': 'Fallback Title 2', 'messages': [{'role': 'user', 'content': 'Q', 'created_at': datetime(2021, 1, 1)}]}
        ]

        mock_content = Mock()
        mock_content.text = "Success Topic"
        mock_response = Mock()
        mock_response.content = [mock_content]

        mock_client = Mock()
        # First call fails, second succeeds
        mock_client.messages.create.side_effect = [
            Exception("API Error"),
            mock_response
        ]
        mock_anthropic_client.return_value = mock_client

        extractor = TopicExtractor(api_key="test-key")
        extractor.max_retries = 1  # Reduce retries for faster test

        with patch('time.sleep'):
            topics = extractor.extract_topics_batch(conversations)

        # First should use fallback, second should succeed
        assert topics['c1'] == 'Fallback Title 1'
        assert topics['c2'] == 'Success Topic'
