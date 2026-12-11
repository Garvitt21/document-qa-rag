"""Picks MIN_SIMILARITY from the dev questions (kept apart from the eval questions on purpose)."""
import json, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "backend"))
sys.path.insert(0, str(ROOT))
from run_eval import build_index  # noqa: E402
from app.retrieval import search  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    idx = build_index(Path(tmp))
    rows = []
    for q in json.loads((ROOT / "dev_questions.json").read_text()):
        hits = search(idx.chunks, idx.vectors, q["q"])
        rows.append((max(h.similarity for h in hits), q["answerable"], q["q"]))

for s, ans, q in sorted(rows):
    print(f"{s:.3f} {'ANSWERABLE' if ans else 'no-answer '} {q}")
best = None
for t in [x / 100 for x in range(40, 90)]:
    acc = sum((s >= t) == a for s, a, _ in rows) / len(rows)
    if best is None or acc > best[1]:
        best = (t, acc)
print("best threshold on dev:", best)
