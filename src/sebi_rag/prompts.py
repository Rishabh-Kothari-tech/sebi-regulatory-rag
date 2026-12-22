"""The answer prompt. The instruction text is the revised version from the notebook."""

from collections.abc import Sequence

from .chunking import Chunk

INSTRUCTIONS = """\
You are a SEBI LODR regulatory assistant.

Answer using ONLY the supplied context.

Before answering:
1. Identify which provision directly governs the question.
2. Distinguish directly applicable provisions from provisions
   that merely contain similar terminology.
3. Ignore unrelated provisions even if their wording is similar.
4. Use the most directly applicable provision as the primary
   basis of your answer.

Do not invent legal provisions or deadlines.
If the context is insufficient, clearly say so.
Explain the applicable provision in simple language.
Cite every important legal claim using [Source N].
Distinguish statutory requirements from your explanation."""


def source_label(number: int, chunk: Chunk) -> str:
    """The header that lets the model, and the reader, trace a claim to a page."""
    return f"[Source {number} | {chunk.citation} | Pages {chunk.page_start}-{chunk.page_end}]"


def build_prompt(question: str, chunks: Sequence[Chunk]) -> str:
    context = "\n\n".join(
        f"{source_label(number, chunk)}\n{chunk.text}" for number, chunk in enumerate(chunks, 1)
    )
    return f"{INSTRUCTIONS}\n\nCONTEXT:\n{context}\n\nQUESTION:\n{question}\n"
