"""Main ChatExportOrganizer class for orchestrating the organization process."""

from typing import Dict, List, Any, Optional, Callable
from pathlib import Path

from .parsers import detect_format, get_parser
from .topic_extractor import TopicExtractor
from .utils import (
    create_directory_structure,
    save_conversation_to_file,
    get_conversation_stats,
    get_topic_distribution,
    validate_file_path
)


class ChatExportOrganizer:
    """Main class for organizing chat exports by topic."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the organizer.

        Args:
            api_key: Anthropic API key (optional, will use env var if not provided)
        """
        self.api_key = api_key
        self.topic_extractor = None
        self.conversations = []
        self.topic_mapping = {}

    def load_export(self, file_path: str, format_type: Optional[str] = None) -> int:
        """
        Load conversations from an export file.

        Args:
            file_path: Path to the export file
            format_type: Format type ('chatgpt' or 'claude'). If None, auto-detect.

        Returns:
            Number of conversations loaded

        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If format cannot be determined or is invalid
        """
        if not validate_file_path(file_path):
            raise FileNotFoundError(f"File not found or not readable: {file_path}")

        # Auto-detect format if not specified
        if format_type is None:
            format_type = detect_format(file_path)
            if format_type is None:
                raise ValueError(
                    f"Could not detect format of {file_path}. "
                    "Please specify format explicitly using --format."
                )

        # Get appropriate parser
        parser = get_parser(format_type)

        # Parse conversations
        self.conversations = parser.parse(file_path)

        return len(self.conversations)

    def extract_topics(self, progress_callback: Optional[Callable] = None) -> Dict[str, str]:
        """
        Extract topics for all loaded conversations.

        Args:
            progress_callback: Optional callback function(current, total) for progress

        Returns:
            Dict mapping conversation IDs to topics

        Raises:
            RuntimeError: If no conversations are loaded or API key not configured
        """
        if not self.conversations:
            raise RuntimeError("No conversations loaded. Call load_export() first.")

        # Initialize topic extractor if needed
        if self.topic_extractor is None:
            self.topic_extractor = TopicExtractor(api_key=self.api_key)

        # Extract topics
        self.topic_mapping = self.topic_extractor.extract_topics_batch(
            self.conversations,
            progress_callback=progress_callback
        )

        return self.topic_mapping

    def organize(self, output_dir: str, progress_callback: Optional[Callable] = None) -> Dict[str, List[str]]:
        """
        Organize conversations into topic-based folders.

        Args:
            output_dir: Base output directory
            progress_callback: Optional callback function(current, total) for progress

        Returns:
            Dict mapping topics to lists of saved file paths

        Raises:
            RuntimeError: If topics haven't been extracted yet
        """
        if not self.topic_mapping:
            raise RuntimeError("Topics not extracted. Call extract_topics() first.")

        # Get unique topics
        unique_topics = list(set(self.topic_mapping.values()))

        # Create directory structure
        topic_dirs = create_directory_structure(output_dir, unique_topics)

        # Save conversations to appropriate directories
        saved_files = {topic: [] for topic in unique_topics}
        total = len(self.conversations)

        for i, conv in enumerate(self.conversations):
            conv_id = conv.get('id', f'conv_{i}')
            topic = self.topic_mapping.get(conv_id, 'Uncategorized')

            # Get output directory for this topic
            topic_dir = topic_dirs.get(topic, output_dir)

            # Save conversation
            file_path = save_conversation_to_file(conv, topic_dir)
            saved_files[topic].append(file_path)

            if progress_callback:
                progress_callback(i + 1, total)

        return saved_files

    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about loaded conversations.

        Returns:
            Dict containing various statistics
        """
        stats = get_conversation_stats(self.conversations)

        # Add topic distribution if available
        if self.topic_mapping:
            stats['topic_distribution'] = get_topic_distribution(self.topic_mapping)

        return stats

    def organize_all(self, file_path: str, output_dir: str,
                    format_type: Optional[str] = None,
                    progress_callback: Optional[Callable] = None) -> Dict[str, Any]:
        """
        Complete workflow: load, extract topics, and organize.

        Args:
            file_path: Path to export file
            output_dir: Output directory
            format_type: Format type (optional, will auto-detect)
            progress_callback: Optional callback for progress updates

        Returns:
            Dict with results including stats and saved files
        """
        # Load
        num_loaded = self.load_export(file_path, format_type)

        if progress_callback:
            progress_callback(1, 3, "Loaded conversations")

        # Extract topics
        self.extract_topics(progress_callback=None)  # Internal progress handled separately

        if progress_callback:
            progress_callback(2, 3, "Extracted topics")

        # Organize
        saved_files = self.organize(output_dir, progress_callback=None)

        if progress_callback:
            progress_callback(3, 3, "Organized conversations")

        # Get stats
        stats = self.get_stats()

        return {
            'num_conversations': num_loaded,
            'stats': stats,
            'saved_files': saved_files
        }
