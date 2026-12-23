# Design decisions

| ID | Decision | Status |
|---|---|---|
| [DD-01](#dd-01-pdf-extraction) | PyMuPDF text extraction | Accepted |
| [DD-02](#dd-02-page-metadata) | Pages from character offsets | Accepted |
| [DD-03](#dd-03-structure-aware-chunking) | Chunk at sub-regulations | Provisional |
| [DD-04](#dd-04-bm25-retrieval) | BM25 | Accepted |
| [DD-05](#dd-05-dense-retrieval) | MiniLM and FAISS | Provisional |
| [DD-06](#dd-06-hybrid-retrieval) | Use both retrievers | Accepted |
| [DD-07](#dd-07-reciprocal-rank-fusion) | RRF, k = 60 | Accepted |
| [DD-08](#dd-08-cross-encoder-reranking) | Try a cross-encoder | Tested, not adopted |
| [DD-09](#dd-09-removing-the-reranker) | Remove it | In force |
| [DD-10](#dd-10-llm-based-context-selection) | Let the LLM choose among 8 chunks | Provisional |
| [DD-11](#dd-11-citations) | Numbered sources with provision and pages | Accepted |
| [DD-12](#dd-12-parent-child-retrieval) | Parent-child retrieval | Planned, not implemented |
| [DD-13](#dd-13-model-fallback) | Fall back to a second Gemini model | Accepted |

## DD-01: PDF extraction

**Problem.** Get text and page numbers out of a 231-page PDF.

**Options considered.** PyMuPDF, a layout-aware parser, or OCR.

**Selected approach.** PyMuPDF plain text, one page at a time.

**Why it was selected.** The PDF has real text, so OCR is not needed. PyMuPDF is fast and returns pages separately.

**Alternatives rejected.** OCR would add errors. A layout parser could separate footnotes and tables, but was not tried.

**Trade-offs.** Simple and fast. Footnotes, page numbers and table cells end up in the text.

**Evidence from experiments.** 231 pages and 677,447 characters, the same in the notebook and in this package.

**Current status.** Accepted.

## DD-02: Page metadata

**Problem.** Each chunk needs the pages it came from.

**Options considered.** Search for the chunk text afterwards, chunk each page separately, or keep offsets.

**Selected approach.** Keep start and end offsets, and look up the page from them.

**Why it was selected.** An offset has exactly one page. Searching depends on the text being unchanged and unique.

**Alternatives rejected.** Searching gave 153 wrong page ranges out of 471. Chunking by page would cut provisions that cross pages, as Regulation 30(6) does with its surrounding chunk.

**Trade-offs.** Chunk text must stay an exact slice of the source, so cleaning has to happen without moving offsets.

**Evidence from experiments.** [Challenge 1](challenges_and_solutions.md#1-wrong-page-numbers), and the tests in `test_page_mapping.py`.

**Current status.** Accepted.

## DD-03: Structure-aware chunking

**Problem.** Fixed-size chunks can separate a deadline from its condition, or a proviso from its rule. Very large chunks blur the topic, and very small ones lose their parent.

**Options considered.** Fixed size with overlap, one chunk per regulation, one per clause, or sub-regulations packed to a size limit.

**Selected approach.** Split at regulations and sub-regulations, then pack neighbours up to 3,500 characters. Never cut a sub-regulation.

**Why it was selected.** Clauses and provisos stay with the rule they change, and the regulation number is known for citation.

**Alternatives rejected.** Fixed size ignores legal structure. One chunk per regulation would be very long. One per clause loses context without a parent link.

**Trade-offs.** Sizes vary widely: the median is 702 characters and the longest 20,296. The limit is in characters, while the embedding model has a limit in tokens.

**Evidence from experiments.** 471 chunks, 30 over the limit. 181 are longer than the embedding model reads. Alternatives have not been compared by measurement.

**Current status.** Provisional. It works, but footnotes and long chunks need attention.

## DD-04: BM25 retrieval

**Problem.** Legal questions often use exact terms such as "record date" or "31A".

**Options considered.** BM25, TF-IDF, or no lexical search.

**Selected approach.** `rank-bm25` (BM25Okapi) over lower-case letters and digits.

**Why it was selected.** It is a strong, explainable baseline and needs no training.

**Alternatives rejected.** TF-IDF does not limit the effect of repeated words or adjust as well for length. Without lexical search, exact terms can be missed.

**Trade-offs.** No understanding of synonyms, and no stemming.

**Evidence from experiments.** The best of the three shipped methods on MRR (0.651), nDCG@8 (0.717) and recall@8 (0.96).

**Current status.** Accepted.

## DD-05: Dense retrieval

**Problem.** People ask in everyday words that the regulation does not use.

**Options considered.** `all-MiniLM-L6-v2`, a larger general model, a legal model, or a hosted API.

**Selected approach.** `all-MiniLM-L6-v2` with normalized vectors in a FAISS `IndexFlatIP`, where the inner product equals cosine similarity.

**Why it was selected.** Small, free, and runs on a CPU. An exact index is enough for 471 vectors.

**Alternatives rejected.** Larger and legal models were not tried. An approximate index would add complexity for no gain at this size.

**Trade-offs.** It reads only 256 tokens, and it was not trained on legal text.

**Evidence from experiments.** The weakest single method (recall@8 of 0.86). Embedding windows raised it to 0.94.

**Current status.** Provisional.

## DD-06: Hybrid retrieval

**Problem.** Each retriever misses questions the other gets right.

**Options considered.** BM25 only, dense only, or both.

**Selected approach.** Take 25 candidates from each and combine them.

**Why it was selected.** The two fail in different places, and the top five matters when context is limited.

**Alternatives rejected.** Dense alone was clearly weaker. BM25 alone is a serious alternative.

**Trade-offs.** An extra model, and lower recall@1 than BM25 alone.

**Evidence from experiments.** Recall@5 of 0.94 against 0.82 for BM25 and 0.70 for dense. On MRR, nDCG@8 and recall@8, BM25 is slightly ahead. [Results](evaluation.md#retrieval-results).

**Current status.** Accepted, to be reviewed with a larger dataset.

## DD-07: Reciprocal Rank Fusion

**Problem.** BM25 scores and cosine similarities are on different scales.

**Options considered.** Add raw scores, normalize and weight them, train a fusion model, or fuse by rank.

**Selected approach.** `RRF(d) = Σ 1 / (k + rank(d))`, with k = 60.

**Why it was selected.** It uses positions only, so there is nothing to scale. The constant k softens the lead of first place: with k = 60, rank 1 is worth 1/61 and rank 10 is worth 1/70, so agreement between lists counts for more than one high position.

**Alternatives rejected.** Raw addition would let BM25 dominate. Weights and trained fusion need labelled data that did not exist.

**Trade-offs.** It ignores how large a score gap is, and gives a weak retriever the same vote as a strong one. It says nothing about legal correctness.

**Evidence from experiments.** The target chunk was 3rd and 6th in the two lists and 4th after fusion. k = 60 is a common default and was not tuned.

**Current status.** Accepted.

## DD-08: Cross-encoder reranking

**Problem.** The governing provision was 4th, below similar ones.

**Options considered.** No reranking, a general cross-encoder, a legal cross-encoder, or an LLM as reranker.

**Selected approach.** Test `cross-encoder/ms-marco-MiniLM-L-6-v2` on the top 25.

**Why it was selected.** It is small, widely used, and reads the question and chunk together.

**Alternatives rejected.** The other options were not tested.

**Trade-offs.** One more model to load, and 25 more model evaluations per question.

**Evidence from experiments.** The target fell from 4th to 7th, and Regulation 31A rose to 1st. On all 25 questions it helped 9 and hurt 3, and MRR rose from 0.627 to 0.764. [Experiment 2](retrieval_experiments.md#experiment-2-cross-encoder-reranking).

**Current status.** Tested, not adopted. It was rejected on one question, and the wider test points the other way.

## DD-09: Removing the reranker

**Problem.** Whether to keep a component that made the observed case worse.

**Options considered.** Keep it, tune it, replace it, or remove it.

**Selected approach.** Remove it. It remains available in the evaluation script only.

**Why it was selected.** With five chunks, reranking would have dropped the answer from the context. A component should earn its place.

**Alternatives rejected.** Tuning and replacing need more labelled questions first.

**Trade-offs.** It gives up a likely improvement. The wider test, run after the decision, favours this reranker on recall@1, recall@8, nDCG@8 and MRR, though not on recall@5.

**Evidence from experiments.** The same as DD-08. The first question supports removal, and the 25-question test does not.

**Current status.** In force. The reranker is kept as a labelled experiment. Rerankers can be tested again when there is a larger dataset.

## DD-10: LLM-based context selection

**Problem.** Several retrieved provisions look relevant and only some apply.

**Options considered.** Send only the top chunk, send five, send eight with instructions, or add a separate selection step.

**Selected approach.** Send eight chunks and ask the model to identify the governing provision first.

**Why it was selected.** The model can use context that a similarity score cannot. Eight chunks also leave room for a relevant one ranked lower.

**Alternatives rejected.** The top chunk alone is right for only 9 of 25 questions. A separate step adds cost and another point of failure.

**Trade-offs.** More tokens and more distractors. The model can still choose wrongly, and cannot use what was not retrieved.

**Evidence from experiments.** In [four checked answers](answer_tests.md), each used the expected provision. Two were correct and two were partial successes. Recall@8 equals recall@5 (0.94) on the dataset, so the three extra chunks have not yet shown a benefit.

**Current status.** Provisional until more answers are evaluated.

## DD-11: Citations

**Problem.** A reader must be able to check each claim.

**Options considered.** No citations, citations written freely by the model, or numbered sources.

**Selected approach.** Number the sources, put the provision and pages in each header, and ask for `[Source N]`.

**Why it was selected.** The model only copies a number. The provision and page come from metadata, so the model does not write them.

**Alternatives rejected.** Free-form citations can be invented.

**Trade-offs.** The model can still attach the wrong number. Page ranges cover the whole chunk, not the exact line.

**Evidence from experiments.** Both recorded answers cite by number. The first showed the page bug, and the labels were wrong for schedules until `citations.py`.

**Current status.** Accepted. Checking citations automatically at answer time is planned.

## DD-12: Parent-child retrieval

**Problem.** Small chunks are easier to match, and large ones are easier to understand.

**Options considered.** Keep one level, or search clauses and return their sub-regulation.

**Selected approach.** None yet.

**Why it was selected.** It would address long chunks and context together.

**Alternatives rejected.** Not applicable.

**Trade-offs.** Needs reliable clause parsing, which the current regex does not provide.

**Evidence from experiments.** Indirect: embedding windows, a simple version of the idea, improved most metrics.

**Current status.** Planned, not implemented.

## DD-13: Model fallback

**Problem.** `gemini-3.8-flash` returned `503 UNAVAILABLE` during periods of high demand. Retrieval had worked, but the user got no answer.

**Options considered.** Fail at once, retry the same model, or retry and then use a second model.

**Selected approach.** Up to three attempts on `gemini-3.8-flash`, waiting 5 and then 10 seconds, and then the same on `gemini-3.5-flash-lite`. If both fail, a clear error.

**Why it was selected.** This is graceful degradation: a temporary problem at the provider costs some answer quality, perhaps, instead of the whole answer. Both models get the same prompt and the same sources.

**Alternatives rejected.** Retrying alone was not enough, because all three attempts on the primary model failed in the recorded run. Only 5xx errors are retried, since repeating a request with a bad key cannot help.

**Trade-offs.** The fallback may answer differently, and the two have not been compared. The command line prints which model answered. Both models come from one provider, so a wider outage still stops generation.

**Evidence from experiments.** The [development log](../notebooks/02_development_log.ipynb) shows the fallback answering after three 503 errors, and in the [answer tests](answer_tests.md) it answered all four questions. `tests/test_generation.py` covers the order, the waits and the case where both fail.

**Current status.** Accepted.
