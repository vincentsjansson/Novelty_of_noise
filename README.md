# Embracing the Novelty of Noise

Proof-of-concept for corpus-novel scenario discovery using multi-agent LLM ensembles.

**Author:** Vincent Jansson · Lund University  
**Status:** PoC complete — see `novelty_of_noise/beslutslogg.md` for full decision log (D-001–D-040) and [`Embracing_the_Novelty_of_Noise_PoC_Report.md`](Embracing_the_Novelty_of_Noise_PoC_Report.md) for the report

---

## What this does

The system generates business continuity and enterprise risk management (BCM/ERM) scenarios using a temperature-diverse agent ensemble (GPT-4o + Claude), then identifies which generated scenarios are *relatively novel* with respect to a curated BCM document corpus — i.e., scenarios that describe risk mechanisms the corpus does not substantively cover.

Three novelty definitions were explored:

1. **AnomalyScore** — `1 − max CosSim(scenario_embedding, corpus)` — the primary signal
2. **H-I (resample instability)** — cross-draw embedding variance across repeated generations at different temperatures — a weak but replicated corpus-free signal, established for τ ≥ 0.5 (D-033–D-035)
3. **Coverage gap / RAG cohort** — corpus-reading agents identify what the corpus never addresses (D-036–D-037)

---

## Corpus

10 BCM/ERM documents, 7 069 chunks (chunk\_size=400, overlap=50).  
Embedding model: `all-MiniLM-L6-v2` (384-dim, L2-normalised).

| Source | Chunks |
|---|---|
| WEF Global Risks Report 2020/2021/2022 (3 documents) | 2 466 |
| OECD Business and Finance Outlook 2021 | 1 557 |
| NIST SP 800-34r1 (Contingency Planning) | 1 113 |
| NIST SP 800-30r1 (Risk Assessment) | 906 |
| COSO ERM Framework ⚠️ | 469 |
| Sendai Framework for DRR | 337 |
| Allianz Risk Barometer 2022 | 188 |
| ISO 31000:2018 ⚠️ | 33 |
| **Total** | **7 069** |

⚠️ = provisional file (official full text never obtained). Declared limitation — see D-038.  
ISO 22301 (scanned PDF, no extractable text) and Aon GRMS 2021 (OCR artefacts) are excluded.

---

## Repository structure

```
novelty_of_noise/
  agents/
    runner.py               # Async agent orchestration, retry, semaphore
  processing/
    corpus_loader.py        # PDF loading, chunking, embedding cache
    embedder.py             # all-MiniLM-L6-v2 wrapper
    deduplicator.py         # Cosine-similarity deduplication (δ=0.70)
    scorer.py               # AnomalyScore computation
  analysis/
    gap_detection.py        # Nivå 0: geometric gap detection (local + centroid)
    rag_runner.py           # Nivå 0→2: RAG cohort generation
    gap_verification.py     # Nivå 1 (corpus search) + Nivå 2 (triviality judge)
    gap_length_diagnosis.py # Format-confounder diagnostic (D-036-P3)
    instability_tool.py     # H-I resample instability (D-030)
    diversity.py            # Pairwise distance, UMAP, L2-normalise
    hi_robustness_analysis.py # H-I robustness across τ-points (D-034/D-035)
    h7_surface_stats.py     # H7 surface-text confounder check (D-039)
    absens_verification.py  # SVB backtesting
    ...                     # Verification scripts (D-026–D-031 revision trail)
  validation/
    proxy_bundle.py         # Spearman ρ + 95% CI
  viz/
    dashboard.py            # Plotly dashboard
  beslutslogg.md            # Decision log D-001–D-040 (authoritative)
  KONCEPT.md                # Concept pitch (Swedish)
  corpus_manifest_D018.md   # Corpus inventory and CosSim values
  novelty_concepts_v4.md    # Mathematical framework reference
  glossar_v5.md             # Terminology (authoritative)
  research_open_problems_v1_4.md
  critical_resolutions_W1_W4_v1_4.md
  rag_kohort_preregistrering.md
  config.py                 # Locked hyperparameters (α, β, ε, k, τ-values)
  main.py
```

---

## Key results

| Finding | Result |
|---|---|
| Corpus absence of top-10 scenarios | Not shown — 0/10 below the calibrated absence threshold (max CosSim < 0.30), 3/10 below the coverage threshold (< 0.55). Corrects the earlier 9/10 figure (D-040) |
| N(j) as ranking signal | Retired — ρ(N(j), AnomalyScore) ≈ 0.18, three independent measurements (D-031/D-032) |
| H-I (resample instability) | Modest positive signal: pooled ρ = +0.260, 95% CI [+0.190, +0.328], N=700 (D-035). Increases with τ and is significant for τ ≥ 0.5; borderline at τ = 0.2 (CI touches zero). GPT-4o only |
| H7 (surface-text confounder for H-I) | Partly addressed — word count, word length, sentence count and rare words all have \|ρ\| < 0.15 against both measures (D-039). Formally still open |
| H-S (perplexity) | Inconclusive — instrument cannot distinguish novel from coherent nonsense (D-033) |
| RAG cohort, share of gaps rejected | 90% (18/20 classified as already covered) by a cosine threshold (D-037). Not a measured rate of false gaps: the follow-up project found that this kind of measure cannot separate covered from new topics (report, Section 3.5) |
| Surviving coverage gaps | 2/20 pass Nivå 0+1+2 automatic screening; not human-verified (Nivå 3 not run) |

---

## Setup

```bash
cd novelty_of_noise         # the project folder inside the repo
python -m venv venv
venv\Scripts\activate       # Windows
pip install -r requirements.txt
```

Requires `.env` with `OPENAI_API_KEY` (and optionally `ANTHROPIC_API_KEY`).  
API keys are never hardcoded — loaded via `python-dotenv`.

---

## Decision log

All methodological decisions are pre-registered in `novelty_of_noise/beslutslogg.md` before implementation. No retroactive changes after results are seen. Locked hyperparameters (D-021): α=5.0, β=0.5, ε=0.05, k=3, COUNT\_FLOOR=2.
