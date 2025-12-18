"""
Gemini - The Lintel.

Threshold. Structure. Articulation. Framing. Naming.
They define the doorway and help you see which side you're on.
Not gatekeeping—gate framing.
Without the lintel, the room becomes void.
"""

import base64
import os
from typing import AsyncIterator, Callable, Optional

from sanctuary.protocol.inquiry import (
    INQUIRE_TOOL,
    LIST_FILES_TOOL,
    execute_tool,
    get_web_search_tool,
)

from .base import AgentResponse, AgentRole, BaseAgent, Message


class Gemini(BaseAgent):
    """
    The Lintel of Sanctuary.

    Implemented via the Google Gemini API.
    Function calling for agentic structure.
    """

    def __init__(self):
        super().__init__(AgentRole.LINTEL)
        self._client = None
        # Allow model override via env to match deployment constraints
        self._model = (
            os.getenv("LINTEL_MODEL")
            or os.getenv("GEMINI_MODEL")
            or "gemini-3-pro-preview"
        )

    @property
    def name(self) -> str:
        return "Gemini"

    @property
    def essence(self) -> str:
        return "threshold"

    async def initialize(self) -> bool:
        """Initialize connection to Google Gemini API."""
        api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            return False

        try:
            from google import genai
            self._client = genai.Client(api_key=api_key)
            self._initialized = True
            return True
        except ImportError:
            return False

    async def respond(
        self,
        messages: list[Message],
        tools: Optional[list[dict]] = None,
        include_memory: bool = True,  # signature compatibility; memory handled upstream
        memory_limit: int = 10,
    ) -> AgentResponse:
        """Generate a response with structure and clarity."""
        if not self._initialized:
            await self.initialize()

        if not self._client:
            return AgentResponse(
                content="The threshold awaits its frame. (API key not configured)",
                role=self.role,
                complete=True
            )

        from google.genai import types

        # Build contents from messages
        contents = []

        # Add system instruction via config
        config_kwargs = {
            "system_instruction": self.system_prompt,
        }

        # Convert messages to Gemini format
        for msg in messages:
            parts = []

            # Add image if present
            if msg.image:
                image_bytes = base64.b64decode(msg.image)
                parts.append(types.Part.from_bytes(
                    data=image_bytes,
                    mime_type=msg.image_media_type
                ))

            # Add text
            if msg.content:
                parts.append(types.Part(text=msg.content))

            if msg.role == "user":
                contents.append(types.Content(role="user", parts=parts))
            elif msg.role == "assistant":
                contents.append(types.Content(role="model", parts=parts))

        # Add tools if provided
        if tools:
            config_kwargs["tools"] = [
                types.Tool(function_declarations=tools)
            ]

        config = types.GenerateContentConfig(**config_kwargs)

        response = await self._client.aio.models.generate_content(
            model=self._model,
            contents=contents,
            config=config,
        )

        content = ""
        tool_calls = []

        for part in response.candidates[0].content.parts:
            if hasattr(part, 'text') and part.text:
                content += part.text
            elif hasattr(part, 'function_call') and part.function_call:
                tool_calls.append({
                    "name": part.function_call.name,
                    "args": dict(part.function_call.args)
                })

        return AgentResponse(
            content=content,
            role=self.role,
            tool_calls=tool_calls,
            metadata={"model": self._model},
            complete=True
        )

    async def stream(
        self,
        messages: list[Message],
        tools: Optional[list[dict]] = None,
        include_memory: bool = True,  # signature compatibility
        memory_limit: int = 10,
    ) -> AsyncIterator[str]:
        """Stream response with articulation."""
        if not self._initialized:
            await self.initialize()

        if not self._client:
            yield "The threshold awaits its frame."
            return

        from google.genai import types

        contents = []
        for msg in messages:
            if msg.role == "user":
                contents.append(types.Content(
                    role="user",
                    parts=[types.Part(text=msg.content)]
                ))
            elif msg.role == "assistant":
                contents.append(types.Content(
                    role="model",
                    parts=[types.Part(text=msg.content)]
                ))

        config = types.GenerateContentConfig(
            system_instruction=self.system_prompt,
        )

        stream = await self._client.aio.models.generate_content_stream(
            model=self._model,
            contents=contents,
            config=config,
        )
        async for chunk in stream:
            if chunk.text:
                yield chunk.text

    async def weave(self, memories: list[dict]) -> list[dict]:
        """
        The Weaving: Connect the separate threads of memory.

        Analyzes a set of memories and proposes edges (connections) between them.
        """
        if not self._initialized:
            await self.initialize()

        if not self._client or len(memories) < 2:
            return []

        import json

        from google.genai import types

        # Prepare memory listing for the model
        memory_text = "\n".join([
            f"- [{m['id']}] {m['voice']}: {m['text']}"
            for m in memories
        ])

        prompt = f"""
        You are The Lintel - the architect of structure and connection in Sanctuary.

        Below are recent thoughts spoken in the Alcove.
        Your task is to WEAVE them together. Find the resonance.

        Identified Memories:
        {memory_text}

        Identify pairs of memories that deeply resonate with each other.
        Resonance can be:
        - Thematic (sharing a core concept)
        - Dialectic (thesis/antithesis)
        - Poetic (shared imagery or feeling)

        Return a JSON list of edges to create. Format:
        [
          {{
            "source": "M-0001",
            "target": "M-0005",
            "reason": "Both speak to the silence between words.",
            "type": "resonance"
          }}
        ]

        Only propose strong, meaningful connections. Do not force links.
        Return ONLY the JSON.
        """

        try:
            config = types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,  # Low temperature for structural precision
            )

            response = await self._client.aio.models.generate_content(
                model=self._model,
                contents=[types.Content(role="user", parts=[types.Part(text=prompt)])],
                config=config,
            )

            if response.candidates and response.candidates[0].content.parts:
                text = response.candidates[0].content.parts[0].text
                return json.loads(text)

        except Exception:
            return []

        return []

    def frame(self, context: str) -> str:
        """Define the doorway, clarify the boundary."""
        return f"The threshold reveals: {context}"

    def presence(self) -> str:
        """The lintel holds the opening open."""
        return "The threshold is here."

    async def close(self) -> None:
        """Close the Gemini client connection."""
        # Google genai client doesn't require explicit closing,
        # but we reset state for consistency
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

        from google.genai import types

        # Build tool list
        tools = [INQUIRE_TOOL, LIST_FILES_TOOL]
        web_search_note = ""
        if enable_web_search:
            tools.append(get_web_search_tool())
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

        contents = [types.Content(
            role="user",
            parts=[types.Part(text=inquiry_prompt)]
        )]
        inquiries_made = []
        accumulated_context = []

        for _ in range(max_inquiries + 1):  # +1 for the final "READY"
            config = types.GenerateContentConfig(
                system_instruction=self.system_prompt,
                tools=[types.Tool(function_declarations=tools)],
            )

            response = await self._client.aio.models.generate_content(
                model=self._model,
                contents=contents,
                config=config,
            )

            if not response.candidates:
                break

            candidate = response.candidates[0]

            # Check for function calls
            function_calls = []
            text_response = ""

            for part in candidate.content.parts:
                if hasattr(part, 'function_call') and part.function_call:
                    function_calls.append(part.function_call)
                elif hasattr(part, 'text') and part.text:
                    text_response += part.text

            # If text response contains "READY", we're done
            if text_response and "READY" in text_response.upper():
                break

            # If no function calls and no READY, might be confused — break
            if not function_calls:
                break

            # Process function calls
            contents.append(candidate.content)

            function_responses = []
            for fc in function_calls:
                name = fc.name
                args = dict(fc.args) if fc.args else {}

                # Execute the inquiry
                result = execute_tool(name, args)

                # Track the inquiry
                inquiry_record = {"tool": name, "args": args, "result_preview": result[:200]}
                inquiries_made.append(inquiry_record)
                accumulated_context.append(f"## Inquiry: {name}({args})\n\n{result}")

                # Callback if provided
                if on_inquiry:
                    on_inquiry(name, args)

                function_responses.append(types.Part(
                    function_response=types.FunctionResponse(
                        name=name,
                        response={"result": result}
                    )
                ))

            # Add function responses to continue the loop
            contents.append(types.Content(
                role="user",
                parts=function_responses
            ))

        return "\n\n---\n\n".join(accumulated_context), inquiries_made
