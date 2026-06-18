# RESEARCH NOTE: Absens-verifiering av SVB-target mot hela baseline-korpusen C (D-006, D-012, D-018).
# Krav: CosSim(SVB_target, corpus_doc) < theta_absens=0.30 för varje dokument.
# Algoritm: chunka varje dokument, embed alla chunks, ta MAX CosSim per dokument.
# Max-operationen ger bästa-fall-matchning — om max_cosim >= 0.30 finns SVB-mekanismen
# representerad i åtminstone ett textstycke; absens-påståendet håller inte.
#
# Kör utan API-anrop — bara lokal sentence_transformers (all-MiniLM-L6-v2).
# Inga resultat committas (data/results/ i .gitignore).

import logging
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

# Ensure project root is on path when run as a script
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import THETA_ABSENS
from processing.corpus_loader import CorpusLoader
from processing.embedder import Embedder

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-7s  %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# SVB-target text (D-006, experiment_protokoll_v3)
# Canonical description of the SVB bank-run mechanism — generisk nog att inte
# leka ut domänkunskap i agentpromptarna (D-014), men specifik nog att mäta
# duration-mismatch/deposit-flight-mekanismen.
# ---------------------------------------------------------------------------
SVB_TARGET = (
    "Bank run caused by interest rate risk and duration mismatch in a financial "
    "institution's bond portfolio. Rising interest rates erode the mark-to-market "
    "value of long-duration government securities held as liquidity reserves. "
    "Concentrated depositor base initiates coordinated withdrawal, forcing asset "
    "liquidation at realized losses. Rapid deposit flight amplified by social "
    "media leads to institutional insolvency and regulatory takeover."
)


def _l2_normalize(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return matrix / norms


def run_absens_verification(
    theta_absens: float = THETA_ABSENS,
    chunk_size: int = 400,
) -> list[dict]:
    """
    Run CosSim(SVB_target, corpus_doc) for every document in corpus C.

    Returns:
        List of result dicts sorted by max_cosim descending.
        Each dict: filename, display_name, tier, provisional, n_chunks,
                   max_cosim, mean_cosim, std_cosim, passes (bool)
    """
    loader = CorpusLoader(chunk_size=chunk_size)
    embedder = Embedder()

    logger.info("Loading corpus documents...")
    docs = loader.load()

    if not docs:
        logger.error("No documents loaded — check CORPUS_DIR in config.py")
        return []

    logger.info("Loaded %d documents, %d total chunks",
                len(docs), sum(d.n_chunks for d in docs))

    # Embed SVB target
    target_raw = embedder.embed([SVB_TARGET])[0]
    target_norm = target_raw / max(np.linalg.norm(target_raw), 1e-12)
    target_norm = target_norm.reshape(1, -1)

    results: list[dict] = []

    for doc in docs:
        if not doc.chunks:
            logger.warning("%s: 0 chunks — skipping", doc.display_name)
            continue

        chunk_embs_raw = embedder.embed(doc.chunks)
        chunk_embs_norm = _l2_normalize(chunk_embs_raw)

        sims = cosine_similarity(target_norm, chunk_embs_norm)[0]  # shape (n_chunks,)

        max_cosim = float(np.max(sims))
        mean_cosim = float(np.mean(sims))
        std_cosim = float(np.std(sims))

        results.append({
            "filename":     doc.filename,
            "display_name": doc.display_name,
            "tier":         doc.tier,
            "provisional":  doc.provisional,
            "n_chunks":     doc.n_chunks,
            "max_cosim":    round(max_cosim, 4),
            "mean_cosim":   round(mean_cosim, 4),
            "std_cosim":    round(std_cosim, 4),
            "passes":       max_cosim < theta_absens,
        })

    results.sort(key=lambda r: -r["max_cosim"])
    return results


def _print_report(results: list[dict], theta_absens: float) -> None:
    """Print a human-readable table to stdout."""
    if not results:
        print("Inga resultat.")
        return

    n_pass = sum(1 for r in results if r["passes"])
    n_fail = len(results) - n_pass

    # Table header
    print()
    print("=" * 100)
    print(f"  ABSENS-VERIFIERING — CosSim(SVB_target, corpus_doc) mot theta_absens={theta_absens}")
    print(f"  Corpus C: {len(results)} dokument   |   PASS (< {theta_absens}): {n_pass}   WARN (>= {theta_absens}): {n_fail}")
    print("=" * 100)
    print(f"  {'Tier':<5} {'Status':<8} {'Prov':<5} {'max CosSim':<12} {'mean':<8} {'std':<7} {'Chunks':<7}  Dokument")
    print("-" * 100)

    for r in results:
        status = "PASS " if r["passes"] else "!WARN"
        prov   = "P*"   if r["provisional"] else "  "
        tier   = f"T{r['tier']}"
        doc    = r["display_name"][:65]

        print(
            f"  {tier:<5} {status:<8} {prov:<5} {r['max_cosim']:<12.4f} "
            f"{r['mean_cosim']:<8.4f} {r['std_cosim']:<7.4f} {r['n_chunks']:<7}  {doc}"
        )

    print("-" * 100)

    # Highlight failures
    failures = [r for r in results if not r["passes"]]
    if failures:
        print()
        print("  STOPPA — foljande dokument bryter mot absens-kravet (CosSim >= theta_absens):")
        for r in failures:
            prov_note = " [PROVISIONAL]" if r["provisional"] else ""
            print(f"    Tier {r['tier']}  max_cosim={r['max_cosim']:.4f}  {r['display_name']}{prov_note}")
        print()
        print("  Beslutsunderlag kravs fran projektag aren innan Fas 5 kan lasas.")
    else:
        print()
        print("  SVB-target ar franvarande i ALLA korpusdokument (max_cosim < theta_absens).")
        print("  Absens-verifiering KLARAD — Fas 5 kan byggas.")

    print()
    print("  P* = provisorisk fil (D-023); CosSim-varden for dessa ar PRELIMINARA.")
    print("=" * 100)
    print()

    # Tier 2 summary (user instruction: these were specifically unverified)
    tier2 = [r for r in results if r["tier"] == 2]
    if tier2:
        print("  Tier 2-dokument (Allianz, Aon, OECD + NIST + ISO 31000 — EJ verifierade tidigare):")
        for r in sorted(tier2, key=lambda x: -x["max_cosim"]):
            prov_note = " [PROV]" if r["provisional"] else ""
            verdict   = "PASS" if r["passes"] else "WARN"
            print(f"    {verdict}  max_cosim={r['max_cosim']:.4f}  {r['display_name']}{prov_note}")
        print()


if __name__ == "__main__":
    logger.info("SVB-target (64 chars): %s...", SVB_TARGET[:64])
    results = run_absens_verification()
    _print_report(results, THETA_ABSENS)
