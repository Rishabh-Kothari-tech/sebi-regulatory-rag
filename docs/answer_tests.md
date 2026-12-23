# Answer tests

Four questions put to the chatbot, with the answers read by hand.

**Where this comes from.** Rishabh Kothari ran these questions in Colab and reported the outcomes below. The raw answers, and which Gemini model wrote each one, were not saved in this repository, so the outcomes cannot be rechecked from here. The retrieved sources were produced separately with this package, which any reader can repeat:

```bash
sebi-rag search "What is the timeline for listed entities to disclose material events to stock exchanges?"
```

Four questions are too few for an accuracy or faithfulness score, and none is given. The measured part of the evaluation is [retrieval on 25 questions](evaluation.md#retrieval-results).

| Test | Expected | Rank of the expected chunk | Outcome |
|---|---|---:|---|
| 1. Disclosure timelines | Regulation 30(6) | 4 of 8 | Success |
| 2. Website disclosure retention | Regulation 30(8) | 1 of 8 | Partial success, unnecessary citations |
| 3. Promoter re-classification | Regulation 31A | Ranks 1 to 6 are all Regulation 31A | Promising, details not verified |
| 4. Obligations after disclosure | Regulation 30(7) | 2 of 8 | Success |

## Test 1: disclosure timelines

> What is the timeline for listed entities to disclose material events to stock exchanges?

**Expected.** Regulation 30(6), page 58:

- Board decisions: 30 minutes, subject to the provisos
- Events from within the listed entity: 12 hours
- Events not from within the listed entity: 24 hours
- Qualifying claims in non-tax litigation or disputes: 72 hours
- Schedule III timelines where they apply
- An explanation if the disclosure is late

**Retrieved.** Regulation 30(7)-(10), 87B, 31A(8), **30(5)-(6)**, 30(1)-(4), 30(12)-(13), Schedule III, 30A.

**Outcome.** The model identified Regulation 30(6) and answered from the correct chunk, although three similar provisions ranked above it. This is the question on which the [cross-encoder](retrieval_experiments.md#experiment-2-cross-encoder-reranking) moved that chunk down to 7th.

## Test 2: website disclosure retention

> What is the minimum period for which disclosures must be hosted on the listed entity's website?

**Expected.** Regulation 30(8), page 59: at least five years, and then as the entity's archival policy says.

**Retrieved.** **Regulation 30(7)-(10)**, 87B, 51, 83, 23, 30(12)-(13), 91C, 30(5)-(6).

**Outcome.** Partial success. The five-year requirement was right, but the answer also cited Regulations 87B(5) and 51(3).

**Why it matters.** Those two provisions also say five years, so the extra citations did not change the number. They apply to listed security receipts and to listed non-convertible securities. If the periods had differed, the same habit would have mixed rules for different entities.

**Where it failed.** Not in retrieval: the right chunk was 1st. The other two were 2nd and 3rd, and the model used them despite the instruction to ignore provisions that are only similar. The question also does not say which kind of entity it means.

## Test 3: promoter re-classification

> What are the requirements for reclassification of a promoter as public?

**Expected.** Regulation 31A.

**Retrieved.** **Regulation 31A** in six chunks (pages 62-68), then 31 and 62D.

**Outcome.** Promising. The answer was structured into procedure, conditions on the promoter and conditions on the listed entity, using chunks from pages 63-68. Its detailed claims have not been checked against the PDF.

**What to check first.** Several of these chunks contain footnotes with wording that is no longer in force, next to the current text:

| Step | Current text, 31A(3)(a), page 65 | Replaced wording in footnotes, pages 64-65 |
|---|---|---|
| Board gives its views | Next board meeting or within two months of the request, whichever is earlier | Next board meeting or within three months, whichever is earlier |
| Shareholder vote | Within 60 days of the stock exchange's no-objection letter | One to three months after the board meeting, and before that three to six months |

An answer that gives a figure from the right-hand column is quoting its source faithfully and stating the law wrongly.

## Test 4: obligations after disclosure

> What obligations does a listed entity have after disclosing a material event to the stock exchange?

**Expected.** Regulation 30(7), page 59: regular updates on material developments until the event is resolved or closed, with relevant explanations.

**Retrieved.** Regulation 30(5)-(6), **30(7)-(10)**, 30(12)-(13), Schedule III, 87B, 30(1)-(4), Schedule III item 13, 51.

**Outcome.** Success. The model identified Regulation 30(7) and gave an appropriate answer.

## Lessons

- **The model can choose from the context.** In tests 1 and 4 the governing chunk was not 1st, and it was still used.
- **It cannot choose what it does not get.** All four expected chunks were retrieved. In the 25-question dataset, one question misses its provision completely, and no prompt can repair that.
- **A prompt is a request, not a guarantee.** The revised prompt asks the model to ignore similar provisions, and in test 2 it did not.
- **A correct answer can still be badly cited.** Correctness and citation accuracy need separate checks.
- **Save the raw output.** An outcome without its answer cannot be reviewed. `evaluation/scripts/run_answer_eval.py` saves the answer, the model and the sources for every question.
