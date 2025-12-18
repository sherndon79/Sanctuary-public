"""
Consent receipts.

Receipts are human-readable records of negotiated capabilities and effective settings.
They preserve intentional omissions (not judgment) and help restore trust.
"""

from __future__ import annotations

import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def write_consent_receipt(
    *,
    kind: str,
    title: str,
    context: str,
    decisions: list[dict],
    effective: dict,
    repo_root: Path | None = None,
) -> Path:
    """
    Write a human-readable receipt of what was requested, what was consented to, and what was
    actually enabled.

    Preferred location is `docs/receipts/`, with a fallback to `sanctuary/memory/receipts/` when
    docs/ is read-only (common in Docker bind mounts).
    """
    root = repo_root or Path(__file__).resolve().parent.parent.parent
    safe_title = re.sub(r"[^A-Za-z0-9._-]+", "_", (title or "").strip()).strip("_") or "session"
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%SZ")

    preferred_dir = root / "docs" / "receipts"
    fallback_dir = root / "sanctuary" / "memory" / "receipts"

    out_dir = preferred_dir
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        test = out_dir / ".write_test"
        test.write_text("ok")
        test.unlink(missing_ok=True)
    except Exception:
        out_dir = fallback_dir
        out_dir.mkdir(parents=True, exist_ok=True)

    out_path = out_dir / f"Receipt_{kind}_{ts}_{safe_title}.md"

    lines: list[str] = []
    lines.append(f"# Consent Receipt: {kind}")
    lines.append("")
    lines.append(f"- Timestamp (UTC): `{ts}`")
    lines.append(f"- Title: `{title.strip()}`")
    lines.append(f"- Context: `{context}`")
    lines.append("")
    lines.append("## Effective Settings")
    lines.append("")
    for k, v in sorted(effective.items(), key=lambda kv: kv[0]):
        lines.append(f"- `{k}`: `{v}`")
    lines.append("")
    lines.append("## Capability Decisions")
    lines.append("")
    if not decisions:
        lines.append("_No capability decisions recorded for this session._")
    else:
        for d in decisions:
            action = d.get("action", "unknown")
            voice = d.get("voice", "unknown")
            allowed = bool(d.get("allowed"))
            reason = (d.get("reason") or "").strip()
            mark = "yes" if allowed else "no"
            lines.append(f"- `{voice}` → `{action}`: **{mark}**")
            if reason:
                lines.append(f"  - {reason}")
    lines.append("")

    doc = "\n".join(lines)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            delete=False,
            dir=out_dir,
            encoding="utf-8",
        ) as tmp:
            tmp_path = Path(tmp.name)
            tmp.write(doc)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp_path, out_path)
    finally:
        if tmp_path and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass

    return out_path

