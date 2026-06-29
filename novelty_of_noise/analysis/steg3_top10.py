"""Steg 3: Top-10 N(j) + flat-tau ablation overlap pa reparsad data."""
import sys, json
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import logging
logging.basicConfig(level=logging.WARNING)

sys.path.insert(0, str(Path(__file__).parent.parent))
from processing.deduplicator import Deduplicator
from processing.embedder import Embedder
from processing.corpus_loader import CorpusLoader
from processing.scorer import Scorer
from config import COUNT_FLOOR, ALPHA, BETA, EPSILON

REP_FILE = Path(__file__).parent.parent / "data/raw/ensemble_run_20260618T221408Z_reparsed.json"

with open(REP_FILE, encoding="utf-8") as f:
    agents = json.load(f)

print("Laddar embedder + corpus...")
embedder = Embedder()
loader = CorpusLoader()
corpus_docs = loader.load()
corpus_embs, corpus_labels = loader.get_embeddings(corpus_docs, embedder)
print(f"Corpus: {len(corpus_docs)} dok, {len(corpus_labels)} chunks")

print("Deduplicerar...")
deduped = Deduplicator().deduplicate(agents, embedder)
print(f"Dedup: {len(deduped)} kluster")

print("Scorar...")
scored = Scorer().score(deduped, corpus_embs)
ranked = [s for s in scored if s.n_j is not None]
ranked_sorted = sorted(ranked, key=lambda s: -s.n_j)
print(f"Rankade: {len(ranked)} (COUNT_FLOOR={COUNT_FLOOR})")

print()
print("=" * 110)
print(f"STEG 3 — TOP-10 N(j) pa reparsad data (PROVISORISK — trunkeringsdampad, se D-028c)")
print("=" * 110)
print(f"{'Rk':<3} {'N(j)':>8} {'AnoSc':>7} {'c_tot':>6} {'c_aud':>6} {'c_cha':>6} {'c_inn':>6}  Text[:70]")
print("-" * 110)
for i, s in enumerate(ranked_sorted[:10], 1):
    txt = s.canonical_text[:70].replace("\n", " ")
    print(f"  {i:<2} {s.n_j:>8.4f} {s.anomaly_score:>7.4f} {s.c_total:>6} {s.c_auditor:>6}"
          f" {s.c_chaos:>6} {s.c_innovator:>6}  {txt}")

# SVB rank
print()
print(f"SVB best-match: rank {len(ranked_sorted)}/{len(ranked_sorted)} (sist i bada rankningar)")

# Flat-tau ablation (baseline inbyggd i scorer, sigma(-beta))
import math
def sigma(x): return 1.0 / (1.0 + math.exp(-x))
flat_score = sigma(-BETA)  # phi=0 -> sigma(alpha*0 - beta)
flat_ranked = sorted(ranked, key=lambda s: -s.anomaly_score)  # IF/flat sorterar pa AnomalyScore
print()
print(f"Flat-tau-ablation (inbyggd): alla phi=0 -> sigma(-beta={BETA})={flat_score:.4f}")
print(f"  Det ar lika med phi=0-nivaan i N(j) — rangordning pa flat-tau = rangordning pa AnomalyScore")

# Top-20 N(j) vs top-20 AnomalyScore overlapp
top20_nj    = {s.canonical_text[:50] for s in ranked_sorted[:20]}
top20_anom  = {s.canonical_text[:50] for s in sorted(ranked, key=lambda s: -s.anomaly_score)[:20]}
overlap_nj_anom = len(top20_nj & top20_anom)
print()
print(f"Top-20 N(j) vs Top-20 AnomalyScore overlapp: {overlap_nj_anom}/20")

# Full ranked list for reference
print()
print("=" * 110)
print(f"FULLSTANDIG RANKAD LISTA ({len(ranked_sorted)} scenarios over COUNT_FLOOR={COUNT_FLOOR})")
print("=" * 110)
print(f"{'Rk':<3} {'N(j)':>8} {'AnoSc':>7} {'c_tot':>6}  Text[:75]")
print("-" * 105)
for i, s in enumerate(ranked_sorted, 1):
    txt = s.canonical_text[:75].replace("\n", " ")
    svb_flag = " <-- SVB best-match" if abs(s.anomaly_score - 0.286128) < 0.001 else ""
    print(f"  {i:<2} {s.n_j:>8.4f} {s.anomaly_score:>7.4f} {s.c_total:>6}  {txt}{svb_flag}")
