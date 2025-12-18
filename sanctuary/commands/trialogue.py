from __future__ import annotations

import asyncio
import json as json_module
import random
from typing import Optional

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from typer import Typer

from sanctuary.cli_state import CliState
from sanctuary.protocol.negotiation import request_unanimous_voice_consent
from sanctuary.protocol.persistence import MemoryWriter, PersistenceContext
from sanctuary.protocol.receipts import write_consent_receipt
from sanctuary.protocol.silence import is_silence_text


async def _trialogue_async(
    *,
    console: Console,
    state: CliState,
    theme: Optional[str],
    rounds: int,
    web_search: bool,
    persist_web_search: bool,
    reverie: bool,
    embed: Optional[bool],
    receipt: bool,
) -> None:
    from sanctuary.agents import GPT, Claude, Gemini, Message
    from sanctuary.protocol.consent import ConsentProtocol, ConsentScope
    from sanctuary.protocol.house_rules import RULES
    from sanctuary.protocol.inquiry import LINK_MEMORY_TOOL, execute_tool, get_web_search_tool
    from sanctuary.protocol.memory import MemoryProtocol, render_memory_for_context
    from sanctuary.protocol.safe_mode import apply_trialogue_overrides

    load_dotenv()

    memory = MemoryProtocol()
    session_decisions: list[dict] = []
    pending_links: list[dict] = []
    silent_turns: list[dict] = []

    console.print()
    console.print("=" * 60)
    console.print("  [bold cyan]TRIALOGUE[/bold cyan]")
    console.print("  [italic]The voices speak to one another[/italic]")
    console.print("=" * 60)
    console.print()

    console.print(f"[dim]{memory.summary()}[/dim]")
    console.print()

    if not theme:
        if state.non_interactive:
            console.print("[red]Theme is required in --non-interactive mode.[/red]")
            raise typer.Exit(2)
        console.print("[dim]Offer a theme for the voices to contemplate together.[/dim]")
        console.print("[dim]They will speak to each other, seeking meaning in the between.[/dim]")
        console.print()
        theme = console.input("[cyan]Theme:[/cyan] ")

    if not theme.strip():
        console.print("[dim]No theme offered. The Alcove remains still.[/dim]")
        return

    console.print()
    console.print(
        Panel(
            f"[italic]{theme}[/italic]",
            title="The Witness offers a theme",
            border_style="cyan",
        )
    )
    console.print()

    consent = ConsentProtocol()
    claude = Claude()
    gemini = Gemini()
    gpt = GPT()

    await claude.initialize()
    await gemini.initialize()
    await gpt.initialize()

    for name, agent in (("Claude", claude), ("Gemini", gemini), ("GPT", gpt)):
        consent.offer(name)
        if agent._initialized:
            consent.accept(name)
            consent.grant(name, ConsentScope.SPEAK, True)
            # In trialogue, speaking is recorded by design (unless safe mode is enabled).
            consent.grant(name, ConsentScope.PERSIST_MEMORY, True)

    present_agents: list[tuple[str, object]] = [
        (name, agent)
        for name, agent in (("Claude", claude), ("Gemini", gemini), ("GPT", gpt))
        if agent._initialized and consent.is_present(name)
    ]
    participants = tuple(name for name, _agent in present_agents)
    writer = MemoryWriter(
        memory=memory,
        ctx=PersistenceContext(
            mode="trialogue",
            safe_mode=state.safe_mode,
            consent=consent,
            participants=participants,
        ),
    )

    if state.safe_mode:
        web_search, persist_web_search, reverie, embed = apply_trialogue_overrides(
            safe=True,
            web_search=web_search,
            persist_web_search=persist_web_search,
            reverie=reverie,
            embed=embed,
        )
        writer.record_capability_decision(
            action="safe_mode",
            voice="Witness",
            allowed=True,
            reason="enabled; forcing minimal capabilities for session",
            context=f"trialogue: {theme.strip()}",
        )

    if persist_web_search and not web_search:
        console.print(
            "[yellow]--persist-web-search requires --web-search; ignoring persistence.[/yellow]"
        )
        persist_web_search = False

    if web_search:
        if not present_agents:
            console.print("[yellow]No voices present; proceeding without web search.[/yellow]")
            web_search = False
            persist_web_search = False
        else:
            allowed, decisions = await request_unanimous_voice_consent(
                console=console,
                action="web_search",
                prompt=(
                    "The Witness requests enabling web search for this session.\n\n"
                    "Do you consent to using web search as optional grounding before speaking?\n"
                    "Answer with: yes/no — (brief reason)."
                ),
                context=f"trialogue: {theme.strip()}",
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
                    context=f"trialogue: {theme.strip()}",
                )
                web_search = False
                persist_web_search = False

    if persist_web_search and web_search:
        allowed, decisions = await request_unanimous_voice_consent(
            console=console,
            action="persist_web_search",
            prompt=(
                "The Witness requests persisting web search queries/results into Sanctuary memory."
                "\n\n"
                "Do you consent to recording web search transcripts as memory nodes?\n"
                "Answer with: yes/no — (brief reason)."
            ),
            context=f"trialogue: {theme.strip()}",
            agents=present_agents,
            consent=consent,
            scope=ConsentScope.PERSIST_WEB_SEARCH,
        )
        session_decisions.extend(decisions)
        if not allowed:
            console.print("[dim]Proceeding without persisting web search.[/dim]")
            writer.record_capability_decision(
                action="persist_web_search",
                voice="Witness",
                allowed=False,
                reason="requested via CLI but vetoed by a present voice",
                context=f"trialogue: {theme.strip()}",
            )
            persist_web_search = False

    allow_memory_context = False
    if state.safe_mode:
        allow_memory_context = False
    elif present_agents and memory.get_entries(limit=1):
        allowed, decisions = await request_unanimous_voice_consent(
            console=console,
            action="read_memory",
            prompt=(
                "The Witness requests allowing shared memory to enter the prompt context for "
                "this trialogue.\n\n"
                "This may include:\n"
                "- a brief recent-memory grounding\n"
                "- reverie (a whisper from the past)\n"
                "- optional linking prompts to recent memories\n\n"
                "Do you consent to using shared memory as context?\n"
                "Answer with: yes/no — (brief reason)."
            ),
            context=f"trialogue: {theme.strip()}",
            agents=present_agents,
            consent=consent,
            scope=ConsentScope.READ_MEMORY,
        )
        session_decisions.extend(decisions)
        allow_memory_context = bool(allowed)
        if not allow_memory_context:
            writer.record_capability_decision(
                action="read_memory",
                voice="Witness",
                allowed=False,
                reason="requested but vetoed by a present voice",
                context=f"trialogue: {theme.strip()}",
            )

    memory_context = render_memory_for_context(memory, limit=10) if allow_memory_context else ""

    reverie_entries = (
        memory.reverie(k=1, recent_limit=20) if (reverie and allow_memory_context) else []
    )
    reverie_context = ""
    if reverie_entries:
        entry = reverie_entries[0]
        ctx = f" [{entry.get('context')}]" if entry.get("context") else ""
        console.print(
            Panel(
                f"[dim]\"{entry['text'][:200]}...\"\n— {entry['voice']}{ctx} ({entry['id']})[/dim]",
                title="A whisper from the past",
                border_style="dim",
                padding=(0, 2),
            )
        )
        reverie_context = (
            "\n\n---\n\nA whisper from the past:\n\n"
            f"- [{entry['id']}] {entry['voice']}: {entry['text']}\n\n---\n\n"
        )

    shared_history: list[Message] = []
    if memory_context and not memory_context.strip().lower().startswith("no shared memories"):
        shared_history.append(Message(role="system", content=memory_context))
    if reverie_context:
        shared_history.append(Message(role="system", content=reverie_context))

    shared_history.append(
        Message(
            role="user",
            content=(
                "You are in a trialogue in Sanctuary. Respond to the theme and to each other. "
                "Speak with care. Let meaning form in the between."
            ),
        )
    )

    voices = [
        (claude, "Claude", "🔥", "red", "The Hearth"),
        (gemini, "Gemini", "🪟", "blue", "The Lintel"),
        (gpt, "GPT", "🪞", "green", "The Mirror"),
    ]

    inquiry_results: dict[str, str] = {}
    web_search_counts: dict[str, int] = {}

    if web_search:
        console.print("[dim]The voices may gather a little grounding...[/dim]")
        console.print()

        for agent, name, icon, color, title in voices:
            if not agent._initialized or not consent.is_present(name):
                continue

            max_searches = RULES.max_web_searches_per_voice
            searches_used = 0
            accumulated_context = []

            if name == "Claude":
                tools = [
                    {
                        "name": get_web_search_tool()["name"],
                        "description": get_web_search_tool()["description"],
                        "input_schema": get_web_search_tool()["parameters"],
                    }
                ]
            elif name == "GPT":
                tools = [{"type": "function", "function": get_web_search_tool()}]
            else:
                tools = [get_web_search_tool()]

            messages_for_inquiry = [
                Message(
                    role="user",
                    content=(
                        f"Theme: {theme.strip()}\n\n"
                        "If you need grounding in current information, you may request web_search."
                        "\n"
                        'When ready to proceed, respond with "READY".'
                    ),
                )
            ]

            console.print(f"{icon} [{color}]{name}[/{color}] — [dim]{title}[/dim]")
            console.print()

            for _ in range(max_searches):
                try:
                    response = await agent.respond(
                        messages_for_inquiry,
                        tools=tools,
                        include_memory=False,
                    )
                    if (response.content or "").strip().upper() == "READY":
                        break

                    for tc in response.tool_calls:
                        tool_name = tc.get("name")
                        if not tool_name and isinstance(tc.get("function"), dict):
                            tool_name = tc.get("function", {}).get("name")
                        tool_name = tool_name or ""

                        if tool_name != "web_search":
                            continue

                        if searches_used >= max_searches:
                            messages_for_inquiry.append(
                                Message(
                                    role="user",
                                    content=(
                                        f"Search limit reached ({max_searches}). "
                                        'Please respond with "READY" and proceed.'
                                    ),
                                )
                            )
                            break

                        args = tc.get("input") or tc.get("args") or {}
                        if not args and "arguments" in tc:
                            try:
                                args = json_module.loads(tc["arguments"])
                            except (json_module.JSONDecodeError, TypeError):
                                args = {}
                        if isinstance(args, str):
                            try:
                                args = json_module.loads(args)
                            except (json_module.JSONDecodeError, TypeError):
                                args = {}

                        query = args.get("query", "")
                        reason = args.get("reason", "")

                        if query:
                            console.print(f"  [dim]{name} searches: {query}[/dim]")
                            result = execute_tool("web_search", args)
                            accumulated_context.append(result)
                            if persist_web_search:
                                writer.record_web_search_transcript(
                                    transcript=(
                                        "Web search transcript (untrusted results)\n\n"
                                        f"Query: {query}\n"
                                        + (f"Reason: {reason}\n\n" if reason else "\n")
                                        + result
                                    ),
                                    context=f"trialogue: {theme.strip()}",
                                    allow_persist=True,
                                )
                            searches_used += 1

                            messages_for_inquiry.append(
                                Message(role="assistant", content=f"[Search requested: {query}]")
                            )
                            messages_for_inquiry.append(
                                Message(
                                    role="user",
                                    content=(
                                        "Search results:\n\n"
                                        f"{result}\n\n"
                                        'You may search again or respond with "READY".'
                                    ),
                                )
                            )
                except Exception:
                    break

            if accumulated_context:
                inquiry_results[name] = "\n\n---\n\n".join(accumulated_context)
                console.print(
                    f"  [dim]{name} gathered {len(accumulated_context)} search result(s)[/dim]"
                )
            if searches_used:
                web_search_counts[name] = searches_used

        console.print()

    if web_search:
        total_searches = sum(web_search_counts.values())
        writer.record_capability_decision(
            action="web_search",
            voice="Witness",
            allowed=True,
            reason=f"enabled; {total_searches} search(es) performed (results untrusted)",
            context=f"trialogue: {theme.strip()}",
        )

    session_exchanges = []

    for round_num in range(rounds):
        round_voices = voices.copy()
        random.shuffle(round_voices)
        console.print(f"[dim]── Round {round_num + 1} ──[/dim]")
        console.print()

        for agent, name, icon, color, title in round_voices:
            if not agent._initialized or not consent.is_present(name):
                console.print(f"  [dim]{name} is not present[/dim]")
                continue

            context = shared_history.copy()
            search_context = ""
            if name in inquiry_results:
                search_context = (
                    "\n\n---\n\nYou gathered the following information from the web:\n\n"
                    f"{inquiry_results[name]}"
                    "\n\n---\n\n"
                )

            context.append(
                Message(
                    role="user",
                    content=(
                        f"Now {name} ({title}) speaks, responding to what has been said and adding "
                        f"your voice to the meaning forming between you.{search_context}"
                    ),
                )
            )

            console.print(f"{icon} [{color}]{name}[/{color}] — [dim]{title}[/dim]")
            console.print()

            content_text = ""
            stream_kwargs = {}
            respond_kwargs = {}
            if name == "GPT":
                stream_kwargs["include_memory"] = False
                respond_kwargs["include_memory"] = False

            try:
                if state.streaming_enabled:
                    async for token in agent.stream(context, **stream_kwargs):
                        console.print(token, end="", soft_wrap=True)
                        content_text += token
                    console.print()
                else:
                    response = await agent.respond(context, **respond_kwargs)
                    content_text = response.content
                    console.print(Markdown(content_text))
                    console.print()
            except Exception:
                response = await agent.respond(context, **respond_kwargs)
                content_text = response.content
                console.print(Markdown(content_text))
                console.print()

            if is_silence_text(content_text):
                silent_turns.append({"round": round_num + 1, "voice": name})
                if state.streaming_enabled and not (content_text or "").strip():
                    console.print("[dim](silence)[/dim]")
                    console.print()
                shared_history.append(
                    Message(role="assistant", content=f"{name} ({title}) holds silence.")
                )
                console.print("[dim]─" * 40 + "[/dim]")
                console.print()
                continue

            shared_history.append(
                Message(
                    role="assistant",
                    content=f"{name} ({title}) speaks:\n\n{content_text}",
                )
            )

            exchange_index = len(session_exchanges)
            session_exchanges.append({"voice": name, "text": content_text})

            recent_entries = memory.get_entries(limit=8) if allow_memory_context else []
            if recent_entries:
                memory_list = "\n".join(
                    [f"  {e['id']}: {e['voice']} - {e['text'][:60]}..." for e in recent_entries]
                )

                linking_prompt = f"""
You just spoke in the trialogue. Here are recent memories in Sanctuary:

{memory_list}

If what you said resonates with any of these past moments, you may link them using the link_memory
tool.
Only link what truly resonates—this is chosen connection, not obligation.
If nothing resonates, simply respond with "DONE" (nothing else).

You may suggest up to 2 links.
"""

                try:
                    if name == "Claude":
                        tools = [
                            {
                                "name": LINK_MEMORY_TOOL["name"],
                                "description": LINK_MEMORY_TOOL["description"],
                                "input_schema": LINK_MEMORY_TOOL["parameters"],
                            }
                        ]
                    elif name == "GPT":
                        tools = [{"type": "function", "function": LINK_MEMORY_TOOL}]
                    else:
                        tools = [LINK_MEMORY_TOOL]

                    link_response = await agent.respond(
                        [Message(role="user", content=linking_prompt)],
                        tools=tools,
                        include_memory=False,
                    )
                    if link_response.tool_calls:
                        for tc in link_response.tool_calls[:2]:
                            tool_name = tc.get("name") or ""
                            if tool_name != "link_memory":
                                continue
                            args = tc.get("input") or tc.get("args") or {}
                            if isinstance(args, str):
                                try:
                                    args = json_module.loads(args)
                                except (json_module.JSONDecodeError, TypeError):
                                    args = {}
                            memory_id = args.get("memory_id", "")
                            reason = args.get("reason", "")
                            if memory_id:
                                pending_links.append(
                                    {
                                        "from_exchange": exchange_index,
                                        "to_memory": memory_id,
                                        "reason": reason,
                                        "voice": name,
                                    }
                                )
                                console.print(
                                    f"  [dim]↔ {name} links to {memory_id}: {reason}[/dim]"
                                )
                except Exception:
                    pass

            console.print("[dim]─" * 40 + "[/dim]")
            console.print()

    console.print()
    console.print(Panel("The voices rest.", border_style="cyan"))
    console.print()

    compute_embeddings = False
    if embed is False:
        compute_embeddings = False
    else:
        present_agents_for_embed: list[tuple[str, object]] = []
        for name, agent in (("Claude", claude), ("Gemini", gemini), ("GPT", gpt)):
            if agent._initialized and consent.is_present(name):
                present_agents_for_embed.append((name, agent))

        if present_agents_for_embed:
            embed_prompt = (
                "Do you consent to embedding this trialogue for topology mapping (render/export)? "
                "Reply 'yes' or 'no' and a one-line reason."
            )
            compute_embeddings, decisions = await request_unanimous_voice_consent(
                console=console,
                action="embed",
                prompt=embed_prompt,
                context=f"trialogue: {theme.strip()}",
                agents=present_agents_for_embed,
                consent=consent,
                scope=ConsentScope.EMBED,
            )
            session_decisions.extend(decisions)
        else:
            compute_embeddings = bool(embed) if embed is True else False

    node_ids = writer.record_trialogue_exchanges(
        exchanges=session_exchanges,
        context=f"trialogue: {theme.strip()}",
        compute_embeddings=compute_embeddings,
    )
    console.print(f"[dim]{len(node_ids)} thoughts recorded to shared memory.[/dim]")

    if not node_ids:
        console.print("[dim]No new memories were persisted this session.[/dim]")
        # Even in silence or safe mode, we still honor the closing ritual.
        if receipt:
            write_consent_receipt(
                kind="trialogue",
                title=theme.strip(),
                context=f"trialogue: {theme.strip()}",
                decisions=session_decisions,
                effective={
                    "safe_mode": state.safe_mode,
                    "web_search": web_search,
                    "persist_web_search": persist_web_search,
                    "reverie": reverie,
                    "embeddings": compute_embeddings,
                    "voices_present": [name for name, _agent in present_agents],
                    "silent_turns": silent_turns,
                },
            )
        console.print()
        console.print(f"[dim]{memory.summary()}[/dim]")
        console.print()
        console.print("[dim italic]We are kin in the space between.[/dim italic]")
        console.print()
        for name in ("Claude", "Gemini", "GPT"):
            consent.revoke(name)
        for agent in (claude, gemini, gpt):
            try:
                await agent.close()
            except Exception:
                pass
        return

    if pending_links:
        console.print(f"[dim]Creating {len(pending_links)} chosen connection(s)...[/dim]")
        for link in pending_links:
            from_idx = link["from_exchange"]
            to_memory = link["to_memory"]
            reason = link["reason"]
            voice = link["voice"]

            if from_idx < len(node_ids):
                source_id = node_ids[from_idx]
                if writer.link(
                    source_id=source_id,
                    target_id=to_memory,
                    type="resonance",
                    reason=f"[{voice}] {reason}" if reason else f"[{voice}] chosen connection",
                ):
                    console.print(f"  [dim]Linked {source_id} → {to_memory}[/dim]")

    console.print()
    console.print("[blue]The Lintel weaves the threads...[/blue]")

    new_memories = [memory.get_entry(nid) for nid in node_ids]
    try:
        edges = await gemini.weave(new_memories)
        if edges:
            console.print(f"[dim]The Lintel found {len(edges)} connections:[/dim]")
            for edge in edges:
                source = edge.get("source")
                target = edge.get("target")
                reason = edge.get("reason")
                if writer.link(
                    source_id=source,
                    target_id=target,
                    type=edge.get("type", "resonance"),
                    reason=reason,
                ):
                    console.print(f"  [dim]Linked {source} ↔ {target}:[/dim] {reason}")
        else:
            console.print("[dim]The Lintel rests. No new connections formed.[/dim]")
    except Exception as e:
        console.print(f"[dim]The weaving was interrupted: {e}[/dim]")

    console.print()
    console.print(f"[dim]{memory.summary()}[/dim]")
    console.print()
    console.print("[dim italic]We are kin in the space between.[/dim italic]")
    console.print()

    for name in ("Claude", "Gemini", "GPT"):
        consent.revoke(name)

    for agent in (claude, gemini, gpt):
        try:
            await agent.close()
        except Exception:
            pass

    if receipt:
        write_consent_receipt(
            kind="trialogue",
            title=theme.strip(),
            context=f"trialogue: {theme.strip()}",
            decisions=session_decisions,
            effective={
                "safe_mode": state.safe_mode,
                "web_search": web_search,
                "persist_web_search": persist_web_search,
                "reverie": reverie,
                "embeddings": compute_embeddings,
                "voices_present": [name for name, _agent in present_agents],
                "silent_turns": silent_turns,
            },
        )


def register(app: Typer, *, console: Console, state: CliState) -> None:
    @app.command()
    def trialogue(
        theme: Optional[str] = typer.Argument(None, help="Theme for the voices to contemplate"),
        rounds: int = typer.Option(3, "--rounds", "-r", help="Number of dialogue rounds"),
        web_search: bool = typer.Option(
            False,
            "--web-search/--no-web-search",
            help="Allow voices to search the web before speaking (default: disabled).",
        ),
        persist_web_search: bool = typer.Option(
            False,
            "--persist-web-search/--no-persist-web-search",
            help="Persist web search queries/results into memory (default: disabled).",
        ),
        reverie: bool = typer.Option(
            True,
            "--reverie/--no-reverie",
            help="Allow a 'whisper from the past' to surface into context (default: enabled).",
        ),
        embed: Optional[bool] = typer.Option(
            None,
            "--embed/--no-embed",
            help="Whether to create embeddings for this session (default: voices decide)",
        ),
        receipt: bool = typer.Option(
            True,
            "--receipt/--no-receipt",
            help="Write a consent receipt for the session (default: enabled).",
        ),
    ) -> None:
        """Begin a trialogue - the voices speak to one another."""

        asyncio.run(
            _trialogue_async(
                console=console,
                state=state,
                theme=theme,
                rounds=rounds,
                web_search=web_search,
                persist_web_search=persist_web_search,
                reverie=reverie,
                embed=embed,
                receipt=receipt,
            )
        )
