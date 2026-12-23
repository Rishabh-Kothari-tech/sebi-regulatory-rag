"""The answer prompt. The instruction text is the one in notebooks/03_answer_tests.ipynb."""

from collections.abc import Sequence

from .chunking import Chunk

INSTRUCTIONS = """\
You are a SEBI LODR regulatory assistant.

Answer using ONLY the supplied context.

Instructions:
1. Identify the provision that directly answers the question.
2. Do not confuse provisions that have similar wording but
   apply to different situations.
3. Do not list additional regulations unless they are necessary
   to answer the question.
4. Never invent legal requirements, exceptions or deadlines.
5. Cite every important legal claim using [Source N].
6. Use the most specific available provision and clause.
7. If the context is insufficient, clearly state this.
8. Separate statutory requirements from simple explanations."""


def source_label(number: int, chunk: Chunk) -> str:
    """The header that lets the model, and the reader, trace a claim to a page."""
    return f"[Source {number} | {chunk.citation} | Pages {chunk.page_start}-{chunk.page_end}]"


def build_prompt(question: str, chunks: Sequence[Chunk]) -> str:
    context = "\n\n".join(
        f"{source_label(number, chunk)}\n{chunk.text}" for number, chunk in enumerate(chunks, 1)
    )
    return f"{INSTRUCTIONS}\n\nCONTEXT:\n{context}\n\nQUESTION:\n{question}\n"
