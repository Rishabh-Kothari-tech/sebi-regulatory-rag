"""Collect Gemini answers, run the checks code can do, and leave the rest for a person.

    export GEMINI_API_KEY=...
    python -m evaluation.scripts.run_answer_eval

Code can check whether citations exist and point at the expected chunk. It cannot judge
whether an answer is faithful, correct or complete, so those fields are written as null for a
reviewer to fill in with the rubric in docs/evaluation.md.
"""

import argparse
import json
import re
from dataclasses import replace
from pathlib import Path

from sebi_rag.config import Settings
from sebi_rag.pipeline import Answer, answer_question, build_retriever

ROOT = Path(__file__).resolve().parents[1]
MANUAL_FIELDS = ("faithful", "correct", "complete", "abstained")


def cited_sources(text: str) -> set[int]:
    """Read source numbers from forms such as [Source 4] and [Source 3, Source 4]."""
    groups = re.findall(r"\[(Sources?\b[^\]]*)\]", text)
    return {int(number) for group in groups for number in re.findall(r"\d+", group)}


def check_citations(answer: Answer, relevant_ids: list[str]) -> dict:
    cited = cited_sources(answer.text)
    valid = {n for n in cited if 1 <= n <= len(answer.sources)}
    cited_ids = {answer.sources[n - 1].chunk.id for n in valid}
    return {
        "cited_sources": sorted(cited),
        "invalid_citations": sorted(cited - valid),
        "expected_chunk_retrieved": any(s.chunk.id in relevant_ids for s in answer.sources),
        "expected_chunk_cited": bool(cited_ids & set(relevant_ids)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pdf", type=Path, default=Settings.pdf_path)
    parser.add_argument("--embedding-model", default=Settings.embedding_model)
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "answers.json")
    args = parser.parse_args()

    from sebi_rag.generation import create_client

    client = create_client()  # fail before indexing if the key is missing
    settings = replace(Settings(), pdf_path=args.pdf, embedding_model=args.embedding_model)
    dataset = json.loads((ROOT / "dataset" / "questions.json").read_text(encoding="utf-8"))
    retriever = build_retriever(settings)

    rows = []
    for question in dataset["questions"]:
        answer = answer_question(question["question"], retriever, settings, client)
        rows.append(
            {
                "id": question["id"],
                "answerable": question["answerable"],
                "model": answer.model,
                "answer": answer.text,
                "sources": [s.chunk.id for s in answer.sources],
                "automatic": check_citations(answer, question.get("relevant_chunk_ids", [])),
                "manual": dict.fromkeys(MANUAL_FIELDS),
            }
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"{question['id']}: {answer.model}")
    print(f"Saved {len(rows)} answers to {args.output}. Fill in the manual fields next.")


if __name__ == "__main__":
    main()
