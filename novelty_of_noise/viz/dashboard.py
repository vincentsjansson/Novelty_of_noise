# RESEARCH NOTE: Genererar en self-contained HTML-rapport med fyra paneler.
# Ingen FastAPI-server för PoC — statisk export via Plotly.
# Paneler: (1) top-N scenariotabell, (2) N(j) vs AnomalyScore-scatter (D-010),
# (3) W1-B diversitetsmått, (4) UMAP-karta.

import logging
from pathlib import Path
from typing import Optional

import plotly.graph_objects as go
import plotly.io as pio
from plotly.subplots import make_subplots

from analysis.diversity import DiversityReport
from processing.scorer import ScoredScenario
from validation.proxy_bundle import ProxyBundle

logger = logging.getLogger(__name__)

# How many scenarios to show in the table panel
_TABLE_TOP_N = 20


def generate_html_report(
    scored: list[ScoredScenario],
    diversity_report: DiversityReport,
    umap_fig: Optional[go.Figure],
    proxy_bundle: Optional[ProxyBundle],
    output_path: str,
) -> None:
    """
    Write a self-contained multi-panel HTML report to output_path.

    Panels:
      1. Top-N scenarios — N(j) ranked table with AnomalyScore column
      2. N(j) vs AnomalyScore — scatter that visualises the D-010 hypothesis
      3. W1-B diversity — horizontal bar chart per (cohort × model) group
      4. UMAP embedding map (if umap_fig is provided, else placeholder)
      5. Proxy metrics summary (if proxy_bundle is provided, else omitted)

    Args:
        scored:           Scorer output, sorted by n_j descending.
        diversity_report: DiversityAnalyzer output.
        umap_fig:         Figure from umap_plot.build_umap_figure(), or None.
        proxy_bundle:     ProxyBundle evaluation result, or None.
        output_path:      Path for the .html output file.
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    panel_htmls = [
        _panel_scenario_table(scored),
        _panel_n_vs_anom_scatter(scored),
        _panel_diversity(diversity_report),
    ]

    if umap_fig is not None:
        panel_htmls.append(
            pio.to_html(umap_fig, full_html=False, include_plotlyjs=False)
        )
    else:
        panel_htmls.append("<p><em>UMAP: ingen data (kör med corpus-embeddings)</em></p>")

    proxy_section = _proxy_summary_html(proxy_bundle) if proxy_bundle else ""

    html = _build_html(panel_htmls, proxy_section)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    logger.info("Dashboard written → %s", output_path)


# ---------------------------------------------------------------------------
# Panel builders
# ---------------------------------------------------------------------------

def _panel_scenario_table(scored: list[ScoredScenario]) -> str:
    ranked = [s for s in scored if s.n_j is not None][:_TABLE_TOP_N]
    if not ranked:
        return "<p><em>Inga rankade scenarier.</em></p>"

    fig = go.Figure(data=[go.Table(
        header=dict(
            values=["Rank", "Scenario (80 chars)", "N(j)", "AnomalyScore",
                    "c_total", "c_aud", "c_inn", "c_cha", "P(j)", "φ(j)"],
            fill_color="#1565C0",
            font=dict(color="white", size=12),
            align="left",
        ),
        cells=dict(
            values=[
                list(range(1, len(ranked) + 1)),
                [s.canonical_text[:80] for s in ranked],
                [f"{s.n_j:.4f}" for s in ranked],
                [f"{s.anomaly_score:.4f}" for s in ranked],
                [s.c_total for s in ranked],
                [s.c_auditor for s in ranked],
                [s.c_innovator for s in ranked],
                [s.c_chaos for s in ranked],
                [f"{s.p_j:.4f}" for s in ranked],
                [f"{s.phi_j:.4f}" for s in ranked],
            ],
            fill_color=[
                ["#E3F2FD" if i % 2 == 0 else "white" for i in range(len(ranked))]
            ] * 10,
            align="left",
            font=dict(size=11),
        ),
    )])
    fig.update_layout(
        title=f"Top-{len(ranked)} Scenarier rankade efter N(j)",
        margin=dict(l=0, r=0, t=40, b=0),
        height=max(300, 30 * len(ranked) + 80),
    )
    return pio.to_html(fig, full_html=False, include_plotlyjs=False)


def _panel_n_vs_anom_scatter(scored: list[ScoredScenario]) -> str:
    """
    Scatter: X = AnomalyScore (corpus-distance), Y = N(j) (ensemble-internal).

    Visualises the D-010 hypothesis: do the two signals agree on what is novel?
    Quadrants:
      top-right   → high N(j) + high AnomalyScore: ideal corpus-novel candidate
      top-left    → high N(j) + low AnomalyScore: ensemble-novel but in corpus
      bottom-right → low N(j) + high AnomalyScore: corpus-novel but ensemble missed it
      bottom-left  → low N(j) + low AnomalyScore: consensus, in-corpus scenario
    """
    ranked = [s for s in scored if s.n_j is not None]
    if not ranked:
        return "<p><em>Ingen scatter-data.</em></p>"

    texts = [s.canonical_text[:60] + "…" if len(s.canonical_text) > 60
             else s.canonical_text for s in ranked]
    hover = [
        f"<b>{t}</b><br>N(j)={s.n_j:.4f}<br>AnomalyScore={s.anomaly_score:.4f}"
        f"<br>c_total={s.c_total}"
        for t, s in zip(texts, ranked)
    ]

    fig = go.Figure(go.Scatter(
        x=[s.anomaly_score for s in ranked],
        y=[s.n_j for s in ranked],
        mode="markers+text",
        text=[str(i + 1) for i in range(len(ranked))],
        textposition="top center",
        textfont=dict(size=9),
        marker=dict(
            size=10,
            color=[s.n_j for s in ranked],
            colorscale="Viridis",
            showscale=True,
            colorbar=dict(title="N(j)"),
            opacity=0.8,
        ),
        hovertext=hover,
        hovertemplate="%{hovertext}<extra></extra>",
    ))

    # Threshold lines
    from config import THETA_ABSENS, THETA_MATCH
    fig.add_vline(
        x=1 - THETA_ABSENS,  # D-040: CosSim threshold on the AnomalyScore axis
        line_dash="dash", line_color="orange",
        annotation_text=f"θ_absens={THETA_ABSENS} (max CosSim)", annotation_position="top right",
    )

    fig.update_layout(
        title="N(j) vs AnomalyScore — D-010 empirisk hypotes",
        xaxis_title="AnomalyScore (1 − max CosSim vs corpus)",
        yaxis_title="N(j) (ensemble-intern rankningssignal)",
        template="plotly_white",
        height=500,
    )
    return pio.to_html(fig, full_html=False, include_plotlyjs=False)


def _panel_diversity(report: DiversityReport) -> str:
    if not report.groups:
        return f"<p><em>Diversitet: overall D={report.overall_mean_distance:.3f} " \
               f"(n={report.overall_n_scenarios}, ingen grupp-data)</em></p>"

    group_keys = [g.group_key for g in report.groups]
    means = [g.mean_distance for g in report.groups]
    stds = [g.std_distance for g in report.groups]
    ns = [g.n_scenarios for g in report.groups]

    colors = []
    for g in report.groups:
        if "auditors" in g.group_key:
            colors.append("#2196F3")
        elif "chaos" in g.group_key:
            colors.append("#F44336")
        else:
            colors.append("#4CAF50")

    hover = [
        f"{g.group_key}<br>D={g.mean_distance:.4f} ± {g.std_distance:.4f}<br>n={g.n_scenarios}"
        for g in report.groups
    ]

    fig = go.Figure(go.Bar(
        x=means,
        y=group_keys,
        orientation="h",
        error_x=dict(type="data", array=stds, visible=True),
        marker_color=colors,
        hovertext=hover,
        hovertemplate="%{hovertext}<extra></extra>",
    ))

    # Overall and inter-model reference lines
    fig.add_vline(
        x=report.overall_mean_distance,
        line_dash="solid", line_color="black",
        annotation_text=f"overall={report.overall_mean_distance:.3f}",
        annotation_position="top right",
    )
    if not _is_nan(report.inter_model_mean_distance):
        fig.add_vline(
            x=report.inter_model_mean_distance,
            line_dash="dot", line_color="purple",
            annotation_text=f"inter-model={report.inter_model_mean_distance:.3f}",
            annotation_position="bottom right",
        )

    inter_cohort_text = "  |  ".join(
        f"{k}={v:.3f}" for k, v in report.inter_cohort_centroid_distances.items()
    )
    fig.update_layout(
        title=f"W1-B Diversitet per grupp (intra-kohort × modell)<br>"
              f"<sup>Inter-cohort centroid distances: {inter_cohort_text}</sup>",
        xaxis_title="Mean pairwise cosine distance",
        template="plotly_white",
        height=max(300, 60 * len(report.groups) + 120),
    )
    return pio.to_html(fig, full_html=False, include_plotlyjs=False)


# ---------------------------------------------------------------------------
# Proxy bundle summary (plain HTML, no Plotly needed)
# ---------------------------------------------------------------------------

def _proxy_summary_html(pb: ProxyBundle) -> str:
    match_color = "#2E7D32" if pb.match_found else "#C62828"
    match_label = "JA" if pb.match_found else "NEJ"

    rows = [
        ("Target-text (80 chars)", pb.target_text[:80]),
        ("Top-K utvärderat", str(pb.k_evaluated)),
        ("", ""),
        ("Discovery: CosSim(target, best_match)", f"{pb.best_match_sim:.4f}"),
        (f"Match hittad (θ_match={pb.theta_match_used})?",
         f'<span style="color:{match_color};font-weight:bold">{match_label}</span>'),
        ("Best-matching scenario (60 chars)", pb.best_match_text[:60]),
        ("Rank i N(j)-listan", str(pb.best_match_rank_n)),
        ("Rank i AnomalyScore-listan", str(pb.best_match_rank_anom)),
        ("N(j) för best-match", f"{pb.best_match_n_score:.4f}" if pb.best_match_n_score is not None else "excl"),
        ("AnomalyScore för best-match", f"{pb.best_match_anom_score:.4f}"),
        ("", ""),
        (f"Corpus-novela i top-{pb.k_evaluated} (θ_absens={pb.theta_absens_used})",
         f"{pb.novel_count_at_k} / {pb.k_evaluated} ({pb.novel_fraction_at_k*100:.0f}%)"),
        ("Spearman ρ: N(j) vs AnomalyScore",
         f"{pb.n_vs_anom_spearman_rho:.4f}  (p={pb.n_vs_anom_spearman_p:.3f})"),
    ]

    tr_rows = "".join(
        f'<tr><td style="padding:4px 12px;color:#555">{k}</td>'
        f'<td style="padding:4px 12px;font-weight:bold">{v}</td></tr>'
        for k, v in rows
    )
    return f"""
<div style="margin:24px 0;padding:16px;border:1px solid #ddd;border-radius:6px">
  <h3 style="margin-top:0">Proxy-utvärdering (experiment_protokoll, D-006)</h3>
  <table style="border-collapse:collapse;font-size:13px">{tr_rows}</table>
</div>"""


# ---------------------------------------------------------------------------
# HTML assembler
# ---------------------------------------------------------------------------

def _build_html(panel_htmls: list[str], proxy_section: str) -> str:
    plotlyjs = pio.to_html(go.Figure(), full_html=True, include_plotlyjs="cdn")
    plotlyjs_tag = '<script src="https://cdn.plot.ly/plotly-latest.min.js"></script>'

    panels_html = "\n".join(
        f'<div style="margin-bottom:40px">{p}</div>' for p in panel_htmls
    )

    return f"""<!DOCTYPE html>
<html lang="sv">
<head>
  <meta charset="utf-8">
  <title>Embracing the Novelty of Noise — PoC Dashboard</title>
  {plotlyjs_tag}
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
            max-width: 1100px; margin: 0 auto; padding: 24px; color: #222; }}
    h1 {{ border-bottom: 2px solid #1565C0; padding-bottom: 8px; }}
    h2 {{ color: #1565C0; margin-top: 40px; }}
  </style>
</head>
<body>
  <h1>Embracing the Novelty of Noise — PoC Dashboard</h1>
  <p style="color:#666;font-size:13px">
    N(j) = ensemble-intern rankningssignal (D-010) &nbsp;|&nbsp;
    AnomalyScore = 1 − max CosSim(scenario, corpus) &nbsp;|&nbsp;
    Hyperparametrar låsta: α=5.0, β=0.5, ε=0.05, k=3 (D-021)
  </p>

  {proxy_section}

  <h2>Scenarier</h2>
  {panels_html}
</body>
</html>"""


def _is_nan(x: float) -> bool:
    try:
        import math
        return math.isnan(x)
    except (TypeError, ValueError):
        return True
