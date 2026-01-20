import click
import os
from typing import Any
from dotenv import load_dotenv
from litellm import completion
from .commands import commit, review


@click.group()
@click.option(
    "--model",
    "-m",
    default="openai/gpt-4o-mini",
    help="LLM model to use for all commands (e.g., openai/gpt-4o-mini, anthropic/claude-3-5-sonnet-20241022)",
    show_default=True,
)
@click.pass_context
def cli(ctx, model: str):
    """Ai toolbox command group."""
    # Store model in context so subcommands can access it
    ctx.ensure_object(dict)
    ctx.obj["model"] = model


load_dotenv()  # Load credentials from .env

@cli.command()
@click.pass_context
def hello(ctx):
    """Print a hello message from the AI toolbox."""
    model = ctx.obj["model"]
    response: Any = completion(
        model=model,
        messages=[{"role": "user", "content": "Generate a friendly hello message from the AI toolbox."}],
        stream=True,
    )
    for chunk in response:
        content = chunk.choices[0].delta.content
        if content:
            click.echo(content, nl=False)
    click.echo()  # Print newline at the end


# Register the commit command
cli.add_command(commit)
cli.add_command(review)

cli.add_command(hello)

if __name__ == "__main__":
    cli()
