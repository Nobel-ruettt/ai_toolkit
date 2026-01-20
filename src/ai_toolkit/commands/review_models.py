"""Data models for code review functionality."""

from dataclasses import dataclass, field


@dataclass
class ReviewComment:
    """Represents a single review comment for a specific file and line."""

    file_path: str
    line_number: int
    comment: str

    def __str__(self) -> str:
        """Format the comment for display."""
        return f"{self.file_path}:{self.line_number} - {self.comment}"


@dataclass
class ReviewResult:
    """Aggregates all review comments for a code review."""

    comments: list[ReviewComment] = field(default_factory=list)

    def add_comment(self, file_path: str, line_number: int, comment: str) -> None:
        """Add a new comment to the review result."""
        self.comments.append(ReviewComment(file_path, line_number, comment))

    def has_comments(self) -> bool:
        """Check if there are any review comments."""
        return len(self.comments) > 0

    def __str__(self) -> str:
        """Format all comments for display."""
        if not self.comments:
            return "No review comments"
        
        lines = [f"Found {len(self.comments)} review comment(s):", ""]
        for comment in self.comments:
            lines.append(str(comment))
        return "\n".join(lines)
