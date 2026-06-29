"""
K4: Finns stop_reason / finish_reason i originaldata?
Inspekterar nycklar pa alla niva'er for ett Claude- och ett GPT-4o-objekt.
"""
import sys, json
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RAW_FILE = Path(__file__).parent.parent / "data/raw/ensemble_run_20260618T221408Z.json"
with open(RAW_FILE, encoding="utf-8") as f:
    agents = json.load(f)

def show_keys(obj, indent=0, max_depth=4):
    prefix = "  " * indent
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, (dict, list)) and indent < max_depth:
                print(f"{prefix}{k!r}: ({type(v).__name__})")
                show_keys(v, indent+1, max_depth)
            else:
                val_repr = repr(v)[:80] if not isinstance(v, str) or len(v) < 80 else repr(v[:80]) + "..."
                print(f"{prefix}{k!r}: {val_repr}")
    elif isinstance(obj, list) and obj:
        print(f"{prefix}[list, len={len(obj)}] first element:")
        show_keys(obj[0], indent+1, max_depth)

anthropic_agent = next((a for a in agents if a.get("provider") == "anthropic"), None)
openai_agent    = next((a for a in agents if a.get("provider") == "openai"), None)

print("=" * 70)
print("ANTHROPIC-AGENT (auditors_0_anthropic) — alla nycklar:")
print("=" * 70)
show_keys(anthropic_agent)

print()
print("=" * 70)
print("GPT-4o-AGENT (auditors_0_openai) — alla nycklar:")
print("=" * 70)
show_keys(openai_agent)

# Letar specifikt efter stop_reason/finish_reason pa alla niva'er
CANDIDATE_KEYS = {"stop_reason", "finish_reason", "stop_sequence", "stop",
                  "finish", "completion_tokens", "completion_reason"}

def find_keys(obj, target_keys, path=""):
    found = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            full_path = f"{path}.{k}" if path else k
            if k.lower() in target_keys or any(t in k.lower() for t in target_keys):
                found.append((full_path, v))
            found.extend(find_keys(v, target_keys, full_path))
    elif isinstance(obj, list):
        for i, item in enumerate(obj[:3]):
            found.extend(find_keys(item, target_keys, f"{path}[{i}]"))
    return found

print()
print("=" * 70)
print("SONDERING — stopp/avslutningsfalt:")
print("=" * 70)
for label, agent in [("ANTHROPIC", anthropic_agent), ("GPT-4o", openai_agent)]:
    hits = find_keys(agent, CANDIDATE_KEYS)
    if hits:
        print(f"\n{label}: HITTADE FALT:")
        for path, val in hits:
            print(f"  {path}: {val!r}")
    else:
        print(f"\n{label}: INGA stopp/avslutningstypsfalt hittade.")
