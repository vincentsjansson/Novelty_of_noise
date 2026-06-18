# RESEARCH NOTE: UMAP-projektion av scenariernas embedding-rum. Visualiserar
# om temperaturkohorternas outputs faktiskt separerar semantiskt (W1-B-evidens).
# n_neighbors sätts adaptivt — minimum 2, aldrig > n_samples-1 (UMAP-krav).

import logging
from typing import Optional

import numpy as np
import plotly.graph_objects as go
from sklearn.metrics.pairwise import cosine_similarity
from umap import UMAP

from processing.deduplicator import DeduplicatedScenario
from processing.scorer import ScoredScenario

logger = logging.getLogger(__name__)

_COHORT_COLORS = {
    "auditors":    "#2196F3",    # blue
    "innovators":  "#4CAF50",    # green
    "chaos_pilots": "#F44336",   # red
    "mixed":       "#9E9E9E",    # grey
}
_CORPUS_COLOR = "#FF9800"        # orange — corpus documents


def build_umap_figure(
    deduped: list[DeduplicatedScenario],
    scored: list[ScoredScenario],
    corpus_embeddings: Optional[np.ndarray] = None,
    corpus_labels: Optional[list[str]] = None,
    title: str = "Scenario Embedding Space (UMAP)",
) -> go.Figure:
    """
    Project scenario embeddings to 2D via UMAP and return a Plotly figure.

    Two coloring modes are shown as separate traces:
    - Trace 1: scenarios coloured by dominant cohort (auditors / innovators / chaos_pilots)
    - Trace 2 (optional): corpus documents shown as X markers

    Hover text includes the canonical scenario text (80 chars), N(j), AnomalyScore,
    and cohort-count breakdown.

    Args:
        deduped: Scenario clusters with embeddings. Matched to scored by canonical_text.
        scored:  Scored scenarios (provides N(j) and AnomalyScore for hover/color).
        corpus_embeddings: Optional (n_corpus, dim) array of corpus doc embeddings.
        corpus_labels:     Optional list of corpus document labels (same length).
        title:             Figure title.

    Returns:
        Plotly Figure object. Call fig.write_html(path) or fig.show() to view.
    """
    if not deduped:
        logger.warning("umap_plot.build_umap_figure: empty deduped list")
        return go.Figure()

    # Build score lookup by canonical_text
    score_by_text: dict[str, ScoredScenario] = {s.canonical_text: s for s in scored}

    # Align deduped with scored — keep only scenarios that have a score
    aligned: list[tuple[DeduplicatedScenario, ScoredScenario | None]] = [
        (d, score_by_text.get(d.canonical_text)) for d in deduped
    ]

    raw_embs = np.stack([d.embedding for d, _ in aligned])
    norms = np.linalg.norm(raw_embs, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    embs_norm = raw_embs / norms

    # Optionally append corpus embeddings for joint UMAP
    if corpus_embeddings is not None and len(corpus_embeddings) > 0:
        corp_raw = corpus_embeddings.astype(np.float32)
        corp_norms = np.linalg.norm(corp_raw, axis=1, keepdims=True)
        corp_norms = np.where(corp_norms == 0, 1.0, corp_norms)
        corp_norm = corp_raw / corp_norms
        all_embs = np.vstack([embs_norm, corp_norm])
        n_scenarios = len(aligned)
    else:
        all_embs = embs_norm
        n_scenarios = len(aligned)
        corp_norm = None

    # UMAP: n_neighbors must be < n_samples
    n_samples = len(all_embs)
    n_neighbors = max(2, min(15, n_samples - 1))
    logger.info("UMAP: %d points, n_neighbors=%d", n_samples, n_neighbors)

    reducer = UMAP(
        n_components=2,
        n_neighbors=n_neighbors,
        min_dist=0.1,
        metric="cosine",
        random_state=42,
        verbose=False,
    )
    coords_2d = reducer.fit_transform(all_embs)

    scenario_coords = coords_2d[:n_scenarios]
    corpus_coords = coords_2d[n_scenarios:] if corp_norm is not None else None

    # --- Build scenario traces grouped by dominant cohort ---
    traces: list[go.Scatter] = []

    cohort_groups: dict[str, list[int]] = {}
    for i, (d, s) in enumerate(aligned):
        cohort = _dominant_cohort(d)
        cohort_groups.setdefault(cohort, []).append(i)

    for cohort_name, idxs in sorted(cohort_groups.items()):
        xs = scenario_coords[idxs, 0]
        ys = scenario_coords[idxs, 1]
        hover_texts = [_hover_text(aligned[i]) for i in idxs]
        marker_sizes = [_marker_size(aligned[i][1]) for i in idxs]

        traces.append(go.Scatter(
            x=xs, y=ys,
            mode="markers",
            name=cohort_name,
            marker=dict(
                size=marker_sizes,
                color=_COHORT_COLORS.get(cohort_name, "#9E9E9E"),
                opacity=0.8,
                line=dict(width=0.5, color="white"),
            ),
            text=hover_texts,
            hovertemplate="%{text}<extra></extra>",
        ))

    # --- Corpus trace (optional) ---
    if corpus_coords is not None:
        labels = corpus_labels or [f"corpus_{i}" for i in range(len(corpus_coords))]
        traces.append(go.Scatter(
            x=corpus_coords[:, 0],
            y=corpus_coords[:, 1],
            mode="markers",
            name="corpus",
            marker=dict(
                symbol="x",
                size=8,
                color=_CORPUS_COLOR,
                opacity=0.6,
            ),
            text=labels,
            hovertemplate="%{text}<extra></extra>",
        ))

    fig = go.Figure(data=traces)
    fig.update_layout(
        title=title,
        xaxis_title="UMAP-1",
        yaxis_title="UMAP-2",
        legend_title="Dominant cohort",
        hovermode="closest",
        template="plotly_white",
        width=900,
        height=650,
    )
    return fig


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _dominant_cohort(d: DeduplicatedScenario) -> str:
    """Return the cohort that contributed the most scenario instances to this cluster."""
    counts = {
        "auditors":    d.c_auditor,
        "innovators":  d.c_innovator,
        "chaos_pilots": d.c_chaos,
    }
    max_count = max(counts.values())
    if max_count == 0:
        return "mixed"
    dominant = [k for k, v in counts.items() if v == max_count]
    return dominant[0] if len(dominant) == 1 else "mixed"


def _hover_text(pair: tuple[DeduplicatedScenario, "ScoredScenario | None"]) -> str:
    d, s = pair
    text = d.canonical_text[:80].replace("&", "&amp;").replace("<", "&lt;")
    if text != d.canonical_text[:80]:
        text += "…"
    lines = [f"<b>{text}</b>"]
    if s is not None:
        n_str = f"{s.n_j:.3f}" if s.n_j is not None else "excl"
        lines.append(f"N(j)={n_str}  AnomalyScore={s.anomaly_score:.3f}")
    lines.append(f"c_aud={d.c_auditor}  c_inn={d.c_innovator}  c_cha={d.c_chaos}  total={d.c_total}")
    return "<br>".join(lines)


def _marker_size(s: "ScoredScenario | None") -> int:
    """Scale marker size by N(j): higher N → larger dot."""
    if s is None or s.n_j is None:
        return 6
    return max(6, min(18, int(6 + s.n_j * 14)))
