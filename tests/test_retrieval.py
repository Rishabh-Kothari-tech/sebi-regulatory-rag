import pytest

from sebi_rag.chunking import build_chunks
from sebi_rag.config import Settings
from sebi_rag.fusion import reciprocal_rank_fusion
from sebi_rag.ingestion import SourceText
from sebi_rag.retrieval import BM25Retriever, DenseRetriever, HybridRetriever, tokenize

TEXTS = [
    "1. (1) The audit committee shall have three directors.",
    "2. (1) Dividend shall be declared on per share basis.",
    "3. (1) Investor grievances shall be redressed promptly.",
]


def test_tokenize_keeps_regulation_numbers():
    assert tokenize("Regulation 31A(8), twenty-four hours") == [
        "regulation",
        "31a",
        "8",
        "twenty",
        "four",
        "hours",
    ]


def test_rrf_matches_the_formula():
    fused = dict(reciprocal_rank_fusion([[7, 8], [8, 9]], k=60))
    assert fused[8] == pytest.approx(1 / 62 + 1 / 61)
    assert fused[7] == pytest.approx(1 / 61)
    assert fused[9] == pytest.approx(1 / 62)


def test_rrf_prefers_agreement_over_one_first_place():
    assert reciprocal_rank_fusion([[1, 2], [3, 2]], k=60)[0][0] == 2


def test_rrf_reproduces_the_recorded_score_of_the_target_chunk():
    """BM25 rank 3 and dense rank 6 gave 0.03102 in the notebook."""
    fused = dict(reciprocal_rank_fusion([[0, 0, 64], [0, 0, 0, 0, 0, 64]], k=60))
    assert round(fused[64], 5) == 0.03102


def test_bm25_finds_exact_terms():
    assert BM25Retriever(TEXTS).rank("audit committee", 1) == [0]


def test_dense_returns_no_more_than_the_corpus(fake_encoder):
    assert sorted(DenseRetriever(TEXTS, fake_encoder).rank("dividend", 25)) == [0, 1, 2]


def test_embedding_cache_is_reused_only_for_the_same_input(tmp_path, fake_encoder):
    cache = tmp_path / "embeddings.npz"
    DenseRetriever(TEXTS, fake_encoder, cache, "model-a")
    DenseRetriever(TEXTS, fake_encoder, cache, "model-a")
    assert fake_encoder.calls == 1
    DenseRetriever(TEXTS, fake_encoder, cache, "model-b")
    DenseRetriever(TEXTS[:2], fake_encoder, cache, "model-b")
    assert fake_encoder.calls == 3


def test_hybrid_returns_ranked_chunks_with_metadata(fake_encoder):
    chunks = build_chunks(SourceText.from_pages(TEXTS), Settings())
    texts = [c.text for c in chunks]
    retriever = HybridRetriever(chunks, BM25Retriever(texts), DenseRetriever(texts, fake_encoder))
    results = retriever.retrieve("How are investor grievances redressed?", top_k=2)
    assert len(results) == 2
    assert results[0].chunk.section == "Regulation 3"
    assert results[0].chunk.page_start == 3
    assert results[0].score >= results[1].score


def test_empty_question_is_rejected(fake_encoder):
    retriever = HybridRetriever([], None, None)
    with pytest.raises(ValueError, match="empty"):
        retriever.retrieve("  ", top_k=5)


@pytest.mark.pdf
def test_bm25_matches_the_notebook_on_the_real_pdf(real_chunks):
    question = (
        "What is the timeline for listed entities to disclose material events to stock exchanges?"
    )
    ranked = BM25Retriever([c.text for c in real_chunks]).rank(question, 5)
    assert [real_chunks[i].id for i in ranked] == [
        "LODR_2015_65",
        "LODR_2015_74",
        "LODR_2015_64",
        "LODR_2015_208",
        "LODR_2015_289",
    ]
