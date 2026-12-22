"""BM25, dense, and hybrid retrieval over a list of chunks."""

import hashlib
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np

from .chunking import Chunk
from .fusion import reciprocal_rank_fusion


class Encoder(Protocol):
    """The part of SentenceTransformer this module uses. Tests pass a small fake."""

    def encode(self, texts: list[str], normalize_embeddings: bool = ...) -> np.ndarray: ...


@dataclass(frozen=True)
class RetrievedChunk:
    chunk: Chunk
    score: float


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9]+", text.lower())


def load_encoder(model_name: str) -> Encoder:
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name)


class BM25Retriever:
    """Lexical ranking. Rebuilt on start: it takes well under a second for this corpus."""

    def __init__(self, texts: Sequence[str]):
        from rank_bm25 import BM25Okapi

        self._index = BM25Okapi([tokenize(text) for text in texts])

    def rank(self, query: str, limit: int) -> list[int]:
        scores = self._index.get_scores(tokenize(query))
        return [int(i) for i in np.argsort(scores)[::-1][:limit]]


class DenseRetriever:
    """Exact inner-product search over normalized embeddings, which equals cosine similarity.

    The encoder silently truncates long input. all-MiniLM-L6-v2 reads 256 tokens, so the end
    of a long chunk does not influence its embedding. See docs/retrieval_experiments.md.
    """

    def __init__(
        self,
        texts: Sequence[str],
        encoder: Encoder,
        cache_path: Path | None = None,
        model_name: str = "",
    ):
        import faiss

        self._encoder = encoder
        embeddings = self._load_or_encode(list(texts), cache_path, model_name)
        self._index = faiss.IndexFlatIP(embeddings.shape[1])
        self._index.add(embeddings)

    def rank(self, query: str, limit: int) -> list[int]:
        _, indices = self._index.search(self._encode([query]), limit)
        return [int(i) for i in indices[0] if i >= 0]

    def _encode(self, texts: list[str]) -> np.ndarray:
        return np.asarray(self._encoder.encode(texts, normalize_embeddings=True), dtype="float32")

    def _load_or_encode(self, texts: list[str], cache_path: Path | None, model_name: str):
        """Reuse saved embeddings only if the texts and the model are the same."""
        key = hashlib.sha256("\x00".join([model_name, *texts]).encode()).hexdigest()
        if cache_path and cache_path.exists():
            with np.load(cache_path) as saved:
                if str(saved["key"]) == key:
                    return saved["embeddings"]
        embeddings = self._encode(texts)
        if cache_path:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            np.savez(cache_path, key=key, embeddings=embeddings)
        return embeddings


class HybridRetriever:
    """Fuse the top candidates of both retrievers with Reciprocal Rank Fusion."""

    def __init__(
        self,
        chunks: Sequence[Chunk],
        bm25: BM25Retriever,
        dense: DenseRetriever,
        candidates: int = 25,
        rrf_k: int = 60,
    ):
        self.chunks = list(chunks)
        self.bm25 = bm25
        self.dense = dense
        self.candidates = candidates
        self.rrf_k = rrf_k

    def retrieve(self, query: str, top_k: int) -> list[RetrievedChunk]:
        if not query.strip():
            raise ValueError("The question is empty.")
        rankings = [
            self.bm25.rank(query, self.candidates),
            self.dense.rank(query, self.candidates),
        ]
        fused = reciprocal_rank_fusion(rankings, self.rrf_k)
        return [RetrievedChunk(self.chunks[i], score) for i, score in fused[:top_k]]
