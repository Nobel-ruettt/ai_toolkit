from typing import Optional
from git import Repo, GitCommandError


class GitHelper:
    """Utility wrapper around GitPython for common git operations.

    Methods here raise GitPython exceptions (e.g., GitCommandError) to allow
    callers to decide how to handle errors and display messages.
    """

    @staticmethod
    def get_repo() -> Repo:
        return Repo(search_parent_directories=True)

    @staticmethod
    def staged_diff() -> Optional[str]:
        """Return the staged diff (equivalent to `git diff --staged`).

        Returns None when there are no staged changes.
        """
        repo = GitHelper.get_repo()
        diff_output = repo.git.diff("--staged")
        diff_output = diff_output.strip()
        return diff_output if diff_output else None

    @staticmethod
    def commit(message: str) -> None:
        """Create a commit with the provided message using the repo index."""
        repo = GitHelper.get_repo()
        repo.index.commit(message)
