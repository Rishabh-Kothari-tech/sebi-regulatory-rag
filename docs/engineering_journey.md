# Engineering journey

This is the order in which the project was built. Stages 1 to 9 happened in Colab and are reconstructed from the notebooks in `notebooks/` and the author's notes. The notebooks carry no dates, so none are given. Stage 10 is the work in this repository, and its commit dates are real.

```mermaid
flowchart LR
    subgraph A["Build"]
        direction TB
        S1["1. Why RAG"] --> S2["2. Extract the PDF"] --> S3["3. Chunk by structure and size"]
        S3 --> S4["4. BM25 and dense search"] --> S5["5. Fuse with RRF"] --> S6["6. Add Gemini"]
    end
    subgraph B["Debug"]
        direction TB
        F1{{"Answer cites pages 231-1"}} --> S7["7. Fix pages, trace one query"]
        S7 --> S8["8. Try a cross-encoder"] --> F2{{"Right provision drops from rank 4 to 7"}}
        F2 --> S9["9. Remove it, revise the prompt"]
    end
    subgraph C["Harden"]
        direction TB
        S10["10. Refactor"] --> S11["Test against the notebook"] --> S12["Measure on 25 questions"]
    end
    A --> B --> C
```

## 1. The problem

A general chatbot answering "when must we disclose this event?" has three problems. It may rely on an outdated version of the regulation, it may state a deadline that does not exist, and it gives the reader nothing to check. In a regulated setting, an answer that cannot be traced to a provision is not usable even when it is right.

RAG fits because the source is a known, finite document. The model gets the relevant provisions with the question, and each claim can point to a page. The document can also be replaced when it is amended, without training a model.

Regulatory text needs more care than ordinary text. Meaning depends on structure: a proviso can reverse the rule above it, and a clause such as "(ii) twelve hours" means nothing without its parent. Many provisions also use almost the same words for different entities.

The first design was plain: extract, chunk, retrieve, ask. It had no evaluation and no check that page numbers were right.

## 2. PDF extraction

PyMuPDF extracted text from all 231 pages, 677,447 characters in total. The pages were joined into one string, with a table recording where each page began.

A regular expression then found headings such as `30. (1)` and `SCHEDULE III`, which gave 375 sections. It was quick to write, and its weaknesses only became clear later.

## 3. Chunking

The goal was a mix of legal structure and size: split at regulations and sub-regulations, keep provisos with their rule, and stay near 3,500 characters.

**What was built:** sections are split only where a line starts with a marker such as `(6)`, and neighbouring sub-regulations are packed together up to the limit. A long sub-regulation is never cut, so its clauses and provisos stay with it. This produced 471 chunks. Thirty are over the limit, the longest at 20,296 characters.

**What was not built:** parent-child chunking, clause-level splitting, or separation of footnotes from the main text. Those are on the [roadmap](limitations_and_roadmap.md).

An assertion then failed because one chunk was empty. The fix was to drop blank parts before joining them. It worked, and it also caused the page bug in stage 7.

## 4. Two retrievers

BM25 scores exact words, which suits terms like "record date" or "31A". Dense search with `all-MiniLM-L6-v2` and FAISS compares meaning, which helps when the question and the regulation use different words. For the first test question the two lists agreed on some chunks and differed on others, which was the argument for combining them.

## 5. Fusion

BM25 scores ran from about 20 to 25 on that question and cosine similarities from about 0.61 to 0.69. Adding them would let BM25 decide everything. Reciprocal Rank Fusion ignores scores and uses positions, so no scaling is needed. The top 25 from each list were combined with k = 60.

## 6. Gemini

The model configured in the notebook was `gemini-3.8-flash`. Three separate failures followed, and they had different causes:

1. `401 UNAUTHENTICATED`: the stored API key was not accepted. The suggested remedy was a new key.
2. A Colab Secrets timeout: the notebook could not read the secret, so Gemini was never contacted. The key was entered with `getpass` instead.
3. `503 UNAVAILABLE`: the model was overloaded. This was a problem at the provider, not in retrieval or in the code.

For the 503, the log adds three attempts with growing waits and then a second model. All three attempts on `gemini-3.8-flash` failed, and **`gemini-3.5-flash-lite` produced both answers in that log**.

## 7. Two investigations

**Pages.** The first answer was reasonable, but its sources read `Pages 231-1`. A range that ends before it starts pointed to metadata, not to the model. Pages were being found by searching for the chunk text in the document. Chunks now keep their offsets from the start. The [full analysis](challenges_and_solutions.md#1-wrong-page-numbers) shows a cause that was not understood at the time.

**Ranking.** The next question was why other regulations ranked above the one that answered the question. Tracing chunk `LODR_2015_64`, which holds Regulation 30(6), gave BM25 rank 3, dense rank 6 and fused rank 4. Retrieval had worked. The chunks above it were related, and it was inside the top five.

## 8. Reranking

A cross-encoder was tried on the top 25 fused results to move the right provision up. It moved it down, from 4 to 7, and put promoter re-classification first. [The experiment](retrieval_experiments.md#experiment-2-cross-encoder-reranking) gives the details. The component was removed. Stage 10 shows that this question was not typical.

## 9. The simpler design

The prototype notebook ends by sending eight chunks and a prompt that asks the model to separate the governing provision from similar ones.

This version was not proven in the notebook. Its only recorded call ended in another 503, and by then the retry and fallback code had been dropped. The answers in the development log come from the earlier version, with five chunks and a shorter prompt.

A later notebook, `03_answer_tests.ipynb`, rewrote the prompt again, brought the fallback back and asked four questions. The primary model was unavailable each time, so the fallback answered. Each answer used the expected provision, but one listed rules for other entities and one cited a footnote that is no longer law. [Answer tests](answer_tests.md) has the details.

## 10. This repository

The notebook became a package, with the notebook's output used as the test of correctness. Refactoring and measuring then showed five things the notebook had not:

- The main cause of the page bug was text that could not be found at all, not repeated text.
- 236 of 471 section labels needed correcting.
- The embedding model never reads the end of 181 chunks.
- On 25 questions, the hybrid finds the provision in the top five more often than BM25 alone, but it is not better on every metric.
- The reranker that was removed helps more questions than it hurts (9 against 3).

[How the repository was built](development.md) covers the workflow and the use of AI assistance.
