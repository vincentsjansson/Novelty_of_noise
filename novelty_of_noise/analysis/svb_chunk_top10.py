# Engångsskript — D-026 Uppgift 2: chunk-nivå CosSim(SVB_target, corpus C).
# Rapporterar top-N närmaste corpus-chunks med text, källa och CosSim.
# Corpus-embeddings kommer från on-disk-cache (inga nya API-anrop).
# Inga korpusbyggfiler ändras.

import sys
import numpy as np
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).parent.parent))

from processing.corpus_loader import CorpusLoader
from processing.embedder import Embedder
from sklearn.metrics.pairwise import cosine_similarity

SVB_TARGET = (
    "Bank run caused by interest rate risk and duration mismatch in a financial "
    "institution's bond portfolio. Rising interest rates erode the mark-to-market "
    "value of long-duration government securities held as liquidity reserves. "
    "Concentrated depositor base initiates coordinated withdrawal, forcing asset "
    "liquidation at realized losses. Rapid deposit flight amplified by social "
    "media leads to institutional insolvency and regulatory takeover."
)

TOP_N = 15


def main():
    embedder = Embedder()
    loader = CorpusLoader()
    docs = loader.load()

    target_emb = embedder.embed([SVB_TARGET])
    target_norm = target_emb / max(np.linalg.norm(target_emb), 1e-12)
    target_norm = target_norm.reshape(1, -1)

    records = []
    for doc in docs:
        if not doc.chunks:
            continue
        chunk_embs = embedder.embed(doc.chunks)
        norms = np.linalg.norm(chunk_embs, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        chunk_embs_norm = chunk_embs / norms
        sims = cosine_similarity(target_norm, chunk_embs_norm)[0]
        for i, (chunk, sim) in enumerate(zip(doc.chunks, sims)):
            records.append({
                "cosim": float(sim),
                "source": doc.display_name,
                "tier": doc.tier,
                "chunk_idx": i,
                "text": chunk,
            })

    records.sort(key=lambda r: -r["cosim"])
    top = records[:TOP_N]

    print()
    print("=" * 90)
    print(f"  TOP-{TOP_N} CORPUS-CHUNKS — CosSim(SVB_target, chunk)")
    print(f"  theta_absens = 0.30")
    print("=" * 90)
    for rank, r in enumerate(top, 1):
        above = "ABOVE theta" if r["cosim"] >= 0.30 else "below theta"
        snippet = r["text"].replace("\n", " ").strip()[:160]
        print(f"\n  Rank {rank:>2} | CosSim={r['cosim']:.4f} [{above}]")
        print(f"         Källa: {r['source']} (Tier {r['tier']}), chunk #{r['chunk_idx']}")
        print(f"         Text:  {snippet}...")
    print()
    print("=" * 90)

    # Count above theta
    n_above = sum(1 for r in records if r["cosim"] >= 0.30)
    n_total = len(records)
    print(f"\n  Chunks >= theta_absens(0.30): {n_above}/{n_total} "
          f"({100*n_above/n_total:.1f}%)")

    # Per-document max (cross-check against absens_verification)
    from collections import defaultdict
    doc_max: dict[str, float] = defaultdict(float)
    for r in records:
        doc_max[r["source"]] = max(doc_max[r["source"]], r["cosim"])
    print("\n  Max CosSim per dokument (cross-check):")
    for src, mx in sorted(doc_max.items(), key=lambda x: -x[1]):
        flag = " <-- >= theta" if mx >= 0.30 else ""
        print(f"    {mx:.4f}  {src}{flag}")
    print()


if __name__ == "__main__":
    main()
