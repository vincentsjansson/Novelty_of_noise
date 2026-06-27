# D-034: H-I robusthetsanalys — 4 tau-punkter, R=35.
# Implementerar Steg 3-5 ur D-034-specen:
#   Steg 3: instability per cell (4 rader)
#   Steg 4: monotonicitetsanalys
#   Steg 5: Layer 2 rho(instability, AnomalyScore) per cell + poolat, med CI
#            Jämförelse mot D-030:s gamla siffror.
# Ingen H-S, inga ankare, ingen surprise_tool. Rör ej formeln (D-034).

import json
import logging
import math
import sys

import numpy as np
from scipy import stats
from sklearn.metrics.pairwise import cosine_similarity

from analysis.diversity import _l2_normalize
from analysis.instability_tool import InstabilityTool
from config import RESAMPLE_CELLS
from processing.corpus_loader import CorpusLoader
from processing.embedder import Embedder

logger = logging.getLogger(__name__)

# D-030-referensvärden för jämförelse (Steg 5)
D030_POOLED_RHO   = 0.249
D030_POOLED_CI    = (0.114, 0.375)
D030_POOLED_N     = 200
D030_TAU02_RHO    = 0.095
D030_TAU02_CI     = (-0.103, 0.286)
D030_TAU09_RHO    = 0.343
D030_TAU09_CI     = (0.157, 0.506)


def _spearman_with_ci(x, y):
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
    ci_low = math.tanh(z - z_crit * se)
    ci_hi  = math.tanh(z + z_crit * se)
    return float(rho), float(p), (ci_low, ci_hi)


def _compute_anomaly_scores(texts, embedder, corpus_embs_norm):
    if not texts:
        return []
    raw = embedder.embed(texts)
    norm = _l2_normalize(raw)
    sims = cosine_similarity(norm, corpus_embs_norm)
    return (1.0 - sims.max(axis=1)).tolist()


def run(resample_path: str) -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    with open(resample_path, encoding="utf-8") as f:
        results = json.load(f)
    print(f"\nLaser: {resample_path} ({len(results)} poster)")

    # Ladda embedder + corpus
    embedder = Embedder()
    loader = CorpusLoader()
    corpus_docs = loader.load()
    corpus_embs_raw, _ = loader.get_embeddings(corpus_docs, embedder)
    corpus_embs_norm = _l2_normalize(corpus_embs_raw)

    # -----------------------------------------------------------------------
    # Steg 3 — instability per cell
    # -----------------------------------------------------------------------
    print("\n" + "=" * 60)
    print("STEG 3 — Instability per cell (4 tau-punkter)")
    print("=" * 60)

    tool = InstabilityTool(embedder)
    cells = tool.compute_cells(results)

    print(f"\n  {'tau':>5}  {'N':>5}  {'mean_instab':>12}  {'std':>8}")
    print("  " + "-" * 38)
    for c in cells:
        print(f"  {c.tau:>5.1f}  {c.n_scenarios:>5}  {c.mean_instability:>12.4f}"
              f"  {c.std_instability:>8.4f}")

    # -----------------------------------------------------------------------
    # Steg 4 — Monotonicitetskontroll
    # -----------------------------------------------------------------------
    print("\n" + "=" * 60)
    print("STEG 4 — Monotonicitetskontroll")
    print("=" * 60)

    taus = [c.tau for c in cells]
    means = [c.mean_instability for c in cells]
    strictly_increasing = all(means[i] < means[i+1] for i in range(len(means)-1))

    print("\n  Sekvens mean_instability(tau):")
    for tau, m in zip(taus, means):
        print(f"    tau={tau:.1f}: {m:.4f}")

    if strictly_increasing:
        print("\n  Strikt stigande over alla 4 punkter: JA")
    else:
        print("\n  Strikt stigande over alla 4 punkter: NEJ")
        for i in range(len(means)-1):
            if means[i] >= means[i+1]:
                print(f"  -> Brott: tau={taus[i]:.1f} ({means[i]:.4f}) >= "
                      f"tau={taus[i+1]:.1f} ({means[i+1]:.4f})")

    # -----------------------------------------------------------------------
    # Steg 5 — Layer 2: rho(instability, AnomalyScore) per cell + poolat
    # -----------------------------------------------------------------------
    print("\n" + "=" * 60)
    print("STEG 5 — Layer 2: rho(instability, AnomalyScore)")
    print("=" * 60)

    # Samla unika texter + AnomalyScore
    all_texts_set = []
    seen = set()
    for r in results:
        for t in r.get("scenarios", []):
            t = t.strip()
            if t and t not in seen:
                all_texts_set.append(t)
                seen.add(t)
    print(f"\n  Beraknar AnomalyScore for {len(all_texts_set)} unika texter ...")
    anomaly_by_text = dict(zip(
        all_texts_set,
        _compute_anomaly_scores(all_texts_set, embedder, corpus_embs_norm)
    ))

    print(f"\n  {'':25}  {'rho':>7}  {'p':>7}  {'CI_low':>8}  {'CI_hi':>7}  {'N':>5}")
    print("  " + "-" * 65)

    pooled_instab, pooled_anom = [], []
    per_cell_rho = {}

    for cell in cells:
        ci_list, ca_list = [], []
        for s in cell.scenarios:
            anom = anomaly_by_text.get(s.text)
            if anom is not None and not math.isnan(s.instability):
                ci_list.append(s.instability)
                ca_list.append(anom)
                pooled_instab.append(s.instability)
                pooled_anom.append(anom)
        rho, p, ci = _spearman_with_ci(ci_list, ca_list)
        per_cell_rho[cell.tau] = (rho, p, ci, len(ci_list))
        label = f"tau={cell.tau:.1f}"
        print(f"  {label:25}  {rho:>+7.4f}  {p:>7.4f}  {ci[0]:>+8.4f}  {ci[1]:>+7.4f}  {len(ci_list):>5}")

    rho_p, p_p, ci_p = _spearman_with_ci(pooled_instab, pooled_anom)
    n_p = len(pooled_instab)
    print(f"  {'Poolat':25}  {rho_p:>+7.4f}  {p_p:>7.4f}  {ci_p[0]:>+8.4f}  {ci_p[1]:>+7.4f}  {n_p:>5}")

    # Jämförelse mot D-030
    print("\n  --- Jämforelse mot D-030 ---")
    print(f"  {'':25}  {'rho_D030':>9}  {'CI_D030':>18}  {'rho_D034':>9}  {'CI_D034':>18}")
    print("  " + "-" * 85)

    def _fmt_ci(ci): return f"[{ci[0]:+.3f}, {ci[1]:+.3f}]"
    def _ci_width(ci): return ci[1] - ci[0]

    # tau=0.2
    rho02, _, ci02, n02 = per_cell_rho.get(0.2, (float("nan"), None, (float("nan"), float("nan")), 0))
    print(f"  {'tau=0.2':25}  {D030_TAU02_RHO:>+9.3f}  {_fmt_ci(D030_TAU02_CI):>18}"
          f"  {rho02:>+9.3f}  {_fmt_ci(ci02):>18}")

    # tau=0.9
    rho09, _, ci09, n09 = per_cell_rho.get(0.9, (float("nan"), None, (float("nan"), float("nan")), 0))
    print(f"  {'tau=0.9':25}  {D030_TAU09_RHO:>+9.3f}  {_fmt_ci(D030_TAU09_CI):>18}"
          f"  {rho09:>+9.3f}  {_fmt_ci(ci09):>18}")

    # Poolat
    print(f"  {'Poolat':25}  {D030_POOLED_RHO:>+9.3f}  {_fmt_ci(D030_POOLED_CI):>18}"
          f"  {rho_p:>+9.3f}  {_fmt_ci(ci_p):>18}")

    print()
    # CI-bredd
    print(f"  CI-bredd tau=0.9: D-030={_ci_width(D030_TAU09_CI):.3f}  D-034={_ci_width(ci09):.3f}"
          f"  -> {'smalare' if _ci_width(ci09) < _ci_width(D030_TAU09_CI) else 'bredare eller lika'}")
    print(f"  CI-bredd poolat:  D-030={_ci_width(D030_POOLED_CI):.3f}  D-034={_ci_width(ci_p):.3f}"
          f"  -> {'smalare' if _ci_width(ci_p) < _ci_width(D030_POOLED_CI) else 'bredare eller lika'}")

    in_old_ci_09 = D030_TAU09_CI[0] <= rho09 <= D030_TAU09_CI[1]
    in_old_ci_p  = D030_POOLED_CI[0] <= rho_p <= D030_POOLED_CI[1]
    print(f"  Nytt tau=0.9-estimat inom D-030:s CI: {'JA' if in_old_ci_09 else 'NEJ'}")
    print(f"  Nytt poolat estimat inom D-030:s CI:  {'JA' if in_old_ci_p  else 'NEJ'}")

    print("\n" + "=" * 60)
    print("Steg 3-5 klart. STOPPA — invanta gemensam bedömning (Steg 6).")
    print("=" * 60)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Användning: python hi_robustness_analysis.py <resample_run_*_complete.json>")
        sys.exit(1)
    run(sys.argv[1])
