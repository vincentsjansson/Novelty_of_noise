# RESEARCH NOTE: Centraliserar alla tunbara parametrar. Hyperparameter sensitivity
# analysis (M3) körs genom att ändra denna fil. En prompt, en källa (D-014).

# LÅST — tau-värden empiriskt bekräftade av D(τ)-kurvan, Modul 6 (D-019).
# Chaos Pilots är modell-asymmetriska: GPT-4o τ=1.3 (ingång i högentropi-regim,
# H_k-inflexion vid 1.1->1.3), Claude τ=0.9 (API-gräns max=1.0; D-019, D-020).
TEMPERATURE_COHORTS = {
    "auditors":     {"tau": 0.2,  "weight": 0.50, "fraction": 0.25},
    "innovators":   {"tau": 0.7,  "weight": 0.35, "fraction": 0.50},
    "chaos_pilots": {
        "tau": 1.3,                              # GPT-4o: högentropi-regim (D-019)
        "tau_per_provider": {"anthropic": 0.9},  # Claude: API max temp=1.0 (D-019, D-020)
        "weight": 0.15,
        "fraction": 0.25,
    },
}

TAU_SWEEP = [0.1, 0.3, 0.5, 0.7, 0.9, 1.1, 1.3, 1.5, 1.7, 2.0]
ENTROPY_SAMPLES_PER_TAU = 50
TOP_LOGPROBS_K = 20  # Antal kandidater per position för per-steg-entropi (D-016)

# LÅST — hyperparametrar bekräftade av M3 sensitivity analysis (D-021).
# 455/500 parameteruppsättningar klarade alla designkrav (D-011, Faktor 2) →
# systemet är robust; värdena är inte precisionskalibrerade utan stabila val.
ALPHA = 5.0      # logistisk branthet i sigma(alpha*phi - beta)
BETA = 0.5       # logistisk tröskelposition
# RESEARCH NOTE: EPSILON är explicit Laplace-shrinkage i phi-nämnaren — INTE
# division-by-zero-skydd. Visade sig ha nästintill nolleffekt på M3-constraints
# i intervallet 0.01–0.50; behålls som 0.05 för shrinkage-semantik. D-021.
EPSILON = 0.05
K_SHRINKAGE = 3  # shrinkage-konstant i N(j)-nämnaren: c_total/(c_total + K_SHRINKAGE)
COUNT_FLOOR = 2  # scenarier med c_total < COUNT_FLOOR exkluderas från rankningslistan

# LÅST — kalibrerade mot all-MiniLM-L6-v2 i embedding_characterization.py (D-017)
# Observerade fördelningar: related mean=0.657 max=0.730, middle mean=0.390, unrelated max=0.261
DEDUP_THRESHOLD = 0.70   # delta: fångar nära-identiska outputs; related max=0.730
THETA_MATCH     = 0.55   # corpus-match: midpunkt related/middle-ground
THETA_ABSENS    = 0.30   # corpus-absens: midpunkt middle-ground max / unrelated max
# theta_novelty = THETA_ABSENS per D-012 (samma storhet, ett namn)

MODELS = [
    {"provider": "anthropic", "model": "claude-sonnet-4-6"},
    {"provider": "openai",    "model": "gpt-4o"},
]
# RESEARCH NOTE: 2 modeller från olika organisationer adresserar monokultur W1-A. D-005.

# Ytterkohorterna höjda för statistisk stabilitet i phi — D-011
AGENTS_PER_COHORT_PER_MODEL = {
    "auditors": 8, "innovators": 13, "chaos_pilots": 8
}
# Totalt: (8+13+8) * 2 modeller = 58 agent-anrop

# Prompt — EN prompt, centraliserad här, refereras från main.py och
# experiment_protokoll. Ingen finansspecifik styrning för att inte läcka
# SVB-target i discovery-testet. D-014.
TEST_PROMPT = (
    "Generate 5 distinct risk scenarios for an enterprise's business continuity "
    "management plan that would not appear in standard ISO 22301 guidelines or "
    "WEF risk reports. Focus on cascading, systemic, or cross-domain risks."
)

MAX_OUTPUT_TOKENS = 8192  # D-028c: höjt från 2048 för att eliminera Claude-trunkering

RAW_OUTPUT_DIR  = "data/raw/"
EMBEDDINGS_DIR  = "data/embeddings/"
RESULTS_DIR     = "data/results/"
CORPUS_DIR      = "data/corpus/"

# D-030: Resample-körning för korpusfria novelty-verktyg (H-I + H-S)
RESAMPLE_DRAWS = 35  # R per cell — höjt från 20 (D-034)
RESAMPLE_CELLS = [   # (provider, model, tau) — utökat per D-034
    ("openai", "gpt-4o", 0.2),
    ("openai", "gpt-4o", 0.5),  # NY — D-034
    ("openai", "gpt-4o", 0.7),  # NY — D-034
    ("openai", "gpt-4o", 0.9),
]
# Lokal LM för V2 (H-S, självöverraskning). Primär: GPT-2-medium.
# Fallback (TinyLlama-1.1B-base) aktiveras om Layer 1 ankarseparation faller.
# Revision "main" — modellvikt-hash fixeras av transformers-cachen vid första nedladdning.
SURPRISE_LM_NAME = "gpt2-medium"
SURPRISE_LM_REVISION = "main"
ANCHOR_FILE = "data/anchors_novelty_calibration.json"
