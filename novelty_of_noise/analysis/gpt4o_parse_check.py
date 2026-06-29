"""
Engångsskript — Steg 1: GPT-4o-täckningskoll.
Applicerar befintlig, OFÖRÄNDRAD _parse_scenarios mot alla 29 GPT-4o-agenter.
Ingen kodändring, ingen outputfil — enbart diagnos.
"""
import sys
import json
import re
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Replikera _parse_scenarios exakt som den ser ut i runner.py (rad 290-328)
def _parse_scenarios(raw_output: str) -> list[str]:
    MARKER = r"\*{0,2}\d+[.)]\*{0,2}\s+"
    parts = re.split(r"\n\s*" + MARKER, raw_output.strip())
    if len(parts) > 1:
        cleaned = []
        for i, p in enumerate(parts):
            p = p.strip()
            if not p:
                continue
            if i == 0:
                is_numbered_start = bool(re.match(r"^\*{0,2}\d+[.)]\*{0,2}\s+", p))
                if not is_numbered_start and len(p.split()) < 10:
                    continue
                p = re.sub(r"^\*{0,2}\d+[.)]\*{0,2}\s+", "", p).strip()
                if not p:
                    continue
            cleaned.append(p)
        return cleaned if cleaned else [p.strip() for p in parts if p.strip()]
    parts = [p.strip() for p in raw_output.split("\n\n") if p.strip()]
    return parts if parts else [raw_output.strip()]


def classify_unit(text: str) -> str:
    """
    (a) konkret scenario   — > 20 ord, startar EJ med ren rubrik
    (b) rent fragment      — < 8 ord ELLER ren rubrik utan substantiellt innehåll
    (c) blandning          — startar med rubrik men har substantiellt innehåll (> 20 ord totalt)
    """
    words = text.split()
    n = len(words)
    # Ren rubrik: startar med ** eller ## och är kort
    is_header_start = bool(re.match(r"^(\*{2}|#{1,3})\s*\S", text))
    has_body = "\n" in text and n > 20

    if n < 8:
        return "b_fragment"
    if is_header_start and not has_body:
        # Kort header-liknande utan kropp
        return "b_fragment"
    if is_header_start and has_body:
        return "c_mixed"
    if n > 20:
        return "a_scenario"
    # 8–20 ord, ej header: marginellt
    return "a_scenario"


DATA_FILE = Path(__file__).parent.parent / "data/raw/ensemble_run_20260618T221408Z.json"

with open(DATA_FILE, encoding="utf-8") as f:
    data = json.load(f)

# Hantera rot-struktur (lista eller dict)
if isinstance(data, list):
    agents = data
elif isinstance(data, dict):
    agents = data.get("agent_results", [])
else:
    print("ERROR: okänd JSON-struktur")
    sys.exit(1)

# Filtrera GPT-4o-agenter
gpt4o_agents = [a for a in agents if "openai" in a.get("agent_id", "").lower()]

print(f"\nHittade {len(gpt4o_agents)} GPT-4o-agenter i rådata.\n")

total_parsed = 0
total_fragments = 0
total_scenarios = 0
total_mixed = 0

# Spara exempel för rapportering
fragment_examples = []
scenario_examples = []
mixed_examples = []

agent_summary = []

for agent in gpt4o_agents:
    agent_id = agent.get("agent_id", "?")
    raw = agent.get("raw_output", "")
    if not raw:
        print(f"  VARNING: {agent_id} saknar raw_output")
        continue

    parsed = _parse_scenarios(raw)
    n_parsed = len(parsed)

    # Räkna split-väg (numrerad eller fallback)
    marker_hits = re.findall(r"\n\s*\*{0,2}\d+[.)]\*{0,2}\s+", raw.strip())
    used_fallback = len(marker_hits) == 0

    counts = {"a_scenario": 0, "b_fragment": 0, "c_mixed": 0}
    for unit in parsed:
        cls = classify_unit(unit)
        counts[cls] += 1

    total_parsed += n_parsed
    total_fragments += counts["b_fragment"]
    total_scenarios += counts["a_scenario"]
    total_mixed += counts["c_mixed"]

    agent_summary.append({
        "agent_id": agent_id,
        "n_parsed": n_parsed,
        "a": counts["a_scenario"],
        "b": counts["b_fragment"],
        "c": counts["c_mixed"],
        "fallback": used_fallback,
    })

    # Samla exempel (max 3 per typ, totalt)
    for unit in parsed:
        cls = classify_unit(unit)
        snippet = unit.replace("\n", " ").strip()[:120]
        if cls == "b_fragment" and len(fragment_examples) < 5:
            fragment_examples.append(f"  [{agent_id}] {snippet!r}")
        elif cls == "a_scenario" and len(scenario_examples) < 3:
            scenario_examples.append(f"  [{agent_id}] {snippet!r}")
        elif cls == "c_mixed" and len(mixed_examples) < 3:
            mixed_examples.append(f"  [{agent_id}] {snippet!r}")


# ---- RAPPORT ----
print("=" * 80)
print("STEG 1 — GPT-4o parse-täckningskoll (oförändrad _parse_scenarios)")
print("=" * 80)

print(f"\n{'Agent-ID':<40} {'Parsade':>7} {'a':>5} {'b':>5} {'c':>5} {'Fallback':>9}")
print("-" * 75)
for s in agent_summary:
    fb = "JA" if s["fallback"] else "nej"
    print(f"  {s['agent_id']:<38} {s['n_parsed']:>7} {s['a']:>5} {s['b']:>5} {s['c']:>5} {fb:>9}")

print("-" * 75)
print(f"  {'TOTALT':<38} {total_parsed:>7} {total_scenarios:>5} {total_fragments:>5} {total_mixed:>5}")
print()

frag_pct = 100 * total_fragments / total_parsed if total_parsed else 0
print(f"Fragmentandel GPT-4o : {total_fragments}/{total_parsed} = {frag_pct:.1f}%")
print(f"Fragmentandel Claude : 210/1084 = 19.4%  (D-027)")
print()

fallback_agents = [s["agent_id"] for s in agent_summary if s["fallback"]]
if fallback_agents:
    print(f"VARNING: {len(fallback_agents)} agenter använde \\'\\\\n\\\\n\\'-fallbacken:")
    for a in fallback_agents:
        print(f"  {a}")
else:
    print("Ingen GPT-4o-agent använde \\n\\n-fallbacken (numrerad split höll).")

print()
if fragment_examples:
    print("Exempel på fragment (typ b):")
    for e in fragment_examples:
        print(e)
else:
    print("Inga fragment (typ b) hittades.")

print()
if mixed_examples:
    print("Exempel pa blandning (typ c):")
    for e in mixed_examples:
        print(e)

print()
if scenario_examples:
    print("Exempel pa konkreta scenarier (typ a):")
    for e in scenario_examples:
        print(e)

# Visa rå output-fragment för första GPT-4o-agenten (första 60 rader)
if gpt4o_agents:
    first = gpt4o_agents[0]
    raw_sample = first.get("raw_output", "")
    print(f"\n{'='*80}")
    print(f"RAW OUTPUT (forsta 60 rader): {first.get('agent_id','?')}")
    print("=" * 80)
    for i, line in enumerate(raw_sample.split("\n")[:60], 1):
        print(f"  {i:>3}: {line}")
