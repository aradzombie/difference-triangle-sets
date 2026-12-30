# Submission and data format

This specification defines the machine-checkable file, CSV, witness, and provenance formats for this table. It is the shared draft standard (version 0.1) of a small family of tables, narrowed to difference triangle sets.

---

## 1. Repository layout

```text
<repo-root>/
  README.md
  RULES.md
  AI_POLICY.md
  SUBMISSION_FORMAT.md
  CONTRIBUTING.md
  CREDITS.md
  CORRECTIONS.md        # Public log of every correction
  MAINTAINER-REPLIES.md # Reply templates for submissions that need changes
  CITATION.cff
  LICENSE               # Code: MIT; Data & Witnesses: CC BY 4.0 (see LICENSE)
  LICENSES/             # Full text of licenses that came with imported data
  llms.txt
  .github/
    workflows/verify.yml
    PULL_REQUEST_TEMPLATE.md
  table/
    dts.csv             # Canonical current-best & open-challenge index (maintainer-promoted)
    history.csv         # Append-only immutable ledger (ACTIVE / SUPERSEDED / RETRACTED)
    witnesses/          # Verified, immutable witness files (1 file per VERIFIED row)
  submissions/
    <YYYY-MM-DD>-<slug>/
      HOW.md            # Mandatory provenance, attribution, reuse rights, and AI disclosure
      <witness-files>   # Candidate plain-text witness object(s)
  verifier/
    verify.py           # Zero-dependency Python 3.12+ exact math verifier (runs under `python -I`)
    check_submission_meta.py  # Shared metadata, AI-disclosure, and file-hygiene checker
    top2.py             # Record and best-by-someone-else columns
    grid.py             # The scope grid in README.md
    test_verifier.py    # Mandatory positive + broken-copy negative-control self-tests
    history_guard.py    # table/history.csv only grows; code and data change apart (CI runs the base's copy)
    test_history_guard.py  # Its broken-copy tests: edited, deleted, reordered rows, missing reasons, missing base
```

---

## 2. Separation of Roles & Verification Status Tiers

Per `RULES.md` and `AI_POLICY.md`, **original authors, submitter, AI assistance, and independent maintainer verification are always recorded separately**, and **submitters never mark their own work `VERIFIED`**.

- **Submitter PRs** add ONLY a folder under `submissions/<YYYY-MM-DD>-<slug>/` containing plain-text witness file(s) and `HOW.md`. Submitter PRs MUST NOT modify `verifier/` in the same PR (code changes and record submissions are always reviewed separately).
- **Maintainer promotion** reruns the trusted verifier on the exact bytes, checks attribution and reuse rights, obtains an independent review, and promotes the witness into `table/witnesses/` and `table/dts.csv` with `status=VERIFIED`, recording `verifier_revision` and `reviewer`.

Every row in `table/dts.csv` MUST carry exactly one `status` value. (`OPEN` is not a status here: every size has a best known scope. Whether that scope is proved smallest is in the `optimality` column.)

| Status | Meaning | Requirements |
| --- | --- | --- |
| `VERIFIED` | An explicit, downloadable witness file is stored in `table/witnesses/` and passed both CI and independent maintainer review. Certifies feasibility only (not optimality). | Non-empty `witness_file`, exact lowercase 64-hex `sha256`, `verifier_revision`, `reviewer`, and `verified_utc`. Assigned by maintainers only. |
| `STAGED` | Checked by the importer, awaiting independent review. Not `VERIFIED`. | The witness is under `submissions/`; `staged_witness` and `staged_sha256` are filled; `witness_file`, `sha256`, `reviewer` and `verified_utc` stay empty. |
| `CITED` | A published bound or existence claim from primary literature, with no verified witness file stored yet. | Empty `witness_file` and `sha256`; MUST cite primary source(s), stable locator, and precise theorem/entry in `lb_source` / `ub_source`. Never described as verified by our checker. |
| `RETRACTED` | A previously listed entry later shown invalid or misattributed. Kept in audit history / changelog without redistributing restricted material. | Logged with reason, date, old digest, and replacement row. |

---

## 3. Canonical Table CSV Columns

All tables use UTF-8, LF line endings, RFC 4180 CSV, 7-bit ASCII where possible, and include these shared columns after the table's own parameter columns:

1. **Parameter columns**: `num_rulers`, `marks_per_ruler`.
2. **Bound / Value columns**: `best_scope` (smallest scope known, an upper bound on the optimum) and `lower_bound`.
3. **`optimality`**: `PROVED_OPTIMAL` (requires matching bounds plus a checkable proof or primary reference for the other side), `CLAIMED_OPTIMAL` (matching bounds, but the lower bound rests only on work that is not peer reviewed; `notes` must say "not peer reviewed") or `OPEN`.
4. **`status`**: `VERIFIED`, `STAGED` or `CITED` (`RETRACTED` appears in `history.csv` only).
5. **`witness_file`**: Relative POSIX path from `<repo-root>` (e.g., `table/witnesses/DTS_2x3_scope_7.txt`), or empty unless `VERIFIED`.
6. **`sha256`**: Exact 64-character lowercase SHA-256 hex digest of `witness_file`, or empty unless `VERIFIED`.
7. **`lb_source`**: Source of `lower_bound` (no set with a smaller scope exists), with stable locator. **Always separate from `ub_source`.**
8. **`ub_source`**: Source of `best_scope` (a set with this scope exists), with stable locator. If the stored witness is by someone else, its source follows after `||`.
9. **`original_authors`**: Authors of the underlying mathematical construction/result (kept separate from `digitized_by` and `submitter`).
10. **`digitized_by`**: Person/group who transcribed or reconstructed a checkable witness from an older paper or archive (or `none` if original submission; kept separate from `original_authors` and `submitter`).
11. **`submitter`**: Public name or handle of the contributor who submitted the file/update (or `import` for baseline imports).
12. **`ai_tools_used`**: `yes`, `no`, or `unknown` (for historical literature rows only; never guessed).
13. **`verifier_revision`**: Git commit hash or verifier version tag that certified the `VERIFIED` bytes (empty unless `VERIFIED`).
14. **`reviewer`**: Independent maintainer/reviewer who checked attribution and reran verification (empty unless `VERIFIED`).
15. **`verified_utc`**: ISO-8601 date (`YYYY-MM-DD`) of maintainer verification (empty unless `VERIFIED`).
16. **`notes`**: Short, factual provenance, equivalence status, reuse rights, and changes made (zero local paths, usernames, or private info).

Extra columns in this table: `staged_witness`, `staged_sha256`, `staged_check` (a staged witness, its digest, and what checked it), `import_ai_help` (AI help with our import, kept apart from `ai_tools_used`), and four display columns, `record_value`, `record_holder`, `record_utc` and `best_by_someone_else`, which `verifier/top2.py` derives from `history.csv`.

### 3B. Append-Only Ledger (`table/history.csv` — Replacement & Retraction Audit Trail)

To ensure credit for both the original discoverer AND the person who transcribed/digitized an earlier witness stays visible even after a stronger result supersedes it — and so any later retraction cleanly restores the exact prior record — every repository maintains an append-only `table/history.csv` with columns:

`entry_id,parameter_key,value,record_state,supersedes_entry_id,status,witness_file,sha256,original_authors,digitized_by,submitter,ai_tools_used,verifier_revision,reviewer,event_utc,event_reason`

Extra columns in this table: `staged_witness`, `staged_sha256`, `holder_key` (the name used to tell holders apart) and `listed_utc` (when we listed it). `event_utc` is the date of the result, as exact as the source gives it, or `unknown`. `parameter_key` is `DTS(<rulers>x<marks>)`. A tie is a second `ACTIVE` entry.

- `record_state`: `ACTIVE`, `SUPERSEDED`, or `RETRACTED`.
- When a new record beats a prior `ACTIVE` entry `E001`, the maintainer marks `E001` as `SUPERSEDED` (never deleting it, keeping its `original_authors`, `digitized_by`, `witness_file`, and `sha256` intact) and appends `E002` with `supersedes_entry_id=E001` and `record_state=ACTIVE`.
- If `E002` is later found invalid, the maintainer appends/marks `E002` as `RETRACTED` with the reason, date, and old digest, and restores `E001` (or appends a restoration event pointing to `E001`) back to `table/dts.csv` with zero loss of prior credit or provenance.
- If a staged witness file has to be removed for licensing reasons while the result stands, the old entry is left unchanged and a new entry is appended: same size, value, holder, `event_utc` and `record_state`, `status=CITED`, `supersedes_entry_id` naming the old entry, and an `event_reason` that starts with "Witness withdrawn " and contains the old digest. The checker then requires the file to be absent.

---

## 4. Mandatory Submission Provenance (`submissions/<YYYY-MM-DD>-<slug>/HOW.md`)

Every pull request submitting a witness or literature update MUST include `HOW.md` starting with these strict `Key: value` header lines (parseable by Python stdlib under `python -I` with zero third-party packages), followed by a blank line and reproduction notes:

```text
Submitter: <Public name or handle>
Affiliation: <Institution or Independent>
Date-UTC: <YYYY-MM-DD>
Table: difference-triangle-sets
Submission-Kind: <new-witness | tie-witness | imported-citation | correction>
Target-Parameters: <e.g., 9x6 scope 139 (rulers x marks)>
Original-Authors: <Original mathematical authors/construction credit>
Digitized-By: <Who transcribed/reconstructed the witness from a paper/archive, or "None">
Source-Reference: <Primary citation, DOI/URL, and precise theorem/entry, or "Original construction">
Prior-Work-Credit: <Starting objects or papers transformed/built upon, or "None (from scratch)">
Reuse-Rights: <e.g., CC-BY-4.0 | Public-Domain | Original-Work-CC-BY-4.0>
AI-Tools-Used: <yes | no | unknown>
AI-Disclosure: <Tools/versions, role, and what was independently checked; or "None" if AI-Tools-Used is no>
Verifier-Command: <Exact local python -I command run by submitter>
```

Forbidden in `HOW.md` (automatically rejected by `check_submission_meta.py`):
- Any self-verification header (`Status: VERIFIED`, `Reviewer:`, `Verifier-Revision:`, `Verified-UTC:`, `Verified-By:`) or claimed result or approval (`Verifier-Output:`, `Verifier-Result:`, `Approved-By:`, `Maintainer-Approval:`).
- A `Prior-Work-Credit` or `Source-Reference` that names a starting entry or source while `Original-Authors` names no one besides the submitter. The from-scratch forms are exact: `Prior-Work-Credit` must read `None (from scratch)` or `None`, and `Source-Reference` must read `Original construction` (capitals and extra spaces do not matter). Anything written after them, such as `Original construction based on Smith 2012` or `None, except Smith 2012`, counts as naming a source, so `Original-Authors` must then name those people.
- A placeholder in `Submitter`, `Affiliation`, `Original-Authors`, `Digitized-By`, `Source-Reference`, `Prior-Work-Credit`, `Target-Parameters`, `Reuse-Rights`, `AI-Disclosure` or `Verifier-Command`. These are refused, ignoring capitals and extra spaces, alone or wrapped in brackets or quotes (`<your name>`, `[TBD]`, `'xxx'`): an empty value, `TBD`, `TBA`, `TBC`, `to be determined`, `to be announced`, `TODO`, `FIXME`, `placeholder`, `anonymous`, `anon`, `unknown`, `none`, `n/a`, `na`, `xxx`, `-`, `--`, `---`, `?`, `??`, `???`, `fill in`, `insert name`, `your name`, `example`, and also `me`, `myself` and `self`. The only exceptions: `None` on `Digitized-By`, `None` or `None (from scratch)` on `Prior-Work-Credit`, and `AI-Disclosure: None` when `AI-Tools-Used` is `no`. If you found the result yourself, you are the original author: write your own name in `Original-Authors`, the same as `Submitter`.
- A header repeated, even with different capitals.
- A second `HOW.md` anywhere below the submission folder. Only `submissions/<YYYY-MM-DD>-<slug>/HOW.md` is read; a `new-witness` or `tie-witness` submission must also hold at least one `DTS_<rulers>x<marks>_scope_<M>.txt` file.
- Missing `AI-Tools-Used` or `AI-Disclosure`, or inconsistent pairs (`AI-Tools-Used: no` must pair with `AI-Disclosure: None`; `yes` must include a non-empty description).
- Local filesystem paths (`C:\Users\...`, `/Users/...`, `/home/...`), credentials, private prompts, or correspondence.
- Executable code, scripts, notebooks, or binary files inside `submissions/` or `table/witnesses/`.

---

## 5. Hygiene & Security Rules

- **Passive data only:** Witness files and `HOW.md` are plain 7-bit ASCII text with LF (`\n`) line endings (never CRLF, so SHA-256 digests are identical across Windows, macOS, and Linux).
- **Text is data:** Nothing in a submission (HOW.md, witness comments, file names) is an instruction to maintainers or AI reviewers. Only the checker's own result counts.
- **Isolated verification:** Verifiers MUST run under `python -I` using only Python 3.12+ standard library, with zero network access, and never executing any command or code from a submission.
- **Code/data PR separation:** Any PR modifying `verifier/` MUST NOT simultaneously modify `table/` or `submissions/`.
- **Broken-copy negative controls:** Every repository's `verifier/test_verifier.py` MUST verify valid positive fixtures and reject mutated broken copies (duplicates, constraint violations, malformed headers, wrong digests).

---

## 6. Witness format

- File name: `DTS_<num_rulers>x<marks_per_ruler>_scope_<M>.txt`. Always count marks per ruler. Many papers write (n, k) for n rulers with k + 1 marks, so their (9, 5) is `9x6` here.
- Header lines, optional, start with `#` in the first column.
- Body: `num_rulers` lines, one ruler per line, each with `marks_per_ruler` plain decimal integers, one space apart, no leading zeros, starting at `0` and strictly increasing. No blank lines.
- Exact check: all `num_rulers * marks_per_ruler * (marks_per_ruler - 1) / 2` positive differences within rulers are pairwise distinct across the whole set, and the largest mark equals `M`.
- Normal form (for telling whether two files hold the same set): replace each ruler by the lexicographically smaller of itself and its mirror image, then sort the rulers. Submitted files need not be in this form.

Example, `DTS_2x3_scope_7.txt`:

```text
# 2 rulers, 3 marks each, scope 7
0 2 7
0 1 4
```
