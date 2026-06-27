# RESEARCH NOTE: Adresserar W1 (monokultur) via heterogena basmodeller (Anthropic +
# OpenAI, D-005). top_logprobs aktiveras per-anrop för GPT-4o — krävs för
# per-steg-entropiberäkning (trunkerad topp-K-approximation) i Modul 6 (D-016).
# Anthropic exponerar inte top_logprobs via sitt API — returnerar null.

import asyncio
import json
import logging
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import anthropic as _anthropic
import openai as _openai
from dotenv import load_dotenv

from config import TEMPERATURE_COHORTS, MODELS, TOP_LOGPROBS_K, MAX_OUTPUT_TOKENS

load_dotenv()

logger = logging.getLogger(__name__)


@dataclass
class TemperatureCohort:
    """One temperature cohort: a named group of agents sharing tau, weight, and model."""

    name: str
    tau: float
    weight: float
    model_provider: str  # "anthropic" | "openai"
    model_name: str


def build_cohorts_from_config() -> list[TemperatureCohort]:
    """
    Instantiate all TemperatureCohort objects from config.TEMPERATURE_COHORTS
    × config.MODELS. Produces one cohort instance per (cohort_name, model) pair.

    Returns:
        List of TemperatureCohort covering the full ensemble configuration.
    """
    cohorts = []
    for cohort_name, cohort_cfg in TEMPERATURE_COHORTS.items():
        for model_cfg in MODELS:
            provider = model_cfg["provider"]
            # tau_per_provider overrides the global tau for asymmetric cohorts (D-019)
            tau = cohort_cfg.get("tau_per_provider", {}).get(provider) or cohort_cfg["tau"]
            cohorts.append(
                TemperatureCohort(
                    name=cohort_name,
                    tau=tau,
                    weight=cohort_cfg["weight"],
                    model_provider=provider,
                    model_name=model_cfg["model"],
                )
            )
    return cohorts


class AgentRunner:
    """
    Orchestrates async API calls across temperature cohorts and model providers.

    Responsibilities:
    - Route calls to the correct provider (W1-A, D-005)
    - Enforce concurrency ceiling via asyncio.Semaphore
    - Retry with exponential backoff (max 3 attempts)
    - Optionally collect per-position top_logprobs for Modul 6 (D-016)
    """

    def __init__(self, max_concurrent: int = 10) -> None:
        """
        Args:
            max_concurrent: Maximum simultaneous in-flight API requests.
        """
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._anthropic = _anthropic.AsyncAnthropic()
        self._openai = _openai.AsyncOpenAI()

    async def run_single(
        self,
        prompt: str,
        cohort: TemperatureCohort,
        agent_id: str,
        prompt_id: str = "bcm_001",
        return_top_logprobs: bool = False,
    ) -> dict:
        """
        Execute one API call with concurrency control and retry.

        Args:
            prompt: User prompt text (should come from config.TEST_PROMPT, D-014).
            cohort: Cohort configuration (provider, model, tau).
            agent_id: Unique label, e.g. "auditors_0_anthropic".
            prompt_id: Identifies which prompt was used; logged in output (D-014).
            return_top_logprobs: When True and provider is OpenAI, attach
                per-position top_logprobs in result (D-016). Silently ignored
                for Anthropic (not exposed by that API).

        Returns:
            Dict matching the output JSON schema.
        """
        async with self._semaphore:
            return await self._call_with_retry(
                prompt, cohort, agent_id, prompt_id, return_top_logprobs
            )

    async def _call_with_retry(
        self,
        prompt: str,
        cohort: TemperatureCohort,
        agent_id: str,
        prompt_id: str,
        return_top_logprobs: bool,
        max_attempts: int = 3,
    ) -> dict:
        last_exc: Optional[Exception] = None
        for attempt in range(max_attempts):
            try:
                return await self._call_api(
                    prompt, cohort, agent_id, prompt_id, return_top_logprobs
                )
            except Exception as exc:
                last_exc = exc
                if attempt < max_attempts - 1:
                    delay = 2 ** attempt
                    logger.warning(
                        "agent_id=%s attempt=%d/%d failed (%s) — retry in %ds",
                        agent_id, attempt + 1, max_attempts, exc, delay,
                    )
                    await asyncio.sleep(delay)
        raise RuntimeError(
            f"All {max_attempts} attempts failed for {agent_id}"
        ) from last_exc

    async def _call_api(
        self,
        prompt: str,
        cohort: TemperatureCohort,
        agent_id: str,
        prompt_id: str,
        return_top_logprobs: bool,
    ) -> dict:
        t0 = time.monotonic()
        timestamp = datetime.now(timezone.utc).isoformat()

        if cohort.model_provider == "anthropic":
            raw_output, token_count, top_lp, stop_reason = await self._call_anthropic(prompt, cohort)
        elif cohort.model_provider == "openai":
            raw_output, token_count, top_lp, stop_reason = await self._call_openai(
                prompt, cohort, return_top_logprobs
            )
        else:
            raise ValueError(f"Unknown provider: {cohort.model_provider!r}")

        latency_ms = int((time.monotonic() - t0) * 1000)

        return {
            "agent_id":     agent_id,
            "model":        cohort.model_name,
            "provider":     cohort.model_provider,
            "cohort":       cohort.name,
            "tau":          cohort.tau,
            "prompt_id":    prompt_id,
            "timestamp":    timestamp,
            "raw_output":   raw_output,
            "scenarios":    _parse_scenarios(raw_output, cohort.model_provider),
            "top_logprobs": top_lp,
            "token_count":  token_count,
            "stop_reason":  stop_reason,
            "latency_ms":   latency_ms,
        }

    async def _call_anthropic(
        self, prompt: str, cohort: TemperatureCohort
    ) -> tuple[str, int, None, str]:
        """Anthropic does not expose top_logprobs — always returns None."""
        msg = await self._anthropic.messages.create(
            model=cohort.model_name,
            max_tokens=MAX_OUTPUT_TOKENS,
            temperature=cohort.tau,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = msg.content[0].text
        tokens = msg.usage.input_tokens + msg.usage.output_tokens
        stop_reason = msg.stop_reason or "unknown"
        return raw, tokens, None, stop_reason

    async def _call_openai(
        self,
        prompt: str,
        cohort: TemperatureCohort,
        return_top_logprobs: bool,
    ) -> tuple[str, int, Optional[list]]:
        """
        OpenAI call with optional per-position top_logprobs.

        When return_top_logprobs=True, attaches a list-of-lists structure:
        one inner list per output token, each containing up to TOP_LOGPROBS_K
        {token, logprob} dicts. Caller renormalises within top-K before computing
        the truncated per-step entropy H_k(tau). Full Shannon entropy is not
        accessible via the OpenAI API (D-016).
        """
        kwargs: dict = {
            "model": cohort.model_name,
            "max_tokens": MAX_OUTPUT_TOKENS,
            "temperature": cohort.tau,
            "messages": [{"role": "user", "content": prompt}],
        }
        if return_top_logprobs:
            # RESEARCH NOTE: top_logprobs gives truncated top-K per-position
            # distribution. Renormalize p̃ within top-K before computing H_k. D-016.
            kwargs["logprobs"] = True
            kwargs["top_logprobs"] = TOP_LOGPROBS_K

        resp = await self._openai.chat.completions.create(**kwargs)
        raw = resp.choices[0].message.content or ""
        tokens = resp.usage.total_tokens
        stop_reason = resp.choices[0].finish_reason or "unknown"

        top_lp = None
        if return_top_logprobs and resp.choices[0].logprobs:
            top_lp = [
                [{"token": t.token, "logprob": t.logprob}
                 for t in pos.top_logprobs]
                for pos in resp.choices[0].logprobs.content
            ]

        return raw, tokens, top_lp, stop_reason

    async def run_ensemble(
        self,
        prompt: str,
        cohorts: list[TemperatureCohort],
        agents_per_cohort: dict[str, int],
        prompt_id: str = "bcm_001",
        return_top_logprobs: bool = False,
    ) -> list[dict]:
        """
        Run all agents across all cohorts concurrently.

        Fires one task per (cohort, agent_index) pair and collects results via
        asyncio.gather. Failed individual calls are logged and excluded from output
        rather than aborting the whole ensemble.

        Args:
            prompt: config.TEST_PROMPT — one source of truth (D-014).
            cohorts: All TemperatureCohort instances (one per cohort × model combo).
            agents_per_cohort: Maps cohort name → number of calls per cohort per model.
            prompt_id: Logged in each result record.
            return_top_logprobs: Typically True only for Modul 6 entropy calibration.

        Returns:
            List of result dicts. Failed calls are excluded; count is logged.
        """
        tasks = []
        for cohort in cohorts:
            n = agents_per_cohort.get(cohort.name, 1)
            for i in range(n):
                agent_id = f"{cohort.name}_{i}_{cohort.model_provider}"
                tasks.append(
                    self.run_single(
                        prompt, cohort, agent_id, prompt_id, return_top_logprobs
                    )
                )

        raw_results = await asyncio.gather(*tasks, return_exceptions=True)

        output = []
        for r in raw_results:
            if isinstance(r, Exception):
                logger.error("Agent call failed and was dropped: %s", r)
            else:
                output.append(r)

        logger.info(
            "Ensemble complete: %d/%d calls succeeded", len(output), len(tasks)
        )
        return output

    def save_results(self, results: list[dict], output_path: str) -> None:
        """Write results list to JSON at output_path. Creates parent dirs if needed."""
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        logger.info("Saved %d results → %s", len(results), output_path)


def _split_by_section_headers(raw: str) -> list[str]:
    """
    Fix D-027 Alt A: split on '## Scenario N' markers (Anthropic/Claude format).
    Returns empty list if no such markers found — caller falls through to next method.
    Each returned string begins with its '## Scenario N' header and includes
    the full body (Core Mechanism, Cascade Pathway, BCM Response, etc.).
    """
    if not re.search(r"## Scenario\s+\d+", raw):
        return []
    # Lookahead split keeps the '## Scenario N' header as the start of each part.
    parts = re.split(r"\n(?=## Scenario\s+\d+)", raw.strip())
    results = []
    for i, p in enumerate(parts):
        p = p.strip()
        if not p:
            continue
        # Drop any text before the first ## Scenario header (pre-list preamble)
        if i == 0 and not re.match(r"^## Scenario\s+\d+", p):
            continue
        results.append(p)
    return results


def _split_by_numbered_list(raw: str) -> list[str]:
    """
    Split on numbered list markers: "1. ", "1) ", "**1.**" styles.
    Fix D-028b: text before the first '1.' marker is always dropped as preamble
    regardless of word count — positional, not length-based filtering.
    Returns empty list if no numbered markers found — caller falls through.
    """
    MARKER = r"\*{0,2}\d+[.)]\*{0,2}\s+"
    parts = re.split(r"\n\s*" + MARKER, raw.strip())
    if len(parts) <= 1:
        return []
    cleaned = []
    for i, p in enumerate(parts):
        p = p.strip()
        if not p:
            continue
        if i == 0:
            is_numbered_start = bool(re.match(r"^\*{0,2}\d+[.)]\*{0,2}\s+", p))
            if not is_numbered_start:
                continue  # Fix D-028b: always drop pre-list preamble
            p = re.sub(r"^\*{0,2}\d+[.)]\*{0,2}\s+", "", p).strip()
            if not p:
                continue
        cleaned.append(p)
    return cleaned if cleaned else [p.strip() for p in parts[1:] if p.strip()]


def _parse_scenarios(raw_output: str, provider: str = "unknown") -> list[str]:
    """
    Extract individual scenario strings from free-form model output.

    Priority order:
    1. ## Scenario N: section markers — Anthropic/Claude format (Fix D-027 Alt A)
    2. Numbered list markers — "1. ", "1) ", "**1.**" styles (Fix D-028b: preamble
       always dropped unconditionally, not only when short)
    3. Double-newline paragraph separation
    4. Fallback: entire output as a single scenario
    """
    # Fix D-027 Alt A: Anthropic agents use ## Scenario N: section markers.
    # Also try for any provider whose output happens to use this format.
    if provider == "anthropic" or re.search(r"## Scenario\s+\d+", raw_output):
        results = _split_by_section_headers(raw_output)
        if results:
            return results

    # Numbered list (primary path for GPT-4o). Fix D-028b included.
    results = _split_by_numbered_list(raw_output)
    if results:
        return results

    # Fallback: double-newline paragraph split
    parts = [p.strip() for p in raw_output.split("\n\n") if p.strip()]
    return parts if parts else [raw_output.strip()]
