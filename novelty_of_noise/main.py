# RESEARCH NOTE: Entry point for all ensemble runs and calibration steps.
# TEST_PROMPT loaded exclusively from config — one prompt, one source (D-014).
# Ablation flag runs all agents at innovators-tau with no cohort structure,
# isolating the contribution of temperature spread (PoC question 1, D-013).
# Full pipeline: ensemble → deduplication → scoring → diversity → backtesting
# → UMAP → dashboard. --pipeline-from reuses saved raw JSON (no new API calls).

import argparse
import asyncio
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from agents.runner import AgentRunner, TemperatureCohort, build_cohorts_from_config
from config import (
    AGENTS_PER_COHORT_PER_MODEL,
    CORPUS_DIR,
    MODELS,
    RAW_OUTPUT_DIR,
    RESULTS_DIR,
    TAU_SWEEP,
    TEMPERATURE_COHORTS,
    TEST_PROMPT,
    ENTROPY_SAMPLES_PER_TAU,
    THETA_ABSENS,
    THETA_MATCH,
)

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s -- %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Dry-run output
# ---------------------------------------------------------------------------

def print_dry_run(ablation: bool = False) -> None:
    """Print full configuration and agent assignment without making API calls."""
    total_per_model = sum(AGENTS_PER_COHORT_PER_MODEL.values())
    total_calls = total_per_model * len(MODELS)

    print("\n" + "=" * 68)
    print("DRY RUN — Embracing the Novelty of Noise")
    print("=" * 68)

    print("\nTEMPERATURE_COHORTS (tau values LOCKED, D-019):")
    for name, cfg in TEMPERATURE_COHORTS.items():
        n = AGENTS_PER_COHORT_PER_MODEL[name]
        per_provider = cfg.get("tau_per_provider", {})
        if per_provider:
            # Asymmetric cohort: show per-model tau (Chaos Pilots, D-019/D-020)
            tau_parts = "  ".join(
                f"{m['provider']}:tau={per_provider.get(m['provider'], cfg['tau']):.1f}"
                for m in MODELS
            )
            tau_str = f"[{tau_parts}]"
        else:
            tau_str = f"tau={cfg['tau']:.1f}"
        print(
            f"  {name:<14} {tau_str:<42}  weight={cfg['weight']:.2f}"
            f"  agents/model={n}  total={n * len(MODELS)}"
        )

    print(f"\nMODELS ({len(MODELS)}):")
    for m in MODELS:
        print(f"  {m['provider']:<12} {m['model']}")

    print(f"\nAgent calls:")
    print(f"  Per model:  {total_per_model}")
    print(f"  Total:      {total_calls}  ({total_per_model} x {len(MODELS)} models)")

    if ablation:
        innovators_tau = TEMPERATURE_COHORTS["innovators"]["tau"]
        print(f"\nABLATION MODE (D-013):")
        print(f"  All {total_calls} agents at flat tau={innovators_tau} (innovators-tau)")
        print(f"  No cohort structure — isolates contribution of temperature spread")
    else:
        print(f"\nTEST_PROMPT (D-014):")
        print(f"  {TEST_PROMPT[:80]}...")

    # Corpus status
    from processing.corpus_loader import DOCUMENT_REGISTRY
    active = [k for k, v in DOCUMENT_REGISTRY.items() if not v.get("excluded")]
    excluded = [k for k, v in DOCUMENT_REGISTRY.items() if v.get("excluded")]
    provisional = [k for k in active if DOCUMENT_REGISTRY[k].get("provisional")]
    print(f"\nCORPUS C ({len(active)} active, {len(excluded)} excluded — D-018/D-024):")
    print(f"  Active: {len(active)} documents  |  Provisional: {len(provisional)}  |  Excluded: {len(excluded)}")
    for k in excluded:
        print(f"  EXCLUDED: {DOCUMENT_REGISTRY[k]['display_name'][:55]}  [{DOCUMENT_REGISTRY[k].get('excluded_reason', '')}]")

    from validation.backtester import SVB_TARGET
    print(f"\nBACKTEST TARGET — SVB (D-006, D-024):")
    print(f"  {SVB_TARGET[:80]}...")
    print(f"  theta_match={THETA_MATCH}  theta_absens={THETA_ABSENS}")

    print(f"\nOutput:")
    print(f"  Raw results:  {RAW_OUTPUT_DIR}")
    print(f"  Dashboard:    {RESULTS_DIR}dashboard_<run_id>.html")
    print(f"  Backtest:     {RESULTS_DIR}backtest_<run_id>.json")
    print("=" * 68)
    print("Run without --dry-run to execute.\n")


# ---------------------------------------------------------------------------
# Full processing pipeline
# ---------------------------------------------------------------------------

async def run_pipeline(raw_results: list[dict], run_id: str) -> None:
    """
    Process raw agent results through the full downstream pipeline:
    deduplication → scoring → diversity → backtesting → UMAP → dashboard.

    Saves:
      data/results/backtest_<run_id>.json  — BacktestResult fields (serialisable subset)
      data/results/dashboard_<run_id>.html — self-contained HTML report

    Args:
        raw_results: Output of AgentRunner.run_ensemble() — list of result dicts.
        run_id:      Timestamp string used in output filenames.
    """
    from analysis.diversity import DiversityAnalyzer
    from processing.corpus_loader import CorpusLoader
    from processing.deduplicator import Deduplicator
    from processing.embedder import Embedder
    from processing.scorer import Scorer
    from validation.backtester import Backtester, format_backtest_summary
    from viz.dashboard import generate_html_report
    from viz.umap_plot import build_umap_figure

    logger.info("=== PIPELINE START (run_id=%s) ===", run_id)

    embedder = Embedder()

    # Corpus
    logger.info("Loading corpus documents...")
    loader = CorpusLoader()
    corpus_docs = loader.load()
    if not corpus_docs:
        logger.error("No corpus documents loaded — check CORPUS_DIR and data/corpus/")
        return
    corpus_embs, corpus_labels = loader.get_embeddings(corpus_docs, embedder)
    logger.info("Corpus: %d docs, %d chunks, embedding shape %s",
                len(corpus_docs), len(corpus_labels), corpus_embs.shape)

    # Deduplication
    logger.info("Deduplicating scenarios...")
    deduped = Deduplicator().deduplicate(raw_results, embedder)
    logger.info("Deduplication: %d clusters from %d agent results",
                len(deduped), len(raw_results))

    # Scoring (N(j) + AnomalyScore)
    logger.info("Scoring scenarios...")
    scored = Scorer().score(deduped, corpus_embs)
    ranked_count = sum(1 for s in scored if s.n_j is not None)
    logger.info("Scoring: %d scenarios, %d ranked (above COUNT_FLOOR)", len(scored), ranked_count)

    # Diversity
    logger.info("Computing diversity metrics...")
    diversity_report = DiversityAnalyzer().compute(raw_results, embedder)

    # Backtesting
    logger.info("Running SVB backtesting protocol (D-006, D-024)...")
    backtest_result = Backtester().run(scored, deduped, corpus_docs, embedder)
    print(format_backtest_summary(backtest_result))

    # Save backtest summary JSON
    Path(RESULTS_DIR).mkdir(parents=True, exist_ok=True)
    bt_path = str(Path(RESULTS_DIR) / f"backtest_{run_id}.json")
    _save_backtest_json(backtest_result, bt_path)
    logger.info("Backtest result → %s", bt_path)

    # UMAP
    logger.info("Building UMAP figure...")
    try:
        umap_fig = build_umap_figure(deduped, scored, corpus_embs, corpus_labels)
    except Exception as exc:
        logger.warning("UMAP failed (%s) — dashboard will show placeholder", exc)
        umap_fig = None

    # Dashboard
    dashboard_path = str(Path(RESULTS_DIR) / f"dashboard_{run_id}.html")
    logger.info("Generating dashboard → %s", dashboard_path)
    generate_html_report(
        scored=scored,
        diversity_report=diversity_report,
        umap_fig=umap_fig,
        proxy_bundle=backtest_result.proxy_bundle,
        output_path=dashboard_path,
    )

    logger.info("=== PIPELINE COMPLETE ===")
    logger.info("Dashboard: %s", dashboard_path)
    logger.info("Backtest:  %s", bt_path)


def _save_backtest_json(result, path: str) -> None:
    """Serialise BacktestResult fields to JSON (excludes non-JSON objects like figures)."""
    pb = result.proxy_bundle
    data = {
        "target_text": result.target_text,
        "relative_corpus_novelty": result.relative_corpus_novelty,
        "n_corpus_chunks_evaluated": result.n_corpus_chunks_evaluated,
        "best_match_cosim": result.best_match_cosim,
        "baselines_beaten": result.baselines_beaten,
        "baselines_total": result.baselines_total,
        "ensemble_wins_majority": result.ensemble_wins_majority,
        "proxy_bundle": {
            "best_match_text":       pb.best_match_text,
            "best_match_sim":        pb.best_match_sim,
            "match_found":           pb.match_found,
            "best_match_rank_n":     pb.best_match_rank_n,
            "best_match_rank_anom":  pb.best_match_rank_anom,
            "best_match_n_score":    pb.best_match_n_score,
            "best_match_anom_score": pb.best_match_anom_score,
            "k_evaluated":           pb.k_evaluated,
            "novel_count_at_k":      pb.novel_count_at_k,
            "novel_fraction_at_k":   pb.novel_fraction_at_k,
            "n_vs_anom_spearman_rho": pb.n_vs_anom_spearman_rho,
            "n_vs_anom_spearman_p":   pb.n_vs_anom_spearman_p,
            "theta_match_used":      pb.theta_match_used,
            "theta_absens_used":     pb.theta_absens_used,
        },
        "baseline_comparisons": [
            {
                "baseline_name":      c.baseline_name,
                "ensemble_rank":      c.ensemble_rank,
                "baseline_rank":      c.baseline_rank,
                "ensemble_wins":      c.ensemble_wins,
                "best_match_sim":     c.best_match_sim,
            }
            for c in result.baseline_comparisons
        ],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# Ensemble run
# ---------------------------------------------------------------------------

async def run_ensemble(output_path: str, run_id: str) -> list[dict]:
    """Run the full ensemble using TEMPERATURE_COHORTS from config."""
    logger.info("Starting ensemble run — %d total API calls",
                sum(AGENTS_PER_COHORT_PER_MODEL.values()) * len(MODELS))

    runner = AgentRunner(max_concurrent=10)
    cohorts = build_cohorts_from_config()

    results = await runner.run_ensemble(
        prompt=TEST_PROMPT,
        cohorts=cohorts,
        agents_per_cohort=AGENTS_PER_COHORT_PER_MODEL,
        prompt_id="bcm_001",
    )

    runner.save_results(results, output_path)
    logger.info("Ensemble complete — %d results saved to %s", len(results), output_path)
    return results


# ---------------------------------------------------------------------------
# Ablation run (D-013)
# ---------------------------------------------------------------------------

async def run_ablation(output_path: str, run_id: str) -> list[dict]:
    """
    Flat-tau ablation: all agents at innovators-tau, no cohort structure.

    Same total call count as the main ensemble. Isolates the contribution of
    temperature spread to diversity and corpus-novelty ranking (PoC question 1, D-013).
    """
    innovators_tau = TEMPERATURE_COHORTS["innovators"]["tau"]
    total_per_model = sum(AGENTS_PER_COHORT_PER_MODEL.values())

    logger.info(
        "Starting flat-tau ablation — tau=%.1f, %d agents/model, %d total calls",
        innovators_tau, total_per_model, total_per_model * len(MODELS),
    )

    runner = AgentRunner(max_concurrent=10)

    flat_cohorts = [
        TemperatureCohort(
            name="flat_tau_ablation",
            tau=innovators_tau,
            weight=1.0,
            model_provider=m["provider"],
            model_name=m["model"],
        )
        for m in MODELS
    ]

    # Use a single "flat_tau_ablation" cohort entry so run_ensemble counts correctly
    agents_per_flat = {"flat_tau_ablation": total_per_model}

    results = await runner.run_ensemble(
        prompt=TEST_PROMPT,
        cohorts=flat_cohorts,
        agents_per_cohort=agents_per_flat,
        prompt_id="bcm_001_ablation",
    )

    runner.save_results(results, output_path)
    logger.info("Ablation complete — %d results saved to %s", len(results), output_path)
    return results


# ---------------------------------------------------------------------------
# Output path helpers
# ---------------------------------------------------------------------------

def _run_id(prefix: str) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{prefix}_{ts}"


def _timestamped_path(directory: str, prefix: str, ext: str = "json") -> str:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    Path(directory).mkdir(parents=True, exist_ok=True)
    return str(Path(directory) / f"{prefix}_{ts}.{ext}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Embracing the Novelty of Noise — ensemble runner and calibration tools",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --dry-run                         Show full config + corpus status
  python main.py                                   Run ensemble + full pipeline + dashboard
  python main.py --ablation --dry-run              Show ablation config
  python main.py --ablation                        Run flat-tau ablation (D-013)
  python main.py --pipeline-from data/raw/x.json  Reprocess saved raw results (no API calls)
  python main.py --characterize-embeddings         Calibrate cosine thresholds (D-008, D-012)
  python main.py --entropy-calibration             Run Modul 6: H_k(tau) + D(tau) sweep
  python main.py --entropy-calibration --quick     Quick 5-sample test run
        """,
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Print configuration and corpus status without making API calls",
    )
    parser.add_argument(
        "--ablation", action="store_true",
        help="Run flat-tau ablation: all agents at innovators-tau, no cohort structure (D-013)",
    )
    parser.add_argument(
        "--pipeline-from", metavar="JSON_PATH",
        help="Skip ensemble; reprocess saved raw results JSON through the full pipeline",
    )
    parser.add_argument(
        "--characterize-embeddings", action="store_true",
        help="Run embedding characterization to calibrate cosine thresholds (D-008, D-012)",
    )
    parser.add_argument(
        "--entropy-calibration", action="store_true",
        help="Run Modul 6: per-step entropy H_k(tau) and diversity D(tau) sweep (D-002, D-016)",
    )
    parser.add_argument(
        "--quick", action="store_true",
        help="Use 5 samples/tau instead of ENTROPY_SAMPLES_PER_TAU (for testing entropy-calibration)",
    )
    return parser.parse_args()


async def async_main() -> None:
    args = parse_args()

    # --characterize-embeddings
    if args.characterize_embeddings:
        from analysis.embedding_characterization import run as run_characterization
        run_characterization()
        return

    # --entropy-calibration
    if args.entropy_calibration:
        from analysis.entropy_curve import run as run_entropy, print_cost_estimate
        n = 5 if args.quick else ENTROPY_SAMPLES_PER_TAU
        if args.quick:
            print(f"\nQUICK MODE: {n} samples/tau — not sufficient for tau-lock decisions")
        else:
            print_cost_estimate(n)
            print("\nStarting full sweep. Results saved after each tau — safe to interrupt.")
        await run_entropy(n_samples=n)
        return

    # --pipeline-from <json>: reprocess saved raw results without new API calls
    if args.pipeline_from:
        json_path = Path(args.pipeline_from)
        if not json_path.exists():
            logger.error("--pipeline-from: file not found: %s", json_path)
            sys.exit(1)
        with open(json_path, encoding="utf-8") as f:
            raw_results = json.load(f)
        run_id = json_path.stem  # use original filename as run_id
        logger.info("--pipeline-from: loaded %d results from %s", len(raw_results), json_path)
        await run_pipeline(raw_results, run_id)
        return

    # --ablation
    if args.ablation:
        if args.dry_run:
            print_dry_run(ablation=True)
            return
        run_id = _run_id("ablation_run")
        output = _timestamped_path(RAW_OUTPUT_DIR, "ablation_run")
        raw_results = await run_ablation(output, run_id)
        await run_pipeline(raw_results, run_id)
        return

    # Default: full ensemble + pipeline (or dry-run)
    if args.dry_run:
        print_dry_run(ablation=False)
        return

    run_id = _run_id("ensemble_run")
    output = _timestamped_path(RAW_OUTPUT_DIR, "ensemble_run")
    raw_results = await run_ensemble(output, run_id)
    await run_pipeline(raw_results, run_id)


def main() -> None:
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
