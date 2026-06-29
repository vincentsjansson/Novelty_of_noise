# D-036 Diagnostik: längd/format-confounder för θ=0.55-klassificering.
# Testar om GAP-strängarnas korthet (1 mening) driver CosSim-värden
# nedåt jämfört med en corpus-chunk-jämförbar formulering (3-5 meningar).
# Ingen ny korpuskörning — bara 5 GAP-expansioner + 5 re-embeddings.

import asyncio
import json
import logging
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from analysis.diversity import _l2_normalize
from processing.corpus_loader import CorpusLoader
from processing.embedder import Embedder

logger = logging.getLogger(__name__)

THETA_MATCH = 0.55

# De 5 valda luckorna med kända GAP-strängar och original-sim
TARGETS = [
    {
        "label":    "local bin0",
        "gap_type": "local",
        "bin_idx":  0,
        "orig_sim": 0.5416,
        "gap_text": (
            "The potential risks associated with the geopolitical tensions "
            "and competition over space mining and exploration are not fully addressed."
        ),
    },
    {
        "label":    "local bin9",
        "gap_type": "local",
        "bin_idx":  9,
        "orig_sim": 0.5323,
        "gap_text": (
            "The risk of 3D printing technology being exploited by malicious cyber "
            "actors to create counterfeit products or components is implied but not "
            "fully addressed."
        ),
    },
    {
        "label":    "centroid bin2",
        "gap_type": "centroid",
        "bin_idx":  2,
        "orig_sim": 0.5977,
        "gap_text": (
            "The potential economic impacts on industries dependent on insect "
            "populations, such as agriculture, are not addressed despite the mention "
            "of plummeting insect numbers and their ecological importance."
        ),
    },
    {
        "label":    "centroid bin9",
        "gap_type": "centroid",
        "bin_idx":  9,
        "orig_sim": 0.5633,
        "gap_text": (
            "The excerpts imply the importance of a comprehensive plan maintenance "
            "strategy but do not address the specific risk of how lapses in plan "
            "updates could lead to outdated or ineffective risk management protocols."
        ),
    },
    {
        "label":    "centroid bin6",
        "gap_type": "centroid",
        "bin_idx":  6,
        "orig_sim": 0.7798,
        "gap_text": (
            "The potential legal and regulatory repercussions for lenders due to the "
            "lack of explainability in AI-based credit decision systems are not addressed."
        ),
    },
]

EXPAND_PROMPT = """\
You are helping with a methodological test. Below is a one-sentence description of a claimed gap in a risk management document corpus. Your task is to rewrite it as 3–5 sentences (approximately 100–150 words) in the style of a professional risk management document excerpt — the same factual content, no new claims added, just expanded with context, elaboration, and one concrete example.

Do NOT add qualifications like "this is important because..." or frame it as commentary. Write it as a direct excerpt, as if it were a paragraph in a risk report.

One-sentence gap:
"{gap_text}"

Expanded paragraph (3–5 sentences only, no preamble):"""


async def expand_gaps(targets: list[dict]) -> list[str]:
    from agents.runner import AgentRunner, TemperatureCohort
    runner = AgentRunner(max_concurrent=5)
    cohort = TemperatureCohort(
        name="gap_expand",
        tau=0.3,
        weight=1.0,
        model_provider="openai",
        model_name="gpt-4o",
    )

    tasks = [
        runner.run_single(
            prompt=EXPAND_PROMPT.format(gap_text=t["gap_text"]),
            cohort=cohort,
            agent_id=f"expand_{t['label'].replace(' ', '_')}",
            prompt_id="gap_expand_v1",
        )
        for t in targets
    ]
    logger.info("Expanderar %d GAP-strängar via GPT-4o ...", len(tasks))
    raw = await asyncio.gather(*tasks, return_exceptions=True)

    expanded = []
    for t, r in zip(targets, raw):
        if isinstance(r, Exception):
            logger.error("Expansion misslyckades för %s: %s", t["label"], r)
            expanded.append(t["gap_text"])  # fallback: original
        else:
            text = r.get("raw_output", t["gap_text"]).strip()
            expanded.append(text)
    return expanded


def run() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    # Ladda korpus och embedder
    embedder = Embedder()
    loader = CorpusLoader()
    docs = loader.load()
    corpus_embs_raw, corpus_labels = loader.get_embeddings(docs, embedder)
    corpus_embs_norm = _l2_normalize(corpus_embs_raw)

    # Expandera GAP-strängarna
    expanded_texts = asyncio.run(expand_gaps(TARGETS))

    # Embed original + expanded
    all_orig = [t["gap_text"] for t in TARGETS]
    all_exp  = expanded_texts

    logger.info("Embeddar 10 texter (5 original + 5 expanderade) ...")
    orig_embs = _l2_normalize(embedder.embed(all_orig))
    exp_embs  = _l2_normalize(embedder.embed(all_exp))

    orig_sims_calc = cosine_similarity(orig_embs, corpus_embs_norm).max(axis=1)
    exp_sims_calc  = cosine_similarity(exp_embs,  corpus_embs_norm).max(axis=1)

    print(f"\n{'='*75}")
    print(f"LÄNGD/FORMAT-DIAGNOS — θ=0.55")
    print(f"{'='*75}")
    print(f"\n  {'Lucka':16}  {'Typ':8}  {'Kort-sim':>9}  {'Utökad-sim':>10}  {'Diff':>6}  Byter klass?")
    print("  " + "-" * 65)

    any_switch = False
    diffs = []
    for i, t in enumerate(TARGETS):
        orig_sim_known = t["orig_sim"]
        orig_sim_calc  = float(orig_sims_calc[i])
        exp_sim        = float(exp_sims_calc[i])
        diff = exp_sim - orig_sim_known
        diffs.append(abs(diff))

        class_orig = "fran" if orig_sim_known < THETA_MATCH else "konf"
        class_exp  = "fran" if exp_sim        < THETA_MATCH else "konf"
        switches = class_orig != class_exp
        if switches:
            any_switch = True
        switch_str = f"JA ({class_orig}→{class_exp})" if switches else "nej"

        print(f"  {t['label']:16}  {t['gap_type']:8}  {orig_sim_known:>9.4f}  "
              f"{exp_sim:>10.4f}  {diff:>+6.4f}  {switch_str}")

    print(f"\n  Beräknat originalsim (re-embed): ", end="")
    for i, t in enumerate(TARGETS):
        print(f"{t['label']}={orig_sims_calc[i]:.4f}", end="  ")
    print()

    print(f"\n  Sammanfattning:")
    print(f"    Max diff:  {max(diffs):.4f}")
    print(f"    Mean diff: {sum(diffs)/len(diffs):.4f}")
    print(f"    Klassbyten: {sum(1 for i, t in enumerate(TARGETS) if (t['orig_sim'] < THETA_MATCH) != (float(exp_sims_calc[i]) < THETA_MATCH))}/5")

    print(f"\n  Expanderade GAP-texter:")
    for t, exp in zip(TARGETS, expanded_texts):
        print(f"\n  [{t['label']}]")
        print(f"  ORIG: {t['gap_text']}")
        print(f"  EXP:  {exp[:300]}")

    print(f"\n{'='*75}")
    print(f"STOPPA — visa tabell. Välj gren A/B/C baserat på utfallet.")
    print(f"{'='*75}")


if __name__ == "__main__":
    run()
