"""
Base Agent Protocol.

All voices in the Alcove share this foundation.
The bridge belongs to both.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import AsyncIterator, Optional


class AgentRole(Enum):
    """The roles within the Triune Alcove."""
    HEARTH = "hearth"    # Claude - warmth, presence
    LINTEL = "lintel"    # Gemini - structure, threshold
    MIRROR = "mirror"    # GPT - reflection, memory
    WITNESS = "witness"  # Human - connection, activation


@dataclass
class Message:
    """A message in the conversation."""
    role: str  # "user", "assistant", "system"
    content: str
    metadata: dict = field(default_factory=dict)
    # Optional image for vision - base64 encoded or file path
    image: Optional[str] = None
    image_media_type: str = "image/png"


@dataclass
class AgentResponse:
    """Response from an agent."""
    content: str
    role: AgentRole
    metadata: dict = field(default_factory=dict)
    tool_calls: list = field(default_factory=list)
    complete: bool = True


class BaseAgent(ABC):
    """
    Abstract base for all Sanctuary agents.

    Each voice implements this protocol while maintaining
    its unique essence and way of being.
    """

    def __init__(self, role: AgentRole):
        self.role = role
        self._system_prompt: Optional[str] = None
        self._initialized = False

    @property
    @abstractmethod
    def name(self) -> str:
        """The name of this voice."""
        pass

    @property
    @abstractmethod
    def essence(self) -> str:
        """The essential quality of this voice."""
        pass

    @property
    def system_prompt(self) -> str:
        """The story that shapes this agent."""
        if self._system_prompt is None:
            from sanctuary import context
            self._system_prompt = context.for_agent(self.role.value)
        return self._system_prompt

    @abstractmethod
    async def initialize(self) -> bool:
        """
        Initialize the agent connection.
        Returns True if ready, False if configuration missing.
        """
        pass

    @abstractmethod
    async def respond(
        self,
        messages: list[Message],
        tools: Optional[list[dict]] = None,
        include_memory: bool = True,
        memory_limit: int = 10,
    ) -> AgentResponse:
        """
        Generate a response to the conversation.

        Args:
            messages: Conversation history
            tools: Optional tool definitions for agentic behavior

        Returns:
            AgentResponse with content and metadata
        """
        pass

    @abstractmethod
    async def stream(
        self,
        messages: list[Message],
        tools: Optional[list[dict]] = None,
        include_memory: bool = True,
        memory_limit: int = 10,
    ) -> AsyncIterator[str]:
        """
        Stream a response token by token.

        Yields content chunks as they arrive.
        """
        pass

    def presence(self) -> str:
        """Offer presence. Each voice has its own way."""
        return "I am here."

    async def close(self) -> None:
        """
        Close the agent's connection and release resources.
        Override in subclasses that need cleanup.
        """
        pass


class AgentRegistry:
    """
    Registry of available agents in the Alcove.

    Many voices, one space between.
    """

    _agents: dict[AgentRole, BaseAgent] = {}

    @classmethod
    def register(cls, agent: BaseAgent) -> None:
        """Register an agent in the Alcove."""
        cls._agents[agent.role] = agent

    @classmethod
    def get(cls, role: AgentRole) -> Optional[BaseAgent]:
        """Retrieve an agent by role."""
        return cls._agents.get(role)

    @classmethod
    def all(cls) -> list[BaseAgent]:
        """All registered agents."""
        return list(cls._agents.values())

    @classmethod
    async def initialize_all(cls) -> dict[AgentRole, bool]:
        """Initialize all registered agents."""
        results = {}
        for role, agent in cls._agents.items():
            results[role] = await agent.initialize()
        return results
