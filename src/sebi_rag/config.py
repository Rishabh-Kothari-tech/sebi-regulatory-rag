"""All tunable settings in one place. Defaults match the original notebook."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    # Source document
    pdf_path: Path = Path("data/sebi_lodr.pdf")
    index_dir: Path = Path("data/index")
    doc_id: str = "LODR_2015"
    document_title: str = "SEBI LODR Regulations, 2015"
    document_version: str = "Amended up to 2026-01-22"

    # Chunking: a soft limit, because a single sub-regulation is never split
    max_chars: int = 3500

    # Retrieval
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    candidates: int = 25  # taken from each retriever before fusion
    rrf_k: int = 60
    top_k: int = 8  # chunks passed to the LLM

    # Generation
    gemini_model: str = "gemini-3.8-flash"
    fallback_model: str = "gemini-3.5-flash-lite"
    max_attempts: int = 3  # per model
    retry_base_seconds: float = 5.0
