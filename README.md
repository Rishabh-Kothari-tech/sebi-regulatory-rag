# SEBI Regulatory RAG

Ask a question about India's listing rules and get an answer that cites the regulation and the PDF page.

The project covers one document: the **SEBI (Listing Obligations and Disclosure Requirements) Regulations, 2015**, amended up to 22 January 2026. It began as a Colab notebook. This repository holds the tested version, together with the bugs, failed experiments and measurements behind it.

> A study project, not legal advice. SEBI has published [a later version of these regulations](https://www.sebi.gov.in/legal/regulations/jul-2026/securities-and-exchange-board-of-india-listing-obligations-and-disclosure-requirements-regulations-2015-last-amended-on-july-14-2026-_102974.html).

## Results at a glance

Retrieval on 25 questions, each checked against the PDF:

| Method | Recall@1 | Recall@5 | Recall@8 | MRR@25 |
|---|---:|---:|---:|---:|
| BM25 | 0.46 | 0.82 | 0.96 | 0.651 |
| Dense (MiniLM) | 0.36 | 0.70 | 0.86 | 0.528 |
| **Hybrid with RRF (used here)** | 0.36 | **0.94** | 0.94 | 0.627 |

The hybrid is best at five chunks, and BM25 alone is better on the other three columns. The dataset is small, so read these as early signals. [Full results and caveats](docs/evaluation.md)

Generated answers have been checked against the PDF on four questions only, which is too few for a score. All four came from the fallback model, because the primary was unavailable:

| Question about | Expected | Outcome |
|---|---|---|
| Deadlines for disclosing material events | Regulation 30(6) | Correct, with one provision that was not needed |
| How long disclosures stay on the website | Regulation 30(8) | **Partial.** Five years is right, but Regulations 87B(5) and 51(3) were cited too |
| Re-classifying a promoter as public | Regulation 31A | **Partial.** The main steps are right, but one exception is misread and some citations are to replaced text |
| Duties after a material event is disclosed | Regulation 30(7) | Correct |

[What was asked, retrieved and learned](docs/answer_tests.md)

## The problem

Listed companies in India must meet strict deadlines, and similar rules apply to different kinds of entity. "Disclose within twenty four hours" appears in rules for ordinary companies, for promoter re-classification and for security receipts. Picking the wrong one gives a confident, wrong answer.

A general chatbot may use an old version, invent a deadline, or give nothing to check. Retrieval-augmented generation (RAG) gives the model the actual provisions and lets each claim point to a page. The document can also be updated without training a model.

## Features

- Chunks that follow regulations and sub-regulations, so provisos stay with their rule
- Page numbers taken from character offsets, not from text search
- BM25 and dense retrieval, combined with Reciprocal Rank Fusion
- Provision labels corrected for schedules and footnotes
- A prompt that asks for the governing provision, citations, and a clear statement when the context is not enough
- Gemini with retry and a fallback model, so a busy provider does not mean no answer
- An evaluation dataset whose quotes are tested against the PDF

## Architecture

```mermaid
flowchart LR
    PDF["LODR PDF"] --> EX["Extract text<br/>keep page offsets"]
    EX --> CH["Chunk by<br/>sub-regulation"]
    CH --> BM["BM25"]
    CH --> DE["MiniLM + FAISS"]
    Q["Question"] --> BM
    Q --> DE
    BM -->|top 25| RRF["RRF<br/>k = 60"]
    DE -->|top 25| RRF
    RRF -->|top 8| LLM["Gemini"]
    Q --> LLM
    LLM --> A["Answer with<br/>[Source N] citations"]
```

1. **Extract.** PyMuPDF reads 231 pages into one text and records where each page starts.
2. **Chunk.** The text is split at regulations and sub-regulations and packed to about 3,500 characters, which gives 471 chunks.
3. **Retrieve.** BM25 finds exact terms. Dense search finds similar meaning. Each returns 25 chunks.
4. **Fuse.** RRF adds `1 / (60 + rank)` from each list. It uses positions, because the two kinds of score cannot be compared.
5. **Answer.** Eight chunks go to Gemini, each with its provision and pages. If `gemini-3.8-flash` keeps returning server errors such as `503 UNAVAILABLE`, the same prompt goes to `gemini-3.5-flash-lite`, and the output says which model answered. [Why](docs/design_decisions.md#dd-13-model-fallback)

**Finding a provision and understanding it are separate jobs.** Retrieval decides what the model can see. The model then decides which of the eight provisions applies. It cannot recover one that retrieval missed, so retrieval is measured on its own.

More in [architecture](docs/architecture.md) and [design decisions](docs/design_decisions.md).

| Part | Tool |
|---|---|
| PDF text | PyMuPDF |
| Lexical search | rank-bm25 |
| Embeddings | sentence-transformers, `all-MiniLM-L6-v2` |
| Vector search | FAISS, exact inner product |
| Generation | Gemini through `google-genai`: `gemini-3.8-flash`, then `gemini-3.5-flash-lite` |
| Quality | pytest, ruff, GitHub Actions |

## What went wrong, and what it taught

**A reranker mistook similar wording for the applicable rule.** For a question about disclosure deadlines, the right provision (Regulation 30(6)) was 4th after fusion. The cross-encoder `ms-marco-MiniLM-L-6-v2` moved it down to 7th and put promoter re-classification (Regulation 31A) first, because that text sounds almost the same as the question. With five chunks sent to the model, the answer would have been lost, so the reranker was removed. This is one model on one question, not proof against rerankers: a later test on 25 questions found that it helped 9 and hurt 3. It stays out of the pipeline, as a recorded experiment to repeat on a larger dataset. [Experiment](docs/retrieval_experiments.md#experiment-2-cross-encoder-reranking)

**Citations pointed to page "231-1".** Pages were found by searching for each chunk's text. An earlier fix had changed that text slightly, so for 150 of 471 chunks the search failed and returned -1, which was read as the last page. Chunks now carry their offsets from the start. [Analysis](docs/challenges_and_solutions.md#1-wrong-page-numbers)

**Half of the provision labels were wrong.** Item 7 of Schedule III was labelled "Regulation 7", and footnote dates became "Regulation 01". 236 of 471 labels were corrected. [Details](docs/challenges_and_solutions.md#2-the-heading-regex-mislabels-provisions)

**A stricter prompt did not stop over-citation.** The prompt tells the model not to list regulations that are not needed. Asked how long disclosures must stay on the website, it still cited matching rules for security receipts and debt securities. The right chunk was already 1st, so this was not a retrieval failure. [Test 2](docs/answer_tests.md#test-2-website-disclosure-retention)

**An answer cited a rule that no longer exists.** Old wording sits in the PDF's footnotes, and the chunks include it. Asked about promoter re-classification, the model gave wording that was replaced in 2018 as current law. The citation was faithful and the statement was wrong. [Test 3](docs/answer_tests.md#test-3-promoter-re-classification)

**The embedding model skips the end of long chunks.** It reads 256 tokens, and 181 chunks are longer. An experiment with overlapping windows raised recall@5 from 0.94 to 0.98 and MRR from 0.63 to 0.73. It is not in the pipeline yet. [Experiment](docs/retrieval_experiments.md#experiment-3-embedding-windows)

The [engineering journey](docs/engineering_journey.md) tells the whole story in order.

## Example

> **What is the timeline for listed entities to disclose material events to stock exchanges?**
>
> - **Board meeting decisions:** within thirty minutes from the closure of the meeting [Source 4]
> - **Events from within the listed entity:** within twelve hours [Source 4]
> - **Events not from within the listed entity:** within twenty-four hours [Source 4]
> - **Certain litigation claims:** within seventy-two hours of receiving the notice [Source 4]
>
> `[Source 4] Regulation 30 | Pages 57-59`

This is shortened from an answer recorded in the notebook, with an earlier prompt and five chunks. The [full answer](examples/sample_output.md) is included with a check against the PDF. For more questions to try, see the [evaluation dataset](evaluation/dataset/questions.json).

## Getting started

You need Python 3.10 or later, the source PDF, and a [Gemini API key](https://aistudio.google.com/apikey) if you want written answers.

```bash
git clone https://github.com/Rishabh-Kothari-tech/sebi-regulatory-rag.git
cd sebi-regulatory-rag
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Download the PDF and save it as `data/sebi_lodr.pdf`. [data/README.md](data/README.md) has the official link and numbers to check your copy against.

```bash
sebi-rag index                                             # build the index, once
sebi-rag search "When are quarterly results due?"          # retrieved chunks, no API key

export GEMINI_API_KEY="your-key"                           # Windows PowerShell: $env:GEMINI_API_KEY="your-key"
sebi-rag ask "When are quarterly results due?"
```

The first run downloads the embedding model. For the exact versions behind the results, run `pip install -r requirements.txt` first. All settings are in [`config.py`](src/sebi_rag/config.py), and `sebi-rag --help` lists the options.

```bash
pytest                                                     # tests that need the PDF are skipped without it
python -m evaluation.scripts.run_retrieval_eval            # repeat the measurements
```

## Repository

```text
src/sebi_rag/     the package: ingestion, parsing, chunking, citations, retrieval, fusion, generation
tests/            unit tests, plus checks against the real PDF
evaluation/       questions, metrics, scripts and recorded results
notebooks/        the prototype, development log and answer tests
docs/             architecture, decisions, experiments, challenges, evaluation
examples/         one recorded answer, checked against the source
data/             where you put the PDF (not included)
```

## Limitations and next steps

- One document, one version. No circulars and no other SEBI regulations.
- Footnotes with old wording are mixed into the text, so a superseded rule can reach the model.
- Similar provisions for different entities still compete. One question of 25 misses its provision completely.
- The model can cite similar provisions that do not apply. Citations are not verified when it answers.

Next: separate footnotes from the main text, grade answers to the full question set, embed long chunks in windows, and check citations before showing an answer. See [limitations and roadmap](docs/limitations_and_roadmap.md).

## Source and acknowledgements

The regulations are published by the [Securities and Exchange Board of India](https://www.sebi.gov.in/legal/regulations/jan-2026/securities-and-exchange-board-of-india-listing-obligations-and-disclosure-requirements-regulations-2015-last-amended-on-january-22-2026-_99375.html). This project is not affiliated with SEBI. The PDF is not redistributed, and short excerpts are quoted with their page numbers.

Built by Rishabh Kothari with AI assistance, as described in [how this repository was built](docs/development.md). The code is under the [MIT licence](LICENSE).
