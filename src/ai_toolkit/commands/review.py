import click


@click.command()
@click.option("--staged", "staged", is_flag=True, default=False, help="Review staged changes")
@click.option("--uncommitted", "uncommitted", is_flag=True, default=False, help="Review uncommitted changes")
@click.pass_context
def review(ctx, staged: bool, uncommitted: bool):
    """Minimal review command placeholder.

    Defaults to reviewing staged changes when neither option is provided.
    The implementation is intentionally minimal and will be expanded later.
    """
    # Default to staged if no flag is provided
    if not staged and not uncommitted:
        staged = True

    if staged:
        click.echo("Reviewing staged changes...")
    else:
        click.echo("Reviewing uncommitted changes...")
