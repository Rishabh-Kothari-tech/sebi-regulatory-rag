# Notebooks

These are the original Colab notebooks, kept as evidence of how the project developed. The maintained code is in `src/sebi_rag/`.

| Notebook | What it is |
|---|---|
| `01_prototype.ipynb` | The earlier prototype, with its recorded outputs. The rankings and reranker scores quoted in `docs/` come from here. |
| `03_answer_tests.ipynb` | The latest notebook: the current prompt, a fallback model, no reranker, and the four saved answers discussed in [answer tests](../docs/answer_tests.md). |
| `02_development_log.ipynb` | The working log: earlier versions of cells, the errors that came up, and the diagnosis notes. It includes debugging advice from an AI assistant, left in place so the record is accurate. |

What was changed before publishing: a personal Google Drive folder name was replaced with `<project-folder>`, and Colab cell metadata, progress-bar widgets and one empty cell were removed. Two short notes were added to `01_prototype.ipynb`, each starting with "Note added for this repository": one marks the reranker cells as a removed experiment, and one says where the fallback version of `ask_sebi` is. Code, printed results and error messages are unchanged.

The notebooks need Colab, a mounted Drive and a `GEMINI_API_KEY` Colab secret, so they are for reading rather than running. Three things to know when reading them:

- The last `ask_sebi` call in `01_prototype.ipynb` ended in a `503 UNAVAILABLE` error. Successful answers are in the other two notebooks.
- In `03_answer_tests.ipynb` the source lists still show the uncorrected labels, such as `Regulation 7` for a part of Schedule III.
- The page numbers `231-1` and `231-2` in the log are the page-mapping bug described in `docs/challenges_and_solutions.md`.
