from __future__ import annotations

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .answer import answer
from .retrieval import search
from .store import UserIndex

app = FastAPI(title="Document Q&A")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def index_for(user_id: str) -> UserIndex:
    try:
        return UserIndex(user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="X-User-Id header is required")


class Question(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/documents")
def list_documents(x_user_id: str = Header("")):
    return index_for(x_user_id).documents()


@app.post("/documents")
async def upload(file: UploadFile = File(...), x_user_id: str = Header("")):
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    idx = index_for(x_user_id)
    n = idx.add_pdf(file.filename, await file.read())
    if n == 0:
        raise HTTPException(status_code=422, detail="No text found in that PDF (scanned?)")
    return {"name": file.filename, "chunks": n}


@app.delete("/documents/{name}")
def delete_document(name: str, x_user_id: str = Header("")):
    index_for(x_user_id).remove(name)
    return {"deleted": name}


@app.post("/ask")
def ask(body: Question, x_user_id: str = Header("")):
    if not body.question.strip():
        raise HTTPException(status_code=400, detail="Empty question")
    idx = index_for(x_user_id)
    hits = search(idx.chunks, idx.vectors, body.question)
    a = answer(body.question, hits)
    return {"answer": a.text, "found": a.found, "sources": a.sources}
