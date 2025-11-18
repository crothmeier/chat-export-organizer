"""Topic extraction using Anthropic API."""

import os
import time
from typing import Dict, List, Any, Optional
from anthropic import Anthropic


class TopicExtractor:
    """Extract conversation topics using Claude API."""

    def __init__(self, api_key: Optional[str] = None, model: str = "claude-3-5-haiku-20241022"):
        """
        Initialize topic extractor.

        Args:
            api_key: Anthropic API key (if None, reads from ANTHROPIC_API_KEY env var)
            model: Claude model to use for topic extraction
        """
        self.api_key = api_key or os.getenv('ANTHROPIC_API_KEY')
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY must be provided or set as environment variable")

        self.client = Anthropic(api_key=self.api_key)
        self.model = model
        self.max_retries = 3
        self.base_delay = 1  # seconds

    def extract_topic(self, conversation: Dict[str, Any], max_messages: int = 3) -> str:
        """
        Extract a concise topic from a conversation.

        Args:
            conversation: Parsed conversation dict with 'messages' list
            max_messages: Maximum number of messages to use as context (default: 3)

        Returns:
            Topic string (suitable for folder name)
        """
        messages = conversation.get('messages', [])
        if not messages:
            return "Empty Conversation"

        # Use first N messages as context
        context_messages = messages[:max_messages]
        context = self._format_messages_for_prompt(context_messages)

        prompt = f"""Based on the following conversation excerpt, provide a concise topic name (2-5 words) that captures the main subject.
The topic should be suitable for use as a folder name (no special characters).

Conversation:
{context}

Topic (2-5 words, no special characters):"""

        # Extract topic with retry logic
        topic = self._call_api_with_retry(prompt)

        # Clean and validate topic
        topic = self._clean_topic(topic)

        return topic or "General Discussion"

    def _format_messages_for_prompt(self, messages: List[Dict[str, Any]]) -> str:
        """Format messages for inclusion in the topic extraction prompt."""
        formatted = []
        for msg in messages:
            role = msg.get('role', 'unknown')
            content = msg.get('content', '')
            # Truncate very long messages
            if len(content) > 500:
                content = content[:500] + "..."
            formatted.append(f"{role}: {content}")

        return '\n\n'.join(formatted)

    def _call_api_with_retry(self, prompt: str) -> str:
        """
        Call Anthropic API with exponential backoff retry logic.

        Args:
            prompt: The prompt to send to Claude

        Returns:
            API response text
        """
        for attempt in range(self.max_retries):
            try:
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=50,
                    messages=[
                        {"role": "user", "content": prompt}
                    ]
                )

                # Extract text from response
                if response.content and len(response.content) > 0:
                    return response.content[0].text.strip()

                return ""

            except Exception as e:
                if attempt < self.max_retries - 1:
                    # Exponential backoff
                    delay = self.base_delay * (2 ** attempt)
                    print(f"API call failed (attempt {attempt + 1}/{self.max_retries}): {e}")
                    print(f"Retrying in {delay} seconds...")
                    time.sleep(delay)
                else:
                    print(f"API call failed after {self.max_retries} attempts: {e}")
                    raise

        return ""

    def _clean_topic(self, topic: str) -> str:
        """
        Clean topic string to make it suitable for folder names.

        Args:
            topic: Raw topic string from API

        Returns:
            Cleaned topic string
        """
        # Remove quotes if present
        topic = topic.strip('"\'')

        # Remove special characters, keep only alphanumeric, spaces, hyphens
        cleaned = ''.join(c if c.isalnum() or c in (' ', '-', '_') else ' ' for c in topic)

        # Collapse multiple spaces
        cleaned = ' '.join(cleaned.split())

        # Capitalize first letter of each word
        cleaned = cleaned.title()

        # Limit length
        if len(cleaned) > 50:
            cleaned = cleaned[:50].rsplit(' ', 1)[0]  # Cut at word boundary

        return cleaned.strip()

    def extract_topics_batch(self, conversations: List[Dict[str, Any]],
                            progress_callback=None) -> Dict[str, str]:
        """
        Extract topics for multiple conversations.

        Args:
            conversations: List of parsed conversation dicts
            progress_callback: Optional callback function(current, total) for progress tracking

        Returns:
            Dict mapping conversation IDs to topics
        """
        topics = {}
        total = len(conversations)

        for i, conv in enumerate(conversations):
            conv_id = conv.get('id', f'conv_{i}')

            try:
                topic = self.extract_topic(conv)
                topics[conv_id] = topic
            except Exception as e:
                print(f"Failed to extract topic for conversation {conv_id}: {e}")
                # Use fallback topic
                topics[conv_id] = conv.get('title', 'Unknown Topic')

            if progress_callback:
                progress_callback(i + 1, total)

        return topics
