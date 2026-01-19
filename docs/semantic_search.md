# semantic_search — Developer Guide

This document explains how to use and interpret semantic search when working on the ai_toolkit codebase.

Note: `semantic_search` in this context refers to the developer tooling used to search and find relevant code and documentation in the project. In the assistant environment this is provided as a tool that performs semantic (meaning-based) search across files in the workspace.

## Purpose

- Quickly locate functions, classes, comments, and tests related to a concept (e.g. "commit message generation", "hello command", "litellm usage").
- Find all usages or references to a symbol across the repository.
- Speed up code review, refactoring, and feature implementation by returning semantically relevant snippets rather than raw filename matches.

## Typical Queries

Use natural-language queries that describe what you want to find. Examples:

- "Where is the commit message prompt defined?"
- "Show me all code that calls litellm.completion"
- "Find the CLI entry point and how it registers commands"
- "Show tests that mock subprocess.run or GitPython for commit functionality"

The tool will return file paths and snippets that match the intent of the query.

## How to Use (Developer Workflow)

1. Formulate a short natural-language query describing the intent.
   - Prefer describing the behaviour or the symbol rather than exact filenames.
2. Run the semantic search tool (via the developer assistant or your search integration).
3. Inspect the returned snippets and file paths.
4. Open the files returned by the search in your editor and verify the full context.

Tips:
- If you get many unrelated results, add context such as "litellm" or "commit" to narrow the search.
- To locate tests, include "test" or a test file pattern in the query.

## Example: Find commit message logic

Query: "commit message generation prompt"

Likely results:
- `src/ai_toolkit/commands/commit.py` — contains `COMMIT_MESSAGE_PROMPT` and the commit workflow
- `tests/test_commit.py` — unit tests for commit command and behavior

## Mapping to Project Areas

- LLM integration: searches return occurrences of `litellm.completion` and related usage in `main.py` and `commit.py`.
- CLI: searches for `@click.group`, `@click.command` show `src/ai_toolkit/main.py` and the `commit` command registration.
- Tests: searches for `test_commit` or `mocker.patch` show test files in `tests/`.

## When to Prefer Semantic Search

- Refactoring across modules where names have changed or are not exact matches
- Finding conceptual relationships (e.g., where is "streaming output" implemented?)
- Working in unfamiliar codebase areas where file names don't provide enough hints

## Limitations

- Semantic search returns ranked matches and snippets; always open the full file to confirm behavior.
- It does not replace running the test suite or reading code in full—use it to accelerate discovery.

## Integrating Semantic Search Results Into Work

- Use search results to assemble a small list of files to inspect and tests to run.
- Pair semantic search with grep-search for exact string matches when needed.
- When making changes, update tests discovered by the search and run them locally:

```bash
# Example: run commit tests
uv sync --extra dev
uv run pytest tests/test_commit.py -q
```

---

This guide should help team members use semantic search effectively while working on ai_toolkit.
