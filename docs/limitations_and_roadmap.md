# Limitations and roadmap

This is a study project, not legal advice. Check any answer against the current regulations on [SEBI's website](https://www.sebi.gov.in).

## Limitations

**Scope**
- One document: the LODR Regulations, 2015, amended up to 22 January 2026. SEBI has published [a version amended to 14 July 2026](https://www.sebi.gov.in/legal/regulations/jul-2026/securities-and-exchange-board-of-india-listing-obligations-and-disclosure-requirements-regulations-2015-last-amended-on-july-14-2026-_102974.html), so answers may already be out of date.
- No circulars, master circulars, FAQs or other SEBI regulations.
- No sense of time. It cannot say what a rule was on an earlier date. Old wording appears in footnotes and can be retrieved as if it were current.

**Parsing**
- Headings are found by a regex that was fitted to this PDF.
- Regulations 43A and 102 are not detected as headings.
- Footnotes are mixed into the text of the chunks.
- Schedule parts and paragraphs are not recorded.
- Tables are read as plain lines.

**Retrieval**
- 181 of 471 chunks are longer than the embedding model can read.
- 30 chunks are over the size limit, the longest at 20,296 characters.
- 129 chunks list rescinded circulars from Schedule X and sometimes compete with real provisions.
- Similar provisions for different entity types are not told apart.

**Answers**
- Only four answers have been checked, by hand, and their raw output is not in this repository. There is no accuracy or faithfulness score.
- The revised prompt does not fully stop the model from citing similar provisions that do not apply ([test 2](answer_tests.md#test-2-website-disclosure-retention)).
- Text that has been replaced can reach the model from footnotes, most clearly for promoter re-classification ([test 3](answer_tests.md#test-3-promoter-re-classification)).
- Citations are requested in the prompt but not checked when an answer is given.

## Roadmap

Nothing below is implemented. The order is by expected value for effort.

| # | Item | Why |
|---:|---|---|
| 1 | Run and grade the answer evaluation, saving raw answers | Four hand-checked answers are not enough |
| 2 | Embed long chunks in windows | Improved most metrics in [experiment 3](retrieval_experiments.md#experiment-3-embedding-windows) |
| 3 | Separate footnotes from the main text | Removes noise and superseded wording, which matters for [test 3](answer_tests.md#test-3-promoter-re-classification) |
| 4 | Store chapter and entity type for each chunk | Targets confusion between similar provisions |
| 5 | Check citations before showing an answer | The checks already exist in the evaluation script |
| 6 | Parent-child retrieval | Search small clauses, send the whole sub-regulation |
| 7 | Larger, independently labelled dataset | Needed before trusting small differences |
| 8 | Compare embedding models and rerankers, including legal ones | The removed reranker raised MRR from 0.627 to 0.764 in [experiment 2](retrieval_experiments.md#experiment-2-cross-encoder-reranking), but only 7 can settle it |
| 9 | Query expansion and following cross-references | For questions that need Regulation 23 and Schedule XII together |
| 10 | Several versions of the document, with dates | For questions about a point in time |
| 11 | User interface, deployment and monitoring | After answer quality is known |
