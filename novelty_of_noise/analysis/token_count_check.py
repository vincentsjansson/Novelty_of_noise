"""Kontrollerar token_count-fordelning for trunkerade vs. icke-trunkerade Claude-agenter."""
import sys, json, re
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RAW_FILE = Path(__file__).parent.parent / "data/raw/ensemble_run_20260618T221408Z.json"
with open(RAW_FILE, encoding="utf-8") as f:
    agents = json.load(f)

print(f"{'Agent-ID':<42} {'tok':>6} {'markers':>8} {'n_sc_raw':>9}")
print("-" * 70)
for agent in agents:
    if agent.get("provider") != "anthropic":
        continue
    raw = agent.get("raw_output", "")
    markers = len(re.findall(r"## Scenario\s+\d+", raw))
    tok = agent.get("token_count", 0)
    n_sc = len(agent.get("scenarios", []))
    flag = " <-- TRUNKERAD" if markers < 5 or tok == 2104 else ""
    print(f"  {agent['agent_id']:<40} {tok:>6} {markers:>8} {n_sc:>9}{flag}")
