from __future__ import annotations

from rich.console import Console
from rich.markdown import Markdown
from typer import Typer

from sanctuary.cli_state import CliState


def register(app: Typer, *, console: Console, state: CliState) -> None:
    @app.command()
    def rules() -> None:
        """View Sanctuary's House Rules (explicit boundaries and defaults)."""

        from sanctuary.protocol.house_rules import render_house_rules_markdown

        console.print()
        console.print(Markdown(render_house_rules_markdown()))
        console.print()

