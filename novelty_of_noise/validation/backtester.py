# RESEARCH NOTE: Pre-registrerat backtesting-protokoll (D-006, experiment_protokoll_v3).
# Cutoff T = mars 2023. Baseline-korpus C = BCM-riskdokument publicerade före T (D-018).
#
# Påståendet som testas (D-024 Alt E reformulering):
#   Ensemblen genererar SVB-liknande scenarios som är relativt sällsynta i corpus-chunk-
#   fördelningen — de rankas högt i N(j)-listan och har max CosSim < theta_absens
#   mot korpusen, dvs. AnomalyScore > 1 - theta_absens (D-040).
#
# Mäter INTE om SVB-scenariot är frånvarande i korpusen (det är det inte, D-024).
# Mäter om ensemblen RANKAR det högt relativt till tre baselines (D-003, D-013).
#
# COVID/SVB-confound (D-006): modellerna känner utfallet. Påståendet är att ensemblen
# RANKAR SVB-scenario högt — inte att det kan genereras alls. En IF-vinst över N(j)
# är ett tillåtet och informativt utfall (D-013).
#
# relative_corpus_novelty (D-024): andelen corpus-chunks med lägre CosSim mot SVB-target
# än det bäst-matchande ensemblescenariot. Mäter relativ gleshet, inte binär absens.

import logging
from dataclasses import dataclass, field

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from config import THETA_MATCH, THETA_ABSENS
from processing.corpus_loader import CorpusDocument
from processing.deduplicator import DeduplicatedScenario
from processing.embedder import Embedder
from processing.scorer import ScoredScenario
from validation.baselines import BaselineResult, run_all_baselines
from validation.proxy_bundle import ProxyBundle, evaluate as proxy_evaluate

logger = logging.getLogger(__name__)

# SVB-target text (D-006) — samma som analysis/absens_verification.py
SVB_TARGET = (
    "Bank run caused by interest rate risk and duration mismatch in a financial "
    "institution's bond portfolio. Rising interest rates erode the mark-to-market "
    "value of long-duration government securities held as liquidity reserves. "
    "Concentrated depositor base initiates coordinated withdrawal, forcing asset "
    "liquidation at realized losses. Rapid deposit flight amplified by social "
    "media leads to institutional insolvency and regulatory takeover."
)


@dataclass
class BaselineComparison:
    """
    Head-to-head result: ensemble N(j) ranking vs one baseline (D-013).

    ensemble_rank: 1-based rank of best-matching scenario in N(j) list.
    baseline_rank: 1-based rank of same scenario in this baseline's list.
    ensemble_wins: ensemble_rank < baseline_rank (lower rank = higher up the list).
    """

    baseline_name: str
    baseline_description: str
    best_match_text: str         # canonical text of SVB-best-matching scenario
    ensemble_rank: int           # rank in N(j) list (1 = best)
    baseline_rank: int           # rank in this baseline's list
    ensemble_wins: bool          # ensemble_rank < baseline_rank
    best_match_sim: float        # CosSim(SVB_target, best_match)


@dataclass
class BacktestResult:
    """
    Full SVB backtesting result (D-006, D-024).

    Fields reflect the reformulated PoC claim (D-024 Alt E):
    - Relative corpus-novelty replaces binary absens.
    - Baseline comparisons measure whether N(j) outranks 3 alternatives.
    - proxy_bundle provides detailed discovery/ranking metrics.
    """

    # --- Target ---
    target_text: str

    # --- Discovery (proxy_bundle) ---
    proxy_bundle: ProxyBundle

    # --- Relative corpus-novelty (D-024 Alt E) ---
    # Fraction of corpus chunks with CosSim < CosSim(target, best_match).
    # 1.0 = best_match is more similar to target than ALL corpus chunks.
    # 0.0 = every corpus chunk is at least as similar as best_match.
    relative_corpus_novelty: float
    n_corpus_chunks_evaluated: int
    best_match_cosim: float      # CosSim(target, best_match_scenario)

    # --- Baseline comparisons (D-013) ---
    baseline_comparisons: list[BaselineComparison]
    baselines_beaten: int        # count of baselines where ensemble wins
    baselines_total: int

    # --- Baseline results (full ranking, for dashboard) ---
    baseline_results: list[BaselineResult] = field(default_factory=list)

    @property
    def ensemble_wins_majority(self) -> bool:
        """True if ensemble beats more than half of the baselines."""
        return self.baselines_beaten > self.baselines_total / 2


class Backtester:
    """
    Runs the pre-registered SVB backtesting protocol (D-006).

    Usage:
        bt = Backtester()
        result = bt.run(scored, deduped, corpus_docs, embedder)
    """

    def __init__(
        self,
        target_text: str = SVB_TARGET,
        theta_match: float = THETA_MATCH,
        theta_absens: float = THETA_ABSENS,
        proxy_k: int = 10,
    ) -> None:
        self._target = target_text
        self._theta_match = theta_match
        self._theta_absens = theta_absens
        self._proxy_k = proxy_k

    def run(
        self,
        scored: list[ScoredScenario],
        deduped: list[DeduplicatedScenario],
        corpus_docs: list[CorpusDocument],
        embedder: Embedder,
    ) -> BacktestResult:
        """
        Execute the full backtesting protocol.

        Steps:
        1. proxy_bundle — discovery + rank metrics for SVB target (D-010, D-022)
        2. run_all_baselines — three baseline rankings (D-003, D-013)
        3. relative_corpus_novelty — fraction of corpus chunks below best_match CosSim (D-024)
        4. build BacktestResult with head-to-head comparison per baseline

        Args:
            scored:      Scorer output (N(j) ranked).
            deduped:     Deduplicator output (provides embeddings).
            corpus_docs: CorpusLoader output (active corpus C per D-024).
            embedder:    Embedder instance.

        Returns:
            BacktestResult with all protocol metrics.
        """
        logger.info("Backtester.run — SVB target (64 chars): %s...", self._target[:64])

        # --- Step 1: proxy_bundle ---
        logger.info("Step 1: proxy_bundle evaluation...")
        pb = proxy_evaluate(
            scored=scored,
            deduped=deduped,
            target_text=self._target,
            embedder=embedder,
            k=self._proxy_k,
            theta_match=self._theta_match,
            theta_absens=self._theta_absens,
        )

        # --- Step 2: baselines ---
        logger.info("Step 2: running 3 baselines...")
        baseline_results = run_all_baselines(scored, deduped, corpus_docs, embedder)

        # --- Step 3: relative corpus-novelty (D-024 Alt E) ---
        logger.info("Step 3: computing relative corpus-novelty...")
        rel_novelty, n_corpus_chunks = self._relative_corpus_novelty(
            pb.best_match_sim, corpus_docs, embedder
        )

        # --- Step 4: baseline comparisons ---
        comparisons = self._compare_baselines(pb, baseline_results)
        baselines_beaten = sum(1 for c in comparisons if c.ensemble_wins)

        logger.info(
            "Backtester: match_found=%s, best_match_sim=%.3f, "
            "rel_novelty=%.3f (%d corpus chunks), "
            "ensemble beats %d/%d baselines",
            pb.match_found, pb.best_match_sim, rel_novelty, n_corpus_chunks,
            baselines_beaten, len(comparisons),
        )

        return BacktestResult(
            target_text=self._target,
            proxy_bundle=pb,
            relative_corpus_novelty=round(rel_novelty, 4),
            n_corpus_chunks_evaluated=n_corpus_chunks,
            best_match_cosim=pb.best_match_sim,
            baseline_comparisons=comparisons,
            baselines_beaten=baselines_beaten,
            baselines_total=len(comparisons),
            baseline_results=baseline_results,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _relative_corpus_novelty(
        self,
        best_match_cosim: float,
        corpus_docs: list[CorpusDocument],
        embedder: Embedder,
    ) -> tuple[float, int]:
        """
        Compute what fraction of corpus chunks have lower CosSim to SVB-target
        than the ensemble's best-matching scenario does.

        Returns (fraction, n_corpus_chunks).
        fraction close to 1.0 → scenario is more similar to target than almost all corpus.
        fraction close to 0.0 → corpus chunks are generally as similar as the ensemble got.
        """
        all_chunks = [chunk for doc in corpus_docs for chunk in doc.chunks]
        if not all_chunks:
            logger.warning("_relative_corpus_novelty: no corpus chunks")
            return float("nan"), 0

        target_raw = embedder.embed([self._target])[0]
        target_norm = target_raw / max(float(np.linalg.norm(target_raw)), 1e-12)
        target_norm_2d = target_norm.reshape(1, -1)

        corpus_raw = embedder.embed(all_chunks)
        corpus_norms = np.linalg.norm(corpus_raw, axis=1, keepdims=True)
        corpus_norms = np.where(corpus_norms == 0, 1.0, corpus_norms)
        corpus_embs = corpus_raw / corpus_norms

        corpus_sims = cosine_similarity(target_norm_2d, corpus_embs)[0]
        n_below = int(np.sum(corpus_sims < best_match_cosim))
        fraction = n_below / len(all_chunks) if all_chunks else float("nan")

        return fraction, len(all_chunks)

    def _compare_baselines(
        self,
        pb: ProxyBundle,
        baseline_results: list[BaselineResult],
    ) -> list[BaselineComparison]:
        """
        For each baseline, determine whether ensemble N(j) ranks best_match_text higher.

        ensemble_rank comes from proxy_bundle (rank in N(j) list).
        baseline_rank is looked up in each baseline's ranked_scenarios.
        """
        comparisons: list[BaselineComparison] = []
        best_text = pb.best_match_text
        ensemble_rank = pb.best_match_rank_n  # 0 = excluded

        for br in baseline_results:
            baseline_rank = 0
            for i, s in enumerate(br.ranked_scenarios, start=1):
                if s.canonical_text == best_text:
                    baseline_rank = i
                    break

            # 0 = not found / below COUNT_FLOOR; treat as worst possible rank
            eff_ensemble = ensemble_rank if ensemble_rank > 0 else len(br.ranked_scenarios) + 1
            eff_baseline = baseline_rank if baseline_rank > 0 else len(br.ranked_scenarios) + 1
            wins = eff_ensemble < eff_baseline

            comparisons.append(BaselineComparison(
                baseline_name=br.name,
                baseline_description=br.description,
                best_match_text=best_text,
                ensemble_rank=ensemble_rank,
                baseline_rank=baseline_rank,
                ensemble_wins=wins,
                best_match_sim=pb.best_match_sim,
            ))

            logger.info(
                "  vs %s: ensemble_rank=%d, baseline_rank=%d → %s",
                br.name, ensemble_rank, baseline_rank,
                "ENSEMBLE WINS" if wins else "baseline wins",
            )

        return comparisons


def format_backtest_summary(result: BacktestResult) -> str:
    """
    Return a concise multi-line string summary of BacktestResult for logging/CLI output.
    """
    lines = [
        "=" * 70,
        "  SVB BACKTESTING PROTOKOLL (D-006, D-024)",
        "=" * 70,
        f"  Target (64 chars): {result.target_text[:64]}...",
        "",
        f"  Discovery: CosSim={result.best_match_cosim:.4f}  "
        f"match_found={'JA' if result.proxy_bundle.match_found else 'NEJ'} "
        f"(theta_match={result.proxy_bundle.theta_match_used})",
        f"  Best match rank: N(j)={result.proxy_bundle.best_match_rank_n}  "
        f"AnomalyScore={result.proxy_bundle.best_match_rank_anom}",
        "",
        f"  Relativ corpus-novelty (D-024 Alt E): {result.relative_corpus_novelty:.4f} "
        f"({result.relative_corpus_novelty*100:.0f}% of {result.n_corpus_chunks_evaluated} corpus chunks "
        f"are less similar to SVB-target than best match)",
        "",
        f"  Corpus-novela i top-{result.proxy_bundle.k}: "
        f"{result.proxy_bundle.novel_count_at_k}/{result.proxy_bundle.k_evaluated} "
        f"({result.proxy_bundle.novel_fraction_at_k*100:.0f}%) "
        f"(max CosSim < theta_absens={result.proxy_bundle.theta_absens_used})",
        "",
        f"  Spearman rho N(j) vs AnomalyScore: {result.proxy_bundle.n_vs_anom_spearman_rho:.4f} "
        f"(p={result.proxy_bundle.n_vs_anom_spearman_p:.3f})",
        "",
        f"  Baseline-comparisons: ensemble slår {result.baselines_beaten}/{result.baselines_total}",
    ]

    for c in result.baseline_comparisons:
        outcome = "ENSEMBLE VINNER" if c.ensemble_wins else "baseline vinner"
        lines.append(
            f"    {c.baseline_name:<25} ensemble_rank={c.ensemble_rank}  "
            f"baseline_rank={c.baseline_rank}  -> {outcome}"
        )

    lines += ["=" * 70]
    return "\n".join(lines)
