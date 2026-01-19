# API Reference

Complete code documentation for all modules, functions, and classes in ai_toolkit.

## Module: `ai_toolkit.main`

Main CLI entry point with the Click command group and hello command.

### `cli(ctx, model: str)`

**Type:** Click Group (Command Group)

The main CLI group that serves as the entry point for all commands.

**Parameters:**
- `ctx` (click.Context): Click context object
- `model` (str): LLM model to use for all commands (default: "openai/gpt-4o-mini")

**Options:**
- `--model, -m TEXT`: LLM model to use for all commands

**Context Storage:**
Stores the selected model in `ctx.obj["model"]` for subcommands to access.

**Example:**
```bash
uv run ai-toolbox --model openai/gpt-4o hello
```

---

### `hello(ctx)`

**Type:** Click Command

Generate a friendly greeting message from the AI using streaming LLM output.

**Parameters:**
- `ctx` (click.Context): Click context object containing the model selection

**Behavior:**
1. Retrieves model from context: `ctx.obj["model"]`
2. Calls `litellm.completion()` with streaming enabled
3. Streams response chunks to stdout in real-time
4. Adds newline at the end

**LLM Call:**
- **Model:** From context (default: openai/gpt-4o-mini)
- **Messages:** `[{"role": "user", "content": "Generate a friendly hello message from the AI toolbox."}]`
- **Stream:** `True`

**Example:**
```bash
uv run ai-toolbox hello
uv run ai-toolbox --model anthropic/claude-3-5-sonnet-20241022 hello
```

**Output:**
Streams AI-generated greeting in real-time.

---

## Module: `ai_toolkit.commands.commit`

Commit message generation with interactive refinement workflow.

### Constants

#### `COMMIT_MESSAGE_PROMPT`

**Type:** str

Prompt template for generating Conventional Commit messages. Includes:
- Format specification for Conventional Commits
- All commit types (feat, fix, docs, etc.)
- Instructions for the LLM
- Placeholder for git diff: `{diff}`

**Usage:**
```python
prompt = COMMIT_MESSAGE_PROMPT.format(diff=git_diff)
```

---

### Functions

#### `get_staged_diff() -> Optional[str]`

Retrieve the git diff of staged changes.

**Returns:**
- `str`: The diff output if there are staged changes
- `None`: If there's an error or no staged changes

**Process:**
1. Runs `git diff --staged` subprocess
2. Captures output with UTF-8 encoding
3. Handles problematic characters with `errors="replace"`
4. Returns stripped output or None

**Error Handling:**
- `subprocess.CalledProcessError`: Git command failed
- `FileNotFoundError`: Git not installed
- `UnicodeDecodeError`: Encoding issues in diff

**Example:**
```python
diff = get_staged_diff()
if diff:
    print(f"Found {len(diff)} characters of diff")
```

---

#### `generate_commit_message(diff: str, messages: list, model: str = "openai/gpt-4o-mini") -> Optional[str]`

Generate a commit message using LLM based on git diff and conversation history.

**Parameters:**
- `diff` (str): Git diff output (used for context, actual prompt is in messages)
- `messages` (list): Conversation history with LLM
  - Format: `[{"role": "system"|"user"|"assistant", "content": str}, ...]`
- `model` (str): LLM model identifier (default: "openai/gpt-4o-mini")

**Returns:**
- `str`: Generated commit message (stripped)
- `None`: If LLM call fails

**Process:**
1. Displays "analyzing" message to user
2. Calls `litellm.completion()` with non-streaming
3. Extracts content from response
4. Returns stripped commit message

**LLM Call:**
- **Model:** From parameter
- **Messages:** Full conversation history
- **Stream:** `False` (needs complete message)

**Error Handling:**
- Catches all exceptions and displays error message
- Returns None on failure

**Example:**
```python
messages = [{"role": "system", "content": COMMIT_MESSAGE_PROMPT.format(diff=diff)}]
msg = generate_commit_message(diff, messages, model="openai/gpt-4o")
```

---

#### `perform_git_commit(commit_message: str) -> bool`

Perform the actual git commit with the provided message.

**Parameters:**
- `commit_message` (str): The commit message to use

**Returns:**
- `True`: Commit successful
- `False`: Commit failed

**Process:**
1. Runs `git commit -m "<message>"` subprocess
2. Captures output with UTF-8 encoding
3. Handles problematic characters with `errors="replace"`

**Error Handling:**
- `subprocess.CalledProcessError`: Git commit failed (displays stderr)
- `FileNotFoundError`: Git not installed

**Example:**
```python
if perform_git_commit("feat: add new feature"):
    print("Success!")
```

---

#### `commit(ctx)`

**Type:** Click Command

Main commit command with interactive workflow for generating and refining commit messages.

**Parameters:**
- `ctx` (click.Context): Click context object containing the model selection

**Workflow:**

1. **Get Model:** Retrieves from `ctx.obj["model"]`

2. **Get Diff:** Calls `get_staged_diff()`
   - If None: Display message and exit

3. **Initialize Conversation:** 
   ```python
   messages = [{"role": "system", "content": COMMIT_MESSAGE_PROMPT.format(diff=diff)}]
   ```

4. **Generate Initial Message:** Call `generate_commit_message()`
   - If None: Exit
   - Append to messages as assistant response

5. **Interactive Loop:** Until user chooses to commit or abort
   - Display commit message
   - Prompt for action: `commit` / `adjustment` / `abort`
   
   **Actions:**
   - `commit`: Call `perform_git_commit()` and exit
   - `abort`: Display cancellation message and exit
   - `adjustment`:
     - Prompt for feedback (can be empty to cancel)
     - Add feedback as user message to conversation
     - Generate revised message
     - If successful, append to messages and continue loop
     - If failed, display error and continue loop

**Example:**
```bash
git add src/main.py
uv run ai-toolbox commit
# Interactive prompts follow
```

**User Interaction:**
```
📝 Here's what I came up with:
============================================================
feat: add hello command
============================================================

Choose an action [commit/adjustment/abort] (commit): adjustment

Please provide brief feedback to improve the commit message.
Feedback: make it more descriptive

✨ Let me analyze your changes and craft a commit message...

📝 Here's what I came up with:
============================================================
feat: add hello command with LLM streaming integration
============================================================

Choose an action [commit/adjustment/abort] (commit): commit

🎉 All done! Your changes are committed.
```

---

## Module: `ai_toolkit.commands.__init__`

Package initialization for commands.

**Exports:**
- `commit`: The commit command

**Usage:**
```python
from ai_toolkit.commands import commit
```

---

## Dependencies

### External Libraries

#### `click`

Used for CLI construction.

**Key Features:**
- `@click.group()`: Command group decorator
- `@click.command()`: Command decorator
- `@click.option()`: CLI option decorator
- `@click.pass_context`: Pass context to commands
- `click.echo()`: Output to stdout
- `click.prompt()`: Interactive user input
- `click.Choice()`: Enum-like choices for prompts

#### `litellm`

LLM integration library supporting multiple providers.

**Key Features:**
- `completion()`: Universal LLM API
  - Supports streaming and non-streaming
  - Works with OpenAI, Anthropic, and many others
  - Unified interface across providers

**Configuration:**
- Uses environment variables for API keys
- Loaded via `python-dotenv`

#### `python-dotenv`

Environment variable management.

**Usage:**
```python
from dotenv import load_dotenv
load_dotenv()  # Loads .env file
```

**Environment Variables:**
- `OPENAI_API_KEY`
- `ANTHROPIC_API_KEY`
- Other provider keys as needed

#### `subprocess`

Used for running git commands.

**Commands Used:**
- `git diff --staged`: Get staged changes
- `git commit -m "message"`: Perform commit

---

## Type Hints

The codebase uses Python type hints for better code clarity:

- `Optional[str]`: Can be str or None
- `list`: List type (conversation messages)
- `bool`: Boolean return values
- `Any`: litellm response objects (dynamic structure)

**Example:**
```python
def get_staged_diff() -> Optional[str]:
    # Returns str or None
    pass
```

---

## Error Handling Patterns

### Subprocess Errors

```python
try:
    subprocess.run(["git", "..."], check=True)
except subprocess.CalledProcessError as e:
    # Git command failed
    click.echo(f"Error: {e}", err=True)
except FileNotFoundError:
    # Git not installed
    click.echo("Git not found", err=True)
except UnicodeDecodeError as e:
    # Encoding issues
    click.echo(f"Encoding error: {e}", err=True)
```

### LLM Errors

```python
try:
    response = completion(...)
except Exception as e:
    # Any LLM error (API, network, etc.)
    click.echo(f"LLM error: {e}", err=True)
    return None
```

---

## Testing

All modules have comprehensive test coverage in `tests/`:

- `tests/test_main.py`: Tests for main CLI and hello command
- `tests/test_commit.py`: Tests for commit command and functions

**Test Strategy:**
- Mock external dependencies (`litellm.completion`, `subprocess.run`)
- Test all error paths
- Verify context passing
- Test interactive workflows with simulated input

**Example:**
```python
def test_hello_command_prints_message(mocker):
    mock_completion = mocker.patch("ai_toolkit.main.completion", ...)
    runner = CliRunner()
    result = runner.invoke(main.cli, ["hello"])
    assert result.exit_code == 0
```
