"""History guard: table/history.csv only grows, and code and data never change together.
Python 3.12+, standard library only. Self-contained on purpose: CI runs the copy stored in the
base commit (git show <base>:verifier/history_guard.py), so a change cannot loosen its own check.

    python -I -B verifier/history_guard.py --base <sha> [--head <sha>] [--repo .]

Rules (RULES.md, "History is append-only"):
  * every base line of history.csv is still there at the head, byte for byte, in the same order;
    new rows go only at the end;
  * a change must not touch verifier/ or .github/ together with table/ or submissions/;
  * a new row that beats every earlier value of its size names the row it supersedes (same size,
    listed above); an equal value (a matching entry) or an older, worse result may stand alone;
  * a new RETRACTED row, or a new "Witness withdrawn" row, names its row and gives a real reason;
  * a new row whose value is worse than the row it supersedes says why (the reason contains "worse").
The base must be a commit present in the clone. A missing base fails; there is no fallback.
"""
import argparse
import csv
import io
import re
import subprocess
import sys

HISTORY = "table/history.csv"
CODE = ("verifier/", ".github/")
DATA = ("table/", "submissions/")
MARK = re.compile(r"0|[1-9][0-9]{0,9}")
PLACEHOLDERS = {"", "none", "n/a", "na", "-", "--", "?", "unknown", "tbd", "todo", "tba", "xxx",
                "reason", "placeholder", "withdrawn", "retracted", "witness withdrawn", "see above", "."}


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, check=False)


def is_commit(repo, sha):
    return bool(re.fullmatch(r"[0-9a-f]{7,64}", sha)) and git(repo, "cat-file", "-e", f"{sha}^{{commit}}").returncode == 0


def blob(repo, sha, path):
    """Bytes of path at sha, or None if the path is absent there."""
    out = git(repo, "show", f"{sha}:{path}")
    return out.stdout if out.returncode == 0 else None


def physical_lines(data):
    lines = data.split(b"\n")
    if lines and lines[-1] == b"":
        lines.pop()
    return lines


def placeholder(reason):
    words = re.sub(r"\s+", " ", reason).strip().lower()
    return words in PLACEHOLDERS or len(words) < 12


def check_history(base, head):
    """Return a list of errors for the move from base bytes to head bytes."""
    if head is None:
        return [f"{HISTORY} is missing at the head"]
    if b"\r" in head:
        return [f"{HISTORY} has CR bytes at the head (use LF)"]
    old, new = physical_lines(base), physical_lines(head)
    if base and not base.endswith(b"\n"):
        return [f"{HISTORY} at the base does not end with a newline; fix that in a code-only change first"]
    for i, line in enumerate(old):
        if i >= len(new):
            return [f"{HISTORY}: base line {i + 1} and after are gone (rows deleted)"]
        if new[i] != line:
            return [f"{HISTORY}: base line {i + 1} changed (edit, deletion or reordering); "
                    "status changes go in new rows at the end"]
    try:
        old_rows = list(csv.DictReader(io.StringIO(base.decode("utf-8"), newline="")))
        rows = list(csv.DictReader(io.StringIO(head.decode("utf-8"), newline="")))
    except (UnicodeDecodeError, csv.Error) as exc:
        return [f"{HISTORY}: unreadable ({exc})"]
    errors, seen = [], {r.get("entry_id"): r for r in old_rows}
    for row in rows[len(old_rows):]:
        label = f"{HISTORY} new row {row.get('entry_id')}"
        if None in row or None in row.values():
            errors.append(f"{label}: wrong number of cells")
            continue
        key, target, reason = row["parameter_key"], row["supersedes_entry_id"], row["event_reason"]
        retract = row["record_state"] == "RETRACTED" or row["status"] == "RETRACTED"
        withdraw = reason.startswith("Witness withdrawn")
        earlier = [r for r in seen.values() if r["parameter_key"] == key and MARK.fullmatch(r["value"])]
        if target:
            if target not in seen:
                errors.append(f"{label}: supersedes {target}, which is not listed above it")
            elif seen[target]["parameter_key"] != key:
                errors.append(f"{label}: supersedes {target}, a row for another size")
            else:
                try:
                    if int(row["value"]) > int(seen[target]["value"]) and "worse" not in reason.lower():
                        errors.append(f"{label}: value {row['value']} is worse than {target}'s "
                                      f"{seen[target]['value']}; the reason must say why (use the word 'worse')")
                except ValueError:
                    errors.append(f"{label}: value is not a whole number")
        elif retract or withdraw or (earlier and MARK.fullmatch(row["value"])
                                     and int(row["value"]) < min(int(r["value"]) for r in earlier)):
            errors.append(f"{label}: must name the row it supersedes, retracts or withdraws (supersedes_entry_id)")
        why = re.sub(r"^Witness withdrawn\s*[0-9-]*\s*:?", "", reason) if withdraw else reason
        if (retract or withdraw) and placeholder(why):
            errors.append(f"{label}: a retraction or withdrawal needs a real reason in event_reason")
        seen[row["entry_id"]] = row
    return errors


def check_paths(repo, base, head):
    out = git(repo, "diff", "--name-only", "--no-renames", base, head)
    if out.returncode != 0:
        return ["git diff failed"]
    names = out.stdout.decode("utf-8", "replace").splitlines()
    code = [n for n in names if n.startswith(CODE)]
    data = [n for n in names if n.startswith(DATA)]
    if code and data:
        return [f"code and data change together ({code[0]} and {data[0]}); send them as separate changes"]
    return []


def main(argv=None):
    parser = argparse.ArgumentParser(description="Append-only history and code-vs-data guard.")
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--repo", default=".")
    args = parser.parse_args(argv)
    head = git(args.repo, "rev-parse", "--verify", f"{args.head}^{{commit}}")
    if head.returncode != 0:
        print(f"FAIL: head {args.head} is not a commit")
        return 1
    head = head.stdout.decode().strip()
    if not is_commit(args.repo, args.base):
        print(f"FAIL: base commit {args.base} is not in this clone (force push, or a history rewrite?). "
              "Failing closed: there is no fallback base.")
        return 1
    base_bytes = blob(args.repo, args.base, HISTORY)
    errors = check_paths(args.repo, args.base, head)
    if base_bytes is None:
        errors.append(f"{HISTORY} is missing at the base; only a first push may add it")
    else:
        errors += check_history(base_bytes, blob(args.repo, head, HISTORY))
    for line in errors:
        print("FAIL", line)
    print("FAILED" if errors else f"PASS: history grows only at the end, code and data apart ({args.base[:7]}..{head[:7]})")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
