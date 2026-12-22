"""Pack sub-regulations into chunks without losing their position in the source text."""

import json
import re
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path

from .citations import label_span, provision_labels
from .config import Settings
from .ingestion import SourceText
from .parsing import Section, find_sections

SUB_REGULATION = re.compile(r"(?m)^\s*\(\d+\)\s")


@dataclass(frozen=True)
class Chunk:
    id: str
    document: str
    version: str
    section: str  # raw heading match, as in the notebook
    citation: str  # corrected provision, shown to the model and the reader
    page_start: int
    page_end: int
    text: str
    source: str


def chunk_spans(text: str, section: Section, max_chars: int) -> list[tuple[int, int]]:
    """Return (start, end) offsets of the chunks in one section.

    Splits only at sub-regulation markers such as "(6) ". Neighbouring sub-regulations are
    packed together until the next one would pass ``max_chars``. One that is longer than the
    limit on its own is kept whole, so the limit is soft.
    """
    raw = text[section.start : section.end]
    start = section.start + len(raw) - len(raw.lstrip())
    end = section.start + len(raw.rstrip())
    if start >= end:
        return []

    markers = {start + m.start() for m in SUB_REGULATION.finditer(text[start:end])}
    boundaries = sorted({start, *markers}) + [end]

    spans: list[tuple[int, int]] = []
    chunk_start = chunk_end = None
    for part_start, part_end in zip(boundaries, boundaries[1:], strict=False):
        if not text[part_start:part_end].strip():
            continue
        if chunk_start is not None and part_end - chunk_start > max_chars:
            spans.append((chunk_start, chunk_end))
            chunk_start = None
        if chunk_start is None:
            chunk_start = part_start
        chunk_end = part_end
    if chunk_start is not None:
        spans.append((chunk_start, chunk_end))
    return spans


def build_chunks(source: SourceText, settings: Settings) -> list[Chunk]:
    """Turn the document into numbered chunks whose pages come from source offsets."""
    sections = find_sections(source.text)
    provisions = provision_labels(source.text, sections)
    chunks: list[Chunk] = []
    for section, provision in zip(sections, provisions, strict=True):
        for start, end in chunk_spans(source.text, section, settings.max_chars):
            chunks.append(
                Chunk(
                    id=f"{settings.doc_id}_{len(chunks) + 1}",
                    document=settings.document_title,
                    version=settings.document_version,
                    section=section.label,
                    citation=label_span(source.text, provision, start, end),
                    page_start=source.page_at(start),
                    page_end=source.page_at(end - 1),
                    text=source.text[start:end].strip(),
                    source=Path(settings.pdf_path).name,
                )
            )
    return chunks


def save_chunks(chunks: Iterable[Chunk], path: Path) -> None:
    """Write one JSON object per line."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        for chunk in chunks:
            file.write(json.dumps(asdict(chunk), ensure_ascii=False) + "\n")


def load_chunks(path: Path) -> list[Chunk]:
    with path.open(encoding="utf-8") as file:
        return [Chunk(**json.loads(line)) for line in file if line.strip()]
