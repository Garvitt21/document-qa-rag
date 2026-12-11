from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from .config import LLM_MODEL, MIN_SIMILARITY
from .retrieval import Hit, tokenize

NOT_FOUND = "I couldn't find that in your documents."

SYSTEM = (
    "You answer questions using ONLY the numbered excerpts provided. "
    "After each claim add a citation like [doc.pdf p.3]. "
    "If the excerpts do not contain the answer, reply with exactly NOT_FOUND and nothing else. "
    "Never use outside knowledge."
)


@dataclass
class Answer:
    text: str
    found: bool
    sources: list[dict] = field(default_factory=list)


def _sources(hits: list[Hit]) -> list[dict]:
    seen, out = set(), []
    for h in hits:
        key = (h.chunk.doc, h.chunk.page)
        if key not in seen:
            seen.add(key)
            out.append({"doc": h.chunk.doc, "page": h.chunk.page, "snippet": h.chunk.text[:220]})
    return out


def is_supported(hits: list[Hit]) -> bool:
    """Guardrail #1: refuse before calling any model when nothing retrieved looks related."""
    return bool(hits) and max(h.similarity for h in hits) >= MIN_SIMILARITY


def _extractive(question: str, hits: list[Hit]) -> Answer:
    """Fallback when there's no LLM key: return the best-matching sentence(s) with their page."""
    q = set(tokenize(question))
    scored = []
    for h in hits:
        for sent in re.split(r"(?<=[.!?])\s+", h.chunk.text):
            overlap = len(q & set(tokenize(sent)))
            if overlap:
                scored.append((overlap, h, sent))
    if not scored:
        return Answer(NOT_FOUND, False)
    scored.sort(key=lambda s: -s[0])
    top = scored[:2]
    text = " ".join(f"{s} [{h.chunk.doc} p.{h.chunk.page}]" for _, h, s in top)
    return Answer(text, True, _sources([h for _, h, _ in top]))


def _llm(question: str, hits: list[Hit]) -> Answer:
    import anthropic

    context = "\n\n".join(f"[{i + 1}] ({h.chunk.doc} p.{h.chunk.page}) {h.chunk.text}" for i, h in enumerate(hits))
    msg = anthropic.Anthropic().messages.create(
        model=LLM_MODEL,
        max_tokens=400,
        system=SYSTEM,
        messages=[{"role": "user", "content": f"Excerpts:\n{context}\n\nQuestion: {question}"}],
    )
    text = msg.content[0].text.strip()
    if text.startswith("NOT_FOUND"):
        return Answer(NOT_FOUND, False)
    return Answer(text, True, _sources(hits))


def answer(question: str, hits: list[Hit], use_llm: bool | None = None) -> Answer:
    if not is_supported(hits):
        return Answer(NOT_FOUND, False)
    if use_llm is None:
        use_llm = bool(os.environ.get("ANTHROPIC_API_KEY"))
    return _llm(question, hits) if use_llm else _extractive(question, hits)
