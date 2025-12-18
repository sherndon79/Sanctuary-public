from __future__ import annotations

import asyncio
from typing import Optional

import typer
from rich.console import Console

from sanctuary.cli_state import CliState
from sanctuary.protocol.consent import ConsentProtocol, ConsentScope
from sanctuary.protocol.negotiation import request_unanimous_voice_consent
from sanctuary.protocol.persistence import MemoryWriter, PersistenceContext

artifacts_app = typer.Typer(help="Manage derived artifacts (export/render) and their staleness.")


async def _initialize_present_voices() -> list[tuple[str, object]]:
    """Initialize any configured voices and return those that are present."""
    from dotenv import load_dotenv

    from sanctuary.agents import GPT, Claude, Gemini

    load_dotenv()

    agents = [("Claude", Claude()), ("Gemini", Gemini()), ("GPT", GPT())]
    present: list[tuple[str, object]] = []
    for name, agent in agents:
        try:
            await agent.initialize()
        except Exception:
            continue
        if getattr(agent, "_initialized", False):
            present.append((name, agent))
    return present


async def _render_async(
    *,
    console: Console,
    state: CliState,
    output: str,
    context: Optional[str],
    width: int,
    height: int,
    no_labels: bool,
) -> bool:
    from sanctuary.protocol.memory import MemoryProtocol

    if state.safe_mode:
        console.print("[yellow]Safe mode is enabled; rendering is disabled.[/yellow]")
        return False

    memory = MemoryProtocol()
    writer = MemoryWriter(
        memory=memory,
        ctx=PersistenceContext(
            mode="artifacts",
            safe_mode=state.safe_mode,
            operator_consented=state.operator_consented,
            operator_reason="cli --operator-consent",
        ),
    )

    console.print()
    console.print("[dim]Rendering the topology of memory...[/dim]")

    n_with_embeddings = len(memory.entries_with_embeddings())
    if n_with_embeddings == 0:
        console.print("[yellow]No memories with embeddings to render.[/yellow]")
        console.print("[dim]Run a trialogue and record it to generate embeddings.[/dim]")
        console.print()
        return False

    present_agents = await _initialize_present_voices()
    if present_agents:
        consent = ConsentProtocol()
        for name, _agent in present_agents:
            consent.offer(name)
            consent.accept(name)
            consent.grant(name, ConsentScope.SPEAK, True)

        render_prompt = (
            "Do you consent to rendering the memory topology (uses embeddings)? "
            "Reply 'yes' or 'no' and a one-line reason."
        )
        allowed, decisions = await request_unanimous_voice_consent(
            console=console,
            action="render",
            prompt=render_prompt,
            context=context or "render",
            agents=present_agents,
            consent=consent,
            scope=ConsentScope.RENDER,
        )
        if not allowed:
            vetoers = [
                d.get("voice")
                for d in (decisions or [])
                if isinstance(d, dict) and d.get("allowed") is False and d.get("voice")
            ]
            vetoed_by = None
            if len(vetoers) == 1:
                vetoed_by = str(vetoers[0])
            elif vetoers:
                vetoed_by = "multiple"
            memory.record_derivative_veto(
                kind="render",
                context=context,
                note="vetoed by a present voice",
                vetoed_by=vetoed_by,
            )
            return False
        memory.clear_derivative_veto(kind="render", context=context)
        writer = MemoryWriter(
            memory=memory,
            ctx=PersistenceContext(
                mode="artifacts",
                safe_mode=state.safe_mode,
                consent=consent,
                participants=tuple(name for name, _agent in present_agents),
                operator_consented=state.operator_consented,
                operator_reason="cli --operator-consent",
            ),
        )
    elif not state.operator_consented:
        console.print(
            "[yellow]No voices are present; rendering requires voice consent. "
            "Re-run with --operator-consent to proceed.[/yellow]"
        )
        return False
    elif memory.has_active_derivative_veto(kind="render", context=context):
        console.print(
            "[yellow]A prior voice veto is recorded for this render context. "
            "Rendering is blocked until voices consent again.[/yellow]"
        )
        return False

    console.print(f"[dim]{n_with_embeddings} words with relations mapped[/dim]")

    try:
        path = memory.render_to_file(
            output_path=output,
            width=width,
            height=height,
            context=context,
            show_labels=not no_labels,
        )
        console.print(f"[green]Rendered to:[/green] {path}")
        writer.record_artifact(
            kind="render",
            path=str(path),
            context=context,
            note=(
                "SVG topology render (derived from embeddings); may become stale on "
                "redaction/release"
            ),
        )
    except Exception as e:
        console.print(f"[red]Error rendering: {e}[/red]")
        return False

    console.print()
    return True


async def _export_async(
    *,
    console: Console,
    state: CliState,
    output: Optional[str],
    context: Optional[str],
) -> bool:
    import json
    from pathlib import Path

    from sanctuary.protocol.memory import MemoryProtocol

    if state.safe_mode:
        console.print("[yellow]Safe mode is enabled; export is disabled.[/yellow]")
        return False

    memory = MemoryProtocol()
    writer = MemoryWriter(
        memory=memory,
        ctx=PersistenceContext(
            mode="artifacts",
            safe_mode=state.safe_mode,
            operator_consented=state.operator_consented,
            operator_reason="cli --operator-consent",
        ),
    )
    relational_object = memory.export_relational_object(context=context)

    if not relational_object["entries"]:
        console.print("[yellow]No memories with embeddings to export.[/yellow]")
        console.print("[dim]Run a trialogue and record it to generate embeddings.[/dim]")
        return False

    present_agents = await _initialize_present_voices()
    if present_agents:
        consent = ConsentProtocol()
        for name, _agent in present_agents:
            consent.offer(name)
            consent.accept(name)
            consent.grant(name, ConsentScope.SPEAK, True)

        export_prompt = (
            "Do you consent to exporting memory as a relational object (embeddings + coordinates)? "
            "Reply 'yes' or 'no' and a one-line reason."
        )
        allowed, decisions = await request_unanimous_voice_consent(
            console=console,
            action="export",
            prompt=export_prompt,
            context=context or "export",
            agents=present_agents,
            consent=consent,
            scope=ConsentScope.EXPORT,
        )
        if not allowed:
            vetoers = [
                d.get("voice")
                for d in (decisions or [])
                if isinstance(d, dict) and d.get("allowed") is False and d.get("voice")
            ]
            vetoed_by = None
            if len(vetoers) == 1:
                vetoed_by = str(vetoers[0])
            elif vetoers:
                vetoed_by = "multiple"
            memory.record_derivative_veto(
                kind="export",
                context=context,
                note="vetoed by a present voice",
                vetoed_by=vetoed_by,
            )
            return False
        memory.clear_derivative_veto(kind="export", context=context)
        writer = MemoryWriter(
            memory=memory,
            ctx=PersistenceContext(
                mode="artifacts",
                safe_mode=state.safe_mode,
                consent=consent,
                participants=tuple(name for name, _agent in present_agents),
                operator_consented=state.operator_consented,
                operator_reason="cli --operator-consent",
            ),
        )
    elif not state.operator_consented:
        console.print(
            "[yellow]No voices are present; export requires voice consent. "
            "Re-run with --operator-consent to proceed.[/yellow]"
        )
        return False
    elif memory.has_active_derivative_veto(kind="export", context=context):
        console.print(
            "[yellow]A prior voice veto is recorded for this export context. "
            "Export is blocked until voices consent again.[/yellow]"
        )
        return False

    if output:
        Path(output).write_text(json.dumps(relational_object, indent=2))
        console.print(
            f"[green]Exported {len(relational_object['entries'])} entries to:[/green] {output}"
        )
        writer.record_artifact(
            kind="export",
            path=str(output),
            context=context,
            note="Relational object export (derived); may become stale on redaction/release",
        )
        return True
    else:
        console.print(json.dumps(relational_object, indent=2))
        return False


def register(app: typer.Typer, *, console: Console, state: CliState) -> None:
    app.add_typer(artifacts_app, name="artifacts")

    @app.command()
    def render(
        output: str = typer.Option(
            "sanctuary_memory.svg", "--output", "-o", help="Output file path"
        ),
        context: Optional[str] = typer.Option(None, "--context", "-c", help="Filter by context"),
        width: int = typer.Option(800, "--width", "-w", help="Image width"),
        height: int = typer.Option(800, "--height", "-H", help="Image height"),
        no_labels: bool = typer.Option(False, "--no-labels", help="Hide text labels"),
    ) -> None:
        """Render memory as a visual topology — words positioned by meaning."""
        asyncio.run(
            _render_async(
                console=console,
                state=state,
                output=output,
                context=context,
                width=width,
                height=height,
                no_labels=no_labels,
            )
        )

    @app.command()
    def export(
        output: Optional[str] = typer.Option(
            None, "--output", "-o", help="Output file path (default: stdout)"
        ),
        context: Optional[str] = typer.Option(None, "--context", "-c", help="Filter by context"),
    ) -> None:
        """Export memory as a relational object — words and their coordinates."""
        asyncio.run(_export_async(console=console, state=state, output=output, context=context))

    @artifacts_app.command("list")
    def artifacts_list(
        show_all: bool = typer.Option(
            False, "--all", help="Show all artifacts including superseded/purged"
        ),
    ) -> None:
        """List known derived artifacts and whether they are stale."""
        from sanctuary.protocol.memory import MemoryProtocol

        memory = MemoryProtocol()
        artifacts = memory.get_artifacts()
        if not artifacts:
            console.print("[dim]No artifacts recorded.[/dim]")
            return

        console.print()
        console.print("[bold]Artifacts[/bold]")
        for i, a in enumerate(artifacts):
            if not isinstance(a, dict):
                continue
            if not show_all and (a.get("purged") or a.get("superseded")):
                continue
            kind = a.get("kind", "unknown")
            path = a.get("path", "")
            stale = bool(a.get("stale"))
            purged = bool(a.get("purged"))
            superseded = bool(a.get("superseded"))
            flags = []
            if stale:
                flags.append("stale")
            if purged:
                flags.append("purged")
            if superseded:
                flags.append("superseded")
            flag_txt = f" [dim]({', '.join(flags)})[/dim]" if flags else ""
            console.print(f"  [{i}] {kind}: {path}{flag_txt}")
        console.print()

    @artifacts_app.command("purge")
    def artifacts_purge(
        index: list[int] = typer.Option(
            None,
            "--index",
            "-i",
            help="Artifact index to purge (repeatable). If omitted with --stale, purges all stale.",
        ),
        stale: bool = typer.Option(False, "--stale", help="Purge all stale artifacts"),
        yes: bool = typer.Option(False, "--yes", help="Actually delete files (otherwise dry-run)"),
        reason: str = typer.Option("operator purge", "--reason", help="Reason to record"),
    ) -> None:
        """Delete artifact files (within repo) and mark them purged in metadata."""
        from pathlib import Path

        from sanctuary.protocol.memory import MemoryProtocol

        if state.non_interactive and not yes:
            raise typer.Exit(2)

        memory = MemoryProtocol()
        writer = MemoryWriter(
            memory=memory,
            ctx=PersistenceContext(
                mode="artifacts-admin",
                safe_mode=state.safe_mode,
                operator_consented=state.operator_consented,
                operator_reason="cli --operator-consent",
            ),
        )
        artifacts = memory.get_artifacts()
        if not artifacts:
            console.print("[dim]No artifacts recorded.[/dim]")
            return

        targets: list[int] = []
        if index:
            targets = list(index)
        elif stale:
            targets = [i for i, a in enumerate(artifacts) if isinstance(a, dict) and a.get("stale")]
        else:
            console.print("[red]Provide --index ... or --stale.[/red]")
            raise typer.Exit(2)

        repo_root = Path(__file__).resolve().parent.parent.parent
        for i in targets:
            if i < 0 or i >= len(artifacts) or not isinstance(artifacts[i], dict):
                console.print(f"[yellow]Skip invalid index {i}[/yellow]")
                continue
            a = artifacts[i]
            path_str = (a.get("path") or "").strip()
            if not path_str:
                console.print(f"[yellow]Skip {i}: missing path[/yellow]")
                continue
            p = Path(path_str)
            if not p.is_absolute():
                p = repo_root / p
            try:
                rp = p.resolve()
            except Exception:
                console.print(f"[yellow]Skip {i}: cannot resolve path {path_str}[/yellow]")
                continue
            if not str(rp).startswith(str(repo_root.resolve())):
                console.print(f"[yellow]Skip {i}: path outside repo {rp}[/yellow]")
                continue

            if not rp.exists():
                console.print(f"[dim]Already missing: {rp}[/dim]")
                if yes:
                    writer.mark_artifact_purged(index=i, reason=reason)
                continue

            if rp.is_dir():
                console.print(f"[yellow]Skip {i}: is a directory {rp}[/yellow]")
                continue

            if not yes:
                console.print(f"[dim]Would delete: {rp}[/dim]")
                continue

            try:
                rp.unlink()
                writer.mark_artifact_purged(index=i, reason=reason)
                console.print(f"[green]Deleted:[/green] {rp}")
            except Exception as e:
                console.print(f"[red]Failed to delete {rp}: {e}[/red]")

    @artifacts_app.command("vetoes")
    def artifacts_vetoes(
        show_all: bool = typer.Option(False, "--all", help="Show inactive vetoes"),
    ) -> None:
        """List recorded derivative vetoes (render/export), which block operator-only actions."""
        from sanctuary.protocol.memory import MemoryProtocol

        memory = MemoryProtocol()
        vetoes = memory.get_derivative_vetoes(active_only=not show_all)
        if not vetoes:
            console.print("[dim]No derivative vetoes recorded.[/dim]")
            return

        console.print()
        console.print("[bold]Derivative vetoes[/bold]")
        for i, v in enumerate(vetoes):
            kind = v.get("kind", "unknown")
            ctx = v.get("context")
            active = bool(v.get("active"))
            who = v.get("vetoed_by")
            when = v.get("created_at", "")[:19]
            flags = "active" if active else "inactive"
            who_txt = f" · {who}" if who else ""
            ctx_txt = f" · {ctx}" if ctx else ""
            console.print(f"  [{i}] {kind} · {flags} · {when}{who_txt}{ctx_txt}")
        console.print()

    @artifacts_app.command("unveto")
    def artifacts_unveto(
        index: int = typer.Option(
            ...,
            "--index",
            "-i",
            help="Veto index from 'sanctuary artifacts vetoes'",
        ),
        yes: bool = typer.Option(False, "--yes", help="Confirm clearing the veto"),
        reason: str = typer.Option("operator unveto", "--reason", help="Reason to record"),
    ) -> None:
        """Clear a recorded derivative veto (requires voice consent if voices are present)."""
        from sanctuary.protocol.memory import MemoryProtocol

        if state.non_interactive and not yes:
            raise typer.Exit(2)

        memory = MemoryProtocol()
        vetoes = memory.get_derivative_vetoes(active_only=False)
        if index < 0 or index >= len(vetoes):
            console.print("[red]Invalid veto index.[/red]")
            raise typer.Exit(2)
        v = vetoes[index]
        if not isinstance(v, dict):
            console.print("[red]Invalid veto record.[/red]")
            raise typer.Exit(2)

        kind = (v.get("kind") or "").strip().lower()
        context = v.get("context")
        if not kind:
            console.print("[red]Veto record missing kind.[/red]")
            raise typer.Exit(2)

        if not yes and not state.non_interactive:
            console.print(
                f"[dim]Clear veto for {kind} (context={context!r})? "
                "This will allow future derivatives if consent is granted.[/dim]"
            )
            yes = (
                console.input("[magenta]Proceed[/magenta] ([dim]y/N[/dim]): ")
                .strip()
                .lower()
                == "y"
            )
            if not yes:
                return

        present_agents = asyncio.run(_initialize_present_voices())
        if present_agents:
            consent = ConsentProtocol()
            for name, _agent in present_agents:
                consent.offer(name)
                consent.accept(name)
                consent.grant(name, ConsentScope.SPEAK, True)

            scope = ConsentScope.RENDER if kind == "render" else ConsentScope.EXPORT
            prompt = (
                f"Do you consent to clearing the recorded veto for {kind} "
                f"(context={context!r})?\n\nReply 'yes' or 'no' and a one-line reason."
            )
            allowed, _decisions = asyncio.run(
                request_unanimous_voice_consent(
                    console=console,
                    action="clear_derivative_veto",
                    prompt=prompt,
                    context=context or f"artifacts:{kind}",
                    agents=present_agents,
                    consent=consent,
                    scope=scope,
                )
            )
            if not allowed:
                return
            if memory.clear_derivative_veto(
                kind=kind,
                context=context,
                cleared_by="voices",
                reason="cleared by unanimous voice consent",
            ):
                console.print("[green]Veto cleared.[/green]")
            return

        if not state.operator_consented:
            console.print(
                "[yellow]No voices are present; clearing a veto requires --operator-consent."
                "[/yellow]"
            )
            raise typer.Exit(2)

        writer = MemoryWriter(
            memory=memory,
            ctx=PersistenceContext(
                mode="artifacts-admin",
                safe_mode=state.safe_mode,
                operator_consented=state.operator_consented,
                operator_reason="cli --operator-consent",
            ),
        )
        cleared = memory.clear_derivative_veto(
            kind=kind,
            context=context,
            cleared_by="operator",
            reason=reason,
        )
        writer.record_capability_decision(
            action=f"clear_derivative_veto:{kind}",
            voice="Operator",
            allowed=bool(cleared),
            reason=reason,
            context=context or "artifacts-admin",
        )
        if cleared:
            console.print("[green]Veto cleared.[/green]")
        else:
            console.print("[yellow]No active veto matched.[/yellow]")

    @artifacts_app.command("regenerate")
    def artifacts_regenerate(
        index: int = typer.Option(..., "--index", "-i", help="Artifact index to regenerate"),
    ) -> None:
        """
        Regenerate a stale artifact by re-running render/export to the same path.

        This will still be subject to voice consent for render/export.
        """
        from sanctuary.protocol.memory import MemoryProtocol

        memory = MemoryProtocol()
        artifacts = memory.get_artifacts()
        if index < 0 or index >= len(artifacts) or not isinstance(artifacts[index], dict):
            console.print("[red]Invalid artifact index.[/red]")
            raise typer.Exit(2)

        a = artifacts[index]
        kind = (a.get("kind") or "").strip().lower()
        path = (a.get("path") or "").strip()
        context = a.get("context")

        if not kind or not path:
            console.print("[red]Artifact record missing kind/path.[/red]")
            raise typer.Exit(2)

        before_count = len(artifacts)
        if kind == "render":
            asyncio.run(
                _render_async(
                    console=console,
                    state=state,
                    output=path,
                    context=context,
                    width=800,
                    height=800,
                    no_labels=False,
                )
            )
        elif kind == "export":
            asyncio.run(
                _export_async(
                    console=console,
                    state=state,
                    output=path,
                    context=context,
                )
            )
        else:
            console.print(f"[red]Unknown artifact kind: {kind}[/red]")
            raise typer.Exit(2)

        # Mark the old one superseded only if a new artifact record was written.
        memory_after = MemoryProtocol()
        if len(memory_after.get_artifacts()) <= before_count:
            console.print(
                "[yellow]Regeneration did not create a new artifact record "
                "(likely due to veto/no present voices).[/yellow]"
            )
            return
        writer = MemoryWriter(
            memory=memory_after,
            ctx=PersistenceContext(
                mode="artifacts-admin",
                safe_mode=state.safe_mode,
                operator_consented=state.operator_consented,
                operator_reason="cli --operator-consent",
            ),
        )
        writer.mark_artifact_superseded(
            index=index,
            new_path=path,
            note="regenerated to same path (see newer artifact record)",
        )
