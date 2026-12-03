"""Backstop CLI. Phase 0 skeleton: only --help. Subcommands arrive with later
phases (investigate in Phase 4, run-evals in Phase 6)."""

import typer

app = typer.Typer(
    name="backstop",
    help="An AI on-call agent for the OpenTelemetry Demo shop.",
    no_args_is_help=True,
)


@app.callback()
def _main() -> None:
    """An AI on-call agent for the OpenTelemetry Demo shop."""


@app.command()
def version() -> None:
    """Print the installed backstop version."""
    from backstop import __version__

    print(f"backstop {__version__}")


if __name__ == "__main__":
    app()
