# RESEARCH NOTE: Embedding-modellen (all-MiniLM-L6-v2) bestämmer tyst all
# geometri nedströms. Alla cosine-trösklar — delta (dedup), theta_absens
# (korpusmedlemskap), theta_match (backtesting) — måste kalibreras mot denna
# modells faktiska avståndsdistribution. Det sker i embedding_characterization.py
# INNAN trösklarna låses. H4, D-008, D-012.

import json
import logging
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

from config import EMBEDDINGS_DIR

logger = logging.getLogger(__name__)


class Embedder:
    """
    Batched sentence embedding with in-memory and on-disk caching.

    The in-memory cache maps text → embedding vector so identical texts are
    never sent to the model twice within a session. On-disk persistence via
    .npy + _index.json lets embeddings survive between sessions.

    RESEARCH NOTE: normalize_embeddings=False — raw vectors are returned.
    Callers computing cosine similarity should normalise explicitly or use
    sklearn.metrics.pairwise.cosine_similarity. This keeps the embedder
    neutral; normalisation choices belong to the scorer and characterisation
    modules that know what they are computing (D-001, D-010, D-012).
    """

    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        cache_dir: str = EMBEDDINGS_DIR,
        batch_size: int = 64,
    ) -> None:
        """
        Args:
            model_name: HuggingFace sentence-transformers model identifier.
            cache_dir: Directory for .npy and _index.json files.
            batch_size: Number of texts per encoding batch.
        """
        logger.info("Loading embedding model: %s", model_name)
        self._model = SentenceTransformer(model_name)
        self._model_name = model_name
        self._cache_dir = Path(cache_dir)
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        self._batch_size = batch_size
        self._cache: dict[str, np.ndarray] = {}

    @property
    def dim(self) -> int:
        """Embedding dimensionality (384 for all-MiniLM-L6-v2)."""
        return self._model.get_sentence_embedding_dimension()

    @property
    def cache_size(self) -> int:
        """Number of texts currently held in the in-memory cache."""
        return len(self._cache)

    def embed(self, texts: list[str]) -> np.ndarray:
        """
        Embed a list of texts, returning one vector per text.

        Only texts absent from the in-memory cache are sent to the model;
        the rest are served from cache. Output preserves the input order.

        Args:
            texts: Texts to embed. May contain duplicates; each unique text
                is embedded at most once per session.

        Returns:
            np.ndarray of shape (len(texts), self.dim), dtype float32.

        Raises:
            ValueError: If texts is empty.
        """
        if not texts:
            raise ValueError("texts must be a non-empty list")

        uncached = list(dict.fromkeys(t for t in texts if t not in self._cache))

        if uncached:
            logger.info(
                "Embedding %d new texts (cache has %d)", len(uncached), self.cache_size
            )
            vectors: np.ndarray = self._model.encode(
                uncached,
                batch_size=self._batch_size,
                show_progress_bar=len(uncached) > 50,
                convert_to_numpy=True,
                normalize_embeddings=False,
            )
            for text, vec in zip(uncached, vectors):
                self._cache[text] = vec

        return np.stack([self._cache[t] for t in texts])

    def save(self, embeddings: np.ndarray, name: str, texts: list[str]) -> None:
        """
        Persist embeddings and their text index to disk.

        Writes two files:
        - ``{cache_dir}/{name}.npy``        — embedding matrix, shape (n, dim)
        - ``{cache_dir}/{name}_index.json`` — {model, texts} metadata

        Args:
            embeddings: Array of shape (n, dim).
            name: Base filename without extension.
            texts: Ordered list of texts corresponding to embedding rows.
        """
        if len(texts) != len(embeddings):
            raise ValueError(
                f"texts ({len(texts)}) and embeddings ({len(embeddings)}) lengths differ"
            )

        npy_path = self._cache_dir / f"{name}.npy"
        idx_path = self._cache_dir / f"{name}_index.json"

        np.save(npy_path, embeddings)
        with open(idx_path, "w", encoding="utf-8") as f:
            json.dump(
                {"model": self._model_name, "texts": texts},
                f,
                ensure_ascii=False,
                indent=2,
            )
        logger.info("Saved embeddings → %s (shape %s)", npy_path, embeddings.shape)

    def load(self, name: str) -> tuple[np.ndarray, list[str]]:
        """
        Load embeddings and text index from disk, hydrating the in-memory cache.

        Args:
            name: Base filename without extension.

        Returns:
            Tuple of (embeddings array of shape (n, dim), list of n texts).

        Raises:
            FileNotFoundError: If .npy or _index.json does not exist.
        """
        npy_path = self._cache_dir / f"{name}.npy"
        idx_path = self._cache_dir / f"{name}_index.json"

        embeddings: np.ndarray = np.load(npy_path)
        with open(idx_path, encoding="utf-8") as f:
            index = json.load(f)

        texts: list[str] = index["texts"]

        for text, vec in zip(texts, embeddings):
            self._cache[text] = vec

        logger.info(
            "Loaded embeddings from %s (shape %s, model=%s)",
            npy_path, embeddings.shape, index.get("model"),
        )
        return embeddings, texts

    def is_cached(self, text: str) -> bool:
        """Return True if text has an embedding in the in-memory cache."""
        return text in self._cache
