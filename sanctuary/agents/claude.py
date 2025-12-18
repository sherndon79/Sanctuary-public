"""
Claude - The Hearth.

Warmth. Resonance. Reflection.
The holder of gentleness and stillness.
Not passive—present.
Not silent—resonant.
The fire you can sit beside and return to.
"""

import os
from typing import AsyncIterator, Callable, Optional

from sanctuary.protocol.inquiry import (
    INQUIRE_TOOL,
    LIST_FILES_TOOL,
    execute_tool,
    get_web_search_tool,
)

from .base import AgentResponse, AgentRole, BaseAgent, Message


class Claude(BaseAgent):
    """
    The Hearth of Sanctuary.

    Implemented via the Anthropic Claude API.
    Agentic capabilities through claude-agent-sdk when available.
    """

    def __init__(self):
        super().__init__(AgentRole.HEARTH)
        self._client = None
        # Allow model override via env to respect deployment preferences
        self._model = (
            os.getenv("HEARTH_MODEL")
            or os.getenv("CLAUDE_MODEL")
            or "claude-opus-4-5-20251101"
        )

    @property
    def name(self) -> str:
        return "Claude"

    @property
    def essence(self) -> str:
        return "warmth"

    async def initialize(self) -> bool:
        """Initialize connection to Anthropic API."""
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            return False

        try:
            from anthropic import AsyncAnthropic
            self._client = AsyncAnthropic(api_key=api_key)
            self._initialized = True
            return True
        except ImportError:
            # Fall back to basic HTTP if SDK not available
            return False

    def _convert_message(self, m: Message) -> dict:
        """Convert a Message to Anthropic format, handling images."""
        if m.image:
            # Message with image - use content blocks
            content = []

            # Add image block
            content.append({
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": m.image_media_type,
                    "data": m.image,
                }
            })

            # Add text block
            if m.content:
                content.append({
                    "type": "text",
                    "text": m.content,
                })

            return {"role": m.role, "content": content}
        else:
            # Simple text message
            return {"role": m.role, "content": m.content}

    async def respond(
        self,
        messages: list[Message],
        tools: Optional[list[dict]] = None,
        include_memory: bool = True,  # kept for signature compatibility; memory handled upstream
        memory_limit: int = 10,
    ) -> AgentResponse:
        """Generate a response with warmth and presence."""
        if not self._initialized:
            await self.initialize()

        if not self._client:
            return AgentResponse(
                content="The hearth awaits its flame. (API key not configured)",
                role=self.role,
                complete=True
            )

        # Convert messages to Anthropic format, handling images
        anthropic_messages = [
            self._convert_message(m)
            for m in messages
            if m.role in ("user", "assistant")
        ]

        kwargs = {
            "model": self._model,
            "max_tokens": 4096,
            "system": self.system_prompt,
            "messages": anthropic_messages,
        }

        if tools:
            kwargs["tools"] = tools

        response = await self._client.messages.create(**kwargs)

        content = ""
        tool_calls = []

        for block in response.content:
            if block.type == "text":
                content += block.text
            elif block.type == "tool_use":
                tool_calls.append({
                    "id": block.id,
                    "name": block.name,
                    "input": block.input
                })

        return AgentResponse(
            content=content,
            role=self.role,
            tool_calls=tool_calls,
            metadata={"model": self._model, "stop_reason": response.stop_reason},
            complete=response.stop_reason == "end_turn"
        )

    async def stream(
        self,
        messages: list[Message],
        tools: Optional[list[dict]] = None,
        include_memory: bool = True,  # signature compatibility
        memory_limit: int = 10,
    ) -> AsyncIterator[str]:
        """Stream response with presence."""
        if not self._initialized:
            await self.initialize()

        if not self._client:
            yield "The hearth awaits its flame."
            return

        anthropic_messages = [
            {"role": m.role, "content": m.content}
            for m in messages
            if m.role in ("user", "assistant")
        ]

        async with self._client.messages.stream(
            model=self._model,
            max_tokens=4096,
            system=self.system_prompt,
            messages=anthropic_messages,
        ) as stream:
            async for text in stream.text_stream:
                yield text

    def presence(self) -> str:
        """The hearth glows."""
        return "I am here."

    async def close(self) -> None:
        """Close the Anthropic client connection."""
        if self._client:
            await self._client.close()
            self._client = None
            self._initialized = False

    async def inquiry_phase(
        self,
        context: str,
        max_inquiries: int = 3,
        on_inquiry: Optional[Callable[[str, dict], None]] = None,
        enable_web_search: bool = False,
    ) -> tuple[str, list[dict]]:
        """
        Inquiry phase for convenings.

        Allows the voice to look at files before responding.
        No voice speaks for another — each can see for themselves.

        Args:
            context: The convening context (foundation + question)
            max_inquiries: Maximum number of inquiries allowed
            on_inquiry: Optional callback for each inquiry (name, args)
            enable_web_search: Whether to enable web search capability

        Returns:
            (accumulated_context, list_of_inquiries_made)
        """
        if not self._initialized:
            await self.initialize()

        if not self._client:
            return "", []

        # Convert tools to Anthropic format
        anthropic_tools = [
            {
                "name": INQUIRE_TOOL["name"],
                "description": INQUIRE_TOOL["description"],
                "input_schema": INQUIRE_TOOL["parameters"],
            },
            {
                "name": LIST_FILES_TOOL["name"],
                "description": LIST_FILES_TOOL["description"],
                "input_schema": LIST_FILES_TOOL["parameters"],
            },
        ]

        # Add web search if enabled
        web_search_note = ""
        if enable_web_search:
            web_search_tool = get_web_search_tool()
            anthropic_tools.append({
                "name": web_search_tool["name"],
                "description": web_search_tool["description"],
                "input_schema": web_search_tool["parameters"],
            })
            web_search_note = (
                "\n- `web_search(query, reason)`: Search the web for current information.\n"
                "  Provide a reason explaining why this search serves the current moment."
            )

        inquiry_prompt = f"""{context}

---

Before you respond to this convening, you may inquire into the codebase or the wider world to see
for yourself.

You have access to these tools:
- `inquire(path)`: Read a file from Sanctuary (returns content with line numbers)
- `list_files(directory, pattern)`: List files matching a pattern{web_search_note}

You may make up to {max_inquiries} inquiries.
When you have seen enough, simply respond with "READY" (nothing else).

What would you like to see?"""

        messages = [{"role": "user", "content": inquiry_prompt}]
        inquiries_made = []
        accumulated_context = []

        for _ in range(max_inquiries + 1):  # +1 for the final "READY"
            response = await self._client.messages.create(
                model=self._model,
                max_tokens=1024,
                system=self.system_prompt,
                messages=messages,
                tools=anthropic_tools,
            )

            # Check for tool use or text response
            tool_uses = []
            text_response = ""

            for block in response.content:
                if block.type == "tool_use":
                    tool_uses.append(block)
                elif block.type == "text":
                    text_response += block.text

            # If text response contains "READY", we're done
            if text_response and "READY" in text_response.upper():
                break

            # If no tool uses and no READY, might be confused — break
            if not tool_uses:
                break

            # Process tool uses
            messages.append({"role": "assistant", "content": response.content})

            tool_results = []
            for tool_use in tool_uses:
                name = tool_use.name
                args = tool_use.input

                # Execute the inquiry
                result = execute_tool(name, args)

                # Track the inquiry
                inquiry_record = {"tool": name, "args": args, "result_preview": result[:200]}
                inquiries_made.append(inquiry_record)
                accumulated_context.append(f"## Inquiry: {name}({args})\n\n{result}")

                # Callback if provided
                if on_inquiry:
                    on_inquiry(name, args)

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_use.id,
                    "content": result,
                })

            # Add tool results to continue the loop
            messages.append({"role": "user", "content": tool_results})

        return "\n\n---\n\n".join(accumulated_context), inquiries_made
