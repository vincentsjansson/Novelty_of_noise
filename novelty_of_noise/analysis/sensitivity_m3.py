"""
M3 Sensitivity analysis for N(j) hyperparameters. Pure computation, no API calls.

Formula (D-010, D-011):
  N(j) = (1 − P(j)) · σ(α · φ(j) − β) · c_total(j) / (c_total(j) + k)
  P(j) = c_total(j) / N_TOTAL
  φ(j) = (c_chaos(j) − c_auditor(j)) / (c_total(j) + ε)    [Laplace-shrinkage term]
  σ(x) = 1 / (1 + exp(−x))

Sweeps α × β × ε × K_SHRINKAGE against 8 canonical test cases and 7 design
constraints from D-011. Output is the beslutsunderlag for D-021.

Run: python -m analysis.sensitivity_m3
"""

import itertools
import math
import sys
from dataclasses import dataclass

# Force UTF-8 on Windows terminals that default to cp1252
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# ---------------------------------------------------------------------------
# Ensemble sizes (locked D-019, from config.py)
# ---------------------------------------------------------------------------
N_TOTAL = 58           # (8 + 13 + 8) agents/model × 2 models
C_AUDITOR_MAX = 16     # 8 × 2
C_INNOVATOR_MAX = 26   # 13 × 2
C_CHAOS_MAX = 16       # 8 × 2

COUNT_FLOOR = 2        # D-011: scenarios with c_total < 2 excluded from ranking


# ---------------------------------------------------------------------------
# Canonical test cases
# ---------------------------------------------------------------------------

@dataclass
class Scenario:
    name: str
    c_auditor: int
    c_innovator: int
    c_chaos: int
    description: str

    @property
    def c_total(self) -> int:
        return self.c_auditor + self.c_innovator + self.c_chaos


# Eight canonical scenarios spanning the design space.
# Counts are chosen to be empirically plausible given the ensemble size.
SCENARIOS = [
    Scenario("S1_svb_type",       0,  2, 10, "corpus-novel candidate, strong chaos skew"),
    Scenario("S2_strong_chaos",   1,  3, 12, "strongest plausible chaos signal"),
    Scenario("S3_chaos_2",        0,  0,  2, "barely-above-floor chaos (Faktor 2 concern)"),
    Scenario("S4_innovator_mid",  2, 10,  4, "innovator-heavy, moderate count"),
    Scenario("S5_consensus",     10, 15,  8, "high-consensus, likely in corpus"),
    Scenario("S6_auditor_heavy", 12,  5,  0, "auditor-dominated, strongly corpus-like"),
    Scenario("S7_single",         0,  0,  1, "single-agent hit — should be excluded"),
    Scenario("S8_mid_chaos",      1,  4,  6, "moderate chaos signal, mid-count"),
]


# ---------------------------------------------------------------------------
# Core formula
# ---------------------------------------------------------------------------

def _logistic(x: float) -> float:
    # Numerically stable logistic
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    e = math.exp(x)
    return e / (1.0 + e)


def compute_n(s: Scenario, alpha: float, beta: float, epsilon: float, k: float) -> float:
    """Compute N(j) for a single scenario under given hyperparameters."""
    p = s.c_total / N_TOTAL
    phi = (s.c_chaos - s.c_auditor) / (s.c_total + epsilon)
    sigma = _logistic(alpha * phi - beta)
    shrinkage = s.c_total / (s.c_total + k)
    return (1.0 - p) * sigma * shrinkage


def score_scenario(s: Scenario, alpha: float, beta: float, epsilon: float, k: float) -> float | None:
    """Returns None if excluded by COUNT_FLOOR, otherwise N(j)."""
    if s.c_total < COUNT_FLOOR:
        return None
    return compute_n(s, alpha, beta, epsilon, k)


# ---------------------------------------------------------------------------
# Design constraints (D-011, Faktor 2)
# ---------------------------------------------------------------------------

def evaluate_constraints(
    scores: dict[str, float | None],
) -> dict[str, bool]:
    """
    Seven constraints encoding the D-011 design requirements.

    C1  S1 > S3   multi-agent corpus-novel > barely-above-floor chaos
    C2  S2 > S4   chaos-skewed > innovator-heavy (same c_total)
    C3  S5 < S8   high-consensus < moderate chaos
    C4  S6 < S8   auditor-heavy < moderate chaos
    C5  S7 excluded by COUNT_FLOOR
    C6  N(S1) > 0.40  signal is readable, not compressed
    C7  N(S5) < 0.25  consensus is suppressed
    """
    def sc(name: str) -> float:
        v = scores[name]
        assert v is not None, f"Unexpected None for {name}"
        return v

    return {
        "C1_S1>S3":     sc("S1_svb_type")   > sc("S3_chaos_2"),
        "C2_S2>S4":     sc("S2_strong_chaos") > sc("S4_innovator_mid"),
        "C3_S5<S8":     sc("S5_consensus")   < sc("S8_mid_chaos"),
        "C4_S6<S8":     sc("S6_auditor_heavy") < sc("S8_mid_chaos"),
        "C5_S7_excl":   scores["S7_single"] is None,
        "C6_N_S1>0.40": sc("S1_svb_type")   > 0.40,
        "C7_N_S5<0.25": sc("S5_consensus")  < 0.25,
    }


# ---------------------------------------------------------------------------
# Parameter grid
# ---------------------------------------------------------------------------

ALPHA_RANGE = [2.0, 3.0,  5.0,  8.0, 12.0]
BETA_RANGE  = [0.0, 0.25, 0.50, 0.75]
EPS_RANGE   = [0.01, 0.05, 0.10, 0.25, 0.50]
K_RANGE     = [1, 2, 3, 5, 10]

GRID_SIZE = len(ALPHA_RANGE) * len(BETA_RANGE) * len(EPS_RANGE) * len(K_RANGE)


def run_grid() -> list[tuple]:
    """
    Return list of (alpha, beta, epsilon, k, scores, constraints) for every
    parameter combination that passes ALL constraints.
    """
    passing = []
    for alpha, beta, epsilon, k in itertools.product(
        ALPHA_RANGE, BETA_RANGE, EPS_RANGE, K_RANGE
    ):
        scores = {s.name: score_scenario(s, alpha, beta, epsilon, k) for s in SCENARIOS}
        constraints = evaluate_constraints(scores)
        if all(constraints.values()):
            passing.append((alpha, beta, epsilon, k, scores, constraints))

    # Sort by N(S1) descending — highest signal for the ideal corpus-novel candidate
    passing.sort(key=lambda x: -x[4]["S1_svb_type"])
    return passing


# ---------------------------------------------------------------------------
# Analysis helpers
# ---------------------------------------------------------------------------

def _sep(scores: dict) -> float:
    """Separation = N(S1) − N(S5): higher means better signal/noise."""
    return scores["S1_svb_type"] - scores["S5_consensus"]


def _margin_c1(scores: dict) -> float:
    """Margin for C1: N(S1) − N(S3). Larger = Faktor 2 constraint more safely satisfied."""
    return scores["S1_svb_type"] - scores["S3_chaos_2"]


def print_scenario_table(alpha: float, beta: float, epsilon: float, k: float) -> None:
    scores = {s.name: score_scenario(s, alpha, beta, epsilon, k) for s in SCENARIOS}
    constraints = evaluate_constraints(scores)

    print(f"\n  α={alpha}  β={beta}  ε={epsilon}  k={k}")
    print(f"  {'Scenario':<22}  {'c_aud':>5} {'c_inn':>5} {'c_cha':>5} {'c_tot':>5}  {'N(j)':>7}  note")
    print("  " + "-" * 68)
    for s in SCENARIOS:
        v = scores[s.name]
        if v is None:
            n_str = "EXCL"
        else:
            n_str = f"{v:.4f}"
        print(f"  {s.name:<22}  {s.c_auditor:>5} {s.c_innovator:>5} {s.c_chaos:>5} {s.c_total:>5}  {n_str:>7}  {s.description}")

    all_pass = all(constraints.values())
    print(f"\n  Constraints: {' '.join(k_ + ('✓' if v else '✗') for k_, v in constraints.items())}")
    print(f"  All pass: {'YES' if all_pass else 'NO'}")
    print(f"  N(S1)−N(S5) separation: {_sep(scores):.4f}")
    print(f"  C1 margin N(S1)−N(S3): {_margin_c1(scores):.4f}")


def run() -> None:
    print("=" * 72)
    print("M3 Sensitivity Analysis — N(j) Hyperparameters")
    print(f"N_TOTAL={N_TOTAL}  COUNT_FLOOR={COUNT_FLOOR}  Grid size={GRID_SIZE}")
    print("=" * 72)

    print("\nCANONICAL TEST CASES:")
    print(f"  {'Name':<22}  {'c_aud':>5} {'c_inn':>5} {'c_cha':>5} {'c_tot':>5}  Description")
    print("  " + "-" * 72)
    for s in SCENARIOS:
        excl = " [EXCL by COUNT_FLOOR]" if s.c_total < COUNT_FLOOR else ""
        print(f"  {s.name:<22}  {s.c_auditor:>5} {s.c_innovator:>5} {s.c_chaos:>5} {s.c_total:>5}  {s.description}{excl}")

    print("\nDESIGN CONSTRAINTS (D-011, Faktor 2):")
    print("  C1: N(S1) > N(S3)   — multi-agent corpus-novel outranks barely-above-floor chaos")
    print("  C2: N(S2) > N(S4)   — chaos-skewed outranks innovator-heavy (same c_total=16)")
    print("  C3: N(S5) < N(S8)   — high-consensus suppressed vs moderate chaos")
    print("  C4: N(S6) < N(S8)   — auditor-heavy suppressed vs moderate chaos")
    print("  C5: S7 excluded     — single-agent hit (c_total=1) filtered by COUNT_FLOOR=2")
    print("  C6: N(S1) > 0.40    — corpus-novel signal is readable")
    print("  C7: N(S5) < 0.25    — consensus scenario is suppressed")

    # ------------------------------------------------------------------
    # Current config values
    # ------------------------------------------------------------------
    print("\n" + "=" * 72)
    print("CURRENT CONFIG.PY VALUES (α=5.0, β=0.5, ε=0.05, k=3):")
    print_scenario_table(5.0, 0.5, 0.05, 3)

    # ------------------------------------------------------------------
    # Full grid
    # ------------------------------------------------------------------
    print("\n" + "=" * 72)
    print("GRID SWEEP RESULTS:")
    passing = run_grid()
    print(f"\n{len(passing)} / {GRID_SIZE} parameter sets pass ALL constraints.\n")

    if not passing:
        # Diagnose most-failed constraints
        fail_counts: dict[str, int] = {}
        for alpha, beta, epsilon, k in itertools.product(
            ALPHA_RANGE, BETA_RANGE, EPS_RANGE, K_RANGE
        ):
            scores = {s.name: score_scenario(s, alpha, beta, epsilon, k) for s in SCENARIOS}
            for cname, passed in evaluate_constraints(scores).items():
                if not passed:
                    fail_counts[cname] = fail_counts.get(cname, 0) + 1
        print("Most-failed constraints:")
        for cname, cnt in sorted(fail_counts.items(), key=lambda x: -x[1]):
            print(f"  {cname}: {cnt} / {GRID_SIZE} failed")
        return

    # Header
    print(
        f"{'α':>5} {'β':>5} {'ε':>6} {'k':>4}  "
        f"{'N(S1)':>7} {'N(S2)':>7} {'N(S3)':>7} "
        f"{'N(S4)':>7} {'N(S5)':>7} {'N(S6)':>7} {'N(S8)':>7}  "
        f"{'sep':>6} {'C1mar':>6}"
    )
    print("-" * 90)

    for alpha, beta, epsilon, k, scores, _ in passing[:40]:
        row = f"{alpha:>5.1f} {beta:>5.2f} {epsilon:>6.3f} {k:>4d}"
        for s in SCENARIOS:
            v = scores[s.name]
            row += f"  {'---':>5}" if v is None else f"  {v:>5.3f}"
        row += f"  {_sep(scores):>6.3f} {_margin_c1(scores):>6.3f}"
        print(row)

    if len(passing) > 40:
        print(f"  ... {len(passing) - 40} more rows omitted")

    # ------------------------------------------------------------------
    # Summary statistics over passing set
    # ------------------------------------------------------------------
    print("\n" + "=" * 72)
    print("PARAMETER INFLUENCE SUMMARY (over all passing sets):")

    for param_name, param_range, param_idx in [
        ("α (alpha)", ALPHA_RANGE, 0),
        ("β (beta)",  BETA_RANGE,  1),
        ("ε (eps)",   EPS_RANGE,   2),
        ("k",         K_RANGE,     3),
    ]:
        counts = {v: sum(1 for p in passing if p[param_idx] == v) for v in param_range}
        best = max(counts, key=counts.get)
        print(f"  {param_name:<12}: counts = {counts}  → most common = {best}")

    # ------------------------------------------------------------------
    # Recommended parameter set
    # ------------------------------------------------------------------
    # Pick the set that maximises (N_S1 - N_S5) separation while keeping
    # N(S1) in a readable range and the C1 margin large.
    best = max(passing, key=lambda x: (_sep(x[4]) * 0.5 + _margin_c1(x[4]) * 0.5))
    alpha_r, beta_r, eps_r, k_r, scores_r, _ = best

    print("\n" + "=" * 72)
    print("RECOMMENDED PARAMETER SET (maximises separation + C1 margin):")
    print_scenario_table(alpha_r, beta_r, eps_r, k_r)

    print("\n" + "=" * 72)
    print("COMPARISON: current config vs recommended")
    curr_scores = {s.name: score_scenario(s, 5.0, 0.5, 0.05, 3) for s in SCENARIOS}
    print(f"\n  {'Metric':<28}  {'Current (5,0.5,0.05,3)':>22}  {'Recommended':>14}")
    print("  " + "-" * 68)
    print(f"  {'N(S1) corpus-novel':<28}  {curr_scores['S1_svb_type']:>22.4f}  {scores_r['S1_svb_type']:>14.4f}")
    print(f"  {'N(S3) chaos-2 (Faktor 2)':<28}  {curr_scores['S3_chaos_2']:>22.4f}  {scores_r['S3_chaos_2']:>14.4f}")
    print(f"  {'N(S5) consensus':<28}  {curr_scores['S5_consensus']:>22.4f}  {scores_r['S5_consensus']:>14.4f}")
    print(f"  {'N(S8) moderate chaos':<28}  {curr_scores['S8_mid_chaos']:>22.4f}  {scores_r['S8_mid_chaos']:>14.4f}")
    print(f"  {'Separation N(S1)-N(S5)':<28}  {_sep(curr_scores):>22.4f}  {_sep(scores_r):>14.4f}")
    print(f"  {'C1 margin N(S1)-N(S3)':<28}  {_margin_c1(curr_scores):>22.4f}  {_margin_c1(scores_r):>14.4f}")


if __name__ == "__main__":
    run()
