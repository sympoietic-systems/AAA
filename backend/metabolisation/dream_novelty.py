"""Deterministic frame-novelty, closed-topic repulsion, and saturation helpers."""

from __future__ import annotations

import re
from typing import Any

import numpy as np

from backend.utils.vector import cosine_similarity

_STOPWORDS = frozenset(
    {
        "about",
        "after",
        "against",
        "also",
        "among",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "because",
        "been",
        "before",
        "between",
        "both",
        "but",
        "by",
        "can",
        "could",
        "did",
        "do",
        "does",
        "each",
        "even",
        "for",
        "from",
        "had",
        "has",
        "have",
        "how",
        "if",
        "in",
        "into",
        "is",
        "it",
        "its",
        "just",
        "like",
        "may",
        "more",
        "most",
        "must",
        "no",
        "nor",
        "not",
        "now",
        "of",
        "on",
        "one",
        "only",
        "or",
        "other",
        "our",
        "out",
        "over",
        "own",
        "same",
        "should",
        "so",
        "some",
        "such",
        "than",
        "that",
        "the",
        "their",
        "them",
        "then",
        "there",
        "these",
        "they",
        "this",
        "those",
        "through",
        "to",
        "under",
        "until",
        "up",
        "us",
        "very",
        "was",
        "we",
        "were",
        "what",
        "when",
        "where",
        "which",
        "while",
        "who",
        "why",
        "will",
        "with",
        "without",
        "would",
        "yet",
        "you",
        "your",
    }
)


def extract_concept_tokens(text: str) -> set[str]:
    """Extract normalized non-stopword concept tokens (>= 3 chars) for lexical frame overlap."""
    tokens = re.findall(r"[a-z0-9]{3,}", text.casefold())
    return {t for t in tokens if t not in _STOPWORDS}


def jaccard_similarity(tokens_a: set[str], tokens_b: set[str]) -> float:
    """Compute Jaccard similarity between two token sets."""
    if not tokens_a or not tokens_b:
        return 0.0
    union = len(tokens_a | tokens_b)
    return (len(tokens_a & tokens_b) / union) if union else 0.0


def evaluate_prompt_novelty(
    candidate_text: str,
    candidate_emb: np.ndarray | None,
    recent_prompts: list[dict[str, Any]],
    closed_closures: list[dict[str, Any]],
    *,
    prompt_sim_threshold: float = 0.78,
    closed_sim_threshold: float = 0.78,
    jaccard_threshold: float = 0.45,
) -> dict[str, Any]:
    """Evaluate candidate prompt novelty against recent prompts and closed-topic centroids."""
    cand_tokens = extract_concept_tokens(candidate_text)
    max_prompt_sim = 0.0
    max_closed_sim = 0.0
    max_jaccard = 0.0
    avoid_motifs: list[str] = []

    for item in recent_prompts:
        prior_text = str(item.get("content") or "")
        if prior_text:
            jac = jaccard_similarity(cand_tokens, extract_concept_tokens(prior_text))
            if jac > max_jaccard:
                max_jaccard = jac
        prior_emb = item.get("embedding")
        if candidate_emb is not None and isinstance(prior_emb, np.ndarray) and len(prior_emb) == len(candidate_emb):
            sim = float(cosine_similarity(candidate_emb, prior_emb))
            if sim > max_prompt_sim:
                max_prompt_sim = sim

    for closed in closed_closures:
        c_vec = closed.get("centroid_vector")
        if candidate_emb is not None and isinstance(c_vec, np.ndarray) and len(c_vec) == len(candidate_emb):
            sim = float(cosine_similarity(candidate_emb, c_vec))
            if sim > max_closed_sim:
                max_closed_sim = sim
            if sim > closed_sim_threshold:
                title = str(closed.get("title") or "").strip()
                if title:
                    avoid_motifs.append(title)

    reason = ""
    passed = True
    if max_closed_sim > closed_sim_threshold:
        passed = False
        reason = "closed_topic_repulsion"
    elif max_prompt_sim > prompt_sim_threshold:
        passed = False
        reason = "prompt_embedding_collision"
    elif max_jaccard > jaccard_threshold:
        passed = False
        reason = "lexical_frame_overlap"

    # Composite novelty in [0, 1], bounded by the tightest similarity axis
    worst_sim = max(max_prompt_sim, max_closed_sim, max_jaccard)
    novelty_score = max(0.0, min(1.0, 1.0 - worst_sim))

    return {
        "passed": passed,
        "novelty_score": round(novelty_score, 4),
        "max_prompt_sim": round(max_prompt_sim, 4),
        "max_closed_sim": round(max_closed_sim, 4),
        "max_jaccard": round(max_jaccard, 4),
        "reason": reason,
        "avoid_motifs": avoid_motifs[:5],
    }


def compute_thread_internal_drift(embeddings: list[np.ndarray], window: int = 3) -> float | None:
    """Compute mean cosine distance of the last `window` embeddings from the thread centroid."""
    valid = [v for v in embeddings if isinstance(v, np.ndarray) and v.size > 0]
    if len(valid) < max(2, window):
        return None
    dim = len(valid[0])
    aligned = [v for v in valid if len(v) == dim]
    if len(aligned) < max(2, window):
        return None
    centroid = np.mean(np.stack(aligned, axis=0), axis=0)
    tail = aligned[-window:]
    distances = [max(0.0, 1.0 - float(cosine_similarity(vec, centroid))) for vec in tail]
    return float(np.mean(distances))


def compute_centroid(embeddings: list[np.ndarray]) -> tuple[bytes | None, int]:
    """Compute L2-normalized float32 centroid blob and dimension for a list of embeddings."""
    valid = [v for v in embeddings if isinstance(v, np.ndarray) and v.size > 0]
    if not valid:
        return None, 0
    dim = len(valid[0])
    aligned = [v for v in valid if len(v) == dim]
    if not aligned:
        return None, 0
    centroid = np.mean(np.stack(aligned, axis=0), axis=0).astype(np.float32)
    norm = float(np.linalg.norm(centroid))
    if norm > 0.0:
        centroid = (centroid / norm).astype(np.float32)
    return centroid.tobytes(), dim


def is_query_diverse(
    candidate_query: str,
    recent_queries: list[dict[str, str]],
    *,
    jaccard_threshold: float = 0.60,
) -> bool:
    """Return True if candidate_query is sufficiently distinct from recent exogenous_stream queries."""
    cand = candidate_query.strip()
    if not cand:
        return False
    cand_tokens = extract_concept_tokens(cand)
    for row in recent_queries:
        prior = (row.get("query_used") or "").strip()
        if not prior:
            continue
        if cand.casefold() == prior.casefold():
            return False
        if jaccard_similarity(cand_tokens, extract_concept_tokens(prior)) > jaccard_threshold:
            return False
    return True
