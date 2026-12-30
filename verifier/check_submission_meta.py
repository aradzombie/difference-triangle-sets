#!/usr/bin/env python3
"""Shared zero-dependency metadata, AI-disclosure, and file-hygiene checker.

Runs under `python -I` (isolated mode, stdlib only, zero network, passive data only).
Enforces STANDARD/SUBMISSION_FORMAT.md, RULES.md, and AI_POLICY.md across all tables.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REQUIRED_KEYS = (
    "Submitter",
    "Affiliation",
    "Date-UTC",
    "Table",
    "Submission-Kind",
    "Target-Parameters",
    "Original-Authors",
    "Digitized-By",
    "Source-Reference",
    "Prior-Work-Credit",
    "Reuse-Rights",
    "AI-Tools-Used",
    "AI-Disclosure",
    "Verifier-Command",
)

FORBIDDEN_KEYS = {
    "status",
    "reviewer",
    "verifier-revision",
    "verified-utc",
    "verified-by",
    "verifier-output",
    "verifier-result",
    "approved-by",
    "maintainer-approval",
}

# Text in a submission is data. Nothing in it is run or obeyed; these headers would claim a
# result or an approval that only the checker and a maintainer can give.

# The placeholder list shared by all three tables. Compared after trimming, collapsing spaces
# and ignoring case, and also inside brackets or quotes ("<your name>", "[TBD]", "'xxx'").
SHARED_PLACEHOLDERS = frozenset({
    "", "tbd", "tba", "tbc", "to be determined", "to be announced", "todo", "fixme", "placeholder",
    "anonymous", "anon", "unknown", "none", "n/a", "na", "xxx", "-", "--", "---", "?", "??", "???",
    "fill in", "insert name", "your name", "example",
})
# Refused here before the shared list existed; kept so nothing that failed before passes now.
EXTRA_PLACEHOLDERS = frozenset({"me", "myself", "self"})
PLACEHOLDERS = SHARED_PLACEHOLDERS | EXTRA_PLACEHOLDERS
WRAPPERS = ("<>", "[]", "()", "{}", '""', "''", "``")
# Credit and identity headers: a placeholder here would be trusted unchecked. AI-Disclosure is
# checked with AI-Tools-Used below.
NO_PLACEHOLDER_KEYS = (
    "Submitter", "Affiliation", "Original-Authors", "Digitized-By", "Source-Reference",
    "Prior-Work-Credit", "Target-Parameters", "Reuse-Rights", "Verifier-Command",
)
# The exact forms SUBMISSION_FORMAT.md gives for "nothing to credit". Only these, after
# normalize(); anything added after them ("None, except Smith 2012") names prior work.
NONE_FORMS = {
    "Digitized-By": frozenset({"none"}),
    "Prior-Work-Credit": frozenset({"none", "none (from scratch)"}),
}
FROM_SCRATCH = NONE_FORMS["Prior-Work-Credit"]
ORIGINAL = frozenset({"original construction"})
WITNESS_KINDS = ("new-witness", "tie-witness")
WITNESS_NAME = re.compile(r"DTS_([1-9][0-9]{0,3})x([1-9][0-9]?)_scope_([1-9][0-9]{0,9})[.]txt")
FOLDER_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9][a-z0-9-]*$")
ROOT_FILES = {"README.md", ".gitkeep"}

ALLOWED_TABLES = {
    "permutation-codes",
    "difference-triangle-sets",
    "difference-sets",
}

ALLOWED_KINDS = {
    "new-witness",
    "tie-witness",
    "imported-citation",
    "correction",
}

ALLOWED_AI_VALUES = {"yes", "no", "unknown"}

FORBIDDEN_EXTENSIONS = {
    ".py",
    ".sh",
    ".bat",
    ".cmd",
    ".ps1",
    ".exe",
    ".dll",
    ".so",
    ".dylib",
    ".ipynb",
    ".pkl",
    ".pickle",
    ".zip",
    ".tar",
    ".gz",
    ".7z",
    ".jar",
    ".js",
    ".rb",
    ".pl",
    ".c",
    ".cpp",
    ".h",
    ".rs",
}

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LOCAL_PATH_PATTERNS = (
    re.compile(r"(?i)[a-z]:\\users\\"),
    re.compile(r"(?i)[a-z]:/users/"),
    re.compile(r"(?i)/users/[a-z0-9._-]+/"),
    re.compile(r"(?i)/home/[a-z0-9._-]+/"),
)


def normalize(value: str) -> str:
    """Trim, collapse runs of whitespace to one space, and ignore case."""
    return " ".join(value.split()).casefold()


def is_placeholder(value: str) -> bool:
    """True if value is a placeholder word, alone or wrapped in brackets or quotes."""
    text = normalize(value)
    while True:
        if text in PLACEHOLDERS:
            return True
        for left, right in WRAPPERS:
            if len(text) >= 2 and text[0] == left and text[-1] == right:
                text = normalize(text[1:-1])
                break
        else:
            return False


def check_text_hygiene(path: Path) -> list[str]:
    errors: list[str] = []
    raw = path.read_bytes()
    if b"\r" in raw:
        errors.append(f"{path.name}: contains CR/CRLF line endings (use LF only)")
    if raw.startswith(b"\xef\xbb\xbf"):
        errors.append(f"{path.name}: contains UTF-8 BOM (disallowed)")
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError:
        errors.append(f"{path.name}: contains non-ASCII bytes (use 7-bit ASCII)")
        text = raw.decode("utf-8", errors="replace")
    for pat in LOCAL_PATH_PATTERNS:
        if pat.search(text):
            errors.append(f"{path.name}: contains local filesystem path ({pat.pattern})")
            break
    return errors


def read_headers(path: Path) -> tuple[dict[str, str], list[str], list[str], int]:
    """Parse the 'Key: value' block. Return (headers, errors, lines, index of the blank line)."""
    errors: list[str] = []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()

    headers: dict[str, str] = {}
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        if line.strip() == "":
            break
        if ":" not in line:
            errors.append(
                f"{path.name}: line {idx + 1} in header block is not 'Key: value'"
            )
            idx += 1
            continue
        key, val = line.split(":", 1)
        key = key.strip()
        val = val.strip()
        low = key.lower()
        if low in FORBIDDEN_KEYS:
            errors.append(
                f"{path.name}: forbidden self-verification header '{key}' (maintainers only)"
            )
        if low in {k.lower() for k in headers}:
            errors.append(f"{path.name}: duplicate header '{key}' (header names are compared ignoring case)")
        headers[key] = val
        idx += 1
    return headers, errors, lines, idx


def check_how_md(path: Path) -> list[str]:
    if not path.is_file():
        return [f"missing required file: {path.name}"]
    errors = check_text_hygiene(path)
    headers, header_errors, lines, idx = read_headers(path)
    errors.extend(header_errors)

    for req in REQUIRED_KEYS:
        if req not in headers or not headers[req]:
            errors.append(f"{path.name}: missing or empty required header '{req}'")

    if "Date-UTC" in headers and not DATE_RE.match(headers["Date-UTC"]):
        errors.append(
            f"{path.name}: Date-UTC '{headers['Date-UTC']}' must match YYYY-MM-DD"
        )

    if "Table" in headers and headers["Table"] not in ALLOWED_TABLES:
        errors.append(
            f"{path.name}: Table '{headers['Table']}' not in {sorted(ALLOWED_TABLES)}"
        )

    if (
        "Submission-Kind" in headers
        and headers["Submission-Kind"] not in ALLOWED_KINDS
    ):
        errors.append(
            f"{path.name}: Submission-Kind '{headers['Submission-Kind']}' not in {sorted(ALLOWED_KINDS)}"
        )

    ai_used = headers.get("AI-Tools-Used", "")
    ai_disc = headers.get("AI-Disclosure", "")
    if ai_used not in ALLOWED_AI_VALUES:
        errors.append(
            f"{path.name}: AI-Tools-Used '{ai_used}' must be one of {sorted(ALLOWED_AI_VALUES)}"
        )
    else:
        if ai_used == "no" and ai_disc != "None":
            errors.append(
                f"{path.name}: AI-Tools-Used is 'no' so AI-Disclosure must be exactly 'None'"
            )
        if ai_used == "unknown" and ai_disc and is_placeholder(ai_disc):
            errors.append(f"{path.name}: AI-Disclosure '{ai_disc}' is a placeholder; say what you did and what is unknown")
        if ai_used == "yes" and is_placeholder(ai_disc):
            errors.append(
                f"{path.name}: AI-Tools-Used is 'yes' so AI-Disclosure must describe tools and checks"
            )
        if ai_used == "unknown" and headers.get("Submission-Kind") != "imported-citation":
            errors.append(
                f"{path.name}: AI-Tools-Used 'unknown' is only permitted for historical imported-citation records"
            )

    for key in NO_PLACEHOLDER_KEYS:
        val = headers.get(key, "")
        if val and normalize(val) in NONE_FORMS.get(key, ()):
            continue  # "None" really means none here
        if val and is_placeholder(val):
            hint = ""
            if key == "Original-Authors":
                hint = (" If you found the result yourself, write your own name here, the same as"
                        " Submitter; otherwise name the people whose work it is")
            errors.append(f"{path.name}: {key} '{val}' is a placeholder; give a real value.{hint}")

    errors.extend(check_credit(path.name, headers))

    body = "\n".join(lines[idx + 1 :]).strip() if idx < len(lines) else ""
    if len(body) < 20:
        errors.append(
            f"{path.name}: missing reproduction/method notes after blank line"
        )

    return errors


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def check_credit(name: str, headers: dict[str, str]) -> list[str]:
    """Flag a submission that builds on someone's entry or source but credits no one else.

    Built on prior work: Prior-Work-Credit is not exactly "None" or "None (from scratch)", or
    Source-Reference is not exactly "Original construction" (compared with normalize()). Text
    after those phrases ("based on Smith 2012", "except ...") counts as naming prior work. Then
    Original-Authors must name someone other than the submitter.
    """
    prior = headers.get("Prior-Work-Credit", "").strip()
    source = headers.get("Source-Reference", "").strip()
    authors = headers.get("Original-Authors", "").strip()
    if not prior or not source:
        return []  # reported above as missing
    built_on_prior = normalize(prior) not in FROM_SCRATCH
    built_on_source = normalize(source) not in ORIGINAL
    if not (built_on_prior or built_on_source):
        return []
    own = set(_words(headers.get("Submitter", "")))
    others = [w for w in _words(authors) if w not in own and w not in PLACEHOLDERS]
    if not is_placeholder(authors) and others:
        return []
    what = f"Prior-Work-Credit '{prior}'" if built_on_prior else f"Source-Reference '{source}'"
    exact = ""
    if built_on_prior and normalize(prior).startswith("none"):
        exact = " A from-scratch entry must read exactly 'None (from scratch)'; text after it is read as prior work."
    elif not built_on_prior and normalize(source).startswith("original"):
        exact = " An original construction must read exactly 'Original construction'; text after it is read as a source."
    return [
        f"{name}: {what} names a starting entry or source, but Original-Authors names no one "
        "besides the submitter. Add the people whose ruler, table entry or method you used to "
        "Original-Authors, and name their entry in Prior-Work-Credit (see CONTRIBUTING.md, Credits)." + exact
    ]


def check_submission_dir(sub_dir: Path) -> list[str]:
    errors: list[str] = []
    if not sub_dir.is_dir():
        return [f"not a directory: {sub_dir}"]

    how_path = sub_dir / "HOW.md"
    errors.extend(check_how_md(how_path))

    witnesses = []
    for item in sorted(sub_dir.rglob("*")):
        if item.is_dir():
            continue
        if item.suffix.lower() in FORBIDDEN_EXTENSIONS:
            errors.append(
                f"{item.name}: forbidden executable/archive/code extension '{item.suffix}'"
            )
            continue
        if item == how_path:
            continue
        rel = item.relative_to(sub_dir).as_posix()
        if item.name.lower() == "how.md":
            # Only the top-level HOW.md is read as metadata; a nested one would be skipped by
            # verify.py and never header-checked here, so it is not allowed at all.
            errors.append(
                f"{rel}: HOW.md is allowed only directly in submissions/<folder>/, not in a subfolder"
            )
            continue
        errors.extend(check_text_hygiene(item))
        if WITNESS_NAME.fullmatch(item.name):
            witnesses.append(item)

    # Allowed only for imported-citation or correction without witness file
    if how_path.is_file() and not witnesses:
        kind = read_headers(how_path)[0].get("Submission-Kind", "")
        if kind in WITNESS_KINDS:
            errors.append(
                f"{sub_dir.name}: {kind} submission contains no witness file "
                "(DTS_<rulers>x<marks>_scope_<M>.txt) besides HOW.md"
            )

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check submission metadata and hygiene.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--submission-dir", type=Path, help="Single submission folder to check.")
    group.add_argument("--how-file", type=Path, help="Single HOW.md file to check.")
    group.add_argument(
        "--submissions-root",
        type=Path,
        help="Root submissions/ directory containing <YYYY-MM-DD>-<slug>/ folders.",
    )
    args = parser.parse_args(argv)

    all_errors: list[str] = []
    if args.how_file is not None:
        all_errors.extend(check_how_md(args.how_file))
    elif args.submission_dir is not None:
        all_errors.extend(check_submission_dir(args.submission_dir))
    else:
        root: Path = args.submissions_root
        if not root.exists():
            print(f"PASS: no submissions directory at {root} (nothing to check).")
            return 0
        subdirs = []
        for p in sorted(root.iterdir()):
            if p.is_dir():
                if not FOLDER_RE.match(p.name):
                    all_errors.append(f"{p.name}: folder name must be <YYYY-MM-DD>-<slug> (lowercase)")
                subdirs.append(p)
            elif p.name not in ROOT_FILES:
                all_errors.append(
                    f"{p.name}: file directly in {root.name}/; put it in a submission folder with a HOW.md"
                )
        if not subdirs and not all_errors:
            print(f"PASS: no submission folders under {root}.")
            return 0
        for sd in subdirs:
            for err in check_submission_dir(sd):
                all_errors.append(f"{sd.name}: {err}")

    if all_errors:
        for err in all_errors:
            print(f"FAIL: {err}")
        return 1

    print("PASS: submission metadata, AI disclosure, and file hygiene checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
