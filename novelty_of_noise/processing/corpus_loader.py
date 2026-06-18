# RESEARCH NOTE: Läser PDF-korpusen (D-018, D-023) och chunkar texten för embedding.
# Chunkning maximerar täckning vid absens-verifiering — max CosSim tas över alla chunks.
# all-MiniLM-L6-v2 max-sekvens ≈ 256 token (~700 tecken); chunk_size=400 håller margin.
# Provisoriska dokument (ISO 22301, ISO 31000, COSO ERM per D-023) flaggas explicit —
# deras CosSim-värden är PRELIMINÄRA tills de byts mot legitim fulltext.

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import numpy as np

from config import CORPUS_DIR

logger = logging.getLogger(__name__)

# Tier 1 = kärnlitteratur BCM/enterprise risk; Tier 2 = bredare risk; Tier 3 = angränsande
# provisional = True → dokument är provisorisk lokalkopia (D-023); CosSim-värden preliminära
DOCUMENT_REGISTRY: dict[str, dict] = {
    "ISO-22301-2019.pdf": {
        "tier": 1,
        "display_name": "ISO 22301:2019 (Business Continuity Management)",
        "provisional": True,
        # D-024: excluded — scanned PDF, no extractable text. Replace with text version (LU library).
        "excluded": True,
        "excluded_reason": "Scanned PDF — 0 extractable text pages. Replace at LU.",
    },
    "WEF_Global_Risk_Report_2020.pdf": {
        "tier": 1,
        "display_name": "WEF Global Risks Report 2020",
        "provisional": False,
    },
    "WEF_The_Global_Risks_Report_2021.pdf": {
        "tier": 1,
        "display_name": "WEF Global Risks Report 2021",
        "provisional": False,
    },
    "WEF_The_Global_Risks_Report_2022.pdf": {
        "tier": 1,
        "display_name": "WEF Global Risks Report 2022",
        "provisional": False,
    },
    "Compliance-Risk-Management-Applying-the-COSO-ERM-Framework.pdf": {
        "tier": 1,
        "display_name": "COSO ERM Framework",
        "provisional": True,
    },
    "Allianz_Risk_Barometer_2022_FINAL.pdf": {
        "tier": 2,
        "display_name": "Allianz Risk Barometer 2022",
        "provisional": False,
    },
    "Aon-2021-GRMS-Asia-Pacific-Region-Report-EN.pdf": {
        "tier": 2,
        "display_name": "Aon GRMS 2021 (Asia Pacific)",
        "provisional": False,
        # D-024: excluded — OCR artifacts render text meaningless; CosSim value unreliable.
        "excluded": True,
        "excluded_reason": "OCR artifacts (garbled table text); CosSim not meaningful.",
    },
    "ba682899-en.pdf": {
        "tier": 2,
        "display_name": "OECD Business and Finance Outlook 2021",
        "provisional": False,
    },
    "ISO-3100-2018.pdf": {
        "tier": 2,
        "display_name": "ISO 31000:2018 (Risk Management)",
        "provisional": True,
    },
    "nistspecialpublication800-30r1.pdf": {
        "tier": 2,
        "display_name": "NIST SP 800-30r1 (Risk Assessment)",
        "provisional": False,
    },
    "nistspecialpublication800-34r1.pdf": {
        "tier": 2,
        "display_name": "NIST SP 800-34r1 (Contingency Planning)",
        "provisional": False,
    },
    "43291_sendaiframeworkfordrren.pdf": {
        "tier": 3,
        "display_name": "Sendai Framework for DRR 2015–2030",
        "provisional": False,
    },
}


@dataclass
class CorpusDocument:
    """
    One PDF from the baseline corpus C (D-018).

    chunks: list of text segments (~400 chars each) used for embedding.
    provisional: True if the local file is not a legitimate copy (D-023) —
        CosSim results for this document are marked PRELIMINARY.
    """

    filename: str
    display_name: str
    tier: int
    provisional: bool
    chunks: list[str]
    n_pages_read: int
    n_chars_total: int

    @property
    def n_chunks(self) -> int:
        return len(self.chunks)


class CorpusLoader:
    """
    Loads and chunks the PDF baseline corpus from CORPUS_DIR (D-018, D-023).

    Chunk size is tuned to all-MiniLM-L6-v2's 256-token limit (~700 chars);
    400-char chunks with 50-char overlap provide safe margin and fine granularity
    for max-CosSim absens-verifiering.
    """

    def __init__(
        self,
        corpus_dir: str = CORPUS_DIR,
        chunk_size: int = 400,
        chunk_overlap: int = 50,
        min_chunk_chars: int = 60,
    ) -> None:
        self._corpus_dir = Path(corpus_dir)
        self._chunk_size = chunk_size
        self._chunk_overlap = chunk_overlap
        self._min_chunk_chars = min_chunk_chars

    def load(self, filenames: Optional[list[str]] = None) -> list[CorpusDocument]:
        """
        Extract text from PDFs and return chunked CorpusDocument objects.

        Args:
            filenames: Subset of filenames to load. None loads all registered files.

        Returns:
            List of CorpusDocument, one per successfully loaded PDF.
        """
        import pdfplumber  # local import — not needed by callers that just use dataclasses

        target_files = filenames or list(DOCUMENT_REGISTRY.keys())
        docs: list[CorpusDocument] = []

        for fname in target_files:
            meta = DOCUMENT_REGISTRY.get(fname)
            if meta is None:
                logger.warning("corpus_loader: %s not in registry — skipping", fname)
                continue

            if meta.get("excluded"):
                logger.info(
                    "corpus_loader: %s excluded (D-024): %s",
                    fname, meta.get("excluded_reason", ""),
                )
                continue

            pdf_path = self._corpus_dir / fname
            if not pdf_path.exists():
                logger.warning("corpus_loader: %s not found in %s — skipping", fname, self._corpus_dir)
                continue

            try:
                pages_text, n_pages = self._extract_text(pdfplumber, pdf_path)
            except Exception as exc:
                logger.error("corpus_loader: failed to read %s: %s", fname, exc)
                continue

            full_text = " ".join(pages_text)
            n_chars = len(full_text)
            chunks = self._chunk(full_text)

            if not chunks:
                logger.warning("corpus_loader: %s yielded 0 chunks (n_chars=%d)", fname, n_chars)

            docs.append(CorpusDocument(
                filename=fname,
                display_name=meta["display_name"],
                tier=meta["tier"],
                provisional=meta["provisional"],
                chunks=chunks,
                n_pages_read=n_pages,
                n_chars_total=n_chars,
            ))
            logger.info(
                "Loaded %s → %d pages, %d chars, %d chunks%s",
                meta["display_name"], n_pages, n_chars, len(chunks),
                " [PROVISIONAL]" if meta["provisional"] else "",
            )

        docs.sort(key=lambda d: (d.tier, d.display_name))
        return docs

    def get_embeddings(
        self,
        docs: list[CorpusDocument],
        embedder,
    ) -> tuple[np.ndarray, list[str]]:
        """
        Embed all chunks across all documents and return (embeddings, labels).

        Labels are "<display_name> chunk N" strings, useful for UMAP hover text.

        Args:
            docs:     CorpusDocument list from load().
            embedder: processing.embedder.Embedder instance.

        Returns:
            (embeddings array shape (n_total_chunks, dim), label list len n_total_chunks)
        """
        all_texts: list[str] = []
        all_labels: list[str] = []

        for doc in docs:
            for i, chunk in enumerate(doc.chunks):
                all_texts.append(chunk)
                all_labels.append(f"{doc.display_name} [{i+1}/{doc.n_chunks}]")

        if not all_texts:
            raise ValueError("corpus_loader.get_embeddings: no chunks across all docs")

        embs = embedder.embed(all_texts)
        return embs, all_labels

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _extract_text(self, pdfplumber, pdf_path: Path) -> tuple[list[str], int]:
        """Extract page texts from a PDF, skipping blank pages."""
        pages_text: list[str] = []
        with pdfplumber.open(str(pdf_path)) as pdf:
            for page in pdf.pages:
                text = page.extract_text() or ""
                text = text.strip()
                if len(text) >= self._min_chunk_chars:
                    pages_text.append(text)
        return pages_text, len(pages_text)

    def _chunk(self, text: str) -> list[str]:
        """
        Chunk normalized text into overlapping segments.

        Whitespace is collapsed first so chunk boundaries are clean.
        Chunks shorter than min_chunk_chars are dropped.
        """
        text = " ".join(text.split())
        if len(text) < self._min_chunk_chars:
            return []

        chunks: list[str] = []
        start = 0
        step = self._chunk_size - self._chunk_overlap

        while start < len(text):
            end = min(start + self._chunk_size, len(text))
            chunk = text[start:end].strip()
            if len(chunk) >= self._min_chunk_chars:
                chunks.append(chunk)
            if end == len(text):
                break
            start += step

        return chunks
