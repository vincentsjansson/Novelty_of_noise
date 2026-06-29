"""
Steg 3 verifiering av ny körning (20260623):
  - stop_reason-fördelning per provider/kohort
  - Top-10 N(j) + fullständig lista
"""
import sys, json, logging
from pathlib import Path
from collections import Counter

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

logging.basicConfig(level=logging.WARNING)
sys.path.insert(0, str(Path(__file__).parent.parent))

from processing.deduplicator import Deduplicator
from processing.embedder import Embedder
from processing.corpus_loader import CorpusLoader
from processing.scorer import Scorer
from config import COUNT_FLOOR

RAW_FILE = Path(__file__).parent.parent / "data/raw/ensemble_run_20260623T195916Z.json"
with open(RAW_FILE, encoding="utf-8") as f:
    agents = json.load(f)

# ── STEG 3: stop_reason-fördelning ──────────────────────────────────────────
print("=" * 70)
print("STEG 3 — stop_reason/finish_reason per provider + kohort")
print("=" * 70)

by_provider = {"anthropic": Counter(), "openai": Counter()}
by_cohort   = {}
truncated   = []

for a in agents:
    prov   = a.get("provider", "?")
    cohort = a.get("cohort", "?")
    sr     = a.get("stop_reason", "SAKNAS")
    by_provider[prov][sr] += 1
    by_cohort.setdefault(cohort, Counter())[sr] += 1
    if sr in ("max_tokens", "length"):
        truncated.append(f"  {a['agent_id']} ({prov}, {cohort}) → {sr}")

print()
for prov, counts in by_provider.items():
    print(f"  {prov}:  {dict(counts)}")
print()
print("Per kohort:")
for cohort in ["auditors", "innovators", "chaos_pilots"]:
    if cohort in by_cohort:
        print(f"  {cohort:<15}: {dict(by_cohort[cohort])}")
print()
if truncated:
    print(f"VARNING — {len(truncated)} agent(er) fortfarande trunkerade:")
    for t in truncated:
        print(t)
    print("STOPP: höj max_tokens ytterligare.")
else:
    print("Alla agenter: 'end_turn'/'stop' — ingen trunkering. OK att fortsätta.")

# ── Steg 4–5: Scoring + top-10 ──────────────────────────────────────────────
print()
print("=" * 110)
print("STEG 4–5 — Top-10 N(j) ny körning (PROVISORISK)")
print("=" * 110)

embedder  = Embedder()
loader    = CorpusLoader()
corpus_docs = loader.load()
corpus_embs, corpus_labels = loader.get_embeddings(corpus_docs, embedder)

deduped   = Deduplicator().deduplicate(agents, embedder)
scored    = Scorer().score(deduped, corpus_embs)
ranked    = sorted([s for s in scored if s.n_j is not None], key=lambda s: -s.n_j)

print(f"Instanser: {sum(s.c_total for s in scored)}  Kluster: {len(scored)}  Rankade: {len(ranked)}")
print()
print(f"{'Rk':<3} {'N(j)':>8} {'AnoSc':>7} {'c_tot':>6} {'c_aud':>6} {'c_cha':>6} {'c_inn':>6}  Text[:70]")
print("-" * 110)
for i, s in enumerate(ranked[:10], 1):
    txt = s.canonical_text[:70].replace("\n", " ")
    print(f"  {i:<2} {s.n_j:>8.4f} {s.anomaly_score:>7.4f} {s.c_total:>6} {s.c_auditor:>6}"
          f" {s.c_chaos:>6} {s.c_innovator:>6}  {txt}")

print()
print("Fullständig rankad lista:")
print(f"{'Rk':<3} {'N(j)':>8} {'AnoSc':>7} {'c_tot':>6}  Text[:80]")
print("-" * 105)
for i, s in enumerate(ranked, 1):
    txt = s.canonical_text[:80].replace("\n", " ")
    print(f"  {i:<2} {s.n_j:>8.4f} {s.anomaly_score:>7.4f} {s.c_total:>6}  {txt}")

# SVB-identifiering (närmaste match via anomaly score vid botten)
print()
print(f"SVB best-match: rank {ranked[-1].c_total} — sista i listan?"
      f" Lägst N(j)={ranked[-1].n_j:.4f}")
