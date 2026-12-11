from __future__ import annotations

import json
import re
import shutil

import numpy as np

from . import embedder
from .config import DATA_DIR
from .ingest import Chunk, chunk_pdf


def clean_user_id(raw: str) -> str:
    uid = re.sub(r"[^a-zA-Z0-9_-]", "", raw or "")[:64]
    if not uid:
        raise ValueError("missing user id")
    return uid


class UserIndex:
    """Everything one user has uploaded. Lives in its own folder so users never share chunks."""

    def __init__(self, user_id: str, root=DATA_DIR):
        self.dir = root / clean_user_id(user_id)
        self.chunks: list[Chunk] = []
        self.vectors = np.zeros((0, 1), dtype=np.float32)
        self._load()

    def _load(self):
        meta = self.dir / "chunks.json"
        if not meta.exists():
            return
        self.chunks = [Chunk(**c) for c in json.loads(meta.read_text())]
        self.vectors = np.load(self.dir / "vectors.npy")

    def _save(self):
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / "chunks.json").write_text(json.dumps([c.__dict__ for c in self.chunks]))
        np.save(self.dir / "vectors.npy", self.vectors)

    def add_pdf(self, name: str, data: bytes) -> int:
        new = chunk_pdf(name, data)
        if not new:
            return 0
        # re-uploading the same file replaces it instead of duplicating chunks
        self.remove(name, save=False)
        vecs = embedder.embed([c.text for c in new])
        if len(self.chunks) == 0:
            self.vectors = vecs
        else:
            self.vectors = np.vstack([self.vectors, vecs])
        self.chunks.extend(new)
        self._save()
        return len(new)

    def remove(self, name: str, save: bool = True):
        keep = [i for i, c in enumerate(self.chunks) if c.doc != name]
        if len(keep) == len(self.chunks):
            return
        self.chunks = [self.chunks[i] for i in keep]
        self.vectors = self.vectors[keep] if keep else np.zeros((0, 1), dtype=np.float32)
        if save:
            self._save()

    def documents(self) -> list[dict]:
        docs: dict[str, set] = {}
        for c in self.chunks:
            docs.setdefault(c.doc, set()).add(c.page)
        return [{"name": n, "pages": len(p)} for n, p in sorted(docs.items())]

    def wipe(self):
        shutil.rmtree(self.dir, ignore_errors=True)
        self.chunks, self.vectors = [], np.zeros((0, 1), dtype=np.float32)
