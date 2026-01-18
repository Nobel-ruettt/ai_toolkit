# ai_toolkit

A CLI toolbox for AI-assisted developer workflows with LLM-powered commit message generation.

**Author:** Nurul Islam Nobel <nobelnurulislam@gmail.com>

## Overview

`ai_toolkit` provides a Click-based CLI that integrates with LLMs via `litellm` to generate commit messages following Conventional Commits specification and other AI-assisted tasks.

**Features:**
- CLI-wide `--model / -m` option to select LLM model (default: `openai/gpt-4o-mini`)
- `hello` command: Streams a friendly AI greeting
- `commit` command: Generates Conventional Commit messages from staged git diffs with interactive refinement

## Prerequisites

- Python 3.12+
- Git
- API Keys for your LLM provider (e.g., OpenAI)

## Installation

### 1. Install uv

**Windows (PowerShell):**
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**macOS/Linux:**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Full guide: https://docs.astral.sh/uv/getting-started/installation/

### 2. Setup Project

```bash
# Clone repository
git clone <repository-url>
cd ai_toolkit

# Install Python 3.12 (if needed)
uv python install 3.12

# Install dependencies
uv sync

# Configure API keys in .env file
echo "OPENAI_API_KEY=your_key_here" > .env
```

## Usage

The CLI provides two main commands: `hello` and `commit`. Both commands support the `--model` or `-m` option to select which LLM to use.

### Global Options

```bash
--model, -m TEXT    LLM model to use (default: openai/gpt-4o-mini)
--help              Show help message
```

### Command: `hello`

Generate a friendly AI greeting. Useful for testing your LLM connection and model selection.

```bash
# Using default model (openai/gpt-4o-mini)
uv run ai-toolbox hello

# Using a specific model
uv run ai-toolbox --model anthropic/claude-3-5-sonnet-20241022 hello
uv run ai-toolbox -m openai/gpt-4o hello
```

### Command: `commit`

Generate intelligent commit messages based on your staged git changes following Conventional Commits specification.

**Basic Usage:**

```bash
# Stage your changes first
git add <files>

# Generate commit message with default model
uv run ai-toolbox commit

# Use a specific model
uv run ai-toolbox --model anthropic/claude-3-5-sonnet-20241022 commit
uv run ai-toolbox -m openai/gpt-4o commit
```

**Interactive Workflow:**

After running the commit command, you'll see the generated commit message and three options:

1. **`commit`** - Accept the message and perform `git commit` immediately
2. **`adjustment`** - Provide feedback to refine the message (you can do this multiple times)
3. **`abort`** - Cancel without committing

**Example Session:**

```
✨ Let me analyze your changes and craft a commit message...

📝 Here's what I came up with:
============================================================
feat: add hello command with streaming support
============================================================

Choose an action [commit/adjustment/abort]: adjustment

Please provide brief feedback to improve the commit message.
Feedback: make it more specific about LLM integration

✨ Let me analyze your changes and craft a commit message...

📝 Here's what I came up with:
============================================================
feat: add hello command with LLM streaming integration

Implemented CLI command that generates greetings using
real-time streaming responses from language models.
============================================================

Choose an action [commit/adjustment/abort]: commit

🎉 All done! Your changes are committed.
```

**Notes:**
- Requires staged changes (`git add` files first)
- Supports multiple adjustment iterations
- Messages follow Conventional Commits format (feat, fix, docs, etc.)

## Project Structure

```
src/ai_toolkit/
  ├── main.py              # CLI entry point & hello command
  └── commands/commit.py   # Commit message generation
tests/
  ├── test_main.py
  └── test_commit.py
```

## Testing

```bash
# Install dev dependencies first
uv sync --extra dev

# Run tests
uv run pytest
```

## License

MIT License - See [LICENSE](LICENSE) file.