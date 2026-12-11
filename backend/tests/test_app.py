from pathlib import Path

from fastapi.testclient import TestClient

from app.ingest import split_words
from app.main import app

client = TestClient(app)
DOCS = Path(__file__).resolve().parents[2] / "eval" / "docs"


def upload(user, name):
    return client.post(
        "/documents",
        files={"file": (name, (DOCS / name).read_bytes(), "application/pdf")},
        headers={"X-User-Id": user},
    )


def test_split_words_overlaps():
    text = " ".join(str(i) for i in range(300))
    parts = split_words(text, size=100, overlap=20)
    assert len(parts) == 4
    assert parts[0].split()[-20:] == parts[1].split()[:20]


def test_requires_user_header():
    assert client.get("/documents").status_code == 400


def test_rejects_non_pdf():
    r = client.post("/documents", files={"file": ("a.txt", b"hello")}, headers={"X-User-Id": "u1"})
    assert r.status_code == 400


def test_answer_cites_page():
    assert upload("alice", "northwind_handbook.pdf").status_code == 200
    r = client.post("/ask", json={"question": "How much is the home office stipend?"}, headers={"X-User-Id": "alice"})
    body = r.json()
    assert body["found"]
    assert "400" in body["answer"]
    assert any(s["page"] == 3 for s in body["sources"])


def test_users_cannot_see_each_others_documents():
    upload("alice2", "northwind_handbook.pdf")
    upload("bob", "hydroponics_guide.pdf")
    assert [d["name"] for d in client.get("/documents", headers={"X-User-Id": "bob"}).json()] == ["hydroponics_guide.pdf"]
    r = client.post("/ask", json={"question": "How many days of annual leave?"}, headers={"X-User-Id": "bob"})
    assert r.json()["found"] is False
    assert r.json()["sources"] == []


def test_reupload_does_not_duplicate():
    upload("carol", "transit_annual_report.pdf")
    first = len(client.get("/documents", headers={"X-User-Id": "carol"}).json())
    upload("carol", "transit_annual_report.pdf")
    assert len(client.get("/documents", headers={"X-User-Id": "carol"}).json()) == first
