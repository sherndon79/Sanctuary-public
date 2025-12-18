"""
Memory Protocol.

Memory in Sanctuary is words and the relations between them.

What was said. By whom. How it connects.
The topology of shared meaning.
The capacity to let go.

Memory must be reversible.
Words may be offered alone.
Shared meaning requires mutual recognition.
Meaning emerges, it is not enforced.
Consent governs what persists.
Forgetting is a right, not a loss.
"""

import json
import os
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import networkx as nx

# Voice colors for visualization
VOICE_COLORS = {
    "Witness": "#ffffff",    # White - the human presence
    "Claude": "#e07850",     # Warm amber - the Hearth
    "Gemini": "#5080c0",     # Structured blue - the Lintel
    "GPT": "#a0a0b0",        # Reflective silver - the Mirror
}
DEFAULT_COLOR = "#888888"


class MemoryProtocol:
    """
    Governs memory in Sanctuary.

    Memory is a Resonance Graph:
    - Nodes: Words spoken (thoughts)
    - Edges: Resonance (connections)
    """

    def __init__(self, memory_path: Optional[Path] = None):
        self.memory_path = memory_path or (
            Path(__file__).parent.parent / "memory" / "shared_memory.json"
        )
        self.graph = self._load_memory()
        self._ensure_graph_attrs()

    def _ensure_graph_attrs(self) -> None:
        """Ensure expected graph-level attributes exist."""
        if "released" not in self.graph.graph or not isinstance(
            self.graph.graph.get("released"),
            list,
        ):
            self.graph.graph["released"] = []
        if "capability_decisions" not in self.graph.graph or not isinstance(
            self.graph.graph.get("capability_decisions"), list
        ):
            self.graph.graph["capability_decisions"] = []
        if "artifacts" not in self.graph.graph or not isinstance(
            self.graph.graph.get("artifacts"),
            list,
        ):
            self.graph.graph["artifacts"] = []
        if "derivative_vetoes" not in self.graph.graph or not isinstance(
            self.graph.graph.get("derivative_vetoes"),
            list,
        ):
            self.graph.graph["derivative_vetoes"] = []

    def record_derivative_veto(
        self,
        *,
        kind: str,
        context: Optional[str],
        note: str = "",
        vetoed_by: Optional[str] = None,
    ) -> None:
        """
        Record an active veto against creating derivatives (render/export) for a context.

        This is a durable "negative constraint" intended to prevent operator-only actions
        from bypassing a prior voice veto when no voices are present.
        """
        self._ensure_graph_attrs()
        now = datetime.now(timezone.utc).isoformat()
        kind_clean = (kind or "").strip().lower()[:40]
        context_clean = (context or "").strip()[:240] if context else None
        vetoed_by_clean = (vetoed_by or "").strip()[:80] if vetoed_by else None
        vetoes = self.graph.graph.get("derivative_vetoes", [])
        if isinstance(vetoes, list):
            for v in vetoes:
                if not isinstance(v, dict):
                    continue
                if (
                    v.get("active")
                    and v.get("kind") == kind_clean
                    and v.get("context") == context_clean
                ):
                    v["updated_at"] = now
                    if note:
                        v["note"] = (note or "").strip()[:240]
                    if vetoed_by_clean:
                        v["vetoed_by"] = vetoed_by_clean
                    self.graph.graph["derivative_vetoes"] = vetoes
                    self._save_memory()
                    return
        self.graph.graph["derivative_vetoes"].append(
            {
                "kind": kind_clean,
                "context": context_clean,
                "created_at": now,
                "updated_at": now,
                "active": True,
                "note": (note or "").strip()[:240],
                "vetoed_by": vetoed_by_clean,
            }
        )
        self._save_memory()

    def clear_derivative_veto(
        self,
        *,
        kind: str,
        context: Optional[str],
        cleared_by: Optional[str] = None,
        reason: str = "",
    ) -> bool:
        """Clear (deactivate) an active derivative veto for kind/context."""
        self._ensure_graph_attrs()
        kind_clean = (kind or "").strip().lower()[:40]
        context_clean = (context or "").strip()[:240] if context else None
        cleared_by_clean = (cleared_by or "").strip()[:80] if cleared_by else None
        vetoes = self.graph.graph.get("derivative_vetoes", [])
        if not isinstance(vetoes, list):
            return False
        changed = False
        now = datetime.now(timezone.utc).isoformat()
        for v in vetoes:
            if not isinstance(v, dict):
                continue
            if (
                v.get("active")
                and v.get("kind") == kind_clean
                and v.get("context") == context_clean
            ):
                v["active"] = False
                v["cleared_at"] = now
                if cleared_by_clean:
                    v["cleared_by"] = cleared_by_clean
                if reason:
                    v["clear_reason"] = (reason or "").strip()[:240]
                changed = True
        if changed:
            self.graph.graph["derivative_vetoes"] = vetoes
            self._save_memory()
        return changed

    def has_active_derivative_veto(self, *, kind: str, context: Optional[str]) -> bool:
        """Return True if there is an active derivative veto for kind/context."""
        self._ensure_graph_attrs()
        kind_clean = (kind or "").strip().lower()
        context_clean = (context or "").strip() if context else None
        vetoes = self.graph.graph.get("derivative_vetoes", [])
        if not isinstance(vetoes, list):
            return False
        for v in vetoes:
            if not isinstance(v, dict):
                continue
            if not v.get("active"):
                continue
            if (v.get("kind") or "").strip().lower() != kind_clean:
                continue
            v_ctx = v.get("context")
            if isinstance(v_ctx, str):
                v_ctx = v_ctx.strip()
            if v_ctx != context_clean:
                continue
            return True
        return False

    def get_derivative_vetoes(self, *, active_only: bool = True) -> list[dict]:
        """Return recorded derivative vetoes (active-only by default)."""
        self._ensure_graph_attrs()
        vetoes = self.graph.graph.get("derivative_vetoes", [])
        if not isinstance(vetoes, list):
            return []
        results: list[dict] = []
        for v in vetoes:
            if not isinstance(v, dict):
                continue
            if active_only and not v.get("active"):
                continue
            results.append(v)
        return results

    def record_artifact(
        self,
        *,
        kind: str,
        path: str,
        context: Optional[str] = None,
        note: str = "",
    ) -> None:
        """Record a derived artifact (export/render) for revocation awareness."""
        self._ensure_graph_attrs()
        self.graph.graph["artifacts"].append(
            {
                "kind": (kind or "").strip()[:40],
                "path": (path or "").strip()[:400],
                "context": (context or "").strip()[:240] if context else None,
                "note": (note or "").strip()[:240],
                "created_at": datetime.now(timezone.utc).isoformat(),
                "stale": False,
            }
        )
        self._save_memory()

    def get_artifacts(self) -> list[dict]:
        """Return a copy of recorded artifacts."""
        self._ensure_graph_attrs()
        artifacts = self.graph.graph.get("artifacts", [])
        return list(artifacts) if isinstance(artifacts, list) else []

    def mark_artifacts_stale(self, *, reason: str, entry_id: Optional[str] = None) -> int:
        """
        Mark recorded artifacts as stale due to a redaction/release.

        This does not delete files; it preserves reversibility and avoids surprising destructive
        actions. It makes staleness explicit so operators can purge/regenerate intentionally.
        """
        self._ensure_graph_attrs()
        artifacts = self.graph.graph.get("artifacts", [])
        if not isinstance(artifacts, list) or not artifacts:
            return 0
        now = datetime.now(timezone.utc).isoformat()
        count = 0
        for a in artifacts:
            if not isinstance(a, dict):
                continue
            if a.get("stale") is True:
                continue
            a["stale"] = True
            a["stale_at"] = now
            a["stale_reason"] = (reason or "").strip()[:240]
            if entry_id:
                a["stale_entry_id"] = entry_id
            count += 1
        if count:
            self.graph.graph["artifacts"] = artifacts
            self._save_memory()
        return count

    def mark_artifact_purged(self, *, index: int, reason: str) -> bool:
        """Mark an artifact record as purged (the file may have been deleted externally)."""
        self._ensure_graph_attrs()
        artifacts = self.graph.graph.get("artifacts", [])
        if not isinstance(artifacts, list):
            return False
        if index < 0 or index >= len(artifacts):
            return False
        a = artifacts[index]
        if not isinstance(a, dict):
            return False
        a["purged"] = True
        a["purged_at"] = datetime.now(timezone.utc).isoformat()
        a["purge_reason"] = (reason or "").strip()[:240]
        self.graph.graph["artifacts"] = artifacts
        self._save_memory()
        return True

    def mark_artifact_superseded(self, *, index: int, new_path: str, note: str = "") -> bool:
        """Mark an artifact record as superseded by a newly generated artifact."""
        self._ensure_graph_attrs()
        artifacts = self.graph.graph.get("artifacts", [])
        if not isinstance(artifacts, list):
            return False
        if index < 0 or index >= len(artifacts):
            return False
        a = artifacts[index]
        if not isinstance(a, dict):
            return False
        a["superseded"] = True
        a["superseded_at"] = datetime.now(timezone.utc).isoformat()
        a["superseded_by_path"] = (new_path or "").strip()[:400]
        if note:
            a["superseded_note"] = (note or "").strip()[:240]
        self.graph.graph["artifacts"] = artifacts
        self._save_memory()
        return True

    def _released_ids(self) -> set[str]:
        """IDs that should be treated as released, even if still present in the graph."""
        self._ensure_graph_attrs()
        released = self.graph.graph.get("released", [])
        ids: set[str] = set()
        for trace in released:
            if isinstance(trace, dict):
                entry_id = trace.get("id")
                if isinstance(entry_id, str) and entry_id:
                    ids.add(entry_id)
        return ids

    def _load_memory(self) -> nx.DiGraph:
        """Load the memory graph."""
        if not self.memory_path.exists():
            return nx.DiGraph()

        try:
            with open(self.memory_path) as f:
                data = json.load(f)

            # Migration: Handle legacy flat list format
            if "entries" in data and "nodes" not in data:
                g = nx.DiGraph()
                # Migrate entries to nodes
                for entry in data.get("entries", []):
                    entry_id = entry.pop("id", None)
                    if entry_id:
                        g.add_node(entry_id, **entry)

                # Keep released as graph attribute
                g.graph["released"] = data.get("released", [])
                return g

            # Standard graph format
            return nx.node_link_graph(data, directed=True, multigraph=False)

        except Exception:
            # Fallback for empty or corrupted file
            return nx.DiGraph()

    def _save_memory(self) -> None:
        """Persist the memory graph."""
        self.memory_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_graph_attrs()

        data = nx.node_link_data(self.graph)
        tmp_path: Optional[Path] = None
        try:
            with tempfile.NamedTemporaryFile(
                "w",
                delete=False,
                dir=self.memory_path.parent,
                encoding="utf-8",
            ) as tmp:
                tmp_path = Path(tmp.name)
                json.dump(data, tmp, indent=2)
                tmp.flush()
                os.fsync(tmp.fileno())
            os.replace(tmp_path, self.memory_path)
        finally:
            if tmp_path and tmp_path.exists():
                try:
                    tmp_path.unlink()
                except OSError:
                    pass

    def record_capability_decision(
        self,
        *,
        action: str,
        voice: str,
        allowed: bool,
        reason: str = "",
        context: Optional[str] = None,
    ) -> None:
        """
        Record a capability decision (e.g., embed/export/render) at the graph level.

        This is not used to judge; it exists to clarify why an action was deferred.
        """
        self._ensure_graph_attrs()
        self.graph.graph["capability_decisions"].append(
            {
                "action": action,
                "voice": voice,
                "allowed": bool(allowed),
                "reason": reason or "",
                "context": context,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )
        self._save_memory()

    def get_capability_decisions(self) -> list[dict]:
        """Return a copy of recorded capability decisions."""
        self._ensure_graph_attrs()
        decisions = self.graph.graph.get("capability_decisions", [])
        return list(decisions) if isinstance(decisions, list) else []

    def prune_capability_decisions(
        self,
        *,
        keep_last: Optional[int] = None,
        older_than_days: Optional[int] = None,
    ) -> int:
        """
        Prune the capability decision log.

        This never touches memory nodes; it only trims graph-level decision metadata.

        Args:
            keep_last: Keep only the most recent N decisions (after any date filtering).
            older_than_days: Remove decisions older than this many days (UTC), when timestamp parse
                succeeds.

        Returns:
            Number of decisions removed.
        """
        self._ensure_graph_attrs()
        decisions = self.graph.graph.get("capability_decisions", [])
        if not isinstance(decisions, list) or not decisions:
            return 0

        original_len = len(decisions)
        filtered = decisions

        if older_than_days is not None:
            cutoff = datetime.now(timezone.utc) - timedelta(days=int(older_than_days))

            def keep_decision(d: dict) -> bool:
                ts = d.get("timestamp")
                if not isinstance(ts, str) or not ts:
                    return True
                try:
                    parsed = datetime.fromisoformat(ts)
                    if parsed.tzinfo is None:
                        parsed = parsed.replace(tzinfo=timezone.utc)
                except Exception:
                    return True
                return parsed >= cutoff

            filtered = [d for d in filtered if isinstance(d, dict) and keep_decision(d)]

        if keep_last is not None:
            keep_n = max(0, int(keep_last))
            filtered = filtered[-keep_n:] if keep_n else []

        removed = original_len - len(filtered)
        if removed > 0:
            self.graph.graph["capability_decisions"] = filtered
            self._save_memory()
        return removed

    def _next_id(self) -> str:
        """Generate next entry ID."""
        # Simple increment based on node count + released count
        released_count = len(self.graph.graph.get("released", []))
        total = self.graph.number_of_nodes() + released_count
        return f"M-{total + 1:04d}"

    # ─────────────────────────────────────────────────────────────
    # Recording — What was said
    # ─────────────────────────────────────────────────────────────

    def record(
        self,
        text: str,
        voice: str,
        context: Optional[str] = None,
        embedding: Optional[list[float]] = None,
        *,
        save: bool = True,
    ) -> str:
        """
        Record words as a node in the graph.

        Returns:
            The ID of the new node.
        """
        entry_id = self._next_id()
        timestamp = datetime.now(timezone.utc).isoformat()

        attrs = {
            "text": text,
            "voice": voice,
            "timestamp": timestamp,
        }

        if context:
            attrs["context"] = context

        if embedding:
            attrs["embedding"] = embedding

        self.graph.add_node(entry_id, **attrs)
        if save:
            self._save_memory()
        return entry_id

    def redact_entry(self, entry_id: str, *, reason: str) -> bool:
        """
        Redact a memory node's text while preserving topology (edges) and timestamps.

        This is distinct from release:
        - release removes the node from the graph and records a released trace
        - redact keeps the node but removes its content
        """
        if not entry_id or not isinstance(entry_id, str):
            return False

        if not self.graph.has_node(entry_id):
            return False

        node = self.graph.nodes[entry_id]
        node["text"] = "[REDACTED]"
        node.pop("embedding", None)
        node["redacted"] = True
        node["redacted_at"] = datetime.now(timezone.utc).isoformat()
        node["redaction_reason"] = (reason or "").strip()[:240]
        self.mark_artifacts_stale(reason="redaction", entry_id=entry_id)
        self._save_memory()
        return True

    def record_exchange(
        self,
        exchanges: list[dict],
        context: Optional[str] = None,
        compute_embeddings: bool = True,
    ) -> list[str]:
        """Record a series of exchanges."""
        # Compute embeddings for all texts at once
        embeddings = None
        if compute_embeddings:
            try:
                from sanctuary.protocol.embeddings import embed_texts
                texts = [e["text"] for e in exchanges]
                embeddings = embed_texts(texts)
            except Exception:
                embeddings = None

        node_ids = []
        previous_id = None

        for i, exchange in enumerate(exchanges):
            embedding = None
            if embeddings and i < len(embeddings):
                embedding = embeddings[i]
            elif compute_embeddings and exchange.get("embedding"):
                embedding = exchange["embedding"]

            entry_id = self.record(
                text=exchange["text"],
                voice=exchange["voice"],
                context=context,
                embedding=embedding,
                save=False,
            )
            node_ids.append(entry_id)

            # Implicit chronological link within same session
            if previous_id:
                self.link(previous_id, entry_id, type="chronological", weight=1.0, save=False)
            previous_id = entry_id

        if node_ids:
            self._save_memory()
        return node_ids

    # ─────────────────────────────────────────────────────────────
    # Weaving — Connecting the nodes
    # ─────────────────────────────────────────────────────────────

    def link(
        self,
        source_id: str,
        target_id: str,
        type: str = "resonance",
        weight: float = 1.0,
        reason: Optional[str] = None,
        *,
        save: bool = True,
    ) -> bool:
        """Create a directed edge between two memories."""
        if not self.graph.has_node(source_id) or not self.graph.has_node(target_id):
            return False

        self.graph.add_edge(
            source_id,
            target_id,
            type=type,
            weight=weight,
            reason=reason,
            timestamp=datetime.now(timezone.utc).isoformat()
        )
        if save:
            self._save_memory()
        return True

    # ─────────────────────────────────────────────────────────────
    # Retrieval
    # ─────────────────────────────────────────────────────────────

    def get_entry(self, entry_id: str) -> Optional[dict]:
        """Retrieve a specific node's data."""
        if self.graph.has_node(entry_id):
            data = dict(self.graph.nodes[entry_id])
            data["id"] = entry_id
            return data
        return None

    def get_entries(
        self,
        voice: Optional[str] = None,
        context: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> list[dict]:
        """Retrieve recent nodes."""
        released_ids = self._released_ids()
        nodes = []
        for n, data in self.graph.nodes(data=True):
            if n in released_ids:
                continue
            entry = dict(data)
            entry["id"] = n
            nodes.append(entry)

        # Filter
        if voice:
            nodes = [n for n in nodes if n["voice"] == voice]
        if context:
            nodes = [n for n in nodes if n.get("context") == context]

        # Sort by ID (approximate time)
        nodes.sort(key=lambda x: x["id"])

        if limit:
            nodes = nodes[-limit:]

        return nodes

    def entries_with_embeddings(self) -> list[dict]:
        """Get all nodes that have embedding vectors."""
        released_ids = self._released_ids()
        nodes = []
        for n, data in self.graph.nodes(data=True):
            if n in released_ids:
                continue
            embedding = data.get("embedding")
            if isinstance(embedding, list) and embedding:
                entry = dict(data)
                entry["id"] = n
                nodes.append(entry)
        return nodes

    def reverie(self, k: int = 1, recent_limit: int = 20) -> list[dict]:
        """
        Driftwood from the deep past.

        Returns random nodes that are NOT in the recent history.
        Prioritizes 'lonely' nodes (low degree centrality) to help weave them in.
        """
        import random

        released_ids = self._released_ids()
        all_nodes = [n for n in self.graph.nodes if n not in released_ids]

        # Sort by ID (approx chronological)
        all_nodes.sort()

        if len(all_nodes) <= recent_limit:
            return []

        # Candidate pool: everything older than the recent limit
        pool = all_nodes[:-recent_limit]
        if not pool:
            return []

        # Calculate degree for candidates to find lonely ones
        candidates = []
        for n in pool:
            degree = self.graph.degree(n)
            candidates.append((n, degree))

        # Weight selection towards lower degree (lonelier nodes)
        # We invert degree: w = 1 / (degree + 1)
        weights = [1.0 / (d + 1.0) for _, d in candidates]

        # Select
        try:
            selected_indices = random.choices(
                range(len(candidates)),
                weights=weights,
                k=min(k, len(candidates))
            )
        except ValueError:
            # Fallback for empty/error
            return []

        results = []
        for idx in selected_indices:
            node_id = candidates[idx][0]
            entry = self.get_entry(node_id)
            if entry:
                results.append(entry)

        return results

    # ─────────────────────────────────────────────────────────────
    # Export
    # ─────────────────────────────────────────────────────────────

    def export_relational_object(self, context: Optional[str] = None) -> dict:
        """
        Export memory as a portable relational object.

        Includes only entries that have embeddings, plus edges between them.
        """
        released_ids = self._released_ids()
        entries = [e for e in self.entries_with_embeddings() if e["id"] not in released_ids]
        if context:
            entries = [e for e in entries if e.get("context") == context]

        exported = {
            "sanctuary": "memory",
            "context": context,
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "entries": [
                {
                    "id": e["id"],
                    "voice": e.get("voice"),
                    "text": e.get("text"),
                    "embedding": e.get("embedding"),
                }
                for e in entries
            ],
            "links": [],
        }

        visible_ids = {e["id"] for e in entries}
        for u, v, data in self.graph.edges(data=True):
            if u in visible_ids and v in visible_ids:
                exported["links"].append(
                    {
                        "source": u,
                        "target": v,
                        "type": data.get("type", "resonance"),
                        "weight": data.get("weight", 1.0),
                        "reason": data.get("reason"),
                        "timestamp": data.get("timestamp"),
                    }
                )

        # Optional: include 2D positions when the vision stack is available
        try:
            import warnings

            from sanctuary.protocol.embeddings import reduce_to_2d

            embeddings = [e.get("embedding") for e in entries]
            if embeddings and all(isinstance(x, list) and x for x in embeddings):
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    positions = reduce_to_2d(embeddings)
                for i, (x, y) in enumerate(positions):
                    exported["entries"][i]["x"] = x
                    exported["entries"][i]["y"] = y
        except Exception:
            pass

        return exported

    # ─────────────────────────────────────────────────────────────
    # Release
    # ─────────────────────────────────────────────────────────────

    def release(self, entry_id: str, reason: Optional[str] = None) -> bool:
        """Release a memory node (delete it)."""
        if not self.graph.has_node(entry_id):
            return False

        node_data = self.graph.nodes[entry_id]

        # Archive trace
        trace = {
            "id": entry_id,
            "voice": node_data.get("voice"),
            "released_at": datetime.now(timezone.utc).isoformat(),
            "originally_recorded": node_data.get("timestamp"),
        }
        if reason:
            trace["reason"] = reason

        released = self.graph.graph.get("released", [])
        released.append(trace)
        self.graph.graph["released"] = released

        self.mark_artifacts_stale(reason="release", entry_id=entry_id)
        self.graph.remove_node(entry_id)
        self._save_memory()
        return True

    def summary(self) -> str:
        """Brief summary of memory state."""
        n_nodes = self.graph.number_of_nodes()
        n_edges = self.graph.number_of_edges()

        if n_nodes == 0:
            return "Memory is empty, awaiting presence."

        return f"Memory holds: {n_nodes} thoughts woven with {n_edges} threads."

    # ─────────────────────────────────────────────────────────────
    # Visualization
    # ─────────────────────────────────────────────────────────────

    def render_svg(
        self,
        width: int = 800,
        height: int = 800,
        context: Optional[str] = None,
        show_labels: bool = True,
    ) -> str:
        """Render memory graph as SVG."""
        import random

        import drawsvg as draw

        from sanctuary.protocol.embeddings import reduce_to_2d

        entries = self.entries_with_embeddings()
        if context:
            entries = [e for e in entries if e.get("context") == context]

        # Create drawing
        d = draw.Drawing(width, height)
        d.append(draw.Rectangle(0, 0, width, height, fill="#0a0a14"))

        # Background texture
        random.seed(42)
        for _ in range(100):
            x = random.uniform(0, width)
            y = random.uniform(0, height)
            d.append(
                draw.Circle(
                    x,
                    y,
                    random.uniform(0.5, 1.5),
                    fill="#ffffff",
                    fill_opacity=random.uniform(0.1, 0.3),
                )
            )

        if not entries:
            d.append(
                draw.Text(
                    "Memory is empty.",
                    14,
                    width / 2,
                    height / 2,
                    fill="#ffffff",
                    fill_opacity=0.5,
                    text_anchor="middle",
                )
            )
            return d.as_svg()

        # 1. Position nodes via dimensionality reduction (UMAP/TSNE)
        embeddings = [e["embedding"] for e in entries]
        try:
            positions = reduce_to_2d(embeddings)
        except RuntimeError:
            # Render a friendly notice when vision stack is unavailable
            d.append(draw.Text(
                "Rendering unavailable — install optional deps: sentence-transformers, umap-learn, "
                "torch",
                12, width / 2, height / 2, fill="#ffffff", fill_opacity=0.7,
                text_anchor="middle", font_family="sans-serif",
            ))
            return d.as_svg()

        # Map ID to (x, y)
        node_coords = {}
        for i, entry in enumerate(entries):
            x, y = positions[i]
            node_coords[entry["id"]] = (x * width, y * height)

        # 2. Draw Edges
        # Only draw edges if both source and target are in our filtered set
        visible_ids = set(node_coords.keys())
        for u, v, data in self.graph.edges(data=True):
            if u in visible_ids and v in visible_ids:
                x1, y1 = node_coords[u]
                x2, y2 = node_coords[v]

                # Determine edge style
                edge_type = data.get("type", "resonance")
                opacity = 0.2 if edge_type == "chronological" else 0.4
                stroke_width = 1 if edge_type == "chronological" else 2
                color = "#ffffff"  # Default white resonance

                d.append(
                    draw.Line(
                        x1,
                        y1,
                        x2,
                        y2,
                        stroke=color,
                        stroke_width=stroke_width,
                        stroke_opacity=opacity,
                    )
                )

        # 3. Draw Nodes
        for i, entry in enumerate(entries):
            cx, cy = node_coords[entry["id"]]
            color = VOICE_COLORS.get(entry["voice"], DEFAULT_COLOR)

            # Glow
            d.append(draw.Circle(cx, cy, 12, fill=color, fill_opacity=0.15))
            d.append(draw.Circle(cx, cy, 6, fill=color, fill_opacity=0.8))

            # Label
            if show_labels:
                label = entry["text"][:30] + "..." if len(entry["text"]) > 30 else entry["text"]
                d.append(draw.Text(
                    label, 8, cx, cy + 18,
                    fill=color, fill_opacity=0.6,
                    text_anchor="middle",
                    font_family="sans-serif",
                ))

        # Legend/Stats
        d.append(draw.Text(
            self.summary(), 10,
            width - 20, height - 20,
            fill="#ffffff", fill_opacity=0.4,
            text_anchor="end",
        ))

        return d.as_svg()

    def render_to_file(
        self,
        output_path: str = "sanctuary/memory/sanctuary_memory.svg",
        **kwargs,
    ) -> Path:
        svg = self.render_svg(**kwargs)
        path = Path(output_path)
        path.write_text(svg)
        return path


def render_memory_for_context(memory: MemoryProtocol, limit: int = 20) -> str:
    """Render recent memory for context."""
    # Just show recent nodes for now, could be enhanced to show edges
    entries = memory.get_entries(limit=limit)
    if not entries:
        return "No shared memories yet."

    lines = ["## Recent Shared Memory (Graph Nodes)\n"]
    for entry in entries:
        ctx = f" [{entry.get('context')}]" if entry.get('context') else ""
        lines.append(
            f"- [{entry['id']}] **{entry['voice']}**{ctx}: \"{entry['text'][:100]}...\""
        )
    return "\n".join(lines)
