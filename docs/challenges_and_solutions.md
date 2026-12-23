# Challenges and solutions

| # | Challenge | Status |
|---|---|---|
| 1 | Wrong page numbers | Fixed |
| 2 | Heading regex mislabels provisions | Labels fixed, parsing still limited |
| 3 | Lexical and semantic search disagree | Handled by fusion |
| 4 | Similar provisions compete | Open |
| 5 | Reranker demoted the right provision | Component removed, decision to be reviewed |
| 6 | Gemini returned 503 | Handled |
| 7 | API keys | Handled |
| 8 | Embeddings ignore the end of long chunks | Open, with a promising experiment |

## 1. Wrong page numbers

**Problem.** Citations pointed to pages that could not be right.

**Symptoms.** Sources were listed as `Pages 231-1` and `Pages 231-2`.

**Root cause.** The page was found by searching for the chunk: `pos = text.find(content)`. That is unreliable in two ways, and the notebook hit both:

- **The text was not found.** An earlier fix for an empty chunk dropped whitespace-only parts before joining the rest. The joined text no longer matched the document, so `find` returned `-1`. `page_at(-1)` then fell through to its default, the last page (231), while the end offset landed near the start of the document.
- **The text was found in the wrong place.** `find` returns the first match, so a short chunk such as `15.` matched an earlier `15.` elsewhere.

**Investigation.** Rebuilding each version of the chunker on the PDF separates the two causes:

| Version | Chunks | Not found (-1) | Wrong page in total |
|---|---:|---:|---:|
| `find`, before the empty-chunk fix | 472, one of them empty | 0 | 3 |
| `find`, after the empty-chunk fix | 471 | 150 | 153 |
| Offsets | 471 | does not apply | 0 (used as the reference) |

So 150 of the 153 wrong pages came from the failed search, and 3 from repeated text. The project notes had blamed repeated text alone.

**Fix.** Chunks are now slices of the document, stored as start and end offsets. Pages come from the offsets. `page_at` raises an error for an offset outside the text.

**Verification.** `tests/test_page_mapping.py` recreates both failures. On the real PDF, all page ranges are in order and the target chunk maps to pages 57-59.

**Lesson learned.** Keep positions from the start; do not search for them later. A default value for an impossible input hides bugs. And a small fix can break an assumption somewhere else.

## 2. The heading regex mislabels provisions

**Problem.** Anything that looks like `7. Change in` is labelled as a regulation.

**Symptoms.** A chunk about an auditor's resignation, in Schedule III, was labelled "Regulation 7". Other chunks were labelled "Regulation 01".

**Root cause.** The pattern looks at one line and knows nothing about where it is. Schedules contain numbered items, and amendment footnotes contain dates such as `01.04.2016.` at the start of a line.

**Investigation.** From Schedule I onwards, 213 of 235 chunks were labelled as regulations. In the main body, 23 more had a label taken from a footnote.

**Fix.** `citations.py` uses document order. Items after a schedule heading belong to the schedule, dates are not headings, and a number lower than the current one is treated as quoted text. 236 labels changed. The original label is kept in the `section` field.

**Verification.** `tests/test_citations.py` covers each rule. Rankings are identical, because labels are not indexed.

**Not solved.** Schedule parts and paragraphs are not tracked, so "Schedule III, item 7" can mean Para A or Para B. Regulations 43A and 102 are not detected and stay inside the chunk before them. Footnotes are still mixed into the text. The 599 characters before Regulation 1 are not indexed.

**Lesson learned.** Wrong metadata does more harm than missing metadata, because the model repeats it with confidence.

## 3. Lexical and semantic search disagree

**Problem.** Neither retriever is reliable alone.

**Symptoms.** For "How quickly must investor complaints be resolved?", BM25 ranks the right chunk 2nd and dense search ranks it 21st. For "How many times a year must the board of directors meet?", dense ranks it 1st and BM25 6th.

**Root cause.** BM25 needs shared words. Dense search compares meaning, but compresses a whole chunk into one vector and can miss a specific term.

**Investigation.** Both were measured on 25 questions. See [evaluation](evaluation.md).

**Fix.** Reciprocal Rank Fusion of the top 25 from each.

**Verification.** Recall@5 is 0.94 for the hybrid, 0.82 for BM25 and 0.70 for dense search. The hybrid is slightly behind BM25 on MRR, nDCG@8 and recall@8.

**Lesson learned.** Fusion makes results steadier. It does not win on every measure, and a weak partner can pull a good result down.

## 4. Similar provisions compete

**Problem.** The LODR Regulations repeat the same rule for different kinds of entity.

**Symptoms.** A question about material events also brings up Regulation 31A (promoter re-classification), 87B (security receipts), 68 (Indian Depository Receipts) and 51 (debt securities).

**Root cause.** Retrieval measures how similar the text is. Which rule applies depends on who the question is about, and the question often does not say.

**Investigation.** The clearest failure is "How many days in advance must the stock exchange be told about a board meeting that will consider financial results?". Regulation 50, for debt-listed entities, ranks 1st. Regulation 29 ranks 17th, so the model never sees it.

**Fix.** Partial. The prompt tells the model to separate governing provisions from similar ones. That cannot help when the right chunk was not retrieved.

**Verification.** Limited. In [four hand-checked answers](answer_tests.md) each answer used the expected provision, but one also cited two similar rules that did not apply. The dataset records confusable provisions so that this can be tested properly.

**Lesson learned.** Being relevant and being applicable are different things. Storing which chapter and entity type a chunk belongs to is a likely next step.

## 5. The reranker demoted the right provision

**Problem.** The governing provision was 4th, below related ones.

**Symptoms.** After reranking it was 7th, and Regulation 31A was 1st.

**Root cause.** Not proven. The likely reasons are the model's training on web search and the noisy opening of the target chunk. See [the experiment](retrieval_experiments.md#experiment-2-cross-encoder-reranking).

**Investigation.** All 25 scores were printed. The target was in the pool, so this was a ranking problem and not a retrieval one. The reranker was later run on all 25 evaluation questions: 9 improved, 3 got worse and 13 did not change.

**Fix.** The component was removed.

**Verification.** Without it, the target is 4th and is sent to the model. The wider test does not support the removal: MRR is 0.627 without the reranker and 0.764 with it.

**Lesson learned.** Adding or removing a component is a hypothesis. A single question can expose a failure, but it cannot show how common that failure is. The evaluation set should have come before the decision.

## 6. Gemini returned 503

**Problem.** Answers failed at random times.

**Symptoms.** `503 UNAVAILABLE`, with a message about high demand.

**Root cause.** The provider was overloaded. Retrieval had already finished, and the same code worked with another model.

**Investigation.** Separated from two earlier errors: a `401` for a rejected key, and a Colab timeout that happened before any request was sent.

**Fix.** Three attempts per model with waits of 5 and 10 seconds, then a fallback model. Only 5xx errors are retried.

**Verification.** The development log shows the fallback answering after three failures. Unit tests cover the order, the waits, and the case where everything is down.

**Lesson learned.** Report which model answered. A fallback can change quality without anyone noticing, so the command line prints the model name.

## 7. API keys

**Problem.** A key in a notebook is easily published by accident.

**Symptoms.** None. No key was found in the notebooks or their outputs.

**Root cause.** Notebooks save outputs, and tracebacks can include values.

**Investigation.** Both notebooks were searched for key patterns, email addresses and account details before they were committed.

**Fix.** The package reads `GEMINI_API_KEY` from the environment only. `.env` is ignored by Git, and `.env.example` has a placeholder.

**Verification.** A test confirms a clear error when the variable is missing. The repository has no automated secret scanner yet.

**Lesson learned.** Search outputs as well as code before publishing a notebook.

## 8. Embeddings ignore the end of long chunks

**Problem.** `all-MiniLM-L6-v2` reads at most 256 tokens and drops the rest without a warning.

**Symptoms.** None visible. This was found by counting tokens during the refactor.

**Root cause.** The chunk limit is in characters (3,500) and was never compared with the model's limit in tokens.

**Investigation.** 181 of 471 chunks are longer than 256 tokens. The chunk with Regulation 30(6) has 1,019. The model reads the opening words of sub-regulation (6) and stops before any of the deadlines.

**Fix.** Not applied to the shipped pipeline. An experiment that embeds overlapping windows [improved most metrics](retrieval_experiments.md#experiment-3-embedding-windows).

**Verification.** Measured on 25 questions only.

**Lesson learned.** Check the input limit of every model in the pipeline against the data.
