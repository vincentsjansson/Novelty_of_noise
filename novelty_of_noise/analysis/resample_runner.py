# Building resample_runner.py:
# Orkestrerar R=20 API-anrop per cell för D-030:s gemensamma datagenerering.
# Återanvänder AgentRunner (semafor, retry, gather) och _parse_scenarios från
# agents/runner.py — inga nya API-mönster. Celler konfigureras via config.py
# (RESAMPLE_CELLS, RESAMPLE_DRAWS). Sparar stop_reason/finish_reason per D-028c.
# Resultaten matar både instability_tool.py (H-I) och surprise_tool.py (H-S).

import asyncio
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

from config import (
    ANCHOR_FILE,
    MAX_OUTPUT_TOKENS,
    RESAMPLE_CELLS,
    RESAMPLE_DRAWS,
    TEST_PROMPT,
    RAW_OUTPUT_DIR,
)

logger = logging.getLogger(__name__)


def _build_cohort_for_cell(provider: str, model: str, tau: float):
    """Bygg ett TemperatureCohort-objekt för en resample-cell."""
    from agents.runner import TemperatureCohort
    return TemperatureCohort(
        name="resample",
        tau=tau,
        weight=1.0,
        model_provider=provider,
        model_name=model,
    )


async def run_resample(
    draws: int = RESAMPLE_DRAWS,
    cells: list[tuple[str, str, float]] = RESAMPLE_CELLS,
    prompt: str = TEST_PROMPT,
    output_path: str | None = None,
    dry_run: bool = False,
) -> list[dict]:
    """
    Kör R draws per cell och returnera rådata-listan.

    Args:
        draws:       Antal draws per cell (R = RESAMPLE_DRAWS).
        cells:       Lista av (provider, model, tau).
        prompt:      Prompt (config.TEST_PROMPT, D-014).
        output_path: Filsökväg för JSON-output. Autogenereras om None.
        dry_run:     Skriv ut konfiguration och avsluta utan API-anrop.

    Returns:
        Lista av result-dicts (schema: agents/runner.py + draw_index + cell_tau).
    """
    from agents.runner import AgentRunner

    if dry_run:
        print("=== RESAMPLE DRY-RUN ===")
        print(f"  draws per cell: {draws}")
        for p, m, t in cells:
            print(f"  cell: provider={p} model={m} tau={t}")
        print(f"  total API calls: {draws * len(cells)}")
        print(f"  prompt (truncated): {prompt[:80]}...")
        print(f"  MAX_OUTPUT_TOKENS: {MAX_OUTPUT_TOKENS}")
        return []

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    runner = AgentRunner(max_concurrent=10)

    tasks = []
    meta: list[tuple[int, str, float]] = []  # (draw_index, provider, tau)
    for draw in range(draws):
        for provider, model, tau in cells:
            cohort = _build_cohort_for_cell(provider, model, tau)
            agent_id = f"resample_draw{draw:02d}_{provider}_tau{tau}"
            tasks.append(runner.run_single(
                prompt=prompt,
                cohort=cohort,
                agent_id=agent_id,
                prompt_id="bcm_001",
            ))
            meta.append((draw, provider, tau))

    logger.info("Starting resample: %d total calls (%d draws × %d cells)",
                len(tasks), draws, len(cells))

    raw = await asyncio.gather(*tasks, return_exceptions=True)

    results = []
    for i, r in enumerate(raw):
        if isinstance(r, Exception):
            draw_i, prov, tau = meta[i]
            logger.error("Call failed — draw=%d provider=%s tau=%.1f: %s",
                         draw_i, prov, tau, r)
            continue
        draw_i, prov, tau = meta[i]
        r["draw_index"] = draw_i
        r["cell_tau"] = tau
        results.append(r)

    logger.info("Resample complete: %d/%d calls succeeded", len(results), len(tasks))

    if output_path is None:
        Path(RAW_OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
        output_path = str(Path(RAW_OUTPUT_DIR) / f"resample_run_{run_id}.json")

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    logger.info("Saved %d results → %s", len(results), output_path)

    # STOPPA-grind 2: finish_reason-check — rapportera direkt
    _report_finish_reasons(results)

    return results


def _report_finish_reasons(results: list[dict]) -> None:
    """Skriv ut finish_reason-fördelning. Alla ska vara stop/end_turn (D-028c)."""
    from collections import Counter
    counts = Counter(r.get("stop_reason", "unknown") for r in results)
    print("\n=== finish_reason-fördelning (STOPPA-grind 2) ===")
    for reason, count in sorted(counts.items()):
        flag = "" if reason in ("stop", "end_turn") else " ← VARNING"
        print(f"  {reason}: {count}{flag}")
    bad = sum(v for k, v in counts.items() if k not in ("stop", "end_turn"))
    if bad > 0:
        print(f"\n  *** {bad} anrop avslutades INTE med stop/end_turn ***")
        print("  *** Höj MAX_OUTPUT_TOKENS i config.py och kör om. ***")
    else:
        print("  ✓ Alla anrop avslutade rent (stop/end_turn).")
    print()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    dry = "--dry-run" in sys.argv
    asyncio.run(run_resample(dry_run=dry))
