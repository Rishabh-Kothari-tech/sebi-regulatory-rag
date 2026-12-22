"""Page numbers must come from offsets. These tests recreate the notebook's page bug."""

import re

import pytest

from sebi_rag.chunking import build_chunks
from sebi_rag.config import Settings
from sebi_rag.ingestion import SourceText, load_pdf


def test_page_at_boundaries():
    source = SourceText.from_pages(["abc", "", "de"])
    assert source.text == "abc\n\nde\n"
    assert [source.page_at(i) for i in range(len(source.text))] == [1, 1, 1, 1, 2, 3, 3, 3]


@pytest.mark.parametrize("offset", [-1, 100])
def test_offset_outside_the_text_is_an_error(offset):
    with pytest.raises(ValueError, match="outside the document"):
        SourceText.from_pages(["abc"]).page_at(offset)


def test_repeated_text_gets_the_page_it_came_from():
    """text.find returns the first copy, so it would report page 1 for both chunks."""
    source = SourceText.from_pages(["1. (1) Same words.", "2. (1) Other.\n3. (1) Same words."])
    chunks = build_chunks(source, Settings())
    assert [c.page_start for c in chunks] == [1, 2, 2]
    assert source.page_at(source.text.find("(1) Same words.")) == 1


def test_rebuilt_text_may_not_exist_in_the_source():
    """The main cause: dropping blank parts changes the text, so find returns -1."""
    text = "30.\n \n(1) First.\n \n \n(2) Second.\n"
    parts = re.split(r"(?m)(?=^\s*\(\d+\)\s)", text)
    rebuilt = "".join(part for part in parts if part.strip()).strip()
    assert text.find(rebuilt) == -1

    chunk = build_chunks(SourceText.from_pages(["cover page", text]), Settings())[0]
    assert (chunk.page_start, chunk.page_end) == (2, 2)
    assert chunk.text in text


def test_missing_pdf_has_a_helpful_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="data/README.md"):
        load_pdf(tmp_path / "missing.pdf")


@pytest.mark.pdf
def test_real_chunks_have_valid_page_ranges(real_source, real_chunks):
    for chunk in real_chunks:
        assert 1 <= chunk.page_start <= chunk.page_end <= real_source.page_count
