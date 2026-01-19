import subprocess
import pytest
from types import SimpleNamespace
from click.testing import CliRunner
import ai_toolkit.commands.commit as commit_mod
from git import GitCommandError
from ai_toolkit.commands.commit import (
    get_staged_diff,
    generate_commit_message,
    perform_git_commit,
)
from ai_toolkit import main  # Import main CLI to invoke commit through it


def test_get_staged_diff_with_changes(mocker):
    """Test get_staged_diff when there are staged changes."""
    mock_repo = mocker.Mock()
    mock_repo.git.diff.return_value = "diff --git a/file.py b/file.py\n+new line"
    mocker.patch("ai_toolkit.commands.commit.Repo", return_value=mock_repo)

    diff = get_staged_diff()
    assert diff == "diff --git a/file.py b/file.py\n+new line"


def test_get_staged_diff_no_changes(mocker):
    """Test get_staged_diff when there are no staged changes."""
    mock_repo = mocker.Mock()
    mock_repo.git.diff.return_value = ""
    mocker.patch("ai_toolkit.commands.commit.Repo", return_value=mock_repo)

    diff = get_staged_diff()
    assert diff is None


def test_get_staged_diff_git_error(mocker):
    """Test get_staged_diff when git command fails."""
    mock_repo = mocker.Mock()
    mock_repo.git.diff.side_effect = GitCommandError("git", 1, "error")
    mocker.patch("ai_toolkit.commands.commit.Repo", return_value=mock_repo)

    diff = get_staged_diff()
    assert diff is None


def test_get_staged_diff_git_not_found(mocker):
    """Test get_staged_diff when git is not installed."""
    mocker.patch("ai_toolkit.commands.commit.Repo", side_effect=FileNotFoundError())

    diff = get_staged_diff()
    assert diff is None


def test_get_staged_diff_unicode_error(mocker):
    """Test get_staged_diff when there are encoding issues."""
    mock_repo = mocker.Mock()
    mock_repo.git.diff.side_effect = UnicodeDecodeError("utf-8", b"", 0, 1, "invalid byte")
    mocker.patch("ai_toolkit.commands.commit.Repo", return_value=mock_repo)

    diff = get_staged_diff()
    assert diff is None


def test_generate_commit_message(mocker):
    """Test generate_commit_message function with mocked LLM."""
    STABLE_MSG = "feat: add new feature\n\nImplemented the requested functionality."
    mock_response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=STABLE_MSG))]
    )

    mocker.patch("ai_toolkit.commands.commit.completion", return_value=mock_response)

    diff = "diff --git a/test.py b/test.py\n+print('hello')"
    # pass a minimal messages list as the function now expects a messages arg
    messages = [{"role": "user", "content": "generate from diff"}]
    message = generate_commit_message(diff, messages=messages, model="openai/gpt-4o-mini")

    assert message == STABLE_MSG


def test_generate_commit_message_with_conversation_history(mocker):
    """Test generate_commit_message with existing conversation history."""
    STABLE_MSG = "feat: update greeting message"
    mock_response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=STABLE_MSG))]
    )

    mock_completion = mocker.patch("ai_toolkit.commands.commit.completion", return_value=mock_response)

    diff = "diff --git a/test.py b/test.py\n+print('hello')"
    # Simulate a conversation with history
    messages = [
        {"role": "system", "content": "Generate commit message"},
        {"role": "assistant", "content": "feat: add greeting"},
        {"role": "user", "content": "Make it more specific"},
    ]
    message = generate_commit_message(diff, messages=messages, model="openai/gpt-4o")

    assert message == STABLE_MSG
    # Verify completion was called with the full conversation history
    mock_completion.assert_called_once()
    call_kwargs = mock_completion.call_args.kwargs
    assert call_kwargs["messages"] == messages
    assert call_kwargs["model"] == "openai/gpt-4o"


def test_generate_commit_message_error(mocker):
    """Test generate_commit_message when LLM call fails."""
    mocker.patch(
        "ai_toolkit.commands.commit.completion",
        side_effect=Exception("API error")
    )

    diff = "diff --git a/test.py b/test.py\n+print('hello')"
    messages = [{"role": "user", "content": "generate from diff"}]
    message = generate_commit_message(diff, messages=messages, model="openai/gpt-4o-mini")

    assert message is None


def test_perform_git_commit_success(mocker):
    """Test perform_git_commit when commit succeeds."""
    mock_repo = mocker.Mock()
    mock_repo.index.commit.return_value = mocker.Mock()
    mocker.patch("ai_toolkit.commands.commit.Repo", return_value=mock_repo)

    result = perform_git_commit("feat: test commit")
    assert result is True


def test_perform_git_commit_failure(mocker):
    """Test perform_git_commit when commit fails."""
    mock_repo = mocker.Mock()
    mock_repo.index.commit.side_effect = GitCommandError("git", 1, "error")
    mocker.patch("ai_toolkit.commands.commit.Repo", return_value=mock_repo)

    result = perform_git_commit("feat: test commit")
    assert result is False


def test_perform_git_commit_git_not_found(mocker):
    """Test perform_git_commit when git is not installed."""
    mocker.patch("ai_toolkit.commands.commit.Repo", side_effect=FileNotFoundError())

    result = perform_git_commit("feat: test commit")
    assert result is False


def test_commit_command_with_staged_changes(mocker):
    """Test commit command when there are staged changes."""
    mock_diff = "diff --git a/test.py b/test.py\n+print('hello')"
    mock_commit_message = "feat: add hello print statement"

    mocker.patch(
        "ai_toolkit.commands.commit.get_staged_diff",
        return_value=mock_diff
    )
    mocker.patch(
        "ai_toolkit.commands.commit.generate_commit_message",
        return_value=mock_commit_message
    )
    # avoid running real git commit
    mocker.patch(
        "ai_toolkit.commands.commit.perform_git_commit",
        return_value=True
    )

    runner = CliRunner()
    # Invoke through main CLI to provide context
    from ai_toolkit import main
    result = runner.invoke(main.cli, ["commit"], input="\n")

    assert result.exit_code == 0
    assert "📝 Here's what I came up with:" in result.output
    assert mock_commit_message in result.output
    assert "All done! Your changes are committed." in result.output


def test_commit_command_abort_choice(mocker):
    """Test commit command when user chooses to abort."""
    mock_diff = "diff --git a/test.py b/test.py\n+print('hello')"
    mock_commit_message = "feat: add hello print statement"

    mocker.patch(
        "ai_toolkit.commands.commit.get_staged_diff",
        return_value=mock_diff
    )
    mocker.patch(
        "ai_toolkit.commands.commit.generate_commit_message",
        return_value=mock_commit_message
    )

    runner = CliRunner()
    # User selects 'abort'
    result = runner.invoke(main.cli, ["commit"], input="abort\n")

    assert result.exit_code == 0
    assert "📝 Here's what I came up with:" in result.output
    assert mock_commit_message in result.output
    assert "No worries, commit cancelled." in result.output


def test_commit_command_adjustment_with_feedback(mocker):
    """Test commit command adjustment flow with user feedback."""
    mock_diff = "diff --git a/test.py b/test.py\n+print('hello')"
    initial_message = "feat: add print statement"
    revised_message = "feat: add hello greeting to console"

    mocker.patch(
        "ai_toolkit.commands.commit.get_staged_diff",
        return_value=mock_diff
    )

    # First call returns initial message, second call returns revised message
    mock_generate = mocker.patch(
        "ai_toolkit.commands.commit.generate_commit_message",
        side_effect=[initial_message, revised_message]
    )

    mocker.patch(
        "ai_toolkit.commands.commit.perform_git_commit",
        return_value=True
    )

    runner = CliRunner()
    # User chooses adjustment, provides feedback, then commits
    result = runner.invoke(
        main.cli,
        ["commit"],
        input="adjustment\nMake it more descriptive\ncommit\n"
    )

    assert result.exit_code == 0
    assert initial_message in result.output
    assert revised_message in result.output
    assert "All done! Your changes are committed." in result.output
    # Verify generate_commit_message was called twice
    assert mock_generate.call_count == 2


def test_commit_command_adjustment_empty_feedback(mocker):
    """Test commit command when user provides empty feedback."""
    mock_diff = "diff --git a/test.py b/test.py\n+print('hello')"
    mock_commit_message = "feat: add hello print statement"

    mocker.patch(
        "ai_toolkit.commands.commit.get_staged_diff",
        return_value=mock_diff
    )
    mocker.patch(
        "ai_toolkit.commands.commit.generate_commit_message",
        return_value=mock_commit_message
    )
    mocker.patch(
        "ai_toolkit.commands.commit.perform_git_commit",
        return_value=True
    )

    runner = CliRunner()
    # User chooses adjustment but provides empty feedback, then commits
    result = runner.invoke(main.cli, ["commit"], input="adjustment\n\ncommit\n")

    assert result.exit_code == 0
    assert "No feedback provided. Returning to options." in result.output


def test_commit_command_adjustment_generation_fails(mocker):
    """Test commit command when adjustment message generation fails."""
    mock_diff = "diff --git a/test.py b/test.py\n+print('hello')"
    initial_message = "feat: add print statement"

    mocker.patch(
        "ai_toolkit.commands.commit.get_staged_diff",
        return_value=mock_diff
    )

    # First call succeeds, second call fails
    mock_generate = mocker.patch(
        "ai_toolkit.commands.commit.generate_commit_message",
        side_effect=[initial_message, None]
    )

    mocker.patch(
        "ai_toolkit.commands.commit.perform_git_commit",
        return_value=True
    )

    runner = CliRunner()
    # User tries adjustment (fails), then commits original
    result = runner.invoke(
        main.cli,
        ["commit"],
        input="adjustment\nMake it better\ncommit\n"
    )

    assert result.exit_code == 0
    assert "Failed to generate an adjusted commit message" in result.output
    assert "All done! Your changes are committed." in result.output


def test_commit_command_multiple_adjustments(mocker):
    """Test commit command with multiple adjustment cycles."""
    mock_diff = "diff --git a/test.py b/test.py\n+print('hello')"
    messages = ["feat: add print", "feat: add hello print", "feat: add greeting message"]

    mocker.patch(
        "ai_toolkit.commands.commit.get_staged_diff",
        return_value=mock_diff
    )

    mock_generate = mocker.patch(
        "ai_toolkit.commands.commit.generate_commit_message",
        side_effect=messages
    )

    mocker.patch(
        "ai_toolkit.commands.commit.perform_git_commit",
        return_value=True
    )

    runner = CliRunner()
    # Two adjustment cycles, then commit
    result = runner.invoke(
        main.cli,
        ["commit"],
        input="adjustment\nAdd hello\nadjustment\nMake it a greeting\ncommit\n"
    )

    assert result.exit_code == 0
    assert mock_generate.call_count == 3
    assert messages[2] in result.output
    assert "All done! Your changes are committed." in result.output


def test_commit_command_commit_fails(mocker):
    """Test commit command when git commit fails."""
    mock_diff = "diff --git a/test.py b/test.py\n+print('hello')"
    mock_commit_message = "feat: add hello print statement"

    mocker.patch(
        "ai_toolkit.commands.commit.get_staged_diff",
        return_value=mock_diff
    )
    mocker.patch(
        "ai_toolkit.commands.commit.generate_commit_message",
        return_value=mock_commit_message
    )
    mocker.patch(
        "ai_toolkit.commands.commit.perform_git_commit",
        return_value=False
    )

    runner = CliRunner()
    result = runner.invoke(main.cli, ["commit"], input="commit\n")

    assert result.exit_code == 0
    assert "📝 Here's what I came up with:" in result.output
    # perform_git_commit already displays error message


def test_commit_command_no_staged_changes(mocker):
    """Test commit command when there are no staged changes."""
    mocker.patch(
        "ai_toolkit.commands.commit.get_staged_diff",
        return_value=None
    )

    runner = CliRunner()
    result = runner.invoke(main.cli, ["commit"])

    assert result.exit_code == 0
    assert "Looks like there's nothing staged" in result.output
    assert "git add" in result.output


def test_commit_command_generation_failure(mocker):
    """Test commit command when message generation fails."""
    mock_diff = "diff --git a/test.py b/test.py\n+print('hello')"

    mocker.patch(
        "ai_toolkit.commands.commit.get_staged_diff",
        return_value=mock_diff
    )
    mocker.patch(
        "ai_toolkit.commands.commit.generate_commit_message",
        return_value=None
    )

    runner = CliRunner()
    result = runner.invoke(main.cli, ["commit"])

    assert result.exit_code == 0
    # When generation fails the command exits quietly
    assert result.output.strip() == ""


def test_commit_command_with_custom_model(mocker):
    """Test commit command with custom model parameter passed at CLI group level."""
    mock_diff = "diff --git a/test.py b/test.py\n+print('hello')"
    mock_commit_message = "feat: add hello print statement"

    mocker.patch(
        "ai_toolkit.commands.commit.get_staged_diff",
        return_value=mock_diff
    )
    mock_generate = mocker.patch(
        "ai_toolkit.commands.commit.generate_commit_message",
        return_value=mock_commit_message
    )
    mocker.patch(
        "ai_toolkit.commands.commit.perform_git_commit",
        return_value=True
    )

    runner = CliRunner()
    # Pass custom model via CLI group-level option (before subcommand)
    result = runner.invoke(
        main.cli,
        ["--model", "anthropic/claude-3-5-sonnet-20241022", "commit"],
        input="\n"
    )

    assert result.exit_code == 0
    assert "📝 Here's what I came up with:" in result.output
    assert mock_commit_message in result.output
    # Verify the custom model was passed to generate_commit_message
    assert mock_generate.call_count == 1
    call_kwargs = mock_generate.call_args.kwargs
    assert call_kwargs["model"] == "anthropic/claude-3-5-sonnet-20241022"


def test_commit_command_registered_in_cli():
    """Test that commit command is registered in the main CLI group."""
    from ai_toolkit import main

    assert "commit" in main.cli.commands
