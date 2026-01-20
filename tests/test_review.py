"""Tests for the review command functionality."""

from click.testing import CliRunner
from unittest.mock import patch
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

    def test_perform_review_returns_empty_result(self):
        """Test that perform_review currently returns empty results (stub implementation)."""
        result = perform_review("any diff content")
        assert not result.has_comments()
        assert isinstance(result, ReviewResult)


class TestReviewCommand:
    """Test the review CLI command."""

    def test_review_staged_default(self):
        """Test that review defaults to staged changes."""
        runner = CliRunner()
        
        with patch("ai_toolkit.commands.review.GitHelper.get_diff") as mock_diff:
            mock_diff.return_value = None
            result = runner.invoke(review, [])
            
            assert result.exit_code == 0
            assert "No staged changes to review" in result.output
            mock_diff.assert_called_once_with("staged")

    def test_review_staged_explicit(self):
        """Test reviewing staged changes explicitly."""
        runner = CliRunner()
        
        with patch("ai_toolkit.commands.review.GitHelper.get_diff") as mock_diff:
            mock_diff.return_value = None
            result = runner.invoke(review, ["--staged"])
            
            assert result.exit_code == 0
            assert "No staged changes to review" in result.output
            mock_diff.assert_called_once_with("staged")

    def test_review_uncommitted(self):
        """Test reviewing uncommitted changes."""
        runner = CliRunner()
        
        with patch("ai_toolkit.commands.review.GitHelper.get_diff") as mock_diff:
            mock_diff.return_value = None
            result = runner.invoke(review, ["--uncommitted"])
            
            assert result.exit_code == 0
            assert "No uncommitted changes to review" in result.output
            mock_diff.assert_called_once_with("uncommitted")

    def test_review_with_changes(self):
        """Test reviewing changes (currently returns no issues with stub implementation)."""
        runner = CliRunner()
        diff_content = """
            +++ b/test.py
            @@ -1,1 +1,2 @@
            +def hello():
            +    return "world"
            """
        
        with patch("ai_toolkit.commands.review.GitHelper.get_diff") as mock_diff:
            mock_diff.return_value = diff_content
            result = runner.invoke(review, [])
            
            assert result.exit_code == 0
            assert "No issues found" in result.output

    def test_review_git_error(self):
        """Test handling git errors."""
        runner = CliRunner()
        
        with patch("ai_toolkit.commands.review.GitHelper.get_diff") as mock_diff:
            mock_diff.side_effect = GitCommandError("git diff", "Error")
            result = runner.invoke(review, [])
            
            assert result.exit_code == 1
            assert "Git error" in result.output

    def test_review_unexpected_error(self):
        """Test handling unexpected errors."""
        runner = CliRunner()
        
        with patch("ai_toolkit.commands.review.GitHelper.get_diff") as mock_diff:
            mock_diff.side_effect = Exception("Unexpected error")
            result = runner.invoke(review, [])
            
            assert result.exit_code == 1
            assert "Unexpected error" in result.output

