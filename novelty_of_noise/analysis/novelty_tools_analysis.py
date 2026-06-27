# Building novelty_tools_analysis.py:
# Kör Layer 1+2+3 för D-030:s korpusfria novelty-verktyg (H-I + H-S).
# Pre-registrerad tolkningstabell i D-030 §7 är normativ — ingen tolkning görs
# utanför den. Alla STOPPA-grindar rapporteras och avslutar skriptet om Layer 1 faller
# (Layer 2 körs INTE om Layer 1 fallat). Utgör underlag för D-033.
#
# RESEARCH NOTE: ρ(H-I, AnomalyScore) rapporteras BÅDE poolat OCH per cell (τ=0.2,
# τ=0.9) för att detektera τ-confounder (hög τ → hög instabilitet OCH möjligen
# högre AnomalyScore). H-S diagnostiseras för längd-confounder (PPL ~ n_tokens)
# och NOVEL vs NONSENS separeras explicit (konfabuleringstest, D-030 §1.2).

import json
import logging
import math
import sys
from pathlib import Path

import numpy as np
from scipy import stats
from sklearn.linear_model import LinearRegression
from sklearn.metrics.pairwise import cosine_similarity

from analysis.diversity import _l2_normalize
from analysis.instability_tool import CellInstability, InstabilityTool
from analysis.surprise_tool import SurpriseTool
from config import (
    ANCHOR_FILE,
    SURPRISE_LM_NAME,
    SURPRISE_LM_REVISION,
)
from processing.corpus_loader import CorpusLoader
from processing.embedder import Embedder

logger = logging.getLogger(__name__)

CI_ALPHA = 0.05  # 95%-CI


# ---------------------------------------------------------------------------
# Hjälpfunktioner
# ---------------------------------------------------------------------------

def _spearman_with_ci(
    x: list[float], y: list[float]
) -> tuple[float, float, tuple[float, float]]:
    """
    Returnerar (ρ, p, (ci_low, ci_high)) med Fisher-z 95%-CI.
    Filtrerar bort NaN-par.
    """
    pairs = [(a, b) for a, b in zip(x, y)
             if not (math.isnan(a) or math.isnan(b))]
    if len(pairs) < 5:
        return float("nan"), float("nan"), (float("nan"), float("nan"))
    xs, ys = zip(*pairs)
    n = len(xs)
    rho, p = stats.spearmanr(xs, ys)
    # Fisher-z CI
    z = 0.5 * math.log((1 + rho) / (1 - rho + 1e-12))
    se = 1.0 / math.sqrt(n - 3)
    z_crit = stats.norm.ppf(1 - CI_ALPHA / 2)
    ci_low = math.tanh(z - z_crit * se)
    ci_hi = math.tanh(z + z_crit * se)
    return float(rho), float(p), (ci_low, ci_hi)


def _print_rho(label: str, rho: float, p: float,
               ci: tuple[float, float], n: int) -> None:
    lo, hi = ci
    print(f"  {label}: ρ={rho:+.4f}  p={p:.4f}  95%-CI=[{lo:+.4f}, {hi:+.4f}]  N={n}")


def _outcome_label(layer1_pass: bool, rho: float, ci: tuple[float, float]) -> str:
    """Utfallsmatrisplacering per D-030 §7."""
    if not layer1_pass:
        return "INKONKLUSIVT (Layer 1 faller — tolka ej Layer 2)"
    lo, hi = ci
    ci_narrow = (hi - lo) < 0.5  # heuristik: smalt CI → kraftfullt test
    if lo > 0.1:  # CI utesluter ~0 på positiv sida
        return "PASS — korpusfri signal spårar corpus-novelty (positivt fynd)"
    elif ci_narrow and abs(rho) < 0.15:
        return "STRUKTURELLT FYND — signal är äkta men spårar INTE corpus-novelty (rent negativt)"
    else:
        return "INKONKLUSIVT — brett CI, kräver större N"


# ---------------------------------------------------------------------------
# AnomalyScore för råa (icke-deduplicerade) scenario-texter
# ---------------------------------------------------------------------------

def _compute_anomaly_scores(
    texts: list[str],
    embedder: Embedder,
    corpus_embs_norm: np.ndarray,
) -> list[float]:
    """Beräkna 1 − max CosSim(e_j, corpus) för varje text."""
    if not texts:
        return []
    raw = embedder.embed(texts)
    norm = _l2_normalize(raw)
    sims = cosine_similarity(norm, corpus_embs_norm)  # (n_texts, n_corpus)
    return (1.0 - sims.max(axis=1)).tolist()


# ---------------------------------------------------------------------------
# Layer A — LM-sanity på ankare (STOPPA-grind 1)
# ---------------------------------------------------------------------------

def run_anchor_sanity(
    surprise_tool: SurpriseTool,
    anchor_path: str = ANCHOR_FILE,
) -> tuple[bool, bool]:
    """
    STOPPA-grind 1: Kör H-S på ankare, rapportera alla PPL-värden per grupp.

    Returns:
        (layer1_4b_pass, confab_sep) — separata booleans per kriterium.
        layer1_4b_pass: MUNDANE-max < NOVEL-median (Layer 1 grinden).
        confab_sep:     NOVEL-max < NONSENS-median (4c; fynd, inte grind per D-032-beslut).
    """
    print("\n" + "=" * 60)
    print("STOPPA-GRIND 1 — Lokal LM-sanity på ankare (D-030 §9.2)")
    print("=" * 60)

    with open(anchor_path, encoding="utf-8") as f:
        anchors = json.load(f)

    groups = {k: v for k, v in anchors.items() if k != "_meta"}
    ppl_by_group: dict[str, list[float]] = {}

    for group, texts in groups.items():
        scores = surprise_tool.score_texts(texts)
        ppls = [s.perplexity for s in scores]
        ppl_by_group[group] = ppls
        print(f"\n  Grupp: {group.upper()}")
        for i, (text, s) in enumerate(zip(texts, scores)):
            trunc = " [TRUNKERAD]" if s.truncated else ""
            print(f"    [{i}] PPL={s.perplexity:.1f}  tokens={s.n_tokens}{trunc}")
            print(f"        {text[:80]}...")

    mundane = ppl_by_group.get("mundane", [])
    novel = ppl_by_group.get("novel", [])
    nonsense = ppl_by_group.get("nonsense", [])

    # Sammanfattning
    print("\n  --- Sammanfattning ---")
    for g, ppls in ppl_by_group.items():
        if ppls:
            print(f"  {g:10s}: min={min(ppls):.1f}  median={np.median(ppls):.1f}"
                  f"  max={max(ppls):.1f}")

    # PASS-kriterium 4b: MUNDANE-max < NOVEL-median
    mundane_max = max(mundane) if mundane else float("inf")
    novel_median = float(np.median(novel)) if novel else float("-inf")
    layer1_pass = mundane_max < novel_median

    print(f"\n  Pass-kriterium (4b): MUNDANE-max ({mundane_max:.1f}) < "
          f"NOVEL-median ({novel_median:.1f})")
    print(f"  Layer 1 H-S: {'PASS' if layer1_pass else 'FALLER'}")

    # Konfabuleringstest 4c: NOVEL-max vs NONSENS-median (fynd, INTE grind — D-032-beslut)
    confab_sep = True
    if nonsense:
        novel_max = max(novel) if novel else float("-inf")
        nonsense_median = float(np.median(nonsense))
        confab_sep = novel_max < nonsense_median
        print(f"\n  Konfabuleringstest (4c): NOVEL-max ({novel_max:.1f}) < "
              f"NONSENS-median ({nonsense_median:.1f})")
        if confab_sep:
            print("  → Instrumentet skiljer novelty från konfabulering. Starkt stöd.")
        else:
            print("  → [FYND] NOVEL ≈ NONSENS — PPL-instrumentet kan inte skilja novelty")
            print("    från konfabulering med denna LM-modell. Loggas i D-033 (D-030 §1.2).")
            print("    Fortsatt till Layer 2 per beslut 2026-06-27; brasklapp fojs till")
            print("    Layer 2 H-S-rapporten. Ingen modellbyte (alternativ C valt).")

    if not layer1_pass:
        print("\n  *** Layer 1 (4b) FALLER — MUNDANE-max >= NOVEL-median. ***")

    return layer1_pass, confab_sep


# ---------------------------------------------------------------------------
# Layer 1 H-I — Monotonicitetskontroll
# ---------------------------------------------------------------------------

def check_layer1_hi(cells: list[CellInstability]) -> bool:
    """STOPPA-grind 3: instabilitet ska öka med τ."""
    print("\n" + "=" * 60)
    print("STOPPA-GRIND 3 — Layer 1 H-I: monotonicitetskontroll")
    print("=" * 60)
    sorted_cells = sorted(cells, key=lambda c: c.tau)
    for c in sorted_cells:
        print(f"  τ={c.tau:.1f}: mean_instability={c.mean_instability:.4f}"
              f"  std={c.std_instability:.4f}  n={c.n_scenarios}")

    if len(sorted_cells) < 2:
        print("  Kan inte kontrollera monotonicitet — < 2 celler.")
        return False

    monotone = all(
        sorted_cells[i].mean_instability <= sorted_cells[i + 1].mean_instability
        for i in range(len(sorted_cells) - 1)
        if not math.isnan(sorted_cells[i].mean_instability)
        and not math.isnan(sorted_cells[i + 1].mean_instability)
    )
    print(f"\n  Monotonicitet τ-ordning: {'PASS' if monotone else 'FALLER'}")
    if not monotone:
        print("  → H-I ogiltig — instabilitet stiger inte med τ.")
        print("  → Rapportera INKONKLUSIVT för H-I; fortsätt med H-S om den passade.")
    return monotone


# ---------------------------------------------------------------------------
# Layer 1 H-S — Ankarseparation + längd-confounder (på scenariomängden)
# ---------------------------------------------------------------------------

def run_layer1_hs_on_scenarios(
    texts: list[str],
    ppls: list[float],
    n_tokens_list: list[int],
) -> bool:
    """
    STOPPA-grind 4a+4b: längd-confounder-diagnostik på scenariomängden.
    Returnerar True om längd INTE dominerar (|ρ| ≤ 0.4).
    (Ankarseparationen körs i run_anchor_sanity ovan.)
    """
    print("\n" + "=" * 60)
    print("STOPPA-GRIND 4 — Layer 1 H-S: längd-confounder (4a)")
    print("=" * 60)

    rho, p, ci = _spearman_with_ci(n_tokens_list, ppls)
    n = len([x for x, y in zip(n_tokens_list, ppls)
             if not (math.isnan(x) or math.isnan(y))])
    print(f"  ρ(n_tokens, PPL): ", end="")
    _print_rho("n_tokens vs PPL", rho, p, ci, n)

    dominant = abs(rho) > 0.4
    if dominant:
        print(f"\n  |ρ| = {abs(rho):.3f} > 0.4 — längd är en substantiell confounder.")
        print("  → Layer 2 H-S kompletteras med längd-residualiserad PPL.")
        print("  → Råa PPL-värden rapporteras parallellt (inget undertrycks).")
    else:
        print(f"\n  |ρ| = {abs(rho):.3f} ≤ 0.4 — längd inte confound-dominant.")

    return not dominant  # True = confounder inte dominant


def _residualize_ppl(ppls: list[float], n_tokens: list[int]) -> list[float]:
    """Residualisera PPL mot scenariolängd (enkel linjär regression)."""
    X = np.array(n_tokens).reshape(-1, 1).astype(float)
    y = np.array(ppls).astype(float)
    mask = ~np.isnan(y) & ~np.isnan(X.ravel())
    reg = LinearRegression().fit(X[mask], y[mask])
    residuals = y - reg.predict(X)
    return residuals.tolist()


# ---------------------------------------------------------------------------
# Layer 2 — Spearman ρ(signal, AnomalyScore) per verktyg
# ---------------------------------------------------------------------------

def run_layer2_hi(
    cells: list[CellInstability],
    anomaly_by_text: dict[str, float],
    layer1_pass: bool,
) -> None:
    """Layer 2 H-I: ρ poolat + per cell, med τ-confounder-regel."""
    print("\n" + "=" * 60)
    print("Layer 2 H-I — ρ(instability, AnomalyScore)")
    print("=" * 60)

    if not layer1_pass:
        print("  Layer 1 FALLAT — Layer 2 tolkas inte.")
        return

    # Bygg (instability, anomaly) per cell och poolat
    pooled_instab, pooled_anom = [], []
    for cell in cells:
        cell_instab, cell_anom = [], []
        for s in cell.scenarios:
            anom = anomaly_by_text.get(s.text)
            if anom is None or math.isnan(s.instability):
                continue
            cell_instab.append(s.instability)
            cell_anom.append(anom)
            pooled_instab.append(s.instability)
            pooled_anom.append(anom)

        rho_c, p_c, ci_c = _spearman_with_ci(cell_instab, cell_anom)
        print(f"\n  (b/c) Inom cell τ={cell.tau:.1f} (N={len(cell_instab)}):")
        _print_rho(f"τ={cell.tau:.1f}", rho_c, p_c, ci_c, len(cell_instab))

    rho_p, p_p, ci_p = _spearman_with_ci(pooled_instab, pooled_anom)
    print(f"\n  (a) Poolat (N={len(pooled_instab)}):")
    _print_rho("poolat", rho_p, p_p, ci_p, len(pooled_instab))

    # τ-confounder-regel (D-030-plan Justering 2)
    print("\n  τ-confounder-regel:")
    print("  → Om poolat ρ ser positiv ut MEN båda inom-cell-ρ ≈ 0,")
    print("    drivs korrelationen av τ (inte av att instabilitet → novelty).")
    print(f"\n  Utfallsmatris: {_outcome_label(layer1_pass, rho_p, ci_p)}")


def run_layer2_hs(
    texts: list[str],
    ppls: list[float],
    n_tokens: list[int],
    anomaly_scores: list[float],
    layer1_pass: bool,
    length_dominant: bool,
    confab_caveat: bool = False,
) -> None:
    """Layer 2 H-S: ρ(surprise, AnomalyScore), med residualisering om nödvändigt."""
    print("\n" + "=" * 60)
    print("Layer 2 H-S — rho(surprise, AnomalyScore)")
    print("=" * 60)

    if not layer1_pass:
        print("  Layer 1 (4b) FALLAT — Layer 2 tolkas inte.")
        return

    if confab_caveat:
        print("\n  [BRASKLAPP] 4c-fynd: NOVEL-max >= NONSENS-median — PPL-instrumentet")
        print("  kunde inte skilja novelty fran konfabulering pa ankare. Tolka Layer 2-")
        print("  korrelationer med forsiktighet; ett positivt rho kan spegla langd eller")
        print("  osammanhangande text snarare an semantisk novelty.")

    n = len(texts)
    rho_r, p_r, ci_r = _spearman_with_ci(ppls, anomaly_scores)
    print(f"\n  Raa PPL (N={n}):")
    _print_rho("surprise (ra)", rho_r, p_r, ci_r, n)
    print(f"  Utfallsmatris: {_outcome_label(layer1_pass, rho_r, ci_r)}")

    if length_dominant:
        resid = _residualize_ppl(ppls, n_tokens)
        rho_res, p_res, ci_res = _spearman_with_ci(resid, anomaly_scores)
        print(f"\n  Langd-residualiserad PPL (N={n}):")
        _print_rho("surprise (residual)", rho_res, p_res, ci_res, n)
        print(f"  Utfallsmatris: {_outcome_label(layer1_pass, rho_res, ci_res)}")


# ---------------------------------------------------------------------------
# Layer 3 — Konvergent validitet ρ(instability, surprise)
# ---------------------------------------------------------------------------

def run_layer3(
    texts: list[str],
    text_to_instability: dict[str, float],
    ppls: list[float],
) -> None:
    """Layer 3: Konvergent validitet — korrelerar H-I och H-S?"""
    print("\n" + "=" * 60)
    print("Layer 3 — Konvergent validitet ρ(instability, surprise)")
    print("=" * 60)

    instab_list, ppl_list = [], []
    for text, ppl in zip(texts, ppls):
        instab = text_to_instability.get(text)
        if instab is not None and not math.isnan(instab):
            instab_list.append(instab)
            ppl_list.append(ppl)

    rho, p, ci = _spearman_with_ci(instab_list, ppl_list)
    n = len(instab_list)
    _print_rho("instability vs surprise", rho, p, ci, n)
    if ci[0] > 0.1:
        print("  → Signalerna konvergerar — båda verkar fånga liknande variation.")
    elif ci[1] < 0.1:
        print("  → Signalerna divergerar — de mäter olika saker.")
    else:
        print("  → Brett CI — relationen oklar vid denna N.")


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def run_full_analysis(resample_path: str) -> None:
    """
    Kör hela Layer 1+2+3 på en resample-körnings raw JSON.

    STOPPA-grindar: Layer 1 (per verktyg) stänger av Layer 2 om de faller.
    """
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    with open(resample_path, encoding="utf-8") as f:
        resample_results = json.load(f)

    print(f"\nLäser resample-data: {resample_path} ({len(resample_results)} poster)")

    # Ladda embedder + corpus
    embedder = Embedder()
    loader = CorpusLoader()
    corpus_docs = loader.load()
    corpus_embs_raw, _ = loader.get_embeddings(corpus_docs, embedder)
    corpus_embs_norm = _l2_normalize(corpus_embs_raw)

    # Ladda surprise-tool
    print(f"\nLaddar lokal LM: {SURPRISE_LM_NAME} ...")
    surprise_tool = SurpriseTool(
        model_name=SURPRISE_LM_NAME, revision=SURPRISE_LM_REVISION
    )

    # --- STOPPA-GRIND 1: LM-sanity + ankarseparation ---
    layer1_hs_pass, confab_sep = run_anchor_sanity(surprise_tool)
    if not layer1_hs_pass:
        print("\n*** H-S Layer 1 (4b) FALLER. Aktivera TinyLlama och kör om. Avslutar. ***")
        sys.exit(1)
    confab_caveat = not confab_sep  # True = 4c föll; fojs som brasklapp till Layer 2

    # Samla alla scenario-texter (inga dedup, inga COUNT_FLOOR-filter, D-030 §3)
    all_texts: list[str] = []
    for r in resample_results:
        for t in r.get("scenarios", []):
            t = t.strip()
            if t:
                all_texts.append(t)

    unique_texts = list(dict.fromkeys(all_texts))  # bevara ordning, ta bort exakta dubbletter
    print(f"\n  Totalt scenario-texter: {len(all_texts)} ({len(unique_texts)} unika)")

    # Beräkna AnomalyScore per unik text
    print("  Beräknar AnomalyScore ...")
    anomaly_scores = _compute_anomaly_scores(unique_texts, embedder, corpus_embs_norm)
    anomaly_by_text = dict(zip(unique_texts, anomaly_scores))

    # Beräkna H-S (surprise) för alla unika texter
    print("  Beräknar surprise (lokal LM) ...")
    surprise_scores = surprise_tool.score_texts(unique_texts)
    ppls = [s.perplexity for s in surprise_scores]
    n_tokens_list = [s.n_tokens for s in surprise_scores]

    # --- STOPPA-GRIND 4a: längd-confounder ---
    length_not_dominant = run_layer1_hs_on_scenarios(unique_texts, ppls, n_tokens_list)

    # --- H-I ---
    instability_tool = InstabilityTool(embedder)
    cells = instability_tool.compute_cells(resample_results)

    # --- STOPPA-GRIND 3: H-I monotonicitet ---
    layer1_hi_pass = check_layer1_hi(cells)

    # --- Layer 2 H-I ---
    run_layer2_hi(cells, anomaly_by_text, layer1_hi_pass)

    # --- Layer 2 H-S ---
    run_layer2_hs(
        unique_texts, ppls, n_tokens_list, anomaly_scores,
        layer1_hs_pass, not length_not_dominant,
        confab_caveat=confab_caveat,
    )

    # --- Layer 3 ---
    # Bygg text → instabilitet (poolat, alla celler)
    text_to_instability: dict[str, float] = {}
    for cell in cells:
        for s in cell.scenarios:
            if s.text not in text_to_instability:
                text_to_instability[s.text] = s.instability

    run_layer3(unique_texts, text_to_instability, ppls)

    print("\n" + "=" * 60)
    print("Analys klar. Logga utfall i D-033 per D-030 §7:s utfallsmatris.")
    print("=" * 60)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Användning: python novelty_tools_analysis.py <sökväg till resample_run_*.json>")
        print("  Kör anchor-sanity ensamt: python novelty_tools_analysis.py --anchor-only")
        sys.exit(1)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    if sys.argv[1] == "--anchor-only":
        st = SurpriseTool(model_name=SURPRISE_LM_NAME, revision=SURPRISE_LM_REVISION)
        layer1_pass, confab_sep = run_anchor_sanity(st)
        # Exit 0 om 4b passar (grinden); 4c-fynd paverkar inte exit-koden
        sys.exit(0 if layer1_pass else 1)

    run_full_analysis(sys.argv[1])
