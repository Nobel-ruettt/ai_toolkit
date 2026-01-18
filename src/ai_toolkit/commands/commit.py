import click
import subprocess
from typing import Optional


def get_staged_diff() -> Optional[str]:
    """
    Retrieve the git diff of staged changes.
    
    Returns:
        The diff output as a string, or None if there's an error or no staged changes.
    """
    try:
        result = subprocess.run(
            ["git", "diff", "--staged"],
            capture_output=True,
            text=True,
            check=True,
        )
        diff_output = result.stdout.strip()
        return diff_output if diff_output else None
    except subprocess.CalledProcessError as e:
        click.echo(f"Error retrieving staged changes: {e}", err=True)
        return None
    except FileNotFoundError:
        click.echo("Error: git command not found. Please ensure git is installed.", err=True)
        return None


@click.command()
def commit():
    """Generate a commit message based on staged changes."""
    diff = get_staged_diff()
    
    if diff is None:
        click.echo("No staged changes found. Stage your changes with 'git add' first.")
        return
    
    # TODO: Use LLM to generate commit message from diff
    click.echo("Staged changes retrieved successfully!")
    click.echo(f"\nDiff preview:\n{diff}")
