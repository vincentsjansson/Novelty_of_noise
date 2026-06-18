"""
Fill missing D_claude entries in entropy_curve.json without re-running GPT-4o.

Reads the existing calibration file and runs Claude-only calls for any tau
where d_claude_n < 50. Updates d_claude_mean/std/n in-place; never touches
h_k_* or d_gpt4o_* fields. Saves after each tau so the run is safe to interrupt.

Usage:
    python -m analysis.fill_claude_only              # run
    python -m analysis.fill_claude_only --dry-run    # preview only (no API calls)

D-020. Companion to analysis/entropy_curve.py.
"""

import asyncio
import json
import logging
import sys
from pathlib import Path

import numpy as np
from dotenv import load_dotenv

from agents.runner import AgentRunner, TemperatureCohort
from analysis.entropy_curve import _mean_pairwise_cosine_distance
from config import MODELS, RESULTS_DIR, TEST_PROMPT
from processing.embedder import Embedder

load_dotenv()
logger = logging.getLogger(__name__)

_RESULTS_FILE = "entropy_curve.json"
_CLAUDE_MODEL = next(m["model"] for m in MODELS if m["provider"] == "anthropic")
_N_TARGET = 50


async def _fill_tau(tau: float, runner: AgentRunner, embedder: Embedder, prompt: str) -> dict:
    """Run N_TARGET Claude calls for one tau value; return D_claude metrics."""
    cohort = TemperatureCohort(
        name="fill_claude",
        tau=tau,
        weight=1.0,
        model_provider="anthropic",
        model_name=_CLAUDE_MODEL,
    )
    tasks = [
        runner.run_single(
            prompt,
            cohort,
            agent_id=f"fill_cld_{tau:.1f}_{i}",
            return_top_logprobs=False,
        )
        for i in range(_N_TARGET)
    ]
    raw = await asyncio.gather(*tasks, return_exceptions=True)

    texts = [
        r["raw_output"]
        for r in raw
        if not isinstance(r, Exception) and r.get("raw_output")
    ]

    d_mean = d_std = float("nan")
    if len(texts) >= 2:
        vecs = embedder.embed(texts)
        d_mean, d_std = _mean_pairwise_cosine_distance(vecs)

    logger.info(
        "fill: tau=%.1f | D_claude=%.3f (n=%d/%d)",
        tau,
        d_mean if not np.isnan(d_mean) else 0.0,
        len(texts),
        _N_TARGET,
    )
    return {
        "d_claude_mean": round(float(d_mean), 4) if not np.isnan(d_mean) else None,
        "d_claude_std":  round(float(d_std),  4) if not np.isnan(d_std)  else None,
        "d_claude_n":    len(texts),
    }


async def run(dry_run: bool = False) -> None:
    json_path = Path(RESULTS_DIR) / _RESULTS_FILE

    if not json_path.exists():
        print(f"ERROR: {json_path} not found — run entropy calibration first.")
        return

    with open(json_path, encoding="utf-8") as f:
        results = json.load(f)

    to_fill = [
        (i, r)
        for i, r in enumerate(results)
        if (r.get("d_claude_n") or 0) < _N_TARGET
    ]

    if not to_fill:
        print(f"All tau values already have d_claude_n >= {_N_TARGET}. Nothing to do.")
        return

    total_calls = len(to_fill) * _N_TARGET

    print(f"\nfill_claude_only — D-020")
    print(f"Tau values needing D_claude fill (d_claude_n < {_N_TARGET}):")
    for _, r in to_fill:
        n_existing = r.get("d_claude_n") or 0
        note = " (re-run from scratch — original texts not stored)" if n_existing > 0 else ""
        print(f"  tau={r['tau']:.1f}  current d_claude_n={n_existing}  -> {_N_TARGET} Claude calls{note}")

    print(f"\nTotal Claude API calls: {total_calls}")
    print(f"Approximate cost:       ~USD {total_calls * 0.006:.2f}")
    print(f"Approximate time:       ~{total_calls * 2 / 60:.0f} min at 10 concurrent")
    print(f"GPT-4o calls:           0  (h_k and d_gpt4o untouched)")

    if dry_run:
        print("\nDRY RUN — no API calls made.")
        return

    print("\nStarting fill. Results saved after each tau — safe to interrupt.\n")

    runner  = AgentRunner(max_concurrent=10)
    embedder = Embedder()

    for idx, r in to_fill:
        tau = r["tau"]
        logger.info("Filling tau=%.1f ...", tau)

        fill = await _fill_tau(tau, runner, embedder, TEST_PROMPT)

        # Merge: only d_claude_* fields — preserve h_k_* and d_gpt4o_* exactly
        results[idx]["d_claude_mean"] = fill["d_claude_mean"]
        results[idx]["d_claude_std"]  = fill["d_claude_std"]
        results[idx]["d_claude_n"]    = fill["d_claude_n"]

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        logger.info(
            "Saved after tau=%.1f — d_claude_n=%d, d_claude_mean=%s",
            tau,
            fill["d_claude_n"],
            fill["d_claude_mean"],
        )

    print("\nFill complete. entropy_curve.json updated with D_claude for all tau values.")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s -- %(message)s",
        stream=sys.stdout,
    )
    asyncio.run(run(dry_run="--dry-run" in sys.argv))
