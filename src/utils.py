"""Utility functions for file I/O and helpers."""

import os
import re
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a string to make it safe for use as a filename.

    Args:
        filename: Raw filename string

    Returns:
        Sanitized filename
    """
    # Remove invalid characters
    sanitized = re.sub(r'[<>:"/\\|?*]', '', filename)

    # Replace multiple spaces with single space
    sanitized = re.sub(r'\s+', ' ', sanitized)

    # Trim and limit length
    sanitized = sanitized.strip()[:200]

    return sanitized or "untitled"


def create_directory_structure(base_path: str, topics: List[str]) -> Dict[str, str]:
    """
    Create directory structure for organizing conversations by topic.

    Args:
        base_path: Base output directory
        topics: List of topic names

    Returns:
        Dict mapping topic names to their directory paths
    """
    base_dir = Path(base_path)
    base_dir.mkdir(parents=True, exist_ok=True)

    topic_dirs = {}

    for topic in topics:
        # Sanitize topic for use as directory name
        safe_topic = sanitize_filename(topic)

        # Handle duplicates by appending numbers
        topic_dir = base_dir / safe_topic
        counter = 1
        while topic_dir.exists() and safe_topic in topic_dirs.values():
            topic_dir = base_dir / f"{safe_topic}_{counter}"
            counter += 1

        topic_dir.mkdir(parents=True, exist_ok=True)
        topic_dirs[topic] = str(topic_dir)

    return topic_dirs


def format_conversation_as_markdown(conversation: Dict[str, Any]) -> str:
    """
    Format a conversation as markdown.

    Args:
        conversation: Parsed conversation dict

    Returns:
        Markdown formatted string
    """
    title = conversation.get('title', 'Untitled')
    conv_id = conversation.get('id', 'unknown')
    created_at = conversation.get('created_at', datetime.now())
    messages = conversation.get('messages', [])

    # Build markdown content
    md_lines = [
        f"# {title}",
        "",
        f"**Conversation ID:** {conv_id}  ",
        f"**Created:** {created_at.strftime('%Y-%m-%d %H:%M:%S')}  ",
        f"**Messages:** {len(messages)}",
        "",
        "---",
        ""
    ]

    # Add messages
    for i, msg in enumerate(messages, 1):
        role = msg.get('role', 'unknown')
        content = msg.get('content', '')
        msg_time = msg.get('created_at', created_at)

        # Format role as header
        role_display = role.replace('_', ' ').title()

        md_lines.extend([
            f"## {role_display}",
            f"*{msg_time.strftime('%Y-%m-%d %H:%M:%S')}*",
            "",
            content,
            "",
            "---",
            ""
        ])

    return '\n'.join(md_lines)


def save_conversation_to_file(conversation: Dict[str, Any], output_dir: str) -> str:
    """
    Save a conversation to a markdown file.

    Args:
        conversation: Parsed conversation dict
        output_dir: Directory to save the file in

    Returns:
        Path to the saved file
    """
    # Generate filename with timestamp
    created_at = conversation.get('created_at', datetime.now())
    title = conversation.get('title', 'Untitled')

    timestamp = created_at.strftime('%Y%m%d_%H%M%S')
    safe_title = sanitize_filename(title)
    filename = f"{timestamp}_{safe_title}.md"

    # Ensure unique filename
    file_path = Path(output_dir) / filename
    counter = 1
    while file_path.exists():
        filename = f"{timestamp}_{safe_title}_{counter}.md"
        file_path = Path(output_dir) / filename
        counter += 1

    # Format and save
    markdown_content = format_conversation_as_markdown(conversation)

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(markdown_content)

    return str(file_path)


def get_conversation_stats(conversations: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Calculate statistics for a list of conversations.

    Args:
        conversations: List of parsed conversation dicts

    Returns:
        Dict containing statistics
    """
    if not conversations:
        return {
            'total_conversations': 0,
            'total_messages': 0,
            'avg_messages_per_conversation': 0,
            'earliest_conversation': None,
            'latest_conversation': None
        }

    total_messages = sum(len(conv.get('messages', [])) for conv in conversations)
    dates = [conv.get('created_at') for conv in conversations if conv.get('created_at')]

    stats = {
        'total_conversations': len(conversations),
        'total_messages': total_messages,
        'avg_messages_per_conversation': total_messages / len(conversations) if conversations else 0,
        'earliest_conversation': min(dates) if dates else None,
        'latest_conversation': max(dates) if dates else None
    }

    return stats


def get_topic_distribution(topic_mapping: Dict[str, str]) -> Dict[str, int]:
    """
    Get distribution of conversations across topics.

    Args:
        topic_mapping: Dict mapping conversation IDs to topics

    Returns:
        Dict mapping topics to conversation counts
    """
    distribution = {}

    for topic in topic_mapping.values():
        distribution[topic] = distribution.get(topic, 0) + 1

    # Sort by count (descending)
    return dict(sorted(distribution.items(), key=lambda x: x[1], reverse=True))


def ensure_directory_exists(path: str) -> None:
    """
    Ensure a directory exists, creating it if necessary.

    Args:
        path: Directory path
    """
    Path(path).mkdir(parents=True, exist_ok=True)


def validate_file_path(file_path: str) -> bool:
    """
    Validate that a file path exists and is readable.

    Args:
        file_path: Path to validate

    Returns:
        True if valid, False otherwise
    """
    try:
        path = Path(file_path)
        return path.exists() and path.is_file() and os.access(path, os.R_OK)
    except:
        return False
