# ai_toolkit Documentation

A CLI toolbox for AI-assisted developer workflows with LLM-powered commit message generation.

## Documentation Index

- [API Reference](api-reference.md) - Code documentation for modules and functions
- [Architecture](architecture.md) - Project structure and design decisions

## Quick Start

```bash
# Install and setup
uv sync
echo "OPENAI_API_KEY=your_key_here" > .env

# Run commands
uv run ai-toolbox hello
uv run ai-toolbox commit
```

## Overview

`ai_toolkit` integrates with LLMs via `litellm` to provide:
- **Conventional Commit Generation**: Analyzes git diffs and generates commit messages
- **Interactive Refinement**: Feedback loop for improving outputs
- **Multiple LLM Support**: Works with OpenAI, Anthropic, and other providers
- **CLI-wide Model Selection**: `--model/-m` option for choosing LLM models

## Features

- Group-level CLI option for model selection
- Streaming responses for real-time output
- Conventional Commits specification compliance
- Robust error handling for git and LLM operations
