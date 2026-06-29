"""
K6: Rate-normaliserad phi-diagnostik (INGA formelandringar, INGEN API-anvandning).
Kör dedup pa reparsad data, beraknar:
  phi_raw  = (c_chaos - c_aud) / (c_total + eps)   [befintlig formel]
  phi_norm = (c_chaos/N_chaos_total - c_aud/N_aud_total)  [diagnostik]
Jamfor top-20 per phi_raw vs phi_norm.
Scorer.py och N(j)-formeln andras INTE.
"""
import sys, json, logging
from pathlib import Path
import math

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

logging.basicConfig(level=logging.WARNING)  # tyst

sys.path.insert(0, str(Path(__file__).parent.parent))
from processing.deduplicator import Deduplicator
from processing.embedder import Embedder
from config import EPSILON, ALPHA, BETA, COUNT_FLOOR

REP_FILE = Path(__file__).parent.parent / "data/raw/ensemble_run_20260618T221408Z_reparsed.json"

with open(REP_FILE, encoding="utf-8") as f:
    agents = json.load(f)

print("Kör dedup pa reparsad data... (lokal SentenceTransformers, kan ta 30–60 sek)")
embedder    = Embedder()
deduplicator = Deduplicator()
clusters    = deduplicator.deduplicate(agents, embedder)

# Rater (totalt genererade scenarios per kohort)
N_aud   = sum(c.c_auditor  for c in clusters)
N_chaos = sum(c.c_chaos    for c in clusters)
N_inn   = sum(c.c_innovator for c in clusters)

print(f"\nDedup klar: {sum(c.c_total for c in clusters)} instanser -> {len(clusters)} kluster")
print(f"  N_aud={N_aud}  N_chaos={N_chaos}  N_inn={N_inn}")

def sigma(x):
    return 1.0 / (1.0 + math.exp(-x))

# Berakna phi_raw och phi_norm for varje kluster
records = []
for c in clusters:
    if c.c_total < COUNT_FLOOR:
        continue
    phi_raw  = (c.c_chaos - c.c_auditor) / (c.c_total + EPSILON)
    r_chaos  = c.c_chaos   / N_chaos if N_chaos > 0 else 0.0
    r_aud    = c.c_auditor / N_aud   if N_aud   > 0 else 0.0
    phi_norm = r_chaos - r_aud       # rate-differens (diagnostik)

    records.append({
        "text":       c.canonical_text[:70].replace("\n", " "),
        "c_total":    c.c_total,
        "c_aud":      c.c_auditor,
        "c_chaos":    c.c_chaos,
        "phi_raw":    phi_raw,
        "phi_norm":   phi_norm,
        "sig_raw":    sigma(ALPHA * phi_raw  - BETA),
        "sig_norm":   sigma(ALPHA * phi_norm - BETA),
    })

# Top-20 per phi_raw och phi_norm
top_raw  = sorted(records, key=lambda r: -r["phi_raw"])[:20]
top_norm = sorted(records, key=lambda r: -r["phi_norm"])[:20]

top_raw_texts  = {r["text"][:40] for r in top_raw}
top_norm_texts = {r["text"][:40] for r in top_norm}
overlap = len(top_raw_texts & top_norm_texts)

print()
print("=" * 90)
print("K6 — TOP-20 per phi_RAW (befintlig formel)")
print("=" * 90)
print(f"{'Rk':<3} {'c_tot':>5} {'c_aud':>5} {'c_cha':>5} {'phi_raw':>8} {'sig(raw)':>9}  Text[:65]")
print("-" * 90)
for i, r in enumerate(top_raw, 1):
    print(f"  {i:<2} {r['c_total']:>5} {r['c_aud']:>5} {r['c_chaos']:>5}"
          f" {r['phi_raw']:>8.4f} {r['sig_raw']:>9.4f}  {r['text'][:65]}")

print()
print("=" * 90)
print("K6 — TOP-20 per phi_NORM (rate-differens, diagnostik)")
print("=" * 90)
print(f"{'Rk':<3} {'c_tot':>5} {'c_aud':>5} {'c_cha':>5} {'phi_norm':>9} {'sig(norm)':>10}  Text[:65]")
print("-" * 90)
for i, r in enumerate(top_norm, 1):
    print(f"  {i:<2} {r['c_total']:>5} {r['c_aud']:>5} {r['c_chaos']:>5}"
          f" {r['phi_norm']:>9.5f} {r['sig_norm']:>10.4f}  {r['text'][:65]}")

print()
print(f"Overlapp top-20 phi_raw vs phi_norm: {overlap}/20")
print()

# Jamforelsetabell - vilka scenario byter rank?
raw_ranks  = {r["text"][:40]: i+1 for i, r in enumerate(top_raw)}
norm_ranks = {r["text"][:40]: i+1 for i, r in enumerate(top_norm)}
all_top_texts = set(raw_ranks) | set(norm_ranks)

print("Rankingskiftningar (forekommer i minst en top-20):")
print(f"{'Text[:40]':<42} {'raw_rk':>7} {'norm_rk':>8}  {'Delta':>6}")
print("-" * 70)
rows = []
for t in all_top_texts:
    rr = raw_ranks.get(t, ">20")
    nr = norm_ranks.get(t, ">20")
    delta = ""
    if isinstance(rr, int) and isinstance(nr, int):
        delta = f"{nr - rr:+d}"
    rows.append((rr if isinstance(rr, int) else 99, t, rr, nr, delta))
for _, t, rr, nr, delta in sorted(rows):
    print(f"  {t:<42} {str(rr):>7} {str(nr):>8}  {delta:>6}")
