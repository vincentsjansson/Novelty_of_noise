"""
K2: Konsolideringsverifiering per Claude-agent.
     For varje agent som FORE gav >5 enheter: bekrafta exakt 5 EFTER
     (eller 4 for de trunkerade).
K3: Trunkeringsfordelning over Auditors / Innovators / Chaos Pilots.
"""
import sys, json, re
from pathlib import Path
from collections import defaultdict

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RAW_FILE = Path(__file__).parent.parent / "data/raw/ensemble_run_20260618T221408Z.json"
REP_FILE = Path(__file__).parent.parent / "data/raw/ensemble_run_20260618T221408Z_reparsed.json"

with open(RAW_FILE, encoding="utf-8") as f:
    raw_agents = json.load(f)
with open(REP_FILE, encoding="utf-8") as f:
    rep_agents = json.load(f)

raw_by_id = {a["agent_id"]: a for a in raw_agents}
rep_by_id = {a["agent_id"]: a for a in rep_agents}

print("=" * 75)
print("K2 — Konsolideringsverifiering per Claude-agent")
print("   (FORE>5 -> EFTER ska vara 5, eller 4 om trunkerad)")
print("=" * 75)

problems = []
ok_consolidated = 0
already_correct = 0

anthropic_agents = [a for a in rep_agents if a.get("provider") == "anthropic"]
print(f"\n{'Agent-ID':<42} {'FORE':>5} {'EFTER':>6}  Status")
print("-" * 70)

for agent in anthropic_agents:
    agent_id = agent["agent_id"]
    n_after = len(agent.get("scenarios", []))
    raw = raw_by_id.get(agent_id, {})
    n_before = len(raw.get("scenarios", []))

    if n_before > 5 and n_after == 5:
        status = "OK — konsoliderad korrekt"
        ok_consolidated += 1
    elif n_before > 5 and n_after == 4:
        status = "OK — konsoliderad + trunkerad (4/5)"
        ok_consolidated += 1
    elif n_before > 5 and n_after == 3:
        status = "OK — konsoliderad + starkt trunkerad (3/5)"
        ok_consolidated += 1
    elif n_before <= 5 and n_after == n_before:
        status = "OK — ingen fragm. fore heller"
        already_correct += 1
    elif n_before == 4 and n_after == 4:
        status = "OK — 4 scenarios i raw (trunkerad fore och efter)"
        already_correct += 1
    else:
        status = f"PROBLEM — ovantad kombination"
        problems.append({"agent_id": agent_id, "before": n_before, "after": n_after})

    print(f"  {agent_id:<40} {n_before:>5} {n_after:>6}  {status}")

print()
if problems:
    print(f"PROBLEM-AGENTER: {len(problems)}")
    for p in problems:
        print(f"  {p['agent_id']}: fore={p['before']} efter={p['after']}")
else:
    print("Inga oforklarade kombinationer — K2 godkand.")

print(f"\n  Konsoliderade (fore >5): {ok_consolidated}")
print(f"  Redan korrekta (fore <=5): {already_correct}")
print(f"  Totalt Claude-agenter: {len(anthropic_agents)}")

# ---- K3 ----
print()
print("=" * 75)
print("K3 — Trunkeringsfordelning over kohorter")
print("   (trunkerad = agent genererade <5 scenarios i raw_output)")
print("=" * 75)

cohort_stats = defaultdict(lambda: {"total": 0, "truncated": 0, "agents": []})

for agent in anthropic_agents:
    agent_id = agent["agent_id"]
    cohort = agent.get("cohort", "unknown")
    n_after = len(agent.get("scenarios", []))

    cohort_stats[cohort]["total"] += 1

    # Trunkerad: <5 scenarios i reparsad data
    # (inkluderar auditors_0 som har 5 men Scenario 5 ar trunkerat till enbart rubrik)
    raw = raw_by_id.get(agent_id, {})
    n_markers = len(re.findall(r"## Scenario\s+\d+", raw.get("raw_output", "")))
    token_count = raw.get("token_count", 0)

    is_truncated = n_markers < 5 or (n_markers == 5 and n_after == 5 and
                                      any(len(s.split()) < 10 for s in agent.get("scenarios", [])))

    if is_truncated:
        cohort_stats[cohort]["truncated"] += 1
        cohort_stats[cohort]["agents"].append(
            f"{agent_id} ({n_markers} markers, tok={token_count})"
        )

print()
print(f"{'Kohort':<20} {'Agenter':>8} {'Trunkerade':>11} {'Andel':>8}")
print("-" * 55)
for cohort in ["auditors", "innovators", "chaos_pilots"]:
    s = cohort_stats[cohort]
    pct = 100 * s["truncated"] / s["total"] if s["total"] else 0
    print(f"  {cohort:<18} {s['total']:>8} {s['truncated']:>11} {pct:>7.1f}%")

print()
print("Detaljer per kohort:")
for cohort in ["auditors", "innovators", "chaos_pilots"]:
    s = cohort_stats[cohort]
    if s["agents"]:
        print(f"\n  {cohort}:")
        for a in s["agents"]:
            print(f"    {a}")

# Slutsats om snedvridning
aud = cohort_stats["auditors"]
inn = cohort_stats["innovators"]
cha = cohort_stats["chaos_pilots"]
aud_pct = 100 * aud["truncated"] / aud["total"] if aud["total"] else 0
inn_pct = 100 * inn["truncated"] / inn["total"] if inn["total"] else 0
cha_pct = 100 * cha["truncated"] / cha["total"] if cha["total"] else 0

print()
print("Slutsats snedvridning:")
if aud_pct > inn_pct and aud_pct > cha_pct:
    print(f"  Trunkeringen ar SNODD MOT AUDITORS ({aud_pct:.1f}%),")
    print(f"  INTE mot hog-tau-kohorter (Innovators {inn_pct:.1f}%, Chaos {cha_pct:.1f}%).")
    print("  Hypotesen i prompten (hog-tau -> langre prosa -> mer trunkering) FALSIFIERAS.")
    print("  Konsekvens for flat-tau: trunkeringen paverkar AUDITOR-kohorten mest,")
    print("  vilket UNDERSKATTAR auditor-scenariers c_aud-bidrag, inte overskatter det.")
elif cha_pct >= aud_pct:
    print(f"  Trunkeringen ar snedd mot Chaos ({cha_pct:.1f}%) vs Auditors ({aud_pct:.1f}%).")
    print("  Hypotesen delvis bekraftad.")
else:
    print(f"  Ingen tydlig snedvridning: Aud={aud_pct:.1f}% Inn={inn_pct:.1f}% Cha={cha_pct:.1f}%")
