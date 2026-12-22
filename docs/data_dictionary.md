# Data dictionary

## Chunk: `data/index/chunks.jsonl`, one JSON object per line

| Field | Example | Meaning |
|---|---|---|
| `id` | `LODR_2015_64` | Position in the document. It changes if the PDF or the chunking changes |
| `document` | `SEBI LODR Regulations, 2015` | Source title |
| `version` | `Amended up to 2026-01-22` | Version of the source, set in `config.py` and not read from the PDF |
| `section` | `Regulation 7` | Heading matched by the regex, as in the notebook |
| `citation` | `Schedule III, item 7` | Corrected provision, shown to the model and the reader |
| `page_start`, `page_end` | `57`, `59` | First and last PDF page. In this PDF they equal the printed page numbers |
| `text` | | Exact slice of the extracted text, including any footnotes in it |
| `source` | `sebi_lodr.pdf` | File name |

## Embedding cache: `data/index/embeddings.npz`

| Field | Meaning |
|---|---|
| `key` | SHA-256 of the model name and all chunk texts. The cache is ignored if it does not match |
| `embeddings` | `float32` array, one normalized 384-value row per chunk |

## Question: `evaluation/dataset/questions.json`

| Field | Meaning |
|---|---|
| `id`, `question` | Identifier and wording |
| `answerable` | Whether the source document contains the answer |
| `expected_provision`, `expected_sub_provision` | Where the answer is |
| `relevant_chunk_ids` | Chunks needed for a full answer |
| `evidence` | Exact quotes, with page numbers. Footnote numbers and brackets are kept as extracted |
| `key_facts` | What a complete answer must say |
| `commonly_confused_with` | Similar provisions that do not answer the question |
| `expected_behaviour`, `reason` | For unanswerable questions |
| `note` | Anything a reader of the results should know |

## Retrieval results: `evaluation/results/retrieval.json`

Settings and library versions, then for each method the average metrics and, for each question, the rank of every relevant chunk within the top 25 (`null` if it is not there) and the top eight chunks.
