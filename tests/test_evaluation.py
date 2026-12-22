import json
import math
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from evaluation.scripts.metrics import ndcg_at_k, precision_at_k, recall_at_k, reciprocal_rank
from evaluation.scripts.run_answer_eval import check_citations, cited_sources

DATASET = Path(__file__).parents[1] / "evaluation" / "dataset" / "questions.json"
QUESTIONS = json.loads(DATASET.read_text(encoding="utf-8"))["questions"]
ANSWERABLE = [q for q in QUESTIONS if q["answerable"]]


def squash(text):
    return re.sub(r"\s+", " ", text)


def test_metrics_on_a_worked_example():
    ranked, relevant = ["a", "b", "c", "d"], {"b", "d"}
    assert recall_at_k(ranked, relevant, 2) == 0.5
    assert precision_at_k(ranked, relevant, 4) == 0.5
    assert reciprocal_rank(ranked, relevant) == 0.5
    ideal = 1 + 1 / math.log2(3)
    assert ndcg_at_k(ranked, relevant, 4) == pytest.approx(
        (1 / math.log2(3) + 1 / math.log2(5)) / ideal
    )


def test_metrics_when_nothing_relevant_is_found():
    assert recall_at_k(["a"], {"z"}, 1) == ndcg_at_k(["a"], {"z"}, 1) == 0
    assert reciprocal_rank(["a"], {"z"}) == 0


def test_citation_checks():
    assert cited_sources("A [Source 4]. B [Source 3, Source 4]. Not this: Source 9") == {3, 4}
    sources = [SimpleNamespace(chunk=SimpleNamespace(id=i)) for i in ("x", "y")]
    answer = SimpleNamespace(text="Rule [Source 2]. Invented [Source 7].", sources=sources)
    result = check_citations(answer, ["y"])
    assert result["invalid_citations"] == [7]
    assert result["expected_chunk_cited"] is True


def test_question_ids_are_unique():
    assert len({q["id"] for q in QUESTIONS}) == len(QUESTIONS)


@pytest.mark.pdf
@pytest.mark.parametrize("question", ANSWERABLE, ids=lambda q: q["id"])
def test_evidence_is_on_the_stated_page_and_in_a_relevant_chunk(question, real_source, real_chunks):
    chunks = {c.id: c for c in real_chunks}
    relevant = [chunks[i] for i in question["relevant_chunk_ids"]]
    starts = [*real_source.page_starts, len(real_source.text)]
    for evidence in question["evidence"]:
        page = real_source.text[starts[evidence["page"] - 1] : starts[evidence["page"]]]
        quote = squash(evidence["quote"])
        assert quote in squash(page)
        assert any(quote in squash(c.text) for c in relevant)
