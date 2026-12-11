from __future__ import annotations

import numpy as np
from fastembed import TextEmbedding

from .config import EMBED_MODEL

_model = None


def _get():
    global _model
    if _model is None:
        _model = TextEmbedding(model_name=EMBED_MODEL)
    return _model


def embed(texts: list[str]) -> np.ndarray:
    vecs = np.array(list(_get().embed(texts)), dtype=np.float32)
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    return vecs / np.clip(norms, 1e-9, None)


def embed_query(q: str) -> np.ndarray:
    # bge models like a short instruction in front of queries
    return embed(["Represent this sentence for searching relevant passages: " + q])[0]
