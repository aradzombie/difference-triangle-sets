"""Self-tests for history_guard.py: honest growth passes, rewritten history fails.
Python 3.12+, standard library only; needs git on the path.

    python -I -B verifier/test_history_guard.py
"""
import contextlib
import csv
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import history_guard as guard  # noqa: E402
import top2  # noqa: E402
import verify  # noqa: E402

ROOT = HERE.parent
HISTORY = "table/history.csv"


def row_bytes(cells):
    out = io.StringIO(newline="")
    csv.writer(out, lineterminator="\n").writerow([cells.get(c, "") for c in verify.HISTORY])
    return out.getvalue().encode("utf-8")


def rows_of(data):
    return list(csv.DictReader(io.StringIO(data.decode("utf-8"), newline="")))


class Guard(unittest.TestCase):
    """Each test: a base commit holding today's table, then one change, then the guard's verdict."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        for part in ("table", "submissions", "verifier"):
            shutil.copytree(ROOT / part, self.repo / part, ignore=shutil.ignore_patterns("__pycache__"))
        self.git("init", "-q")
        for key, value in (("user.name", "test"), ("user.email", "nobody"), ("core.autocrlf", "false"),
                           ("commit.gpgsign", "false")):
            self.git("config", key, value)
        self.commit("base")
        self.base = self.git("rev-parse", "HEAD")
        self.original = self.read(HISTORY)
        self.rows = rows_of(self.original)

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        out = subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True, text=True, check=True)
        return out.stdout.strip()

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)

    def read(self, rel):
        return (self.repo / rel).read_bytes()

    def write(self, rel, data):
        (self.repo / rel).write_bytes(data)

    def verdict(self, base=None):
        self.commit("head")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = guard.main(["--repo", str(self.repo), "--base", base or self.base])
        return code, out.getvalue()

    def assertFails(self, text, base=None):
        code, out = self.verdict(base)
        self.assertEqual(code, 1, out)
        self.assertIn(text, out)

    def assertPasses(self):
        code, out = self.verdict()
        self.assertEqual(code, 0, out)
        self.assertEqual(verify.check_table(self.repo)[0], [], "verify.py must accept the same change")

    def append(self, **cells):
        self.write(HISTORY, self.original + row_bytes(cells))

    # -- must pass --------------------------------------------------------------------------------

    def test_no_change(self):
        self.assertPasses()

    def test_existing_withdrawals_are_honest_new_rows(self):
        withdrawals = [r for r in self.rows if r["event_reason"].startswith("Witness withdrawn ")]
        self.assertEqual(len(withdrawals), 10)
        cut = self.original.split(b"\n")
        base = b"\n".join(cut[:-11]) + b"\n"  # everything before the ten withdrawal rows
        self.assertTrue(all(r.startswith(b"E") and b"Witness withdrawn" in r for r in cut[-11:-1]))
        self.assertEqual(guard.check_history(base, self.original), [])

    def test_proper_new_entry(self):
        """A better result for an OPEN size: a new row at the end, the old row left as it was."""
        table = list(csv.DictReader(io.StringIO(self.read("table/dts.csv").decode("utf-8"), newline="")))
        size = next(t for t in table if t["optimality"] == "OPEN" and int(t["best_scope"]) > int(t["lower_bound"]) + 1)
        key = f"DTS({size['num_rulers']}x{size['marks_per_ruler']})"
        old = [r for r in self.rows if r["parameter_key"] == key and r["record_state"] == "ACTIVE"][-1]
        better = int(size["best_scope"]) - 1
        new = dict(old, entry_id="TEST-NEW-01", value=str(better), supersedes_entry_id=old["entry_id"],
                   status="CITED", witness_file="", sha256="", staged_witness="", staged_sha256="",
                   original_authors="Test Author", holder_key="Test Author", event_utc="2026-12-30",
                   listed_utc="2026-12-30", event_reason="Test Author, A test reference, 2026")
        self.append(**new)
        first, second = top2.top2(rows_of(self.read(HISTORY)))[key]
        size.update(best_scope=str(better), ub_source="Test Author, A test reference, 2026",
                    original_authors="Test Author", witness_file="", sha256="", staged_witness="",
                    staged_sha256="", staged_check="", status="CITED")
        size.update(zip(verify.COLUMNS[-4:], top2.cells(first, second)))
        out = io.StringIO(newline="")
        writer = csv.DictWriter(out, verify.COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
        self.write("table/dts.csv", out.getvalue().encode("utf-8"))
        self.assertPasses()

    def test_proper_withdrawal(self):
        """Take a STAGED witness out: delete the file, add a CITED 'Witness withdrawn' row naming it."""
        old = next(r for r in self.rows if r["status"] == "STAGED" and r["record_state"] == "ACTIVE"
                   and not any(w["supersedes_entry_id"] == r["entry_id"] for w in self.rows))
        (self.repo / old["staged_witness"]).unlink()
        table = list(csv.DictReader(io.StringIO(self.read("table/dts.csv").decode("utf-8"), newline="")))
        for t in table:
            if t["staged_witness"] == old["staged_witness"]:
                t.update(status="CITED", staged_witness="", staged_sha256="", staged_check="")
        out = io.StringIO(newline="")
        writer = csv.DictWriter(out, verify.COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
        self.write("table/dts.csv", out.getvalue().encode("utf-8"))
        self.append(**dict(old, entry_id="TEST-WD-01", supersedes_entry_id=old["entry_id"], status="CITED",
                           staged_witness="", staged_sha256="",
                           event_reason=f"Witness withdrawn 2026-12-30: test withdrawal of a stored file. "
                                        f"Replaces {old['entry_id']}; old digest {old['staged_sha256']}."))
        self.assertPasses()

    def test_proper_retraction(self):
        """Retract an old cited result: a new RETRACTED row names it and says why; the table follows."""
        old = next(r for r in self.rows if r["record_state"] == "SUPERSEDED" and r["status"] == "CITED")
        self.append(**dict(old, entry_id="TEST-R-03", record_state="RETRACTED", status="RETRACTED",
                           supersedes_entry_id=old["entry_id"], listed_utc="2026-12-30",
                           event_reason="Retracted 2026-12-30: the cited table misprints this value."))
        first, second = top2.top2(rows_of(self.read(HISTORY)))[old["parameter_key"]]
        table = list(csv.DictReader(io.StringIO(self.read("table/dts.csv").decode("utf-8"), newline="")))
        for t in table:
            if f"DTS({t['num_rulers']}x{t['marks_per_ruler']})" == old["parameter_key"]:
                t.update(zip(verify.COLUMNS[-4:], top2.cells(first, second)))
        out = io.StringIO(newline="")
        writer = csv.DictWriter(out, verify.COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
        self.write("table/dts.csv", out.getvalue().encode("utf-8"))
        self.assertPasses()

    # -- must fail --------------------------------------------------------------------------------

    def test_1_edit_an_old_row(self):
        self.write(HISTORY, self.original.replace(b",ACTIVE,", b",ACTIVE ,", 1))
        self.assertFails("changed")

    def test_1b_edit_a_value_and_its_table_row_the_same_way(self):
        lines = self.original.split(b"\n")
        lines[5] = lines[5].replace(b",ACTIVE,", b",SUPERSEDED,", 1)
        self.write(HISTORY, b"\n".join(lines))
        self.assertFails("base line 6 changed")

    def test_2_delete_a_row_with_its_table_row(self):
        lines = self.original.split(b"\n")
        victim = rows_of(self.original)[-1]
        del lines[-2]  # the last row (the file ends with a newline)
        self.write(HISTORY, b"\n".join(lines))
        table = self.read("table/dts.csv").decode("utf-8").split("\n")
        n, k = victim["parameter_key"][4:-1].split("x")
        self.write("table/dts.csv", "\n".join(t for t in table if not t.startswith(f"{n},{k},")).encode("utf-8"))
        self.assertFails("rows deleted")

    def test_2b_delete_a_middle_row(self):
        lines = self.original.split(b"\n")
        del lines[10]
        self.write(HISTORY, b"\n".join(lines))
        self.assertFails("base line 11 changed")

    def test_3_reorder_rows(self):
        lines = self.original.split(b"\n")
        lines[3], lines[4] = lines[4], lines[3]
        self.write(HISTORY, b"\n".join(lines))
        self.assertFails("base line 4 changed")

    def test_3b_insert_in_the_middle(self):
        lines = self.original.split(b"\n")
        lines.insert(2, lines[1].replace(b"E3-01-01", b"E3-01-99", 1))
        self.write(HISTORY, b"\n".join(lines))
        self.assertFails("base line 3 changed")

    def test_4_withdraw_with_no_reason(self):
        old = self.rows[0]
        for reason in ("Witness withdrawn", "Witness withdrawn 2026-12-30:", "Witness withdrawn: TBD"):
            with self.subTest(reason=reason):
                self.append(**dict(old, entry_id="TEST-WD-02", supersedes_entry_id=old["entry_id"],
                                   status="CITED", staged_witness="", staged_sha256="", event_reason=reason))
                self.assertFails("needs a real reason")

    def test_4b_retract_with_no_reason_or_no_target(self):
        old = self.rows[0]
        self.append(**dict(old, entry_id="TEST-R-01", record_state="RETRACTED", status="RETRACTED",
                           supersedes_entry_id=old["entry_id"], staged_witness="", staged_sha256="",
                           event_reason="n/a"))
        self.assertFails("needs a real reason")
        self.append(**dict(old, entry_id="TEST-R-02", record_state="RETRACTED", status="RETRACTED",
                           staged_witness="", staged_sha256="", event_reason="The rulers repeat a difference."))
        self.assertFails("must name the row")

    def test_superseding_row_must_name_its_row(self):
        old = self.rows[0]
        self.append(**dict(old, entry_id="TEST-S-01", value=str(int(old["value"]) - 1), status="CITED",
                           staged_witness="", staged_sha256=""))
        self.assertFails("must name the row")

    def test_matching_entry_may_stand_alone(self):
        """An equal value from someone else (like E5-05-02) changes no standing, so it need not name a row."""
        old = self.rows[0]
        self.assertEqual(guard.check_history(self.original, self.original + row_bytes(dict(
            old, entry_id="TEST-M-01", status="CITED", staged_witness="", staged_sha256=""))), [])

    def test_worse_value_must_say_why(self):
        old = self.rows[0]
        self.append(**dict(old, entry_id="TEST-S-02", value=str(int(old["value"]) + 5), status="CITED",
                           supersedes_entry_id=old["entry_id"], staged_witness="", staged_sha256="",
                           event_reason="A new reference for this size, 2026"))
        self.assertFails("must say why")

    def test_5_force_push_base_missing(self):
        self.assertFails("not in this clone", base="0123456789abcdef0123456789abcdef01234567")
        self.assertFails("not in this clone", base="0" * 40)
        self.assertFails("not in this clone", base="HEAD~1")  # names are not accepted, only hashes

    def test_6_verifier_and_history_together(self):
        self.write("verifier/history_guard.py", self.read("verifier/history_guard.py") + b"\n# loosened\n")
        old = self.rows[0]
        self.append(**dict(old, entry_id="TEST-S-03", supersedes_entry_id=old["entry_id"], status="CITED",
                           staged_witness="", staged_sha256="", event_reason="A second reference, 2026"))
        self.assertFails("code and data change together")

    def test_6b_workflow_and_table_together(self):
        (self.repo / ".github/workflows").mkdir(parents=True)
        self.write(".github/workflows/verify.yml", b"name: x\n")
        self.write("table/dts.csv", self.read("table/dts.csv") + b"")
        self.write("submissions/README.md", b"x\n")
        self.assertFails("code and data change together")


if __name__ == "__main__":
    unittest.main(verbosity=1)
