# Building instability_tool.py:
# Instrumentet för V1 (H-I) i D-030 — cross-draw resample-instabilitet.
# Mäter hur sällan ett scenario återskapas när samma prompt körs om R gånger.
# Hög instabilitet → scenarier på tunt territorium (modellen improviserar).
# Instabilitet beräknas per cell (τ separat) för Layer 1-monotonicitetskontroll
# och poolat för Layer 2. Återanvänder Embedder + diversity._l2_normalize.
#
# RESEARCH NOTE: Instabilitet är besläktat med (1−P) i N(j)-formeln.
# Om V1 faller av samma skäl som N(j) är det konvergerande evidens (D-030 §1.3).

import logging
from dataclasses import dataclass, field

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from analysis.diversity import _l2_normalize
from processing.embedder import Embedder

logger = logging.getLogger(__name__)


@dataclass
class ScenarioInstability:
    """Instabilitetsmätning för ett scenario."""

    text: str           # Kanonisk text (en av de R exemplen för detta scenario)
    draw_index: int     # Vilken draw (0..R-1) detta exemplar kom ifrån
    cell_tau: float     # τ-värde för cellen
    instability: float  # 1 − max cosine(e_j, e_k) för k från andra draws


@dataclass
class CellInstability:
    """Sammanfattad instabilitet för en cell (τ-värde)."""

    tau: float
    n_scenarios: int
    mean_instability: float
    std_instability: float
    scenarios: list[ScenarioInstability] = field(default_factory=list)


class InstabilityTool:
    """
    Beräknar cross-draw resample-instabilitet (H-I, D-030 §5).

    Formel: instability(j) = 1 − max_{k: draw(k) ≠ draw(j)} cosine(e_j, e_k)

    Hög instabilitet: scenario j har inget nära grannscenario i ANDRA draws
    → modellen landade på "tunt territorium" (sällan återskapat).
    Låg instabilitet: scenario j har nära kopior i andra draws → stabilt.

    RESEARCH NOTE: Beräknas per cell (τ separat) för Layer 1-monotonicitetskontroll.
    τ-confoundern diagnostiseras i novelty_tools_analysis.py (Layer 2 rapporteras
    poolat OCH per cell, se D-030-planen Justering 2).
    """

    def __init__(self, embedder: Embedder | None = None) -> None:
        self._embedder = embedder or Embedder()

    def compute_cells(
        self,
        resample_results: list[dict],
    ) -> list[CellInstability]:
        """
        Beräkna instabilitet per cell från resample-körningens rådata.

        Args:
            resample_results: Lista av agent-result-dicts från resample_runner.
                Varje dict måste ha "tau" (float), "scenarios" (list[str]),
                "draw_index" (int, 0..R-1) och "cell_tau" (float).

        Returns:
            En CellInstability per unikt τ-värde, sorterade stigande på τ.
        """
        # Gruppera per cell (τ)
        cells: dict[float, list[dict]] = {}
        for r in resample_results:
            tau = float(r["cell_tau"])
            cells.setdefault(tau, []).append(r)

        cell_results = []
        for tau in sorted(cells):
            cell_data = cells[tau]
            ci = self._compute_one_cell(tau, cell_data)
            cell_results.append(ci)
            logger.info(
                "InstabilityTool cell τ=%.1f: n=%d mean_instab=%.4f",
                tau, ci.n_scenarios, ci.mean_instability,
            )

        return cell_results

    def _compute_one_cell(
        self, tau: float, cell_data: list[dict]
    ) -> CellInstability:
        # Bygg (text, draw_index)-par
        records: list[tuple[str, int]] = []
        for r in cell_data:
            draw = int(r["draw_index"])
            for text in r.get("scenarios", []):
                text = text.strip()
                if text:
                    records.append((text, draw))

        if len(records) < 2:
            logger.warning("InstabilityTool: cell τ=%.1f has < 2 scenarios", tau)
            return CellInstability(tau=tau, n_scenarios=0,
                                   mean_instability=float("nan"),
                                   std_instability=float("nan"))

        texts = [t for t, _ in records]
        draw_indices = np.array([d for _, d in records])

        raw_embs = self._embedder.embed(texts)
        embs = _l2_normalize(raw_embs)
        sims = cosine_similarity(embs)  # (n, n)

        scenario_instabilities = []
        for i, (text, draw_i) in enumerate(records):
            # Mask: k från ANDRA draws (draw(k) ≠ draw(i))
            other_draw_mask = draw_indices != draw_i
            if not other_draw_mask.any():
                # Bara ett draw i cellen — kan inte beräkna cross-draw instabilitet
                instab = float("nan")
            else:
                max_sim = float(sims[i, other_draw_mask].max())
                instab = 1.0 - max_sim

            scenario_instabilities.append(ScenarioInstability(
                text=text,
                draw_index=draw_i,
                cell_tau=tau,
                instability=instab,
            ))

        valid = [s.instability for s in scenario_instabilities
                 if not (s.instability != s.instability)]  # filter nan
        mean_instab = float(np.mean(valid)) if valid else float("nan")
        std_instab = float(np.std(valid)) if valid else float("nan")

        return CellInstability(
            tau=tau,
            n_scenarios=len(scenario_instabilities),
            mean_instability=mean_instab,
            std_instability=std_instab,
            scenarios=scenario_instabilities,
        )
