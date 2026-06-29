"""
Steg 2: Om-parsning av ensemble_run_20260618T221408Z.json med fixad parser.
Läser originalfilen (rör den INTE), applicerar ny _parse_scenarios mot alla
58 agenter, sparar till ..._reparsed.json.

Rapporterar:
- Fragment-andel före/efter, totalt och per modell (D-027-typ + preamble)
- Antal parsade enheter per agent (bör vara ~5 per agent)
- Nya klassifikationer

Inga API-anrop. Inga hyperparametrar ändras.
"""
import sys
import json
import re
from pathlib import Path
from collections import defaultdict

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).parent.parent))
from agents.runner import _parse_scenarios


RAW_FILE = Path(__file__).parent.parent / "data/raw/ensemble_run_20260618T221408Z.json"
OUT_FILE = Path(__file__).parent.parent / "data/raw/ensemble_run_20260618T221408Z_reparsed.json"


def classify_unit(text: str) -> str:
    """
    Robust klassificering.
    b_fragment : sant D-027-typ-fragment (<8 ord, ren rubrikrad utan kropp)
    preamble   : intro-mening (intro-frasmönster utan konkret scenario-innehall)
    a_scenario : substantiellt scenario-block
    """
    words = text.split()
    n = len(words)
    stripped = text.strip()

    # Sant D-027-typ-fragment: ren rubrikrad utan brödtext
    is_pure_header = (
        n < 8
        and bool(re.match(r"^(\*{2}|#{1,3})\s*\S", stripped))
        and ":" not in stripped
    )
    if is_pure_header:
        return "b_fragment"

    # Preamble-detektion
    preamble_patterns = [
        r"^(creating|here are|below are|the following|these|generating|"
        r"to (identify|generate|create|address)|certainly[,!]|sure[,!])",
        r"^(risk scenarios|five (distinct|risk)|understanding|identifying|"
        r"when developing|developing)",
    ]
    for pat in preamble_patterns:
        if re.match(pat, stripped.lower()):
            return "preamble"

    if n >= 30:
        return "a_scenario"
    if n >= 8:
        return "a_short_scenario"
    return "b_fragment"


# ---- Ladda rådata ----
with open(RAW_FILE, encoding="utf-8") as f:
    data = json.load(f)

agents = data if isinstance(data, list) else data.get("agent_results", [])

# ---- Statistik före (använder det gamla scenarios-fältet) ----
before_stats = defaultdict(lambda: {"total": 0, "fragment": 0, "preamble": 0})
for agent in agents:
    provider = agent.get("provider", "unknown")
    old_scenarios = agent.get("scenarios", [])
    for sc in old_scenarios:
        cls = classify_unit(sc)
        before_stats[provider]["total"] += 1
        if cls == "b_fragment":
            before_stats[provider]["fragment"] += 1
        elif cls == "preamble":
            before_stats[provider]["preamble"] += 1

# ---- Kör om-parsning ----
reparsed_agents = []
after_stats = defaultdict(lambda: {"total": 0, "fragment": 0, "preamble": 0})
per_agent_report = []

for agent in agents:
    agent_id = agent.get("agent_id", "?")
    provider = agent.get("provider", "unknown")
    raw = agent.get("raw_output", "")

    new_scenarios = _parse_scenarios(raw, provider)
    n_new = len(new_scenarios)

    frags = sum(1 for s in new_scenarios if classify_unit(s) == "b_fragment")
    preambles = sum(1 for s in new_scenarios if classify_unit(s) == "preamble")

    after_stats[provider]["total"] += n_new
    after_stats[provider]["fragment"] += frags
    after_stats[provider]["preamble"] += preambles

    per_agent_report.append({
        "agent_id": agent_id,
        "provider": provider,
        "before": len(agent.get("scenarios", [])),
        "after": n_new,
        "frags_after": frags,
        "preambles_after": preambles,
    })

    new_agent = dict(agent)
    new_agent["scenarios"] = new_scenarios
    new_agent["scenarios_parser_version"] = "D-027-AltA+D-028b"
    reparsed_agents.append(new_agent)

# ---- Spara reparsed ----
with open(OUT_FILE, "w", encoding="utf-8") as f:
    json.dump(reparsed_agents, f, ensure_ascii=False, indent=2)

# ---- Rapport ----
print()
print("=" * 80)
print("STEG 2 — Omparsning klar")
print(f"  Input : {RAW_FILE.name}")
print(f"  Output: {OUT_FILE.name}")
print("=" * 80)

print()
print("FÖRE-EFTER per modell:")
print(f"{'Provider':<12} {'Tot_fore':>9} {'Frag_fore':>10} {'Preamb_fore':>12} |"
      f" {'Tot_efter':>9} {'Frag_efter':>10} {'Preamb_efter':>12}")
print("-" * 80)
for prov in sorted(set(before_stats) | set(after_stats)):
    bf = before_stats[prov]
    af = after_stats[prov]
    bf_fpct = 100 * bf["fragment"] / bf["total"] if bf["total"] else 0
    af_fpct = 100 * af["fragment"] / af["total"] if af["total"] else 0
    print(
        f"  {prov:<10} {bf['total']:>9} {bf['fragment']:>8} ({bf_fpct:.1f}%)"
        f" {bf['preamble']:>8}  |"
        f" {af['total']:>9} {af['fragment']:>8} ({af_fpct:.1f}%)"
        f" {af['preamble']:>8}"
    )

# Totaler
tot_bf_total = sum(v["total"] for v in before_stats.values())
tot_bf_frag = sum(v["fragment"] for v in before_stats.values())
tot_bf_pre = sum(v["preamble"] for v in before_stats.values())
tot_af_total = sum(v["total"] for v in after_stats.values())
tot_af_frag = sum(v["fragment"] for v in after_stats.values())
tot_af_pre = sum(v["preamble"] for v in after_stats.values())
tot_bf_fpct = 100 * tot_bf_frag / tot_bf_total if tot_bf_total else 0
tot_af_fpct = 100 * tot_af_frag / tot_af_total if tot_af_total else 0

print("-" * 80)
print(
    f"  {'TOTALT':<10} {tot_bf_total:>9} {tot_bf_frag:>8} ({tot_bf_fpct:.1f}%)"
    f" {tot_bf_pre:>8}  |"
    f" {tot_af_total:>9} {tot_af_frag:>8} ({tot_af_fpct:.1f}%)"
    f" {tot_af_pre:>8}"
)

print()
print("Per-agent-rapport (agenter dar parsade enheter avviker fran 5):")
print(f"{'Agent-ID':<40} {'fore':>5} {'efter':>6} {'frags':>6} {'preamb':>7}")
print("-" * 70)
for r in per_agent_report:
    flag = " <-- AVVIKER" if r["after"] != 5 else ""
    if r["after"] != 5 or r["frags_after"] > 0 or r["preambles_after"] > 0:
        print(
            f"  {r['agent_id']:<38} {r['before']:>5} {r['after']:>6}"
            f" {r['frags_after']:>6} {r['preambles_after']:>7}{flag}"
        )

print()
print("SUMMARY:")
print(f"  D-027-typ fragment: {tot_bf_frag}/{tot_bf_total} ({tot_bf_fpct:.1f}%)"
      f" -> {tot_af_frag}/{tot_af_total} ({tot_af_fpct:.1f}%)")
print(f"  Preamble-läckage  : {tot_bf_pre}/{tot_bf_total}"
      f" -> {tot_af_pre}/{tot_af_total}")
print(f"  Total parsade enheter: {tot_bf_total} -> {tot_af_total}")
print(f"  Malsiffra: ~{29 * 5 + 29 * 5} enheter (58 agenter × 5 scenarier)")
