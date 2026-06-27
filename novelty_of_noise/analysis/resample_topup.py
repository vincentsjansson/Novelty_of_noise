# Engångsskript: komplettera en ofullständig resample-körning med saknade draws.
# Identifierar vilka (draw_index, cell_tau)-kombinationer som saknas i en
# befintlig JSON-fil, kör om enbart dessa med lägre konkurrens (max_concurrent=4)
# för att undvika TPM-ratelimit, och slår samman till en ny komplett fil.
# Används för D-034:s körning där 16/140 anrop misslyckades pga TPM.

import asyncio
import json
import logging
import sys
from pathlib import Path

from config import MAX_OUTPUT_TOKENS, RESAMPLE_CELLS, RESAMPLE_DRAWS, TEST_PROMPT, RAW_OUTPUT_DIR

logger = logging.getLogger(__name__)


async def topup(existing_path: str, max_concurrent: int = 4) -> str:
    from agents.runner import AgentRunner, TemperatureCohort

    with open(existing_path, encoding="utf-8") as f:
        existing = json.load(f)

    # Bygg mängd av befintliga (draw_index, cell_tau)
    done = {(r["draw_index"], float(r["cell_tau"])) for r in existing}
    all_expected = {
        (draw, float(tau))
        for draw in range(RESAMPLE_DRAWS)
        for _, _, tau in RESAMPLE_CELLS
    }
    missing = sorted(all_expected - done)

    if not missing:
        print("Inga saknade kombinationer — körningen är redan komplett.")
        return existing_path

    print(f"Hittade {len(missing)} saknade (draw, tau)-kombinationer:")
    for draw, tau in missing:
        print(f"  draw={draw}  tau={tau}")

    runner = AgentRunner(max_concurrent=max_concurrent)

    tasks = []
    meta = []
    tau_to_cell = {float(tau): (provider, model) for provider, model, tau in RESAMPLE_CELLS}

    for draw, tau in missing:
        provider, model = tau_to_cell[tau]
        cohort = TemperatureCohort(
            name="resample_topup",
            tau=tau,
            weight=1.0,
            model_provider=provider,
            model_name=model,
        )
        agent_id = f"topup_draw{draw:02d}_tau{tau}"
        tasks.append(runner.run_single(
            prompt=TEST_PROMPT,
            cohort=cohort,
            agent_id=agent_id,
            prompt_id="bcm_001",
        ))
        meta.append((draw, tau))

    logger.info("Kör %d kompletteringsanrop (max_concurrent=%d) ...", len(tasks), max_concurrent)
    raw = await asyncio.gather(*tasks, return_exceptions=True)

    new_results = []
    for i, r in enumerate(raw):
        draw, tau = meta[i]
        if isinstance(r, Exception):
            logger.error("Komplettering misslyckades — draw=%d tau=%.1f: %s", draw, tau, r)
            continue
        r["draw_index"] = draw
        r["cell_tau"] = tau
        new_results.append(r)

    combined = existing + new_results
    logger.info("Komplettering: %d/%d lyckades. Totalt: %d/%d poster.",
                len(new_results), len(tasks), len(combined),
                RESAMPLE_DRAWS * len(RESAMPLE_CELLS))

    # Spara kombinerad fil med nytt namn
    base = Path(existing_path).stem  # t.ex. resample_run_20260627T182541Z
    out_path = Path(RAW_OUTPUT_DIR) / f"{base}_complete.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(combined, f, ensure_ascii=False, indent=2)
    logger.info("Sparad komplett fil: %s", out_path)

    # Finish_reason-check
    from collections import Counter
    counts = Counter(r.get("stop_reason", "unknown") for r in combined)
    print("\n=== finish_reason (komplett fil) ===")
    for reason, count in sorted(counts.items()):
        flag = "" if reason in ("stop", "end_turn") else " <- VARNING"
        print(f"  {reason}: {count}{flag}")

    return str(out_path)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if len(sys.argv) < 2:
        print("Användning: python resample_topup.py <befintlig_resample_run_*.json>")
        sys.exit(1)
    result_path = asyncio.run(topup(sys.argv[1]))
    print(f"\nKomplett fil: {result_path}")
