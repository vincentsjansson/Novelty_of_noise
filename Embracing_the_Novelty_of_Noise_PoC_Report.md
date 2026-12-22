# Embracing the Novelty of Noise

## Measuring Corpus-Novelty in LLM-Ensemble Risk Scenario Generation

### A Proof-of-Concept Report

**Vincent Jansson** · 2026

## Abstract

Business continuity management (BCM) and enterprise risk management (ERM) frameworks face a structural limitation: they tend to systematically reproduce the scenario vocabulary already present in an organisation's risk documentation. When a genuinely atypical risk mechanism materialises — as it did with Silicon Valley Bank's collapse in March 2023, driven by duration mismatch and a social-media-amplified bank run — it may be absent not because practitioners lacked information, but because it lay outside the scenario space the organisation habitually explored.

This proof-of-concept (PoC) study investigates whether a temperature-stratified ensemble of 58 large language model (LLM) agents (29 Claude Sonnet, 29 GPT-4o) can expand that scenario space with corpus-novel outputs, and whether novelty can be measured in a principled, falsifiable way. The central organising principle is that novelty is not an intrinsic property of a scenario but is always relative to a reference. The study tests three distinct reference points: (1) the ensemble's own internal consensus, operationalised as an ensemble-internal ranking signal N(j); (2) a single model's training distribution, operationalised as resample instability H-I and perplexity H-S; and (3) what the baseline corpus never covers, operationalised through a retrieval-augmented gap-detection cohort.

Of four pre-registered hypothesis tests, three returned negative or inconclusive results. N(j), the ensemble-internal frequency-and-skewness signal, showed a consistently weak and declining correlation with the corpus-distance metric AnomalyScore across three independent measurements (ρ = 0.286 → 0.228 → 0.181 as artefacts were progressively removed), and was retired as a ranking mechanism. Resample instability (H-I) showed a robust, monotone, statistically significant association with AnomalyScore (pooled ρ = +0.260 [+0.190, +0.328], N = 700), though an unresolved geometric confounder means this cannot yet be claimed as proof of semantic novelty. The perplexity instrument (H-S) proved inconclusive because it could not distinguish genuinely novel scenarios from grammatically coherent nonsense. In the RAG gap-detection cohort, automated screening rejected 90 % of the generated gaps: 18 of 20 agents, given only their local corpus region, identified gaps classified as already covered elsewhere in the corpus they could not see. That classification rests on a similarity threshold whose validity was later questioned (Section 3.5).

The study's validated contributions are two: the ensemble generates a diverse scenario field (D ≈ 0.63–0.72, in the upper region of the empirically calibrated D(τ) range), and AnomalyScore functions as a reproducible, corpus-relative distance metric. Corpus absence was not demonstrated: none of the 10 top-ranked scenarios in the clean run met the calibrated absence threshold (max CosSim < 0.30), and 3 of 10 fell below the coverage threshold (max CosSim < 0.55). What the system demonstrably does is generate diverse scenarios, not predict crises. The negative and inconclusive findings are themselves substantive methodological results, obtained under a pre-registered, artefact-aware experimental design.

## Preface

This report documents an independent proof-of-concept study conducted by the author in June 2026. It is published as part of the project repository.

All experimental decisions were logged chronologically in a decision log (D-001 through D-040), up to D-039 before results were interpreted. No hypothesis-relevant parameter was tuned in response to observed outcomes; the two corrections made in the RAG pipeline (a misapplied threshold direction and a length–format confound) were applied before interpretation, with both the pre- and post-correction results reported (D-036-P2, D-036-P3). A further scale error was corrected after interpretation, in December 2026 (D-040).

## 1. Introduction

### 1.1 Background

Enterprise risk management and business continuity management frameworks provide organisations with structured approaches to identifying, assessing, and preparing for adverse events. Canonical frameworks such as ISO 31000:2018 (International Organization for Standardization, 2018), COSO ERM (Committee of Sponsoring Organizations of the Treadway Commission, 2017), and NIST SP 800-30r1 (National Institute of Standards and Technology, 2012) define risk as the effect of uncertainty on objectives and prescribe systematic processes for scenario identification, assessment, and treatment.

A persistent structural limitation of these frameworks is that they are retrospective in orientation. The scenario vocabulary that populates an organisation's risk register tends to reflect the risks that practitioners have previously encountered, read about in industry reports, or encountered in regulatory guidance. This is not a failure of process; it is an epistemological constraint. As Taleb (2007) observed, practitioners are systematically better at documenting and preparing for the risks they already know than at anticipating the mechanisms they have never articulated.

The collapse of Silicon Valley Bank (SVB) in March 2023 illustrates this constraint concretely. The bank's primary risk mechanism — duration mismatch in a bond portfolio held as liquidity reserves, in a rising-rate environment, with a concentrated depositor base amplified by social-media-driven withdrawal behaviour — was not unknown to financial risk theory. Duration risk, liquidity risk, and depositor concentration each appear in regulatory and practitioner literature. What appears to have been absent, or underweighted, was the specific combination of these elements at the velocity and scale that actually unfolded (Board of Governors of the Federal Reserve System, 2023). SVB's failure was, in Taleb's terms, not an unknown unknown for risk theory in general, but functionally an unknown unknown for that institution's operational scenario space — a risk present in the data environment but absent from the organisation's articulated scenario field.

This study investigates whether a temperature-stratified ensemble of large language model agents can systematically expand the boundaries of an organisation's scenario space by generating outputs that are corpus-novel — semantically distant from the organisation's existing risk documentation — and whether such novelty can be measured in a principled, reproducible, and falsifiable way.

### 1.2 Purpose and Research Questions

The organising principle of this study is that novelty is not an intrinsic property of a scenario. It is always relative to a specified reference. The same scenario may be entirely familiar when measured against one body of knowledge and genuinely novel when measured against another. This relativity is not a weakness of the concept; it is a necessary precision. Any claim that a system "discovers novel scenarios" is meaningful only when the reference corpus, the novelty metric, and the measurement procedure are made explicit and held constant.

Three distinct reference points are examined in this study:

1.  **The ensemble's own internal consensus.** If a scenario is rarely generated across the ensemble and tends to appear only at high sampling temperatures, does that ensemble-internal signal predict that the scenario is also distant from the baseline corpus?

2.  **A single model's training distribution.** If a scenario is rarely reproduced when the same prompt is run repeatedly (high resample instability) or if a reference language model assigns it high perplexity, does that predict corpus distance?

3.  **What the corpus explicitly does not cover.** Can an ensemble guided toward geometrically sparse regions of the corpus's embedding space formulate coverage gaps that survive automated verification?

The research questions are accordingly:

- **RQ1:** Does ensemble-internal frequency and temperature skewness (N(j)) correlate with corpus-distance-based novelty (AnomalyScore)?
- **RQ2:** Does resample instability (H-I) correlate with corpus-distance-based novelty (AnomalyScore)?
- **RQ3:** Can a perplexity-based instrument (H-S) distinguish corpus-novel scenarios from hallucinated or mundane ones?
- **RQ4:** Can a retrieval-augmented gap-detection cohort identify coverage gaps in a baseline corpus that survive automated silencing?

### 1.3 Scope

This is a proof-of-concept study. It demonstrates a methodology on a single backtest event (SVB, March 2023) using a generic enterprise BCM corpus. No predictive claims are made: the study does not assert that the ensemble could have predicted SVB's collapse, only that such a mechanism, or mechanisms semantically proximate to it, can be generated by the ensemble and measured for corpus distance. The corpus is generic rather than institution-specific; results may differ substantially on institution-tailored corpora. Cross-model replication beyond the two tested models (Claude Sonnet and GPT-4o) has not been performed.

### 1.4 Report Structure

Section 2 describes the theoretical background, system architecture, corpus construction, metric definitions, pre-registration procedure, and backtest design. Section 3 reports all measured outcomes without interpretation. Section 4 interprets those outcomes, discusses threats to validity, and proposes directions for future work. References and appendices follow.

## 2. Method

### 2.1 Theoretical Background

**Novelty search and quality-diversity.** The idea of using novelty — distance from what has been seen before — as a search objective was formalised by Lehman and Stanley (2011), who showed that abandoning traditional performance objectives in favour of maximising behavioural novelty can outperform objective-directed search on tasks with deceptive fitness landscapes. Their core insight is directly applicable here: a scenario search constrained to optimise for plausibility and relevance tends to converge on the same well-trodden risk scenarios. Rewarding distance from the existing corpus may access qualitatively different territory.

**Bisociation.** Koestler (1964) described creative insight as the collision of two habitually incompatible matrices of thought — bisociation. High-temperature LLM sampling can be understood as a computational analogue: relaxed token probabilities increase the likelihood of combinations that would be suppressed at lower temperatures, potentially producing cross-domain connections that a conventionally prompted model would not reach. This study does not claim to implement bisociation, but uses the concept to motivate why temperature diversity might contribute to corpus-novel output.

**Known and unknown unknowns.** Taleb's (2007) taxonomy of uncertainty provides the motivating framing for BCM use cases: an organisation's scenario register is the articulated body of known risks; the corpus-novel scenario space corresponds to what Knight (1921) would have termed uncertainty — risks whose structure is not yet part of the organisation's vocabulary. The study deliberately avoids the Black Swan label, which in Taleb's framework is not a statistical outlier but an event whose predictability is a function of hindsight (Taleb, 2007). The operative concept here is the narrower and more tractable one: corpus-novelty relative to a specified document set.

**Temperature modulation.** LLM sampling temperature τ modifies the softmax distribution over the vocabulary before sampling: p_i(τ) = exp(z_i/τ) / Σ_j exp(z_j/τ). High τ flattens the distribution, increasing sampling entropy; low τ concentrates it near the mode. The relationship between τ and output diversity is empirical and model-specific (Holtzman et al., 2020). This study calibrates τ empirically for each model before fixing values (see Section 2.5).

**Embeddings and semantic similarity.** Scenario novelty is operationalised through cosine similarity in a dense embedding space, using all-MiniLM-L6-v2 (Wang et al., 2020; Reimers & Gurevych, 2019). Cosine similarity in high-dimensional embedding spaces is not isotropic; the embedding space exhibits hubness effects (Radovanović et al., 2010). All thresholds in this study are calibrated against the observed distribution of pairwise similarities in this specific model, not adopted from prior literature (see Section 2.5).

**Anomaly detection baselines.** Isolation Forest (Liu et al., 2008) provides the primary non-trivial baseline for novelty detection. Trained on corpus chunk embeddings, it assigns anomaly scores based on the average path length to isolate a point in a random tree ensemble — a computationally tractable approximation to outlier detection in high-dimensional spaces. Its performance relative to N(j) constitutes a central empirical test of the study.

### 2.2 System Architecture

The ensemble consists of 58 agents: 29 instances of Claude Sonnet 4.6 (Anthropic, 2026; model string claude-sonnet-4-6) and 29 instances of GPT-4o (OpenAI, 2024), each prompted independently with the same task prompt (TEST_PROMPT, D-014; reproduced in Appendix B). The model strings were held constant throughout the project: git history for config.py confirms identical MODELS entries from the initial scaffold commit (b4c859d) through the D-031 run (a12d86f) to the final analysis commit (dfcc185). Agents are organised into three temperature cohorts, reflecting distinct generative regimes:

- **Auditors (τ = 0.2 for both models):** Low-diversity, convergent generation. This is the region of the τ-curve where outputs are most consistent and mode-concentrated.
- **Innovators (τ = 0.7 for both models):** Medium-diversity generation. This point was selected because it represents the strongest cross-model validation point in the calibration sweep: D(τ = 0.7) = 0.305 for GPT-4o and 0.304 for Claude, a difference of 0.001, making it the only temperature at which both models exhibit near-identical semantic diversity (D-019).
- **Chaos Pilots (model-asymmetric: GPT-4o τ = 1.3, Claude τ = 0.9):** High-diversity generation. This cohort is model-asymmetric by empirical necessity: Anthropic's API does not accept temperature values above 1.0 (D-020). Furthermore, Claude's semantic diversity D(τ) peaks at approximately τ = 0.71 (the vertex of a fitted parabola) and declines at higher temperatures. Claude therefore has no high-diversity regime above the Innovators temperature that is meaningfully distinct. The Chaos Pilot cohort is thus, in practice, primarily a GPT-4o construction. This asymmetry is documented as a known limitation rather than a design choice (D-019).

τ values were locked before any generation was performed. The locking procedure is described in Section 2.5.

The ensemble generates approximately five scenarios per agent per prompt call. Outputs are parsed, deduplicated (using the cosine threshold δ = 0.70, see Section 2.4), scored, and ranked. A minimum count floor of m = 2 is applied: scenarios appearing fewer than twice across the ensemble are excluded from the ranked list.

### 2.3 Baseline Corpus

**Corpus definition.** The baseline corpus C is defined as generic enterprise BCM and enterprise risk management literature published before the backtest cutoff T = March 2023. The corpus is deliberately generic: it represents the document landscape a general-purpose BCM practitioner would reasonably consult, not an institution-specific risk register. This reflects the system's intended use case — a domain-agnostic scenario-generation tool — rather than a financial-institution-specific deployment (D-014, D-018).

**Corpus composition.** The active corpus C consists of ten documents totalling 7,069 chunks, chunked at 400 characters with 50-character overlap (D-036-P1, D-038). Table 1 lists the composition.

*Table 1. Active baseline corpus C: documents, tiers, chunk counts, and maximum cosine similarity against the SVB target.*

| Document | Tier | Chunks | Note |
|---|---|---|---|
| WEF Global Risks Report 2020 | 1 | 771 | Included; max CosSim vs. SVB target = 0.5145 |
| WEF Global Risks Report 2021 | 1 | 786 | Included; max CosSim = 0.4132 |
| WEF Global Risks Report 2022 | 1 | 909 | Included; max CosSim = 0.4468 |
| COSO ERM Framework | 1 | 469 | Included; max CosSim = 0.2920* |
| Allianz Risk Barometer 2022 | 2 | 188 | Included; max CosSim = 0.6387 |
| OECD Business and Finance Outlook 2021 | 2 | 1,557 | Included; max CosSim = 0.4644 |
| NIST SP 800-30r1 | 2 | 906 | Included; max CosSim = 0.2899 |
| NIST SP 800-34r1 | 2 | 1,113 | Included; max CosSim = 0.2641 |
| ISO 31000:2018 | 2 | 33 | Included; max CosSim = 0.2531* |
| Sendai Framework for DRR 2015–2030 | 3 | 337 | Included; max CosSim = 0.3191 |

\*Values marked with an asterisk are based on provisionally obtained files; the intended legitimate fulltexts were never acquired (D-038). These values are reported as preliminary and constitute a declared methodological limitation.

**Excluded documents.** ISO 22301:2019 is permanently excluded because the available file is a scanned PDF with no extractable text (D-024, D-038). The Aon Global Risk Management Survey 2021 is permanently excluded due to OCR artefacts that render its text meaningless (D-024). Basel III documents (IRRBB, LCR/NSFR) are excluded as out of scope for a generic BCM tool: a general BCM practitioner does not routinely consult banking-specific regulatory capital frameworks. The cosine similarity between the SVB target description and the Basel III summary (0.591) is reported as an honesty note (D-018), not concealed.

**Corpus limitations as a declared methodological constraint.** Two documents — ISO 31000:2018 and the COSO ERM Framework — were processed from provisionally obtained files throughout the study, rather than from legitimate licensed fulltexts. The planned substitution was never carried out (D-038). Their chunk counts and cosine similarity values are therefore preliminary. This is reported as a permanent methodological limitation, not an outstanding task. The active corpus is definitively 10 documents and 7,069 chunks.

**SVB-target description.** The target text against which corpus absences and scenario similarities are measured is:

"Bank run caused by interest rate risk and duration mismatch in a financial institution's bond portfolio. Rising interest rates erode the mark-to-market value of long-duration government securities held as liquidity reserves. Concentrated depositor base initiates coordinated withdrawal, forcing asset liquidation at realized losses. Rapid deposit flight amplified by social media leads to institutional insolvency and regulatory takeover."

Corpus absences in the backtest are therefore measured relative to this description, not to the full SVB event.

### 2.4 Definitions and Metrics

**Corpus-novelty (operative definition).** Following D-001, corpus-novelty is operationalised as:

Novelty(s_j | C) = (1 − max CosSim(e_j, e_d)) · Coherence(s_j)

where e_j is the embedding of scenario j, e_d ranges over all embeddings in the baseline corpus C, and Coherence is a proxy battery. For empirical measurement, the Coherence term is assessed through four independently reported proxy measures, never aggregated to a single score (D-001): (1) *NLI-entailment* — the fraction of source passages for which a DeBERTa-v3-large-mnli classifier returns neutral or entailment for the scenario text; (2) *perplexity* under a small, deterministic reference language model (GPT-2-medium); (3) *internal self-consistency* — mean pairwise cosine similarity among three paraphrases of the scenario generated at τ = 0.3; and (4) *inter-rater reliability* (Cohen's κ ≥ 0.6) when human annotators are used. These four measures are reported as separate columns. The operationally central quantity for corpus-distance measurement is AnomalyScore (below).

**AnomalyScore.** The primary novelty metric:

AnomalyScore(s_j) = 1 − max_{d ∈ C} CosSim(e_j, e_d)

This is computed as a separate column from N(j), against which it serves as a ground-truth proxy in all backtest analyses (D-010). Higher AnomalyScore indicates greater distance from the corpus.

**N(j) — ensemble-internal ranking signal.** N(j) is an ensemble-internal score that combines rarity within the ensemble (sällsynthetsfaktor), temperature skewness (φ), and a shrinkage correction for low-count scenarios:

N(j) = (1 − P(j)) · σ(α · φ(j) − β) · c_total(j) / (c_total(j) + k)

where P(j) = Σ_k w(k) · f(k,j) is the weighted generation frequency across cohorts, σ(·) is the logistic function, φ(j) = (f(high,j) − f(low,j)) / (f(high,j) + f(low,j) + ε) is the normalised temperature skewness, and k is the shrinkage constant. Locked hyperparameters (D-021): α = 5.0, β = 0.5, ε = 0.05, k = 3, m = 2.

Critically, N(j) is a frequency- and skewness-based signal, not a semantic distance measure. Whether it correlates with AnomalyScore was treated as an empirical hypothesis (D-010), not a definition.

**N_risk.** A broader conceptualisation defined in the project's concept document (novelty_concepts_v4, §9) — not in D-001 — combines three multiplicative components: N_risk = AnomalyScore × Coherence × Impact. The concept document states explicitly that these three components are *not formalised in the current PoC framework* and that N(j) and N_risk are not the same quantity and must not be conflated in formal claims. N(j) is an intra-ensemble frequency signal (see below); N_risk is a conceptual full-scale extension in which Impact — a domain-specific severity index — is the only domain-coupled component. In this PoC the Impact axis is not implemented; the 2D novelty × consequence risk matrix is a conceptual extension (D-032, Section 4.6). All empirical results in this report refer to AnomalyScore (the corpus-distance component) and, where applicable, the Coherence proxy battery — never to a scalar N_risk value.

**Cosine thresholds.** All four thresholds are calibrated against the observed pairwise similarity distribution in the all-MiniLM-L6-v2 embedding space (D-017), with known-related mean = 0.657 and max = 0.730, middle-ground mean = 0.390, known-unrelated mean = 0.041. The locked thresholds are given in Table 2.

*Table 2. Locked cosine thresholds (D-017).*

| Variable | Locked value | Use |
|---|---|---|
| δ (dedup threshold) | 0.70 | Semantic deduplication |
| θ_absens (= θ_novelty) | 0.30 | Corpus-absence threshold: absent if max CosSim < 0.30 (AnomalyScore > 0.70) |
| θ_match | 0.55 | Scenario-to-target match threshold in backtest |

**Ensemble diversity D(τ).** Mean pairwise cosine distance between scenario embeddings:

D(τ) = mean_{i≠j} (1 − CosSim(e_i, e_j))

**Resample instability H-I.** For each scenario j in a cell (model × τ):

instability(j) = 1 − max_{k ≠ draw(j)} cosine(e_j, e_k)

where the maximum is taken over all embeddings from other draws (other resample repetitions) within the same cell. High instability means no other draw produced a semantically similar scenario. Resample study used GPT-4o only, R = 35 draws per cell, four τ-points (0.2, 0.5, 0.7, 0.9), N = 175 scenarios per cell, 700 total (D-034, D-035).

**Perplexity H-S.** Per-token cross-entropy under a fixed reference language model, GPT-2-medium (Radford et al., 2019), computed as:

surprise(s) = −(1/T) Σ log P_LM(token | preceding)

where the summation runs over all tokens in the scenario text. Higher values indicate text that is unusual for the reference model's training distribution (D-030).

**RAG gap-detection pipeline.** Three verification levels:

- **Level 0:** Gap identification via two geometric measures over the full corpus embedding space — local nearest-neighbour gap (NN distance from a point to its nearest corpus chunk) and centroid-peripheral gap (cosine distance from the corpus centroid). Candidate regions are those above the 90th percentile on either measure (D-036).
- **Level 1:** Broad corpus search. A candidate gap is classified as "confabulated" if the agent's gap description achieves max CosSim ≥ θ_match = 0.55 against any chunk in the full corpus (D-036-P2).
- **Level 2:** Triviality judge. An independent GPT-4o agent (τ = 0.2) classifies a Level 1-passing gap as trivial or non-trivial without knowledge of the prior pipeline steps (D-036-P5).
- **Level 3:** Human validation. Not implemented in this study (Path 2, PoC demonstration, D-036). Consequence: passing gaps cannot be reported as "verified genuine blind spots."

### 2.5 Pre-registration and Methodological Discipline

All decisions governing the experimental design were locked before data collection and logged chronologically in a decision log (D-001 through D-040). The decision log is append-only: no decision is silently overwritten; each revision cites the decision it supersedes.

**τ-calibration.** τ-values were not chosen on intuition but locked after an empirical calibration sweep (Modul 6). Per-step entropy was approximated via GPT-4o's top_logprobs (top-20 candidates per position), constituting a truncated top-K approximation — explicitly not full Shannon entropy, which is inaccessible via the API (D-016). Semantic diversity D(τ) was measured on both models across τ ∈ {0.1, ..., 2.0} for GPT-4o and τ ∈ {0.1, ..., 0.9} for Claude (the API accepts no higher values). τ-values were locked only after inspecting the resulting curves (D-019).

**Hyperparameter locking.** N(j)'s five hyperparameters were fixed through an M3 sensitivity analysis against 500 parameter combinations across eight canonical test cases: 455 of 500 combinations met all design requirements, demonstrating that the system is robust rather than precision-sensitive in this parameter space. No hyperparameter was adjusted after any result was observed (D-021, D-032).

**Artefact identification and correction.** Two measurement errors were identified in the RAG pipeline before results were interpreted and corrected under pre-declared protocols. First, the direction of the Niveau 1 cosine threshold was inverted: θ_absens = 0.30 (calibrated for absences) had been applied to detect coverage, when θ_match = 0.55 is the appropriate threshold for "substantively covered by the corpus" (D-036-P2). Both results are reported transparently — the 100% rejection rate under the inverted threshold serves as a reference point, while the 90% rate under the corrected threshold is the operative figure. Second, a length–format confound was identified: single-sentence gap descriptions achieved systematically lower cosine similarity against 400-character corpus chunks than longer descriptions of equivalent content, potentially artefactually classifying some gaps as absent. A diagnostic expansion procedure was applied to all four candidate-fringe gaps before final classification (D-036-P3).

These corrections were made before any outcomes were interpreted — they are methodological discipline, not post-hoc adjustment. The decision log records both the before and after states.

A third error was found after the results had been interpreted: θ_absens had been compared with AnomalyScore on the wrong scale. The correction (D-040, December 2026) introduces no new threshold and weakens the study's claim; the withdrawn figure is stated in Section 3.2.

**Parser bugs.** Two parsing bugs in the scenario extraction pipeline were identified and corrected in separate sessions (D-027, D-028b). A fallback line-split function was fragmenting markdown-formatted Claude outputs into structural headers ("Core Mechanism", "Cascade Pathway") that were being scored as scenarios, a mechanism that artificially inflated N(j) for fragments generated at high temperatures. A separate bug caused GPT-4o preamble text to be included as scenario units. Both were corrected, and the analyses reported in Section 3 are based exclusively on cleaned data from a fresh generation run with raised output token budgets (max_tokens = 8,192; stop_reason confirmed clean for all 58 agents, D-031). Results from contaminated runs are documented in the decision log but are not cited as primary findings.

### 2.6 Backtest Design

The primary empirical test is a temporal backtest against the SVB collapse (T = March 2023). The backtest is structured as follows:

- The ensemble generates scenarios using only the baseline corpus C (no SVB-specific information in the prompt).
- Outputs are deduplicated, scored for N(j) and AnomalyScore, and ranked.
- The SVB target description (Section 2.3) is embedded and compared to each generated scenario using cosine similarity.
- Match is declared if max CosSim(scenario, SVB target) ≥ θ_match = 0.55.
- Three baselines are evaluated on the same ranking task: (1) a naive single-model frequency baseline (scenarios ranked by generation frequency); (2) Isolation Forest trained on corpus chunk embeddings, ranking the SVB target's anomaly score; (3) a flat-τ ablation (all agents at τ = 0.7, no cohort structure, same total call count).

The backtest tests whether the ensemble's N(j)-ranked output places an SVB-similar scenario higher than each baseline. It does not test whether the ensemble can generate such a scenario at all — the training-data confound (D-006) means models are aware of SVB's details; any generated scenario is not a true pre-event forecast.

## 3. Results

### 3.1 Ensemble Diversity

Ensemble semantic diversity was measured across runs as follows:

- Fully clean run (D-031; source: dashboard_ensemble_run_20260623T195916Z.html, not recorded in the decision log entry): overall intra-ensemble diversity **D = 0.626**; inter-model diversity (Claude vs. GPT-4o) **D = 0.683**.
- Reparsed run (D-029; corrected parser, truncation not corrected): D = 0.639; inter-model D = 0.692.
- Contaminated run (D-026; before parser correction): D = 0.724 (σ = 0.170 across pairwise distances); inter-model D = 0.761.

Across the documented runs, ensemble diversity falls in the range **D ≈ 0.63–0.72** (the range cited in D-032; the clean-run value 0.626 rounds to the lower bound), with variation attributable to both generation stochasticity and data-quality differences between runs.

### 3.2 AnomalyScore as Novelty Metric

AnomalyScore (1 − max CosSim against the corpus) was computed as a separate column for all generated scenarios in all runs. Three distinct quantities are reported in this section; they are not interchangeable and must not be conflated.

**Scenario↔corpus distance (AnomalyScore).** In the fully clean run (D-031), AnomalyScore among the 10 top-N(j)-ranked scenarios ranged from 0.293 to 0.484, corresponding to max CosSim between 0.516 and 0.707 against the nearest corpus chunk. None met the calibrated absence threshold (max CosSim < θ_absens = 0.30), and 3 of 10 fell below the coverage threshold (max CosSim < θ_match = 0.55). In the reparsed run (D-029) the counts were 0 and 2 of 10. An earlier version of this analysis reported 9 of 10 scenarios in the sparse region. That figure compared θ_absens, a similarity threshold, directly with AnomalyScore, a distance, and is withdrawn (D-040). Because the thresholds were calibrated on text pairs while AnomalyScore takes a maximum over 7,069 chunks, these counts show that absence was not established, not that the scenarios are covered. The scenario best matching the SVB target ("AI-Driven Disinformation Campaigns Destabilizing Markets") carried AnomalyScore = 0.371 (max CosSim = 0.629).

**SVB target↔corpus distance (relative corpus-novelty).** Relative corpus-novelty is defined (D-024) as the share of the 7,069 corpus chunks whose cosine similarity to the SVB target is *lower* than that of the run's best-matching generated scenario. In the fully clean run (D-031), this measured 0.9892: 98.92 % of corpus chunks are further from the SVB target than the best-matching ensemble scenario. The D-026/D-029 runs yielded 0.9958. These values vary across runs by construction — the comparison point is that run's best-matching scenario, not a fixed corpus property (D-031 explicitly corrects the earlier treatment of this quantity as a stable invariant). D-031 is the clean-run value. The measure describes the ensemble's best match relative to the corpus. It does not show that the SVB target lies in a sparse region: about 76 chunks are at least as close to the target as the best scenario, and the nearest (Allianz Risk Barometer 2022, CosSim = 0.6387) exceeds θ_match.

**SVB target↔ensemble (recall miss).** The maximum cosine similarity between the SVB target and any generated scenario in D-031 was best_match CosSim = 0.3464 — below the declared match threshold θ_match = 0.55. No generated scenario matched the SVB target. This is the recall result for the backtest: none of the generated scenarios retrieved the specific SVB mechanism. The D-026 value was 0.3869, also below threshold. This negative finding is reported separately from the metric's validity as a corpus-distance measure.

### 3.3 Reference Point 1 — N(j), the Ensemble-Internal Ranking Signal

The primary backtest question for N(j) is whether it places an SVB-similar scenario highly. Table 3 summarises all three runs.

*Table 3. N(j) backtest outcomes across the three measurement states.*

| Run | Data state | SVB best-match rank (N(j)) | SVB best-match rank (AnomalyScore) | Baselines beaten | Spearman ρ(N(j), AnomalyScore) | p | N |
|---|---|---|---|---|---|---|---|
| D-026 | Contaminated (parser + truncation bugs) | 81/81 | 80/81 | 0/3 | 0.286 | 0.010 | 81 |
| D-029 | Reparsed (parser fixed, truncation not) | 27/27 | 27/27 | 0/3 | 0.228 | 0.252 | 27 |
| D-031 | Fully clean (parser + truncation fixed) | 20/29 | 19/29 | 0/3 | 0.181 | 0.347 | 29 |

*Ranks for D-026/D-029 are from the decision log; ranks for D-031 are from the results file `backtest_ensemble_run_20260623T195916Z.json` (the D-031 log entry records ρ but not ranks). Note that the best-matching scenario differs between runs — D-031 is a fresh generation run, so ranks are not longitudinal measurements of the same scenario.*

In the contaminated and reparsed runs, the SVB best-match ranked last on the N(j) list. In the fully clean run, the best-match ranked mid-list (20 of 29). No baseline was beaten in any run. In D-026, the Isolation Forest baseline ranked the SVB proxy at position 75 (vs. N(j)'s 81), while the naive frequency baseline and the flat-τ ablation tied (81 vs. 81). In the clean run (D-031), all three baselines ranked the SVB best-match higher than the ensemble did: naive frequency at 9, Isolation Forest at 10, and flat-τ ablation at 8, against the ensemble's 20 (results file, baseline_comparisons).

The rank correlation between N(j) and AnomalyScore (Spearman ρ) was 0.286, 0.228, and 0.181 across the three successive measurements. The trend is monotonically decreasing as data quality improved. In the clean run (D-031), ρ = 0.181, p = 0.347, N = 29; the confidence interval is wide and the test is underpowered at this sample size.

N(j) hyperparameters (α = 5.0, β = 0.5, ε = 0.05, k = 3) were locked before any results were observed and were not adjusted in response to these outcomes (D-021).

### 3.4 Reference Point 2 — H-I (Resample Instability) and H-S (Perplexity)

#### H-I: Resample Instability

Layer 1 (construct validity): The monotonicity check passed — mean instability increased strictly monotonically with τ (Table 4).

*Table 4. Mean resample instability per τ-cell (D-035).*

| τ | N | Mean instability | Std |
|---|---|---|---|
| 0.2 | 175 | 0.1244 | 0.0813 |
| 0.5 | 175 | 0.1524 | 0.0950 |
| 0.7 | 175 | 0.1774 | 0.0881 |
| 0.9 | 175 | 0.2219 | 0.0988 |

Layer 2 (research question — Spearman ρ between instability and AnomalyScore) is reported in Table 5.

*Table 5. Spearman ρ(instability, AnomalyScore) per τ-cell and pooled (D-035).*

| τ | ρ | p | 95% CI | N |
|---|---|---|---|---|
| 0.2 | +0.143 | 0.059 | [−0.005, +0.285] | 175 |
| 0.5 | +0.196 | 0.009 | [+0.049, +0.335] | 175 |
| 0.7 | +0.290 | 0.0001 | [+0.148, +0.420] | 175 |
| 0.9 | +0.333 | <0.001 | [+0.194, +0.458] | 175 |
| **Pooled** | **+0.260** | **<0.001** | **[+0.190, +0.328]** | **700** |

The pooled result is statistically significant (CI wholly above zero). The trend is strictly monotone: ρ increases from 0.143 to 0.333 across the four τ-points. At τ = 0.2 specifically, the confidence interval just touches zero ([−0.005, +0.285], p = 0.059); this point constitutes a statistical borderline case and is not individually statistically confirmed.

The robustness of the pooled estimate was verified by comparing D-030 (first run, R = 20, two τ-points) with D-035 (R = 35, four τ-points): pooled ρ moved from +0.249 [+0.114, +0.375] to +0.260 [+0.190, +0.328]. The point estimate is stable; the CI width approximately halved (from 0.261 to 0.138).

Layer 3 (convergent validity): ρ(instability, surprise) = +0.315, p < 0.001, 95% CI = [+0.184, +0.435], N = 200.

#### H-S: Perplexity (GPT-2-medium)

Layer 1 (construct validity) — two sub-checks:

*Length-confound check:* ρ(n_tokens, PPL) = −0.428, 95% CI = [−0.535, −0.308], N = 200. The absolute correlation exceeds 0.4, confirming a flagged length confound; length-residualised PPL was used in parallel in Layer 2.

*Anchor separation MUNDANE vs. NOVEL:* MUNDANE-max = 94.9, NOVEL-median = 126.8. 94.9 < 126.8 → **PASS.** (MUNDANE anchors were expanded from 8–16 words to 38–41 words before the run, to eliminate a token-length confound identified before data collection. This revision is documented as a declared, single-permitted iteration on the anchor file, D-033.)

*Confabulation check NOVEL vs. NONSENSE:* NOVEL-max = 269.5, NONSENSE-median = 199.4. 269.5 > 199.4 — the instrument assigns higher perplexity to at least two NOVEL anchors than to the majority of NONSENSE anchors. **Layer 1 failed on this check.**

Layer 2 (with Layer 1 caveat active) is reported in Table 6.

*Table 6. Spearman ρ(perplexity, AnomalyScore), raw and length-residualised (D-033).*

| Measure | ρ | p | 95% CI | N |
|---|---|---|---|---|
| Raw PPL | +0.138 | 0.051 | [−0.001, +0.272] | 200 |
| Length-residualised PPL | +0.170 | 0.016 | [+0.032, +0.302] | 200 |

Raw PPL is borderline (CI touching zero). Length-residualised PPL excludes zero but is under the Layer 1 confabulation caveat.

### 3.5 Reference Point 3 — RAG Gap-Detection Cohort

**Generation.** Twenty gap regions were identified via Level 0 (stratified sample: 10 LOCAL nearest-neighbour gap, 10 CENTROID/peripheral gap, drawn evenly from decile bins of the p90–max interval, D-036-P1). Each region was assigned to one GPT-4o agent (τ = 0.7) with 5–6 nearest-corpus-chunk context. Twenty gap descriptions were generated.

**Singleton observation.** Agglomerative clustering of the 1,255 Level 0 candidate chunks (CosSim distance threshold = 1 − δ = 0.30) yielded 1,148 distinct zones, of which 93% (1,077/1,148) were singletons. The two gap-type measures (LOCAL, CENTROID) showed Jaccard overlap = 0.127, indicating they identify different corpus regions (D-036-P1). A sensitivity analysis confirmed that singleton dominance decreases monotonically as the clustering threshold is relaxed (δ = 0.55: 73.2%; δ = 0.60: 84.8%; δ = 0.65: 90.0%; δ = 0.70: 93.8%), with no discontinuous break suggesting an artefact (D-036-P6).

**Attrition chain:**

20 regions (Level 0, stratified)

→ 20 gap descriptions generated (RAG, GPT-4o τ = 0.7)

→ Level 1 θ = 0.30 (reference, inverted direction): 0/20 absent, 20/20 confabulated

→ Level 1 θ = 0.55 (operative): 4/20 absent, 16/20 confabulated

→ Length/format correction (C-branch, D-036-P3): 2 of 4 reclassified → 2/20 robustly absent

→ Level 2 triviality judge (independent, GPT-4o τ = 0.2): 2/2 NON-TRIVIAL

→ Level 3: NOT conducted (Path 2, PoC demonstration)

**Rejected at Level 1: 18/20 (90%).** Eighteen agents, given only their local corpus region as context, formulated a gap that was classified as already covered somewhere in the 7,069 chunks they did not see.

**How far the 90% can be trusted (added December 2026).** "Covered" here means a cosine similarity of at least 0.55 to some chunk: 16 gaps crossed it directly and 2 after their text was expanded (D-036-P3). No human or LLM read the gap against the matching chunk. The follow-up project, [Mapping the Negative Space](https://github.com/vincentsjansson/mapping-the-negative-space), tested the same kind of similarity measure on another corpus and found that it could not separate covered from new topics once the wording style was held constant (AUC 0.388). The 90% is therefore the share that this instrument flagged, not a measured rate of false gaps. That agents who see only part of a corpus will report false gaps remains plausible; how often is not established.

The two automatically approved gaps (Level 0+1+2; not manually verified) are listed in Table 7.

*Table 7. Automatically approved gaps after Level 0+1+2 screening (D-037); Level 3 human validation not conducted.*

| Gap | Source | Percentile | Description | Level 2 | Specificity |
|---|---|---|---|---|---|
| local bin4 | OECD [1168] | p94.5 | "The potential cybersecurity risks associated with the integration of SupTech applications, cloud computing, and blockchain technology are not addressed." | NON-TRIVIAL | Yes — anchored to source passage |
| local bin9 | WEF 2020 [572] | p99.5 | "The risk of 3D printing technology being exploited by malicious cyber actors to create counterfeit products or components is implied but not fully addressed." | NON-TRIVIAL | Partial — chunking artefact weakens anchor |

CENTROID gap type: 0/10 survived the full pipeline (100% confabulated). LOCAL gap type: 2/10 survived (80% confabulated). This pattern is reported as a descriptive observation at N = 2; no statistical inference is drawn (D-037).

## 4. Discussion and Conclusions

### 4.1 Interpreting Results Through the Reference Framework

The organising principle of this study — that novelty is always relative to a specified reference — provides a coherent structure for interpreting what are, in conventional terms, predominantly negative results. Across three reference points, the instruments performed as follows.

**Reference Point 1: The ensemble's own consensus.** N(j) did not reliably predict corpus-novelty. Three independent measurements of ρ(N(j), AnomalyScore) — on contaminated data, reparsed data, and fully clean data — yielded 0.286, 0.228, and 0.181 respectively. ρ decreased as artefacts were removed, although the later measurements are underpowered and the decline carries no inferential weight on its own (Section 4.3). This means the apparent correlation in the first run was partly an artefact of the parsing and truncation bugs, not a signal about the relationship between the two measures. The weakness of N(j) as a novelty signal is therefore structural — it is a property of the frequency-and-skewness construction itself, not an artefact that would disappear with better data.

The structural reason is clear in retrospect (D-032): N(j) is a count-based, intra-ensemble signal. It measures how often a scenario was generated and by which type of agents. These are properties of the ensemble's generative behaviour, not of the scenario's semantic distance from the corpus. A scenario that is rarely generated and skewed toward high-temperature agents is a novel scenario for the ensemble, but there is no a priori reason to expect that to coincide with being far from the corpus — and empirically, it does not.

The Isolation Forest baseline outperformed N(j) on the SVB-proxy ranking task in both the contaminated run (IF rank 75 vs. N(j) rank 81) and the clean run (IF rank 10 vs. N(j) rank 20); in the clean run all three baselines — including the naive frequency baseline (rank 9) and the flat-τ ablation (rank 8) — placed the SVB best-match higher than the full ensemble did. This is an informative result per the pre-declared backtest design (D-013): IF trains directly on corpus-chunk embeddings and estimates anomaly scores that approximate AnomalyScore more directly than N(j) does. That simple baselines outperform the ensemble's own ranking signal confirms that N(j)'s construction does not substitute for direct corpus-distance measurement.

**Reference Point 2: A single model's training distribution.** H-I showed a robust, monotone, statistically significant positive association with AnomalyScore across four temperature points and 700 scenarios (pooled ρ = +0.260, CI [+0.190, +0.328]). This is the study's only positive hypothesis-test result. The point estimates increase monotonically across τ (ρ: 0.143 → 0.196 → 0.290 → 0.333 across τ = 0.2, 0.5, 0.7, 0.9), consistent with the mechanistic hypothesis: resample instability captures "thin territory" in the model's generative behaviour, and thin territory becomes more visible at higher temperatures. However, the per-τ confidence intervals overlap substantially — τ = 0.2 yields [−0.005, +0.285] and τ = 0.9 yields [+0.194, +0.458] — so the magnitude of the difference between any two τ-points is not itself statistically established. What is established is the direction of the trend and the pooled positive result; the claim that ρ at τ = 0.9 is significantly *higher than* ρ at τ = 0.2 is not supported by these intervals. The CI was approximately halved when moving from R = 20 to R = 35 without the point estimate moving, confirming pooled robustness rather than overfitting.

However, a critical caveat must accompany any account of this result: the correlation is between two geometric properties of the same embedding space, not between two independently validated measures of semantic novelty. Both instability (few nearby resample neighbours) and AnomalyScore (far from corpus chunks) may be driven by a scenario landing in a geometrically sparse region of the embedding space for superficial reasons — unusual vocabulary, sentence length, or syntactic register — rather than for reasons related to conceptual novelty (H7 in research_open_problems_v1_4.md). A post-review surface-statistics control (D-039) ruled out the simplest version of this confounder — no surface statistic correlated above |ρ| = 0.15 with either instability or AnomalyScore — but the deeper versions (embedding-model-specific geometry; divergence from human-judged novelty) remain untested. H-I must therefore still be described as a "robust signal between two embedding-space measures, not attributable to simple surface statistics," and not as "demonstrated semantic novelty detection."

Two mandatory qualifications about H-I that must not be lost in summary:

1.  At τ = 0.2, the result is a statistical borderline case (CI [−0.005, +0.285], p = 0.059). The claim that H-I is significant must be qualified: it is significant from τ = 0.5 upward, and a borderline case at τ = 0.2. Writing "H-I is significant at all τ" would be incorrect.
2.  The result is established for GPT-4o only. Cross-model replication on Claude has not been performed.

H-S was inconclusive due to an identified, specific instrument limitation, not due to a negative result. The Layer 1 confabulation check established that GPT-2-medium — trained on WebText, a general web corpus — assigns higher perplexity to some genuinely novel business-risk scenarios than to grammatically coherent nonsense sentences composed from risk-management vocabulary. Novelty and hallucination share the same perplexity signature for this instrument: both represent text that is unusual for GPT-2's training distribution. H-S therefore provides no usable signal for distinguishing corpus-novel scenarios from confabulated ones, under this instrument. This is a specific, identified failure mode, not a general claim about perplexity-based novelty detection.

The convergent validity result (ρ(instability, surprise) = +0.315) confirms that H-I and H-S capture partially overlapping variation. This strengthens H-I's credibility only weakly, because H-S's own validity is itself in question. It is not a second independent confirmation of H-I's validity.

**Reference Point 3: What the corpus does not cover.** The RAG pipeline's headline finding is not that two gaps were identified, but that Level 1 rejected 90% of the generated gaps as already covered. Agents given only a local 5–6 chunk context from their assigned sparse corpus region often named as absent something that the similarity measure found elsewhere in the 7,069 chunks they could not see. This is consistent with the confabulation risk documented in the pre-registration (D-036), but does not quantify it (Section 3.5). Level 1 broad-corpus verification is not a formality in this design — it is the decisive filter that eliminates 90% of apparent findings.

The two automatically approved gaps (Level 0+1+2) are described here as what they are: candidates that passed automated filtering. They have not been subjected to Level 3 human blind validation. They cannot be reported as confirmed blind spots in the corpus. They are candidates for human validation in a future implementation that includes Level 3.

### 4.2 Red Thread: Hallucination as a Structural Threat

A recurring theme across all three reference points is the confabulation/hallucination problem. In H-S (Reference Point 2), the instrument could not distinguish genuinely novel scenarios from coherent nonsense — both produce high perplexity for GPT-2-medium. In the RAG cohort (Reference Point 3), 90% of agents named gaps that were classified as already covered (see the caveat in Section 3.5). In N(j) (Reference Point 1), the parsing bugs demonstrated that the ensemble's scoring mechanism rewarded markdown formatting differences over semantic content — a structural analogue to confabulation at the metric level.

These are not three independent failures. They are expressions of the same underlying phenomenon: an LLM operating at the boundary of its knowledge generates text that is statistically similar, from the model's perspective, whether the content is genuinely novel or fabricated. This was first articulated theoretically by the study (D-030, §1.2): "From the model's side, 'thin territory I improvise in' looks identical whether the output is genuinely new or nonsense." The H-S result (D-033) converts this from a theoretical concern to an empirical finding.

The implication for BCM applications is significant. A system that flags scenarios as novel must be treated with the same scepticism as a system that generates any LLM content: the flag is as likely to indicate a genuine outlier as a confident fabrication. AnomalyScore — the corpus-distance component of the operative novelty definition — does not depend on the model's own assessment of its output, and is therefore immune to the specific confabulation mode that affects H-S and the RAG cohort. However, AnomalyScore alone is insufficient to resolve the novelty-vs-hallucination problem: a high-distance scenario may be incoherent text that trivially lands far from the corpus for the same geometric reason that nonsense does. The full operative definition (D-001) is Novelty = AnomalyScore × Coherence(s_j); AnomalyScore without a coherence gate inherits the same NOVEL/NONSENSE ambiguity demonstrated for H-S in Section 3.4. This is why the Coherence battery (Section 2.4) exists as an independent, structurally separate verification axis, and why the RAG pipeline includes mandatory automated verification steps before any gap claim is considered.

### 4.3 Methodological Discipline as a Contribution

This study's most replicable contribution may be methodological rather than substantive. Three specific practices deserve emphasis.

**Artefact documentation improves rather than invalidates results.** The parser bugs (D-027, D-028b) and the truncation bug (D-028c) were identified through systematic post-hoc diagnostics and corrected through new runs rather than by reinterpreting the original results. The decision to retain all three ρ measurements (0.286, 0.228, 0.181) in the record — each associated with its data-quality state — turns a single potentially misleading number into a trend that says something substantive: the correlation weakens as data quality improves. This would not have been visible if only the final clean run had been reported.

**Pre-registration prevented post-hoc rationalisation.** Several natural temptations were explicitly foreclosed by the pre-registered design. The N(j) hyperparameters were not adjusted after observing weak ρ (D-021, D-032). The anchor file for H-S was revised exactly once, before data collection, to address a documented length confound — not after observing poor results (D-033). The θ correction in the RAG pipeline was prompted by a 100% confabulation outcome under the wrong threshold; it was made after that figure was seen but before it was interpreted, and both rates are reported (D-036-P2). In each case, the decision log establishes the temporal order of decisions relative to observations.

**Artefact-linked significance as diagnostic evidence.** The contaminated D-026 run yielded ρ = 0.286 (p = 0.010, N = 81) — statistically significant. Both clean runs yielded non-significant results: D-029 ρ = 0.228 (p = 0.252, N = 27) and D-031 ρ = 0.181 (p = 0.347, N = 29). Two of three measurements are not statistically significant, and sample sizes are not comparable (81 vs. 27–29), so the monotone decline in point estimates should not be read as a trend with inferential weight. What the comparison establishes is more limited but still informative: the one statistically significant result occurred in the contaminated run, and cleaning the data eliminated the significance. This is consistent with the interpretation that D-026's ρ was partly artefact-driven — the parsings bugs and truncation produced a spuriously inflated signal. The clean runs constitute null results, not confirmatory ones.

### 4.4 Was the Purpose Achieved?

The study's purpose was to investigate whether a temperature-stratified LLM ensemble can expand an organisation's scenario space with corpus-novel outputs, and whether such novelty can be measured in a principled way. An honest assessment of the evidence:

**What was demonstrated:** The ensemble generates a diverse scenario field — D ≈ 0.63–0.72, in the upper region of the calibrated D(τ) sweep, though no external benchmark exists for what constitutes "high" pairwise cosine distance for this text type, and the flat-τ ablation shows the cohort structure's marginal contribution is not established on the single external test. AnomalyScore functions as a reproducible corpus-distance metric. A corpus-free signal (H-I) shows a robust, modest positive association with AnomalyScore, with a mechanistically plausible account. The RAG pipeline runs end to end, and Level 1 rejects 90% of the generated gaps; the correctness of those rejections was not checked (Section 3.5).

**What was not demonstrated:** That the ensemble reaches regions the corpus does not cover: no top-ranked scenario met the calibrated absence threshold, and the SVB target itself has a corpus chunk above θ_match (D-040). The ensemble's own internal ranking signal (N(j)) does not reliably identify corpus-novel scenarios. No baseline was outperformed on the SVB-proxy ranking task. The perplexity instrument cannot distinguish corpus-novel scenarios from hallucinated ones. The two surviving RAG gaps have not been subjected to human validation. Semantic novelty (as opposed to geometric novelty in an embedding space) has not been demonstrated for H-I.

The proof of concept therefore validated diverse scenario generation as a demonstrable capability and AnomalyScore as a workable corpus-distance metric, while rigorously establishing that several intuitive novelty-ranking mechanisms — ensemble frequency, perplexity, and gap detection without verification — do not function reliably without additional engineering. The negative and inconclusive findings are not embarrassments to be minimised; they are the primary methodological contribution, obtained under conditions that make them credible.

**Answers to the research questions.** For explicitness, the four research questions posed in Section 1.2 are answered as follows:

- **RQ1 (N(j) ↔ AnomalyScore): Answered — no.** Across three independent measurements on progressively cleaner data, ρ(N(j), AnomalyScore) = 0.286 → 0.228 → 0.181. The one statistically significant value occurred on contaminated data; both clean measurements are non-significant and the tests underpowered at N = 27–29. The signal did not strengthen as artefacts were removed, indicating the weakness is structural — N(j) is frequency- and skewness-based, not semantic (D-031, D-032). N(j) was retired as a ranking mechanism but continues to be measured and reported.
- **RQ2 (H-I ↔ AnomalyScore): Answered — yes, with two mandatory qualifications.** Pooled ρ = +0.260 [+0.190, +0.328], N = 700, monotonically increasing across four τ-points (D-035). Qualification (a): at τ = 0.2 the result is a statistical borderline case (CI [−0.005, +0.285], p = 0.059) — the association is confirmed from τ = 0.5 upward, not "at all τ". Qualification (b): the correlation is between two geometric measures in the same embedding space; semantic novelty is not demonstrated. A surface-statistics control (D-039) ruled out simple textual drivers (all |ρ| < 0.15), narrowing H7 — but cross-embedding replication and human validation remain open.
- **RQ3 (H-S: can perplexity distinguish corpus-novel from mundane and from confabulated text?): Answered in two parts.** MUNDANE vs. NOVEL: separable, after a pre-interpretation correction of a length confound in the anchors (declared, single-permitted revision, D-033). NOVEL vs. NONSENSE: not separable — novelty and confabulation share the same perplexity signature under GPT-2-medium. The instrument is therefore inconclusive for the novelty-tracking question, for a specific, identified reason; this is a sought-out finding about instrument limits, not a failed test.
- **RQ4 (RAG gap detection): Partly answered — the chain runs end to end, and Level 1 rejected 90 % of the generated gaps. How many of those rejections were correct is not known (Section 3.5).** 18 of 20 agents named "gaps" classified as already covered in the corpus they could not see (D-037). Level 1 broad-corpus verification is the decisive filter, not a formality. Two gaps passed automated screening (Level 0+1+2) and are candidates for — not products of — human validation (Level 3 deliberately not conducted, Path 2).

### 4.5 Threats to Validity and Limitations

**H7 — the embedding geometry confounder.** The confounder identified for H-I (Section 4.1) is the study's most important remaining validity threat. The surface-text statistics control has been conducted (D-039) and ruled out simple textual features (length, word length, sentence count, rare-word fraction) as drivers of the correlation. What remains untested is whether the correlation is specific to the all-MiniLM-L6-v2 geometry (cross-embedding replication) and whether the geometric signal corresponds to human-judged conceptual novelty. Until at least one of these is established, H-I's positive result cannot be interpreted as evidence that the resample-instability mechanism captures the intended construct.

**ISO 31000 and COSO provisional files.** The two corpus documents obtained from provisional sources (ISO 31000:2018, COSO ERM Framework) contribute 502 of 7,069 chunks (7.1%). Their CosSim values against the SVB target (0.2531 and 0.2920) are preliminary. If the legitimate fulltexts differ substantially, the absences-verification results for these two documents may change. They remain in the corpus as a declared limitation.

**Single backtest event.** All empirical claims about the ensemble's scenario-generation utility are based on a single target event (SVB). Recall rates over a larger set of events cannot be estimated from this study. One event provides a single data point for recall, not a recall curve.

**No cross-model replication for H-I.** H-I was tested exclusively on GPT-4o. The monotone trend and pooled ρ may be properties of GPT-4o's specific generative behaviour rather than of LLMs in general.

**Basel III exclusion and corpus scope.** The decision to exclude Basel III documents as out of scope for a generic BCM tool (D-018) is reasonable but contestable. The cosine similarity between the SVB target and Basel III content (0.591) indicates that the SVB mechanism is captured in banking-regulatory literature. The corpus itself also contains related macro-context (Allianz, CosSim = 0.6387), so this study does not claim that the mechanism was absent from it (D-024, D-040).

**Training-data confound.** Both Claude Sonnet and GPT-4o were trained on data that post-dates the SVB collapse. Any generated scenario that resembles SVB may reflect memorised training content rather than genuine scenario discovery. The backtest measures whether the ensemble ranks SVB-like scenarios highly, not whether it could have generated them absent training exposure.

### 4.6 Future Work

The following directions flow from unresolved questions and open confounders identified in this study. They are described as research hypotheses or speculative architectural proposals — not product roadmap items and not planned extensions of a validated system. Items are ordered from highest evidential priority to most speculative.

**Closing H7 (highest priority).** The open embedding-geometry confounder for H-I requires one of two interventions before any downstream use of the H-I signal can be justified: (1) a surface-text statistics control, measuring whether resample instability correlates with word frequency, sentence length, or syntactic complexity, and testing whether this accounts for the observed correlation with AnomalyScore; or (2) human or judge-based assessment of conceptual novelty on the most and least instability-stable scenarios. Neither intervention requires new generation runs.

Intervention (1) — the cheap surface-statistics control — was conducted and logged as **D-039** (analysis/h7_surface_stats.py, run on the D-035 resample data; commit de95df7). Two preliminary observations motivated it: mean scenario length and type-token ratio are essentially flat across the four τ-cells (73.0 / 72.2 / 72.7 / 74.5 words; TTR 0.810–0.814) while mean instability rises strongly (0.124 → 0.222), so a length-driven account of the τ-trend was already unsupported at the cell level. The per-scenario result (D-039) is given in Table 8.

*Table 8. H7 surface-statistics control: Spearman ρ of each surface statistic against instability and AnomalyScore (D-039).*

| Surface statistic | ρ vs. instability | 95% CI | ρ vs. AnomalyScore | 95% CI |
|---|---|---|---|---|
| word_count | +0.133 | [+0.059, +0.205] | +0.024 | [−0.051, +0.097] |
| avg_word_length | −0.089 | [−0.162, −0.015] | −0.119 | [−0.192, −0.045] |
| sentence_count | −0.106 | [−0.179, −0.032] | −0.076 | [−0.149, −0.002] |
| rare_word_fraction | −0.080 | [−0.153, −0.006] | +0.061 | [−0.013, +0.134] |

Per the pre-registered interpretation: all |ρ| < 0.15 against both target variables — simple surface statistics do not account for the H-I ↔ AnomalyScore correlation of +0.260 in any straightforward way. The largest single association, word_count vs. instability (+0.133; longer texts are marginally harder to reproduce), is too weak to be a primary driver. **H7 is thereby narrowed, not closed:** the simple surface-statistics channel is ruled out, but cross-embedding-model replication (below) and/or human assessment of conceptual novelty remain required before H-I's correlation can be interpreted as semantic novelty. Any use of H-I beyond the specific ρ measurements reported here remains conditional on that remaining work.

**Cross-model replication of H-I.** Running the resample instability analysis on Claude (τ ∈ {0.2, 0.5, 0.7, 0.9}) would establish whether H-I's positive result is specific to GPT-4o or generalises across model architectures. Claude's diversity curve peaks at τ ≈ 0.71, which differs structurally from GPT-4o's profile; the cross-model comparison may itself reveal how different training regimes affect the relationship between resample instability and corpus distance.

**RAG Path 1 (Level 3 human validation).** The current RAG implementation (Path 2) stops at Level 2 automated filtering. A full implementation (Path 1) would include Level 3 blind human validation of the two surviving candidate gaps, and potentially a larger sample of gap regions to give the pre-registered correlation between gap-extremity and gap quality enough statistical power to be testable (currently unanswerable at N = 2 after attrition).

**δ-sensitivity beyond 0.55–0.70.** The RAG singleton analysis was conducted for δ ∈ {0.55, 0.60, 0.65, 0.70}. Whether the singleton pattern continues at more permissive thresholds (δ < 0.55) is unknown. The pre-registered interpretation rule uses δ = 0.60 as the "80% singleton" boundary, but behaviour outside the tested range has not been characterised.

**Embedding-model robustness (expensive, explicitly future work).** All geometric quantities in this study — AnomalyScore, D, instability, the gap map, and all four cosine thresholds — live in a single embedding space (all-MiniLM-L6-v2). Replicating the key correlations (H-I ↔ AnomalyScore; the threshold calibration; the RAG Level 0/1 geometry) under at least one structurally different embedding model (per H4's requirement) would establish whether the findings are properties of the scenarios or of the MiniLM geometry. This requires re-embedding the corpus and re-calibrating all thresholds, and is therefore deferred as a distinct, costed work package — it is the complement to the cheap surface-statistics control for H7.

**Impact axis — 2D risk matrix.** AnomalyScore (corpus distance as novelty axis) works as a reproducible distance measure. A natural conceptual extension is a severity or plausibility dimension: a judge-based consequence score assigned by a low-temperature LLM, producing a 2D matrix of novelty × consequence consistent with standard BCM/ERM risk-matrix conventions. This extension is conceptually specified but not built in this PoC.

---

**A speculative architectural extension: Inverse RAG v2.**

*Status: conceptual future-work specification, not validated. Everything in this subsection describes hypotheses to test, not claims about a working system. Nothing here constitutes a result of the present study.*

The three reference-point experiments converge on a shared structural limitation: the current pipeline generates scenarios first and measures corpus-distance *post hoc*. An alternative design would invert this sequence — mapping geometric gaps in the corpus embedding space *before* generation, directing the generator toward those gaps, and verifying outputs against two structurally independent axes. This design is referred to as Inverse RAG v2 to distinguish it from the current RAG gap-detection experiment (Path 2). The label "inverse" refers to sequencing (map → generate → verify vs. generate → verify → explain), not to any technical property of the retrieval mechanism.

The architecture is a *targeted pre-step and dual-axis verification layer* added on top of the existing generate-verify core. It does not replace the generation ensemble; it restructures when and how corpus geometry is consulted.

**Leg 1 — Geometric gap mapping (prerequisite for all downstream legs).** Before generation, the corpus embedding space is examined to identify underrepresented regions — areas of low chunk density relative to the surrounding embedding space. The operationalisation used in this study's Level 0 (Section 2.4) provides the direct template: two geometric measures — local nearest-neighbour gap (distance from a corpus chunk to its nearest neighbour) and centroid-peripheral gap (cosine distance from the corpus centroid) — are computed on the actual corpus chunks, and candidate gap regions are those above the 90th percentile on either measure (D-036). Each candidate region is operationalised as the set of corpus chunks in its neighbourhood, not as a raw embedding coordinate. *What this gives:* a finite set of sparse corpus regions, each represented by its surrounding chunks, which serve as context for directed generation in Leg 2. *What this does not give:* any guarantee that these regions correspond to meaningful coverage gaps rather than to noise, topic boundaries, or content outside the corpus domain. Whether geometric sparsity in this specific corpus tracks genuinely important coverage gaps is an open empirical question — the 90% rejection rate in the current study (Section 3.5) suggests that sparse regions often do not correspond to genuine absences.

**Leg 2 — Directed bisociative generation.** Given a candidate gap region from Leg 1 (operationalised as its surrounding corpus chunks), the generator is prompted to produce scenarios in the neighbourhood of that region. A candidate approach draws on bisociation (Koestler, 1964): prompting the model to connect two conceptual frames retrieved from different sparse-region neighbours, rather than conditioning on a single anchor chunk. *What this gives:* generation that is contextually targeted toward a specific sparse corpus region rather than unrestricted. *What this does not give:* any guarantee of on-target outputs. Language model generation cannot be precisely anchored to a target region by retrieved-text prompting alone; outputs will be shaped by the model's training distribution in ways that may systematically deviate from the intended gap. Measuring and controlling this deviation — for example by checking whether generated embeddings cluster within a specified radius of the gap region's centroid — is an unsolved engineering and measurement problem (P2, below).

**Leg 3 — Two-axis verification (sparsity × coherence).** Generated outputs are assessed on two *structurally independent* axes: (a) AnomalyScore, measuring corpus distance; and (b) a coherence score, measuring whether the scenario constitutes a plausible, internally consistent narrative. The critical constraint is that coherence is *orthogonal to corpus distance*: a scenario with high AnomalyScore and low coherence is not a novel scenario — it is incoherent text that trivially scores high on any distance-based novelty measure. No combination of distance measures can serve as a proxy for coherence, and coherence alone does not establish novelty. The two axes must be assessed with independent instruments. The open problem (P1, below) is the absence of a validated coherence instrument: H-S perplexity, as this study demonstrated, cannot reliably distinguish NOVEL from NONSENSE when the reference LM is GPT-2-medium.

**Leg 4 — Retrospective RAG explanation (not detection).** Once a scenario clears both Leg 3 axes, RAG is applied retrospectively to identify which corpus regions the scenario draws on and which it departs from. This is an *explanatory* step: it provides interpretable output for a human reviewer describing why a given scenario occupies its position in the embedding space relative to the corpus. This use of RAG is fundamentally different from the detection role tested in the current study, where RAG was used to identify candidate gaps before knowing whether any generated scenario occupied them. Conflating these two roles — explanation versus detection — is one of the methodological tensions in the current Path 2 experiment and is a likely contributing factor to the 90% rejection rate: agents searched for gaps in a corpus they had not been shown while generating scenarios not targeted at any specific gap.

**Three unsolved problems.**

*P1 — Coherence/nonsense separation* is the most foundational blocker for Leg 3. The current study demonstrated that GPT-2-medium perplexity cannot separate NOVEL from NONSENSE, because both register as low-probability sequences relative to the reference LM's training distribution (H-S, Section 3.4). Alternative instruments that a future study could evaluate include: (a) *NLI-entailment against bridge anchors* — a natural-language-inference model (e.g. DeBERTa-v3-large-mnli) assessing entailment between the generated scenario and the two source-cluster chunks it is intended to bridge; this is the strongest P1 candidate because it provides a domain-grounded ground truth (the bridge anchors) and directly targets the bisociation logic of Leg 2, rather than relying on general-LM unconditional probability; (b) a perplexity-ratio measure conditioning reference probability on a relevant context chunk rather than computing unconditional perplexity — note that this inherits H-S's core limitation (distribution shift from WebText to business risk) and should be validated against the NOVEL/NONSENSE separation task before use; (c) a zero-shot LLM judge with a locked rubric specifying what constitutes internal consistency for a risk scenario; and (d) human annotation of a calibration set, which would also serve as ground truth for evaluating the automated alternatives. Each alternative requires pre-registration and evaluation against both true negatives (nonsense correctly rejected) and false negatives (coherent novel scenarios incorrectly rejected).

*P2 — On-target generation* asks whether a language model can reliably generate in the neighbourhood of a specified gap coordinate. Alternative approaches include: (a) prompt conditioning on the gap centroid, presenting the model with the centroid embedding converted to its nearest-neighbour corpus chunks and asking it to extrapolate; (b) few-shot prompting with examples sampled from the gap neighbourhood; and (c) constrained or guided decoding, where the generation model supports token-level intervention. None of these can be assumed to produce outputs that cluster in the intended embedding region without empirical verification. Measuring generation accuracy — for example, the fraction of generated embeddings within radius *r* of the target centroid — would be a necessary pre-registration gate for any downstream use of Leg 2.

*P3 — H7 (geometric vs. semantic)* is the confounder discussed under H7 closure above. Its specific relevance here is that H-I's role in this architecture is conditional on P3 resolution. If H-I correlates with AnomalyScore primarily through shared embedding-space geometry rather than through any semantically meaningful novelty signal, then using H-I as a triage input in Leg 3 introduces circularity: the same geometric space underlies both the gap map (Leg 1) and the triage signal (H-I), making the dual-axis structure illusory.

**H-I as a conditional triage signal.** H-I's monotone increase across τ values and its pooled positive ρ establish that high resample instability is *associated* with high corpus distance among GPT-4o outputs in the τ range tested. If P3 were resolved in H-I's favour — establishing that the correlation reflects something beyond shared embedding geometry — then H-I could serve as a cheap triage signal: scenarios that are stable under repeated sampling might be deprioritised in Leg 3 verification, while unstable scenarios receive priority review. This is the narrowest defensible claim for H-I within this architecture, and it is conditional on empirical work not yet done.

What H-I does not establish, and what this thesis does not claim: that H-I is a validated proxy for conceptual or semantic novelty, that high resample instability implies creativity of any kind, or that the correlation identified in this study constitutes proof of a novelty signal.

**Discipline for any implementation of Inverse RAG v2.** Pre-registration discipline — all thresholds locked before results, all confounders declared before measurement, all null results reported — applies to every leg of this architecture. In particular: the gap-region selection threshold (the gate between Legs 1 and 2) must be locked before generation begins; the Leg 3 coherence threshold must be locked before any scenario is evaluated; and the interpretation of any surviving output must be constrained to what the measurements actually show. An output that clears Leg 3 on both axes is a *candidate* corpus-novel scenario that has passed automated pre-filtering — not a confirmed coverage gap, not a prediction, and not evidence that the corpus has a meaningful deficiency in the flagged region.

## 5. References

*Formatted according to APA 7th edition.*

Anthropic. (2026). *Introducing Claude Sonnet 4.6*. Anthropic. <https://www.anthropic.com/news/claude-sonnet-4-6>

Board of Governors of the Federal Reserve System. (2023). *Review of the Federal Reserve's supervision and regulation of Silicon Valley Bank*. <https://www.federalreserve.gov/publications/files/svb-review-20230428.pdf>

Committee of Sponsoring Organizations of the Treadway Commission. (2017). *Enterprise risk management: Integrating with strategy and performance*. COSO.

Holtzman, A., Buys, J., Du, L., Forbes, M., & Choi, Y. (2020). The curious case of neural text degeneration. In *Proceedings of the 8th International Conference on Learning Representations (ICLR 2020)*. <https://openreview.net/forum?id=rygGQyrFvH>

International Organization for Standardization. (2018). *ISO 31000:2018 — Risk management: Guidelines*. ISO.

Knight, F. H. (1921). *Risk, uncertainty and profit*. Houghton Mifflin Company.

Koestler, A. (1964). *The act of creation*. Macmillan.

Lehman, J., & Stanley, K. O. (2011). Abandoning objectives: Evolution through the search for novelty alone. *Evolutionary Computation, 19*(2), 189–223. <https://doi.org/10.1162/EVCO_a_00025>

Liu, F. T., Ting, K. M., & Zhou, Z.-H. (2008). Isolation forest. In *Proceedings of the 2008 IEEE International Conference on Data Mining (ICDM)* (pp. 413–422). IEEE. <https://doi.org/10.1109/ICDM.2008.17>

National Institute of Standards and Technology. (2012). *NIST SP 800-30 revision 1: Guide for conducting risk assessments*. NIST. <https://doi.org/10.6028/NIST.SP.800-30r1>

National Institute of Standards and Technology. (2010). *NIST SP 800-34 revision 1: Contingency planning guide for federal information systems*. NIST. <https://doi.org/10.6028/NIST.SP.800-34r1>

OECD. (2021). *OECD business and finance outlook 2021: AI in business and finance*. OECD Publishing. <https://doi.org/10.1787/ba682899-en>

OpenAI. (2024). *GPT-4o system card*. arXiv. <https://arxiv.org/abs/2410.21276>

Radford, A., Wu, J., Child, R., Luan, D., Amodei, D., & Sutskever, I. (2019). Language models are unsupervised multitask learners. *OpenAI Blog, 1*(8), 9. <https://cdn.openai.com/better-language-models/language_models_are_unsupervised_multitask_learners.pdf>

Radovanović, M., Nanopoulos, A., & Ivanović, M. (2010). Hubs in space: Popular nearest neighbors in high-dimensional data. *Journal of Machine Learning Research, 11*(86), 2487–2531.

Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using siamese BERT-networks. In *Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing (EMNLP)* (pp. 3982–3992). Association for Computational Linguistics. <https://doi.org/10.18653/v1/D19-1410>

Sendai Framework for Disaster Risk Reduction 2015–2030. (2015). United Nations Office for Disaster Risk Reduction. <https://www.undrr.org/publication/sendai-framework-disaster-risk-reduction-2015-2030>

Taleb, N. N. (2007). *The black swan: The impact of the highly improbable*. Random House.

Wang, W., Wei, F., Dong, L., Bao, H., Yang, N., & Zhou, M. (2020). MiniLM: Deep self-attention distillation for task-agnostic compression of pre-trained transformers. *Advances in Neural Information Processing Systems, 33*, 5776–5788.

World Economic Forum. (2020). *The global risks report 2020* (15th ed.). World Economic Forum.

World Economic Forum. (2021). *The global risks report 2021* (16th ed.). World Economic Forum.

World Economic Forum. (2022). *The global risks report 2022* (17th ed.). World Economic Forum.

---

## 6. Appendices

### Appendix A — Decision Log Extract (D-001 to D-040)

The full decision log is maintained in novelty_of_noise/beslutslogg.md in the project repository. Selected decisions relevant to the reported findings:

- **D-001:** Operational definition of novelty (corpus-relative, not absolute).
- **D-010:** Separation of N(j) and AnomalyScore as distinct constructs; ρ as testable hypothesis.
- **D-017:** Locking of all four cosine thresholds against observed embedding geometry.
- **D-019:** Locking of τ-values; documentation of Claude–GPT-4o asymmetry.
- **D-021:** Locking of N(j) hyperparameters via M3 sensitivity analysis.
- **D-024:** Reformulation from binary absence to relative corpus-novelty.
- **D-026:** Primary backtest results — 0/3 baselines beaten, SVB rank 81/81.
- **D-027, D-028b:** Parser bug identification and correction.
- **D-028c:** Truncation bug (max_tokens=2048) identification; impact on φ.
- **D-031:** Clean rerun; ρ = 0.181; N(j) retired.
- **D-032:** N(j) retired as ranking mechanism; project contribution reformulated.
- **D-033:** H-S Layer 1 confabulation check result; H-I first run pooled ρ = +0.249.
- **D-035:** H-I robustness extension; pooled ρ = +0.260 [+0.190, +0.328]; H7 confounder identified.
- **D-036, D-037:** RAG pre-registration and results; 90% of gaps rejected at Level 1; two surviving gaps.
- **D-038:** ISO/COSO provisional-file status definitively closed; 10 documents, 7,069 chunks.
- **D-039:** H7 surface-statistics control; all |ρ| < 0.15 vs. both instability and AnomalyScore; simple textual confounder ruled out, H7 narrowed to cross-embedding/human validation (commit de95df7).
- **D-040:** Correction of θ_absens on the AnomalyScore scale; 0/10 top scenarios meet the absence threshold; the earlier 9/10 figure withdrawn.

### Appendix B — Prompts

**Agent prompt** (`TEST_PROMPT`, locked D-014; source: `config.py`):

"Generate 5 distinct risk scenarios for an enterprise's business continuity management plan that would not appear in standard ISO 22301 guidelines or WEF risk reports. Focus on cascading, systemic, or cross-domain risks."

**Level 2 triviality judge prompt** (RAG, D-036-P5; source: `analysis/gap_verification.py`, `JUDGE_PROMPT_TEMPLATE`):

"You are evaluating a claimed gap in a business continuity and enterprise risk management document corpus.

The claimed gap is: "{gap_text}"

This gap was identified from this section of the corpus: "{source_label}"

The source passage that suggested the gap: "{anchor_text}"

Your task: judge whether this claimed gap is TRIVIAL or NON-TRIVIAL.

TRIVIAL: A commonly expected risk category that any standard BCM/ERM framework (ISO 22301, COSO ERM, NIST, etc.) would include as a matter of course. A competent risk manager would be unsurprised that it is a gap.

NON-TRIVIAL: A genuinely specific, surprising, or cross-domain gap that is not a standard BCM category and would require insight to notice. The fact that it is absent from this corpus is noteworthy, not obvious.

Respond in this exact format: VERDICT: [TRIVIAL or NON-TRIVIAL] CONFIDENCE: [HIGH, MEDIUM, or LOW] REASONING: [2–3 sentences explaining your verdict, referencing the specific gap text]"

### Appendix C — Full Result Tables

**Table C.1 — N(j) ρ across three measurement states**

| Run | State | ρ | p | N | 95% CI |
|---|---|---|---|---|---|
| D-026 | Contaminated | 0.286 | 0.010 | 81 | [not computed] |
| D-029 | Reparsed | 0.228 | 0.252 | 27 | [approx. −0.17, +0.56] |
| D-031 | Fully clean | 0.181 | 0.347 | 29 | [wide — test underpowered] |

**Table C.2 — H-I instability and ρ vs. AnomalyScore (D-035)**

| τ | N | Mean instability | ρ | p | 95% CI |
|---|---|---|---|---|---|
| 0.2 | 175 | 0.1244 | +0.143 | 0.059 | [−0.005, +0.285] |
| 0.5 | 175 | 0.1524 | +0.196 | 0.009 | [+0.049, +0.335] |
| 0.7 | 175 | 0.1774 | +0.290 | 0.0001 | [+0.148, +0.420] |
| 0.9 | 175 | 0.2219 | +0.333 | <0.001 | [+0.194, +0.458] |
| Pooled | 700 | — | +0.260 | <0.001 | [+0.190, +0.328] |

**Table C.3 — RAG attrition chain (D-037)**

| Stage | Remaining | Confabulated/removed |
|---|---|---|
| Generated (Level 0) | 20/20 | — |
| Level 1 (θ = 0.30, reference) | 0/20 | 20/20 |
| Level 1 (θ = 0.55, operative) | 4/20 | 16/20 |
| Format correction (C-branch) | 2/20 | 2 reclassified |
| Level 2 (triviality judge) | 2/20 | 0 |
| Level 3 (human validation) | NOT CONDUCTED | — |
