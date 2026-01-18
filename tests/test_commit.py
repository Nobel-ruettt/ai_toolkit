import subprocess
from click.testing import CliRunner
from ai_toolkit.commands.commit import commit, get_staged_diff


def test_get_staged_diff_with_changes(mocker):
    """Test get_staged_diff when there are staged changes."""
    mock_result = mocker.Mock()
    mock_result.stdout = "diff --git a/file.py b/file.py\n+new line"
    mock_result.returncode = 0
    
    mocker.patch("subprocess.run", return_value=mock_result)
    
    diff = get_staged_diff()
    assert diff == "diff --git a/file.py b/file.py\n+new line"


def test_get_staged_diff_no_changes(mocker):
    """Test get_staged_diff when there are no staged changes."""
    mock_result = mocker.Mock()
    mock_result.stdout = ""
    mock_result.returncode = 0
    
    mocker.patch("subprocess.run", return_value=mock_result)
    
    diff = get_staged_diff()
    assert diff is None


def test_get_staged_diff_git_error(mocker):
    """Test get_staged_diff when git command fails."""
    mocker.patch(
        "subprocess.run",
        side_effect=subprocess.CalledProcessError(1, "git")
    )
    
    diff = get_staged_diff()
    assert diff is None


def test_get_staged_diff_git_not_found(mocker):
    """Test get_staged_diff when git is not installed."""
    mocker.patch(
        "subprocess.run",
        side_effect=FileNotFoundError()
    )
    
    diff = get_staged_diff()
    assert diff is None


def test_commit_command_with_staged_changes(mocker):
    """Test commit command when there are staged changes."""
    mock_diff = "diff --git a/test.py b/test.py\n+print('hello')"
    mocker.patch(
        "ai_toolkit.commands.commit.get_staged_diff",
        return_value=mock_diff
    )
    
    runner = CliRunner()
    result = runner.invoke(commit)
    
    assert result.exit_code == 0
    assert "Staged changes retrieved successfully!" in result.output
    assert "Diff preview" in result.output


def test_commit_command_no_staged_changes(mocker):
    """Test commit command when there are no staged changes."""
    mocker.patch(
        "ai_toolkit.commands.commit.get_staged_diff",
        return_value=None
    )
    
    runner = CliRunner()
    result = runner.invoke(commit)
    
    assert result.exit_code == 0
    assert "No staged changes found" in result.output
    assert "git add" in result.output


def test_commit_command_registered_in_cli():
    """Test that commit command is registered in the main CLI group."""
    from ai_toolkit import main
    
    assert "commit" in main.cli.commands
