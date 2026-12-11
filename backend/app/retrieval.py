from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np
from rank_bm25 import BM25Okapi

from . import embedder
from .config import RRF_K, TOP_K
from .ingest import Chunk

STOP = set("a an and are as at be by for from how in is it of on or that the this to was what when where which who why with does do did".split())


def tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP]


@dataclass
class Hit:
    chunk: Chunk
    score: float
    similarity: float  # cosine sim to the query, used by the guardrail


def _rank_keyword(chunks, query):
    bm25 = BM25Okapi([tokenize(c.text) for c in chunks])
    scores = bm25.get_scores(tokenize(query))
    return list(np.argsort(-scores)), scores


def _rank_semantic(vectors, query):
    sims = vectors @ embedder.embed_query(query)
    return list(np.argsort(-sims)), sims


def search(chunks: list[Chunk], vectors: np.ndarray, query: str, mode: str = "hybrid", k: int = TOP_K) -> list[Hit]:
    if not chunks:
        return []
    kw_order, kw_scores = _rank_keyword(chunks, query)
    sem_order, sims = _rank_semantic(vectors, query)

    if mode == "keyword":
        order, fused = kw_order, {i: float(kw_scores[i]) for i in kw_order}
    elif mode == "semantic":
        order, fused = sem_order, {i: float(sims[i]) for i in sem_order}
    else:
        # reciprocal rank fusion: robust, no need to normalise bm25 vs cosine scales
        fused = {}
        for order_ in (kw_order, sem_order):
            for rank, i in enumerate(order_):
                fused[i] = fused.get(i, 0.0) + 1.0 / (RRF_K + rank + 1)
        order = sorted(fused, key=fused.get, reverse=True)

    return [Hit(chunks[i], fused[i], float(sims[i])) for i in order[:k]]
