from typing import Optional, Literal
from git import Repo, GitCommandError


DiffMode = Literal["staged", "uncommitted"]


class GitHelper:
    """Utility wrapper around GitPython for common git operations.

    Methods here raise GitPython exceptions (e.g., GitCommandError) to allow
    callers to decide how to handle errors and display messages.
    """

    @staticmethod
    def get_repo() -> Repo:
        return Repo(search_parent_directories=True)

    @staticmethod
    def get_diff(mode: DiffMode = "staged") -> Optional[str]:
        """Return the git diff based on the specified mode.

        Args:
            mode: Either "staged" for staged changes or "uncommitted" for unstaged changes.

        Returns:
            The diff output as a string, or None if there are no changes.

        Raises:
            GitCommandError: If git command fails.
        """
        if mode == "staged":
            return GitHelper._staged_diff()
        elif mode == "uncommitted":
            return GitHelper._uncommitted_diff()
        else:
            raise ValueError(f"Invalid mode: {mode}. Must be 'staged' or 'uncommitted'.")

    @staticmethod
    def _staged_diff() -> Optional[str]:
        """Return the staged diff (equivalent to `git diff --staged`).

        Returns None when there are no staged changes.
        """
        repo = GitHelper.get_repo()
        diff_output = repo.git.diff("--staged")
        diff_output = diff_output.strip()
        return diff_output if diff_output else None

    @staticmethod
    def _uncommitted_diff() -> Optional[str]:
        """Return the uncommitted diff (equivalent to `git diff`).

        Returns None when there are no uncommitted changes.
        """
        repo = GitHelper.get_repo()
        diff_output = repo.git.diff()
        diff_output = diff_output.strip()
        return diff_output if diff_output else None

    @staticmethod
    def commit(message: str) -> None:
        """Create a commit with the provided message using the repo index."""
        repo = GitHelper.get_repo()
        repo.index.commit(message)
