"""Parsers for ChatGPT and Claude AI conversation exports."""

import json
from typing import Dict, List, Optional, Any
from datetime import datetime
from dateutil import parser as date_parser


class ConversationParser:
    """Base class for conversation parsers."""

    def parse(self, file_path: str) -> List[Dict[str, Any]]:
        """Parse a conversation export file."""
        raise NotImplementedError


class ChatGPTParser(ConversationParser):
    """Parser for ChatGPT conversations.json export format."""

    def parse(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Parse ChatGPT export file.

        Args:
            file_path: Path to the conversations.json file

        Returns:
            List of conversations with normalized format:
            [{
                'id': str,
                'title': str,
                'created_at': datetime,
                'messages': [{'role': str, 'content': str, 'created_at': datetime}]
            }]
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        conversations = []

        for conv in data:
            try:
                conv_id = conv.get('id', conv.get('conversation_id', ''))
                title = conv.get('title', 'Untitled')
                create_time = conv.get('create_time', 0)

                # Parse the mapping structure
                mapping = conv.get('mapping', {})
                messages = self._extract_messages_from_mapping(mapping)

                if messages:  # Only include conversations with messages
                    conversations.append({
                        'id': conv_id,
                        'title': title,
                        'created_at': datetime.fromtimestamp(create_time) if create_time else datetime.now(),
                        'messages': messages
                    })
            except Exception as e:
                print(f"Warning: Failed to parse conversation {conv.get('id', 'unknown')}: {e}")
                continue

        return conversations

    def _extract_messages_from_mapping(self, mapping: Dict) -> List[Dict[str, Any]]:
        """Extract and order messages from ChatGPT's mapping structure."""
        messages = []

        for node_id, node in mapping.items():
            message_data = node.get('message')
            if not message_data:
                continue

            author = message_data.get('author', {})
            role = author.get('role', 'unknown')

            content = message_data.get('content', {})
            parts = content.get('parts', [])

            # Combine all parts into a single content string
            text_content = '\n'.join(str(part) for part in parts if part)

            if text_content:  # Only include messages with content
                create_time = message_data.get('create_time', 0)
                messages.append({
                    'role': role,
                    'content': text_content,
                    'created_at': datetime.fromtimestamp(create_time) if create_time else datetime.now()
                })

        # Sort messages by creation time
        messages.sort(key=lambda x: x['created_at'])
        return messages


class ClaudeParser(ConversationParser):
    """Parser for Claude AI export format."""

    def parse(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Parse Claude export file.

        Args:
            file_path: Path to the Claude export JSON file

        Returns:
            List of conversations with normalized format (same as ChatGPTParser)
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        conversations = []

        # Handle both single conversation and list of conversations
        conv_list = data if isinstance(data, list) else [data]

        for conv in conv_list:
            try:
                conv_id = conv.get('uuid', conv.get('id', ''))
                title = conv.get('name', 'Untitled')
                created_at_str = conv.get('created_at', '')

                # Parse created_at timestamp
                try:
                    created_at = date_parser.parse(created_at_str) if created_at_str else datetime.now()
                except:
                    created_at = datetime.now()

                # Extract messages from chat_messages
                chat_messages = conv.get('chat_messages', [])
                messages = []

                for msg in chat_messages:
                    sender = msg.get('sender', 'unknown')
                    text = msg.get('text', '')
                    msg_created_at = msg.get('created_at', '')

                    try:
                        msg_time = date_parser.parse(msg_created_at) if msg_created_at else created_at
                    except:
                        msg_time = created_at

                    if text:  # Only include messages with content
                        messages.append({
                            'role': sender,
                            'content': text,
                            'created_at': msg_time
                        })

                if messages:  # Only include conversations with messages
                    conversations.append({
                        'id': conv_id,
                        'title': title,
                        'created_at': created_at,
                        'messages': messages
                    })
            except Exception as e:
                print(f"Warning: Failed to parse conversation {conv.get('uuid', 'unknown')}: {e}")
                continue

        return conversations


def detect_format(file_path: str) -> Optional[str]:
    """
    Detect the format of a conversation export file.

    Args:
        file_path: Path to the export file

    Returns:
        'chatgpt', 'claude', or None if format cannot be determined
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Handle both single conversation and list
        sample = data[0] if isinstance(data, list) else data

        # ChatGPT has 'mapping' structure
        if 'mapping' in sample:
            return 'chatgpt'

        # Claude has 'chat_messages' structure
        if 'chat_messages' in sample or 'uuid' in sample:
            return 'claude'

        return None
    except:
        return None


def get_parser(format_type: str) -> ConversationParser:
    """
    Get a parser instance for the specified format.

    Args:
        format_type: 'chatgpt' or 'claude'

    Returns:
        Parser instance

    Raises:
        ValueError: If format_type is not recognized
    """
    parsers = {
        'chatgpt': ChatGPTParser,
        'claude': ClaudeParser
    }

    if format_type.lower() not in parsers:
        raise ValueError(f"Unknown format: {format_type}. Supported formats: {list(parsers.keys())}")

    return parsers[format_type.lower()]()
