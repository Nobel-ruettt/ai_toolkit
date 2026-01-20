"""Tests for the review command functionality."""

import pytest
from click.testing import CliRunner
from unittest.mock import patch, MagicMock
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

    def test_perform_review_empty_diff(self):
        """Test reviewing an empty diff."""
        result = perform_review("")
        assert not result.has_comments()

    def test_perform_review_detects_todo(self):
        """Test detecting TODO comments."""
        diff = """
+++ b/test.py
@@ -1,1 +1,2 @@
+# TODO: Fix this later
"""
        result = perform_review(diff)
        assert result.has_comments()
        assert any("TODO" in c.comment for c in result.comments)

    def test_perform_review_detects_print_statement(self):
        """Test detecting print statements."""
        diff = """
+++ b/test.py
@@ -1,1 +1,2 @@
+print("debug info")
"""
        result = perform_review(diff)
        assert result.has_comments()
        assert any("Debug statement" in c.comment for c in result.comments)

    def test_perform_review_detects_console_log(self):
        """Test detecting console.log statements."""
        diff = """
+++ b/test.js
@@ -1,1 +1,2 @@
+console.log("debug");
"""
        result = perform_review(diff)
        assert result.has_comments()
        assert any("Debug statement" in c.comment for c in result.comments)

    def test_perform_review_detects_long_lines(self):
        """Test detecting lines that are too long."""
        long_line = "+" + "a" * 130  # Line longer than 120 characters
        diff = f"""
+++ b/test.py
@@ -1,1 +1,2 @@
{long_line}
"""
        result = perform_review(diff)
        assert result.has_comments()
        assert any("Line too long" in c.comment for c in result.comments)

    def test_perform_review_clean_code(self):
        """Test reviewing clean code with no issues."""
        diff = """
+++ b/test.py
@@ -1,1 +1,3 @@
+def hello():
+    return "world"
"""
        result = perform_review(diff)
        assert not result.has_comments()

    def test_perform_review_multiple_files(self):
        """Test reviewing multiple files."""
        diff = """
+++ b/file1.py
@@ -1,1 +1,2 @@
+# TODO: Implement
+++ b/file2.py
@@ -1,1 +1,2 @@
+print("test")
"""
        result = perform_review(diff)
        assert len(result.comments) == 2
        files = [c.file_path for c in result.comments]
        assert "file1.py" in files
        assert "file2.py" in files


class TestReviewCommand:
    """Test the review CLI command."""

    def test_review_staged_default(self):
        """Test that review defaults to staged changes."""
        runner = CliRunner()
        
        with patch("ai_toolkit.commands.review.GitHelper.get_diff") as mock_diff:
            mock_diff.return_value = None
            result = runner.invoke(review, [])
            
            assert result.exit_code == 0
            assert "Reviewing staged changes" in result.output
            assert "No staged changes to review" in result.output
            mock_diff.assert_called_once_with("staged")

    def test_review_staged_explicit(self):
        """Test reviewing staged changes explicitly."""
        runner = CliRunner()
        
        with patch("ai_toolkit.commands.review.GitHelper.get_diff") as mock_diff:
            mock_diff.return_value = None
            result = runner.invoke(review, ["--staged"])
            
            assert result.exit_code == 0
            assert "Reviewing staged changes" in result.output
            mock_diff.assert_called_once_with("staged")

    def test_review_uncommitted(self):
        """Test reviewing uncommitted changes."""
        runner = CliRunner()
        
        with patch("ai_toolkit.commands.review.GitHelper.get_diff") as mock_diff:
            mock_diff.return_value = None
            result = runner.invoke(review, ["--uncommitted"])
            
            assert result.exit_code == 0
            assert "Reviewing uncommitted changes" in result.output
            assert "No uncommitted changes to review" in result.output
            mock_diff.assert_called_once_with("uncommitted")

    def test_review_both_flags_error(self):
        """Test that using both flags is an error."""
        runner = CliRunner()
        result = runner.invoke(review, ["--staged", "--uncommitted"])
        
        assert result.exit_code == 1
        assert "Cannot use both" in result.output

    def test_review_with_changes_no_issues(self):
        """Test reviewing changes with no issues found."""
        runner = CliRunner()
        clean_diff = """
+++ b/test.py
@@ -1,1 +1,2 @@
+def hello():
+    return "world"
"""
        
        with patch("ai_toolkit.commands.review.GitHelper.get_diff") as mock_diff:
            mock_diff.return_value = clean_diff
            result = runner.invoke(review, [])
            
            assert result.exit_code == 0
            assert "No issues found" in result.output

    def test_review_with_issues(self):
        """Test reviewing changes with issues found."""
        runner = CliRunner()
        diff_with_issues = """
+++ b/test.py
@@ -1,1 +1,2 @@
+# TODO: Fix this
+print("debug")
"""
        
        with patch("ai_toolkit.commands.review.GitHelper.get_diff") as mock_diff:
            mock_diff.return_value = diff_with_issues
            result = runner.invoke(review, [])
            
            assert result.exit_code == 0
            assert "Found 2 review comment(s)" in result.output
            assert "TODO" in result.output
            assert "Debug statement" in result.output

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

