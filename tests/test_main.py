from click.testing import CliRunner
from types import SimpleNamespace

from ai_toolkit import main


def test_hello_command_prints_message(mocker):
    # The main code expects an iterable of chunks where each chunk has
    # choices[0].delta.content. Provide a generator that yields one such
    # chunk with a stable message.
    STABLE_MSG = "Hello from the Ai toolbox! (stable)"

    def fake_stream():
        yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=STABLE_MSG))])

    mock_completion = mocker.patch("ai_toolkit.main.completion", return_value=fake_stream())

    runner = CliRunner()
    result = runner.invoke(main.cli, ["hello"]) 
    assert result.exit_code == 0
    assert STABLE_MSG in result.output
    # Verify default model was used
    call_kwargs = mock_completion.call_args.kwargs
    assert call_kwargs["model"] == "openai/gpt-4o-mini"


def test_hello_command_with_custom_model(mocker):
    """Test hello command with custom model parameter."""
    STABLE_MSG = "Custom model greeting"

    def fake_stream():
        yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=STABLE_MSG))])

    mock_completion = mocker.patch("ai_toolkit.main.completion", return_value=fake_stream())

    runner = CliRunner()
    result = runner.invoke(main.cli, ["hello", "--model", "anthropic/claude-3-5-sonnet-20241022"]) 
    assert result.exit_code == 0
    assert STABLE_MSG in result.output
    # Verify custom model was used
    call_kwargs = mock_completion.call_args.kwargs
    assert call_kwargs["model"] == "anthropic/claude-3-5-sonnet-20241022"


def test_cli_group_has_hello_command():
    assert "hello" in main.cli.commands


def test_entry_point_callable():
    # Ensure the cli object is callable as the entry point expects
    assert callable(main.cli)
