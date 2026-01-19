# Architecture

Design decisions, project structure, and architectural patterns in ai_toolkit.

## Project Structure

```
ai_toolkit/
├── src/
│   └── ai_toolkit/
│       ├── __init__.py              # Package init (empty)
│       ├── main.py                  # CLI entry point, hello command
│       └── commands/
│           ├── __init__.py          # Exports commit command
│           └── commit.py            # Commit command implementation
├── tests/
│   ├── __init__.py                  # Test package init (empty)
│   ├── test_main.py                 # Tests for main.py
│   └── test_commit.py               # Tests for commit.py
├── docs/
│   ├── index.md                     # Documentation index
│   ├── api-reference.md             # Code documentation
│   └── architecture.md              # This file
├── pyproject.toml                   # Project metadata, dependencies
├── uv.lock                          # Locked dependencies
├── .env                             # API keys (gitignored)
├── .gitignore                       # Git ignore patterns
├── LICENSE                          # MIT License
└── README.md                        # User-facing documentation
```

## Design Principles

### 1. CLI-First Design

The toolkit is designed as a CLI-first application using Click:
- **Group-level options**: Model selection at the group level (`--model/-m`)
- **Context passing**: Share state between commands via Click context
- **Interactive prompts**: User-friendly interactive workflows
- **Streaming output**: Real-time feedback for better UX

### 2. LLM Provider Agnostic

Uses `litellm` to support multiple LLM providers:
- **Unified API**: Single interface for all providers
- **Easy switching**: Change model via CLI flag
- **Provider flexibility**: OpenAI, Anthropic, Cohere, etc.
- **Credentials**: Environment variable based (`.env` file)

### 3. Conversation-Based LLM Interaction

The commit command maintains conversation history:
- **Message history**: List of role/content dictionaries
- **Iterative refinement**: User feedback becomes new messages
- **Context preservation**: LLM remembers previous interactions
- **System prompts**: Initial prompt with instructions and diff

### 4. Error Resilience

Comprehensive error handling for real-world scenarios:
- **Git errors**: Missing git, no staged changes, commit failures
- **LLM errors**: API failures, rate limits, network issues
- **Encoding errors**: Unicode handling for international diffs
- **User-friendly messages**: Clear, actionable error messages

### 5. Testability

Designed for comprehensive testing:
- **Dependency injection**: Context-based model passing
- **Mockable interfaces**: External calls (subprocess, litellm)
- **Isolated functions**: Pure functions where possible
- **CLI testing**: CliRunner for integration tests

## Architecture Patterns

### Command Pattern

Each CLI command is implemented as a separate Click command:

```python
@click.command()
@click.pass_context
def command_name(ctx):
    # Implementation
    pass
```

**Benefits:**
- Modular command structure
- Easy to add new commands
- Clear separation of concerns

### Context Object Pattern

Click context stores shared state:

```python
# In CLI group
ctx.ensure_object(dict)
ctx.obj["model"] = model

# In commands
model = ctx.obj["model"]
```

**Benefits:**
- Avoids global state
- Type-safe access
- Clear data flow

### Conversation History Pattern

LLM interactions maintain full conversation:

```python
messages = [
    {"role": "system", "content": "Initial prompt"},
    {"role": "assistant", "content": "First response"},
    {"role": "user", "content": "User feedback"},
    {"role": "assistant", "content": "Revised response"},
]
```

**Benefits:**
- Context-aware responses
- Iterative refinement
- Natural conversation flow

### Subprocess Wrapper Pattern

Git operations wrapped in functions with error handling:

```python
def git_operation() -> Optional[ResultType]:
    try:
        result = subprocess.run([...])
        return result
    except CalledProcessError:
        return None
    except FileNotFoundError:
        return None
```

**Benefits:**
- Centralized error handling
- Consistent return patterns
- Easy to mock in tests

## Data Flow

### Hello Command Flow

```
User Input
    ↓
CLI Parser (--model option)
    ↓
Context (store model)
    ↓
hello() command
    ↓
Get model from context
    ↓
litellm.completion() [streaming=True]
    ↓
Stream chunks to stdout
    ↓
Complete
```

### Commit Command Flow

```
User Input
    ↓
CLI Parser (--model option)
    ↓
Context (store model)
    ↓
commit() command
    ↓
Get model from context
    ↓
get_staged_diff()
    ↓
Initialize messages list
    ↓
generate_commit_message() [streaming=False]
    ↓
Append to messages
    ↓
Interactive Loop:
    ├─ Display message
    ├─ Prompt for action
    ├─ commit → perform_git_commit() → Exit
    ├─ abort → Exit
    └─ adjustment:
        ├─ Get feedback
        ├─ Append to messages
        ├─ generate_commit_message()
        ├─ Append to messages
        └─ Continue loop
```

## Configuration Management

### Environment Variables

Managed via `python-dotenv`:
- **File**: `.env` in project root
- **Loading**: `load_dotenv()` in main.py
- **Usage**: litellm reads directly from environment
- **Security**: `.env` in `.gitignore`

**Example .env:**
```
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
```

### Model Configuration

Two levels of configuration:
1. **Default**: Hardcoded in `@click.option()` decorator
2. **Runtime**: Via `--model/-m` CLI flag

**Changing default:**
```python
@click.option(
    "--model",
    "-m",
    default="openai/gpt-4o-mini",  # Change here
    ...
)
```

## Prompt Engineering

### Commit Message Prompt

Structured prompt with clear sections:

1. **Role definition**: "You are an expert software developer"
2. **Format specification**: Conventional Commits format
3. **Type definitions**: All commit types with descriptions
4. **Instructions**: Step-by-step guide for LLM
5. **Constraints**: Character limits, style requirements
6. **Context**: Git diff in structured format

**Design decisions:**
- **Explicit format**: Reduces ambiguity
- **Examples in types**: Shows expected output
- **Clear constraints**: Ensures consistent output
- **Diff encapsulation**: `<diff>...</diff>` tags for clarity

### Feedback Prompt

User feedback wrapped in structured message:

```
"The user provided the following feedback for improving the previous commit message:
{feedback}
Please produce a revised commit message following Conventional Commits. Return ONLY the commit message text."
```

**Design decisions:**
- **Context preservation**: References "previous commit message"
- **Clear instruction**: "Return ONLY the commit message text"
- **Format reminder**: "following Conventional Commits"

## Testing Architecture

### Test Structure

Mirrors source structure:
- `tests/test_main.py` → `src/ai_toolkit/main.py`
- `tests/test_commit.py` → `src/ai_toolkit/commands/commit.py`

### Mocking Strategy

**External Dependencies:**
- `litellm.completion`: Mock with `mocker.patch()`
- `subprocess.run`: Mock with `mocker.patch()`

**Mock Patterns:**
```python
# LLM mock with streaming
def fake_stream():
    yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="Hello"))])
mocker.patch("ai_toolkit.main.completion", return_value=fake_stream())

# LLM mock without streaming
mock_response = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="feat: add feature"))])
mocker.patch("ai_toolkit.commands.commit.completion", return_value=mock_response)

# Subprocess mock
mock_result = mocker.Mock()
mock_result.stdout = "diff output"
mocker.patch("subprocess.run", return_value=mock_result)
```

### Test Coverage

**Categories:**
1. **Unit tests**: Individual functions
2. **Integration tests**: Full command workflows
3. **Error path tests**: All error conditions
4. **Context tests**: Model selection propagation
5. **Interactive tests**: User input simulation

## Extensibility

### Adding New Commands

1. Create command file: `src/ai_toolkit/commands/new_command.py`
2. Implement Click command with `@click.pass_context`
3. Export in `commands/__init__.py`
4. Register in `main.py`: `cli.add_command(new_command)`
5. Add tests in `tests/test_new_command.py`

**Example:**
```python
# commands/new_command.py
@click.command()
@click.pass_context
def new_command(ctx):
    model = ctx.obj["model"]
    # Implementation
    pass

# main.py
from .commands import commit, new_command
cli.add_command(new_command)
```

### Customizing Prompts

All prompts are constants in command files:
- Edit `COMMIT_MESSAGE_PROMPT` in `commit.py`
- Add new prompt constants as needed
- Use `.format()` for variable substitution

### Supporting New Providers

litellm handles most providers automatically:
1. Add API key to `.env`
2. Use provider-specific model format
3. Test with `--model` flag

No code changes needed!

## Security Considerations

### API Key Management

- **Storage**: `.env` file (gitignored)
- **Loading**: Via `python-dotenv`
- **Usage**: Read by litellm from environment
- **Never logged**: Keys never printed or logged

### Input Validation

- **Git diff**: Encoding handled with `errors="replace"`
- **User input**: Click validates choices
- **Model names**: Passed through to litellm (validated there)

### Subprocess Safety

- **Command injection**: Uses list arguments (not shell=True)
- **Output sanitization**: UTF-8 with error replacement
- **Error handling**: All exceptions caught and reported

## Performance Considerations

### LLM Calls

- **hello**: Streaming for perceived performance
- **commit**: Non-streaming for complete messages
- **Caching**: None (each call is independent)
- **Timeouts**: Default litellm timeouts apply

### Git Operations

- **Diff size**: No limit (handled by git)
- **Encoding**: UTF-8 with replacement for invalid bytes
- **Subprocess overhead**: Minimal (one call per operation)

## Future Improvements

Potential enhancements:

1. **Caching**: Cache LLM responses for repeated diffs
2. **Configuration file**: YAML/TOML for persistent settings
3. **Plugins**: Plugin system for custom commands
4. **Batch operations**: Multiple commits at once
5. **Templates**: Custom commit message templates
6. **History**: Save/load previous commit messages
7. **CI/CD integration**: Pre-commit hooks
8. **Analytics**: Track model usage and costs
