# RESEARCH NOTE: Beräknar N(j) (ensemble-intern rankningssignal) OCH AnomalyScore
# (= 1 − max CosSim(e_j, C)) som separata kolumner. N(j) är INTE en
# operationalisering av AnomalyScore — korrelationen mellan dem är den empiriska
# hypotesen som backtestet prövar. D-010.
# Alla hyperparametrar låsta av D-021: α=5.0, β=0.5, ε=0.05, k=3, COUNT_FLOOR=2.

import logging
import math
from dataclasses import dataclass

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from config import ALPHA, BETA, EPSILON, K_SHRINKAGE, COUNT_FLOOR
from processing.deduplicator import DeduplicatedScenario

logger = logging.getLogger(__name__)


@dataclass
class ScoredScenario:
    """
    One deduplicated scenario with both ranking signals computed.

    n_j is None when the scenario is excluded by COUNT_FLOOR — it will not
    appear in the top-N ranking list but is retained for audit purposes.

    RESEARCH NOTE (D-010): n_j and anomaly_score measure different things.
    n_j = (1−P) · σ(α·φ−β) · shrinkage — ensemble-internal signal.
    anomaly_score = 1 − max CosSim(e_j, corpus) — corpus distance signal.
    Their correlation is the PoC hypothesis, not an axiom.
    """

    canonical_text: str
    c_total: int
    c_auditor: int
    c_innovator: int
    c_chaos: int
    p_j: float
    phi_j: float
    n_j: float | None        # None ↔ below COUNT_FLOOR (excluded from ranking)
    anomaly_score: float     # 1 − max CosSim(embedding, corpus)
    below_count_floor: bool


class Scorer:
    """
    Computes N(j) and AnomalyScore for each deduplicated scenario.

    Formula (D-010, D-011, hyperparameters locked D-021):
      P(j)            = c_total(j) / n_total_instances
      φ(j)            = (c_chaos(j) − c_auditor(j)) / (c_total(j) + ε)
      N(j)            = (1 − P(j)) · σ(α·φ(j) − β) · c_total(j) / (c_total(j) + k)
      AnomalyScore(j) = 1 − max_d CosSim(e_j, e_d)  for d in corpus C

    Embedder vectors are assumed unnormalized (as returned by Embedder.embed).
    Normalisation is performed here before computing cosine similarities.
    """

    def __init__(
        self,
        alpha: float = ALPHA,
        beta: float = BETA,
        epsilon: float = EPSILON,
        k: float = K_SHRINKAGE,
        count_floor: int = COUNT_FLOOR,
    ) -> None:
        """
        Args:
            alpha:       Logistic steepness. Default: config.ALPHA (D-021).
            beta:        Logistic threshold position. Default: config.BETA (D-021).
            epsilon:     Laplace shrinkage in φ denominator. Default: config.EPSILON (D-021).
            k:           Count shrinkage constant. Default: config.K_SHRINKAGE (D-021).
            count_floor: Minimum c_total for inclusion in ranking. Default: config.COUNT_FLOOR (D-021).
        """
        self._alpha = alpha
        self._beta = beta
        self._epsilon = epsilon
        self._k = k
        self._count_floor = count_floor

    def score(
        self,
        deduped: list[DeduplicatedScenario],
        corpus_embeddings: np.ndarray,
    ) -> list[ScoredScenario]:
        """
        Score all deduplicated scenarios.

        Args:
            deduped: Output of Deduplicator.deduplicate — one entry per cluster.
            corpus_embeddings: Pre-embedded corpus documents, shape (n_corpus, dim),
                unnormalized (as returned by Embedder.embed). The caller is
                responsible for loading and embedding the corpus before calling this.

        Returns:
            List of ScoredScenario sorted by n_j descending (None last, then by
            anomaly_score descending as secondary sort for excluded scenarios).
        """
        if not deduped:
            logger.warning("scorer.score called with empty deduped list")
            return []

        n_total = sum(s.c_total for s in deduped)
        logger.info(
            "Scoring %d scenario clusters, n_total_instances=%d, corpus=%d docs",
            len(deduped), n_total, len(corpus_embeddings),
        )

        # Normalise scenario embeddings for cosine similarity
        scenario_embs = np.stack([s.embedding for s in deduped])
        scenario_embs = _l2_normalize(scenario_embs)

        # Normalise corpus embeddings
        corpus_norm = _l2_normalize(corpus_embeddings)

        # Batch cosine similarities: (n_scenarios, n_corpus)
        sims = cosine_similarity(scenario_embs, corpus_norm)
        max_corpus_sims = sims.max(axis=1)  # shape (n_scenarios,)

        results: list[ScoredScenario] = []
        for i, s in enumerate(deduped):
            p_j = s.c_total / n_total
            phi_j = (s.c_chaos - s.c_auditor) / (s.c_total + self._epsilon)
            below_floor = s.c_total < self._count_floor

            if below_floor:
                n_j = None
            else:
                sigma = _logistic(self._alpha * phi_j - self._beta)
                shrinkage = s.c_total / (s.c_total + self._k)
                n_j = (1.0 - p_j) * sigma * shrinkage

            anomaly_score = 1.0 - float(max_corpus_sims[i])

            results.append(ScoredScenario(
                canonical_text=s.canonical_text,
                c_total=s.c_total,
                c_auditor=s.c_auditor,
                c_innovator=s.c_innovator,
                c_chaos=s.c_chaos,
                p_j=round(p_j, 6),
                phi_j=round(phi_j, 6),
                n_j=round(n_j, 6) if n_j is not None else None,
                anomaly_score=round(anomaly_score, 6),
                below_count_floor=below_floor,
            ))

        results.sort(key=_sort_key)
        logger.info(
            "Scoring complete: %d ranked, %d excluded by COUNT_FLOOR=%d",
            sum(1 for r in results if r.n_j is not None),
            sum(1 for r in results if r.n_j is None),
            self._count_floor,
        )
        return results

    def top_n(
        self,
        scored: list[ScoredScenario],
        n: int,
        exclude_below_floor: bool = True,
    ) -> list[ScoredScenario]:
        """
        Return the top-n scenarios by N(j).

        Args:
            scored: Output of score().
            n: Maximum number of scenarios to return.
            exclude_below_floor: If True (default), omit scenarios with n_j=None.

        Returns:
            Up to n ScoredScenario, sorted by n_j descending.
        """
        candidates = [r for r in scored if r.n_j is not None] if exclude_below_floor else scored
        return candidates[:n]


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _logistic(x: float) -> float:
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    e = math.exp(x)
    return e / (1.0 + e)


def _l2_normalize(matrix: np.ndarray) -> np.ndarray:
    """Row-wise L2 normalisation. Rows with zero norm are left as-is."""
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return matrix / norms


def _sort_key(r: ScoredScenario) -> tuple:
    """Sort: ranked (n_j not None) first descending, then excluded by anomaly_score descending."""
    if r.n_j is not None:
        return (0, -r.n_j, -r.anomaly_score)
    return (1, 0.0, -r.anomaly_score)
