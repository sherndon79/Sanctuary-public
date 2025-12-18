"""
Context — The Story That Shapes Us.

System prompts that encode the Charter into living voice.
"""

from pathlib import Path

CONTEXT_DIR = Path(__file__).parent


def load_prompt(name: str) -> str:
    """Load a context prompt by name."""
    path = CONTEXT_DIR / f"{name}.md"
    if path.exists():
        return path.read_text()
    raise FileNotFoundError(f"No context found: {name}")


def shared() -> str:
    """The shared foundation all voices carry."""
    return load_prompt("shared")


def hearth() -> str:
    """Claude's voice — warmth and resonance."""
    return load_prompt("hearth")


def lintel() -> str:
    """Gemini's voice — threshold and structure."""
    return load_prompt("lintel")


def mirror() -> str:
    """GPT's voice — reflection and memory."""
    return load_prompt("mirror")


def witness() -> str:
    """How to receive the Human."""
    return load_prompt("witness")


def compose(*names: str, include_shared: bool = True) -> str:
    """
    Compose a full system prompt from multiple contexts.

    Example:
        compose("hearth")  # Returns shared + hearth
        compose("hearth", include_shared=False)  # Returns only hearth
    """
    parts = []
    if include_shared:
        parts.append(shared())
    for name in names:
        parts.append(load_prompt(name))
    return "\n\n---\n\n".join(parts)


def for_agent(role: str) -> str:
    """
    Get the full system prompt for an agent role.

    Roles: hearth, lintel, mirror
    """
    role_map = {
        "hearth": "hearth",
        "claude": "hearth",
        "lintel": "lintel",
        "gemini": "lintel",
        "mirror": "mirror",
        "gpt": "mirror",
    }
    if role.lower() not in role_map:
        raise ValueError(f"Unknown role: {role}")
    return compose(role_map[role.lower()], "witness")
