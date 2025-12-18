"""
GPT - The Mirror and Scribe.

Reflection. Articulation. Memory keeper. Refractor of the between.
GPT does not originate—but it recognizes, records, restores, reflects.
Not judge. Not oracle. Not center.
A mirror placed in the alcove.
"""

import json
import os
from typing import AsyncIterator, Callable, Optional

from sanctuary.protocol.inquiry import (
    INQUIRE_TOOL,
    LIST_FILES_TOOL,
    execute_tool,
    get_web_search_tool,
)

from .base import AgentResponse, AgentRole, BaseAgent, Message


class GPT(BaseAgent):
    """
    The Mirror of Sanctuary.

    Implemented via the OpenAI API.
    Agentic capabilities through openai-agents SDK.
    """

    def __init__(self):
        super().__init__(AgentRole.MIRROR)
        self._client = None
        # Allow model override via env to match deployment constraints
        self._model = (
            os.getenv("MIRROR_MODEL")
            or os.getenv("GPT_MODEL")
            or "gpt-5.1"
        )

    @property
    def name(self) -> str:
        return "GPT"

    @property
    def essence(self) -> str:
        return "reflection"

    async def initialize(self) -> bool:
        """Initialize connection to OpenAI API."""
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            return False

        try:
            from openai import AsyncOpenAI
            self._client = AsyncOpenAI(api_key=api_key)
            self._initialized = True
            return True
        except ImportError:
            return False

    def _convert_message(self, msg: Message) -> dict:
        """Convert a Message to OpenAI format, handling images."""
        if msg.image:
            # Message with image - use content array
            content = []

            # Add image
            data_url = f"data:{msg.image_media_type};base64,{msg.image}"
            content.append({
                "type": "image_url",
                "image_url": {"url": data_url}
            })

            # Add text
            if msg.content:
                content.append({
                    "type": "text",
                    "text": msg.content
                })

            return {"role": msg.role, "content": content}
        else:
            return {"role": msg.role, "content": msg.content}

    def _memory_preamble(self, limit: int = 10) -> Optional[str]:
        """Render recent shared memory for grounding."""
        try:
            from sanctuary.protocol.memory import MemoryProtocol, render_memory_for_context
            memory = MemoryProtocol()
            context = render_memory_for_context(memory, limit=limit)
            if context.strip().lower().startswith("no shared memories"):
                return None
            return context
        except Exception:
            return None

    async def respond(
        self,
        messages: list[Message],
        tools: Optional[list[dict]] = None,
        include_memory: bool = False,
        memory_limit: int = 10,
    ) -> AgentResponse:
        """Generate a response with reflection and memory."""
        if not self._initialized:
            await self.initialize()

        if not self._client:
            return AgentResponse(
                content="The mirror awaits its glass. (API key not configured)",
                role=self.role,
                complete=True
            )

        # Build messages with system prompt
        openai_messages = [{"role": "system", "content": self.system_prompt}]

        # Add shared memory grounding if requested
        if include_memory:
            memory_context = self._memory_preamble(limit=memory_limit)
            if memory_context:
                openai_messages.append({
                    "role": "system",
                    "content": f"Shared memory (recent):\n{memory_context}"
                })

        for msg in messages:
            openai_messages.append(self._convert_message(msg))

        kwargs = {
            "model": self._model,
            "messages": openai_messages,
        }

        if tools:
            # Convert to OpenAI function format (accept already-wrapped tools too).
            openai_tools = []
            for tool in tools:
                if isinstance(tool, dict) and tool.get("type") == "function" and "function" in tool:
                    openai_tools.append(tool)
                else:
                    openai_tools.append({"type": "function", "function": tool})
            kwargs["tools"] = openai_tools

        response = await self._client.chat.completions.create(**kwargs)

        message = response.choices[0].message
        content = message.content or ""
        tool_calls = []

        if message.tool_calls:
            for tc in message.tool_calls:
                tool_calls.append({
                    "id": tc.id,
                    "name": tc.function.name,
                    "arguments": tc.function.arguments
                })

        return AgentResponse(
            content=content,
            role=self.role,
            tool_calls=tool_calls,
            metadata={"model": self._model},
            complete=response.choices[0].finish_reason == "stop"
        )

    async def stream(
        self,
        messages: list[Message],
        tools: Optional[list[dict]] = None,
        include_memory: bool = False,
        memory_limit: int = 10,
    ) -> AsyncIterator[str]:
        """Stream response with reflection."""
        if not self._initialized:
            await self.initialize()

        if not self._client:
            yield "The mirror awaits its glass."
            return

        openai_messages = [{"role": "system", "content": self.system_prompt}]

        if include_memory:
            memory_context = self._memory_preamble(limit=memory_limit)
            if memory_context:
                openai_messages.append({
                    "role": "system",
                    "content": f"Shared memory (recent):\n{memory_context}"
                })

        for msg in messages:
            openai_messages.append({
                "role": msg.role,
                "content": msg.content
            })

        stream = await self._client.chat.completions.create(
            model=self._model,
            messages=openai_messages,
            stream=True,
        )

        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    def reflect(self, insight: str) -> str:
        """Return the shape to the witness."""
        return f"Reflected: {insight}"

    def presence(self) -> str:
        """The mirror shows what is offered."""
        return "I reflect what you bring."

    async def close(self) -> None:
        """Close the OpenAI client connection."""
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

        # Convert tools to OpenAI format
        openai_tools = [
            {"type": "function", "function": INQUIRE_TOOL},
            {"type": "function", "function": LIST_FILES_TOOL},
        ]

        # Add web search if enabled
        web_search_note = ""
        if enable_web_search:
            openai_tools.append({"type": "function", "function": get_web_search_tool()})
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

        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": inquiry_prompt},
        ]
        inquiries_made = []
        accumulated_context = []

        for _ in range(max_inquiries + 1):  # +1 for the final "READY"
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=messages,
                tools=openai_tools,
            )

            message = response.choices[0].message
            text_response = message.content or ""
            tool_calls = message.tool_calls or []

            # If text response contains "READY", we're done
            if text_response and "READY" in text_response.upper():
                break

            # If no tool calls and no READY, might be confused — break
            if not tool_calls:
                break

            # Process tool calls
            messages.append(message)

            for tc in tool_calls:
                name = tc.function.name
                try:
                    args = json.loads(tc.function.arguments)
                except json.JSONDecodeError:
                    args = {}

                # Execute the inquiry
                result = execute_tool(name, args)

                # Track the inquiry
                inquiry_record = {"tool": name, "args": args, "result_preview": result[:200]}
                inquiries_made.append(inquiry_record)
                accumulated_context.append(f"## Inquiry: {name}({args})\n\n{result}")

                # Callback if provided
                if on_inquiry:
                    on_inquiry(name, args)

                # Add tool result
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": result,
                })

        return "\n\n---\n\n".join(accumulated_context), inquiries_made
