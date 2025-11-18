# Chat Export Organizer

A Python CLI tool to parse, organize, and export ChatGPT and Claude AI conversation exports. Automatically categorizes conversations by topic using AI-powered topic extraction.

## Features

- **Multi-Platform Support**: Parse exports from ChatGPT and Claude AI
- **AI-Powered Topic Extraction**: Uses Claude API (Haiku 3.5) to intelligently categorize conversations
- **Automatic Organization**: Organizes conversations into topic-based folders with timestamped markdown files
- **Robust Error Handling**: Exponential backoff for API calls, graceful handling of malformed data
- **Progress Tracking**: Beautiful progress bars and status updates using Rich
- **Comprehensive Statistics**: View detailed statistics about your conversation exports
- **Flexible CLI**: Easy-to-use commands with sensible defaults

## Installation

### Prerequisites

- Python 3.8 or higher
- Anthropic API key ([Get one here](https://console.anthropic.com/))

### Setup

1. Clone the repository:
```bash
git clone https://github.com/crothmeier/chat-export-organizer.git
cd chat-export-organizer
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure your API key:
```bash
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

Or set it as an environment variable:
```bash
export ANTHROPIC_API_KEY=your_api_key_here
```

## Usage

### Organize Conversations

Organize your chat exports into topic-based folders:

```bash
python -m src.cli organize path/to/export.json
```

#### Options

- `--output, -o`: Output directory (default: `./organized_chats`)
- `--format, -f`: Export format (`chatgpt` or `claude`). Auto-detects if not specified
- `--api-key`: Anthropic API key (or set `ANTHROPIC_API_KEY` env var)

#### Examples

```bash
# Basic usage (auto-detect format)
python -m src.cli organize conversations.json

# Specify output directory
python -m src.cli organize conversations.json --output ./my_organized_chats

# Explicitly specify format
python -m src.cli organize export.json --format claude

# Provide API key via command line
python -m src.cli organize export.json --api-key sk-ant-xxx
```

### View Statistics

Display statistics about your conversation export:

```bash
python -m src.cli stats path/to/export.json
```

#### Example Output

```
Chat Export Statistics

Conversation Statistics
┏━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━┓
┃ Metric                  ┃    Value ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━┩
│ Total Conversations     │       42 │
│ Total Messages          │      387 │
│ Avg Messages/Conversation│     9.2 │
│ Earliest Conversation   │ 2023-01-15 │
│ Latest Conversation     │ 2024-12-20 │
└─────────────────────────┴──────────┘
```

## Export Formats

### ChatGPT Format

ChatGPT exports use a JSON format with a `mapping` structure:

```json
[
  {
    "id": "conv-123",
    "title": "Conversation Title",
    "create_time": 1609459200,
    "mapping": {
      "node_id": {
        "message": {
          "author": {"role": "user"},
          "content": {"parts": ["Message content"]},
          "create_time": 1609459200
        }
      }
    }
  }
]
```

### Claude Format

Claude exports use a `chat_messages` structure:

```json
[
  {
    "uuid": "conv-uuid",
    "name": "Conversation Name",
    "created_at": "2021-01-01T00:00:00.000Z",
    "chat_messages": [
      {
        "sender": "human",
        "text": "Message content",
        "created_at": "2021-01-01T00:00:00.000Z"
      }
    ]
  }
]
```

## Output Structure

Organized conversations are saved in the following structure:

```
organized_chats/
├── Python Programming/
│   ├── 20210101_120000_Python_Help.md
│   └── 20210315_140000_Django_Tutorial.md
├── JavaScript Async/
│   └── 20210202_093000_Async_Await_Question.md
└── Data Science/
    ├── 20210110_160000_Pandas_Analysis.md
    └── 20210220_110000_Machine_Learning.md
```

Each markdown file contains:
- Conversation title and metadata
- Timestamped messages with role indicators
- Formatted content for easy reading

### Example Markdown Output

```markdown
# Python Help

**Conversation ID:** conv-123
**Created:** 2021-01-01 12:00:00
**Messages:** 4

---

## User
*2021-01-01 12:00:00*

How do I write a Python function?

---

## Assistant
*2021-01-01 12:01:00*

Here's how to write a Python function...

---
```

## Development

### Project Structure

```
chat-export-organizer/
├── src/
│   ├── __init__.py
│   ├── organizer.py          # Main ChatExportOrganizer class
│   ├── parsers.py             # ChatGPT and Claude parsers
│   ├── topic_extractor.py     # Anthropic API integration
│   ├── cli.py                 # Click CLI interface
│   └── utils.py               # Helper functions
├── tests/
│   ├── test_parsers.py
│   ├── test_organizer.py
│   └── test_cli.py
├── requirements.txt
├── .env.example
└── README.md
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_parsers.py

# Run with verbose output
pytest -v
```

### Code Quality

The project uses:
- **pytest** for testing (>80% coverage target)
- **Type hints** throughout the codebase
- **Comprehensive error handling** with meaningful error messages
- **Exponential backoff** for API retry logic
- **Rich** for beautiful CLI output

## API Usage and Costs

The tool uses Claude 3.5 Haiku for topic extraction:
- **Model**: `claude-3-5-haiku-20241022`
- **Tokens per request**: ~50-100 (depending on conversation length)
- **Cost**: Approximately $0.001-0.002 per conversation

For 100 conversations:
- Total cost: ~$0.10-0.20
- Processing time: ~2-5 minutes (with retry logic)

## Troubleshooting

### "ANTHROPIC_API_KEY not found"

Make sure you've set your API key:
```bash
export ANTHROPIC_API_KEY=your_api_key_here
# Or create a .env file with the key
```

### "Could not detect format"

If auto-detection fails, explicitly specify the format:
```bash
python -m src.cli organize export.json --format chatgpt
```

### API Rate Limiting

The tool includes exponential backoff retry logic:
- 3 retry attempts
- Delays: 1s, 2s, 4s
- Automatically handles transient API errors

### Malformed Export Data

The parsers skip malformed conversations and continue processing:
- Warnings are printed for skipped conversations
- Valid conversations are still processed
- Check console output for specific parsing errors

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass (`pytest`)
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Acknowledgments

- [Anthropic](https://www.anthropic.com/) for the Claude API
- [Click](https://click.palletsprojects.com/) for the CLI framework
- [Rich](https://rich.readthedocs.io/) for beautiful terminal output

## Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check existing issues for solutions
- Provide detailed error messages and export format when reporting bugs
