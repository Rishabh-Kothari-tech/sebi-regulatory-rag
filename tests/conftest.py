"""Shared fixtures. Unit tests use small invented text, so no PDF, model or key is needed."""

import os
from pathlib import Path

import numpy as np
import pytest

from sebi_rag.chunking import build_chunks
from sebi_rag.config import Settings
from sebi_rag.ingestion import load_pdf


class FakeEncoder:
    """Hash words into a small vector. Texts that share words get similar vectors."""

    def __init__(self):
        self.calls = 0

    def encode(self, texts, normalize_embeddings=True):
        self.calls += 1
        vectors = np.zeros((len(texts), 64), dtype="float32")
        for row, text in enumerate(texts):
            for word in text.lower().split():
                vectors[row, sum(map(ord, word)) % 64] += 1
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        return vectors / np.where(norms == 0, 1, norms)


@pytest.fixture
def fake_encoder():
    return FakeEncoder()


@pytest.fixture(scope="session")
def real_settings():
    """Settings for the real PDF. Tests that need it are skipped when it is absent."""
    path = Path(os.environ.get("SEBI_PDF", Settings.pdf_path))
    if not path.is_file():
        pytest.skip("source PDF not available (see data/README.md)")
    return Settings(pdf_path=path)


@pytest.fixture(scope="session")
def real_source(real_settings):
    return load_pdf(real_settings.pdf_path)


@pytest.fixture(scope="session")
def real_chunks(real_source, real_settings):
    return build_chunks(real_source, real_settings)
