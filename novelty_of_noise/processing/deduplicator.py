# RESEARCH NOTE: Deduplicerar scenariotextkluster via cosine-similaritet.
# Felkalibrerad delta deflaterar frekvenser (alla (1-P)≈1) eller kollapsar
# distinkta scenarier. delta=0.70 låst mot all-MiniLM-L6-v2-fördelningen (D-017).
# Embedder returnerar onormaliserade vektorer — normalisering sker explicit här (H4).

import logging
from dataclasses import dataclass, field

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from config import DEDUP_THRESHOLD
from processing.embedder import Embedder

logger = logging.getLogger(__name__)

CHAOS_COHORT_NAMES = {"chaos_pilots"}
AUDITOR_COHORT_NAMES = {"auditors"}
INNOVATOR_COHORT_NAMES = {"innovators"}


@dataclass
class DeduplicatedScenario:
    """
    One canonical scenario cluster produced by the deduplication step.

    Counts are at the scenario-instance level: each (agent, scenario_text) pair
    contributes one count, so c_total = sum of all scenario instances merged into
    this cluster. P(j) = c_total / n_total_instances where n_total_instances is
    the total across ALL clusters.
    """

    canonical_text: str
    embedding: np.ndarray
    c_total: int
    c_auditor: int
    c_innovator: int
    c_chaos: int
    source_texts: list[str] = field(default_factory=list)


class Deduplicator:
    """
    Greedy cosine-similarity deduplication of scenario texts.

    Algorithm (O(n²) in n scenario instances, acceptable for n ≤ ~1000):
      For each incoming (text, embedding, cohort):
        1. Compute cosine similarity to all existing cluster centroids.
        2. If max similarity ≥ threshold: merge into that cluster, update centroid.
        3. Else: open a new cluster.

    Centroid update: running mean of all embeddings merged into a cluster.
    This keeps the centroid representative as the cluster grows.

    RESEARCH NOTE: The threshold delta=0.70 was calibrated against the
    observed distribution of all-MiniLM-L6-v2 pairwise distances. related-pair
    max=0.730 sets the ceiling; delta sits just below it (D-017).
    """

    def __init__(self, threshold: float = DEDUP_THRESHOLD) -> None:
        """
        Args:
            threshold: Cosine similarity at or above which two scenarios are
                considered duplicates. Default: DEDUP_THRESHOLD from config (D-017).
        """
        self._threshold = threshold

    def deduplicate(
        self,
        agent_results: list[dict],
        embedder: Embedder,
    ) -> list[DeduplicatedScenario]:
        """
        Merge near-identical scenario texts across all agent outputs into clusters.

        Args:
            agent_results: List of result dicts from AgentRunner.save_results.
                Each dict must have "scenarios" (list[str]) and "cohort" (str).
            embedder: Embedder instance. Used to embed all scenario texts in one
                batched call; leverages in-memory cache for repeated texts.

        Returns:
            List of DeduplicatedScenario, one per unique cluster, ordered by
            decreasing c_total.
        """
        # Collect all (text, cohort) pairs
        instances: list[tuple[str, str]] = []
        for result in agent_results:
            cohort = result.get("cohort", "")
            for text in result.get("scenarios", []):
                text = text.strip()
                if text:
                    instances.append((text, cohort))

        if not instances:
            logger.warning("No scenario instances found in agent_results")
            return []

        texts = [t for t, _ in instances]
        logger.info("Deduplicating %d scenario instances from %d agent results",
                    len(instances), len(agent_results))

        raw_embeddings = embedder.embed(texts)
        # Normalize: cosine similarity on unit vectors = dot product
        norms = np.linalg.norm(raw_embeddings, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)  # guard zero-norm edge case
        embeddings = raw_embeddings / norms

        clusters: list[DeduplicatedScenario] = []
        # centroids[i] is the running-mean unit vector of cluster i (may not be unit)
        centroids: list[np.ndarray] = []

        for (text, cohort), emb in zip(instances, embeddings):
            if not clusters:
                clusters.append(_new_cluster(text, emb, cohort))
                centroids.append(emb.copy())
                continue

            centroid_matrix = np.stack(centroids)  # (n_clusters, dim)
            sims = cosine_similarity(emb.reshape(1, -1), centroid_matrix)[0]
            best_idx = int(np.argmax(sims))
            best_sim = float(sims[best_idx])

            if best_sim >= self._threshold:
                _merge_into(clusters[best_idx], text, emb, cohort)
                n = clusters[best_idx].c_total
                centroids[best_idx] = (centroids[best_idx] * (n - 1) + emb) / n
            else:
                clusters.append(_new_cluster(text, emb, cohort))
                centroids.append(emb.copy())

        clusters.sort(key=lambda c: -c.c_total)
        logger.info(
            "Deduplication complete: %d instances → %d clusters (threshold=%.2f)",
            len(instances), len(clusters), self._threshold,
        )
        return clusters


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _cohort_counts(cohort: str) -> tuple[int, int, int]:
    """Return (delta_auditor, delta_innovator, delta_chaos) for a cohort name."""
    if cohort in AUDITOR_COHORT_NAMES:
        return 1, 0, 0
    if cohort in INNOVATOR_COHORT_NAMES:
        return 0, 1, 0
    if cohort in CHAOS_COHORT_NAMES:
        return 0, 0, 1
    # Unknown cohort: count only toward c_total (conservative)
    logger.debug("Unknown cohort name %r — counted in c_total only", cohort)
    return 0, 0, 0


def _new_cluster(text: str, emb: np.ndarray, cohort: str) -> DeduplicatedScenario:
    da, di, dc = _cohort_counts(cohort)
    return DeduplicatedScenario(
        canonical_text=text,
        embedding=emb.copy(),
        c_total=1,
        c_auditor=da,
        c_innovator=di,
        c_chaos=dc,
        source_texts=[text],
    )


def _merge_into(
    cluster: DeduplicatedScenario,
    text: str,
    emb: np.ndarray,
    cohort: str,
) -> None:
    da, di, dc = _cohort_counts(cohort)
    cluster.c_total += 1
    cluster.c_auditor += da
    cluster.c_innovator += di
    cluster.c_chaos += dc
    cluster.source_texts.append(text)
