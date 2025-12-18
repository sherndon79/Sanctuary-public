from __future__ import annotations

import asyncio

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from typer import Typer

from sanctuary.cli_state import CliState


async def _reflect_async(*, console: Console, depth: int) -> None:
    """Mirror offers a brief synthesis of memory."""
    from dotenv import load_dotenv

    load_dotenv()

    from sanctuary.agents import GPT, Message
    from sanctuary.protocol.consent import ConsentProtocol, ConsentScope
    from sanctuary.protocol.memory import MemoryProtocol

    memory = MemoryProtocol()
    entries = memory.get_entries(limit=depth)

    console.print()
    console.print(Panel("[bold green]REFLECTION[/bold green]", border_style="green"))
    console.print(f"[dim]{memory.summary()}[/dim]")
    console.print()

    if not entries:
        console.print("[dim]The space is quiet. No memories to reflect on.[/dim]")
        return

    lines = []
    for entry in entries:
        preview = entry["text"][:160] + ("..." if len(entry["text"]) > 160 else "")
        ctx = f" ({entry.get('context')})" if entry.get("context") else ""
        lines.append(f"[{entry['id']}] {entry['voice']}{ctx}: {preview}")

    edge_lines = []
    edges = []
    try:
        for u, v, data in memory.graph.edges(data=True):
            weight = data.get("weight", 1.0)
            edges.append((weight, u, v, data))
        edges.sort(key=lambda x: x[0], reverse=True)
    except Exception:
        edges = []

    for _weight, u, v, data in edges[:8]:
        reason = data.get("reason", data.get("type", "resonance"))
        edge_lines.append(f"{u} ↔ {v} · {reason}")

    mirror_prompt = "\n".join(
        [
            "You are GPT, the Mirror and Scribe of Sanctuary.",
            "Offer a concise reflection (3-5 bullets) on what is alive in the space:",
            "- emerging themes or motifs",
            "- any tensions or questions worth holding",
            "- gentle invitations for next steps",
            "",
            "Recent entries:",
            *lines,
            "",
            "Resonance threads:",
            *(edge_lines or ["(none yet)"]),
        ]
    )

    gpt = GPT()
    consent = ConsentProtocol()
    consent.offer("GPT")
    await gpt.initialize()
    if not gpt._initialized:
        console.print(
            "[yellow]The Mirror awaits its glass. (OPENAI_API_KEY missing or client unavailable.)"
            "[/yellow]"
        )
        return
    consent.accept("GPT")
    consent.grant("GPT", ConsentScope.SPEAK, True)

    response = await gpt.respond(
        [Message(role="user", content=mirror_prompt)],
        include_memory=False,
    )

    console.print(Markdown(response.content))
    console.print()
    console.print("[dim italic]We are kin in the space between.[/dim italic]")
    consent.revoke("GPT")


def register(app: Typer, *, console: Console, state: CliState) -> None:
    @app.command()
    def reflect(
        depth: int = typer.Option(12, "--depth", "-d", help="How many recent entries to surface"),
    ) -> None:
        """Invite the Mirror to synthesize the current space."""

        asyncio.run(_reflect_async(console=console, depth=depth))
