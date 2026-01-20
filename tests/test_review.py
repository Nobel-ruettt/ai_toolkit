"""Tests for the review command functionality."""

import pytest
from types import SimpleNamespace
from click.testing import CliRunner
from git import GitCommandError

from ai_toolkit.commands.review import review, perform_review
from ai_toolkit.commands.review_models import ReviewComment, ReviewResult


class TestReviewModels:
    """Test the review data models."""

    def test_review_comment_creation(self):
        """Test creating a ReviewComment."""
        comment = ReviewComment(
            file_path="test.py",
            line_number=42,
            comment="Test comment"
        )
        assert comment.file_path == "test.py"
        assert comment.line_number == 42
        assert comment.comment == "Test comment"

    def test_review_comment_str(self):
        """Test ReviewComment string representation."""
        comment = ReviewComment("test.py", 42, "Test comment")
        assert str(comment) == "test.py:42 - Test comment"

    def test_review_result_creation(self):
        """Test creating an empty ReviewResult."""
        result = ReviewResult()
        assert len(result.comments) == 0
        assert not result.has_comments()

    def test_review_result_add_comment(self):
        """Test adding comments to ReviewResult."""
        result = ReviewResult()
        result.add_comment("test.py", 10, "First comment")
        result.add_comment("test.py", 20, "Second comment")
        
        assert len(result.comments) == 2
        assert result.has_comments()
        assert result.comments[0].file_path == "test.py"
        assert result.comments[0].line_number == 10

    def test_review_result_str_no_comments(self):
        """Test ReviewResult string with no comments."""
        result = ReviewResult()
        assert str(result) == "No review comments"

    def test_review_result_str_with_comments(self):
        """Test ReviewResult string with comments."""
        result = ReviewResult()
        result.add_comment("test.py", 10, "Comment 1")
        result.add_comment("test.py", 20, "Comment 2")
        
        output = str(result)
        assert "Found 2 review comment(s)" in output
        assert "test.py:10 - Comment 1" in output
        assert "test.py:20 - Comment 2" in output


class TestPerformReview:
    """Test the review analysis logic."""

    def test_perform_review_calls_both_analyzers(self, mocker):
        """Test that perform_review calls both syntax and logic analyzers."""
        mock_response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(
                content="[ANALYSIS]\nMocked analysis\n[/ANALYSIS][SUGGESTIONS]\nMocked suggestions\n[/SUGGESTIONS]"
            ))]
        )
        mock_completion = mocker.patch("ai_toolkit.commands.review.completion", return_value=mock_response)
        
        result = perform_review("test diff", model="openai/gpt-4o-mini")
        
        # Should call completion twice (syntax and logic)
        assert mock_completion.call_count == 2
        assert not result.has_comments()
        assert isinstance(result, ReviewResult)

    def test_perform_review_returns_empty_result(self, mocker):
        """Test that perform_review currently returns empty ReviewResult."""
        mock_response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(
                content="[ANALYSIS]\nTest\n[/ANALYSIS][SUGGESTIONS]\nNone\n[/SUGGESTIONS]"
            ))]
        )
        mocker.patch("ai_toolkit.commands.review.completion", return_value=mock_response)
        
        result = perform_review("any diff content", model="openai/gpt-4o-mini")
        assert not result.has_comments()
        assert isinstance(result, ReviewResult)


class TestAnalyzers:
    """Test the syntax and logic analyzer functions."""

    def test_analyze_syntax_with_model(self, mocker):
        """Test analyze_syntax calls LLM with model."""
        from ai_toolkit.commands.review import analyze_syntax
        
        mock_response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(
                content="[ANALYSIS]\nSyntax check passed\n[/ANALYSIS][SUGGESTIONS]\nNo issues\n[/SUGGESTIONS]"
            ))]
        )
        mock_completion = mocker.patch("ai_toolkit.commands.review.completion", return_value=mock_response)
        
        result = analyze_syntax("test diff", model="openai/gpt-4o-mini")
        
        assert mock_completion.call_count == 1
        assert "[ANALYSIS]" in result
        assert "Syntax check passed" in result
        
        # Verify the prompt template was used
        call_kwargs = mock_completion.call_args.kwargs
        assert call_kwargs["model"] == "openai/gpt-4o-mini"
        messages = call_kwargs["messages"]
        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert "automated Python linter" in messages[0]["content"]

    def test_analyze_syntax_handles_llm_error(self, mocker):
        """Test analyze_syntax handles LLM errors gracefully."""
        from ai_toolkit.commands.review import analyze_syntax
        
        mocker.patch("ai_toolkit.commands.review.completion", side_effect=Exception("API Error"))
        
        result = analyze_syntax("test diff", model="openai/gpt-4o-mini")
        
        assert "[ANALYSIS]" in result
        assert "Failed to analyze syntax" in result
        assert "[SUGGESTIONS]" in result

    def test_analyze_logic_with_model(self, mocker):
        """Test analyze_logic calls LLM with model."""
        from ai_toolkit.commands.review import analyze_logic
        
        mock_response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(
                content="[ANALYSIS]\nLogic review complete\n[/ANALYSIS][SUGGESTIONS]\nConsider edge cases\n[/SUGGESTIONS]"
            ))]
        )
        mock_completion = mocker.patch("ai_toolkit.commands.review.completion", return_value=mock_response)
        
        result = analyze_logic("test diff", model="openai/gpt-4o-mini")
        
        assert mock_completion.call_count == 1
        assert "[ANALYSIS]" in result
        assert "Logic review complete" in result
        
        # Verify the prompt template was used
        call_kwargs = mock_completion.call_args.kwargs
        assert call_kwargs["model"] == "openai/gpt-4o-mini"
        messages = call_kwargs["messages"]
        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert "senior software architect" in messages[0]["content"]

    def test_analyze_logic_handles_llm_error(self, mocker):
        """Test analyze_logic handles LLM errors gracefully."""
        from ai_toolkit.commands.review import analyze_logic
        
        mocker.patch("ai_toolkit.commands.review.completion", side_effect=Exception("API Error"))
        
        result = analyze_logic("test diff", model="openai/gpt-4o-mini")
        
        assert "[ANALYSIS]" in result
        assert "Failed to analyze logic" in result
        assert "[SUGGESTIONS]" in result


class TestReviewCommand:
    """Test the review CLI command."""

    def test_review_staged_default(self, mocker):
        """Test that review defaults to staged changes."""
        runner = CliRunner()
        
        mocker.patch("ai_toolkit.commands.review.GitHelper.get_diff", return_value=None)
        result = runner.invoke(review, [], obj={"model": "openai/gpt-4o-mini"})
        
        assert result.exit_code == 0
        assert "No staged changes to review" in result.output

    def test_review_staged_explicit(self, mocker):
        """Test reviewing staged changes explicitly."""
        runner = CliRunner()
        
        mock_diff = mocker.patch("ai_toolkit.commands.review.GitHelper.get_diff", return_value=None)
        result = runner.invoke(review, ["--staged"], obj={"model": "openai/gpt-4o-mini"})
        
        assert result.exit_code == 0
        assert "No staged changes to review" in result.output
        mock_diff.assert_called_once_with("staged")

    def test_review_uncommitted(self, mocker):
        """Test reviewing uncommitted changes."""
        runner = CliRunner()
        
        mock_diff = mocker.patch("ai_toolkit.commands.review.GitHelper.get_diff", return_value=None)
        result = runner.invoke(review, ["--uncommitted"], obj={"model": "openai/gpt-4o-mini"})
        
        assert result.exit_code == 0
        assert "No uncommitted changes to review" in result.output
        mock_diff.assert_called_once_with("uncommitted")

    def test_review_with_changes(self, mocker):
        """Test reviewing changes with LLM."""
        runner = CliRunner()
        diff_content = """
            +++ b/test.py
            @@ -1,1 +1,2 @@
            +def hello():
            +    return "world"
            """
        
        mocker.patch("ai_toolkit.commands.review.GitHelper.get_diff", return_value=diff_content)
        
        mock_response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(
                content="[ANALYSIS]\nTest analysis\n[/ANALYSIS][SUGGESTIONS]\nNone\n[/SUGGESTIONS]"
            ))]
        )
        mock_completion = mocker.patch("ai_toolkit.commands.review.completion", return_value=mock_response)
        
        result = runner.invoke(review, [], obj={"model": "openai/gpt-4o-mini"})
        
        assert result.exit_code == 0
        # The pipeline prints both analysis phases followed by the
        # final human-friendly conclusion. Ensure all parts are present.
        assert "--- SYNTAX REVIEW ---" in result.output
        assert "Test analysis" in result.output
        assert "--- LOGIC REVIEW ---" in result.output
        assert "No issues found" in result.output
        # Should call completion twice (syntax and logic)
        assert mock_completion.call_count == 2

    def test_review_git_error(self, mocker):
        """Test handling git errors."""
        runner = CliRunner()
        
        mocker.patch("ai_toolkit.commands.review.GitHelper.get_diff", side_effect=GitCommandError("git diff", "Error"))
        result = runner.invoke(review, [], obj={"model": "openai/gpt-4o-mini"})
        
        assert result.exit_code == 1
        assert "Git error" in result.output

    def test_review_unexpected_error(self, mocker):
        """Test handling unexpected errors."""
        runner = CliRunner()
        
        mocker.patch("ai_toolkit.commands.review.GitHelper.get_diff", side_effect=Exception("Unexpected error"))
        result = runner.invoke(review, [], obj={"model": "openai/gpt-4o-mini"})
        
        assert result.exit_code == 1
        assert "Unexpected error" in result.output

    def test_review_with_model_context(self, mocker):
        """Test review command with model provided in context."""
        runner = CliRunner()
        diff_content = """
            +++ b/test.py
            @@ -1,1 +1,2 @@
            +def hello():
            +    return "world"
            """
        
        mocker.patch("ai_toolkit.commands.review.GitHelper.get_diff", return_value=diff_content)
        
        mock_response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(
                content="[ANALYSIS]\nTest analysis\n[/ANALYSIS][SUGGESTIONS]\nTest suggestions\n[/SUGGESTIONS]"
            ))]
        )
        mock_completion = mocker.patch("ai_toolkit.commands.review.completion", return_value=mock_response)
        
        # Provide context with model
        result = runner.invoke(review, [], obj={"model": "openai/gpt-4o-mini"})
        
        assert result.exit_code == 0
        assert "--- SYNTAX REVIEW ---" in result.output
        assert "--- LOGIC REVIEW ---" in result.output
        assert "Test analysis" in result.output
        assert "No issues found" in result.output
        # Should call completion twice (syntax and logic)
        assert mock_completion.call_count == 2

    def test_review_prints_analysis_phases(self, mocker):
        """Test that review prints both analysis phases."""
        runner = CliRunner()
        diff_content = "+++ b/test.py\n@@ -1,1 +1,2 @@\n+def hello():\n+    pass"
        
        mocker.patch("ai_toolkit.commands.review.GitHelper.get_diff", return_value=diff_content)
        
        mock_response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(
                content="[ANALYSIS]\nPhase output\n[/ANALYSIS][SUGGESTIONS]\nNone\n[/SUGGESTIONS]"
            ))]
        )
        mocker.patch("ai_toolkit.commands.review.completion", return_value=mock_response)
        
        result = runner.invoke(review, [], obj={"model": "openai/gpt-4o-mini"})
        
        # Verify the output structure
        assert result.exit_code == 0
        output_lines = result.output.split("\n")
        
        # Find the review sections
        syntax_idx = None
        logic_idx = None
        for i, line in enumerate(output_lines):
            if "--- SYNTAX REVIEW ---" in line:
                syntax_idx = i
            elif "--- LOGIC REVIEW ---" in line:
                logic_idx = i
        
        assert syntax_idx is not None, "Syntax review section not found"
        assert logic_idx is not None, "Logic review section not found"
        assert syntax_idx < logic_idx, "Syntax review should come before logic review"


class TestPromptTemplates:
    """Test the prompt templates are correctly formatted."""

    def test_syntax_review_template_exists(self):
        """Test that SYNTAX_REVIEW_TEMPLATE is defined."""
        from ai_toolkit.commands.review import SYNTAX_REVIEW_TEMPLATE
        
        assert SYNTAX_REVIEW_TEMPLATE is not None
        assert len(SYNTAX_REVIEW_TEMPLATE) > 0
        assert "automated Python linter" in SYNTAX_REVIEW_TEMPLATE
        assert "[ANALYSIS]" in SYNTAX_REVIEW_TEMPLATE
        assert "[SUGGESTIONS]" in SYNTAX_REVIEW_TEMPLATE
        assert "PEP 8" in SYNTAX_REVIEW_TEMPLATE

    def test_logic_review_template_exists(self):
        """Test that LOGIC_REVIEW_TEMPLATE is defined."""
        from ai_toolkit.commands.review import LOGIC_REVIEW_TEMPLATE
        
        assert LOGIC_REVIEW_TEMPLATE is not None
        assert len(LOGIC_REVIEW_TEMPLATE) > 0
        assert "senior software architect" in LOGIC_REVIEW_TEMPLATE
        assert "[ANALYSIS]" in LOGIC_REVIEW_TEMPLATE
        assert "[SUGGESTIONS]" in LOGIC_REVIEW_TEMPLATE
        assert "Chain-of-Thought" in LOGIC_REVIEW_TEMPLATE

    def test_syntax_template_format_instructions(self):
        """Test that SYNTAX_REVIEW_TEMPLATE has proper format instructions."""
        from ai_toolkit.commands.review import SYNTAX_REVIEW_TEMPLATE
        
        # Check for severity levels
        assert "ERROR" in SYNTAX_REVIEW_TEMPLATE
        assert "WARNING" in SYNTAX_REVIEW_TEMPLATE
        assert "INFO" in SYNTAX_REVIEW_TEMPLATE
        
        # Check for required elements
        assert "syntax errors" in SYNTAX_REVIEW_TEMPLATE.lower()
        assert "code smells" in SYNTAX_REVIEW_TEMPLATE.lower()

    def test_logic_template_format_instructions(self):
        """Test that LOGIC_REVIEW_TEMPLATE has proper format instructions."""
        from ai_toolkit.commands.review import LOGIC_REVIEW_TEMPLATE
        
        # Check for Chain-of-Thought steps
        assert "First, understand the overall goal" in LOGIC_REVIEW_TEMPLATE
        assert "Second, analyze its logic line-by-line" in LOGIC_REVIEW_TEMPLATE
        assert "Third, formulate your suggestions" in LOGIC_REVIEW_TEMPLATE
        
        # Check for focus areas
        assert "logical errors" in LOGIC_REVIEW_TEMPLATE.lower()
        assert "edge cases" in LOGIC_REVIEW_TEMPLATE.lower()

