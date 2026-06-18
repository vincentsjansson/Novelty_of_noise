# RESEARCH NOTE: Entry point for all ensemble runs and calibration steps.
# TEST_PROMPT loaded exclusively from config — one prompt, one source (D-014).
# Ablation flag runs all agents at innovators-tau with no cohort structure,
# isolating the contribution of temperature spread (PoC question 1, D-013).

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
    MODELS,
    RAW_OUTPUT_DIR,
    TAU_SWEEP,
    TEMPERATURE_COHORTS,
    TEST_PROMPT,
    ENTROPY_SAMPLES_PER_TAU,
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

    print(f"\nOutput: {RAW_OUTPUT_DIR}")
    print("=" * 68)
    print("Run without --dry-run to execute.\n")


# ---------------------------------------------------------------------------
# Ensemble run
# ---------------------------------------------------------------------------

async def run_ensemble(output_path: str) -> list[dict]:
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

async def run_ablation(output_path: str) -> list[dict]:
    """
    Flat-tau ablation: all agents at innovators-tau, no cohort structure.

    Same total call count as the main ensemble. Isolates the contribution of
    temperature spread to diversity and novelty ranking (PoC question 1, D-013).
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
  python main.py --dry-run                  Show config and agent assignment
  python main.py                            Run full ensemble
  python main.py --ablation --dry-run       Show ablation config
  python main.py --ablation                 Run flat-tau ablation (D-013)
  python main.py --characterize-embeddings  Calibrate cosine thresholds (D-008, D-012)
  python main.py --entropy-calibration      Run Modul 6: H_k(tau) + D(tau) sweep
  python main.py --entropy-calibration --quick  Quick 5-sample test run
        """,
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Print configuration and agent assignment without making API calls",
    )
    parser.add_argument(
        "--ablation", action="store_true",
        help="Run flat-tau ablation: all agents at innovators-tau, no cohort structure (D-013)",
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

    # --ablation
    if args.ablation:
        if args.dry_run:
            print_dry_run(ablation=True)
            return
        output = _timestamped_path(RAW_OUTPUT_DIR, "ablation_run")
        await run_ablation(output)
        return

    # Default: full ensemble (or dry-run)
    if args.dry_run:
        print_dry_run(ablation=False)
        return

    output = _timestamped_path(RAW_OUTPUT_DIR, "ensemble_run")
    await run_ensemble(output)


def main() -> None:
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
