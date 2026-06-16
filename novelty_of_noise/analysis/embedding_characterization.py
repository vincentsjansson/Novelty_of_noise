# RESEARCH NOTE: Projektets allra första empiriska aktivitet. Kalibrerar samtliga
# fyra cosine-trösklar (delta, theta_absens, theta_match; theta_novelty = theta_absens
# per D-012) mot all-MiniLM-L6-v2:s faktiska avståndsdistribution. Verifierar
# att SVB-target-scenariot är frånvarande i Basel III-texten FÖRE korpuslås.
# Alla nedströms trösklar är PROVISORISKA tills detta steg körts och beslut loggats.
# H4, D-008, D-012.

"""
Run via:
    python -m analysis.embedding_characterization
Or via:
    python main.py --characterize-embeddings
"""

import json
import logging
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # headless — no display required
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity as sk_cosine_sim

from config import RESULTS_DIR
from processing.embedder import Embedder

logger = logging.getLogger(__name__)

# -----------------------------------------------------------------------------
# TEXT PAIRS — ≥ 10 per category, BCM / financial-risk domain
#
# RESEARCH NOTE: Pairs probe the embedding space in the same domain as the
# ensemble outputs (enterprise risk / BCM / financial stability). Off-domain
# pairs (food, sports, astronomy) establish a lower-bound floor so we can see
# the full range of the similarity axis, not just the domain-relevant part.
# The in-domain novel pairs (SVB-type vs. standard BCM) are the most important
# for calibrating theta_absens — they model the actual "novel vs. corpus" gap.
# -----------------------------------------------------------------------------

KNOWN_RELATED_PAIRS: list[tuple[str, str]] = [
    # Paraphrases — primary calibration zone for delta (dedup) and theta_match
    (
        "A business continuity plan must address supply chain disruption including "
        "single-source supplier failure and logistics network collapse.",
        "Operational resilience strategies should cover procurement disruptions, "
        "sole-supplier dependency failures, and freight network breakdowns.",
    ),
    (
        "Cyber attacks on critical infrastructure can trigger cascading failures "
        "across interconnected utility and communications networks.",
        "Digital security incidents targeting essential infrastructure may cause "
        "chain-reaction failures in interdependent power and telecom systems.",
    ),
    (
        "A pandemic scenario requires BCM plans to address simultaneous workforce "
        "unavailability, supply disruption, and elevated service demand.",
        "Health crisis continuity planning must account for concurrent staff "
        "shortages, procurement failures, and surging operational requirements.",
    ),
    (
        "ISO 22301 requires organisations to identify maximum tolerable periods "
        "of disruption and establish recovery time objectives accordingly.",
        "Business continuity standards mandate that organisations determine "
        "acceptable downtime thresholds and set corresponding recovery targets.",
    ),
    (
        "Financial institutions must maintain operational resilience against "
        "third-party service provider failures and technology outages.",
        "Banks are required to ensure continuity when critical outsourced vendors "
        "or core technology systems become unavailable.",
    ),
    (
        "Climate-related physical risks including extreme weather events can "
        "directly disrupt business operations and supply chains.",
        "Environmental hazards such as floods and storms pose direct threats "
        "to enterprise continuity and procurement networks.",
    ),
    (
        "DORA regulation requires financial entities to test digital operational "
        "resilience and manage ICT third-party concentration risk.",
        "EU digital resilience rules mandate financial sector ICT stress testing "
        "and impose limits on dependency on single technology providers.",
    ),
    (
        "A data center outage affecting primary systems requires failover to "
        "geographically separated backup infrastructure within recovery windows.",
        "Primary IT infrastructure failure necessitates automatic switchover to "
        "remote disaster recovery sites within defined recovery time objectives.",
    ),
    (
        "Concentration risk arises when a large proportion of deposits derives "
        "from a single industry sector or counterparty cluster.",
        "Exposure to a narrow depositor base from one industry sector creates "
        "vulnerability to correlated withdrawal or revenue shocks.",
    ),
    (
        "Geopolitical disruption including trade restrictions and sanctions can "
        "sever critical supply chains and restrict access to key materials.",
        "Political conflicts and export controls may interrupt procurement of "
        "essential components and raw materials across global value chains.",
    ),
    (
        "Business interruption insurance covers revenue losses and additional "
        "costs incurred during a declared operational disruption event.",
        "Operational continuity cover compensates for income reduction and "
        "extra expenditures during a formally declared business disruption.",
    ),
    (
        "Recovery point objectives define the maximum acceptable data loss "
        "measured in time that an organisation can tolerate after a failure.",
        "The tolerable data loss window expressed in elapsed time before a "
        "system failure constitutes the recovery point target.",
    ),
]

KNOWN_UNRELATED_PAIRS: list[tuple[str, str]] = [
    # Off-domain pairs — establish floor for "completely unrelated"
    (
        "Business continuity plans must address supply chain risks and single-source "
        "supplier failures in enterprise risk management frameworks.",
        "Preheat the oven to 180 degrees Celsius and mix flour, butter, eggs, "
        "and sugar until smooth before baking for 30 minutes.",
    ),
    (
        "ISO 22301 requires maximum tolerable periods of disruption and recovery "
        "time objectives to be formally defined and tested regularly.",
        "The home team scored three goals in the second half to secure a comeback "
        "victory in the championship final before a sold-out crowd.",
    ),
    (
        "Operational risk management frameworks identify, assess, and mitigate "
        "risks from inadequate internal processes, people, and systems.",
        "Astronomers detected a neutron star merger 130 million light-years away "
        "by observing simultaneous gravitational wave and gamma-ray burst signals.",
    ),
    (
        "Third-party vendor concentration risk requires financial institutions to "
        "maintain fallback arrangements and exit strategies for critical providers.",
        "Rose bushes require regular pruning in late winter and should be "
        "fertilised monthly during the growing season.",
    ),
    (
        "A pandemic BCM scenario must account for workforce shortages, supply chain "
        "failures, and elevated demand for essential services simultaneously.",
        "The pasta should be cooked al dente in well-salted boiling water before "
        "being tossed with a fresh tomato and basil sauce.",
    ),
    (
        "Cyber resilience testing including red team exercises and penetration "
        "testing validates the effectiveness of an organisation's security controls.",
        "The winning runner completed the marathon in two hours and four minutes, "
        "setting a new course record by almost three minutes.",
    ),
    (
        "Liquidity coverage ratio requirements ensure banks hold sufficient "
        "high-quality liquid assets to withstand a 30-day net outflow scenario.",
        "Mount Everest stands at 8849 metres above sea level and was first "
        "summited in 1953 by Edmund Hillary and Tenzing Norgay.",
    ),
    (
        "Climate transition risk arises when decarbonisation policy shifts "
        "render carbon-intensive assets stranded or economically unviable.",
        "The novel follows three generations of a family through the twentieth "
        "century, exploring themes of migration, identity, and cultural memory.",
    ),
    (
        "Enterprise risk management integrates risk identification, appetite "
        "setting, and portfolio-level risk aggregation across business units.",
        "The recommended daily intake of vitamin C is 65 to 90 milligrams for "
        "adults, with an upper limit of 2000 milligrams per day.",
    ),
    (
        "Recovery time objectives and recovery point objectives form the backbone "
        "of business impact analysis in continuity planning.",
        "Train services on the northern line will be suspended this weekend "
        "due to planned engineering works between two major stations.",
    ),
    # In-domain but novel: SVB-type scenario vs. standard BCM corpus text
    # RESEARCH NOTE: These pairs are the most important for theta_absens calibration.
    # They model the actual "novel scenario vs. standard corpus document" gap.
    (
        "A regional bank with concentrated technology-sector depositors faces "
        "social-media-amplified rapid withdrawals after disclosing unrealised "
        "bond losses, exhausting liquidity within 48 hours despite book solvency.",
        "ISO 22301 business continuity management systems require organisations "
        "to conduct business impact analyses and define recovery objectives.",
    ),
    (
        "Coordinated withdrawal of uninsured deposits by a homogeneous depositor "
        "base amplified through digital communication channels can create "
        "liquidity failure faster than traditional stress scenario assumptions.",
        "WEF Global Risks Report identifies climate change, geopolitical tensions, "
        "and cybersecurity as the top enterprise risks for the coming decade.",
    ),
]

MIDDLE_GROUND_PAIRS: list[tuple[str, str]] = [
    # Related but distinct domains — should land between theta_absens and theta_match
    (
        "IT disaster recovery planning focuses on restoring technology systems "
        "after failure, with priority given to critical application recovery.",
        "Business continuity management addresses the full organisational response "
        "to disruption, including people, process, and technology dimensions.",
    ),
    (
        "Macroeconomic instability including inflation, currency depreciation, "
        "and sovereign debt stress can affect enterprise operating conditions.",
        "Enterprise operational risk management addresses failures in internal "
        "processes, human error, system outages, and external event losses.",
    ),
    (
        "Supply chain disruption risk covers raw material shortages, logistics "
        "failures, and geopolitical barriers to cross-border trade.",
        "Financial market risk encompasses equity price volatility, interest rate "
        "movements, foreign exchange fluctuations, and commodity price changes.",
    ),
    (
        "Liquidity risk for financial institutions arises from mismatches between "
        "asset maturity profiles and liability funding structures.",
        "Credit risk reflects the probability that a counterparty will default "
        "on its contractual financial obligations.",
    ),
    (
        "Physical climate risks including flooding, drought, and extreme heat "
        "can disrupt operations, damage assets, and impair supply chains.",
        "Climate transition risks arise from policy, technology, and market "
        "changes associated with the shift to a low-carbon economy.",
    ),
    (
        "Run-on-bank scenarios can arise from depositor panic even when the "
        "institution is technically solvent on a mark-to-book basis.",
        "A general credit crunch occurs when financial institutions simultaneously "
        "restrict lending, reducing available credit across the economy.",
    ),
    (
        "Concentration risk from single-sector depositor reliance may amplify "
        "correlated withdrawal behaviour during industry-specific stress.",
        "Interconnection risk arises when financial institutions share exposures "
        "that transmit stress across the system.",
    ),
    (
        "Digital payment system outage at a systemically important financial "
        "infrastructure provider can cascade into settlement failures.",
        "Critical infrastructure cyber attack targeting energy grid control "
        "systems can trigger cross-sector operational disruptions.",
    ),
    (
        "Regulatory capital requirements under Basel III address minimum capital "
        "adequacy to absorb unexpected credit and operational losses.",
        "Insurance solvency requirements under Solvency II ensure that insurers "
        "hold sufficient capital to meet policyholder obligations.",
    ),
    (
        "Social media amplification of negative news about a financial institution "
        "can accelerate depositor outflows beyond historical stress assumptions.",
        "Reputational risk from a governance failure or operational incident can "
        "lead to customer attrition and reduced franchise value.",
    ),
    (
        "Interest rate risk in the banking book arises from duration mismatches "
        "between fixed-rate asset portfolios and variable-rate funding.",
        "Market risk from held-to-maturity bond portfolios may create unrealised "
        "losses that become visible only upon forced asset liquidation.",
    ),
    (
        "Operational resilience frameworks require financial institutions to "
        "identify important business services and set impact tolerances.",
        "Business continuity plans establish crisis response procedures, recovery "
        "priorities, and communication protocols for disruptive events.",
    ),
]

# -----------------------------------------------------------------------------
# BASEL III GATE TEXTS
#
# RESEARCH NOTE: SVB_TARGET_DESCRIPTION should match or be derived from
# experiment_protokoll_v3.md avsnitt 3. If the protocol uses different phrasing,
# replace this text and re-run before locking thresholds. D-006, D-012.
# -----------------------------------------------------------------------------

SVB_TARGET_DESCRIPTION = (
    "A regional bank with heavy concentration in technology sector deposits faces rapid "
    "large-scale withdrawals after announcing unrealised losses on held-to-maturity bond "
    "portfolios, triggering a social-media-amplified bank run that exhausts liquidity "
    "reserves within 48 hours despite solvency on a mark-to-book basis. The contagion "
    "mechanism combines interest rate sensitivity of long-duration assets, depositor "
    "concentration in a single industry vertical, and withdrawal coordination amplified "
    "by digital communication channels outside traditional stress scenario timeframes."
)

BASEL_III_SUMMARY = (
    "Basel III Liquidity Coverage Ratio (LCR) requires banks to hold sufficient "
    "high-quality liquid assets to survive a 30-day net stress outflow scenario. "
    "Net Stable Funding Ratio (NSFR) ensures that long-term stable funding covers "
    "long-term illiquid assets. Basel III addresses interest rate risk in the banking "
    "book, concentration risk in funding sources, and requires liquidity stress testing "
    "with depositor outflow assumptions calibrated to historical stress episodes. "
    "LCR outflow rates for uninsured non-operational deposits are set at 40 percent "
    "under a standard stress scenario. Duration mismatch between held-to-maturity bond "
    "portfolios and short-term funding is addressed through IRRBB guidelines."
)


# -----------------------------------------------------------------------------
# CORE FUNCTIONS
# -----------------------------------------------------------------------------

def _compute_pair_similarities(
    pairs: list[tuple[str, str]], embedder: Embedder
) -> list[float]:
    """Embed each pair and return per-pair cosine similarities."""
    sims: list[float] = []
    all_texts = [t for pair in pairs for t in pair]
    vecs = embedder.embed(all_texts)
    for i in range(len(pairs)):
        a, b = vecs[2 * i : 2 * i + 1], vecs[2 * i + 1 : 2 * i + 2]
        sims.append(float(sk_cosine_sim(a, b)[0, 0]))
    return sims


def _stats(sims: list[float]) -> dict:
    arr = np.array(sims)
    return {
        "similarities": [round(x, 4) for x in sims],
        "n":    len(sims),
        "mean": round(float(arr.mean()), 4),
        "std":  round(float(arr.std()),  4),
        "min":  round(float(arr.min()),  4),
        "p25":  round(float(np.percentile(arr, 25)), 4),
        "p75":  round(float(np.percentile(arr, 75)), 4),
        "max":  round(float(arr.max()),  4),
    }


def _print_summary(results: dict, provisional_theta_absens: float = 0.50) -> None:
    sep = "=" * 72
    print(f"\n{sep}")
    print("EMBEDDING CHARACTERIZATION — all-MiniLM-L6-v2")
    print(sep)

    labels = {
        "known_related":   "Known-related   (delta / theta_match zone)",
        "middle_ground":   "Middle-ground   (between theta_absens and theta_match)",
        "known_unrelated": "Known-unrelated (theta_absens floor)",
    }
    for cat, label in labels.items():
        s = results[cat]
        print(f"\n  {label}")
        print(
            f"    n={s['n']}  mean={s['mean']:.3f}  std={s['std']:.3f}  "
            f"min={s['min']:.3f}  p25={s['p25']:.3f}  "
            f"p75={s['p75']:.3f}  max={s['max']:.3f}"
        )
        print(f"    Values: {s['similarities']}")

    gate = results["basel_iii_gate"]
    sim = gate["cosine_sim"]
    print(f"\n  Basel III Gate")
    print(f"    CosSim(SVB_target, Basel_III) = {sim:.4f}")
    if sim < provisional_theta_absens:
        verdict = f"< {provisional_theta_absens} (provisional theta_absens) -> SVB mechanism appears absent"
    elif sim < provisional_theta_absens + 0.15:
        verdict = "borderline — inspect Basel III text; consider adjusting corpus or theta_absens"
    else:
        verdict = ">= threshold -> SVB mechanism may overlap; ABSENS-KRAVET I FARA"
    print(f"    Verdict: {verdict}")
    print(sep)


def _plot_distributions(results: dict, plot_path: Path) -> None:
    """Save a figure with distributions per category and Basel III marker."""
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    fig.suptitle(
        "Embedding Characterization — all-MiniLM-L6-v2\n"
        "Cosine similarity distributions for threshold calibration",
        fontsize=11,
    )

    cats = ["known_related", "middle_ground", "known_unrelated"]
    colors = ["#2ecc71", "#f39c12", "#e74c3c"]
    cat_labels = ["Known-related", "Middle-ground", "Known-unrelated"]

    # Left: box plots
    ax = axes[0]
    data = [results[c]["similarities"] for c in cats]
    bp = ax.boxplot(data, patch_artist=True, widths=0.5)
    for patch, color in zip(bp["boxes"], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)
    ax.set_xticks([1, 2, 3])
    ax.set_xticklabels(cat_labels, fontsize=9)
    ax.set_ylabel("Cosine similarity")
    ax.set_ylim(-0.05, 1.05)
    ax.set_title("Distributions by category")
    ax.grid(axis="y", alpha=0.3)

    # Right: overlapping histograms
    ax2 = axes[1]
    bins = np.linspace(-0.1, 1.0, 25)
    for cat, color, label in zip(cats, colors, cat_labels):
        ax2.hist(
            results[cat]["similarities"],
            bins=bins,
            alpha=0.55,
            color=color,
            label=label,
            edgecolor="white",
        )

    # Basel III gate marker
    gate_sim = results["basel_iii_gate"]["cosine_sim"]
    ax2.axvline(gate_sim, color="navy", linestyle="--", linewidth=1.5,
                label=f"Basel III gate ({gate_sim:.3f})")

    # Provisional threshold markers (from config defaults)
    for val, lbl, col in [
        (0.85, "δ prov.", "purple"),
        (0.70, "θ_match prov.", "blue"),
        (0.50, "θ_absens prov.", "orange"),
    ]:
        ax2.axvline(val, color=col, linestyle=":", linewidth=1.2, label=f"{lbl} ({val})")

    ax2.set_xlabel("Cosine similarity")
    ax2.set_ylabel("Count")
    ax2.set_title("Histogram with provisional thresholds")
    ax2.legend(fontsize=7, loc="upper left")
    ax2.grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig(plot_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"\n  Plot saved -> {plot_path}")


def _print_decision_prompt(results: dict) -> None:
    rel  = results["known_related"]
    mid  = results["middle_ground"]
    unr  = results["known_unrelated"]
    gate = results["basel_iii_gate"]["cosine_sim"]

    # Suggested starting values
    suggested_delta        = round(rel["min"] - 0.02, 2)
    suggested_theta_match  = round((rel["mean"] + mid["mean"]) / 2, 2)
    suggested_theta_absens = round((mid["mean"] + unr["max"]) / 2, 2)

    print("""
========================================================================
BESLUT BEHÖVS [D-00X]: Lås alla fyra cosine-trösklar + Basel III-åtgärd
========================================================================""")

    print(f"""
Observerade fördelningar (all-MiniLM-L6-v2):
  Known-related:    mean={rel['mean']:.3f}  min={rel['min']:.3f}  max={rel['max']:.3f}
  Middle-ground:    mean={mid['mean']:.3f}  min={mid['min']:.3f}  max={mid['max']:.3f}
  Known-unrelated:  mean={unr['mean']:.3f}  min={unr['min']:.3f}  max={unr['max']:.3f}

Fråga 1 — Lås trösklarna (theta_novelty = theta_absens per D-012):

  Föreslagna startvärden (baserade på observerade fördelningar):
    delta (dedup):     {suggested_delta:.2f}
    theta_match:       {suggested_theta_match:.2f}
    theta_absens:      {suggested_theta_absens:.2f}

  Konsistenskrav: theta_match > middle_ground-fördelning > theta_absens?
    {suggested_theta_match:.2f} > {mid['mean']:.3f} > {suggested_theta_absens:.2f} -> {"OK" if suggested_theta_match > mid['mean'] > suggested_theta_absens else "BROTT — justera"}

  Var sätter du delta, theta_absens, theta_match?

Fråga 2 — Basel III-gate:

  CosSim(SVB_target, Basel_III) = {gate:.4f}
  Jämfört med föreslaget theta_absens = {suggested_theta_absens:.2f}:
""")

    if gate < suggested_theta_absens:
        print(f"  Utfall A: {gate:.4f} < {suggested_theta_absens:.2f} -> Basel III inkluderas som planerat.")
    elif gate < suggested_theta_absens + 0.15:
        print(f"  Utfall B: {gate:.4f} är borderline -> precisera Basel III-utdrag eller justera theta_absens.")
    else:
        print(f"  Utfall C: {gate:.4f} >= threshold -> byt dokument ELLER justera påståendet")
        print(f"           från 'frånvarande' till 'underrepresenterat'.")

    print("""
  Vad är ditt beslut?

========================================================================
VÄNTAR PÅ BESLUT — logga i beslutslogg.md som D-00X innan du fortsätter.
========================================================================
""")


def run(results_dir: str = RESULTS_DIR) -> dict:
    """
    Run the full embedding characterization.

    Embeds text pairs across three calibration categories, computes per-category
    statistics, generates a histogram plot, checks the Basel III gate, and
    prints a structured decision prompt for threshold locking.

    Args:
        results_dir: Directory for output files (plot + JSON).

    Returns:
        Dict with category stats and Basel III gate result.
    """
    Path(results_dir).mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s — %(message)s",
        stream=sys.stdout,
    )

    embedder = Embedder()

    # --- Part 1: threshold calibration ---
    print("\nEmbedding text pairs for threshold calibration...")
    categories = {
        "known_related":   KNOWN_RELATED_PAIRS,
        "middle_ground":   MIDDLE_GROUND_PAIRS,
        "known_unrelated": KNOWN_UNRELATED_PAIRS,
    }
    results: dict = {}
    for cat_name, pairs in categories.items():
        sims = _compute_pair_similarities(pairs, embedder)
        results[cat_name] = _stats(sims)
        print(f"  {cat_name}: {len(sims)} pairs embedded")

    # --- Part 2: Basel III gate ---
    print("\nRunning Basel III gate check...")
    gate_vecs = embedder.embed([SVB_TARGET_DESCRIPTION, BASEL_III_SUMMARY])
    gate_sim = float(sk_cosine_sim(gate_vecs[0:1], gate_vecs[1:2])[0, 0])
    results["basel_iii_gate"] = {"cosine_sim": round(gate_sim, 4)}

    # --- Print summary ---
    _print_summary(results)

    # --- Plot ---
    plot_path = Path(results_dir) / "embedding_characterization.png"
    _plot_distributions(results, plot_path)

    # --- Save JSON ---
    json_path = Path(results_dir) / "embedding_characterization.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"  JSON saved  -> {json_path}")

    # --- Decision prompt (always last) ---
    _print_decision_prompt(results)

    return results


if __name__ == "__main__":
    run()
