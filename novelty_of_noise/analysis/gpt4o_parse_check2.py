"""
Steg 1, djupare granskning: visa faktiska parsade enheter per GPT-4o-agent.
Fokus: (1) preamble-läckage, (2) om de 5 scenariokropparna är intakta,
(3) om det finns D-027-typ-fragmentering (header skild fran kropp).
"""
import sys
import json
import re
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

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


def classify_unit_v2(text: str) -> str:
    """
    Mer robust klassificering:
    - Preamble: startar med generisk intro-fras, saknar konkret scenario-innehall
    - True fragment (D-027-typ): < 8 ord ELLER ren rubrikrad utan nagot innehall
    - Scenario (potentiellt mixed): har verkligt innehall, oavsett format
    """
    words = text.split()
    n = len(words)
    stripped = text.strip()

    # Sant D-027-typ-fragment: ren rubrikrad utan brödtext
    # Kriterium: < 15 ord OCH inga meningar med verb/innehall efter rubriken
    is_pure_header_line = (
        n < 15
        and bool(re.match(r"^(\*{2}|#{1,3})\s*\S", stripped))
        and "\n" not in stripped
        and ":" not in stripped  # "**Titel**:" har kolon → har kropp
    )
    if is_pure_header_line and n < 8:
        return "b_true_fragment"

    # Preamble: startar med intro-mening om uppgiften (ej ett scenario)
    preamble_patterns = [
        r"^(creating|here are|below are|the following|these|generating|to (identify|generate|create|address))",
        r"^(risk scenarios|five (distinct|risk)|understanding|identifying)",
    ]
    for pat in preamble_patterns:
        if re.match(pat, stripped.lower()):
            return "preamble"

    # Riktigt scenario: substantiellt innehall
    if n >= 30:
        return "a_scenario"
    if n >= 8:
        return "a_short_scenario"
    return "b_true_fragment"


DATA_FILE = Path(__file__).parent.parent / "data/raw/ensemble_run_20260618T221408Z.json"

with open(DATA_FILE, encoding="utf-8") as f:
    data = json.load(f)

agents = data if isinstance(data, list) else data.get("agent_results", [])
gpt4o_agents = [a for a in agents if "openai" in a.get("agent_id", "").lower()]

print(f"\n{'='*80}")
print("STEG 1 DJUPGRANSKNING — GPT-4o parsade enheter (oforandrad _parse_scenarios)")
print(f"{'='*80}")

# Statistik
total_units = 0
count_by_class = {"a_scenario": 0, "a_short_scenario": 0, "preamble": 0, "b_true_fragment": 0}

# Analysera och rapportera per agent
for agent in gpt4o_agents:
    agent_id = agent.get("agent_id", "?")
    raw = agent.get("raw_output", "")
    if not raw:
        continue

    parsed = _parse_scenarios(raw)
    marker_hits = re.findall(r"\n\s*\*{0,2}\d+[.)]\*{0,2}\s+", raw.strip())

    print(f"\n--- {agent_id} | {len(parsed)} enheter | {len(marker_hits)} numrerade markeringar ---")
    for i, unit in enumerate(parsed):
        cls = classify_unit_v2(unit)
        count_by_class[cls] = count_by_class.get(cls, 0) + 1
        total_units += 1

        words = len(unit.split())
        has_newline = "\n" in unit
        first_line = unit.split("\n")[0].strip()[:100]
        print(f"  [{i}] cls={cls:<20} words={words:>4} newlines={'ja' if has_newline else 'nej'}")
        print(f"       first: {first_line!r}")

# Samlad bild
print(f"\n{'='*80}")
print("SAMLAD STATISTIK GPT-4o")
print(f"{'='*80}")
print(f"Totalt parsade enheter : {total_units}")
for cls, cnt in count_by_class.items():
    pct = 100*cnt/total_units if total_units else 0
    print(f"  {cls:<25}: {cnt:>4} ({pct:.1f}%)")

print()
print("D-027-typ sant fragment (b_true_fragment):", count_by_class.get("b_true_fragment", 0))
print("Preamble-läckage                         :", count_by_class.get("preamble", 0))
print("Konkreta scenarier (a_scenario)          :", count_by_class.get("a_scenario", 0))
print("Korta scenarier (a_short_scenario)       :", count_by_class.get("a_short_scenario", 0))

true_frags = count_by_class.get("b_true_fragment", 0)
print(f"\nFragmentandel GPT-4o (D-027-typ): {true_frags}/{total_units} = {100*true_frags/total_units:.1f}%")
print(f"Fragmentandel Claude (D-027-typ): 210/1084 = 19.4%")

# Visa en agent med parsade=5 for att se vad de gör
print(f"\n{'='*80}")
print("AGENTER MED parsade=5 (ingen preamble-läckage?)")
print(f"{'='*80}")
for agent in gpt4o_agents:
    agent_id = agent.get("agent_id", "?")
    raw = agent.get("raw_output", "")
    if not raw:
        continue
    parsed = _parse_scenarios(raw)
    if len(parsed) == 5:
        print(f"\n{agent_id}: {len(parsed)} enheter")
        print(f"  Forsta 5 rader raw output:")
        for line in raw.split("\n")[:5]:
            print(f"    {line!r}")
        print(f"  Forsta parsade enhet (unit[0]) forsta rad:")
        print(f"    {parsed[0].split(chr(10))[0][:120]!r}")
