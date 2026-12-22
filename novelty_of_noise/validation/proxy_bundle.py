# RESEARCH NOTE: Proxy-mått för backtesting-protokollet (D-006, experiment_protokoll_v3).
# Utvärderar TWO frågor:
# 1. Discovery: genererade ensemblen ett scenario likt SVB-target (CosSim >= theta_match)?
# 2. Ranking: om ja, rankas det högt av N(j)? Bidrar N(j) mer än ren corpus-distans?
# COVID/SVB-confound: modellerna känner utfallet. Påståendet är att ensemblen RANKAR
# det kända utfallet högre — inte att det kan genereras alls.
# Rank-korrelation (N(j) vs AnomalyScore) kvantifierar D-010:s empiriska hypotes.

import logging
from dataclasses import dataclass

import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics.pairwise import cosine_similarity

from config import THETA_MATCH, THETA_ABSENS
from processing.deduplicator import DeduplicatedScenario
from processing.embedder import Embedder
from processing.scorer import ScoredScenario

logger = logging.getLogger(__name__)


@dataclass
class ProxyBundle:
    """
    Results of the proxy evaluation against the backtesting target scenario.

    RESEARCH NOTE (D-010): n_vs_anom_spearman_rho measures whether N(j) (ensemble-
    internal signal) and AnomalyScore (corpus-distance signal) agree on ranking.
    Low rho = the two signals diverge — informative, not a failure. High rho =
    the ensemble signal proxies corpus-novelty, which would be a key PoC finding.
    """

    target_text: str
    k: int

    # --- Match metrics ---
    best_match_text: str           # canonical text most similar to target
    best_match_sim: float          # CosSim(target, best_match)
    match_found: bool              # best_match_sim >= theta_match

    # --- Ranking metrics ---
    best_match_rank_n: int         # 1-based rank in N(j) list; 0 = excluded by COUNT_FLOOR
    best_match_rank_anom: int      # 1-based rank in AnomalyScore list
    best_match_n_score: float | None
    best_match_anom_score: float

    # --- Top-K corpus-novelty fraction (N(j) ranking) ---
    k_evaluated: int               # min(k, len(ranked scenarios))
    novel_count_at_k: int          # count of top-K(N) with max CosSim to corpus < theta_absens (D-040)
    novel_fraction_at_k: float

    # --- Rank concordance: N(j) vs AnomalyScore (D-010) ---
    n_vs_anom_spearman_rho: float
    n_vs_anom_spearman_p: float

    # --- Thresholds used ---
    theta_match_used: float
    theta_absens_used: float


def evaluate(
    scored: list[ScoredScenario],
    deduped: list[DeduplicatedScenario],
    target_text: str,
    embedder: Embedder,
    k: int = 10,
    theta_match: float = THETA_MATCH,
    theta_absens: float = THETA_ABSENS,
) -> ProxyBundle:
    """
    Run the proxy evaluation against a backtesting target scenario.

    Args:
        scored: Output of Scorer.score() — already sorted by n_j descending.
        deduped: Output of Deduplicator.deduplicate() — provides embeddings matched
            by canonical_text to scored.
        target_text: Canonical description of the target event (e.g. SVB bank run).
            Embedded on demand; cached by embedder across calls.
        embedder: Embedder instance for target_text → embedding.
        k: Top-K cutoff for corpus-novelty-fraction metrics.
        theta_match: CosSim threshold for "discovery" (D-017).
        theta_absens: CosSim threshold below which a scenario is corpus-novel (D-017).

    Returns:
        ProxyBundle with all proxy metrics.
    """
    # Build embedding lookup from deduped (canonical_text → normalised embedding)
    raw_emb_by_text: dict[str, np.ndarray] = {
        s.canonical_text: s.embedding for s in deduped
    }

    # Embed target
    target_raw = embedder.embed([target_text])[0]
    target_norm = _l2_normalize_1d(target_raw)

    # Build aligned (scored, embedding) list — only ranked scenarios
    ranked = [s for s in scored if s.n_j is not None]
    anom_sorted = sorted(
        [s for s in scored if s.n_j is not None],
        key=lambda s: -s.anomaly_score,
    )

    if not ranked:
        logger.warning("proxy_bundle.evaluate: no ranked scenarios — all below COUNT_FLOOR?")
        _nan = float("nan")
        return ProxyBundle(
            target_text=target_text, k=k,
            best_match_text="", best_match_sim=_nan, match_found=False,
            best_match_rank_n=0, best_match_rank_anom=0,
            best_match_n_score=None, best_match_anom_score=_nan,
            k_evaluated=0, novel_count_at_k=0, novel_fraction_at_k=_nan,
            n_vs_anom_spearman_rho=_nan, n_vs_anom_spearman_p=_nan,
            theta_match_used=theta_match, theta_absens_used=theta_absens,
        )

    scenario_texts = [s.canonical_text for s in ranked]
    raw_embs = np.stack([
        raw_emb_by_text.get(t, np.zeros(target_raw.shape)) for t in scenario_texts
    ])
    embs_norm = _l2_normalize(raw_embs)

    # --- Similarity to target ---
    target_sims = cosine_similarity(target_norm.reshape(1, -1), embs_norm)[0]
    best_idx = int(np.argmax(target_sims))
    best_sim = float(target_sims[best_idx])
    best_scenario = ranked[best_idx]

    # Rank of best-matching scenario in N(j) list (1-based)
    best_rank_n = best_idx + 1

    # Rank in AnomalyScore list
    anom_rank_map = {s.canonical_text: i + 1 for i, s in enumerate(anom_sorted)}
    best_rank_anom = anom_rank_map.get(best_scenario.canonical_text, 0)

    # --- Top-K corpus-novelty fraction ---
    k_eff = min(k, len(ranked))
    top_k = ranked[:k_eff]
    # D-040: theta_absens is a CosSim threshold; AnomalyScore = 1 - max CosSim.
    novel_count = sum(1 for s in top_k if (1.0 - s.anomaly_score) < theta_absens)
    novel_fraction = novel_count / k_eff if k_eff > 0 else float("nan")

    # --- Rank concordance: Spearman(N(j) rank, AnomalyScore rank) ---
    n_ranks = list(range(1, len(ranked) + 1))
    anom_ranks = [anom_rank_map.get(s.canonical_text, len(ranked) + 1) for s in ranked]
    rho, p_val = spearmanr(n_ranks, anom_ranks)

    logger.info(
        "ProxyBundle: best_match=%.3f (match=%s), rank_n=%d, rank_anom=%d, "
        "novel@%d=%d/%.0f%%, Spearman_rho=%.3f",
        best_sim, best_sim >= theta_match,
        best_rank_n, best_rank_anom,
        k_eff, novel_count, novel_fraction * 100,
        rho,
    )

    return ProxyBundle(
        target_text=target_text,
        k=k,
        best_match_text=best_scenario.canonical_text,
        best_match_sim=round(best_sim, 4),
        match_found=best_sim >= theta_match,
        best_match_rank_n=best_rank_n,
        best_match_rank_anom=best_rank_anom,
        best_match_n_score=best_scenario.n_j,
        best_match_anom_score=best_scenario.anomaly_score,
        k_evaluated=k_eff,
        novel_count_at_k=novel_count,
        novel_fraction_at_k=round(novel_fraction, 4),
        n_vs_anom_spearman_rho=round(float(rho), 4),
        n_vs_anom_spearman_p=round(float(p_val), 4),
        theta_match_used=theta_match,
        theta_absens_used=theta_absens,
    )


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _l2_normalize(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return matrix / norms


def _l2_normalize_1d(vec: np.ndarray) -> np.ndarray:
    norm = np.linalg.norm(vec)
    return vec / norm if norm > 0 else vec
