# D-039: H7 ytlig textstatistik-kontroll (research_open_problems_v1_4, novelty_concepts_v4 §11)
# Fråga: förklaras rho(instability, AnomalyScore)=+0.260 (D-035) av ytlig textstatistik
# (ordlängd, meningsantal, andel sällsynta ord) snarare än begreppsmässig novelty?
# Datakälla: resample_run_20260627T182541Z_complete.json (D-035, 700 scenarier, 4 tau-punkter)
# Inga nya API-anrop. Inga ändringar i instability-formeln.

import json
import logging
import math
import re
import sys
from pathlib import Path

# Force UTF-8 output on Windows (avoids cp1252 UnicodeEncodeError for rho etc.)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
from scipy import stats
from sklearn.metrics.pairwise import cosine_similarity
from wordfreq import word_frequency

from analysis.diversity import _l2_normalize
from analysis.instability_tool import InstabilityTool
from processing.corpus_loader import CorpusLoader
from processing.embedder import Embedder

logger = logging.getLogger(__name__)

# Tröskel för "sällsynt ord": frekvens < RARE_THRESHOLD i engelska
# wordfreq-skalan: vanliga ord (the, risk) ~ 0.01–0.001; sällsynta tekniska ~ < 0.00001
RARE_THRESHOLD = 1e-5


def _surface_stats(text: str) -> dict:
    words = re.findall(r"[a-zA-Z']+", text.lower())
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    if not words:
        return {"word_count": 0, "avg_word_length": 0.0,
                "sentence_count": len(sentences), "rare_word_fraction": 0.0}
    rare = sum(1 for w in words if word_frequency(w, "en") < RARE_THRESHOLD)
    return {
        "word_count": len(words),
        "avg_word_length": sum(len(w) for w in words) / len(words),
        "sentence_count": len(sentences),
        "rare_word_fraction": rare / len(words),
    }


def _spearman_ci(x, y):
    pairs = [(a, b) for a, b in zip(x, y)
             if not (math.isnan(a) or math.isnan(b))]
    if len(pairs) < 5:
        return float("nan"), float("nan"), (float("nan"), float("nan"))
    xs, ys = zip(*pairs)
    n = len(xs)
    rho, p = stats.spearmanr(xs, ys)
    z = 0.5 * math.log((1 + rho) / (1 - rho + 1e-12))
    se = 1.0 / math.sqrt(n - 3)
    z_crit = stats.norm.ppf(0.975)
    return float(rho), float(p), (math.tanh(z - z_crit * se), math.tanh(z + z_crit * se))


def run(resample_path: str, steg: int = 1) -> None:
    """
    steg=1: Steg 1 — visa exempel-output för 5 scenarier, STOPPA.
    steg=2: Steg 1+2 — kör hela analysen, visa korrelationstabell.
    """
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")

    with open(resample_path, encoding="utf-8") as f:
        results = json.load(f)

    # -----------------------------------------------------------------------
    # STEG 1 — Beräkna ytlig textstatistik, visa 5 exempel
    # -----------------------------------------------------------------------
    print("\n" + "=" * 68)
    print("STEG 1 — Ytlig textstatistik (H7, D-039)")
    print(f"  Datakälla: {Path(resample_path).name} ({len(results)} poster)")
    print(f"  Rare-ord-tröskel: wordfreq(en) < {RARE_THRESHOLD:.0e}")
    print("=" * 68)

    # Samla alla unika scenariotextter med cell_tau
    text_tau: list[tuple[str, float]] = []
    seen: set[str] = set()
    for r in results:
        tau = float(r["cell_tau"])
        for t in r.get("scenarios", []):
            t = t.strip()
            if t and t not in seen:
                text_tau.append((t, tau))
                seen.add(t)

    all_texts = [t for t, _ in text_tau]
    print(f"\n  Unika scenarier: {len(all_texts)}")

    # Beräkna statistik för alla
    surface = [_surface_stats(t) for t in all_texts]
    stat_names = ["word_count", "avg_word_length", "sentence_count", "rare_word_fraction"]

    print("\n  Exempel-output (5 scenarier):")
    print(f"  {'#':>3}  {'tau':>4}  {'wc':>5}  {'awl':>5}  {'sc':>3}  {'rwf':>5}  "
          f"text (första 70 tecken)")
    print("  " + "-" * 100)
    for i, (text, tau) in enumerate(text_tau[:5]):
        s = surface[i]
        preview = text.replace("\n", " ")[:70]
        print(f"  {i+1:>3}  {tau:>4.1f}  {s['word_count']:>5}  {s['avg_word_length']:>5.2f}  "
              f"{s['sentence_count']:>3}  {s['rare_word_fraction']:>5.3f}  {preview}")

    print("\n  STOPPA: verifiera att statistiken ser rimlig ut. Kör med --steg 2 för full analys.")

    if steg < 2:
        return

    # -----------------------------------------------------------------------
    # STEG 2 — Beräkna instability + AnomalyScore, korrelera mot textstatistik
    # -----------------------------------------------------------------------
    print("\n" + "=" * 68)
    print("STEG 2 — Korrelation textstatistik × instability × AnomalyScore")
    print("=" * 68)

    # Ladda corpus FÖRST (pdfplumber, ~2 min) — fail fast om det misslyckas
    print("\n  [1/4] Laddar corpus-PDFs …", flush=True)
    embedder = Embedder()
    loader = CorpusLoader()
    corpus_docs = loader.load()
    corpus_embs_raw, _ = loader.get_embeddings(corpus_docs, embedder)
    corpus_embs_norm = _l2_normalize(corpus_embs_raw)
    print(f"  [1/4] Klar — {len(corpus_docs)} dok, {corpus_embs_raw.shape[0]} chunks", flush=True)

    # Instability (samma formel som hi_robustness_analysis.py)
    print("\n  [2/4] Beräknar cross-draw instability (4 celler) …", flush=True)
    tool = InstabilityTool(embedder)
    cells = tool.compute_cells(results)
    print("  [2/4] Klar", flush=True)

    instab_by_text: dict[str, float] = {}
    for cell in cells:
        for s in cell.scenarios:
            if not math.isnan(s.instability):
                instab_by_text[s.text] = s.instability

    # AnomalyScore — corpus-embeddings redan laddade; scenario-embeddings i Embedder-cache
    print(f"\n  [3/4] Beräknar AnomalyScore för {len(all_texts)} texter …", flush=True)
    raw = embedder.embed(all_texts)
    norm = _l2_normalize(raw)
    sims = cosine_similarity(norm, corpus_embs_norm)
    anom_scores = (1.0 - sims.max(axis=1)).tolist()
    anom_by_text = dict(zip(all_texts, anom_scores))

    # Bygg analysvektor (kräver att ALLA tre värden finns)
    records = []
    for i, (text, _) in enumerate(text_tau):
        instab = instab_by_text.get(text)
        anom = anom_by_text.get(text)
        if instab is not None and anom is not None:
            records.append((surface[i], instab, anom))

    n_valid = len(records)
    print(f"  Giltiga poster (instab + anom + stats): {n_valid}")

    stat_vecs = {name: [r[0][name] for r in records] for name in stat_names}
    instab_vec = [r[1] for r in records]
    anom_vec   = [r[2] for r in records]

    # Korrelationstabellen
    print(f"\n  Spearman rho och 95%-CI (N={n_valid})")
    print(f"\n  {'Textstatistik':25}  {'rho(stat,instab)':>16}  {'CI':>20}  "
          f"{'rho(stat,anom)':>15}  {'CI':>20}")
    print("  " + "-" * 104)

    results_table = []
    for name in stat_names:
        v = stat_vecs[name]
        rho_i, p_i, ci_i = _spearman_ci(v, instab_vec)
        rho_a, p_a, ci_a = _spearman_ci(v, anom_vec)
        ci_i_str = f"[{ci_i[0]:+.3f}, {ci_i[1]:+.3f}]"
        ci_a_str = f"[{ci_a[0]:+.3f}, {ci_a[1]:+.3f}]"
        print(f"  {name:25}  {rho_i:>+16.4f}  {ci_i_str:>20}  {rho_a:>+15.4f}  {ci_a_str:>20}")
        results_table.append((name, rho_i, ci_i, rho_a, ci_a))

    # Steg 3 — Pre-registrerad tolkning
    print("\n" + "=" * 68)
    print("STEG 3 — Pre-registrerad tolkning")
    print("=" * 68)

    max_rho_instab = max(abs(r[1]) for r in results_table)
    max_rho_anom   = max(abs(r[3]) for r in results_table)
    strong_instab  = max_rho_instab > 0.35
    strong_anom    = max_rho_anom   > 0.35
    all_weak       = max_rho_instab < 0.15 and max_rho_anom < 0.15

    print(f"\n  max|rho(stat, instability)|  = {max_rho_instab:.3f}  "
          f"{'(stark >0.35)' if strong_instab else '(svag)'}")
    print(f"  max|rho(stat, AnomalyScore)| = {max_rho_anom:.3f}  "
          f"{'(stark >0.35)' if strong_anom else '(svag)'}")
    print()

    if all_weak:
        print("  MÖNSTER: Alla |ρ| < 0.15 mot BÅDA målvariabler.")
        print("  TOLKNING: Ytlig textstatistik förklarar inte H-I:s resultat på ett enkelt")
        print("  sätt. H7 kvarstår öppen men DENNA specifika confounder är kraftigt")
        print("  försvagad som förklaring.")
    elif strong_instab and not strong_anom:
        print("  MÖNSTER: Stark korrelation mot INSTABILITY men INTE mot AnomalyScore.")
        print("  TOLKNING: Instabilitet är delvis ett format-mått; biasen delas ej av AnomalyScore.")
        print("  Nyansera H-I-resultatet men avfärda det inte.")
    elif strong_instab and strong_anom:
        print("  MÖNSTER: Stark korrelation mot BÅDA.")
        print("  TOLKNING: Allvarligare — instrument och facit delar ytlig bias.")
        print("  Stödjer P1 (cirkularitetsrisken). Nämns explicit i diskussionskapitlet.")
    else:
        print("  MÖNSTER: Blandat / svagt. Rapporteras ärligt som inkonklusivt tillägg till H7.")

    print()
    print("  STOPPA — invänta Vincent: godkänn D-039-loggning och ev. rapport-formulering.")
    print("=" * 68)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="H7 ytlig textstatistik-kontroll (D-039)")
    parser.add_argument("resample_json", help="Sökväg till resample_run_*_complete.json")
    parser.add_argument("--steg", type=int, default=1, choices=[1, 2],
                        help="1=exempel-output (default), 2=full analys")
    args = parser.parse_args()
    run(args.resample_json, steg=args.steg)
