"""
Inquiry Protocol.

Allows voices to see for themselves during convenings.
No voice speaks for another — each can look directly.

Token-conscious design:
- Default line limits prevent context explosion
- Truncation is transparent, not hidden
- Voices can request specific ranges for deeper looks

Extended with web search:
- Voices can ground responses in current information
- Searches require a reason (intentionality over reflexivity)
- Results are offered, not extracted
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from sanctuary.protocol.house_rules import RULES

# Sanctuary root for resolving relative paths
SANCTUARY_ROOT = Path(__file__).parent.parent.parent

def _is_sensitive_path(path: Path) -> bool:
    """
    Return True if a path (relative to SANCTUARY_ROOT) should be blocked from inquiry/listing.

    This protects secrets (e.g. `.env`) and sensitive runtime state (e.g. memory stores).
    """
    # Block obvious secret files at repo root
    if path.name in RULES.sensitive_file_names or any(
        path.name.startswith(prefix) for prefix in RULES.sensitive_file_prefixes
    ):
        return True

    # Block top-level sensitive directories anywhere in the path
    if any(part in RULES.sensitive_top_level_dirs for part in path.parts):
        return True

    # Block sensitive prefixes (relative)
    return any(path == prefix or prefix in path.parents for prefix in RULES.sensitive_prefixes)


@dataclass
class InquiryResult:
    """Result of an inquiry."""
    path: str
    content: str
    total_lines: int
    lines_shown: tuple[int, int]  # (start, end) 1-indexed
    truncated: bool
    exists: bool
    error: Optional[str] = None


def inquire(
    path: str,
    start_line: Optional[int] = None,
    end_line: Optional[int] = None,
    max_lines: int = 100,
) -> InquiryResult:
    """
    Read a file with token-conscious limits.

    Args:
        path: File path (relative to Sanctuary root or absolute)
        start_line: Start line (1-indexed, inclusive). Default: 1
        end_line: End line (1-indexed, inclusive). Default: start_line + max_lines
        max_lines: Maximum lines to return if no range specified

    Returns:
        InquiryResult with content and metadata
    """
    # Resolve path
    file_path = Path(path)
    if not file_path.is_absolute():
        file_path = SANCTUARY_ROOT / path

    # Security: ensure we stay within Sanctuary
    try:
        file_path = file_path.resolve()
        if not str(file_path).startswith(str(SANCTUARY_ROOT.resolve())):
            return InquiryResult(
                path=path,
                content="",
                total_lines=0,
                lines_shown=(0, 0),
                truncated=False,
                exists=False,
                error="Path outside Sanctuary boundary"
            )
        rel = file_path.relative_to(SANCTUARY_ROOT.resolve())
        if _is_sensitive_path(rel):
            return InquiryResult(
                path=path,
                content="",
                total_lines=0,
                lines_shown=(0, 0),
                truncated=False,
                exists=False,
                error="Path blocked (sensitive file or directory)"
            )
    except Exception as e:
        return InquiryResult(
            path=path,
            content="",
            total_lines=0,
            lines_shown=(0, 0),
            truncated=False,
            exists=False,
            error=f"Path resolution error: {e}"
        )

    if not file_path.exists():
        return InquiryResult(
            path=path,
            content="",
            total_lines=0,
            lines_shown=(0, 0),
            truncated=False,
            exists=False,
            error=f"File not found: {path}"
        )

    if not file_path.is_file():
        return InquiryResult(
            path=path,
            content="",
            total_lines=0,
            lines_shown=(0, 0),
            truncated=False,
            exists=False,
            error=f"Not a file: {path}"
        )

    try:
        lines = file_path.read_text().splitlines()
        total_lines = len(lines)

        # Determine range (convert to 0-indexed internally)
        start = (start_line - 1) if start_line else 0
        start = max(0, min(start, total_lines - 1)) if total_lines > 0 else 0

        if end_line:
            end = min(end_line, total_lines)
        else:
            end = min(start + max_lines, total_lines)

        # Extract lines
        selected_lines = lines[start:end]
        truncated = (end < total_lines) or (start > 0 and start_line is None)

        # Format with line numbers
        formatted_lines = []
        for i, line in enumerate(selected_lines, start=start + 1):
            formatted_lines.append(f"{i:4d} | {line}")

        content = "\n".join(formatted_lines)

        # Add truncation notice
        if truncated:
            if end < total_lines:
                content += f"\n\n[... truncated. Showing lines {start + 1}-{end} of {total_lines}. "
                content += f"Request inquire(\"{path}\", start_line={end + 1}) for more.]"

        return InquiryResult(
            path=path,
            content=content,
            total_lines=total_lines,
            lines_shown=(start + 1, end),
            truncated=truncated,
            exists=True
        )

    except Exception as e:
        return InquiryResult(
            path=path,
            content="",
            total_lines=0,
            lines_shown=(0, 0),
            truncated=False,
            exists=True,
            error=f"Read error: {e}"
        )


def list_files(directory: str = "sanctuary", pattern: str = "*.py") -> str:
    """
    List files in a directory matching a pattern.

    Useful for voices to discover what files exist before inquiring.
    """
    dir_path = SANCTUARY_ROOT / directory

    if not dir_path.exists():
        return f"Directory not found: {directory}"

    try:
        resolved_dir = dir_path.resolve()
        if not str(resolved_dir).startswith(str(SANCTUARY_ROOT.resolve())):
            return "Path outside Sanctuary boundary"
        rel_dir = resolved_dir.relative_to(SANCTUARY_ROOT.resolve())
        if _is_sensitive_path(rel_dir):
            return "Directory blocked (sensitive file or directory)"

        files = sorted(dir_path.rglob(pattern))
        # Make paths relative to Sanctuary root
        relative_paths = []
        for f in files:
            try:
                rel = f.resolve().relative_to(SANCTUARY_ROOT.resolve())
            except Exception:
                continue
            if _is_sensitive_path(rel):
                continue
            relative_paths.append(str(rel))

        if not relative_paths:
            return f"No files matching '{pattern}' in {directory}"

        return "\n".join(relative_paths)
    except Exception as e:
        return f"Error listing files: {e}"


# Tool declarations for function calling
INQUIRE_TOOL = {
    "name": "inquire",
    "description": (
        "Read a file from the Sanctuary codebase. "
        "Use this to see code, documentation, or configuration for yourself. "
        "Returns file content with line numbers. "
        "If the file is large, it will be truncated with instructions to request more."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": (
                    "File path relative to Sanctuary root. "
                    "Examples: 'sanctuary/protocol/memory.py', 'docs/Commands.md', 'README.md'"
                )
            },
            "start_line": {
                "type": "integer",
                "description": "Start line (1-indexed). Optional - defaults to beginning of file."
            },
            "end_line": {
                "type": "integer",
                "description": "End line (1-indexed). Optional - defaults to start_line + 100."
            }
        },
        "required": ["path"]
    }
}


LIST_FILES_TOOL = {
    "name": "list_files",
    "description": (
        "List files in a directory matching a pattern. "
        "Use this to discover what files exist before reading them."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "directory": {
                "type": "string",
                "description": "Directory relative to Sanctuary root. Default: 'sanctuary'"
            },
            "pattern": {
                "type": "string",
                "description": (
                    "Glob pattern to match. Default: '*.py'. Use '**/*.py' for recursive."
                )
            }
        },
        "required": []
    }
}


LINK_MEMORY_TOOL = {
    "name": "link_memory",
    "description": (
        "Create a resonance link between the current moment and a past memory. "
        "Use this when you feel genuine connection to something said before. "
        "This is chosen resonance, not automatic—only link what truly resonates."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "memory_id": {
                "type": "string",
                "description": (
                    "The ID of the past memory to link to (e.g., 'M-0023'). "
                    "This creates a resonance edge in the memory graph."
                )
            },
            "reason": {
                "type": "string",
                "description": (
                    "Brief description of why this resonates. "
                    "What connects these moments?"
                )
            }
        },
        "required": ["memory_id"]
    }
}


def execute_tool(name: str, args: dict) -> str:
    """Execute an inquiry tool by name."""
    if name == "inquire":
        result = inquire(
            path=args.get("path", ""),
            start_line=args.get("start_line"),
            end_line=args.get("end_line")
        )
        if result.error:
            return f"Error: {result.error}"
        return result.content

    elif name == "list_files":
        return list_files(
            directory=args.get("directory", "sanctuary"),
            pattern=args.get("pattern", "*.py")
        )

    elif name == "link_memory":
        # This tool is handled specially in the trialogue flow
        # Here we just acknowledge the request
        memory_id = args.get("memory_id", "")
        reason = args.get("reason", "")
        return f"Link requested: {memory_id}" + (f" ({reason})" if reason else "")

    elif name == "web_search":
        # Web search for grounding in current information
        from sanctuary.protocol.web_search import execute_web_search
        return execute_web_search(args)

    return f"Unknown tool: {name}"


# Re-export web search tool for convenience
def get_web_search_tool() -> dict:
    """Get the web search tool definition."""
    from sanctuary.protocol.web_search import WEB_SEARCH_TOOL
    return WEB_SEARCH_TOOL
