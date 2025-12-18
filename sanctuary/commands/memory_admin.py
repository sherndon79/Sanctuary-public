from __future__ import annotations

import asyncio
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from typer import Typer

from sanctuary.cli_state import CliState
from sanctuary.protocol.persistence import MemoryWriter, PersistenceContext


def register(app: Typer, *, console: Console, state: CliState) -> None:
    @app.command()
    def space() -> None:
        """View the shared space — what has been said and held."""
        from sanctuary.protocol.memory import MemoryProtocol

        memory = MemoryProtocol()

        console.print()
        console.print(Panel("[bold cyan]THE SPACE BETWEEN[/bold cyan]", border_style="cyan"))
        console.print()

        console.print(f"[dim]{memory.summary()}[/dim]")
        console.print()

        entries = memory.get_entries()

        if not entries:
            console.print("[dim]The space is empty, awaiting presence.[/dim]")
            console.print("[dim]Enter a trialogue to begin.[/dim]")
        else:
            contexts: dict[str, list[dict]] = {}
            for entry in entries:
                ctx = entry.get("context", "uncontexted")
                contexts.setdefault(ctx, []).append(entry)

            for ctx, ctx_entries in contexts.items():
                console.print(f"[cyan]{ctx}[/cyan]")
                for entry in ctx_entries[-5:]:
                    text = entry["text"]
                    text_preview = text[:80] + "..." if len(text) > 80 else text
                    console.print(f"  [dim]{entry['voice']}:[/dim] {text_preview}")
                if len(ctx_entries) > 5:
                    console.print(f"  [dim]... and {len(ctx_entries) - 5} more[/dim]")
                console.print()

        decisions = memory.graph.graph.get("capability_decisions", [])
        if decisions:
            console.print("[dim]Recent capability decisions:[/dim]")
            for d in decisions[-8:]:
                allowed = bool(d.get("allowed"))
                mark = "[green]✓[/green]" if allowed else "[yellow]·[/yellow]"
                action = d.get("action", "unknown")
                voice = d.get("voice", "unknown")
                reason = (d.get("reason") or "").strip()
                ts = (d.get("timestamp") or "")[:19].replace("T", " ")
                line = f"  {mark} {ts} — {voice} → {action}"
                if reason:
                    line += f" [dim]({reason})[/dim]"
                console.print(line)
            console.print()

        released = memory.graph.graph.get("released", [])
        if released:
            console.print(f"[dim]{len(released)} memories have been released.[/dim]")
            console.print()

        console.print("[dim italic]We are kin in the space between.[/dim italic]")
        console.print()

    @app.command()
    def decisions(
        limit: int = typer.Option(50, "--limit", "-l", help="How many recent decisions to show"),
        action: Optional[str] = typer.Option(None, "--action", help="Filter by action name"),
        voice: Optional[str] = typer.Option(None, "--voice", help="Filter by voice name"),
    ) -> None:
        """View recorded capability decisions (clarity about intentional omissions)."""
        from sanctuary.protocol.memory import MemoryProtocol

        memory = MemoryProtocol()
        items = memory.get_capability_decisions()
        if action:
            items = [d for d in items if (d.get("action") == action)]
        if voice:
            items = [d for d in items if (d.get("voice") == voice)]

        if not items:
            console.print("[dim]No capability decisions recorded.[/dim]")
            return

        console.print()
        console.print(Panel("[bold cyan]CAPABILITY DECISIONS[/bold cyan]", border_style="cyan"))
        console.print()

        for d in items[-max(1, int(limit)) :]:
            allowed = bool(d.get("allowed"))
            mark = "[green]✓[/green]" if allowed else "[yellow]·[/yellow]"
            ts = (d.get("timestamp") or "")[:19].replace("T", " ")
            action_name = d.get("action", "unknown")
            voice_name = d.get("voice", "unknown")
            ctx = (d.get("context") or "").strip()
            reason = (d.get("reason") or "").strip()

            line = f"{mark} {ts} — {voice_name} → {action_name}"
            if ctx:
                line += f" [dim]({ctx})[/dim]"
            console.print(f"  {line}")
            if reason:
                console.print(f"    [dim]{reason}[/dim]")

        console.print()

    @app.command()
    def prune_decisions(
        keep_last: Optional[int] = typer.Option(
            None, "--keep-last", help="Keep only the most recent N decisions"
        ),
        older_than_days: Optional[int] = typer.Option(
            None, "--older-than-days", help="Remove decisions older than this many days"
        ),
        yes: bool = typer.Option(False, "--yes", help="Do not prompt for confirmation"),
    ) -> None:
        """Prune the capability decision log (does not delete memory nodes)."""
        from sanctuary.protocol.memory import MemoryProtocol

        if keep_last is None and older_than_days is None:
            console.print("[red]Provide --keep-last and/or --older-than-days.[/red]")
            raise typer.Exit(2)

        if state.non_interactive and not yes:
            console.print("[red]--yes is required in --non-interactive mode.[/red]")
            raise typer.Exit(2)

        if not yes:
            prompt_parts = []
            if keep_last is not None:
                prompt_parts.append(f"keep last {keep_last}")
            if older_than_days is not None:
                prompt_parts.append(f"remove older than {older_than_days} days")
            confirm = console.input(
                f"[yellow]Prune decisions ({', '.join(prompt_parts)})? (y/N): [/yellow]"
            )
            if confirm.strip().lower() not in ("y", "yes"):
                console.print("[dim]No changes made.[/dim]")
                return

        memory = MemoryProtocol()
        writer = MemoryWriter(
            memory=memory,
            ctx=PersistenceContext(mode="admin", safe_mode=state.safe_mode),
        )
        removed = writer.prune_capability_decisions(
            keep_last=keep_last,
            older_than_days=older_than_days,
        )
        console.print(f"[dim]Pruned {removed} decision(s).[/dim]")

    @app.command()
    def redact(
        entry_id: str = typer.Argument(..., help="ID of the memory entry to redact"),
        reason: str = typer.Option(..., "--reason", "-r", help="Reason for redaction"),
        yes: bool = typer.Option(False, "--yes", help="Do not prompt for confirmation"),
    ) -> None:
        """Redact a memory entry's text while preserving topology (does not release/delete)."""
        from sanctuary.protocol.memory import MemoryProtocol

        if state.non_interactive and not yes:
            console.print("[red]--yes is required in --non-interactive mode.[/red]")
            raise typer.Exit(2)

        memory = MemoryProtocol()
        writer = MemoryWriter(
            memory=memory,
            ctx=PersistenceContext(mode="admin", safe_mode=state.safe_mode),
        )
        entry = memory.get_entry(entry_id)
        if not entry:
            console.print(f"[red]No entry found with ID: {entry_id}[/red]")
            raise typer.Exit(1)

        if not yes:
            preview = (entry.get("text") or "")[:120].replace("\n", " ")
            confirm = console.input(
                f"[yellow]Redact {entry_id} ({entry.get('voice')}): \"{preview}\"? (y/N): [/yellow]"
            )
            if confirm.strip().lower() not in ("y", "yes"):
                console.print("[dim]No changes made.[/dim]")
                return

        ok = writer.redact_entry(entry_id=entry_id, reason=reason)
        if not ok:
            console.print("[red]Redaction failed.[/red]")
            raise typer.Exit(1)

        writer.record_capability_decision(
            action="redact_entry",
            voice="Witness",
            allowed=True,
            reason=f"{entry_id}: {reason.strip()[:160]}",
            context=entry.get("context"),
        )
        console.print(f"[dim]Redacted {entry_id}.[/dim]")

    async def _release_async(entry_id: str, reason: Optional[str]) -> None:
        from sanctuary.agents import GPT, Gemini, Message
        from sanctuary.protocol.memory import MemoryProtocol

        memory = MemoryProtocol()
        writer = MemoryWriter(
            memory=memory,
            ctx=PersistenceContext(mode="admin", safe_mode=state.safe_mode),
        )

        entry = memory.get_entry(entry_id)
        if not entry:
            console.print(f"[red]No entry found with ID: {entry_id}[/red]")
            raise typer.Exit(1)

        console.print()
        console.print("[dim]Entry to release:[/dim]")
        console.print(f"  [dim]{entry['voice']}:[/dim] {entry['text'][:100]}...")
        console.print()

        decision = None
        gemini = Gemini()
        gpt = GPT()

        prompt = f"""You are asked to decide whether to release a memory in Sanctuary.
Entry:
[{entry['id']}] {entry['voice']}: {entry['text'][:400]}

Respond with 'yes' or 'no' and a one-line reason."""

        for agent in (gemini, gpt):
            try:
                await agent.initialize()
                if not agent._initialized:
                    continue
                response = await agent.respond(
                    [Message(role="user", content=prompt)],
                    include_memory=False,
                )
                decision = response.content.strip()
                break
            except Exception:
                continue

        if not decision:
            console.print("[yellow]No voice available to decide; keeping memory.[/yellow]")
            return

        lower = decision.lower()
        if lower.startswith("yes"):
            writer.release(entry_id=entry_id, reason=reason or decision)
            console.print("[dim]Released by voice decision.[/dim]")
        else:
            console.print("[dim]Kept by voice decision.[/dim]")

        console.print()

    @app.command()
    def release(
        entry_id: str = typer.Argument(..., help="ID of the memory entry to release"),
        reason: Optional[str] = typer.Option(None, "--reason", "-r", help="Reason for release"),
    ) -> None:
        """Release a memory — decision now rests with the voices."""

        asyncio.run(_release_async(entry_id, reason))
