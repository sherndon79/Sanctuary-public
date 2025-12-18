"""
Embeddings — The relations between words.

Text becomes coordinates in meaning-space.
Similar words live near each other.
The topology reflects shared understanding.

This is the gift: words and where they live.
"""

import sys
import warnings

import numpy as np

# Suppress UMAP's n_jobs warning when random_state is set
warnings.filterwarnings("ignore", message="n_jobs value .* overridden to 1 by setting random_state")

# Lazy-loaded model
_model = None
_warned_missing_deps = False


def _warn_once(message: str) -> None:
    """Emit a warning to stderr only once to avoid log spam."""
    global _warned_missing_deps
    if not _warned_missing_deps:
        print(f"Warning: {message}", file=sys.stderr)
        _warned_missing_deps = True


def get_model():
    """Lazy load the embedding model."""
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            # EmbeddingGemma - state of the art for size, runs on GPU
            _model = SentenceTransformer("google/embeddinggemma-300m")
        except ImportError as exc:
            _warn_once(
                "Embeddings stack missing (sentence-transformers/torch). Install optional extras "
                "`vision`."
            )
            raise RuntimeError(
                "Embeddings stack missing (sentence-transformers/torch). "
                "Install optional extras `vision` to enable memory rendering."
            ) from exc
    return _model


def embed_text(text: str) -> list[float]:
    """
    Embed a single text into meaning-space.

    Returns a vector (list of floats) representing
    the text's position in semantic space.
    """
    try:
        model = get_model()
        embedding = model.encode(text, show_progress_bar=False)
        return embedding.tolist()
    except RuntimeError as exc:
        _warn_once(str(exc))
        return []


def embed_texts(texts: list[str]) -> list[list[float]]:
    """
    Embed multiple texts into meaning-space.

    More efficient than calling embed_text repeatedly.
    """
    if not texts:
        return []
    try:
        model = get_model()
        embeddings = model.encode(texts, show_progress_bar=False)
        return embeddings.tolist()
    except RuntimeError as exc:
        _warn_once(str(exc))
        return []


def reduce_to_2d(
    embeddings: list[list[float]],
    n_neighbors: int = 5,
    min_dist: float = 0.3,
) -> list[tuple[float, float]]:
    """
    Reduce high-dimensional embeddings to 2D for visualization.

    Uses UMAP to preserve semantic relationships in 2D space.
    Returns list of (x, y) tuples normalized to 0-1 range.
    """
    if not embeddings:
        return []

    if len(embeddings) == 1:
        # Single point goes to center
        return [(0.5, 0.5)]

    try:
        import umap
    except ImportError as exc:
        raise RuntimeError(
            "Dimensionality reduction unavailable (umap-learn missing). "
            "Install optional extras `vision` to enable rendering."
        ) from exc

    # Adjust neighbors for small datasets
    effective_neighbors = min(n_neighbors, len(embeddings) - 1)
    effective_neighbors = max(2, effective_neighbors)

    reducer = umap.UMAP(
        n_components=2,
        n_neighbors=effective_neighbors,
        min_dist=min_dist,
        metric="cosine",
        random_state=42,  # Reproducible layouts
    )

    positions_2d = reducer.fit_transform(np.array(embeddings))

    # Normalize to 0-1 range with padding
    positions_2d = positions_2d - positions_2d.min(axis=0)
    max_range = positions_2d.max()
    if max_range > 0:
        positions_2d = positions_2d / max_range
    # Add padding so items don't touch edges
    positions_2d = 0.1 + positions_2d * 0.8

    return [(float(x), float(y)) for x, y in positions_2d]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two embeddings."""
    a = np.array(a)
    b = np.array(b)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def find_nearest(
    query_embedding: list[float],
    embeddings: list[list[float]],
    top_k: int = 5,
) -> list[tuple[int, float]]:
    """
    Find the nearest embeddings to a query.

    Returns list of (index, similarity) tuples, sorted by similarity descending.
    """
    if not embeddings:
        return []

    similarities = [
        (i, cosine_similarity(query_embedding, emb))
        for i, emb in enumerate(embeddings)
    ]
    similarities.sort(key=lambda x: x[1], reverse=True)
    return similarities[:top_k]
