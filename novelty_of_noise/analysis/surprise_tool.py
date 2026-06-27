# Building surprise_tool.py:
# Instrumentet för V2 (H-S) i D-030 — per-scenario-perplexitet via en lokal
# kausal LM (GPT-2-medium primär; TinyLlama-1.1B-base fallback). Varje scenario
# poängsätts som ett FRISTÅENDE yttrande utan föregående kontext (medvetet designval;
# de första tokens får artificiellt hög PPL — se längd-confounder-diagnos i
# novelty_tools_analysis.py). Instrumentet är oberoende av generator-modellerna
# (Claude + GPT-4o) för att undvika cirkularitet (D-030 §6).

import logging
import math
from dataclasses import dataclass

import torch

logger = logging.getLogger(__name__)

# Max tokens vi skickar till modellen — GPT-2:s positionsgräns är 1024.
# Scenarier på ~300 ord ≈ 400 tokens, så trunkering är sällsynt men möjlig.
_GPT2_MAX_TOKENS = 1024


@dataclass
class SurpriseScore:
    """Per-text surprise measurement."""

    text: str
    n_tokens: int          # Antal tokens i texten (efter eventuell trunkering)
    surprise: float        # Mean NLL per token = log(perplexity)
    perplexity: float      # exp(surprise)
    truncated: bool        # True om texten trunkerades till modellens max context


class SurpriseTool:
    """
    Lokal kausal LM för per-scenario-perplexitetsberäkning (V2, H-S, D-030).

    RESEARCH NOTE: PPL beräknas på scenariot som fristående yttrande (ingen kontext).
    Modellen är icke-RLHF-justerad (kausal bas-LM) för att ge rena per-token-sannolikheter
    utan alignment-justeringar. Domänshift (WebText → affärsrisk) är en dokumenterad
    confounder — diagnostiseras via längd-korrelation i novelty_tools_analysis.py.
    """

    def __init__(self, model_name: str = "gpt2-medium", revision: str = "main") -> None:
        """
        Args:
            model_name: HuggingFace model ID. Default: "gpt2-medium".
            revision:   Branch/tag/commit-hash för reproducerbarhet.
        """
        from transformers import AutoModelForCausalLM, AutoTokenizer  # lazy import

        logger.info("SurpriseTool: loading %s (revision=%s) ...", model_name, revision)
        self._tokenizer = AutoTokenizer.from_pretrained(model_name, revision=revision)
        self._model = AutoModelForCausalLM.from_pretrained(
            model_name, revision=revision
        )
        self._model.eval()
        self._model_name = model_name
        # Sätt max_position_embeddings om modellen anger det (GPT-2: 1024)
        self._max_tokens: int = getattr(
            self._model.config, "max_position_embeddings", _GPT2_MAX_TOKENS
        )
        logger.info(
            "SurpriseTool: loaded %s — max_tokens=%d", model_name, self._max_tokens
        )

    def score_texts(self, texts: list[str]) -> list[SurpriseScore]:
        """
        Beräkna per-scenario-perplexitet för en lista av textsträngar.

        Varje text poängsätts oberoende (inget gemensamt kontext-fönster).
        Texts som överstiger modellens max_position_embeddings trunkeras;
        trunkering flaggas i SurpriseScore.truncated.

        Args:
            texts: Lista av scenario-strängar (från _parse_scenarios).

        Returns:
            Lista av SurpriseScore, en per input-text.
        """
        results = []
        for text in texts:
            score = self._score_one(text)
            results.append(score)
        return results

    def _score_one(self, text: str) -> SurpriseScore:
        enc = self._tokenizer(text, return_tensors="pt")
        input_ids: torch.Tensor = enc["input_ids"]
        n_raw = input_ids.shape[1]

        truncated = False
        if n_raw > self._max_tokens:
            input_ids = input_ids[:, : self._max_tokens]
            truncated = True
            logger.debug(
                "SurpriseTool: truncated %d → %d tokens", n_raw, self._max_tokens
            )

        n_tokens = input_ids.shape[1]
        with torch.no_grad():
            outputs = self._model(input_ids, labels=input_ids)

        # outputs.loss = cross-entropy mean per token (log-perplexitet)
        surprise = float(outputs.loss.item())
        perplexity = math.exp(surprise)

        return SurpriseScore(
            text=text,
            n_tokens=n_tokens,
            surprise=surprise,
            perplexity=perplexity,
            truncated=truncated,
        )
