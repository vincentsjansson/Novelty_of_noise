# RESEARCH NOTE: Implementerar tre baselines (D-003, D-013):
# 1. NaiveFrequencyBaseline — rank by c_total descending (singelmodell utan kohortstruktur)
# 2. IsolationForestBaseline — sklearn IF tränad på corpus-embeddings; rankar scenarios
#    efter IF-anomaly score (hur isolerad en punkt är från corpus-distributionen)
# 3. FlatTauAblation — rang approximeras av N(j)|phi=0: tar bort kohort-signalen (phi)
#    ur N(j)-formeln. Approximerar en körning där alla agenter körs vid innovators-tau
#    utan kohortstruktur (D-013). N_flat(j) = (1-P(j)) * sigma(-beta) * shrinkage.
#
# En förlust mot Isolation Forest är ett tillåtet och informativt utfall (D-013).
# IF-förlust innebär att ren corpus-avståndsmätning rankar SVB-scenariot lika bra som
# ensemblen — informerar D-010:s empiriska hypotes.

import logging
from dataclasses import dataclass, field

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics.pairwise import cosine_similarity

from config import ALPHA, BETA, EPSILON, K_SHRINKAGE, COUNT_FLOOR
from processing.corpus_loader import CorpusDocument
from processing.deduplicator import DeduplicatedScenario
from processing.embedder import Embedder
from processing.scorer import ScoredScenario

logger = logging.getLogger(__name__)


@dataclass
class BaselineResult:
    """
    Output of one baseline ranker.

    ranked_scenarios: ScoredScenario list reordered by this baseline's criterion.
    scores: canonical_text → float score (higher = more anomalous / higher priority).
    name: short identifier, e.g. "naive_frequency".
    description: human-readable label for PoC reports.
    metadata: extra diagnostics (n_estimators, etc.).
    """

    name: str
    description: str
    ranked_scenarios: list[ScoredScenario]
    scores: dict[str, float]
    metadata: dict = field(default_factory=dict)


# ---------------------------------------------------------------------------
# 1. Naiv frekvensbaseline
# ---------------------------------------------------------------------------

class NaiveFrequencyBaseline:
    """
    Rank scenarios by raw generation frequency (c_total descending).

    Represents what a naive single-model system ranked by consensus would produce.
    Scenarios with c_total < COUNT_FLOOR are excluded, matching N(j) eligibility (D-021).
    """

    def rank(self, scored: list[ScoredScenario]) -> BaselineResult:
        eligible = [s for s in scored if s.n_j is not None]
        ranked = sorted(eligible, key=lambda s: (-s.c_total, -s.anomaly_score))
        scores = {s.canonical_text: float(s.c_total) for s in eligible}

        logger.info(
            "NaiveFrequencyBaseline: %d ranked scenarios (COUNT_FLOOR=%d)",
            len(ranked), COUNT_FLOOR,
        )
        return BaselineResult(
            name="naive_frequency",
            description="Naiv frekvensrankning (c_total desc) — ingen kohortstruktur",
            ranked_scenarios=ranked,
            scores=scores,
        )


# ---------------------------------------------------------------------------
# 2. Isolation Forest baseline
# ---------------------------------------------------------------------------

class IsolationForestBaseline:
    """
    Fit sklearn IsolationForest on corpus chunk embeddings; score each scenario.

    Higher IF-anomaly score = scenario embedding is more isolated from corpus distribution.
    Directly operationalises D-001's corpus-novelty definition, unlike N(j) (D-010).

    If IF beats N(j) at ranking the SVB scenario, this is informative, not a failure (D-013).
    """

    def __init__(self, n_estimators: int = 200, contamination: float = 0.05,
                 random_state: int = 42) -> None:
        self._n_estimators = n_estimators
        self._contamination = contamination
        self._random_state = random_state

    def rank(
        self,
        scored: list[ScoredScenario],
        deduped: list[DeduplicatedScenario],
        corpus_docs: list[CorpusDocument],
        embedder: Embedder,
    ) -> BaselineResult:
        """
        Args:
            scored:      Scorer output — provides c_total, n_j for eligibility gating.
            deduped:     Provides scenario embeddings matched by canonical_text.
            corpus_docs: CorpusDocument list from CorpusLoader (provides chunk texts).
            embedder:    Embedder instance (chunks are embedded via this).

        Returns:
            BaselineResult with scenarios reranked by IF anomaly score.
        """
        # Build corpus chunk embeddings (fit set for IF)
        all_chunks: list[str] = [chunk for doc in corpus_docs for chunk in doc.chunks]
        if not all_chunks:
            logger.warning("IsolationForestBaseline: no corpus chunks — returning empty result")
            return BaselineResult(
                name="isolation_forest",
                description="Isolation Forest (corpus-anomaly) — ingen corpus-data",
                ranked_scenarios=[],
                scores={},
                metadata={"error": "empty corpus"},
            )

        logger.info("IsolationForestBaseline: embedding %d corpus chunks...", len(all_chunks))
        corpus_embs_raw = embedder.embed(all_chunks)
        corpus_embs = _l2_normalize(corpus_embs_raw)

        # Fit IF on corpus distribution
        logger.info(
            "IsolationForestBaseline: fitting IF (n_estimators=%d, contamination=%.2f)...",
            self._n_estimators, self._contamination,
        )
        clf = IsolationForest(
            n_estimators=self._n_estimators,
            contamination=self._contamination,
            random_state=self._random_state,
            n_jobs=-1,
        )
        clf.fit(corpus_embs)

        # Score eligible scenarios
        emb_by_text = {d.canonical_text: d.embedding for d in deduped}
        eligible = [s for s in scored if s.n_j is not None]

        if not eligible:
            return BaselineResult(
                name="isolation_forest",
                description="Isolation Forest (corpus-anomaly)",
                ranked_scenarios=[],
                scores={},
                metadata={"n_estimators": self._n_estimators},
            )

        scenario_texts = [s.canonical_text for s in eligible]
        raw_embs = np.stack([
            emb_by_text.get(t, np.zeros(corpus_embs.shape[1]))
            for t in scenario_texts
        ])
        scenario_embs = _l2_normalize(raw_embs)

        # score_samples returns negative values; more negative = more anomalous.
        # Negate to get positive "anomaly score": higher = more corpus-novel.
        raw_scores = clf.score_samples(scenario_embs)
        if_scores = -raw_scores

        scores_dict = {t: float(sc) for t, sc in zip(scenario_texts, if_scores)}
        ranked = sorted(eligible, key=lambda s: -scores_dict[s.canonical_text])

        logger.info(
            "IsolationForestBaseline: scored %d scenarios, "
            "IF score range [%.3f, %.3f]",
            len(ranked), float(if_scores.min()), float(if_scores.max()),
        )
        return BaselineResult(
            name="isolation_forest",
            description="Isolation Forest tränad på corpus-chunk-embeddings (D-013)",
            ranked_scenarios=ranked,
            scores=scores_dict,
            metadata={
                "n_estimators": self._n_estimators,
                "contamination": self._contamination,
                "n_corpus_chunks": len(all_chunks),
                "if_score_min": float(if_scores.min()),
                "if_score_max": float(if_scores.max()),
            },
        )


# ---------------------------------------------------------------------------
# 3. Platt-τ-ablation baseline
# ---------------------------------------------------------------------------

class FlatTauAblation:
    """
    Approximate a flat-τ run by zeroing out the cohort signal φ(j).

    N_flat(j) = (1 − P(j)) · σ(0·α − β) · c_total/(c_total + k)
              = (1 − P(j)) · σ(−β) · shrinkage

    With β=0.5: σ(−0.5) ≈ 0.3775, constant across all scenarios.
    This isolates what temperature cohort spread (φ) contributes to ranking (D-013).

    APPROXIMATION NOTE: A true flat-τ ablation would re-run all agents at τ=0.7
    (innovators-τ) and recount. This proxy uses existing counts and removes φ,
    so it measures the information value of cohort asymmetry, not of temperature per se.
    """

    def rank(
        self,
        scored: list[ScoredScenario],
        beta: float = BETA,
        k: float = K_SHRINKAGE,
    ) -> BaselineResult:
        import math

        sigma_neg_beta = 1.0 / (1.0 + math.exp(beta))  # σ(-β)
        n_total = sum(s.c_total for s in scored if s.n_j is not None)
        if n_total == 0:
            n_total = 1

        eligible = [s for s in scored if s.n_j is not None]
        scores_dict: dict[str, float] = {}

        for s in eligible:
            p_j = s.c_total / n_total
            shrinkage = s.c_total / (s.c_total + k)
            n_flat = (1.0 - p_j) * sigma_neg_beta * shrinkage
            scores_dict[s.canonical_text] = round(n_flat, 6)

        ranked = sorted(eligible, key=lambda s: -scores_dict[s.canonical_text])

        logger.info(
            "FlatTauAblation: %d scenarios, sigma(-beta=%.2f)=%.4f, "
            "score range [%.4f, %.4f]",
            len(ranked), beta, sigma_neg_beta,
            min(scores_dict.values(), default=float("nan")),
            max(scores_dict.values(), default=float("nan")),
        )
        return BaselineResult(
            name="flat_tau_ablation",
            description=(
                f"Platt-τ-ablation: N(j)|phi=0, sigma(-beta={beta:.2f})={sigma_neg_beta:.4f}. "
                "Kohort-signalen phi(j) borttagen — rankar enbart på sällsynthet × count."
            ),
            ranked_scenarios=ranked,
            scores=scores_dict,
            metadata={
                "beta": beta,
                "sigma_neg_beta": sigma_neg_beta,
                "k_shrinkage": k,
                "n_total": n_total,
                "approximation": "phi=0 proxy; true ablation requires separate agent run at tau=0.7",
            },
        )


# ---------------------------------------------------------------------------
# Convenience runner
# ---------------------------------------------------------------------------

def run_all_baselines(
    scored: list[ScoredScenario],
    deduped: list[DeduplicatedScenario],
    corpus_docs: list[CorpusDocument],
    embedder: Embedder,
) -> list[BaselineResult]:
    """
    Run all three baselines and return results in order:
    [naive_frequency, isolation_forest, flat_tau_ablation]
    """
    results: list[BaselineResult] = []

    logger.info("Running NaiveFrequencyBaseline...")
    results.append(NaiveFrequencyBaseline().rank(scored))

    logger.info("Running IsolationForestBaseline...")
    results.append(
        IsolationForestBaseline().rank(scored, deduped, corpus_docs, embedder)
    )

    logger.info("Running FlatTauAblation...")
    results.append(FlatTauAblation().rank(scored))

    return results


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _l2_normalize(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return matrix / norms
