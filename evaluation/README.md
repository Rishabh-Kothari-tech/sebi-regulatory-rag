# Evaluation

| Path | Purpose |
|---|---|
| `dataset/questions.json` | 25 answerable questions and 4 that the source cannot answer |
| `scripts/metrics.py` | Recall, precision, MRR and nDCG |
| `scripts/run_retrieval_eval.py` | Compares retrieval methods. No API key needed |
| `scripts/run_answer_eval.py` | Collects Gemini answers and checks their citations. Needs `GEMINI_API_KEY` |
| `results/retrieval.json` | Output of the recorded retrieval run, with the ranking for each question |

```bash
python -m evaluation.scripts.run_retrieval_eval
python -m evaluation.scripts.run_retrieval_eval --rerank   # adds the cross-encoder
python -m evaluation.scripts.run_answer_eval
```

**Status:** retrieval has been measured. `run_answer_eval.py` has not been run, so there is no answer file in `results/`. Four answers saved in `notebooks/03_answer_tests.ipynb` were checked against the PDF, described in [answer tests](../docs/answer_tests.md).

Metric definitions, results and the scoring rubric are in [docs/evaluation.md](../docs/evaluation.md).

## How the dataset was checked

Every answerable question carries one or more quotes from the source with a page number. `tests/test_evaluation.py` confirms that each quote is on that page of the PDF and inside a chunk marked as relevant.

The questions, the relevance labels and the key facts were drafted with AI assistance from the text of the PDF. No lawyer or second annotator has reviewed them. Treat them as a starting point.
