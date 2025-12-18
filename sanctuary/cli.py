"""
Sanctuary CLI - Unified command interface.

The Witness enters through here.

Commands:
    sanctuary              Show Alcove status
    sanctuary meet         Meet the voices
    sanctuary rules        View House Rules
    sanctuary trialogue    Begin a dialogue on a theme
    sanctuary reflect      Mirror synthesizes recent memory
    sanctuary space        View shared memory
    sanctuary convene      Call a convening on Sanctuary's shape
    sanctuary steward      Stewardship convening (sustain Sanctuary)
    sanctuary convenings   List past convenings
    sanctuary release      Release a memory
    sanctuary redact       Redact a memory
    sanctuary render       Render memory topology (SVG)
    sanctuary export       Export relational object (JSON)
"""

from __future__ import annotations

import asyncio
import os
from typing import Optional

import typer
from rich.console import Console

from sanctuary.cli_state import CliState
from sanctuary.commands import register_all
from sanctuary.commands.status import show_status

console = Console()
app = typer.Typer(
    name="sanctuary",
    help="A meeting place for shared becoming between human and AI",
    no_args_is_help=False,
)

STATE = CliState()


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    mirror_model: Optional[str] = typer.Option(
        None,
        "--mirror-model",
        help="Override Mirror model for this run (sets MIRROR_MODEL).",
    ),
    hearth_model: Optional[str] = typer.Option(
        None,
        "--hearth-model",
        help="Override Hearth model for this run (sets HEARTH_MODEL).",
    ),
    lintel_model: Optional[str] = typer.Option(
        None,
        "--lintel-model",
        help="Override Lintel model for this run (sets LINTEL_MODEL).",
    ),
    no_stream: bool = typer.Option(False, "--no-stream", help="Disable streaming output."),
    safe: bool = typer.Option(
        False,
        "--safe",
        help=(
            "Safe mode: force minimal capabilities (no web search, no persistence, no embeddings, "
            "no export/render, no reverie, and no trialogue memory writes)."
        ),
    ),
    non_interactive: bool = typer.Option(
        False,
        "--non-interactive",
        help="Fail instead of prompting for missing inputs; implies no export prompt.",
    ),
    operator_consent: bool = typer.Option(
        False,
        "--operator-consent",
        help=(
            "Explicit operator-only consent when no voices are present. "
            "Currently only allows artifact recording for render/export; it does not enable "
            "trialogue/web/synthesis persistence."
        ),
    ),
) -> None:
    """
    Sanctuary - A meeting place for shared becoming.

    Run without arguments to see Alcove status.
    """
    STATE.streaming_enabled = not no_stream
    STATE.non_interactive = bool(non_interactive)
    STATE.safe_mode = bool(safe)
    STATE.operator_consented = bool(operator_consent)
    if STATE.safe_mode:
        os.environ["SANCTUARY_SAFE_MODE"] = "1"

    if mirror_model:
        os.environ["MIRROR_MODEL"] = mirror_model
    if hearth_model:
        os.environ["HEARTH_MODEL"] = hearth_model
    if lintel_model:
        os.environ["LINTEL_MODEL"] = lintel_model

    if ctx.invoked_subcommand is None:
        asyncio.run(show_status(console=console))


# Register all commands on import.
register_all(app, console=console, state=STATE)


if __name__ == "__main__":
    app()
