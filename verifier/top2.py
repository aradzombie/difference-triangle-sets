"""Record and best-by-someone-else for a table where smaller is better. Standard library only.

Rule (RULES.md): among history rows that are ACTIVE or SUPERSEDED, sort by value (smallest first),
then the earlier event_utc ("unknown" counts as last), then VERIFIED before the rest, then entry_id.
So a tie never takes the record from the holder who got there first, whatever our own label says.
The first row is the record; the first row with a different holder is "best by someone else".

    python -I verifier/top2.py --history table/history.csv
    python -I verifier/top2.py --self-test
"""
import csv
import re
import sys


def holder(row):
    return re.sub(r"\s+", " ", row["holder_key"]).strip().lower()


def order(row):
    date = row["event_utc"]
    return int(row["value"]), date == "unknown", date, row["status"] != "VERIFIED", row["entry_id"]


def retracted(rows):
    """Entry ids named by a later RETRACTED entry (history only grows, so retraction is a new row)."""
    return {r.get("supersedes_entry_id") for r in rows if r["record_state"] == "RETRACTED"} - {None, ""}


def top2(rows):
    groups, gone = {}, retracted(rows)
    for row in rows:
        if row["record_state"] in ("ACTIVE", "SUPERSEDED") and row["status"] != "RETRACTED" and row["entry_id"] not in gone:
            groups.setdefault(row["parameter_key"], []).append(row)
    out = {}
    for key, group in groups.items():
        group.sort(key=order)
        first = group[0]
        out[key] = first, next((r for r in group[1:] if holder(r) != holder(first)), None)
    return out


def cells(first, second):
    """The four display cells of the table."""
    other = "single holder so far"
    if second is not None:
        tie = ", tie" if second["value"] == first["value"] else ""
        other = f"{second['value']} ({second['holder_key']}, {second['event_utc']}{tie})"
    return first["value"], first["holder_key"], first["event_utc"], other


def self_test():
    def row(i, value, who, date, state="ACTIVE", status="CITED"):
        return dict(entry_id=i, parameter_key="P", value=str(value), holder_key=who, event_utc=date,
                    record_state=state, status=status)
    a, b = row("1", 60, "Ann", "2004", "SUPERSEDED"), row("2", 58, "Bob", "2025", "SUPERSEDED")
    c, d = row("3", 57, "Bob", "2026"), row("4", 57, "Cy", "2026-12-01")
    bad = row("5", 40, "Dee", "2026", "RETRACTED", "RETRACTED")
    checks = [([a], "1", None), ([a, b, c], "3", "1"), ([a, b, c, d], "3", "4"), ([a, bad], "1", None),
              # a later or undated VERIFIED tie must not outrank the earlier holder
              ([row("6", 60, "Eve", "2026-12-13", status="VERIFIED"), a], "1", "6"),
              ([row("7", 57, "Eve", "unknown", status="VERIFIED"), c], "3", "7"),
              # a later RETRACTED row takes out the row it names, which itself stays unchanged
              ([a, row("8", 50, "Fay", "2026"), dict(row("9", 50, "Fay", "2026", "RETRACTED", "RETRACTED"),
                                                     supersedes_entry_id="8")], "1", None)]
    for rows, one, two in checks:
        first, second = top2(list(rows))["P"]
        if (first["entry_id"], second and second["entry_id"]) != (one, two):
            raise SystemExit(f"top2 self-test failed: wanted {one}, {two}")
    print(f"top2 self-test passed ({len(checks)} cases)")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
    else:
        with open(sys.argv[sys.argv.index("--history") + 1], newline="", encoding="utf-8") as handle:
            pairs = top2(list(csv.DictReader(handle)))
        print(f"{len(pairs)} sizes, {sum(1 for _, b in pairs.values() if b)} with a second holder")
