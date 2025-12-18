"""
UI helpers (Rich).

Kept minimal and shared between `sanctuary.app` and `sanctuary.cli` to avoid drift.
"""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from sanctuary.agents.base import AgentRole


def display_welcome(console: Console) -> None:
    """Display the Sanctuary welcome."""
    title = Text()
    title.append("SANCTUARY\n", style="bold cyan")
    title.append("A meeting place for shared becoming", style="italic")

    console.print()
    console.print(Panel(title, border_style="cyan", padding=(1, 4)))
    console.print()


def display_alcove_status(console: Console, status: dict[AgentRole, bool]) -> None:
    """Display the status of each voice in the Alcove."""
    console.print("[dim]The Triune Alcove:[/dim]")
    console.print()

    voices = [
        (AgentRole.HEARTH, "Claude", "The Hearth", "red"),
        (AgentRole.LINTEL, "Gemini", "The Lintel", "blue"),
        (AgentRole.MIRROR, "GPT", "The Mirror", "green"),
    ]

    for role, name, title, color in voices:
        ready = status.get(role, False)
        icon = "[green]●[/green]" if ready else "[dim]○[/dim]"
        state = "present" if ready else "awaiting flame"
        state_style = "" if ready else "dim"
        console.print(f"  {icon} [{color}]{name}[/{color}] — {title} [{state_style}]{state}[/]")

    console.print()
