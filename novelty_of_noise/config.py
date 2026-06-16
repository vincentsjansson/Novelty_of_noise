# RESEARCH NOTE: Centraliserar alla tunbara parametrar. Hyperparameter sensitivity
# analysis (M3) körs genom att ändra denna fil. En prompt, en källa (D-014).

# PROVISIONAL — låses efter Modul 6 kalibrering (D-002, D-016)
TEMPERATURE_COHORTS = {
    "auditors":     {"tau": 0.2,  "weight": 0.50, "fraction": 0.25},
    "innovators":   {"tau": 0.7,  "weight": 0.35, "fraction": 0.50},
    "chaos_pilots": {"tau": 1.3,  "weight": 0.15, "fraction": 0.25},
}
# RESEARCH NOTE: tau-värden är PROVISIONAL tills Modul 6 producerat per-steg-entropi
# (top_logprobs, GPT-4o) och D(tau)-kurvan (båda modellerna). D(tau) är primärt
# underlag för tau-låset. W2-A. D-002/D-016.

TAU_SWEEP = [0.1, 0.3, 0.5, 0.7, 0.9, 1.1, 1.3, 1.5, 1.7, 2.0]
ENTROPY_SAMPLES_PER_TAU = 50
TOP_LOGPROBS_K = 20  # Antal kandidater per position för per-steg-entropi (D-016)

# Hyperparametrar — ALLA är PROVISIONAL tills M3 sensitivity analysis (D-011)
ALPHA = 5.0      # logistisk branthet i sigma(alpha*phi - beta)
BETA = 0.5       # logistisk tröskelposition
# RESEARCH NOTE: EPSILON är explicit Laplace-shrinkage i phi-nämnaren — INTE bara
# division-by-zero-skydd. Kalibreras mot data i M3. D-011.
EPSILON = 0.05
K_SHRINKAGE = 3  # shrinkage-konstant i N(j)-nämnaren: c_total/(c_total + K_SHRINKAGE)
COUNT_FLOOR = 2  # scenarier med c_total < COUNT_FLOOR flaggas som "single-agent, ofiltrerat"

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

RAW_OUTPUT_DIR  = "data/raw/"
EMBEDDINGS_DIR  = "data/embeddings/"
RESULTS_DIR     = "data/results/"
CORPUS_DIR      = "data/corpus/"
