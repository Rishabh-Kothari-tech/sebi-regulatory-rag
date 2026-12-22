"""Connect ingestion, retrieval and generation."""

from collections.abc import Sequence
from dataclasses import dataclass

from .chunking import build_chunks, save_chunks
from .config import Settings
from .ingestion import load_pdf
from .prompts import build_prompt
from .retrieval import (
    BM25Retriever,
    DenseRetriever,
    Encoder,
    HybridRetriever,
    RetrievedChunk,
    load_encoder,
)


@dataclass(frozen=True)
class Answer:
    question: str
    text: str
    model: str
    sources: Sequence[RetrievedChunk]


def build_retriever(settings: Settings, encoder: Encoder | None = None) -> HybridRetriever:
    """Read the PDF, chunk it and index it. Embeddings are cached in ``settings.index_dir``."""
    chunks = build_chunks(load_pdf(settings.pdf_path), settings)
    save_chunks(chunks, settings.index_dir / "chunks.jsonl")
    texts = [chunk.text for chunk in chunks]
    dense = DenseRetriever(
        texts,
        encoder or load_encoder(settings.embedding_model),
        cache_path=settings.index_dir / "embeddings.npz",
        model_name=settings.embedding_model,
    )
    return HybridRetriever(chunks, BM25Retriever(texts), dense, settings.candidates, settings.rrf_k)


def answer_question(
    question: str, retriever: HybridRetriever, settings: Settings, client=None
) -> Answer:
    """Retrieve chunks and ask Gemini to answer from them alone."""
    from .generation import create_client, generate

    client = client or create_client()
    sources = retriever.retrieve(question, settings.top_k)
    prompt = build_prompt(question, [source.chunk for source in sources])
    generation = generate(client, prompt, settings)
    return Answer(question, generation.text, generation.model, sources)
