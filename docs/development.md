# How this repository was built

## What is original and what came later

The project was designed and prototyped by Rishabh Kothari in Google Colab, with help from an AI assistant for code and debugging. The [development log](../notebooks/02_development_log.ipynb) includes that assistant's advice.

This repository was then built from the notebooks, also with AI assistance: the audit, the refactoring, the tests, the evaluation and this documentation. Commits are made under Rishabh's account as the owner and maintainer. That does not mean every line was written by hand.

The commit history covers the refactoring only. It has not been backdated to look like the original development.

## Pull request order

| Order | Branch | Content |
|---:|---|---|
| - | `main` | Licence, ignore rules, original notebooks |
| 1 | `feat/ingestion-and-chunking` | PDF extraction, headings, chunks, page mapping |
| 2 | `feat/hybrid-retrieval` | BM25, dense search, RRF |
| 3 | `feat/gemini-generation` | Prompt, Gemini, pipeline, command line |
| 4 | `fix/citation-labels` | Corrected provision labels |
| 5 | `feat/evaluation` | Dataset, metrics, results |
| 6 | `docs/engineering-documentation` | README and `docs/` |
| 7 | `docs/answer-tests-and-decisions` | Four answer tests, reranker status, fallback decision |
| 8 | `feat/answer-evidence` | Latest notebook, its prompt, answers checked against the PDF |

The reranker has no pull request of its own. It was tested and dropped in the notebook, so adding it here only to remove it would invent history. The later test on 25 questions is part of the evaluation.

## Layout choices

- **No separate copy of the notebook.** All originals are kept, cleaned of personal details. A rewritten notebook would duplicate the package.
- **Limitations and roadmap share a file,** because each limitation leads to a roadmap item.
- **No project overview file.** The README covers it.
- **Diagrams are Mermaid,** so they render on GitHub and show up in diffs. There are no screenshots, because there is no interface to show.
- **No issue templates.** There is one maintainer.

## Working on the code

```bash
pip install -e ".[dev]"
ruff check .
pytest
```

Tests use a fake encoder and a fake Gemini client. Those that need the PDF are skipped if `data/sebi_lodr.pdf` is absent, which is the case in CI. Set `SEBI_PDF` to use a file in another place.

Any change to chunking, retrieval, prompts or models should come with a new evaluation run, including when the numbers get worse.
