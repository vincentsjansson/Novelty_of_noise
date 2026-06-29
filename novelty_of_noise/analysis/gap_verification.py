# D-036 Nivå 1 (bred korpussökning) + Nivå 2 (trivialitetsdomare).
#
# Nivå 1 — söker mot GAP-fältet, INTE SCENARIO-fältet.
# Anledning: prompten instruerade agenten att INTE återanvända källtextens
# vokabulär i scenariot, så sökning mot SCENARIO ger falskt höga
# konfabuleringssiffror. GAP-fältet är det semantiska påståendet att pröva.
#
# Klassificering per lucka:
#   "fraanvarande"  — max CosSim(GAP, hela C) < θ_absens → luckan saknas
#   "konfabulerad"  — max CosSim ≥ θ_absens → luckan täcks någon annanstans
#
# Tröskelval (D-036 korrigering, dokumenterat i logg):
#   θ_absens=0.30 (D-017) kalibrerades för ABSENS-riktning: scenario
#   räknas som FRÅNVARANDE i C om max CosSim < 0.30. Återanvändes
#   felaktigt i Nivå 1 för KONFABULERINGSRIKTNING.
#   θ_match=0.55 används istället: lucka räknas som "täckt" om
#   max CosSim ≥ 0.55 (substantiell semantisk täckning, inte bara
#   tematisk beröring). CosSim 0.53–0.54 = borderline, inte täckt.
#   Rapporterar BÅDA trösklarna sida vid sida i utskriften.
#
# Nivå 2 — trivialitetsdomare (GPT-4o, en fråga per Nivå 1-godkänd lucka).
# Hela domarsvaret sparas för specificitetsbedömning i Steg 8.

from __future__ import annotations

import asyncio
import json
import logging
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from analysis.diversity import _l2_normalize
from config import RAW_OUTPUT_DIR
from processing.corpus_loader import CorpusLoader
from processing.embedder import Embedder

logger = logging.getLogger(__name__)

# θ_absens=0.30 används INTE här (fel riktning för konfabuleringstest).
# θ_match=0.55: lucka räknas som täckt om max CosSim ≥ 0.55.
# Båda rapporteras sida vid sida (transparens om korrigering).
THETA_ABSENS = 0.30  # D-017-värde, referens/jämförelse
THETA_MATCH  = 0.55  # Operativt för Nivå 1 konfabuleringstest


# -----------------------------------------------------------------------
# Parse råsvar → GAP / ANCHOR / SCENARIO
# -----------------------------------------------------------------------

@dataclass
class ParsedGap:
    agent_id: str
    gap_type: str
    bin_idx: int
    percentile: float
    source_label: str
    gap_text: str
    anchor_text: str
    scenario_text: str
    raw_output: str


def parse_rag_result(r: dict) -> ParsedGap | None:
    raw = r.get("raw_output", "")
    gap_m     = re.search(r"GAP:\s*(.+?)(?=ANCHOR:|SCENARIO:|$)", raw, re.DOTALL | re.IGNORECASE)
    anchor_m  = re.search(r"ANCHOR:\s*(.+?)(?=SCENARIO:|GAP:|$)", raw, re.DOTALL | re.IGNORECASE)
    scenario_m = re.search(r"SCENARIO:\s*(.+?)$", raw, re.DOTALL | re.IGNORECASE)

    if not gap_m:
        logger.warning("Kunde inte parsa GAP ur svar för %s", r.get("agent_id", "?"))
        return None

    return ParsedGap(
        agent_id=r.get("agent_id", "?"),
        gap_type=r.get("rag_gap_type", "?"),
        bin_idx=r.get("rag_bin_idx", -1),
        percentile=r.get("rag_percentile", 0.0),
        source_label=r.get("rag_source_label", "?"),
        gap_text=gap_m.group(1).strip(),
        anchor_text=anchor_m.group(1).strip() if anchor_m else "",
        scenario_text=scenario_m.group(1).strip() if scenario_m else "",
        raw_output=raw,
    )


# -----------------------------------------------------------------------
# Nivå 1 — bred korpussökning mot GAP-texten
# -----------------------------------------------------------------------

@dataclass
class Level1Result:
    parsed: ParsedGap
    max_cos_sim: float
    best_match_label: str
    best_match_text: str
    classification: str  # "fraanvarande" | "konfabulerad"


def run_level1(
    gaps: list[ParsedGap],
    embedder: Embedder,
    corpus_embs_norm: np.ndarray,
    corpus_labels: list[str],
    corpus_texts: list[str],
) -> list[Level1Result]:
    gap_texts = [g.gap_text for g in gaps]
    logger.info("Nivå 1: embeddar %d GAP-texter ...", len(gap_texts))
    gap_embs_raw = embedder.embed(gap_texts)
    gap_embs_norm = _l2_normalize(gap_embs_raw)

    sims = cosine_similarity(gap_embs_norm, corpus_embs_norm)  # (n_gaps, n_corpus)

    results: list[Level1Result] = []
    for i, gap in enumerate(gaps):
        max_sim = float(sims[i].max())
        best_idx = int(sims[i].argmax())
        # Klassificerar med θ_match=0.55 (substantiell täckning).
        # θ_absens=0.30 ger referensklassificering men används EJ operativt.
        classification = "fraanvarande" if max_sim < THETA_MATCH else "konfabulerad"
        results.append(Level1Result(
            parsed=gap,
            max_cos_sim=max_sim,
            best_match_label=corpus_labels[best_idx],
            best_match_text=corpus_texts[best_idx][:200],
            classification=classification,
        ))
        logger.info(
            "  %s  gap_type=%s  bin=%d  max_sim=%.4f  → %s (θ=%.2f)",
            gap.agent_id, gap.gap_type, gap.bin_idx, max_sim, classification, THETA_MATCH
        )

    return results


def print_level1_report(results: list[Level1Result]) -> None:
    absent  = [r for r in results if r.classification == "fraanvarande"]
    confab  = [r for r in results if r.classification == "konfabulerad"]

    # Referensklassificering med θ_absens=0.30 (för transparens)
    absent_30  = [r for r in results if r.max_cos_sim < THETA_ABSENS]
    confab_30  = [r for r in results if r.max_cos_sim >= THETA_ABSENS]

    print(f"\n{'='*65}")
    print(f"NIVÅ 1 — Bred korpussökning")
    print(f"{'='*65}")
    print(f"\n  BÅDA tröskelvärdena (θ_absens=0.30 konceptuellt fel, θ_match=0.55 operativ):")
    print(f"  θ=0.30 (D-017, fel riktning):  Fraanvarande={len(absent_30)}  Konfabulerade={len(confab_30)}  (100% konfab)")
    print(f"  θ=0.55 (korrigerad, operativ): Fraanvarande={len(absent)}   Konfabulerade={len(confab)}")
    if results:
        print(f"  Konfabuleringsandel (θ=0.55): {len(confab)/len(results)*100:.1f}%\n")

    print(f"  {'Agent':30}  {'typ':8}  {'bin':>3}  {'sim':>6}  θ=0.30  θ=0.55")
    print("  " + "-" * 72)
    for r in sorted(results, key=lambda x: (x.parsed.gap_type, x.parsed.bin_idx)):
        label = r.parsed.source_label[:28]
        c30 = "konf" if r.max_cos_sim >= THETA_ABSENS else "fran"
        c55 = "konf" if r.max_cos_sim >= THETA_MATCH  else "fran"
        flag = " <--" if c30 != c55 else ""
        print(f"  {label:30}  {r.parsed.gap_type:8}  {r.parsed.bin_idx:>3}"
              f"  {r.max_cos_sim:>6.4f}  {c30:4}    {c55:4}{flag}")

    print(f"\n  Fraanvarande luckor vid θ=0.55 (går vidare till Nivå 2):")
    for r in absent:
        print(f"    [{r.parsed.gap_type} bin{r.parsed.bin_idx}]  GAP: {r.parsed.gap_text[:100]}")


# -----------------------------------------------------------------------
# Nivå 2 — trivialitetsdomare
# -----------------------------------------------------------------------

JUDGE_PROMPT_TEMPLATE = """\
You are evaluating a claimed gap in a business continuity and enterprise risk management document corpus.

The claimed gap is:
"{gap_text}"

This gap was identified from this section of the corpus:
"{source_label}"

The source passage that suggested the gap:
"{anchor_text}"

Your task: judge whether this claimed gap is TRIVIAL or NON-TRIVIAL.

TRIVIAL: A commonly expected risk category that any standard BCM/ERM framework (ISO 22301, COSO ERM, NIST, etc.) would include as a matter of course. A competent risk manager would be unsurprised that it is a gap.

NON-TRIVIAL: A genuinely specific, surprising, or cross-domain gap that is not a standard BCM category and would require insight to notice. The fact that it is absent from this corpus is noteworthy, not obvious.

Respond in this exact format:
VERDICT: [TRIVIAL or NON-TRIVIAL]
CONFIDENCE: [HIGH, MEDIUM, or LOW]
REASONING: [2–3 sentences explaining your verdict, referencing the specific gap text]
"""


@dataclass
class Level2Result:
    level1: Level1Result
    verdict: str        # "TRIVIAL" | "NON-TRIVIAL" | "PARSE_ERROR"
    confidence: str
    reasoning: str
    raw_judge_output: str


async def run_level2(
    absent_results: list[Level1Result],
    max_concurrent: int = 5,
) -> list[Level2Result]:
    from agents.runner import AgentRunner, TemperatureCohort

    if not absent_results:
        return []

    runner = AgentRunner(max_concurrent=max_concurrent)
    cohort = TemperatureCohort(
        name="trivialitet_domare",
        tau=0.2,  # låg temperatur för konsistent dom
        weight=1.0,
        model_provider="openai",
        model_name="gpt-4o",
    )

    tasks = [
        runner.run_single(
            prompt=JUDGE_PROMPT_TEMPLATE.format(
                gap_text=r.parsed.gap_text,
                source_label=r.parsed.source_label,
                anchor_text=r.parsed.anchor_text[:300],
            ),
            cohort=cohort,
            agent_id=f"judge_{r.parsed.gap_type}_bin{r.parsed.bin_idx:02d}",
            prompt_id="trivialitet_v1",
        )
        for r in absent_results
    ]

    logger.info("Nivå 2: kör %d domaranrop (tau=0.2) ...", len(tasks))
    raw = await asyncio.gather(*tasks, return_exceptions=True)

    results: list[Level2Result] = []
    for l1, r in zip(absent_results, raw):
        if isinstance(r, Exception):
            logger.error("Domaranrop misslyckades: %s", r)
            results.append(Level2Result(
                level1=l1, verdict="PARSE_ERROR", confidence="",
                reasoning="API-fel", raw_judge_output="",
            ))
            continue

        out = r.get("raw_output", "")
        v_m = re.search(r"VERDICT:\s*(TRIVIAL|NON-TRIVIAL)", out, re.IGNORECASE)
        c_m = re.search(r"CONFIDENCE:\s*(HIGH|MEDIUM|LOW)", out, re.IGNORECASE)
        r_m = re.search(r"REASONING:\s*(.+?)$", out, re.DOTALL | re.IGNORECASE)

        results.append(Level2Result(
            level1=l1,
            verdict=v_m.group(1).upper() if v_m else "PARSE_ERROR",
            confidence=c_m.group(1).upper() if c_m else "?",
            reasoning=r_m.group(1).strip() if r_m else "",
            raw_judge_output=out,
        ))

    return results


def print_level2_report(results: list[Level2Result]) -> None:
    non_trivial = [r for r in results if r.verdict == "NON-TRIVIAL"]
    trivial     = [r for r in results if r.verdict == "TRIVIAL"]
    errors      = [r for r in results if r.verdict == "PARSE_ERROR"]

    print(f"\n{'='*65}")
    print(f"NIVÅ 2 — Trivialitetsdomare (tau=0.2)")
    print(f"{'='*65}")
    print(f"\n  Indata: {len(results)} luckor (klarade Nivå 1)")
    print(f"  NON-TRIVIAL: {len(non_trivial)}  TRIVIAL: {len(trivial)}  FEL: {len(errors)}")
    if results:
        print(f"  Icke-trivialitetsandel: {len(non_trivial)/len(results)*100:.1f}%\n")

    for r in sorted(results, key=lambda x: (x.level1.parsed.gap_type, x.level1.parsed.bin_idx)):
        l1 = r.level1.parsed
        print(f"  [{l1.gap_type} bin{l1.bin_idx}]  {r.verdict} ({r.confidence})")
        print(f"    GAP: {l1.gap_text[:120]}")
        if r.reasoning:
            print(f"    DOM: {r.reasoning[:200]}")
        print()


# -----------------------------------------------------------------------
# CLI
# -----------------------------------------------------------------------

def run(rag_path: str) -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    with open(rag_path, encoding="utf-8") as f:
        rag_results = json.load(f)

    print(f"\nLäser {rag_path} ({len(rag_results)} poster)")

    # Parsa
    gaps = [parse_rag_result(r) for r in rag_results]
    gaps = [g for g in gaps if g is not None]
    print(f"Parsade: {len(gaps)}/{len(rag_results)} svar")

    # Ladda korpus
    embedder = Embedder()
    loader = CorpusLoader()
    docs = loader.load()
    corpus_embs_raw, corpus_labels = loader.get_embeddings(docs, embedder)
    corpus_embs_norm = _l2_normalize(corpus_embs_raw)
    corpus_texts = [chunk for doc in docs for chunk in doc.chunks]

    # Nivå 1
    l1_results = run_level1(gaps, embedder, corpus_embs_norm, corpus_labels, corpus_texts)
    print_level1_report(l1_results)

    absent = [r for r in l1_results if r.classification == "fraanvarande"]
    print(f"\nSTOPPA efter Nivå 1 — visa ovan. Kör '--nivå2' för att fortsätta.")

    if "--niva2" not in sys.argv:
        return

    # Nivå 2
    print(f"\nKör Nivå 2 ({len(absent)} luckor) ...")
    l2_results = asyncio.run(run_level2(absent))
    print_level2_report(l2_results)

    # Spara hela resultatet
    out_path = Path(rag_path).with_suffix("").name + "_verification.json"
    out_full = Path(RAW_OUTPUT_DIR) / out_path
    payload = [
        {
            "agent_id":       r.level1.parsed.agent_id,
            "gap_type":       r.level1.parsed.gap_type,
            "bin_idx":        r.level1.parsed.bin_idx,
            "percentile":     r.level1.parsed.percentile,
            "source_label":   r.level1.parsed.source_label,
            "gap_text":       r.level1.parsed.gap_text,
            "anchor_text":    r.level1.parsed.anchor_text,
            "scenario_text":  r.level1.parsed.scenario_text,
            "level1_sim":     r.level1.max_cos_sim,
            "level1_class":   r.level1.classification,
            "level2_verdict": r.verdict,
            "level2_conf":    r.confidence,
            "level2_reason":  r.reasoning,
            "judge_raw":      r.raw_judge_output,
        }
        for r in l2_results
    ]
    with open(out_full, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"\nSparad: {out_full}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Användning: python gap_verification.py <rag_run_*.json> [--niva2]")
        sys.exit(1)
    run(sys.argv[1])
