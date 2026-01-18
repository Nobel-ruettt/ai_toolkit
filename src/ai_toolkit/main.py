import click
import os
from typing import Any
from dotenv import load_dotenv
from litellm import completion
from .commands import commit


@click.group()
def cli():
    """Ai toolbox command group."""
    pass


load_dotenv()  # Load credentials from .env

@cli.command()
def hello():
    """Print a hello message from the AI toolbox."""
    response: Any = completion(
        model="openai/gpt-4o-mini",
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

cli.add_command(hello)

if __name__ == "__main__":
    cli()
