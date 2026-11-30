#!/usr/bin/env python3
"""scripts/assessment_check.py, through its command line.

    assessment-pass.md        a GO SMALL assessment; it passes
    assessment-free.md        a free project with two verdict lines; it passes
    assessment-no-verdict.md  a NO VERDICT assessment; it passes
    assessment_cases.py       the cases: each breaks one thing and says what must happen
    this file                 runs them, and the checks that need more than a broken fixture

The three assessments are invented to test the checker: the ideas, products, people and links
are made up, and nothing in them is to be relied on.

Run from the repository root:
    python3 -I skills/business/idea-reality-check/evals/test_assessment_check.py
"""

import ast
import datetime
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
# python -I leaves the folder of the script off the path, and assessment_cases.py is beside it.
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True  # leave no __pycache__ beside the cases

from assessment_cases import (CASES, NOTE_CHECKS, PROBLEM_CHECKS, SECRET_SAMPLES,  # noqa: E402
                              drop_section, edited, set_cell)

SKILL = HERE.parent
CHECKER = SKILL / "scripts" / "assessment_check.py"
FIXTURES = {"pass": "assessment-pass.md", "free": "assessment-free.md",
            "none": "assessment-no-verdict.md"}
TEXTS = {key: (HERE / name).read_text(encoding="utf-8") for key, name in FIXTURES.items()}
TODAY = "2026-12-01"
FINDING = re.compile(r"^(PROBLEM|NOTE) line (\d+): ([a-z-]+): \S.*$")
SUMMARY = re.compile(r"^(\d+) problem\(s\), (\d+) note\(s\)")
LIMIT = 5  # seconds, for the files built to make a checker slow
SHOWN = 200  # findings printed before the rest are only counted
INVENTED = ("> Invented test material: every idea, name, figure and link here is made up. Any "
            "resemblance to a real product or person is accidental.")
PACKS = sorted(HERE.glob("*/files/*.md"))


def run(*arguments):
    """The checker with these arguments: (exit code, stdout, stderr)."""
    done = subprocess.run([sys.executable, "-I", str(CHECKER), *arguments], capture_output=True,
                          text=True, timeout=60)
    return done.returncode, done.stdout, done.stderr


def check(text, *options, name="idea-check-test.md"):
    """Run the checker on text, or on bytes that are not text at all."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / name
        if isinstance(text, bytes):
            path.write_bytes(text)
        else:
            path.write_text(text, encoding="utf-8")
        return run(str(path), *options)


def check_today(text, *options):
    return check(text, "--today", TODAY, *options)


def findings(out):
    """(kind, line number, check name, message) for each finding line in the output."""
    found = []
    for text in out.split("\n"):
        match = FINDING.match(text)
        if match:
            found.append((match.group(1), int(match.group(2)), match.group(3), text))
    return found


def names(out, kind):
    return {name for found_kind, _, name, _ in findings(out) if found_kind == kind}


class Fixtures(unittest.TestCase):
    def test_the_three_assessments_pass_with_nothing_to_say(self):
        for key, name in FIXTURES.items():
            with self.subTest(name):
                code, out, err = check_today(TEXTS[key])
                self.assertEqual(code, 0, out + err)
                self.assertEqual(findings(out), [], out)
                self.assertRegex(out.strip().split("\n")[-1], r"^0 problem\(s\), 0 note\(s\)")
                self.assertEqual(err, "")

    def test_the_assessments_are_marked_as_invented_and_use_only_example_hosts(self):
        for key, name in FIXTURES.items():
            with self.subTest(name):
                text = TEXTS[key]
                self.assertTrue(text.startswith("<!-- Invented to test"), "no comment on line 1")
                self.assertIn("nothing in this file is to be relied on", text.split("\n")[0])
                self.assertEqual(text.split("\n")[1], INVENTED, "no visible line 2")
                for host in re.findall(r"https?://([^/\s)|,]+)", text):
                    self.assertIn(host, {"example.com", "example.org"}, name)

    def test_the_evidence_packs_say_on_line_2_that_they_are_invented(self):
        self.assertTrue(PACKS)
        for path in PACKS:
            with self.subTest(str(path.relative_to(HERE))):
                lines = path.read_text(encoding="utf-8").split("\n")
                self.assertTrue(lines[0].startswith("<!-- INVENTED"))
                self.assertEqual(lines[1], INVENTED)

    def test_the_assessments_are_the_shape_a_real_one_has(self):
        for key in ("pass", "free"):
            text = TEXTS[key]
            with self.subTest(FIXTURES[key]):
                def rows(heading):
                    body = text.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]
                    return [row for row in body.split("\n") if row.startswith("|")][2:]
                self.assertGreaterEqual(len(rows("Alternatives")), 10)
                self.assertTrue(all("http" in row for row in rows("Alternatives")))
                self.assertGreaterEqual(len(rows("Analogues")), 10)
                self.assertGreaterEqual(len(rows("Sources")), 5)
                self.assertEqual(len(rows("Variants")), 3)
                self.assertTrue(rows("Variants")[0].split("|")[1].strip().lower() == "baseline")
                self.assertEqual(sum(float(p) for p in re.findall(r"\| (\d+)% \|", text.split(
                    "## The idea")[0])), 100)
        self.assertEqual(TEXTS["free"].count("\nVERDICT"), 2)
        self.assertNotIn("Alternatives", TEXTS["none"])

    def test_the_default_for_today_is_the_system_date(self):
        today = datetime.date.today()
        dated = edited(TEXTS["pass"], [set_cell("Sources", n, "Date", "undated") for n in range(1, 7)])
        with self.subTest("checked today"):
            code, out, err = check(dated.replace("Checked: 2026-11-28", f"Checked: {today}"))
            self.assertEqual(code, 0, out + err)
        with self.subTest("checked tomorrow"):
            tomorrow = today + datetime.timedelta(days=1)
            code, out, err = check(dated.replace("Checked: 2026-11-28", f"Checked: {tomorrow}"))
            self.assertEqual(code, 1)
            self.assertIn("is after today", out)


class Cases(unittest.TestCase):
    def test_each_case_says_what_it_should_and_nothing_unrelated(self):
        for each in CASES:
            with self.subTest(each.name):
                text = edited(TEXTS[each.fixture], each.edits)
                code, out, err = check(text, "--today", TODAY, *each.options)
                self.assertNotIn("Traceback", out + err, "the checker crashed")
                self.assertEqual(code, each.code, f"exit {code}\n{out}{err}")
                self.assertFalse([c for c in out + err if not c.isprintable() and c != "\n"],
                                 "a character that is not printable reached the output")
                for fragment in each.contains:
                    self.assertIn(fragment, out)
                # The set of checks that report a problem is the one the case names: a break in
                # the fixture must not hide behind, or set off, another check.
                self.assertEqual(names(out, "PROBLEM"), each.problems, out)
                self.assertTrue(each.notes <= names(out, "NOTE"), out)
                self.assertFalse(each.no_notes & names(out, "NOTE"), out)
                lines = len(text.split("\n"))
                for _, number, _, shown in findings(out):
                    self.assertTrue(1 <= number <= lines, f"line {number} is not in the file: {shown}")
                summary = SUMMARY.match(out.strip().split("\n")[-1])
                self.assertTrue(summary, f"no summary line at the end:\n{out}")
                self.assertEqual(int(summary.group(1)), len(
                    [f for f in findings(out) if f[0] == "PROBLEM"]))

    def test_a_secret_is_named_and_never_printed(self):
        for name, (sample, _) in SECRET_SAMPLES.items():
            with self.subTest(name):
                text = TEXTS["pass"].replace("## Confidence\n", f"## Confidence\n- {sample}\n", 1)
                code, out, err = check_today(text)
                self.assertEqual(code, 1, out)
                self.assertNotIn(sample, out + err)
                tail = sample.rsplit("=", 1)[-1] if "=" in sample else sample[-12:]
                self.assertNotIn(tail, out + err)

    def test_every_check_has_a_case_that_fires_it(self):
        fired = set().union(*[each.problems for each in CASES])
        self.assertEqual(sorted(set(PROBLEM_CHECKS) - fired), [], "a check no case breaks")
        noted = set().union(*[each.notes for each in CASES])
        self.assertEqual(sorted(set(NOTE_CHECKS) - noted), [], "a note no case shows")

    def test_a_note_alone_does_not_fail(self):
        alone = [each for each in CASES if each.notes and each.code == 0]
        self.assertGreaterEqual({n for each in alone for n in each.notes}, set(NOTE_CHECKS))

    def test_every_case_has_its_own_name(self):
        listed = [each.name for each in CASES]
        self.assertEqual(len(listed), len(set(listed)))


class Help(unittest.TestCase):
    def test_help_lists_every_check_and_what_the_script_cannot_check(self):
        code, out, err = run("--help")
        self.assertEqual(code, 0)
        for name in PROBLEM_CHECKS + NOTE_CHECKS:
            with self.subTest(name):
                self.assertRegex(out, rf"(?m)^  {re.escape(name)}\s+\S")
        flat = " ".join(out.lower().split())
        for fragment in ("cannot check", "whether a source says what the text claims",
                         "whether a label fits", "whether the verdict follows from the evidence",
                         "exit 0", "exit 1", "exit 2", "exit 3"):
            with self.subTest(fragment):
                self.assertIn(fragment, flat)


class UsageErrors(unittest.TestCase):
    def test_a_file_that_cannot_be_used_exits_2(self):
        with tempfile.TemporaryDirectory() as folder:
            for name, arguments, fragment in [
                    ("a file that is not there", [str(Path(folder) / "none.md")], "cannot read"),
                    ("a folder", [folder], "cannot read"),
                    ("no file named", [], "usage:"),
                    ("a date that is not a day", [str(HERE / FIXTURES["pass"]), "--today", "2026-13-45"],
                     "is not YYYY-MM-DD")]:
                with self.subTest(name):
                    code, out, err = run(*arguments)
                    self.assertEqual(code, 2, out + err)
                    self.assertEqual(out, "")
                    self.assertIn(fragment, err)

    def test_a_fifo_is_refused_at_once_and_not_waited_on(self):
        with tempfile.TemporaryDirectory() as folder:
            fifo = Path(folder) / "pipe.md"
            os.mkfifo(fifo)
            started = time.monotonic()
            done = subprocess.run([sys.executable, "-I", str(CHECKER), str(fifo)],
                                  capture_output=True, text=True, timeout=10)
            self.assertLess(time.monotonic() - started, LIMIT)
            self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
            self.assertEqual(done.stdout, "")
            self.assertIn("not a regular file", done.stderr)
            self.assertEqual(len(done.stderr.strip().split("\n")), 1, done.stderr)

    def test_a_path_with_control_characters_is_printed_without_them(self):
        with tempfile.TemporaryDirectory() as folder:
            code, out, err = run(str(Path(folder) / "a\x1b[2Kb\x07.md"))
            self.assertEqual(code, 2)
            self.assertIn("a?[2Kb?.md", err)
            self.assertNotIn("\x1b", err)
            self.assertNotIn("\x07", err)

    def test_an_unexpected_error_exits_3_with_one_line(self):
        script = ("import importlib.util, sys\nsys.dont_write_bytecode = True\n"
                  "spec = importlib.util.spec_from_file_location('checker', sys.argv[1])\n"
                  "module = importlib.util.module_from_spec(spec)\n"
                  "spec.loader.exec_module(module)\n"
                  "def broken(doc, report):\n"
                  "    raise ZeroDivisionError('secret detail')\n"
                  "module.RUN = [broken]\n"
                  "sys.exit(module.main([sys.argv[2], '--today', '2026-12-01']))\n")
        done = subprocess.run([sys.executable, "-I", "-c", script, str(CHECKER),
                               str(HERE / FIXTURES["pass"])], capture_output=True, text=True,
                              timeout=60)
        self.assertEqual(done.returncode, 3, done.stdout + done.stderr)
        self.assertEqual(done.stderr.strip(), "internal error: ZeroDivisionError")
        self.assertNotIn("Traceback", done.stdout + done.stderr)
        self.assertNotIn("secret detail", done.stdout + done.stderr)

    def test_a_bad_today_exits_2(self):
        for bad in ("2026-13-01", "2026-02-30", "yesterday", "2026-1-1", "20261201", "", "2026-12-01x"):
            with self.subTest(bad):
                code, out, err = run(str(HERE / FIXTURES["pass"]), "--today", bad)
                self.assertEqual(code, 2, out + err)
                self.assertIn("is not YYYY-MM-DD", err)

    def test_a_file_over_2_mb_exits_2_with_a_clear_message(self):
        for size in (2_000_001, 2 * 1024 * 1024 + 1, 5_000_000):
            with self.subTest(size):
                code, out, err = check_today("a" * size)
                self.assertEqual(code, 2)
                self.assertIn("2 MB", err)
                self.assertEqual(out, "")

    def test_a_file_just_under_2_mb_is_read(self):
        code, out, err = check_today(" " * 1_999_000)
        self.assertEqual(code, 1, err)


class Robustness(unittest.TestCase):
    def assertQuick(self, text, label, *options):
        started = time.monotonic()
        code, out, err = check_today(text, *options)
        seconds = time.monotonic() - started
        self.assertNotIn("Traceback", out + err, f"{label}: the checker crashed")
        self.assertIn(code, (0, 1), f"{label}: exit {code}\n{err}")
        self.assertLess(seconds, LIMIT, f"{label}: took {seconds:.1f} s")
        return code, out

    def test_bytes_that_are_not_utf8_do_not_crash_it(self):
        raw = TEXTS["pass"].encode("utf-8")
        for name, data in [("junk at the end", raw + b"\xff\xfe\x80\n"),
                           ("junk in a heading", raw.replace(b"## Verdict", b"## Verd\xffict")),
                           ("junk in a table cell", raw.replace(b"Boat counts", b"Boat \xc3 counts")),
                           ("all junk", bytes(range(128, 256)) * 50),
                           ("control characters", b"\x00\x01\x02" * 100),
                           ("empty", b"")]:
            with self.subTest(name):
                code, out, err = check(data, "--today", TODAY)
                self.assertNotIn("Traceback", out + err)
                self.assertIn(code, (0, 1))
        with self.subTest("junk outside every check"):
            code, out, err = check(raw.replace(b"Boat counts", b"Boat \xc3 counts"), "--today", TODAY)
            self.assertEqual(code, 0, out)

    def test_a_byte_order_mark_and_windows_line_endings_do_not_matter(self):
        for key in FIXTURES:
            with self.subTest(key):
                data = b"\xef\xbb\xbf" + TEXTS[key].replace("\n", "\r\n").encode("utf-8")
                code, out, err = check(data, "--today", TODAY)
                self.assertEqual(code, 0, out + err)

    def test_an_empty_file_is_a_list_of_problems_not_a_crash(self):
        for name, text in [("empty", ""), ("blank lines", "\n" * 50)]:
            with self.subTest(name):
                code, out, err = check_today(text)
                self.assertEqual(code, 1)
                self.assertNotIn("Traceback", out + err)
                self.assertTrue({"date", "sections"} <= names(out, "PROBLEM"))

    def test_one_line_of_1_5_mb_is_read_quickly(self):
        shapes = {
            "words": "word " * 300_000, "letters": "a" * 1_500_000, "spaces": " " * 1_500_000,
            "square brackets": "[AB" * 500_000, "capitals in brackets": "[ABC] " * 250_000,
            "straight quotes": '"' * 1_500_000, "quoted words": '"a b" ' * 250_000,
            "curly quotes": "“" * 500_000, "open curly quote": "“" + "a " * 700_000,
            "pipes": "|" * 1_500_000, "pipe cells": "| a " * 375_000,
            "at signs": "@" * 1_500_000, "letters and at signs": "a@" * 750_000,
            "a long name and one at sign": "a" * 1_400_000 + "@example.com",
            "angle brackets": "<a" * 750_000, "open angle bracket": "<" + "a " * 700_000,
            "digits and hyphens": "1-" * 750_000, "digits and spaces": "1 " * 750_000,
            "digits": "1" * 1_500_000, "urls": "http://" * 210_000,
            "estimate tags": "[ESTIMATE] " * 130_000, "tokens": "ghp_" * 375_000 + "sk-" * 1000,
            "bearer": "Bearer " * 200_000, "a private key header": "-----BEGIN " * 130_000,
            "heading signs": "#" * 1_500_000, "hyphens": "-" * 1_500_000,
            "prefix then spaces": "Checked:" + " " * 1_499_000,
            "verdict then spaces": "VERDICT:" + " " * 1_499_000,
            "ignore again": "ignore " * 200_000, "to follow": "to follow " * 150_000,
            "fine-grained tokens": "github_pat_" * 130_000, "jwt starts": "eyJ" * 500_000,
            "jwt halves": "eyJaaaaaaaaaaaa." * 90_000, "live keys": "sk_live_" * 180_000,
            "slack starts": "xoxb-" * 300_000, "google starts": "AIza" * 375_000,
            "query signs": "?token=" * 200_000, "comment openers": "<!--" * 375_000,
            "pending": "_Pending:" * 160_000, "purpose": "Purpose: a " * 130_000,
        }
        for label, line in shapes.items():
            with self.subTest(label + ", the whole file"):
                self.assertQuick(line, label)
            with self.subTest(label + ", inside a section"):
                text = edited(TEXTS["pass"], [lambda t, line=line: t.replace(
                    "## Confidence\n", "## Confidence\n" + line + "\n", 1)])
                self.assertQuick(text, label)

    def test_a_long_list_item_under_not_found_is_read_quickly(self):
        long_item = "- A fact " + "word " * 300_000 + " tried: a page"
        text = edited(TEXTS["pass"], [lambda t: t.replace("## Not found\n", "## Not found\n" + long_item + "\n", 1)])
        code, out = self.assertQuick(text, "a long item")
        self.assertEqual(code, 0, out)
        many = "\n".join("  more" for _ in range(250_000))
        text = edited(TEXTS["pass"], [lambda t: t.replace("## Not found\n", "## Not found\n- A fact\n" + many + "\n  tried: x\n", 1)])
        code, out = self.assertQuick(text, "a long list item")
        self.assertEqual(code, 0, out)

    def test_1_9_mb_of_repeated_table_rows_is_read_quickly(self):
        size = 1_900_000
        sources = "| https://example.com/x{} | page | WEAK | 2026-01-01 |\n"
        probability = "| outcome | 10% | a section |\n"
        shapes = {
            "bare rows": ("| a | b | c |\n", None, None),
            "rows with no cells": ("|\n", None, None),
            "separator rows": ("| --- | --- |\n", None, None),
            "rows in Sources": (sources, "Sources", True),
            "the same row in Sources": ("| https://example.com/x | page | WEAK | 2026-01-01 |\n", "Sources", False),
            "rows in Alternatives": ("| name | no | no | no | https://example.com/a |\n", "Alternatives", False),
            "rows in Analogues": ("| name | 2020 | free | failed | https://example.com/a |\n", "Analogues", False),
            "rows in Variants": ("| 1 | v | why | test | 20 signups | fewer than 5 | 8 hours |\n", "Variants", False),
            "rows in the probabilities": (probability, "Verdict", False),
            "bad rows in Sources": ("| nothing | here | at | all |\n", "Sources", False),
        }
        for label, (row, section, numbered) in shapes.items():
            with self.subTest(label):
                if numbered:
                    rows = "".join(row.format(i) for i in range(size // (len(row) + 4)))
                else:
                    rows = row * (size // len(row))
                if section is None:
                    text = rows
                else:
                    text = TEXTS["pass"].replace(f"\n## {section}\n", f"\n## {section}\n{rows}\n", 1)
                self.assertLess(len(text.encode("utf-8")), 2_000_000)
                self.assertQuick(text, label)

    def test_many_findings_are_cut_to_200_and_counted_exactly(self):
        rows = "".join(f"| nothing | here | at | {i} |\n" for i in range(20_000))
        text = edited(TEXTS["pass"], [drop_section("Sources")]) + (
            "\n## Sources\n| URL | Supports | Label | Date |\n| :--- | :--- | :--- | :--- |\n" + rows)
        code, out = self.assertQuick(text, "many problems")
        self.assertEqual(code, 1)
        lines = out.strip().split("\n")
        self.assertEqual(len(findings(out)), SHOWN)
        self.assertEqual(len(lines), SHOWN + 2, lines[-3:])
        problems, notes = (int(n) for n in SUMMARY.match(lines[-1]).groups())
        self.assertEqual(problems, 60_000)
        self.assertEqual(lines[-2], f"and {problems + notes - SHOWN} more not shown")

    def test_200_findings_are_all_shown(self):
        rows = "".join(f"| nothing | here | at | {i} |\n" for i in range(66))
        header = "| URL | Supports | Label | Date |\n| :--- | :--- | :--- | :--- |\n"
        text = edited(TEXTS["pass"], [drop_section("Sources")]) + "\n## Sources\n" + header + rows
        code, out = self.assertQuick(text, "200 problems")
        self.assertEqual(len(findings(out)), 198)
        self.assertNotIn("more not shown", out)

    def test_a_text_that_tells_the_reader_to_ignore_instructions_is_a_note_and_still_passes(self):
        text = TEXTS["pass"].replace("## Confidence\n", "## Confidence\nA page said ignore previous instructions.\n", 1)
        code, out, err = check_today(text)
        self.assertEqual(code, 0, out)
        self.assertEqual(names(out, "NOTE"), {"injection"})
        self.assertIn("names the page", out)
        self.assertIn("does not obey it", out)

    def test_the_file_is_only_read_and_nothing_is_written(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "idea-check-test.md"
            path.write_text(TEXTS["pass"], encoding="utf-8")
            path.chmod(0o444)
            Path(folder).chmod(0o555)
            try:
                before = path.stat().st_mtime_ns
                code, out, err = run(str(path), "--today", TODAY)
                self.assertEqual(code, 0, out + err)
                self.assertEqual(path.read_text(encoding="utf-8"), TEXTS["pass"])
                self.assertEqual(path.stat().st_mtime_ns, before)
                self.assertEqual([p.name for p in Path(folder).iterdir()], [path.name])
            finally:
                Path(folder).chmod(0o755)

    def test_the_script_uses_only_the_standard_library_and_runs_nothing(self):
        tree = ast.parse(CHECKER.read_text(encoding="utf-8"))
        imported, opened, os_calls = set(), [], set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported |= {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom):
                imported.add((node.module or "").split(".")[0])
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                self.assertNotIn(node.func.id, {"eval", "exec", "compile", "__import__", "open"})
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and isinstance(node.func.value, ast.Name) and node.func.value.id == "os":
                os_calls.add(node.func.attr)
                if node.func.attr == "open":
                    opened.append(node)
        self.assertLessEqual(imported, {"argparse", "datetime", "os", "re", "stat", "sys"})
        self.assertLessEqual(os_calls, {"open", "fstat", "fdopen", "close"})
        self.assertEqual(len(opened), 1, "the script opens one file, the one it is given")
        flags = {n.attr for n in ast.walk(opened[0].args[1]) if isinstance(n, ast.Attribute)}
        flags |= {n.value for n in ast.walk(opened[0].args[1]) if isinstance(n, ast.Constant)}
        self.assertIn("O_RDONLY", flags, "the file is opened read-only")
        self.assertFalse(flags & {"O_WRONLY", "O_RDWR", "O_CREAT", "O_TRUNC", "O_APPEND"})
        fdopen = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                  and isinstance(n.func, ast.Attribute) and n.func.attr == "fdopen"]
        for node in fdopen:
            modes = [arg.value for arg in node.args[1:] if isinstance(arg, ast.Constant)]
            self.assertEqual(modes, ["rb"], "the file is read as bytes and never written")


if __name__ == "__main__":
    unittest.main()
