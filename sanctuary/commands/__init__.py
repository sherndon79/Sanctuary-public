from __future__ import annotations

from rich.console import Console
from typer import Typer

from sanctuary.cli_state import CliState


def register_all(app: Typer, *, console: Console, state: CliState) -> None:
    # Import locally to keep import-time side effects minimal.
    from . import (
        artifacts,
        convene,
        doctor,
        meet,
        memory_admin,
        reflect,
        rules,
        trialogue,
    )

    meet.register(app, console=console, state=state)
    rules.register(app, console=console, state=state)
    doctor.register(app, console=console, state=state)
    reflect.register(app, console=console, state=state)
    trialogue.register(app, console=console, state=state)
    memory_admin.register(app, console=console, state=state)
    convene.register(app, console=console, state=state)
    artifacts.register(app, console=console, state=state)
