"""After an idea is merged: add one line to results/BOARD.md."""
import json
import sys
from pathlib import Path

i = int(sys.argv[1])
card = json.load(open("results/%d.json" % i, encoding="utf8"))
board = Path("results/BOARD.md")
head = ["# Results", "", "| # | Idea | Family | Segments | Verdict | Scope |", "|---|---|---|---|---|---|"]
lines = board.read_text(encoding="utf8").splitlines() if board.exists() else head


def cell(x, n=160):
    return str(x if x is not None else "").replace("|", "/").replace("\n", " ")[:n]


lines.append("| %d | %s | %s | %s | **%s** | %s |" % (
    i, cell(card["title"]), cell(card.get("family")), cell(card.get("segments")), card["verdict"],
    cell(card.get("scope"))))
board.write_text("\n".join(lines) + "\n", encoding="utf8")
