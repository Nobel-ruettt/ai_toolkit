import click
import subprocess
import warnings
from typing import Optional, Any
from litellm import completion

# Suppress Pydantic serialization warnings from litellm
warnings.filterwarnings("ignore", message="Pydantic serializer warnings.*", category=UserWarning)


# Prompt template for generating conventional commit messages
COMMIT_MESSAGE_PROMPT = """You are an expert software developer tasked with writing a clear, concise commit message following the Conventional Commits specification.

## Conventional Commits Format:
<type>[optional scope]: <description>

[optional body]

## Types:
- feat: A new feature
- fix: A bug fix
- docs: Documentation only changes
- style: Changes that don't affect code meaning (formatting, whitespace, etc.)
- refactor: Code change that neither fixes a bug nor adds a feature
- perf: Performance improvement
- test: Adding or updating tests
- build: Changes to build system or dependencies
- ci: Changes to CI configuration
- chore: Other changes that don't modify src or test files

## Instructions:
1. Analyze the git diff provided below
2. Determine the appropriate commit type based on the changes
3. Write a clear, imperative mood description (e.g., "add feature" not "added feature")
4. Keep the first line under 72 characters
5. If the changes are complex, include a body with:
   - Why the change was made
   - What was changed
   - Any important implementation details
6. Return ONLY the commit message text (no markdown code blocks, no explanations)
7. Use present tense, imperative mood
8. Be specific but concise

## Git Diff:
<diff>
{diff}
</diff>

## Commit Message:"""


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


def generate_commit_message(diff: str) -> Optional[str]:
    """
    Generate a commit message using LLM based on the git diff.
    
    Args:
        diff: The git diff output
        
    Returns:
        The generated commit message, or None if generation fails
    """
    try:
        prompt = COMMIT_MESSAGE_PROMPT.format(diff=diff)
        
        click.echo("Generating the commit message...\n")
        
        response: Any = completion(
            model="openai/gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            stream=False,
        )
        
        commit_message = response.choices[0].message.content.strip()
        return commit_message
    except Exception as e:
        click.echo(f"Error generating commit message: {e}", err=True)
        return None


def perform_git_commit(commit_message: str) -> bool:
    """
    Perform the actual git commit with the provided message.
    
    Args:
        commit_message: The commit message to use
        
    Returns:
        True if commit was successful, False otherwise
    """
    try:
        result = subprocess.run(
            ["git", "commit", "-m", commit_message],
            capture_output=True,
            text=True,
            check=True,
        )
        return True
    except subprocess.CalledProcessError as e:
        click.echo(f"Error committing changes: {e.stderr}", err=True)
        return False
    except FileNotFoundError:
        click.echo("Error: git command not found. Please ensure git is installed.", err=True)
        return False


@click.command()
def commit():
    """Generate a commit message based on staged changes."""
    diff = get_staged_diff()
    
    if diff is None:
        click.echo("No staged changes found. Stage your changes with 'git add' first.")
        return
    
    # Generate commit message using LLM
    commit_message = generate_commit_message(diff)
    
    if commit_message is None:
        click.echo("Failed to generate commit message.")
        return
    
    # Display the generated commit message
    click.echo("\nGenerated Commit Message:")
    click.echo("=" * 60)
    click.echo(commit_message)
    click.echo("=" * 60)
    
    # Ask for user confirmation
    if click.confirm("\nDo you want to proceed with this commit?", default=True):
        # Perform the commit
        if perform_git_commit(commit_message):
            click.echo("\n✓ Commit successful!")
        else:
            click.echo("\n✗ Commit failed.")
    else:
        click.echo("\nAborted.")
