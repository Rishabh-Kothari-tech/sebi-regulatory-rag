"""Command line: ``sebi-rag index | search | ask``."""

import argparse
import logging
import sys
from dataclasses import replace
from pathlib import Path

from .config import Settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sebi-rag", description="Ask questions about the SEBI LODR Regulations, 2015."
    )
    parser.add_argument("--pdf", type=Path, default=Settings.pdf_path)
    parser.add_argument("--index-dir", type=Path, default=Settings.index_dir)
    parser.add_argument(
        "--embedding-model",
        default=Settings.embedding_model,
        help="model name, or a path to a local copy",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("index", help="build the index and print its size")
    for name, text in (
        ("search", "show retrieved chunks; needs no API key"),
        ("ask", "answer with Gemini; needs GEMINI_API_KEY"),
    ):
        command = commands.add_parser(name, help=text)
        command.add_argument("question")
        command.add_argument("-k", "--top-k", type=int, default=Settings.top_k)
    return parser


def print_sources(sources) -> None:
    for number, source in enumerate(sources, 1):
        chunk = source.chunk
        print(
            f"[Source {number}] {chunk.citation} | Pages {chunk.page_start}-{chunk.page_end} "
            f"| {chunk.id} | RRF {source.score:.5f}"
        )


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    settings = replace(
        Settings(),
        pdf_path=args.pdf,
        index_dir=args.index_dir,
        embedding_model=args.embedding_model,
        top_k=getattr(args, "top_k", Settings.top_k),
    )

    # Imported here so that --help does not load the ML libraries
    from .pipeline import answer_question, build_retriever

    try:
        retriever = build_retriever(settings)
        if args.command == "index":
            print(f"Indexed {len(retriever.chunks)} chunks in {settings.index_dir}")
        elif args.command == "search":
            print_sources(retriever.retrieve(args.question, settings.top_k))
        else:
            answer = answer_question(args.question, retriever, settings)
            print(f"{answer.text}\n\nModel: {answer.model}\n")
            print_sources(answer.sources)
    except (FileNotFoundError, RuntimeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
