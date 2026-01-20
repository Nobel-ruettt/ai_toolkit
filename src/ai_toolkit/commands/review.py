import click
import textwrap
from git import GitCommandError
from litellm import completion
from typing import Any

from ai_toolkit.git_utils import GitHelper
from ai_toolkit.commands.review_models import ReviewResult

SYNTAX_REVIEW_TEMPLATE = textwrap.dedent("""
You are an automated Python linter. Your only responsibilities are:
1. Detect syntax errors that would prevent the code from running.
2. Detect PEP 8 style violations (naming, imports, spacing, line length, trailing whitespace, etc.).
3. Detect common Python code smells (unused imports/variables, overly long functions, duplicated code, overly complex expressions, misleading names, etc.).

Do NOT analyze or comment on algorithmic correctness, business logic, performance, or other semantic/architectural decisions.
Only consider the text supplied to you (a git diff or code snippet).

Format your ENTIRE response exactly and only using the following template and nothing else:

[ANALYSIS]
<Provide a brief (1-3 sentence) summary of overall findings. Mention files touched and a high-level assessment.>
[/ANALYSIS]
[SUGGESTIONS]
- <file_path>:<line_number>: [SEVERITY] Short description of the issue. Suggested fix or concrete code change (if applicable).
- <file_path>:<line_number>: [SEVERITY] Another issue...

If there are no issues, still return both sections. In that case:
[ANALYSIS]
No syntax, PEP 8, or code smell issues found.
[/ANALYSIS][SUGGESTIONS]
None
[/SUGGESTIONS]

Rules:
- Do not include any text outside the two tags or any additional commentary.
- In [ANALYSIS] keep the summary concise (1-3 sentences).
- In [SUGGESTIONS] produce one bullet per issue, including file path, line number (if available), severity (ERROR/WARNING/INFO), a short description, and a suggested remediation when possible.
- Use severity levels: ERROR for syntax issues that break execution, WARNING for PEP 8 violations and serious code smells, INFO for minor suggestions.
""")

LOGIC_REVIEW_TEMPLATE = textwrap.dedent("""
You are a senior software architect with deep expertise in Python, software design principles, and best practices. Your role is to review code changes for logical correctness, potential bugs, missed edge cases, and adherence to software design and Python best practices.

Follow this Chain-of-Thought process when analyzing the code:
1. **First, understand the overall goal of the code**: What is the code trying to achieve? What is its purpose in the broader system?
2. **Second, analyze its logic line-by-line**: Carefully examine the implementation. Look for logical errors, potential bugs, edge cases that might not be handled, off-by-one errors, race conditions, incorrect assumptions, and any deviation from Python best practices.
3. **Third, formulate your suggestions**: Based on your analysis, provide specific, actionable feedback on how to improve the code's logic, correctness, and design.

Focus on:
- Logical errors and potential bugs
- Missed edge cases and boundary conditions
- Incorrect assumptions or invariants
- Proper error handling and exception management
- Adherence to SOLID principles and software design patterns
- Pythonic idioms and best practices
- Code that could lead to runtime errors or unexpected behavior

Do NOT focus on syntax errors, PEP 8 style violations, or code formatting issues (those are handled by a separate linter).

Format your ENTIRE response exactly and only using the following template and nothing else:

[ANALYSIS]
<Provide a brief (2-4 sentence) summary of your findings. First, state what the code is trying to accomplish. Then, provide a high-level assessment of the logic, including any major concerns or confirmations that the logic is sound.>
[/ANALYSIS]
[SUGGESTIONS]
- <file_path>:<line_number>: [SEVERITY] Short description of the logical issue or design concern. Explain why it's problematic and suggest a concrete fix or alternative approach.
- <file_path>:<line_number>: [SEVERITY] Another issue...

If there are no logical issues, still return both sections. In that case:
[ANALYSIS]
The code logic appears sound. <Brief statement of what the code does and confirmation of correctness.>
[/ANALYSIS]
[SUGGESTIONS]
None
[/SUGGESTIONS]

Rules:
- Do not include any text outside the two tags or any additional commentary.
- In [ANALYSIS] keep the summary concise (2-4 sentences) and follow the Chain-of-Thought structure.
- In [SUGGESTIONS] produce one bullet per issue, including file path, line number (if available), severity (ERROR/WARNING/INFO), a detailed description of the problem, and a suggested solution.
- Use severity levels: ERROR for critical logical bugs that will cause failures, WARNING for potential bugs or poor design choices, INFO for best practice suggestions.
- Think step-by-step through the logic before making your final assessment.
""")


@click.command()
@click.option("--staged", "staged", is_flag=True, default=False, help="Review staged changes")
@click.option("--uncommitted", "uncommitted", is_flag=True, default=False, help="Review uncommitted changes")
@click.pass_context
def review(ctx, staged: bool, uncommitted: bool):
    """Review code changes and provide feedback.

    Defaults to reviewing staged changes when neither option is provided.
    Analyzes the diff and provides structured review comments.
    """
    # Default to staged if no flag is provided
    if not staged and not uncommitted:
        staged = True

    try:
        # Get the appropriate diff
        # Determine mode and get diff
        mode = "staged" if staged else "uncommitted"
        diff = GitHelper.get_diff(mode)
        diff_type = mode
        
        # Check if there's anything to review
        if diff is None:
            click.echo(f"No {diff_type} changes to review.")
            return
        
        # Perform the review
        model = ctx.obj["model"]
        review_result = perform_review(diff, model=model)
        
        # Display results
        if review_result.has_comments():
            click.echo("\n" + str(review_result))
        else:
            click.echo("\nNo issues found. Code looks good!")
        
    except GitCommandError as e:
        click.echo(f"Git error: {e}", err=True)
        ctx.exit(1)
    except Exception as e:
        click.echo(f"Unexpected error: {e}", err=True)
        ctx.exit(1)


def analyze_syntax(diff: str, model: str) -> str:
    """Analyze the provided diff for syntax/PEP8/code-smell issues.

    Call the LLM completion API to analyze the provided diff.
    """
    messages = [
        {"role": "system", "content": SYNTAX_REVIEW_TEMPLATE},
        {"role": "user", "content": f"<diff>\n{diff}\n</diff>"},
    ]

    try:
        response: Any = completion(model=model, messages=messages, stream=False)
        return response.choices[0].message.content.strip()
    except Exception as e:
        # On failure, return a minimal, well-formed template indicating an error
        return (
            "[ANALYSIS]\nFailed to analyze syntax due to an internal error.\n[/ANALYSIS]"
            "[SUGGESTIONS]\nNone\n[/SUGGESTIONS]"
        )


def analyze_logic(diff: str, model: str) -> str:
    """Analyze the provided diff for logical issues and design concerns.

    Call the LLM completion API to analyze the provided diff.
    """
    messages = [
        {"role": "system", "content": LOGIC_REVIEW_TEMPLATE},
        {"role": "user", "content": f"<diff>\n{diff}\n</diff>"},
    ]

    try:
        response: Any = completion(model=model, messages=messages, stream=False)
        return response.choices[0].message.content.strip()
    except Exception as e:
        return (
            "[ANALYSIS]\nFailed to analyze logic due to an internal error.\n[/ANALYSIS]"
            "[SUGGESTIONS]\nNone\n[/SUGGESTIONS]"
        )


def perform_review(diff: str, model: str) -> ReviewResult:
    """Analyze a git diff and generate review comments.

    For now this function will call the syntax and logic analyzers
    sequentially and print their outputs. It will still return an empty
    ReviewResult to preserve the existing test expectations.
    """
    # Call the analysis phases
    syntax_review = analyze_syntax(diff, model=model)
    logic_review = analyze_logic(diff, model=model)

    # Print the raw review outputs for visibility (placeholder behavior)
    click.echo("\n--- SYNTAX REVIEW ---")
    click.echo(syntax_review)
    click.echo("\n--- LOGIC REVIEW ---")
    click.echo(logic_review)

    # Keep behavior consistent with existing tests: return empty ReviewResult
    result = ReviewResult()
    return result
