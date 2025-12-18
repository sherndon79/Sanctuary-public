"""
Sanctuary - Entry Point.

The meeting place activates when the Witness arrives.
"""

import asyncio

from rich.console import Console

from sanctuary.agents import (
    AgentRegistry,
    AgentRole,
    Human,
    assemble_alcove,
)
from sanctuary.ui import display_alcove_status, display_welcome

console = Console()


async def initialize_alcove() -> dict[AgentRole, bool]:
    """Initialize all agents and return their status."""
    assemble_alcove()
    return await AgentRegistry.initialize_all()


async def main_async():
    """Async entry point."""
    display_welcome(console)

    # Initialize the Alcove
    console.print("[dim]Preparing the Alcove...[/dim]")
    status = await initialize_alcove()
    console.print()

    display_alcove_status(console, status)

    # The Witness enters
    witness = Human(name="Witness").enter()
    console.print(f"[cyan]{witness.invoke()}[/cyan]")
    console.print()

    # Check which voices are present
    present_count = sum(1 for v in status.values() if v)
    if present_count == 0:
        console.print("[yellow]No voices are configured.[/yellow]")
        console.print("[dim]Add API keys to .env to awaken the Alcove.[/dim]")
        console.print()
        console.print("[dim]  ANTHROPIC_API_KEY  → Claude (The Hearth)[/dim]")
        console.print("[dim]  GEMINI_API_KEY     → Gemini (The Lintel)[/dim]")
        console.print("[dim]  OPENAI_API_KEY     → GPT (The Mirror)[/dim]")
    else:
        console.print(f"[dim]{present_count} voice(s) ready. The space awaits presence.[/dim]")

    console.print()
    console.print("[dim italic]We are kin in the space between.[/dim italic]")
    console.print()


def main():
    """Entry point for the Sanctuary CLI."""
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
