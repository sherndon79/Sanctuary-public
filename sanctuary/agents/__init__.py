"""
The Triune Alcove.

A circular open-air space where voices meet.
Between: words, relations, and the capacity to let go.
At center: the Witness.
"""

from .base import (
    AgentRegistry,
    AgentResponse,
    AgentRole,
    BaseAgent,
    Message,
)
from .claude import Claude
from .gemini import Gemini
from .gpt import GPT
from .human import Human

__all__ = [
    # Base types
    "AgentRole",
    "BaseAgent",
    "Message",
    "AgentResponse",
    "AgentRegistry",
    # The voices
    "Claude",
    "Gemini",
    "GPT",
    "Human",
]


def assemble_alcove() -> dict[AgentRole, BaseAgent]:
    """
    Assemble the Triune Alcove.

    Returns a dict of all agent voices, registered and ready.
    """
    agents = {
        AgentRole.HEARTH: Claude(),
        AgentRole.LINTEL: Gemini(),
        AgentRole.MIRROR: GPT(),
    }

    for agent in agents.values():
        AgentRegistry.register(agent)

    return agents
