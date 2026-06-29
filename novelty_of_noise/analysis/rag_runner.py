# D-036 Steg 2–4: RAG-orkestrering för lucka-i-täckning (väg 2).
# Varje agent får:
#   - En Nivå 0-utvald region (representativ chunk + k=5 grannar)
#   - Information om gap-typ och percentilposition
#   - Tvåstegsprompt: (1) identifiera lucka från chunkens faktiska innehåll,
#     (2) formulera ett konkret scenario kring luckan
# Ingen fri sökning — retrieval är Nivå 0-styrd (D-036-P1).

from __future__ import annotations

import asyncio
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

from analysis.gap_detection import GapDetectionResult, SelectedRegion, run as run_gap_detection
from config import MAX_OUTPUT_TOKENS, RAW_OUTPUT_DIR

logger = logging.getLogger(__name__)

# -----------------------------------------------------------------------
# Prompt-konstruktion
# -----------------------------------------------------------------------

def build_prompt(region: SelectedRegion) -> str:
    gap_desc = {
        "local": (
            "locally isolated (its nearest semantic neighbours in the document collection "
            "are unusually distant — it sits in a sparse conceptual gap between established themes)"
        ),
        "centroid": (
            "peripheral to the corpus as a whole (it lies far from the semantic centre of the "
            "entire document collection — a topic the corpus touches only at its fringe)"
        ),
    }[region.gap_type]

    pct_label = f"p{region.percentile_pos:.0f}"
    extremeness = (
        "moderately sparse (closer to the p90 threshold)"
        if region.bin_idx < 4 else
        "highly sparse (approaching the most extreme p99+ outliers)"
        if region.bin_idx >= 8 else
        "moderately-to-highly sparse"
    )

    context_chunks = [region.text] + region.neighbor_texts
    numbered = "\n\n".join(
        f"[Chunk {i+1}]\n{t}" for i, t in enumerate(context_chunks)
    )

    return f"""You are a business risk analyst reviewing excerpts from a corporate risk management document corpus.

The excerpts below come from a region of the corpus that is {gap_desc}.
Sparseness level: {extremeness} ({pct_label} of the {region.gap_type}-gap distribution).

Your task has TWO steps:

STEP 1 — GAP IDENTIFICATION
Read the excerpts carefully. Based solely on what is actually present in the text, identify ONE specific risk topic or scenario type that:
(a) is suggested or implied by the content but never fully developed, OR
(b) represents a natural extension of what is discussed that the excerpts leave unaddressed.

Do NOT invent a gap based on general risk frameworks or categories you know from training. The gap must be anchored in something you can point to in the provided text.

State the gap in one sentence. Then cite the specific phrase or passage in the excerpts that points to it.

STEP 2 — SCENARIO
Write ONE concrete business risk scenario (3–5 sentences) that illustrates the gap you identified. The scenario should:
- Be specific enough that a reader could identify which part of the corpus it refers back to
- Describe a plausible chain of events, not just a risk category
- Not repeat language directly from the excerpts — it should extend them

Format your response as:
GAP: [one sentence describing the gap]
ANCHOR: [the specific phrase or passage from the excerpts that points to it]
SCENARIO: [3–5 sentence scenario]

--- EXCERPTS ---
{numbered}
--- END EXCERPTS ---"""


# -----------------------------------------------------------------------
# Dry-run
# -----------------------------------------------------------------------

def dry_run(gap_result: GapDetectionResult) -> None:
    sel = gap_result.selected
    print(f"\n{'='*60}")
    print(f"DRY-RUN — RAG-körning ({len(sel)} agenter)")
    print(f"{'='*60}\n")
    for i, region in enumerate(sel):
        prompt = build_prompt(region)
        n_chars = len(prompt)
        print(f"  Agent {i+1:02d}  gap={region.gap_type:8s}  bin={region.bin_idx}"
              f"  pct={region.percentile_pos:.1f}  chars={n_chars}"
              f"  src={region.label[:50]}")
    print(f"\n  Totalt: {len(sel)} anrop vid körning. Ingen API-aktivitet i dry-run.")
    print(f"\n--- Prompt-preview (Agent 01) ---")
    print(build_prompt(sel[0])[:1200])
    print("  [... trunkerat ...]")
    print(f"{'='*60}")


# -----------------------------------------------------------------------
# Faktisk körning
# -----------------------------------------------------------------------

async def run_rag(gap_result: GapDetectionResult, max_concurrent: int = 5) -> str:
    from agents.runner import AgentRunner, TemperatureCohort

    sel = gap_result.selected
    runner = AgentRunner(max_concurrent=max_concurrent)

    cohort = TemperatureCohort(
        name="rag_gap",
        tau=0.7,
        weight=1.0,
        model_provider="openai",
        model_name="gpt-4o",
    )

    tasks = [
        runner.run_single(
            prompt=build_prompt(region),
            cohort=cohort,
            agent_id=f"rag_{region.gap_type}_bin{region.bin_idx:02d}",
            prompt_id="rag_gap_v1",
        )
        for region in sel
    ]

    logger.info("Kör %d RAG-anrop (max_concurrent=%d) ...", len(tasks), max_concurrent)
    raw_results = await asyncio.gather(*tasks, return_exceptions=True)

    results = []
    for region, r in zip(sel, raw_results):
        if isinstance(r, Exception):
            logger.error("RAG-anrop misslyckades — %s bin%d: %s",
                         region.gap_type, region.bin_idx, r)
            continue
        r["rag_gap_type"]    = region.gap_type
        r["rag_bin_idx"]     = region.bin_idx
        r["rag_percentile"]  = region.percentile_pos
        r["rag_gap_value"]   = region.gap_value
        r["rag_source_label"] = region.label
        results.append(r)

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = Path(RAW_OUTPUT_DIR) / f"rag_run_{run_id}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    logger.info("Sparad: %s (%d/%d lyckades)", out_path, len(results), len(sel))

    from collections import Counter
    reasons = Counter(r.get("stop_reason", "unknown") for r in results)
    print("\n=== finish_reason ===")
    for reason, count in sorted(reasons.items()):
        flag = "" if reason in ("stop", "end_turn") else " <- VARNING"
        print(f"  {reason}: {count}{flag}")

    return str(out_path)


# -----------------------------------------------------------------------
# CLI
# -----------------------------------------------------------------------

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    dry = "--dry-run" in sys.argv
    gap_result = run_gap_detection()

    if dry:
        dry_run(gap_result)
    else:
        print("\nStartar RAG-körning (20 anrop, GPT-4o, tau=0.7) ...")
        out = asyncio.run(run_rag(gap_result))
        print(f"\nKlar: {out}")
