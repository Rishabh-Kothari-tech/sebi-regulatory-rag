import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from google.genai import errors

from sebi_rag.chunking import Chunk
from sebi_rag.config import Settings
from sebi_rag.generation import GenerationUnavailableError, create_client, generate
from sebi_rag.pipeline import answer_question
from sebi_rag.prompts import INSTRUCTIONS, build_prompt
from sebi_rag.retrieval import RetrievedChunk

SETTINGS = Settings()


def server_error():
    return errors.ServerError(503, {"error": {"code": 503, "status": "UNAVAILABLE"}})


def client_error():
    return errors.ClientError(401, {"error": {"code": 401, "status": "UNAUTHENTICATED"}})


class FakeClient:
    """Replays a list of replies. An exception in the list is raised."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.requests = []
        self.models = SimpleNamespace(generate_content=self._reply)

    def _reply(self, model, contents):
        self.requests.append((model, contents))
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return SimpleNamespace(text=reply)


def make_chunk(number):
    return Chunk(
        f"LODR_2015_{number}",
        "SEBI LODR",
        "2026-01-22",
        "raw heading",
        f"Regulation {number}",
        number,
        number + 1,
        f"Text of {number}.",
        "sebi.pdf",
    )


def test_prompt_matches_the_one_used_for_the_recorded_answers():
    path = Path(__file__).parents[1] / "notebooks" / "03_answer_tests.ipynb"
    cells = json.loads(path.read_text(encoding="utf-8"))["cells"]
    assert any(INSTRUCTIONS in "".join(cell["source"]) for cell in cells)


def test_prompt_contains_sources_pages_and_question():
    prompt = build_prompt("What is due?", [make_chunk(30), make_chunk(51)])
    assert "[Source 1 | Regulation 30 | Pages 30-31]\nText of 30." in prompt
    assert "[Source 2 | Regulation 51 | Pages 51-52]\nText of 51." in prompt
    assert "ONLY the supplied context" in prompt
    assert "If the context is insufficient" in prompt
    assert prompt.rstrip().endswith("What is due?")


def test_first_success_is_returned():
    result = generate(FakeClient(["answer"]), "prompt", SETTINGS)
    assert (result.text, result.model) == ("answer", SETTINGS.gemini_model)


def test_503_is_retried_with_growing_waits_then_falls_back():
    client = FakeClient([server_error()] * 3 + ["fallback answer"])
    waits = []
    result = generate(client, "prompt", SETTINGS, sleep=waits.append)
    assert result.model == SETTINGS.fallback_model
    assert waits == [5.0, 10.0]
    assert len(client.requests) == 4


def test_all_models_down_raises_a_clear_error():
    with pytest.raises(GenerationUnavailableError):
        generate(FakeClient([server_error()] * 6), "prompt", SETTINGS, sleep=lambda _: None)


def test_invalid_key_is_not_retried():
    client = FakeClient([client_error(), "never reached"])
    with pytest.raises(errors.ClientError):
        generate(client, "prompt", SETTINGS, sleep=lambda _: None)
    assert len(client.requests) == 1


def test_empty_response_is_an_error():
    with pytest.raises(RuntimeError, match="no text"):
        generate(FakeClient([None]), "prompt", SETTINGS)


def test_missing_key_has_a_clear_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        create_client()


def test_pipeline_sends_eight_chunks_and_returns_them_as_sources():
    chunks = [RetrievedChunk(make_chunk(n), 1 / n) for n in range(1, 21)]
    retriever = SimpleNamespace(retrieve=lambda question, top_k: chunks[:top_k])
    client = FakeClient(["cited answer [Source 1]"])
    answer = answer_question("Q?", retriever, SETTINGS, client=client)
    assert len(answer.sources) == 8
    assert "[Source 8 |" in client.requests[0][1]
    assert "[Source 9 |" not in client.requests[0][1]
