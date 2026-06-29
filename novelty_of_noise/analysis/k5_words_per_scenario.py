"""
K5: Ord/scenario per kohort pa reparsad data (Claude-agenter).
Validerar K3:s mekanism: om auditors har fler ord/scenario -> de ockuperar
mer av token-budgeten per scenario -> mer trunkering vid lag tal scenarier.
"""
import sys, json
from pathlib import Path
from collections import defaultdict
import statistics

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REP_FILE = Path(__file__).parent.parent / "data/raw/ensemble_run_20260618T221408Z_reparsed.json"
with open(REP_FILE, encoding="utf-8") as f:
    agents = json.load(f)

# Samla ord/scenario per kohort (Claude only, full scenarios only)
cohort_words = defaultdict(list)
agent_stats = []

for agent in agents:
    if agent.get("provider") != "anthropic":
        continue
    cohort = agent.get("cohort", "unknown")
    scenarios = agent.get("scenarios", [])
    word_counts = [len(s.split()) for s in scenarios]
    if word_counts:
        cohort_words[cohort].extend(word_counts)
        agent_stats.append({
            "agent_id": agent["agent_id"],
            "cohort": cohort,
            "n_scenarios": len(scenarios),
            "mean_words": sum(word_counts) / len(word_counts),
            "max_words": max(word_counts),
            "total_words": sum(word_counts),
        })

print("=" * 70)
print("K5 — Ord/scenario per kohort (Claude, reparsad data)")
print("=" * 70)
print()
print(f"{'Kohort':<15} {'N-sc':>5} {'Mean':>8} {'Median':>8} {'Min':>6} {'Max':>6}")
print("-" * 55)
for cohort in ["auditors", "innovators", "chaos_pilots"]:
    wc = cohort_words[cohort]
    if not wc:
        continue
    print(f"  {cohort:<13} {len(wc):>5} {statistics.mean(wc):>8.1f}"
          f" {statistics.median(wc):>8.1f} {min(wc):>6} {max(wc):>6}")

print()
print("Per-agent medelvarde (Claude):")
print(f"{'Agent-ID':<42} {'n':>3} {'mean_w':>8} {'tot_w':>8}")
print("-" * 65)
for s in sorted(agent_stats, key=lambda x: x["cohort"]):
    print(f"  {s['agent_id']:<40} {s['n_scenarios']:>3}"
          f" {s['mean_words']:>8.1f} {s['total_words']:>8}")

# Slutsats
aud_mean = statistics.mean(cohort_words.get("auditors", [1]))
inn_mean = statistics.mean(cohort_words.get("innovators", [1]))
cha_mean = statistics.mean(cohort_words.get("chaos_pilots", [1]))

print()
print("Slutsats:")
if aud_mean > inn_mean and aud_mean > cha_mean:
    print(f"  Auditors: {aud_mean:.1f} ord/sc > Innovators: {inn_mean:.1f} > Chaos: {cha_mean:.1f}")
    print("  K3:s mekanism STODS: auditors producerar fler ord/scenario ->")
    print("  tar mer av token-budgeten -> fler agenter trunkeras vid 4/5.")
elif aud_mean < cha_mean:
    print(f"  Auditors: {aud_mean:.1f} < Chaos: {cha_mean:.1f} -> K3-mekanismen FALLER.")
    print("  Snedvridningen har en annan orsak som maste hittas.")
else:
    print(f"  Aud={aud_mean:.1f} Inn={inn_mean:.1f} Cha={cha_mean:.1f} -> ingen tydlig ordning.")
