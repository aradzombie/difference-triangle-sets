"""Write or check the scope grid in README.md. Standard library only.

    python -I verifier/grid.py --check     fail if README.md does not match table/dts.csv
    python -I verifier/grid.py --write     rewrite the grid
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
START, END = "<!-- grid:start (made by verifier/grid.py) -->", "<!-- grid:end -->"


def grid():
    with (ROOT / "table/dts.csv").open(newline="", encoding="utf-8") as handle:
        rows = {(int(r["num_rulers"]), int(r["marks_per_ruler"])): r for r in csv.DictReader(handle)}
    marks = sorted({k for _, k in rows})
    out = ["| Rulers | " + " | ".join(f"{k} marks" for k in marks) + " |", "| ---: |" + " ---: |" * len(marks)]
    for n in sorted({n for n, _ in rows}):
        cells = []
        for k in marks:
            r = rows[n, k]
            shown = {"PROVED_OPTIMAL": f"**{r['best_scope']}**", "CLAIMED_OPTIMAL": f"{r['best_scope']} (claimed)"}
            cells.append(shown.get(r["optimality"], f"{r['lower_bound']}-{r['best_scope']}"))
        out.append(f"| {n} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def main():
    path = ROOT / "README.md"
    text = path.read_text(encoding="utf-8")
    head, rest = text.split(START)
    fresh = head + START + "\n\n" + grid() + "\n\n" + END + rest.split(END)[1]
    if "--write" in sys.argv:
        path.write_text(fresh, encoding="utf-8", newline="\n")
        print("README grid written")
        return 0
    if fresh != text:
        print("FAIL: README grid differs from table/dts.csv (run grid.py --write)")
        return 1
    print("PASS: README grid matches table/dts.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
