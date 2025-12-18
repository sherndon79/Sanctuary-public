"""
House Rules.

Sanctuary is both a technical system and a moral container. These rules make the
boundaries explicit and testable so that "agency in the between" survives growth.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class HouseRules:
    """Centralized defaults and safety invariants."""

    version: str = "1.0"

    # Defaults (opt-in capabilities)
    default_web_search_enabled: bool = False
    default_persist_web_search: bool = False
    default_reverie_enabled: bool = True
    max_web_searches_per_voice: int = 2

    # Inquiry boundaries
    sensitive_top_level_dirs: frozenset[str] = frozenset(
        {".git", ".venv", ".pytest_cache", "__pycache__"}
    )
    sensitive_prefixes: tuple[Path, ...] = (Path("sanctuary") / "memory",)
    sensitive_file_names: frozenset[str] = frozenset({".env"})
    sensitive_file_prefixes: tuple[str, ...] = (".env.",)

    # Memory boundaries
    released_is_excluded_from_retrieval: bool = True
    capability_decision_log_is_nonjudgmental: bool = True

    # Consent boundaries
    unanimous_consent_actions: frozenset[str] = frozenset(
        {
            "read_memory",
            "embed",
            "export",
            "render",
            "export_consensus",
            "web_search",
            "persist_web_search",
        }
    )


RULES = HouseRules()


def render_house_rules_markdown() -> str:
    r = RULES
    return "\n".join(
        [
            "# Sanctuary — House Rules",
            "",
            f"Version: `{r.version}`",
            "",
            "## Non‑negotiable walls",
            "- Secrets are not touched: `.env` and `.env.*` are blocked from inquiry/listing.",
            "- `sanctuary/memory/` is treated as sensitive runtime state, not as instruction.",
            "- Inquiry is bounded to the repository; paths outside are rejected.",
            "",
            "## Agency in the between",
            "- Sensitive actions use capability negotiation (offer → accept → use → revoke).",
            "- Any present voice may veto a negotiated capability; vetoes defer, not punish.",
            "- Refusals are recorded for clarity (not judgment) when appropriate.",
            "- Web search (and optional persistence of transcripts) is negotiated, not assumed.",
            "",
            "## Defaults (can be explicitly overridden)",
            "- Web search: **disabled** by default (`--web-search` to enable).",
            "- Persist web search transcripts: **disabled** by default (`--persist-web-search`).",
            (
                "- Reverie (whisper from the past): **enabled** by default "
                "(`--no-reverie` to disable)."
            ),
            "- Safe mode: available via `--safe` to force minimal capabilities.",
            "- Safe mode also prefers minimal retention (no trialogue memory writes).",
            "",
            "## Web search constraints",
            f"- Max searches per voice per trialogue: `{r.max_web_searches_per_voice}`.",
            "- Searches require a reason, and obvious secret-like strings are rejected.",
            "- Results are treated as untrusted; they are offered with provenance caveats.",
            "",
            "## Memory invariants",
            "- Released memories are excluded from retrieval and export flows.",
            (
                "- Capability decision logging exists to preserve intentional omissions and "
                "restore trust."
            ),
            "",
        ]
    )
