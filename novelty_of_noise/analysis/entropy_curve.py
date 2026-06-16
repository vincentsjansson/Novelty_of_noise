# RESEARCH NOTE: Modul 6 — empirisk kärna i W2-A (D-002, D-016).
# Beräknar H_k(tau): trunkerad topp-K-approximation av per-steg-entropi via
# top_logprobs (GPT-4o), och D(tau): mean pairwise cosine distance (båda modellerna).
# D(tau) är primärt underlag för tau-låset. H_k(tau) är korroborerande.
# Full Shannon-entropi är otillgänglig via API — benämns aldrig så. D-007, D-016.

"""
Run via:
    python main.py --entropy-calibration
Or directly:
    python -m analysis.entropy_curve
Add --quick for a fast 5-sample test run before the full 50-sample sweep.
"""

import asyncio
import json
import logging
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from dotenv import load_dotenv
from sklearn.metrics.pairwise import cosine_similarity as sk_cosine_sim

from agents.runner import AgentRunner, TemperatureCohort
from config import (
    ENTROPY_SAMPLES_PER_TAU,
    MODELS,
    RESULTS_DIR,
    TAU_SWEEP,
    TEST_PROMPT,
    TOP_LOGPROBS_K,
)
from processing.embedder import Embedder

load_dotenv()
logger = logging.getLogger(__name__)

_OPENAI_MODEL  = next(m["model"] for m in MODELS if m["provider"] == "openai")
_CLAUDE_MODEL  = next(m["model"] for m in MODELS if m["provider"] == "anthropic")

_RESULTS_FILE = "entropy_curve.json"
_PLOT_FILE    = "entropy_curve.png"


# ---------------------------------------------------------------------------
# Entropy computation
# ---------------------------------------------------------------------------

def _h_k_from_position(position: list[dict]) -> float:
    """
    Compute truncated top-K per-step entropy for one token position.

    H_k = -sum_{t in top-K} p~(t) * log(p~(t))
    where p~(t) = exp(logprob_t) / sum_j exp(logprob_j)  (renormalized within top-K).

    RESEARCH NOTE: This is a truncated approximation — the denominator sums only
    the top-K candidates, not the full vocabulary. D-016.
    """
    logprobs = np.array([t["logprob"] for t in position], dtype=np.float64)
    log_z = np.logaddexp.reduce(logprobs)          # log sum of top-K probs
    log_p_tilde = logprobs - log_z                 # renormalized log-probs
    p_tilde = np.exp(log_p_tilde)
    return float(-np.dot(p_tilde, log_p_tilde))    # entropy in nats


def _h_k_from_completion(top_logprobs_list: list[list[dict]]) -> float:
    """Mean per-step entropy H_k across all token positions in one completion."""
    if not top_logprobs_list:
        return float("nan")
    return float(np.mean([_h_k_from_position(pos) for pos in top_logprobs_list]))


# ---------------------------------------------------------------------------
# Diversity computation
# ---------------------------------------------------------------------------

def _mean_pairwise_cosine_distance(vecs: np.ndarray) -> tuple[float, float]:
    """
    D(tau) = mean pairwise cosine distance over a set of output embeddings.

    RESEARCH NOTE: D(tau) is the primary evidence for tau lock.
    Larger D -> more diverse outputs at this temperature. D-002, D-016.
    """
    if len(vecs) < 2:
        return float("nan"), float("nan")
    sim = sk_cosine_sim(vecs)
    n = len(vecs)
    upper = np.triu_indices(n, k=1)
    distances = 1.0 - sim[upper]
    return float(distances.mean()), float(distances.std())


# ---------------------------------------------------------------------------
# Per-tau sweep
# ---------------------------------------------------------------------------

async def _run_tau(
    tau: float,
    n_samples: int,
    runner: AgentRunner,
    embedder: Embedder,
    prompt: str,
) -> dict:
    """
    Run one tau value: collect completions, compute H_k (GPT-4o) and D(tau)
    for both models.

    Returns a dict with all metrics for this tau.
    """
    gpt4o_cohort = TemperatureCohort(
        name="entropy_cal",
        tau=tau,
        weight=1.0,
        model_provider="openai",
        model_name=_OPENAI_MODEL,
    )
    claude_cohort = TemperatureCohort(
        name="entropy_cal",
        tau=tau,
        weight=1.0,
        model_provider="anthropic",
        model_name=_CLAUDE_MODEL,
    )

    # Fire GPT-4o and Claude concurrently
    gpt4o_tasks = [
        runner.run_single(
            prompt, gpt4o_cohort,
            agent_id=f"ec_gpt_{tau:.1f}_{i}",
            return_top_logprobs=True,
        )
        for i in range(n_samples)
    ]
    claude_tasks = [
        runner.run_single(
            prompt, claude_cohort,
            agent_id=f"ec_cld_{tau:.1f}_{i}",
            return_top_logprobs=False,
        )
        for i in range(n_samples)
    ]

    gpt4o_raw, claude_raw = await asyncio.gather(
        asyncio.gather(*gpt4o_tasks, return_exceptions=True),
        asyncio.gather(*claude_tasks, return_exceptions=True),
    )

    # -- H_k (GPT-4o only) --
    h_k_values = []
    gpt4o_texts = []
    for r in gpt4o_raw:
        if isinstance(r, Exception):
            logger.warning("GPT-4o call failed at tau=%.1f: %s", tau, r)
            continue
        if r.get("top_logprobs"):
            h_k_values.append(_h_k_from_completion(r["top_logprobs"]))
        gpt4o_texts.append(r["raw_output"])

    # -- D(tau) GPT-4o --
    d_gpt4o_mean = d_gpt4o_std = float("nan")
    if len(gpt4o_texts) >= 2:
        vecs = embedder.embed(gpt4o_texts)
        d_gpt4o_mean, d_gpt4o_std = _mean_pairwise_cosine_distance(vecs)

    # -- D(tau) Claude --
    claude_texts = [r["raw_output"] for r in claude_raw if not isinstance(r, Exception)]
    d_claude_mean = d_claude_std = float("nan")
    if len(claude_texts) >= 2:
        vecs = embedder.embed(claude_texts)
        d_claude_mean, d_claude_std = _mean_pairwise_cosine_distance(vecs)

    result = {
        "tau":           tau,
        "h_k_mean":      round(float(np.mean(h_k_values)), 4) if h_k_values else None,
        "h_k_std":       round(float(np.std(h_k_values)),  4) if h_k_values else None,
        "h_k_n":         len(h_k_values),
        "d_gpt4o_mean":  round(d_gpt4o_mean, 4),
        "d_gpt4o_std":   round(d_gpt4o_std,  4),
        "d_gpt4o_n":     len(gpt4o_texts),
        "d_claude_mean": round(d_claude_mean, 4),
        "d_claude_std":  round(d_claude_std,  4),
        "d_claude_n":    len(claude_texts),
    }

    logger.info(
        "tau=%.1f | H_k=%.3f (n=%d) | D_gpt4o=%.3f | D_claude=%.3f",
        tau,
        result["h_k_mean"] or 0,
        result["h_k_n"],
        d_gpt4o_mean if not np.isnan(d_gpt4o_mean) else 0,
        d_claude_mean if not np.isnan(d_claude_mean) else 0,
    )
    return result


# ---------------------------------------------------------------------------
# Plotting
# ---------------------------------------------------------------------------

def _plot(results: list[dict], plot_path: Path) -> None:
    """
    Two-panel figure:
    Left:  H_k(tau) with ±1 std band (GPT-4o, truncated top-K entropy)
    Right: D(tau) with ±1 std band (both models — primary tau evidence)
    """
    taus     = [r["tau"] for r in results]
    h_means  = np.array([r["h_k_mean"]      if r["h_k_mean"]      is not None else np.nan for r in results])
    h_stds   = np.array([r["h_k_std"]       if r["h_k_std"]       is not None else np.nan for r in results])
    dg_means = np.array([r["d_gpt4o_mean"]  for r in results], dtype=float)
    dg_stds  = np.array([r["d_gpt4o_std"]   for r in results], dtype=float)
    dc_means = np.array([r["d_claude_mean"] for r in results], dtype=float)
    dc_stds  = np.array([r["d_claude_std"]  for r in results], dtype=float)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    fig.suptitle(
        "Entropy Calibration — Modul 6\n"
        f"H_k(tau): truncated top-{TOP_LOGPROBS_K} per-step entropy (GPT-4o)  |  "
        "D(tau): mean pairwise cosine distance (primary tau evidence)",
        fontsize=10,
    )

    # Left: H_k(tau)
    ax = axes[0]
    ax.plot(taus, h_means, "o-", color="#2ecc71", linewidth=2, label="H_k mean (GPT-4o)")
    ax.fill_between(taus, h_means - h_stds, h_means + h_stds, alpha=0.25, color="#2ecc71")
    ax.set_xlabel("Temperature tau")
    ax.set_ylabel("H_k (nats) — truncated top-K approximation")
    ax.set_title(f"Per-step entropy H_k(tau) — top-{TOP_LOGPROBS_K} approx.")
    ax.grid(alpha=0.3)
    ax.legend()

    # Right: D(tau)
    ax2 = axes[1]
    ax2.plot(taus, dg_means, "s-", color="#3498db", linewidth=2, label="D(tau) GPT-4o")
    ax2.fill_between(taus, dg_means - dg_stds, dg_means + dg_stds, alpha=0.2, color="#3498db")
    ax2.plot(taus, dc_means, "^-", color="#e74c3c", linewidth=2, label="D(tau) Claude Sonnet")
    ax2.fill_between(taus, dc_means - dc_stds, dc_means + dc_stds, alpha=0.2, color="#e74c3c")
    ax2.set_xlabel("Temperature tau")
    ax2.set_ylabel("Mean pairwise cosine distance")
    ax2.set_title("Semantic diversity D(tau) — PRIMARY tau evidence")
    ax2.grid(alpha=0.3)
    ax2.legend()

    plt.tight_layout()
    plt.savefig(plot_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  Plot saved -> {plot_path}")


# ---------------------------------------------------------------------------
# Decision prompt
# ---------------------------------------------------------------------------

def _print_decision_prompt(results: list[dict]) -> None:
    """Print the structured tau-lock decision prompt."""
    valid = [r for r in results if r["d_gpt4o_mean"] and not np.isnan(r["d_gpt4o_mean"])]
    if not valid:
        print("No valid results to base recommendations on.")
        return

    taus     = [r["tau"]           for r in valid]
    d_gpt4o  = [r["d_gpt4o_mean"]  for r in valid]
    d_claude = [r["d_claude_mean"] for r in valid]

    # Identify marginal returns plateau: find where consecutive delta_D < 10% of total range
    def _find_plateau(vals: list[float]) -> float | None:
        arr = np.array(vals)
        diffs = np.diff(arr)
        total_range = arr.max() - arr.min()
        threshold = 0.10 * total_range
        for i, d in enumerate(diffs):
            if d < threshold and i + 1 < len(taus):
                return taus[i + 1]
        return None

    plateau_gpt4o  = _find_plateau(d_gpt4o)
    plateau_claude = _find_plateau(d_claude) if not any(np.isnan(d_claude)) else None

    print("\n" + "=" * 72)
    print("BESLUT BEHÖVS [D-00X]: Las tau-varden baserat pa diversitetskurvan")
    print("=" * 72)

    print("\nObserverade D(tau)-varden:")
    print(f"  {'tau':>5}  {'D_gpt4o':>9}  {'D_claude':>9}")
    for r in valid:
        dg = f"{r['d_gpt4o_mean']:.4f}" if not np.isnan(r["d_gpt4o_mean"]) else "  n/a "
        dc = f"{r['d_claude_mean']:.4f}" if not np.isnan(r["d_claude_mean"]) else "  n/a "
        print(f"  {r['tau']:>5.1f}  {dg:>9}  {dc:>9}")

    if plateau_gpt4o:
        print(f"\n  Marginalavkastning planar ut (GPT-4o D(tau)) runt tau={plateau_gpt4o:.1f}")
    if plateau_claude:
        print(f"  Marginalavkastning planar ut (Claude D(tau)) runt tau={plateau_claude:.1f}")

    print("""
Fraga: Var ska kohorternas tau-varden ligga?

  Kontext:
  - Auditors (lag-tau, konsensusorienterade):   bor ligga i lag-diversitets-regionen
  - Innovators (medel-tau, balanspunkten):      bor ligga naer eller precis fore plateau
  - Chaos Pilots (hog-tau, maximal diversitet): bor ligga i hog-diversitets-regionen

  Nuvarande provisoriska varden (PROVISIONAL, D-002):
    Auditors tau    = 0.2
    Innovators tau  = 0.7
    Chaos Pilots tau = 1.3

  D(tau)-kurvan ar primart underlag. H_k(tau) ar korroboration.

  Vad ar dina valda tau-varden?
""")
    print("=" * 72)
    print("VANTAR PA BESLUT -- logga i beslutslogg.md som D-00X.")
    print("  Uppdatera sedan TEMPERATURE_COHORTS i config.py och ta bort PROVISIONAL.")
    print("=" * 72)


# ---------------------------------------------------------------------------
# Cost estimate
# ---------------------------------------------------------------------------

def print_cost_estimate(n_samples: int = ENTROPY_SAMPLES_PER_TAU) -> None:
    n_tau = len(TAU_SWEEP)
    total_gpt4o  = n_tau * n_samples   # with top_logprobs
    total_claude = n_tau * n_samples
    total_calls  = total_gpt4o + total_claude
    print(f"\nCost estimate for full sweep ({n_samples} samples/tau, {n_tau} tau values):")
    print(f"  GPT-4o calls (with top_logprobs): {total_gpt4o}")
    print(f"  Claude Sonnet calls:              {total_claude}")
    print(f"  Total API calls:                  {total_calls}")
    print(f"  Approximate cost: ~USD {total_calls * 0.006:.1f}  (rough estimate at $0.006/call)")
    print(f"  Approximate time: ~{total_calls * 2 / 60:.0f} min at 10 concurrent requests")


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

async def run(
    n_samples: int = ENTROPY_SAMPLES_PER_TAU,
    tau_sweep: list[float] = TAU_SWEEP,
    prompt: str = TEST_PROMPT,
    results_dir: str = RESULTS_DIR,
    resume: bool = True,
) -> list[dict]:
    """
    Run the full entropy calibration sweep.

    Saves intermediate results after each tau so the sweep can be resumed
    if interrupted. If resume=True and a partial results file exists,
    already-completed tau values are skipped.

    Args:
        n_samples: Completions per tau value (default ENTROPY_SAMPLES_PER_TAU=50).
        tau_sweep: List of tau values to sweep.
        prompt:    Prompt to use (from config, D-014).
        results_dir: Output directory.
        resume:    If True, skip tau values already in the results file.

    Returns:
        List of per-tau result dicts.
    """
    Path(results_dir).mkdir(parents=True, exist_ok=True)
    json_path = Path(results_dir) / _RESULTS_FILE
    plot_path = Path(results_dir) / _PLOT_FILE

    # Load existing partial results if resuming
    completed: dict[float, dict] = {}
    if resume and json_path.exists():
        with open(json_path, encoding="utf-8") as f:
            for r in json.load(f):
                completed[r["tau"]] = r
        logger.info("Resuming: %d tau values already completed", len(completed))

    runner  = AgentRunner(max_concurrent=10)
    embedder = Embedder()

    all_results: list[dict] = []

    for tau in tau_sweep:
        if tau in completed:
            logger.info("tau=%.1f: skipping (already done)", tau)
            all_results.append(completed[tau])
            continue

        logger.info("tau=%.1f: starting (%d samples per model)...", tau, n_samples)
        result = await _run_tau(tau, n_samples, runner, embedder, prompt)
        all_results.append(result)
        completed[tau] = result

        # Save after every tau — allows resume on interruption
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(all_results, f, ensure_ascii=False, indent=2)

    # Final plot + decision prompt
    _plot(all_results, plot_path)
    _print_decision_prompt(all_results)

    return all_results


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s -- %(message)s",
        stream=sys.stdout,
    )

    quick = "--quick" in sys.argv
    n = 5 if quick else ENTROPY_SAMPLES_PER_TAU

    if quick:
        print(f"\nQUICK MODE: {n} samples per tau (not for tau-lock decisions)")
    else:
        print_cost_estimate(n)
        print("\nStarting full sweep. Results saved after each tau — safe to interrupt.")

    asyncio.run(run(n_samples=n))
