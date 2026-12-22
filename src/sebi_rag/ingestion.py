"""PDF text extraction that keeps a map from character offsets to page numbers."""

from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SourceText:
    """The whole document as one string, plus the offset at which each page starts."""

    text: str
    page_starts: tuple[int, ...]

    @classmethod
    def from_pages(cls, pages: Sequence[str]) -> "SourceText":
        starts, parts, position = [], [], 0
        for page in pages:
            starts.append(position)
            parts.append(page + "\n")
            position += len(page) + 1
        return cls("".join(parts), tuple(starts))

    @property
    def page_count(self) -> int:
        return len(self.page_starts)

    def page_at(self, offset: int) -> int:
        """Return the 1-based page containing a character offset.

        Raises ValueError for an offset outside the text. The notebook returned the last
        page instead, which turned a failed ``text.find`` (-1) into "page 231".
        """
        if not 0 <= offset < len(self.text):
            raise ValueError(f"Offset {offset} is outside the document (length {len(self.text)})")
        return bisect_right(self.page_starts, offset)


def load_pdf(path: Path) -> SourceText:
    """Extract text page by page with PyMuPDF."""
    import pymupdf

    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"PDF not found: {path}. See data/README.md for where to get it.")
    with pymupdf.open(path) as pdf:
        pages = [page.get_text("text") for page in pdf]
    if not any(page.strip() for page in pages):
        raise ValueError(f"No text could be extracted from {path}. Is it a scanned PDF?")
    return SourceText.from_pages(pages)
