"""Runs the 20-question eval. Usage: python eval/run_eval.py [--llm]"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "backend"))

from app.answer import answer, is_supported  # noqa: E402
from app.retrieval import search  # noqa: E402
from app.store import UserIndex  # noqa: E402


def build_index(tmp: Path) -> UserIndex:
    idx = UserIndex("eval-user", root=tmp)
    for pdf in sorted((ROOT / "docs").glob("*.pdf")):
        idx.add_pdf(pdf.name, pdf.read_bytes())
    return idx


def retrieval_scores(idx, questions):
    answerable = [q for q in questions if q["page"]]
    out = {}
    for mode in ("keyword", "semantic", "hybrid"):
        top1 = top4 = 0
        for q in answerable:
            hits = search(idx.chunks, idx.vectors, q["q"], mode=mode, k=4)
            pages = [(h.chunk.doc, h.chunk.page) for h in hits]
            want = (q["doc"], q["page"])
            top1 += pages[:1] == [want]
            top4 += want in pages
        out[mode] = {"top1": top1 / len(answerable), "top4": top4 / len(answerable), "n": len(answerable)}
    return out


def end_to_end(idx, questions, use_llm):
    rows, correct = [], 0
    for q in questions:
        hits = search(idx.chunks, idx.vectors, q["q"])
        a = answer(q["q"], hits, use_llm=use_llm)
        if q["page"]:
            has_text = all(e.lower() in a.text.lower() for e in q["expect"])
            cited = any(s["doc"] == q["doc"] and s["page"] == q["page"] for s in a.sources)
            ok = a.found and has_text and cited
        else:
            ok = not a.found
        correct += ok
        rows.append({"q": q["q"], "ok": ok, "found": a.found, "answer": a.text[:140]})
    return correct / len(questions), rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", action="store_true", help="generate answers with the Claude API (needs ANTHROPIC_API_KEY)")
    args = ap.parse_args()
    if args.llm and not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("--llm needs ANTHROPIC_API_KEY")

    questions = json.loads((ROOT / "questions.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        idx = build_index(Path(tmp))
        ret = retrieval_scores(idx, questions)
        acc, rows = end_to_end(idx, questions, args.llm)

    result = {"generator": "claude" if args.llm else "extractive", "retrieval": ret, "end_to_end": acc, "rows": rows}
    (ROOT / "results.json").write_text(json.dumps(result, indent=2))

    print(f"{'mode':<10} {'top-1':>6} {'top-4':>6}")
    for m, r in ret.items():
        print(f"{m:<10} {r['top1']:>6.0%} {r['top4']:>6.0%}")
    print(f"\nend-to-end ({result['generator']} answers): {acc:.0%} of {len(questions)}")
    for r in rows:
        if not r["ok"]:
            print("  MISS:", r["q"], "->", r["answer"])


if __name__ == "__main__":
    main()
