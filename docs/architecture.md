# Architecture

## Pipeline

```mermaid
flowchart TD
    PDF["SEBI LODR PDF<br/>(supplied by the user)"] --> ING["ingestion.py<br/>text + page start offsets"]
    ING --> PAR["parsing.py<br/>find headings by regex"]
    PAR --> CHK["chunking.py<br/>split at sub-regulations, pack to 3,500 characters"]
    PAR --> CIT["citations.py<br/>correct the provision label"]
    CIT --> CHK
    CHK --> BM["BM25 index"]
    CHK --> EMB["MiniLM embeddings<br/>FAISS inner product"]
    Q["Question"] --> BM
    Q --> EMB
    BM -->|top 25| RRF["fusion.py<br/>Reciprocal Rank Fusion, k = 60"]
    EMB -->|top 25| RRF
    RRF -->|top 8 chunks| PR["prompts.py<br/>numbered sources with provision and pages"]
    Q --> PR
    PR --> LLM["generation.py<br/>Gemini, with retry and fallback"]
    LLM --> ANS["Answer with [Source N] citations"]
    RRF -.->|"experiment only"| CE["Cross-encoder reranker<br/>tested, then REMOVED"]
    classDef removed fill:#f3f3f3,stroke:#999,color:#666,stroke-dasharray: 5 5
    class CE removed
```

The dashed box is not part of the pipeline. A cross-encoder was tested on the 25 fused candidates and taken out, and nothing in `src/sebi_rag/` loads it. [Experiment 2](retrieval_experiments.md#experiment-2-cross-encoder-reranking) has the results.

## Modules

| Module | Responsibility |
|---|---|
| `config.py` | Every setting, with the notebook's values as defaults |
| `ingestion.py` | PDF to one string, plus the offset where each page starts |
| `parsing.py` | Heading regex, unchanged from the notebook |
| `citations.py` | Corrects labels for schedule items and footnotes |
| `chunking.py` | Offset-based chunks and their metadata |
| `retrieval.py` | BM25, dense and hybrid retrieval, and the embedding cache |
| `fusion.py` | Reciprocal Rank Fusion |
| `prompts.py` | Answer instructions and source headers |
| `generation.py` | Gemini client, retry and fallback |
| `pipeline.py` | Connects the steps |
| `cli.py` | `index`, `search` and `ask` commands |

## How a page number survives

```mermaid
flowchart LR
    A["Page texts"] --> B["Joined text<br/>+ start offset of each page"]
    B --> C["Chunk = (start, end)<br/>offsets into the joined text"]
    C --> D["page_at(start), page_at(end - 1)"]
    D --> E["Chunk metadata"]
    E --> F["Retrieved source"]
    F --> G["Header in the prompt"]
    G --> H["[Source N] in the answer"]
```

A citation is only as good as the weakest step in this chain. The notebook lost the position at the second step and searched for it afterwards, which is where the wrong pages came from.

## What the LLM does, and does not do

Eight chunks go to the model in fused order. The prompt asks it to find the provision that answers the question, leave out regulations that are not needed, answer from the context alone, and say when the context is not enough.

Retrieval and understanding are separate steps. Retrieval compares text and decides which provisions the model sees. The model reads them and decides which one applies.

This is context selection by prompt. It is not a reranker and has not been evaluated as one. [Four answers](answer_tests.md) have been checked against the PDF. Its limits:

- It can still pick the wrong provision, or cite similar ones next to the right one, as in [test 2](answer_tests.md#test-2-website-disclosure-retention).
- It cannot use a provision that retrieval missed.
- Eight chunks bring more distractors and more tokens than five.
- A prompt can ask for legal accuracy but cannot guarantee it.

## Differences from the notebook

| Change | Reason | Effect on ranking |
|---|---|---|
| Out-of-range offsets raise an error | The notebook returned the last page, which hid the page bug | None |
| Corrected provision labels | Half of the labels were wrong or differently formatted ([details](challenges_and_solutions.md#2-the-heading-regex-mislabels-provisions)) | None, because labels are not indexed |
| Prompt instructions updated | They now match the latest notebook, [`03_answer_tests.ipynb`](../notebooks/03_answer_tests.ipynb), and a test keeps them the same | None |
| Retries before the fallback | The latest notebook switches model after one 503. The package makes three attempts first, and also retries other 5xx errors | None |
| Prompt headers use the corrected label | So that the model cites the right provision | None. It does change the prompt, and no Gemini run of this package has been recorded |
| BM25 is rebuilt at start, not pickled | It is fast, and loading a pickle can execute code | None |
| Embeddings are cached under a hash of the text and model | Avoids using stale vectors after a change | None |

With these changes, the top ten fused results for the notebook's test question match the recorded output in order and in score.
