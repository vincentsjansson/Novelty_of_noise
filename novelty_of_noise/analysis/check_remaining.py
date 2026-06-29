"""
Kortfattad kontroll: (1) kvarvarande fragment, (2) agenter med <5 scenarios
med rotorsaksklassificering.
"""
import sys, json, re
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).parent.parent))

RAW_FILE  = Path(__file__).parent.parent / "data/raw/ensemble_run_20260618T221408Z.json"
REP_FILE  = Path(__file__).parent.parent / "data/raw/ensemble_run_20260618T221408Z_reparsed.json"

with open(RAW_FILE,  encoding="utf-8") as f: raw_data  = json.load(f)
with open(REP_FILE,  encoding="utf-8") as f: rep_data  = json.load(f)

raw_by_id = {a["agent_id"]: a for a in (raw_data if isinstance(raw_data, list) else [])}

print("=== KVARVARANDE FRAGMENT (b_true_fragment) i reparsed.json ===")
frag_count = 0
for agent in rep_data:
    for sc in agent.get("scenarios", []):
        words = sc.split()
        is_hdr = bool(re.match(r"^(\*{2}|#{1,3})\s*\S", sc.strip()))
        if is_hdr and len(words) < 8 and ":" not in sc:
            frag_count += 1
            print(f"  [{agent['agent_id']}]: {sc.strip()!r}  ({len(words)} ord)")
if frag_count == 0:
    print("  Inga fragment kvar.")
print()

print("=== AGENTER MED < 5 SCENARIOS (reparsed) — ROTORSAK ===")
for agent in rep_data:
    n = len(agent.get("scenarios", []))
    if n == 5:
        continue
    agent_id = agent["agent_id"]
    provider = agent.get("provider", "?")
    raw = raw_by_id.get(agent_id, {}).get("raw_output", "")
    n_markers = len(re.findall(r"## Scenario\s+\d+", raw))
    raw_words = len(raw.split())
    # Kolla om texten verkar trunkerad (slutar abrupt)
    last_line = raw.strip().split("\n")[-1]

    if n_markers < 5 and provider == "anthropic":
        cause = f"modell genererade bara {n_markers} scenarios i raw (max_tokens-trunkering?)"
    elif provider == "openai" and n < 5:
        cause = "GPT-4o raw hade < 5 nummrerade items"
    else:
        cause = "okant"

    print(f"  {agent_id:<40} n={n}  markers={n_markers}  raw_words={raw_words}")
    print(f"    Rotorsak: {cause}")
    print(f"    Sista rad: {last_line[:80]!r}")
    print()
