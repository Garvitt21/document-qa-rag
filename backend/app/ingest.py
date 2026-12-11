from __future__ import annotations

import re
from dataclasses import dataclass
from io import BytesIO

from pypdf import PdfReader

from .config import CHUNK_OVERLAP, CHUNK_WORDS


@dataclass
class Chunk:
    doc: str
    page: int
    text: str


def read_pages(data: bytes) -> list[str]:
    reader = PdfReader(BytesIO(data))
    pages = []
    for page in reader.pages:
        text = page.extract_text() or ""
        pages.append(re.sub(r"\s+", " ", text).strip())
    return pages


def split_words(text: str, size: int = CHUNK_WORDS, overlap: int = CHUNK_OVERLAP) -> list[str]:
    words = text.split()
    if len(words) <= size:
        return [text] if words else []
    out, step = [], size - overlap
    for start in range(0, len(words), step):
        out.append(" ".join(words[start : start + size]))
        if start + size >= len(words):
            break
    return out


def chunk_pdf(name: str, data: bytes) -> list[Chunk]:
    chunks = []
    for page_no, text in enumerate(read_pages(data), start=1):
        for piece in split_words(text):
            chunks.append(Chunk(doc=name, page=page_no, text=piece))
    return chunks
