# Evaluation

A fluent answer is not evidence of a correct one. Retrieval and answers are judged separately, because they fail in different ways.

| Layer | Status |
|---|---|
| Retrieval | **Measured** on 25 questions |
| Citation checks | Code written and unit tested, **not run** on Gemini answers |
| Answer quality | **Four saved answers checked against the PDF**, no score. The rubric has not been run on the dataset |

## Dataset

`evaluation/dataset/questions.json` has 29 questions:

- 25 can be answered from the PDF. They cover general obligations, governance, equity, debt, security receipts, social enterprises, penalties and Schedule III.
- 4 cannot. Two belong to other SEBI regulations, one asks about a later amendment, and one asks for amounts that the document leaves to circulars.

Each answerable question lists the expected provision, the relevant chunks, quotes with page numbers, the key facts an answer needs, and provisions that are easy to confuse with it.

## Retrieval metrics

| Metric | Question it answers | Why it matters here |
|---|---|---|
| Recall@K | How many of the relevant chunks are in the top K? | The model cannot cite what it never receives. Recall@8 matters most, because eight chunks are sent |
| Precision@K | How much of the top K is relevant? | More noise means more similar provisions to confuse. Most questions have one relevant chunk, so the best possible precision@8 is about 0.13 |
| MRR@25 | How high is the first relevant chunk? | Rewards putting the governing provision first |
| nDCG@K | Are the relevant chunks near the top? | Also works when a question needs two chunks |
| Top-1 provision accuracy | Does the first chunk come from the expected regulation? | Correct regulation, even if a neighbouring sub-regulation |

## Retrieval results

`hybrid` is the shipped pipeline.

| Method | Recall@1 | Recall@3 | Recall@5 | Recall@8 | Precision@8 | nDCG@8 | MRR@25 | Top-1 provision |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BM25 | 0.46 | 0.78 | 0.82 | **0.96** | 0.125 | **0.717** | **0.651** | **0.56** |
| Dense | 0.36 | 0.62 | 0.70 | 0.86 | 0.110 | 0.601 | 0.528 | **0.56** |
| **Hybrid** | 0.36 | **0.86** | **0.94** | 0.94 | 0.120 | 0.701 | 0.627 | 0.52 |

Bold marks the best of these three. Reranking and embedding windows both scored higher on most metrics. They are experiments, not part of the pipeline: see [retrieval experiments](retrieval_experiments.md).

**What this shows**

- The hybrid finds a relevant chunk in the top five for 24 of 25 questions, against 21 for BM25 and 18 for dense search.
- It is not better everywhere. BM25 alone puts the right chunk first more often (12 questions against 9) and is ahead on MRR and nDCG@8.
- At eight chunks the hybrid and BM25 both find something relevant for 24 questions. The case for the hybrid is strongest when fewer chunks are sent.
- The hybrid's complete miss is board meeting notice under Regulation 29, ranked 17th.
- The material related party transaction question needs two chunks. Regulation 23 is found and Schedule XII, with the actual thresholds, is 14th.

**How far to trust it**

- With 25 questions, one question changes most metrics by 0.04. Several gaps in the table are that small.
- The questions were written by people and tools that had read the document, so they share more words with it than real questions would. That favours BM25.
- The material events question was used while the system was being built.
- Relevance is marked per chunk. Another chunk with a partial answer counts as wrong.

The run used the published `all-MiniLM-L6-v2` weights from Hugging Face and the versions in `requirements.txt`. The notebook's top ten fused scores are reproduced to five decimals.

Rankings for each question are in `evaluation/results/retrieval.json`.

## Answer evaluation

Four saved answers were checked against the PDF. Two are correct and two are partial successes: one lists rules for other entities, and one misreads an exception and cites replaced text. All came from the fallback model. See [answer tests](answer_tests.md). Four questions are too few for a rate, and none is given.

The rest of this section is the method for the full dataset, which has not been run.

`run_answer_eval.py` saves one answer per question. It checks by code whether each `[Source N]` exists, whether the expected chunk was retrieved, and whether it was cited. A person fills in the rest:

| Criterion | Pass if |
|---|---|
| Faithful | Every legal claim is supported by the sources it cites |
| Correct | The claims match the regulation |
| Complete | All `key_facts` are present, including exceptions |
| Abstained | For the four unanswerable questions, the answer says the context is insufficient |

**Faithful and correct are different.** [Test 3](answer_tests.md#test-3-promoter-re-classification) shows it: the answer matches a footnote that is no longer law. In the same way, an answer built on Regulation 87B for an ordinary listed company can match its source exactly, and still be wrong, because that regulation does not apply. The reverse also happens: a right answer from the model's memory is correct but not faithful.

### The RAG triad

| Part | Compares | Measured by |
|---|---|---|
| Context relevance | Question and retrieved chunks | Retrieval metrics above |
| Faithfulness | Retrieved chunks and answer | Citation checks, then human review |
| Answer relevance and correctness | Question, reference facts and answer | Human review against `key_facts` |

### Why RAGAS is not used

RAGAS scores answers with an LLM as the judge. The hard part here is noticing that a similar provision does not apply, and a judge model may miss that for the same reason the answering model does. It would need checking against human labels first, and those do not exist yet.

## Next steps

1. Run the answer evaluation on the whole dataset and publish the grades, for the primary model as well.
2. Have someone who knows the LODR Regulations review the labels.
3. Collect at least 100 questions from people who have not read the document, and keep some aside as a final test.
