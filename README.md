# document-qa-rag

Upload PDFs, ask questions in a chat, and get answers that cite the page they came from.
If the documents don't support an answer, it says so instead of guessing.

- **Backend:** FastAPI, pypdf, BM25 (`rank-bm25`) + `bge-small` embeddings (fastembed, runs locally)
- **Frontend:** React + Vite
- **Answering:** Claude (`ANTHROPIC_API_KEY` set) or a simple extractive fallback (no key needed)

## How it works

1. **Ingest** – each PDF is read page by page and split into ~110-word chunks that remember their page number.
2. **Search** – every question is run through BM25 (keywords) and dense embeddings (meaning). The two rankings are merged with reciprocal rank fusion.
3. **Guardrails**
   - Each user's chunks live in their own folder (`backend/data/<user-id>/`), and every request is scoped to the `X-User-Id` header, so one user's questions can never retrieve another's documents.
   - If the best retrieved chunk is below a cosine-similarity threshold, the app answers "not found" without calling a model.
   - With an API key, the model is told to answer only from the excerpts and return `NOT_FOUND` otherwise.
4. **Answer** – returned with the source pages and snippets, shown under each chat message.

## Running it

```bash
# backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn app.main:app --app-dir backend --reload      # http://localhost:8000
# optional: export ANTHROPIC_API_KEY=...  for LLM answers

# frontend
cd frontend && npm install && npm run dev            # http://localhost:5173
```

Tests: `python -m pytest backend/tests`

## Evaluation

`eval/` has three small generated PDFs (12 pages total) and 20 hand-written questions:
16 have an answer on a known page, 4 are not answered by the documents.

```bash
python eval/make_docs.py      # regenerate the PDFs
python eval/run_eval.py       # add --llm to answer with Claude
```

Last run (extractive answers, no LLM):

| Retrieval (16 answerable questions) | top-1 page | top-4 page |
|---|---|---|
| Keyword (BM25) | 100% | 100% |
| Semantic (embeddings) | 100% | 100% |
| Hybrid (RRF) | 100% | 100% |

**End-to-end: 17 / 20 (85%).** A question counts as correct if the answer contains the expected fact *and* cites the right page, or, for the 4 unanswerable ones, if the app declines.
All 16 answerable questions were answered correctly with the right citation. 1 of the 4 unanswerable questions was correctly refused.

### What this eval does and doesn't show

- **Hybrid isn't better than either method here.** The corpus is tiny and every page is distinct, so all three modes are perfect. This eval can't show a hybrid advantage; it would need a much larger and more ambiguous document set.
- **The "not found" guardrail is weak for on-topic questions.** "Who is the CEO of Northwind Labs?" is close enough to the handbook that the similarity check lets it through, and the extractive fallback then returns an irrelevant sentence. Off-topic questions ("capital of Australia") are refused correctly. The LLM path is meant to cover this case, but I haven't scored it (no API key was available for this run).
- **The threshold (0.58) was tuned on 12 separate dev questions** (`eval/dev_questions.json`, `eval/tune_threshold.py`), not on the 20 eval questions. I also tried an extra word-overlap check to catch the on-topic misses; it rejected valid paraphrased questions and dropped the score to 75%, so I removed it.
- 20 questions is a small sample. One question is 5 points.

Raw per-question output is in `eval/results.json`.

## Not done yet

- Real authentication (the browser just generates a random user id)
- Scanned PDFs (no OCR)
- Streaming answers
- Scoring the Claude answer path
