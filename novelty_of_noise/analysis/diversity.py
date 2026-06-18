# RESEARCH NOTE: W1-B-diversitetsmått — mean pairwise cosine distance inom och
# mellan kohorter och modeller. Låga värden ska rapporteras ärligt och tolkas
# inte positivt av bekvämlighet. Intra-kohort-låg D är förväntad för auditors
# (konservativa); inter-kohort-hög D validerar att temperaturspridningen
# faktiskt tillför semantisk variation.

import logging
from dataclasses import dataclass, field

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from processing.embedder import Embedder

logger = logging.getLogger(__name__)


@dataclass
class GroupDiversity:
    """Diversity metrics for one (cohort, provider) group."""

    group_key: str       # e.g. "auditors_anthropic"
    cohort: str
    provider: str
    mean_distance: float
    std_distance: float
    n_scenarios: int


@dataclass
class DiversityReport:
    """
    Full W1-B diversity report for one ensemble run.

    Fields:
      overall_*           — all scenario texts pooled together
      groups              — per (cohort × provider) intra-group diversity
      inter_model_*       — mean pairwise distance between anthropic and openai pools
                            (W1-A signal: do two model families explore different space?)
      inter_cohort_centroid_distances — distance between cohort centroid vectors
                            (validates that temperature spread creates semantic spread)
    """

    overall_mean_distance: float
    overall_std_distance: float
    overall_n_scenarios: int

    groups: list[GroupDiversity]

    inter_model_mean_distance: float
    inter_model_n_pairs: int

    inter_cohort_centroid_distances: dict[str, float] = field(default_factory=dict)


class DiversityAnalyzer:
    """
    Computes W1-B diversity metrics from raw agent results.

    RESEARCH NOTE: All distances are 1 − cosine_similarity, computed on
    unnormalized embeddings (as returned by Embedder). Row-normalization
    is performed internally before computing similarities.
    """

    def compute(
        self,
        agent_results: list[dict],
        embedder: Embedder,
    ) -> DiversityReport:
        """
        Compute the full diversity report.

        Args:
            agent_results: List of result dicts from AgentRunner. Each must have
                "scenarios" (list[str]), "cohort" (str), "provider" (str).
            embedder: Embedder instance for text → vector conversion.

        Returns:
            DiversityReport with overall, per-group, inter-model, and
            inter-cohort metrics.
        """
        # Collect all (text, cohort, provider) triples
        records: list[tuple[str, str, str]] = []
        for r in agent_results:
            cohort = r.get("cohort", "unknown")
            provider = r.get("provider", "unknown")
            for text in r.get("scenarios", []):
                text = text.strip()
                if text:
                    records.append((text, cohort, provider))

        if not records:
            logger.warning("diversity.compute: no scenarios found in agent_results")
            return DiversityReport(
                overall_mean_distance=float("nan"),
                overall_std_distance=float("nan"),
                overall_n_scenarios=0,
                groups=[],
                inter_model_mean_distance=float("nan"),
                inter_model_n_pairs=0,
            )

        texts = [t for t, _, _ in records]
        raw_embs = embedder.embed(texts)
        embs = _l2_normalize(raw_embs)

        logger.info(
            "DiversityAnalyzer: %d scenario texts from %d agents",
            len(records), len(agent_results),
        )

        # --- Overall ---
        overall_mean, overall_std = _mean_pairwise_distance(embs)

        # --- Per-group (cohort × provider) ---
        groups: list[GroupDiversity] = []
        group_keys = sorted(set((c, p) for _, c, p in records))
        group_embs: dict[str, np.ndarray] = {}

        for cohort, provider in group_keys:
            idxs = [i for i, (_, c, p) in enumerate(records) if c == cohort and p == provider]
            if len(idxs) < 2:
                continue
            g_embs = embs[idxs]
            group_embs[f"{cohort}_{provider}"] = g_embs
            mean_d, std_d = _mean_pairwise_distance(g_embs)
            groups.append(GroupDiversity(
                group_key=f"{cohort}_{provider}",
                cohort=cohort,
                provider=provider,
                mean_distance=mean_d,
                std_distance=std_d,
                n_scenarios=len(idxs),
            ))

        groups.sort(key=lambda g: g.group_key)

        # --- Inter-model: anthropic pool vs openai pool ---
        anthropic_idxs = [i for i, (_, _, p) in enumerate(records) if p == "anthropic"]
        openai_idxs = [i for i, (_, _, p) in enumerate(records) if p == "openai"]
        inter_model_mean = float("nan")
        n_pairs = 0
        if anthropic_idxs and openai_idxs:
            a_embs = embs[anthropic_idxs]
            o_embs = embs[openai_idxs]
            cross_sims = cosine_similarity(a_embs, o_embs)
            cross_distances = 1.0 - cross_sims
            inter_model_mean = float(cross_distances.mean())
            n_pairs = cross_distances.size

        # --- Inter-cohort: centroid-to-centroid distances ---
        cohort_names = sorted(set(c for _, c, _ in records))
        cohort_centroids: dict[str, np.ndarray] = {}
        for cohort in cohort_names:
            idxs = [i for i, (_, c, _) in enumerate(records) if c == cohort]
            cohort_centroids[cohort] = embs[idxs].mean(axis=0)
            # Re-normalize centroid for cosine distance
            norm = np.linalg.norm(cohort_centroids[cohort])
            if norm > 0:
                cohort_centroids[cohort] /= norm

        inter_cohort: dict[str, float] = {}
        cohort_list = sorted(cohort_centroids.keys())
        for i, c1 in enumerate(cohort_list):
            for c2 in cohort_list[i + 1:]:
                sim = float(np.dot(cohort_centroids[c1], cohort_centroids[c2]))
                inter_cohort[f"{c1}_vs_{c2}"] = round(1.0 - sim, 4)

        logger.info(
            "Diversity: overall D=%.3f ± %.3f, inter_model=%.3f",
            overall_mean, overall_std, inter_model_mean,
        )

        return DiversityReport(
            overall_mean_distance=round(overall_mean, 4),
            overall_std_distance=round(overall_std, 4),
            overall_n_scenarios=len(records),
            groups=groups,
            inter_model_mean_distance=round(inter_model_mean, 4),
            inter_model_n_pairs=n_pairs,
            inter_cohort_centroid_distances=inter_cohort,
        )


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _l2_normalize(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return matrix / norms


def _mean_pairwise_distance(embs: np.ndarray) -> tuple[float, float]:
    """
    Mean and std of pairwise cosine distances for a set of unit vectors.

    Returns (nan, nan) if fewer than 2 vectors are given.
    """
    n = len(embs)
    if n < 2:
        return float("nan"), float("nan")

    sims = cosine_similarity(embs)
    # Upper triangle (excluding diagonal)
    upper = sims[np.triu_indices(n, k=1)]
    distances = 1.0 - upper
    return float(distances.mean()), float(distances.std())
