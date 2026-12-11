import os
from pathlib import Path

DATA_DIR = Path(os.environ.get("RAG_DATA_DIR", Path(__file__).resolve().parent.parent / "data"))
EMBED_MODEL = os.environ.get("RAG_EMBED_MODEL", "BAAI/bge-small-en-v1.5")
LLM_MODEL = os.environ.get("RAG_LLM_MODEL", "claude-haiku-5-5")

CHUNK_WORDS = 110
CHUNK_OVERLAP = 25
TOP_K = 4
RRF_K = 60
# picked from eval/dev_questions.json (eval/tune_threshold.py); below it the best chunk is treated as unrelated
MIN_SIMILARITY = 0.58
