import pytest

from sebi_rag.chunking import build_chunks, chunk_spans, load_chunks, save_chunks
from sebi_rag.config import Settings
from sebi_rag.ingestion import SourceText
from sebi_rag.parsing import Section, find_sections


def spans_as_text(text, max_chars):
    section = Section("Regulation 1", 0, len(text))
    return [text[a:b].strip() for a, b in chunk_spans(text, section, max_chars)]


def test_small_sub_regulations_are_packed_together():
    text = "1. Title\n(1) Alpha.\n(2) Beta.\n"
    assert spans_as_text(text, 100) == ["1. Title\n(1) Alpha.\n(2) Beta."]


def test_split_happens_at_a_sub_regulation_boundary():
    text = "1. Title\n(1) " + "a" * 40 + "\n(2) " + "b" * 40 + "\n"
    first, second = spans_as_text(text, 60)
    assert first.endswith("a") and second.startswith("(2)")


def test_oversized_sub_regulation_keeps_its_provisos():
    text = "(1) Rule " + "x" * 80 + "\nProvided that an exception applies.\n"
    assert spans_as_text(text, 50) == [text.strip()]


def test_blank_section_gives_no_chunks():
    assert spans_as_text(" \n \n", 50) == []


def test_every_chunk_is_an_exact_slice_of_the_source():
    text = "1. (1) One.\n \n(2) Two.\n2. (1) Three.\n"
    for section in find_sections(text):
        for start, end in chunk_spans(text, section, 10):
            assert text[start:end].strip()


def test_save_and_load_round_trip(tmp_path):
    chunks = build_chunks(SourceText.from_pages(["1. (1) “Quoted” ₹5 crore."]), Settings())
    save_chunks(chunks, tmp_path / "out" / "chunks.jsonl")
    assert load_chunks(tmp_path / "out" / "chunks.jsonl") == chunks


@pytest.mark.pdf
def test_matches_the_notebook_on_the_real_pdf(real_source, real_chunks):
    """Same counts and target chunk as the outputs recorded in 01_prototype.ipynb."""
    assert real_source.page_count == 231
    assert len(real_source.text) == 677_447
    assert len(find_sections(real_source.text)) == 375
    assert len(real_chunks) == 471

    target = real_chunks[63]
    assert target.id == "LODR_2015_64"
    assert target.section == "Regulation 30"
    assert (target.page_start, target.page_end) == (57, 59)
    assert "twelve hours from the occurrence" in target.text
