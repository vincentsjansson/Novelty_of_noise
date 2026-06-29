"""
Undersöker varför vissa Claude-agenter ger 4 (eller 3) scenarier istf. 5.
Tittar på: (1) antal ## Scenario N: markeringar i råtexten, (2) raw-format.
"""
import sys, json, re
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).parent.parent))
from agents.runner import _parse_scenarios

RAW_FILE = Path(__file__).parent.parent / "data/raw/ensemble_run_20260618T221408Z.json"

with open(RAW_FILE, encoding="utf-8") as f:
    data = json.load(f)

agents = data if isinstance(data, list) else data.get("agent_results", [])

problem_agents = []
for agent in agents:
    agent_id = agent.get("agent_id", "?")
    provider = agent.get("provider", "unknown")
    if provider != "anthropic":
        continue
    raw = agent.get("raw_output", "")
    parsed = _parse_scenarios(raw, provider)
    n_parsed = len(parsed)
    markers = re.findall(r"## Scenario\s+\d+", raw)
    if n_parsed != 5:
        problem_agents.append({
            "agent_id": agent_id,
            "n_parsed": n_parsed,
            "n_markers": len(markers),
            "markers_found": markers,
            "raw": raw,
        })

print(f"\nAntal Claude-agenter med != 5 parsade scenarios: {len(problem_agents)}\n")

# Identifiera rotorsak per agent
for p in problem_agents:
    print(f"{'='*70}")
    print(f"Agent: {p['agent_id']} | parsade={p['n_parsed']} | markeringar i raw={p['n_markers']}")
    print(f"Markeringar: {p['markers_found']}")
    # Visa de forsta raderna för att se format
    lines = p["raw"].split("\n")
    # Visa rader som innehaller ## Scenario eller nagon header-variabel
    header_lines = [(i+1, l) for i, l in enumerate(lines)
                    if re.search(r"## Scenario|^#{1,3}\s+Scenario", l, re.I)]
    if header_lines:
        print("  Scenario-rubrikrader i raw:")
        for lineno, line in header_lines:
            print(f"    rad {lineno:>4}: {line.strip()!r}")
    else:
        print("  INGA ## Scenario-rubriker hittade i raw_output!")
        print("  De forsta 10 raderna:")
        for i, l in enumerate(lines[:10]):
            print(f"    {i+1:>4}: {l!r}")

    print()

# Finn kvarvarande fragment (om nagon)
REPARSED_FILE = Path(__file__).parent.parent / "data/raw/ensemble_run_20260618T221408Z_reparsed.json"
with open(REPARSED_FILE, encoding="utf-8") as f:
    reparsed = json.load(f)

print("="*70)
print("Kvarvarande fragment i reparsed.json (om nagon):")
frag_count = 0
for agent in reparsed:
    for sc in agent.get("scenarios", []):
        words = sc.split()
        is_hdr = bool(re.match(r"^(\*{2}|#{1,3})\s*\S", sc.strip()))
        if is_hdr and len(words) < 8 and ":" not in sc:
            frag_count += 1
            print(f"  [{agent['agent_id']}]: {sc.strip()!r}")
if frag_count == 0:
    print("  Inga fragment kvar.")
