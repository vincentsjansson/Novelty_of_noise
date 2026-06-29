# D-036 Nivå 0: geometrisk gap-detektion på korpusens embeddings.
# Beräknar BÅDA gap-typerna för HELA C (inga urval i förväg):
#   - Lokalt gap:     NN-distans (1 - max_cosine till närmaste granne-chunk)
#   - Kant/outlier:   avstånd till korpusens centroid (1 - cosine(chunk, centroid))
# Percentiltröskel 90 (låst i D-036): chunks över tröskeln på ENDERA måttet
# utgör de regioner som går vidare till retrieval-styrning.
# Ingen API-kostnad.

from __future__ import annotations

import logging
import math
import sys
from dataclasses import dataclass, field

import numpy as np
from sklearn.cluster import AgglomerativeClustering
from sklearn.metrics.pairwise import cosine_similarity

from analysis.diversity import _l2_normalize
from processing.corpus_loader import CorpusLoader
from processing.embedder import Embedder

logger = logging.getLogger(__name__)

PERCENTILE_THRESHOLD = 90   # Låst i D-036
# Klustringsavstånd: cos-distans > 0.30 (= CosSim < 0.70) → skilda kluster.
# δ=0.70 är projektets befintliga dedup-tröskel (config.py DEDUP_THRESHOLD).
CLUSTER_COS_DIST_THRESHOLD = 0.30
# Stratifierat urval (låst i D-036-P1): 10 per gap-typ = 20 agenter totalt.
N_STRATIFIED_PER_TYPE = 10


@dataclass
class GapRegion:
    chunk_idx: int
    label: str
    text: str
    local_gap: float   # 1 - max_cosine till närmaste granne
    centroid_gap: float  # 1 - cosine(chunk, centroid)
    gap_type: str      # "local", "centroid", eller "both"


@dataclass
class GapCluster:
    cluster_id: int
    gap_types: list[str]      # gap_type för varje ingående region
    dominant_type: str        # "local", "centroid", "both", "mixed"
    representative_idx: int   # chunk_idx för den region närmast klustercentrum
    representative_label: str
    representative_text: str
    member_idxs: list[int]
    n_members: int


@dataclass
class SelectedRegion:
    gap_type: str          # "local" eller "centroid"
    bin_idx: int           # 0–9 (bin inom p90–max-intervallet, 0=lägst/närmast p90)
    percentile_pos: float  # faktisk percentil i hela fördelningen (0–100)
    gap_value: float       # det gap-mått som valde ut regionen
    chunk_idx: int
    label: str
    text: str
    neighbor_idxs: list[int]   # k=5 närmaste grannar (exkl. sig själv)
    neighbor_texts: list[str]


@dataclass
class GapDetectionResult:
    n_chunks: int
    local_gaps: np.ndarray
    centroid_gaps: np.ndarray
    local_threshold: float
    centroid_threshold: float
    regions: list[GapRegion]
    clusters: list[GapCluster]
    selected: list[SelectedRegion]
    chunk_texts: list[str]
    chunk_labels: list[str]


def compute_gaps(
    embs_norm: np.ndarray,
    chunk_texts: list[str],
    chunk_labels: list[str],
    percentile: int = PERCENTILE_THRESHOLD,
) -> GapDetectionResult:
    n = embs_norm.shape[0]
    logger.info("Beräknar gap-mått för %d chunks ...", n)

    # Lokalt gap: 1 - max cosine till närmaste ANNAN chunk
    # Cosine-matris N×N (float32 för minne)
    sim_matrix = cosine_similarity(embs_norm).astype(np.float32)
    np.fill_diagonal(sim_matrix, -1.0)  # exkludera self-similarity
    max_neighbor_sim = sim_matrix.max(axis=1)
    local_gaps = (1.0 - max_neighbor_sim).astype(float)

    # Kant/centroid-gap: 1 - cosine(chunk, centroid)
    centroid = embs_norm.mean(axis=0, keepdims=True)
    centroid = _l2_normalize(centroid)
    centroid_sims = cosine_similarity(embs_norm, centroid).flatten()
    centroid_gaps = (1.0 - centroid_sims).astype(float)

    # Percentiltrösklar (LÅST: 90:e percentilen)
    local_thr = float(np.percentile(local_gaps, percentile))
    centroid_thr = float(np.percentile(centroid_gaps, percentile))

    logger.info("Lokalt gap 90:e percentil: %.4f", local_thr)
    logger.info("Centroid-gap 90:e percentil: %.4f", centroid_thr)

    # Välj regioner: ENDERA måttet över sin tröskel
    regions: list[GapRegion] = []
    for i in range(n):
        lg = local_gaps[i]
        cg = centroid_gaps[i]
        above_local = lg >= local_thr
        above_centroid = cg >= centroid_thr
        if not (above_local or above_centroid):
            continue
        if above_local and above_centroid:
            gap_type = "both"
        elif above_local:
            gap_type = "local"
        else:
            gap_type = "centroid"
        regions.append(GapRegion(
            chunk_idx=i,
            label=chunk_labels[i],
            text=chunk_texts[i],
            local_gap=float(lg),
            centroid_gap=float(cg),
            gap_type=gap_type,
        ))

    logger.info("Regioner över 90:e percentil: %d (av %d chunks)", len(regions), n)

    # Klustra de utvalda chunksen → distinkta glesa zoner
    clusters = _cluster_regions(regions, embs_norm)
    logger.info("Distinkta kluster (zoner): %d", len(clusters))

    # Stratifierat urval: 10 per gap-typ, jämnt fördelade över p90–max
    selected = _stratified_select(
        regions, embs_norm, local_gaps, centroid_gaps, chunk_texts, chunk_labels
    )
    logger.info("Stratifierat urval: %d regioner (10 lokalt + 10 centroid)", len(selected))

    return GapDetectionResult(
        n_chunks=n,
        local_gaps=local_gaps,
        centroid_gaps=centroid_gaps,
        local_threshold=local_thr,
        centroid_threshold=centroid_thr,
        regions=regions,
        clusters=clusters,
        selected=selected,
        chunk_texts=chunk_texts,
        chunk_labels=chunk_labels,
    )


def _cluster_regions(
    regions: list[GapRegion],
    embs_norm: np.ndarray,
) -> list[GapCluster]:
    if len(regions) == 0:
        return []
    if len(regions) == 1:
        r = regions[0]
        return [GapCluster(
            cluster_id=0, gap_types=[r.gap_type], dominant_type=r.gap_type,
            representative_idx=r.chunk_idx, representative_label=r.label,
            representative_text=r.text, member_idxs=[r.chunk_idx], n_members=1,
        )]

    idxs = [r.chunk_idx for r in regions]
    sub_embs = embs_norm[idxs]

    # Agglomerativ klustring med cos-distans + average linkage
    clustering = AgglomerativeClustering(
        n_clusters=None,
        metric="cosine",
        linkage="average",
        distance_threshold=CLUSTER_COS_DIST_THRESHOLD,
    )
    labels = clustering.fit_predict(sub_embs)
    n_clusters = labels.max() + 1
    logger.info("Agglomerativ klustring: %d regioner → %d kluster (cos-dist thr=%.2f)",
                len(regions), n_clusters, CLUSTER_COS_DIST_THRESHOLD)

    clusters: list[GapCluster] = []
    for cid in range(n_clusters):
        member_mask = labels == cid
        member_positions = np.where(member_mask)[0]
        member_regions = [regions[p] for p in member_positions]
        member_idxs = [r.chunk_idx for r in member_regions]
        member_types = [r.gap_type for r in member_regions]

        # Dominant gap-typ
        type_counts = {t: member_types.count(t) for t in ("local", "centroid", "both")}
        if len(set(member_types)) == 1:
            dominant = member_types[0]
        elif type_counts["both"] >= max(type_counts["local"], type_counts["centroid"]):
            dominant = "both"
        elif type_counts["local"] > type_counts["centroid"]:
            dominant = "mixed-local"
        else:
            dominant = "mixed-centroid"

        # Representativ chunk: närmast klustercentrum
        cluster_embs = sub_embs[member_mask]
        centroid_c = cluster_embs.mean(axis=0, keepdims=True)
        centroid_c = _l2_normalize(centroid_c)
        sims_to_center = cosine_similarity(cluster_embs, centroid_c).flatten()
        rep_pos = member_positions[int(sims_to_center.argmax())]
        rep_region = regions[rep_pos]

        clusters.append(GapCluster(
            cluster_id=cid,
            gap_types=member_types,
            dominant_type=dominant,
            representative_idx=rep_region.chunk_idx,
            representative_label=rep_region.label,
            representative_text=rep_region.text,
            member_idxs=member_idxs,
            n_members=len(member_idxs),
        ))

    return sorted(clusters, key=lambda c: -c.n_members)


def _stratified_select(
    regions: list[GapRegion],
    embs_norm: np.ndarray,
    local_gaps: np.ndarray,
    centroid_gaps: np.ndarray,
    chunk_texts: list[str],
    chunk_labels: list[str],
    n_per_type: int = N_STRATIFIED_PER_TYPE,
    k_neighbors: int = 5,
) -> list[SelectedRegion]:
    full_n = embs_norm.shape[0]
    selected: list[SelectedRegion] = []

    for gap_type_key, gap_vals_full, region_attr in [
        ("local",    local_gaps,    "local_gap"),
        ("centroid", centroid_gaps, "centroid_gap"),
    ]:
        # Regioner av denna typ (inkl. "both")
        candidates = [r for r in regions if r.gap_type in (gap_type_key, "both")]
        if not candidates:
            continue

        # Sortera efter gap-värde stigande (lägst = närmast p90, högst = extremast)
        candidates.sort(key=lambda r: getattr(r, region_attr))
        n_c = len(candidates)

        # Dela i n_per_type lika stora bins, välj mittpunkten i varje bin
        bin_size = n_c / n_per_type
        chosen: list[GapRegion] = []
        for b in range(n_per_type):
            lo = int(b * bin_size)
            hi = int((b + 1) * bin_size)
            hi = min(hi, n_c)
            if lo >= hi:
                lo = max(0, hi - 1)
            mid = (lo + hi) // 2
            chosen.append(candidates[mid])

        # Beräkna percentilposition i hela fördelningen
        gap_arr_full = gap_vals_full  # shape (full_n,)
        sorted_full = np.sort(gap_arr_full)

        for b, r in enumerate(chosen):
            gval = getattr(r, region_attr)
            # Percentil: andel av hela fördelningen under detta värde
            pct = float(np.searchsorted(sorted_full, gval, side="right")) / full_n * 100

            # k=5 grannar i embeddingrum (exkl. sig själv)
            chunk_emb = embs_norm[r.chunk_idx : r.chunk_idx + 1]
            sims = cosine_similarity(chunk_emb, embs_norm).flatten()
            sims[r.chunk_idx] = -1.0  # exkludera sig själv
            top_k_idxs = np.argsort(sims)[-k_neighbors:][::-1].tolist()

            selected.append(SelectedRegion(
                gap_type=gap_type_key,
                bin_idx=b,
                percentile_pos=pct,
                gap_value=gval,
                chunk_idx=r.chunk_idx,
                label=r.label,
                text=r.text,
                neighbor_idxs=top_k_idxs,
                neighbor_texts=[chunk_texts[i] for i in top_k_idxs],
            ))

    return selected


def print_report(result: GapDetectionResult) -> None:
    n = result.n_chunks
    lg = result.local_gaps
    cg = result.centroid_gaps
    regs = result.regions

    print(f"\n{'='*60}")
    print(f"NIVÅ 0 — Geometrisk gap-detektion  (N={n} chunks)")
    print(f"{'='*60}")

    # Fördelningsstatistik
    for name, vals, thr in [
        ("Lokalt gap (NN-distans)", lg, result.local_threshold),
        ("Kant/centroid-gap", cg, result.centroid_threshold),
    ]:
        p10, p25, p50, p75, p90, p95 = [
            float(np.percentile(vals, p)) for p in (10, 25, 50, 75, 90, 95)
        ]
        print(f"\n  {name}")
        print(f"    min={vals.min():.4f}  p10={p10:.4f}  p25={p25:.4f}  p50={p50:.4f}")
        print(f"    p75={p75:.4f}  p90={p90:.4f}*  p95={p95:.4f}  max={vals.max():.4f}")
        print(f"    (* låst tröskel = {thr:.4f})")

    # Histogram (ASCII, 10 staplar)
    for name, vals in [("Lokalt gap", lg), ("Centroid-gap", cg)]:
        print(f"\n  Histogram {name}:")
        counts, edges = np.histogram(vals, bins=10)
        max_count = counts.max()
        bar_width = 30
        for i, c in enumerate(counts):
            bar = "#" * int(round(c / max_count * bar_width))
            print(f"    [{edges[i]:.3f}–{edges[i+1]:.3f}]  {bar:<{bar_width}}  {c}")

    # Överlapp mellan de två måtten
    local_set = {r.chunk_idx for r in regs if r.gap_type in ("local", "both")}
    centroid_set = {r.chunk_idx for r in regs if r.gap_type in ("centroid", "both")}
    both_set = {r.chunk_idx for r in regs if r.gap_type == "both"}

    print(f"\n  Regioner som klarar tröskeln (90:e percentilen, ENDERA mått):")
    print(f"    Totalt:          {len(regs)}")
    print(f"    Enbart lokalt:   {len(local_set - both_set)}")
    print(f"    Enbart centroid: {len(centroid_set - both_set)}")
    print(f"    Båda:            {len(both_set)}")
    if len(local_set) > 0 and len(centroid_set) > 0:
        jaccard = len(both_set) / len(local_set | centroid_set)
        print(f"    Jaccard-överlapp: {jaccard:.3f}  ({'hög överlapp' if jaccard > 0.5 else 'låg överlapp — måtten pekar på olika regioner'})")

    # Topp-10 extrema per mått (för inspektion)
    print(f"\n  Topp-10 extrema — Lokalt gap:")
    sorted_local = sorted(regs, key=lambda r: r.local_gap, reverse=True)[:10]
    for r in sorted_local:
        print(f"    [{r.chunk_idx:4d}] lg={r.local_gap:.4f}  cg={r.centroid_gap:.4f}  "
              f"typ={r.gap_type:8s}  {r.label}")

    print(f"\n  Topp-10 extrema — Centroid-gap:")
    sorted_centroid = sorted(regs, key=lambda r: r.centroid_gap, reverse=True)[:10]
    for r in sorted_centroid:
        print(f"    [{r.chunk_idx:4d}] lg={r.local_gap:.4f}  cg={r.centroid_gap:.4f}  "
              f"typ={r.gap_type:8s}  {r.label}")

    # Klusteranalys
    clusters = result.clusters
    print(f"\n{'='*60}")
    print(f"KLUSTRING — distinkta glesa zoner (CosSim-dist thr=0.30, δ=0.70)")
    print(f"{'='*60}")
    print(f"\n  1 255 percentil-utvalda chunks → {len(clusters)} distinkta zoner/regioner")

    # Fördelning på dominant typ
    type_counts = {}
    for c in clusters:
        type_counts[c.dominant_type] = type_counts.get(c.dominant_type, 0) + 1
    print(f"\n  Dominant typ per kluster:")
    for t, cnt in sorted(type_counts.items(), key=lambda x: -x[1]):
        print(f"    {t:20s}: {cnt}")

    # Storleksfördelning av kluster
    sizes = [c.n_members for c in clusters]
    size_arr = np.array(sizes)
    print(f"\n  Klusterstorlekar (chunks/kluster):")
    print(f"    min={size_arr.min()}  median={int(np.median(size_arr))}  "
          f"p90={int(np.percentile(size_arr, 90))}  max={size_arr.max()}")
    singleton = sum(1 for s in sizes if s == 1)
    print(f"    Singleton-kluster (1 chunk): {singleton} ({100*singleton//len(clusters)}%)")

    # Topp-15 kluster (störst)
    print(f"\n  Topp-15 kluster (efter storlek):")
    print(f"  {'ID':>4}  {'N':>4}  {'typ':20}  Representant")
    print("  " + "-" * 75)
    for c in clusters[:15]:
        label_short = c.representative_label[:45]
        print(f"  {c.cluster_id:>4}  {c.n_members:>4}  {c.dominant_type:20}  {label_short}")

    # Lokal- vs centroid-breakdown bland kluster
    local_dominant = sum(1 for c in clusters if "local" in c.dominant_type and "centroid" not in c.dominant_type)
    centroid_dominant = sum(1 for c in clusters if "centroid" in c.dominant_type and "local" not in c.dominant_type)
    both_dominant = sum(1 for c in clusters if c.dominant_type == "both")
    mixed = sum(1 for c in clusters if "mixed" in c.dominant_type)
    print(f"\n  Kluster per gap-karaktär:")
    print(f"    Enbart lokalt gap:     {local_dominant}")
    print(f"    Enbart centroid-gap:   {centroid_dominant}")
    print(f"    Båda (both):           {both_dominant}")
    print(f"    Blandat (mixed):       {mixed}")

    print(f"\n{'='*60}")
    print(f"STOPPA — {len(clusters)} distinkta zoner efter klustring.")
    print(f"{'='*60}")

    # Stratifierat urval
    sel = result.selected
    print(f"\n{'='*60}")
    print(f"STRATIFIERAT URVAL — 20 regioner (10 lokalt + 10 centroid)")
    print(f"Jämnt fördelade over p90–max per gap-typ, bin 0=narmast p90, bin 9=extremast")
    print(f"{'='*60}")

    for gap_type in ("local", "centroid"):
        subset = [s for s in sel if s.gap_type == gap_type]
        print(f"\n  Gap-typ: {gap_type.upper()}")
        print(f"  {'Bin':>3}  {'Pct':>6}  {'Gap-val':>8}  Dokument / chunk")
        print("  " + "-" * 72)
        for s in sorted(subset, key=lambda x: x.bin_idx):
            label_short = s.label[:52]
            print(f"  {s.bin_idx:>3}  {s.percentile_pos:>6.1f}  {s.gap_value:>8.4f}  {label_short}")

    print(f"\n{'='*60}")
    print(f"STOPPA — visa 20 valda regioner. Godkann urval innan retrieval/generering.")
    print(f"{'='*60}")


def run() -> GapDetectionResult:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    embedder = Embedder()
    loader = CorpusLoader()
    docs = loader.load()
    embs_raw, labels = loader.get_embeddings(docs, embedder)
    texts = [chunk for doc in docs for chunk in doc.chunks]

    embs_norm = _l2_normalize(embs_raw)
    result = compute_gaps(embs_norm, texts, labels)
    print_report(result)
    return result


if __name__ == "__main__":
    run()
