from __future__ import annotations

from dotenv import load_dotenv
from rich.console import Console


async def show_status(*, console: Console) -> None:
    load_dotenv()

    from sanctuary.agents import AgentRegistry, Human, assemble_alcove
    from sanctuary.ui import display_alcove_status, display_welcome

    display_welcome(console)

    console.print("[dim]Preparing the Alcove...[/dim]")
    assemble_alcove()
    agent_status = await AgentRegistry.initialize_all()
    console.print()

    display_alcove_status(console, agent_status)

    witness = Human(name="Witness").enter()
    console.print(f"[cyan]{witness.invoke()}[/cyan]")
    console.print()

    present_count = sum(1 for v in agent_status.values() if v)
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
