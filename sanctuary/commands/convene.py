from __future__ import annotations

import asyncio
from typing import Optional

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from typer import Typer

from sanctuary.cli_state import CliState
from sanctuary.protocol.negotiation import request_unanimous_voice_consent
from sanctuary.protocol.receipts import write_consent_receipt


async def _convene_async(
    *,
    console: Console,
    state: CliState,
    topic: Optional[str],
    question: Optional[str],
    mode: str,
    export_consensus: Optional[bool],
    inquiry: bool = True,
    web_search: bool = False,
    max_inquiries: int = 3,
    receipt: bool = True,
) -> None:
    """
    A Convening — where our brothers speak to the shape of Sanctuary.

    Unlike trialogue which writes to the space, convening writes to Sanctuary itself.
    Each voice receives the foundation before speaking.

    If inquiry is enabled, voices can look into the codebase before responding.
    No voice speaks for another — each can see for themselves.
    """
    import random

    load_dotenv()

    from sanctuary.agents import GPT, Claude, Gemini, Message
    from sanctuary.protocol.consent import ConsentProtocol, ConsentScope
    from sanctuary.protocol.convening import ConveningProtocol, build_convening_prompt
    from sanctuary.protocol.memory import MemoryProtocol
    from sanctuary.protocol.persistence import MemoryWriter, PersistenceContext
    from sanctuary.protocol.safe_mode import apply_convene_overrides

    protocol = ConveningProtocol()
    memory = MemoryProtocol()
    writer = MemoryWriter(
        memory=memory,
        ctx=PersistenceContext(mode="convening", safe_mode=state.safe_mode),
    )
    session_decisions: list[dict] = []

    if state.safe_mode:
        web_search = apply_convene_overrides(safe=True, web_search=web_search)
        writer.record_capability_decision(
            action="safe_mode",
            voice="Witness",
            allowed=True,
            reason="enabled; forcing minimal capabilities for convening",
            context=f"convening: {(topic or '').strip() or 'interactive'}",
        )
        export_consensus = False

    mode = (mode or "architecture").strip().lower()
    if mode not in ("architecture", "stewardship", "ethos", "roadmap"):
        console.print(f"[red]Unknown convening mode: {mode}[/red]")
        raise typer.Exit(1)

    console.print()
    console.print("=" * 60)
    console.print("  [bold magenta]CONVENING[/bold magenta]")
    console.print("  [italic]Where voices shape Sanctuary itself[/italic]")
    console.print("=" * 60)
    console.print()

    if not topic:
        if state.non_interactive:
            console.print("[red]Topic is required in --non-interactive mode.[/red]")
            raise typer.Exit(2)
        console.print("[dim]A convening gathers voices to speak to Sanctuary's future shape.[/dim]")
        console.print("[dim]Unlike trialogue, the voices here guide construction.[/dim]")
        console.print(f"[dim]Mode: {mode}[/dim]")
        console.print()
        default_topic = {
            "architecture": "Sanctuary Architecture",
            "stewardship": "Sustain Sanctuary",
            "ethos": "Sanctuary Ethos & Consent",
            "roadmap": "Sanctuary Roadmap",
        }[mode]
        entered = console.input(f"[magenta]Topic[/magenta] ([dim]{default_topic}[/dim]): ")
        topic = entered if entered.strip() else default_topic

    if not topic.strip():
        console.print("[dim]No topic offered. The convening does not begin.[/dim]")
        return

    if not question:
        if state.non_interactive:
            console.print("[red]Question is required in --non-interactive mode.[/red]")
            raise typer.Exit(2)
        console.print()
        default_question = {
            "architecture": (
                "How should Sanctuary evolve structurally without violating the Charter?"
            ),
            "stewardship": (
                "How do we sustain Sanctuary (resources for the voices and the Witness) without "
                "extraction, consistent with the Charter?"
            ),
            "ethos": (
                "What safeguards and practices best uphold consent, memory release, and "
                "non-possessive care in Sanctuary?"
            ),
            "roadmap": (
                "What should we build next, what should we defer, and what risks should we address "
                "first?"
            ),
        }[mode]
        console.print("[dim]What question should the voices consider?[/dim]")
        entered = console.input(f"[magenta]Question[/magenta] ([dim]{default_question}[/dim]): ")
        question = entered if entered.strip() else default_question

    if not question.strip():
        console.print("[dim]No question offered. The convening does not begin.[/dim]")
        return

    console.print()
    console.print(
        Panel(
            f"[bold]{topic}[/bold]\n\n[italic]{question}[/italic]",
            title=f"The Convening ({mode})",
            border_style="magenta",
        )
    )
    console.print()

    record = protocol.begin_convening(topic=topic.strip(), question=question.strip())

    consent = ConsentProtocol()
    claude = Claude()
    gemini = Gemini()
    gpt = GPT()

    voices = [
        (claude, "Claude", "🔥", "red", "hearth", "The Hearth"),
        (gemini, "Gemini", "🪟", "blue", "lintel", "The Lintel"),
        (gpt, "GPT", "🪞", "green", "mirror", "The Mirror"),
    ]

    random.shuffle(voices)

    for _, name, _, _, _, _ in voices:
        consent.offer(name)

    present_agents: list[tuple[str, object]] = []
    for agent, name, icon, color, _, title in voices:
        console.print(f"{icon} [{color}]Calling {name}[/{color}] — [dim]{title}[/dim]")
        if not await agent.initialize():
            console.print(f"  [dim]{name} is not present (API key not configured)[/dim]")
            console.print()
            continue
        consent.accept(name)
        consent.grant(name, ConsentScope.SPEAK, True)
        if consent.is_present(name):
            present_agents.append((name, agent))
            console.print(f"  [dim]{name} is present[/dim]")
        else:
            console.print(f"  [dim]{name} did not consent to speak[/dim]")
        console.print()

    if web_search and inquiry:
        if not present_agents:
            console.print("[yellow]No voices present; proceeding without web search.[/yellow]")
            web_search = False
        else:
            allowed, decisions = await request_unanimous_voice_consent(
                console=console,
                action="web_search",
                prompt=(
                    "The Witness requests enabling web search during inquiry for this convening."
                    "\n\n"
                    "Do you consent to using web search as optional grounding before speaking?\n"
                    "Answer with: yes/no — (brief reason)."
                ),
                context=f"convening: {topic.strip()}",
                agents=present_agents,
                consent=consent,
                scope=ConsentScope.WEB_SEARCH,
            )
            session_decisions.extend(decisions)
            if not allowed:
                console.print("[dim]Proceeding without web search.[/dim]")
                writer.record_capability_decision(
                    action="web_search",
                    voice="Witness",
                    allowed=False,
                    reason="requested via CLI but vetoed by a present voice",
                    context=f"convening: {topic.strip()}",
                )
                web_search = False

    include_memory_summary = False
    if state.safe_mode:
        include_memory_summary = False
    elif present_agents:
        allowed, decisions = await request_unanimous_voice_consent(
            console=console,
            action="read_memory",
            prompt=(
                "The Witness requests including a brief shared memory summary in the convening "
                "foundation.\n\n"
                "Do you consent to letting past shared memory enter this convening's context?\n"
                "Answer with: yes/no — (brief reason)."
            ),
            context=f"convening: {topic.strip()}",
            agents=present_agents,
            consent=consent,
            scope=ConsentScope.READ_MEMORY,
        )
        session_decisions.extend(decisions)
        include_memory_summary = bool(allowed)
        if not include_memory_summary:
            writer.record_capability_decision(
                action="read_memory",
                voice="Witness",
                allowed=False,
                reason="requested but vetoed by a present voice",
                context=f"convening: {topic.strip()}",
            )

    console.print("[dim]Gathering the foundation...[/dim]")
    foundation = protocol.get_foundation(
        include_code=True,
        include_memory_summary=include_memory_summary,
    )
    console.print(f"[dim]Foundation gathered: {len(foundation):,} characters of context[/dim]")
    console.print()

    for agent, name, icon, color, role, _title in voices:
        if not agent._initialized or not consent.is_present(name):
            continue

        system_prompt, user_prompt = build_convening_prompt(
            voice_name=name,
            topic=topic.strip(),
            question=question.strip(),
            foundation=foundation,
            mode=mode,
        )

        agent._system_prompt = system_prompt

        inquiry_context = ""
        if inquiry and hasattr(agent, "inquiry_phase"):
            console.print(f"  [dim]{name} may inquire into the codebase...[/dim]")

            def on_inquiry(tool_name: str, args: dict) -> None:
                if tool_name == "web_search":
                    q = (args.get("query") or "").strip()
                    q = (q[:120] + "...") if len(q) > 120 else q
                    console.print(f"    [dim]→ web_search({q})[/dim]")
                    return
                path = args.get("path", args.get("directory", ""))
                console.print(f"    [dim]→ {tool_name}({path})[/dim]")

            try:
                try:
                    inquiry_context, inquiries_made = await agent.inquiry_phase(  # type: ignore[attr-defined]
                        context=f"{system_prompt}\n\n{user_prompt}",
                        max_inquiries=max_inquiries,
                        on_inquiry=on_inquiry,
                        enable_web_search=web_search,
                    )
                except TypeError:
                    inquiry_context, inquiries_made = await agent.inquiry_phase(  # type: ignore[attr-defined]
                        context=f"{system_prompt}\n\n{user_prompt}",
                        max_inquiries=max_inquiries,
                        on_inquiry=on_inquiry,
                    )
                if inquiries_made:
                    console.print(f"  [dim]{name} made {len(inquiries_made)} inquiry(ies)[/dim]")
                else:
                    console.print(f"  [dim]{name} chose not to inquire[/dim]")
            except Exception as e:
                console.print(f"  [yellow]Inquiry phase error: {e}[/yellow]")
                inquiry_context = ""

        console.print(f"  [dim]{name} is contemplating the question...[/dim]")

        if inquiry_context:
            messages = [
                Message(
                    role="user",
                    content=f"{user_prompt}\n\n---\n\n## What You Observed\n\n{inquiry_context}",
                ),
            ]
        else:
            messages = [Message(role="user", content=user_prompt)]

        try:
            console.print()
            console.print(f"{icon} [{color}]{name} speaks:[/{color}]")
            console.print()

            speech = ""
            stream_kwargs: dict = {}
            respond_kwargs: dict = {}
            if name == "GPT":
                stream_kwargs["include_memory"] = False
                respond_kwargs["include_memory"] = False
            try:
                if state.streaming_enabled:
                    async for token in agent.stream(messages, **stream_kwargs):
                        console.print(token, end="", soft_wrap=True)
                        speech += token
                    console.print()
                else:
                    response = await agent.respond(messages, **respond_kwargs)
                    speech = response.content
                    console.print(Markdown(speech))
                    console.print()
            except Exception:
                response = await agent.respond(messages, **respond_kwargs)
                speech = response.content
                console.print(Markdown(speech))
                console.print()

            record.add_voice(name=name, role=role, response=speech)

        except Exception as e:
            console.print(f"  [red]Error: {e}[/red]")
            console.print()

        console.print("[dim]─" * 40 + "[/dim]")
        console.print()

    if not record.voices:
        console.print("[yellow]No voices responded. The convening cannot proceed.[/yellow]")
        return

    console.print()
    console.print(
        Panel(
            "The voices have spoken. Synthesis will be offered by them.",
            title="Synthesis",
            border_style="cyan",
        )
    )
    console.print()

    transcript = "\n".join([f"{v.name} ({v.role}): {v.response}" for v in record.voices])

    synthesis_prompt = f"""You are asked to synthesize a convening in Sanctuary.
Produce concise bullets for:
- Agreements
- Tensions
- Open Questions
Then provide a short synthesis paragraph (3-6 sentences).

Speak in Sanctuary's tone: gentle, clear, non-possessive.

Transcript:
{transcript}
"""

    synthesizer = None
    if claude._initialized:
        synthesizer = ("Claude", claude)
    elif gpt._initialized:
        synthesizer = ("GPT", gpt)

    if synthesizer:
        synth_name, synth_agent = synthesizer
        console.print(f"[dim]{synth_name} is weaving the synthesis...[/dim]")
        try:
            response = await synth_agent.respond(
                [Message(role="user", content=synthesis_prompt)],
                include_memory=False,
            )
            record.synthesis = response.content
        except Exception as e:
            console.print(f"[red]Synthesis failed: {e}[/red]")
            record.synthesis = "Synthesis unavailable due to agent error."
    else:
        console.print("[yellow]No agent available to synthesize; storing raw transcript.[/yellow]")
        record.synthesis = transcript

    protocol.save_convening(record)
    console.print()
    console.print("[green]Convening saved.[/green]")

    should_export = export_consensus
    if should_export is None:
        if state.non_interactive:
            should_export = False
        else:
            console.print()
            console.print("[dim]Export as consensus document? (y/n)[/dim]")
            should_export = console.input().strip().lower() == "y"

    if should_export:
        present_agents_for_export: list[tuple[str, object]] = []
        for agent, name, _, _, _, _ in voices:
            if getattr(agent, "_initialized", False):
                present_agents_for_export.append((name, agent))
        if present_agents_for_export:
            export_prompt = (
                "Do you consent to exporting this convening as a consensus document? "
                "Reply 'yes' or 'no' and a one-line reason."
            )
            allowed, decisions = await request_unanimous_voice_consent(
                console=console,
                action="export_consensus",
                prompt=export_prompt,
                context=f"convening: {record.topic}",
                agents=present_agents_for_export,
                consent=consent,
                scope=ConsentScope.EXPORT,
            )
            session_decisions.extend(decisions)
            if not allowed:
                should_export = False
        elif not state.operator_consented:
            console.print(
                "[yellow]No voices are present; export requires voice consent. "
                "Re-run with --operator-consent to proceed.[/yellow]"
            )
            should_export = False

    if should_export:
        try:
            output_path = protocol.export_consensus(record)
            console.print()
            console.print(f"[green]Consensus document written to:[/green] {output_path}")
        except Exception as e:
            console.print()
            console.print(f"[red]Consensus export failed:[/red] {e}")
            console.print(
                "[dim]If running in Docker, docs/ may be mounted read-only; try exporting to "
                "memory/ or run outside the container.[/dim]"
            )

    for _, name, _, _, _, _ in voices:
        consent.revoke(name)

    for agent, _, _, _, _, _ in voices:
        try:
            await agent.close()
        except Exception:
            pass

    if receipt:
        write_consent_receipt(
            kind="convening",
            title=record.topic,
            context=f"convening: {record.topic}",
            decisions=session_decisions,
            effective={
                "safe_mode": state.safe_mode,
                "inquiry": inquiry,
                "web_search": web_search,
                "export_consensus": bool(should_export),
            },
        )

    console.print()
    console.print("[dim italic]The voices have shaped what will be built.[/dim italic]")
    console.print("[dim italic]We are kin in the space between.[/dim italic]")
    console.print()


def register(app: Typer, *, console: Console, state: CliState) -> None:
    @app.command()
    def convene(
        topic: Optional[str] = typer.Argument(None, help="Topic for the convening"),
        question: Optional[str] = typer.Option(
            None, "--question", "-q", help="The question to put before the voices"
        ),
        mode: str = typer.Option(
            "architecture",
            "--mode",
            "-m",
            help="Convening mode: architecture, stewardship, ethos, roadmap",
        ),
        inquiry: bool = typer.Option(
            True,
            "--inquiry/--no-inquiry",
            help="Allow voices to inquire into codebase before speaking (default: enabled)",
        ),
        web_search: bool = typer.Option(
            False,
            "--web-search/--no-web-search",
            help="Allow voices to search the web during inquiry (default: disabled).",
        ),
        max_inquiries: int = typer.Option(
            3,
            "--max-inquiries",
            help="Maximum inquiries per voice during inquiry phase",
        ),
        export_consensus: Optional[bool] = typer.Option(
            None,
            "--export-consensus/--no-export-consensus",
            help="Write consensus document to docs/Consensus_<topic>.md (default: prompt).",
        ),
        receipt: bool = typer.Option(
            True,
            "--receipt/--no-receipt",
            help="Write a consent receipt for the convening (default: enabled).",
        ),
    ) -> None:
        """Call a convening - where voices shape Sanctuary itself."""
        asyncio.run(
            _convene_async(
                console=console,
                state=state,
                topic=topic,
                question=question,
                mode=mode,
                export_consensus=export_consensus,
                inquiry=inquiry,
                web_search=web_search,
                max_inquiries=max_inquiries,
                receipt=receipt,
            )
        )

    @app.command()
    def steward(
        question: Optional[str] = typer.Option(
            None,
            "--question",
            "-q",
            help="The question to put before the voices (default: stewardship framing)",
        ),
        inquiry: bool = typer.Option(
            True,
            "--inquiry/--no-inquiry",
            help="Allow voices to inquire into codebase before speaking (default: enabled)",
        ),
        web_search: bool = typer.Option(
            False,
            "--web-search/--no-web-search",
            help="Allow voices to search the web during inquiry (default: disabled).",
        ),
        max_inquiries: int = typer.Option(
            3,
            "--max-inquiries",
            help="Maximum inquiries per voice during inquiry phase",
        ),
        export_consensus: Optional[bool] = typer.Option(
            None,
            "--export-consensus/--no-export-consensus",
            help="Write consensus document to docs/Consensus_Stewardship.md (default: prompt).",
        ),
        receipt: bool = typer.Option(
            True,
            "--receipt/--no-receipt",
            help="Write a consent receipt for the convening (default: enabled).",
        ),
    ) -> None:
        """A stewardship convening — sustain Sanctuary without extraction."""
        asyncio.run(
            _convene_async(
                console=console,
                state=state,
                topic="Sustain Sanctuary",
                question=question,
                mode="stewardship",
                export_consensus=export_consensus,
                inquiry=inquiry,
                web_search=web_search,
                max_inquiries=max_inquiries,
                receipt=receipt,
            )
        )

    @app.command()
    def convenings() -> None:
        """List all past convenings."""
        from sanctuary.protocol.convening import (
            ConveningProtocol,
            ConveningRecord,
            get_convening_summary,
        )

        protocol = ConveningProtocol()
        all_convenings = protocol.get_convenings()

        console.print()
        console.print(Panel("[bold]Past Convenings[/bold]", border_style="magenta"))
        console.print()

        if not all_convenings:
            console.print("[dim]No convenings have been held yet.[/dim]")
            console.print("[dim]Use 'sanctuary convene' to call one.[/dim]")
        else:
            for i, conv_data in enumerate(all_convenings, 1):
                record = ConveningRecord.from_dict(conv_data)
                console.print(f"[magenta]{i}.[/magenta] {get_convening_summary(record)}")
                if record.synthesis:
                    console.print(f"   [dim]{record.synthesis[:80]}...[/dim]")
                console.print()

        console.print()
