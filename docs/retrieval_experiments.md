# Retrieval experiments

Experiments 1 and 2 were first run in the original notebook, on one question. The second part of experiment 2, experiment 3, and the comparison in [evaluation.md](evaluation.md) were run in this repository.

The question used in the notebook:

> What is the timeline for listed entities to disclose material events to stock exchanges?

## The right answer

Regulation 30(6), on page 58 of the source PDF, in chunk `LODR_2015_64` (pages 57-59):

| Situation | Deadline |
|---|---|
| Decision taken at a board meeting | 30 minutes from the close of the meeting |
| Board meeting closing after normal trading hours, more than three hours before the next trading day's normal hours begin | 3 hours from the close of the meeting |
| Event from within the listed entity | 12 hours from the event |
| Event not from within the listed entity | 24 hours from the event |
| Claims in non-tax litigation or disputes, if the information is kept in the structured digital database | 72 hours from receipt of the notice |
| Events with their own timeline in Part A of Schedule III | That timeline |

If a board meeting runs over more than one day, financial results are due within 30 minutes or three hours, as applicable, of the close of the meeting on the day they were considered. A disclosure made after the timeline must explain the delay.

This is a summary for judging retrieval, not legal advice.

## Experiment 1: tracing one chunk through retrieval

| Stage | Rank of `LODR_2015_64` | Score |
|---|---:|---:|
| BM25 | 3 | 21.36 |
| Dense | 6 | 0.606 |
| RRF | 4 | 0.03102 |

The RRF score can be checked by hand: 1/(60+3) + 1/(60+6) = 0.03102.

| Fused rank | Chunk | Provision | RRF score | Why it is not the main answer |
|---:|---|---|---:|---|
| 1 | `LODR_2015_65` | Regulation 30(7) onwards | 0.03252 | Updates and website hosting, not the first deadline |
| 2 | `LODR_2015_208` | Regulation 87B | 0.03150 | Applies to listed security receipts |
| 3 | `LODR_2015_74` | Regulation 31A(8) | 0.03105 | Applies to promoter re-classification |
| **4** | **`LODR_2015_64`** | **Regulation 30(5)-(6)** | **0.03102** | **This is the answer** |
| 5 | `LODR_2015_62` | Regulation 30(1) onwards | 0.02951 | Defines which events are material |

**Reading.** This is not a failure of RRF. The target was in the top five and reached the model. The chunks above it use the same words, "events", "disclosed", "stock exchanges", "twenty four hours", but apply to other entities or other steps. Text similarity cannot tell which rule applies.

The two recorded Gemini answers used these five chunks and based the main answer on source 4. The first of them also gave the Regulation 31A and 87B deadlines sections of their own, which a reader could take as part of the general rule.

The refactored code gives the same ten chunks in the same order with the same scores. The dense score was measured in this repository; the other values are in the notebook output.

## Experiment 2: cross-encoder reranking

**Hypothesis.** A cross-encoder reads the question and the chunk together, so it should move the governing provision up.

### Part 1: one question, in the notebook

**Setup.** `cross-encoder/ms-marco-MiniLM-L-6-v2` scored the top 25 fused chunks.

| New rank | Fused rank | Chunk | Provision | Score |
|---:|---:|---|---|---:|
| 1 | 3 | `LODR_2015_74` | Regulation 31A | 7.9536 |
| 2 | 2 | `LODR_2015_208` | Regulation 87B | 6.3672 |
| 3 | 1 | `LODR_2015_65` | Regulation 30 | 6.2279 |
| 4 | 9 | `LODR_2015_187` | Regulation 68 | 5.6057 |
| 5 | 5 | `LODR_2015_62` | Regulation 30 | 5.4250 |
| 6 | 13 | `LODR_2015_245` | Schedule III | 5.3297 |
| **7** | **4** | **`LODR_2015_64`** | **Regulation 30(5)-(6)** | **5.1424** |

**Result.** The hypothesis failed for this question. The target dropped from 4th to 7th. With five chunks passed on, reranking would have removed the answer from the context.

**Possible reasons.** None of these has been tested:

- *Relevance is not applicability.* Regulation 31A(8) opens with "The following events shall deemed to be material events and shall be disclosed by the listed entity to the stock exchanges... not later than twenty four hours". It nearly repeats the question. It covers only promoter re-classification.
- *The model was trained on web search.* MS MARCO rewards a passage that looks like an answer to a search query. It does not teach a model to check who a rule applies to.
- *The target chunk is noisy.* It opens with sub-regulation (5) and several footnotes. Regulation 31A(8) is a short chunk with nothing else in it. Part of this result may be a chunking problem.

**Decision.** The reranker was removed. It added a model and a step, and made the one observed case worse. This says something about this model on this question. It does not show that rerankers in general are ineffective.

### Part 2: all 25 questions, in this repository

One question cannot settle this, so the same model was run on the whole evaluation dataset. It gave the same seven scores for the notebook's question, to four decimals.

| Method | Recall@1 | Recall@5 | Recall@8 | nDCG@8 | MRR@25 |
|---|---:|---:|---:|---:|---:|
| Hybrid, as shipped | 0.36 | 0.94 | 0.94 | 0.701 | 0.627 |
| Hybrid, reranked | 0.58 | 0.90 | 0.98 | 0.807 | 0.764 |

| Rank of the first relevant chunk | Questions |
|---|---:|
| Better after reranking | 9 |
| The same | 13 |
| Worse after reranking | 3 |

The largest gain is the question the shipped pipeline misses: Regulation 29, on board meeting notice, goes from 17th to 2nd. The losses are material event timelines (4th to 7th), record date for dividends (1st to 3rd) and dividend policy (3rd to 8th). Recall@5 falls.

**Reading.** The notebook's question was one of the three cases that got worse. The observation was real, but it was not typical. On this dataset the general-purpose reranker helps more often than it hurts.

**Status.** Removed from the pipeline and kept only as an experiment, behind the `--rerank` option of the evaluation script. The failure it was removed for is real: a similar but inapplicable provision can be put first, and the right one can fall out of the context. The wider result means the reranker cannot be called harmful overall. With 25 questions, 9 gains and 3 losses are suggestive, not conclusive, so rerankers are worth testing again on a larger dataset.

Two limits hold for any result. A reranker only reorders what it is given, so it cannot recover a chunk that was not retrieved. And a high score does not show that a rule applies.

## Experiment 3: embedding windows

**Problem.** `all-MiniLM-L6-v2` reads 256 tokens. 181 of 471 chunks are longer, so part of their text has no effect on dense search.

**Setup.** Each chunk was split into windows of 150 words, moving 120 words at a time. A chunk scored as high as its best window. Chunks, BM25 and fusion stayed the same.

| Method | Recall@1 | Recall@5 | Recall@8 | nDCG@8 | MRR@25 |
|---|---:|---:|---:|---:|---:|
| Dense, as shipped | 0.36 | 0.70 | 0.86 | 0.601 | 0.528 |
| Dense, windows | 0.42 | 0.90 | 0.94 | 0.707 | 0.649 |
| Hybrid, as shipped | 0.36 | 0.94 | 0.94 | 0.701 | 0.627 |
| Hybrid, windows | 0.50 | 0.98 | 0.98 | 0.779 | 0.725 |

**Result.** Every metric in the table improved. The question the shipped hybrid missed, on board meeting notice, moved from 17th to 5th. A few questions got worse: the payment certificate question dropped from 2nd to 4th, for example.

**Decision.** Not shipped. The window size was chosen once and not tuned, but 25 questions written by the same project are too few to change the default. It is the first candidate for the next version.
