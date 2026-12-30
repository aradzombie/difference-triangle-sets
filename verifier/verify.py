"""Exact checker for difference triangle sets. Python 3.12+, standard library only.

    python -I verifier/verify.py --table-root .        check the table, the history and every witness
    python -I verifier/verify.py --file <witness.txt>  check one witness file

Witness format (SUBMISSION_FORMAT.md, section 6): file name DTS_<rulers>x<marks>_scope_<M>.txt,
optional header lines starting with '#', then one ruler per line. Files are read as data only.
The pilot checker this grew from was written by GPT (OpenAI); this version by Claude (Anthropic).
"""
import argparse
import csv
import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import top2  # noqa: E402  (same directory; -I removes it from the path)

NAME = re.compile(r"DTS_([1-9][0-9]{0,3})x([1-9][0-9]?)_scope_([1-9][0-9]{0,9})[.]txt")
MARK = re.compile(r"0|[1-9][0-9]{0,9}")
MAX_BYTES = 1 << 20
RULERS = range(1, 21)
MARKS = range(3, 9)
COLUMNS = ("num_rulers marks_per_ruler best_scope lower_bound optimality status witness_file sha256 "
           "staged_witness staged_sha256 staged_check lb_source ub_source original_authors digitized_by "
           "submitter ai_tools_used import_ai_help verifier_revision reviewer verified_utc notes "
           "record_value record_holder record_utc best_by_someone_else").split()
HISTORY = ("entry_id parameter_key value record_state supersedes_entry_id status witness_file sha256 "
           "staged_witness staged_sha256 original_authors holder_key digitized_by submitter ai_tools_used "
           "verifier_revision reviewer event_utc listed_utc event_reason").split()


class Bad(ValueError):
    """A claim that does not hold."""


def need(condition, message):
    if not condition:
        raise Bad(message)


def simple_bound(rulers, marks):
    """Counting bound, plus 1 when parity rules out equality (README.md, 'Simple lower bound')."""
    m = rulers * marks * (marks - 1) // 2
    return m + (1 if marks % 2 == 1 and (m * (m + 1) // 2) % 2 == 1 else 0)


def check_bytes(data, rulers, marks, scope):
    """Raise Bad unless data is a (rulers x marks) set of exactly this scope. Return the rulers."""
    need(1 <= rulers <= 1000 and 3 <= marks <= 64 and 1 <= scope <= 10 ** 9, "parameters outside limits")
    need(len(data) <= MAX_BYTES, "file too large")
    need(b"\r" not in data, "CR line endings (use LF)")
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError:
        raise Bad("non-ASCII bytes") from None
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    body = [s for s in lines if not s.startswith("#")]
    need(len(body) == rulers, f"expected {rulers} rulers, found {len(body)}")
    seen, out = {}, []
    for number, line in enumerate(body, 1):
        tokens = line.split(" ")
        need(all(MARK.fullmatch(t) for t in tokens), f"ruler {number}: marks must be plain integers, one space apart")
        need(len(tokens) == marks, f"ruler {number}: expected {marks} marks, found {len(tokens)}")
        ruler = [int(t) for t in tokens]
        need(ruler[0] == 0, f"ruler {number}: does not start at 0")
        need(all(a < b for a, b in zip(ruler, ruler[1:])), f"ruler {number}: not strictly increasing")
        need(ruler[-1] <= scope, f"ruler {number}: mark above the claimed scope")
        for j in range(marks):
            for i in range(j):
                d = ruler[j] - ruler[i]
                need(d not in seen, f"difference {d} repeats (rulers {seen.get(d)} and {number})")
                seen[d] = number
        out.append(ruler)
    need(max(r[-1] for r in out) == scope, "largest mark is not the claimed scope")
    return out


def canonical(rulers):
    """RULES.md normal form: smaller of each ruler and its mirror image, then sorted."""
    return tuple(sorted(min(tuple(r), tuple(r[-1] - x for x in reversed(r))) for r in rulers))


def check_file(path):
    """Return (rulers, marks, scope, sha256, canonical form)."""
    match = NAME.fullmatch(path.name)
    need(match is not None, "file name is not DTS_<rulers>x<marks>_scope_<M>.txt")
    need(path.is_file() and not path.is_symlink(), "not a regular file")
    with path.open("rb") as handle:
        data = handle.read(MAX_BYTES + 1)
    n, marks, scope = map(int, match.groups())
    form = canonical(check_bytes(data, n, marks, scope))
    return n, marks, scope, hashlib.sha256(data).hexdigest(), form


def read_csv(path, columns):
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle, strict=True))
    need(rows and rows[0] == columns, f"{path.name}: columns differ from the format")
    need(all(len(r) == len(columns) for r in rows), f"{path.name}: a row has the wrong number of cells")
    return [dict(zip(columns, r)) for r in rows[1:]]


def number(row, key):
    need(MARK.fullmatch(row[key]) is not None, f"{key} is not a plain integer")
    return int(row[key])


def check_witness_cells(root, row, rulers, marks, scope, withdrawn=False):
    """Status rules plus the witness itself. Returns the relative path checked, or None.

    withdrawn: a later history entry says the file was taken out, so it must be absent.
    """
    status = row["status"]
    verified = [row[c] for c in ("witness_file", "sha256", "verifier_revision", "reviewer", "verified_utc") if c in row]
    staged = [row[c] for c in ("staged_witness", "staged_sha256")]
    if status == "VERIFIED":
        need(all(verified) and not any(staged), "VERIFIED needs witness, digest, revision, reviewer and date only")
        need(row["reviewer"].strip().lower() != row["submitter"].strip().lower(), "reviewer is the submitter")
        rel, digest, place = row["witness_file"], row["sha256"], "table/witnesses/"
    elif status == "STAGED":
        need(all(staged) and not any(verified), "STAGED needs a staged witness and digest and no reviewer fields")
        rel, digest, place = row["staged_witness"], row["staged_sha256"], "submissions/"
    else:
        need(status in ("CITED", "RETRACTED"), f"status {status!r} not used in this table")
        need(not any(verified) and not any(staged), f"{status} row must have no witness fields")
        return None
    need(rel.startswith(place) and ".." not in rel.split("/") and "\\" not in rel, f"{status} witness not under {place}")
    need(re.fullmatch(r"[0-9a-f]{64}", digest) is not None, "digest is not 64 lowercase hex digits")
    if withdrawn:
        need(status == "STAGED", "only a STAGED witness can be withdrawn this way")
        need(not (root / rel).exists(), "witness was withdrawn but the file is still here")
        return None
    n, k, s, actual, _ = check_file(root / rel)
    need((n, k, s) == (rulers, marks, scope), "witness file is for other parameters")
    need(actual == digest, "SHA-256 differs from the file")
    return rel


def check_row(root, row):
    n, marks = number(row, "num_rulers"), number(row, "marks_per_ruler")
    scope, lower = number(row, "best_scope"), number(row, "lower_bound")
    need(row["ai_tools_used"] in ("yes", "no", "unknown"), "ai_tools_used must be yes, no or unknown")
    need(all(row[c] for c in ("lb_source", "ub_source", "original_authors", "submitter")), "source or credit cell empty")
    need(simple_bound(n, marks) <= lower <= scope, "need simple bound <= lower_bound <= best_scope")
    unreviewed = "not peer reviewed" in row["notes"].lower()
    equal = "CLAIMED_OPTIMAL" if unreviewed else "PROVED_OPTIMAL"
    need(row["optimality"] == (equal if lower == scope else "OPEN"), "optimality does not match the bounds and notes")
    need(row["status"] != "RETRACTED", "a RETRACTED result belongs in history.csv only")
    return (n, marks), check_witness_cells(root, row, n, marks, scope)


def check_table(root):
    """Check everything under root. Return (errors, counts)."""
    errors, used, seen = [], set(), {}
    counts = dict(rows=0, STAGED=0, VERIFIED=0, CITED=0, PROVED_OPTIMAL=0, CLAIMED_OPTIMAL=0, OPEN=0,
                  history=0, witnesses=0)
    try:
        table = read_csv(root / "table/dts.csv", COLUMNS)
        history = read_csv(root / "table/history.csv", HISTORY)
    except (Bad, OSError, UnicodeDecodeError, csv.Error) as exc:
        return [f"table: {exc}"], counts
    for row in table:
        label = f"dts.csv {row['num_rulers']}x{row['marks_per_ruler']}"
        try:
            key, rel = check_row(root, row)
            need(key not in seen, "listed twice")
            seen[key] = row
            used.add(rel)
            counts["rows"] += 1
            counts[row["status"]] += 1
            counts[row["optimality"]] += 1
        except (Bad, OSError) as exc:
            errors.append(f"{label}: {exc}")
    for key in sorted({(n, k) for n in RULERS for k in MARKS} ^ set(seen)):
        errors.append(f"dts.csv {key[0]}x{key[1]}: missing from or outside the declared range")
    withdrawals = {r["supersedes_entry_id"]: r for r in history if r["event_reason"].startswith("Witness withdrawn ")}
    # History only grows (RULES.md): a later row supersedes or retracts an earlier one by naming it.
    named_later = {r["supersedes_entry_id"] for r in history if r["supersedes_entry_id"]}
    retracted = top2.retracted(history)
    ids = {}
    for row in history:
        label = f"history.csv {row['entry_id']}"
        try:
            need(row["entry_id"] and row["entry_id"] not in ids, "entry_id empty or repeated")
            match = re.fullmatch(r"DTS\(([0-9]+)x([0-9]+)\)", row["parameter_key"])
            need(match is not None, "parameter_key is not DTS(<rulers>x<marks>)")
            key, value = tuple(map(int, match.groups())), number(row, "value")
            need(row["record_state"] in ("ACTIVE", "SUPERSEDED", "RETRACTED"), "unknown record_state")
            need(row["ai_tools_used"] in ("yes", "no", "unknown"), "ai_tools_used must be yes, no or unknown")
            need(row["original_authors"] and row["holder_key"], "credit cell empty")
            if row["supersedes_entry_id"]:
                need(row["supersedes_entry_id"] in ids, "supersedes an entry not listed above it")
                need(ids[row["supersedes_entry_id"]]["parameter_key"] == row["parameter_key"], "supersedes another size")
            need(key in seen, "size not in dts.csv")
            best = int(seen[key]["best_scope"])
            if row["record_state"] == "RETRACTED":
                need(row["supersedes_entry_id"] and len(row["event_reason"].strip()) >= 12,
                     "a RETRACTED entry names the entry it retracts and gives the reason")
            elif row["entry_id"] in retracted:
                pass  # taken out by a later RETRACTED entry; its old cells stay as they were
            elif row["record_state"] == "ACTIVE" and row["entry_id"] in named_later:
                need(value >= best, "ACTIVE value beats the table's best_scope")  # superseded by a later row
            elif row["record_state"] == "ACTIVE":
                need(value == best, "ACTIVE value is not the table's best_scope")
            elif row["record_state"] == "SUPERSEDED":
                need(value > int(seen[key]["best_scope"]), "SUPERSEDED value is not worse than best_scope")
            later = withdrawals.get(row["entry_id"])
            if later is not None:
                need(all(later[c] == row[c] for c in ("parameter_key", "value", "holder_key", "event_utc", "record_state")),
                     "withdrawal entry is for another result")
                need(later["status"] == "CITED" and row["staged_sha256"] in later["event_reason"],
                     "withdrawal entry must be CITED and name the old digest")
            gone = later is not None or (row["entry_id"] in retracted and row["status"] == "STAGED")
            used.add(check_witness_cells(root, row, *key, value, withdrawn=gone))
            ids[row["entry_id"]] = row
            counts["history"] += 1
        except (Bad, OSError) as exc:
            errors.append(f"{label}: {exc}")
    pairs = top2.top2(history)
    for (n, marks), row in seen.items():
        first, second = pairs.get(f"DTS({n}x{marks})", (None, None))
        if first is None:
            errors.append(f"dts.csv {n}x{marks}: no history entry")
        elif top2.cells(first, second) != tuple(row[c] for c in COLUMNS[-4:]):
            errors.append(f"dts.csv {n}x{marks}: the record columns do not follow from history.csv")
    forms = {}
    for base in ("table/witnesses", "submissions"):
        for path in sorted((root / base).rglob("*")):
            rel = path.relative_to(root).as_posix()
            if not path.is_file():
                continue
            depth = len(path.relative_to(root / base).parts)
            if depth == 1 and path.name in (".gitkeep", "README.md"):
                continue  # only directly in table/witnesses/ or submissions/
            if base == "submissions" and depth == 2 and path.name == "HOW.md":
                continue  # each submission's own HOW.md, checked by check_submission_meta.py
            try:
                need(path.name.lower() != "how.md", "HOW.md is allowed only directly in submissions/<folder>/")
                n, marks, scope, _, form = check_file(path)
                need(form not in forms, f"same set as {forms.get(form)}, up to order and mirror image")
                forms[form] = rel
                counts["witnesses"] += 1
                if rel not in used:
                    print(f"NOTE {rel}: valid, not listed in the table yet")
            except (Bad, OSError) as exc:
                errors.append(f"{rel}: {exc}")
    return errors, counts


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check difference triangle sets exactly.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--table-root", type=Path)
    group.add_argument("--file", type=Path)
    args = parser.parse_args(argv)
    if args.file:
        try:
            n, marks, scope, digest, _ = check_file(args.file)
        except (Bad, OSError) as exc:
            print(f"FAIL {args.file.name}: {exc}")
            return 1
        low = simple_bound(n, marks)
        print(f"PASS {n} rulers, {marks} marks, scope {scope}, {n * marks * (marks - 1) // 2} distinct differences")
        print(f"simple lower bound {low}{': optimal' if low == scope else ''}; sha256 {digest}")
        return 0
    errors, counts = check_table(args.table_root)
    for line in errors:
        print("FAIL", line)
    print(", ".join(f"{k} {v}" for k, v in counts.items()))
    print("FAILED" if errors else "PASS: table, history and every witness file")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
