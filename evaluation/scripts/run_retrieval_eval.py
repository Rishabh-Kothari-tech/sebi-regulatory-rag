"""Measure retrieval on the answerable questions and save every ranking.

    python -m evaluation.scripts.run_retrieval_eval
    python -m evaluation.scripts.run_retrieval_eval --rerank   # also downloads the cross-encoder

"hybrid" is the shipped pipeline. The other methods are baselines and experiments.
"""

import argparse
import json
import re
from collections.abc import Callable
from dataclasses import replace
from importlib.metadata import version
from pathlib import Path
from statistics import mean

import numpy as np

from evaluation.scripts.metrics import ndcg_at_k, precision_at_k, recall_at_k, reciprocal_rank
from sebi_rag.config import Settings
from sebi_rag.fusion import reciprocal_rank_fusion
from sebi_rag.pipeline import build_retriever
from sebi_rag.retrieval import HybridRetriever, load_encoder

ROOT = Path(__file__).resolve().parents[1]
DEPTH = 25  # candidates taken from each retriever, and the depth used for MRR
KS = (1, 3, 5, 8)
RERANKER = "cross-encoder/ms-marco-MiniLM-L-6-v2"

Ranker = Callable[[str], list[int]]


def windowed_dense(texts: list[str], encoder, size: int = 150, step: int = 120) -> Ranker:
    """Experiment: embed overlapping word windows and score a chunk by its best window.

    The encoder reads 256 tokens, so windows of 150 words let it see almost all of a chunk.
    """
    windows, owners = [], []
    for index, text in enumerate(texts):
        words = text.split()
        for start in range(0, max(1, len(words) - size + step), step):
            windows.append(" ".join(words[start : start + size]))
            owners.append(index)
    embeddings = np.asarray(encoder.encode(windows, normalize_embeddings=True))
    owners = np.asarray(owners)

    def rank(question: str) -> list[int]:
        query = np.asarray(encoder.encode([question], normalize_embeddings=True))[0]
        best = np.full(len(texts), -1.0)
        np.maximum.at(best, owners, embeddings @ query)
        return [int(i) for i in np.argsort(-best)[:DEPTH]]

    return rank


def build_rankers(retriever: HybridRetriever, encoder, rerank: bool) -> dict[str, Ranker]:
    texts = [chunk.text for chunk in retriever.chunks]
    windowed = windowed_dense(texts, encoder)

    def bm25(question: str) -> list[int]:
        return retriever.bm25.rank(question, DEPTH)

    def dense(question: str) -> list[int]:
        return retriever.dense.rank(question, DEPTH)

    def fuse(*rankings: list[int]) -> list[int]:
        return [i for i, _ in reciprocal_rank_fusion(rankings, retriever.rrf_k)][:DEPTH]

    rankers: dict[str, Ranker] = {
        "bm25": bm25,
        "dense": dense,
        "hybrid": lambda question: fuse(bm25(question), dense(question)),
        "dense_windowed": windowed,
        "hybrid_windowed": lambda question: fuse(bm25(question), windowed(question)),
    }
    if rerank:
        from sentence_transformers import CrossEncoder

        model = CrossEncoder(RERANKER)

        def reranked(question: str) -> list[int]:
            candidates = rankers["hybrid"](question)
            scores = model.predict([(question, texts[i]) for i in candidates])
            return [candidates[i] for i in np.argsort(-np.asarray(scores), kind="stable")]

        rankers["hybrid_reranked"] = reranked
    return rankers


def evaluate(ranker: Ranker, questions: list[dict], chunks) -> dict:
    rows = []
    for question in questions:
        ranking = ranker(question["question"])
        ids = [chunks[i].id for i in ranking]
        relevant = question["relevant_chunk_ids"]
        rows.append(
            {
                "id": question["id"],
                "ranks_of_relevant": {r: ids.index(r) + 1 if r in ids else None for r in relevant},
                "top_8": [
                    {"id": chunks[i].id, "citation": chunks[i].citation} for i in ranking[:8]
                ],
                "recall": {k: recall_at_k(ids, relevant, k) for k in KS},
                "precision": {k: precision_at_k(ids, relevant, k) for k in KS},
                "ndcg": {k: ndcg_at_k(ids, relevant, k) for k in KS},
                "rr": reciprocal_rank(ids, relevant),
                "top_1_provision": question["expected_provision"]
                in re.split(r"[;,] ", chunks[ranking[0]].citation),
            }
        )
    return {
        "mrr@25": mean(row["rr"] for row in rows),
        "top_1_provision_accuracy": mean(row["top_1_provision"] for row in rows),
        **{
            f"{name}@{k}": mean(row[name][k] for row in rows)
            for name in ("recall", "precision", "ndcg")
            for k in KS
        },
        "questions": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pdf", type=Path, default=Settings.pdf_path)
    parser.add_argument("--embedding-model", default=Settings.embedding_model)
    parser.add_argument("--rerank", action="store_true", help="also test the cross-encoder")
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "retrieval.json")
    args = parser.parse_args()

    settings = replace(Settings(), pdf_path=args.pdf, embedding_model=args.embedding_model)
    dataset = json.loads((ROOT / "dataset" / "questions.json").read_text(encoding="utf-8"))
    questions = [q for q in dataset["questions"] if q["answerable"]]
    encoder = load_encoder(settings.embedding_model)
    retriever = build_retriever(settings, encoder)

    results = {
        name: evaluate(ranker, questions, retriever.chunks)
        for name, ranker in build_rankers(retriever, encoder, args.rerank).items()
    }
    packages = ("sentence-transformers", "torch", "rank-bm25", "faiss-cpu", "pymupdf")
    report = {
        "questions": len(questions),
        "chunks": len(retriever.chunks),
        "embedding_model": Path(settings.embedding_model).name,
        "candidates": settings.candidates,
        "rrf_k": settings.rrf_k,
        "versions": {package: version(package) for package in packages},
        "results": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    columns = ["recall@1", "recall@3", "recall@5", "recall@8", "precision@8", "ndcg@8", "mrr@25"]
    columns.append("top_1_provision_accuracy")
    print("| Method | " + " | ".join(columns) + " |")
    print("|---" * (len(columns) + 1) + "|")
    for name, result in results.items():
        print(f"| {name} | " + " | ".join(f"{result[c]:.3f}" for c in columns) + " |")


if __name__ == "__main__":
    main()
