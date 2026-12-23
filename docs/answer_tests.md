# Answer tests

Four questions put to the chatbot, with the answers checked against the PDF.

**Where this comes from.** Rishabh Kothari ran these questions in Colab. The full answers are saved in [`03_answer_tests.ipynb`](../notebooks/03_answer_tests.ipynb), and the prompt there is the one in this package. The check against the PDF was made for this repository with AI assistance. No lawyer has reviewed it.

**Which model.** `gemini-3.8-flash` was unavailable all four times, so every answer comes from the fallback, `gemini-3.5-flash-lite`. Nothing here describes the primary model.

The package retrieves the same eight chunks in the same order for all four questions, which can be repeated without an API key:

```bash
sebi-rag search "What is the timeline for listed entities to disclose material events to stock exchanges?"
```

Four questions are too few for an accuracy or faithfulness score, and none is given. The measured part of the evaluation is [retrieval on 25 questions](evaluation.md#retrieval-results).

| Test | Expected | Rank of the expected chunk | Outcome |
|---|---|---:|---|
| 1. Disclosure timelines | Regulation 30(6) | 4 of 8 | Correct, with one extra provision |
| 2. Website disclosure retention | Regulation 30(8) | 1 of 8 | Partial success, unnecessary citations |
| 3. Promoter re-classification | Regulation 31A | Ranks 1 to 6 are all Regulation 31A | Partial success: the main steps are right, one is misread, and replaced rules are cited |
| 4. Obligations after disclosure | Regulation 30(7) | 2 of 8 | Correct |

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

**Outcome.** Correct. All the expected points are there, cited to Regulation 30(6) in the correct chunk, although three similar chunks ranked above it. Two smaller faults:

- It adds the 24-hour rule for promoter re-classification events, Regulation 31A(8). The rule is stated correctly, but the question did not ask for it.
- It puts the duty to explain a late disclosure under "Simple Explanations", although it is a legal requirement.

This is the question on which the [cross-encoder](retrieval_experiments.md#experiment-2-cross-encoder-reranking) moved that chunk down to 7th.

## Test 2: website disclosure retention

> What is the minimum period for which disclosures must be hosted on the listed entity's website?

**Expected.** Regulation 30(8), page 59: at least five years, and then as the entity's archival policy says.

**Retrieved.** **Regulation 30(7)-(10)**, 87B, 51, 83, 23, 30(12)-(13), 91C, 30(5)-(6).

**Outcome.** Partial success. The five-year requirement was right, but the answer gave Regulations 30(8), 87B(5) and 51(3) as if all three applied together.

**Why it matters.** Those two provisions also say five years, so the extra citations did not change the number. They apply to listed security receipts and to listed non-convertible securities. If the periods had differed, the same habit would have mixed rules for different entities.

**Where it failed.** Not in retrieval: the right chunk was 1st. The other two were 2nd and 3rd, and the model used them despite the instruction not to list regulations that are not needed. The question also does not say which kind of entity it means.

## Test 3: promoter re-classification

> What are the requirements for reclassification of a promoter as public?

**Expected.** Regulation 31A.

**Retrieved.** **Regulation 31A** in six chunks (pages 62-68), then 31 and 62D.

**Outcome.** Partial success. Checked claim by claim against pages 63-68:

| Part of the answer | Check |
|---|---|
| Procedure: request, board views within two months, application within 5 days, exchange decision within 30 days, shareholder vote within 60 days, notice within 5 days | Matches 31A(3)(a) |
| Conditions on the promoter and on the listed entity | Match 31A(3)(b) and (c) |
| Conditions after re-classification | Match 31A(4) |
| Disclosure of events within 24 hours | Matches 31A(8) |
| "Voting restrictions do not apply" at up to one percent, or after a divorce | **Misread.** The proviso switches off the whole of sub-clause (vi), which is the shareholder approval itself, and not only the bar on voting |
| Three citations to 31A(7)(a), (b) and (c) | **Replaced text.** These come from a footnote with the wording before 16 November 2018. Today, 31A(7) is about listed entities with no promoters |
| Exceptions for resolution plans, regulators' orders, open offers and schemes, 31A(9) and (10) | Missing |

The most serious result of the replaced text is the statement that an increase in public shareholding from re-classification cannot be counted towards the minimum public shareholding. That was the old 31A(7)(b), and it is not in the current Regulation 31A.

**Where it failed.** In the source text, not in the ranking. The chunk `LODR_2015_71` (page 63) mixes the start of the current 31A with a long footnote holding the old version, and nothing tells the model which is which. The answer cites its source faithfully and still states a rule that has been replaced.

The model did choose the current figure where old and new stood side by side: two months for the board's views, not the three months in the footnote.

## Test 4: obligations after disclosure

> What obligations does a listed entity have after disclosing a material event to the stock exchange?

**Expected.** Regulation 30(7), page 59: regular updates on material developments until the event is resolved or closed, with relevant explanations.

**Retrieved.** Regulation 30(5)-(6), **30(7)-(10)**, 30(12)-(13), Schedule III, 87B, 30(1)-(4), Schedule III item 13, 51.

**Outcome.** Correct. The answer leads with Regulation 30(7). It adds website hosting under 30(8) and replies to stock exchange queries under 30(10), which are also duties that follow a disclosure. All three match page 59.

## Lessons

- **The model can choose from the context.** In tests 1 and 4 the governing chunk was not 1st, and it was still used.
- **It cannot choose what it does not get.** All four expected chunks were retrieved. In the 25-question dataset, one question misses its provision completely, and no prompt can repair that.
- **A prompt is a request, not a guarantee.** The prompt says not to list regulations that are not needed. Tests 1 and 2 both do.
- **A faithful answer can state a rule that no longer exists.** In test 3 the source text itself was out of date. Separating footnotes from the main text would address the cause.
- **A correct answer can still be badly cited.** Correctness and citation accuracy need separate checks.
- **Save the raw output.** Test 3 first looked promising. The faults appeared only when the saved answer was compared with the PDF. `evaluation/scripts/run_answer_eval.py` saves the answer, the model and the sources for every question.
