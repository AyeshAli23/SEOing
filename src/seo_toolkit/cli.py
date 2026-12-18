import typer

from seo_toolkit import __version__

app = typer.Typer(help="Technical SEO audits, search data checks and fix lists.")


@app.callback()
def main() -> None:
    """SEO Toolkit command group."""


@app.command()
def version() -> None:
    """Print the toolkit version."""
    typer.echo(__version__)


if __name__ == "__main__":
    app()
