"""S5-T6: the CI checks' own logic, on synthetic input: workflow annotations
(scripts/ci_annotations.py) and the Unicode 13 golden job's judgement
(scripts/ci_unicode_goldens.py). The checks themselves run in CI.
S6-T30: the suite steps' annotations (scripts/ci_unittest.py), on planted suites."""

from __future__ import annotations

import io
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import ci_annotations  # noqa: E402
import ci_unicode_goldens  # noqa: E402
import ci_unittest  # noqa: E402

sys.path.insert(0, str(REPO / "tests"))
import unicode_tables_header  # noqa: E402


class AnnotationTests(unittest.TestCase):
    def test_escaping(self):
        line = ci_annotations.line("error", "stale: a,b:c", "50% done\nnext line\r")
        self.assertEqual(line, "::error title=stale%3A a%2Cb%3Ac::50%25 done%0Anext line%0D")

    def test_unknown_level_is_refused(self):
        with self.assertRaises(ValueError):
            ci_annotations.line("debug", "t", "m")

    def test_the_tenth_of_a_level_names_the_rest(self):
        """GitHub keeps 10 of each level a step (observed in S5-T6's plant run)."""
        notes = ci_annotations.Annotations()
        for i in range(355):
            notes.add("error", f"row {i}", "m")
        for i in range(3):
            notes.add("notice", f"note {i}", "m")
        lines = notes.lines()
        self.assertEqual(len(lines), 13)
        self.assertTrue(lines[8].startswith("::error title=row 8::"))
        self.assertTrue(lines[9].startswith("::error title=346 more not annotated::346 more error rows"), lines[9])
        self.assertIn("the job log lists all 355", lines[9])
        self.assertEqual(sum(1 for line in lines if line.startswith("::notice")), 3)
        out = io.StringIO()
        notes.flush(out)
        self.assertEqual(out.getvalue().count("\n"), 13)
        self.assertEqual(notes.items, [])

    def test_the_overall_bound_of_30(self):
        notes = ci_annotations.Annotations(limit=30, per_level=20)
        for i in range(45):
            notes.add("warning" if i < 25 else "error", f"row {i}", "m")
        lines = notes.lines()
        self.assertEqual(len(lines), 30)
        self.assertTrue(lines[19].startswith("::warning title=6 more not annotated::"), lines[19])
        self.assertTrue(lines[29].startswith("::error title=11 more not annotated::"), lines[29])

    def test_under_the_bound_everything_is_kept(self):
        notes = ci_annotations.Annotations(limit=3)
        for i in range(3):
            notes.add("notice", f"row {i}", "m")
        self.assertEqual(len(notes.lines()), 3)
        self.assertNotIn("more not annotated", "".join(notes.lines()))


class UnicodeGoldenJudgementTests(unittest.TestCase):
    EXPECTED = {
        "tests.m.A.test_one": ("fixtures/one.json", ["scripts/gen_one.py"]),
        "tests.m.A.test_guard": ("src/table.py", None),
    }

    def judge(self, ran, skipped=None, failed=None):
        notes = ci_annotations.Annotations()
        problems = ci_unicode_goldens.judge(ran, skipped or {}, failed or {}, self.EXPECTED, notes,
                                            describe=lambda path, gen: f"{path} differs (fake)")
        return problems, notes.lines()

    def test_all_ran_and_passed(self):
        self.assertEqual(self.judge(["tests.m.A.test_one", "tests.m.A.test_guard", "tests.m.B.other"]), (0, []))

    def test_a_missing_check_fails(self):
        problems, lines = self.judge(["tests.m.A.test_one"])
        self.assertEqual(problems, 1)
        self.assertIn("golden check missing%3A src/table.py", lines[0])

    def test_any_skip_fails_expected_or_not(self):
        ran = ["tests.m.A.test_one", "tests.m.A.test_guard", "tests.m.B.other"]
        problems, lines = self.judge(ran, skipped={"tests.m.A.test_one": "Unicode 14.0.0",
                                                   "tests.m.B.other": "no reason"})
        self.assertEqual(problems, 2)
        self.assertIn("golden check skipped%3A fixtures/one.json", lines[0])
        self.assertIn("golden check skipped%3A other", lines[1])

    def test_a_stale_file_is_named_with_its_difference(self):
        ran = ["tests.m.A.test_one", "tests.m.A.test_guard"]
        problems, lines = self.judge(ran, failed={"tests.m.A.test_one": "Traceback\nAssertionError: x"})
        self.assertEqual(problems, 1)
        self.assertTrue(lines[0].startswith("::error title=stale%3A fixtures/one.json::"), lines[0])
        self.assertIn("fixtures/one.json differs (fake)", lines[0])
        problems, lines = self.judge(ran, failed={"tests.m.A.test_guard": "Traceback\nAssertionError: sets differ\nItems: 879\nmore\n879"})
        self.assertTrue(lines[0].startswith("::error title=guard failed%3A src/table.py::"), lines[0])
        self.assertIn("failed: AssertionError: sets differ Items: 879 more", lines[0])

    def test_first_differences(self):
        rows = ci_unicode_goldens.first_differences("a\nb\nc\n", "a\nB\nc\nd\n")
        self.assertEqual(rows, ["line 2: committed b | fresh B", "after line 3: committed (none) | fresh d"])
        self.assertEqual(ci_unicode_goldens.first_differences("a\n", "a"),
                         ["the texts differ only in line endings or the final newline"])

    def test_every_expected_check_exists(self):
        """A renamed test would make the job fail; this keeps the list honest locally too."""
        import unittest as ut
        loaded = set()

        def walk(suite):
            for item in suite:
                if isinstance(item, ut.TestSuite):
                    walk(item)
                else:
                    loaded.add(item.id())
        walk(ut.defaultTestLoader.loadTestsFromNames(ci_unicode_goldens.MODULES))
        self.assertEqual(set(ci_unicode_goldens.EXPECTED) - loaded, set())
        for path, generator in ci_unicode_goldens.EXPECTED.values():
            self.assertTrue((REPO / path).is_file(), path)
            if generator:
                self.assertTrue((REPO / generator[0]).is_file(), generator[0])


class TableHeaderNormalisationTests(unittest.TestCase):
    """Orchestrator ruling 1 on the interim Report: the three table checks ignore the
    generating Python's patch version and nothing else."""

    def test_only_the_patch_version_is_ignored(self):
        for path in ci_unicode_goldens.TABLES:
            committed = (REPO / path).read_text(encoding="utf-8")
            found = list(unicode_tables_header.HEADER_VERSION.finditer(committed))
            self.assertEqual(len(found), 1, path)
            start, end = found[0].end("lead"), found[0].end()
            self.assertEqual(committed[start:end], "3.9.6", path)
            later = committed[:start] + "3.9.25" + committed[end:]
            self.assertTrue(unicode_tables_header.same_table(later, committed), path)
            want = unicode_tables_header.normalise(committed)
            # Every position of the header (the version digits included) and one in
            # 499 of the rest, and the last: a one-character change must be seen.
            positions = sorted(set(range(min(800, len(committed)))) | set(range(800, len(committed), 499))
                               | {len(committed) - 1})
            for p in positions:
                other = "a" if committed[p] != "a" else "b"
                changed = committed[:p] + other + committed[p + 1:]
                self.assertNotEqual(unicode_tables_header.normalise(changed), want, (path, p))

    def test_at_most_one_occurrence_is_normalised(self):
        line = "Produced by scripts/gen_unicode_tables.py --python-fold using Python 3.9.6's\n"
        text = line + line
        self.assertEqual(unicode_tables_header.normalise(text).count("X.Y.Z"), 1)
        self.assertFalse(unicode_tables_header.same_table(line + line.replace("3.9.6", "3.9.7"), text))
        self.assertFalse(unicode_tables_header.same_table(" " + line, line))


def unescape(text):
    return text.replace("%0A", "\n").replace("%0D", "\r").replace("%3A", ":").replace("%2C", ",").replace("%25", "%")


PLANT = '''import unittest


def lookup():
    return {}["missing key"]


class PlantTests(unittest.TestCase):
    def test_fails(self):
        """A planted failure, with a docstring and 50% in its message."""
        self.assertEqual(1, 2, "50% of\\nthe plant")

    def test_errors(self):
        lookup()

    def test_sub(self):
        for i in range(3):
            with self.subTest(i=i):
                self.assertNotEqual(i, 1)

    def test_passes(self):
        pass
'''


class SuiteAnnotationTests(unittest.TestCase):
    """S6-T30 ruling 1: scripts/ci_unittest.py runs a suite as a workflow step does,
    passes its output through, annotates its failing tests and keeps its exit status."""

    SCRIPT = REPO / "scripts" / "ci_unittest.py"

    def through_script(self, command, cwd, *options):
        done = subprocess.run([sys.executable, str(self.SCRIPT), *options, "--", *command], cwd=cwd,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
        out = done.stdout.decode("utf-8")
        return done.returncode, out, [line for line in out.splitlines() if line.startswith("::")]

    def suite(self, source):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        Path(folder.name, "test_plant.py").write_text(source, encoding="utf-8")
        return [sys.executable, "-m", "unittest", "discover", "-s", ".", "-v"], folder.name

    def test_a_failing_and_an_erroring_test_are_annotated(self):
        command, cwd = self.suite(PLANT)
        status, out, notes = self.through_script(command, cwd)
        self.assertEqual(status, 1)
        self.assertIn("FAILED (failures=2, errors=1)", out)  # the suite's own output, passed through
        self.assertTrue(out.index("FAILED (failures=2, errors=1)") < out.index(notes[0]))
        self.assertEqual([unescape(line.split("::")[1]) for line in notes], [
            "error title=ERROR: test_plant.PlantTests.test_errors",
            "error title=FAIL: test_plant.PlantTests.test_fails",
            "error title=FAIL: test_plant.PlantTests.test_sub (i=1)",
        ])
        errors, fails, sub = (unescape(line.split("::", 2)[2]) for line in notes)
        self.assertTrue(errors.startswith(" ".join(command) + " exited 1: Ran 4 tests in "), errors)
        self.assertIn("; FAILED (failures=2, errors=1)\nKeyError: 'missing key'\nat File \"", errors)
        self.assertIn("in lookup", errors)
        self.assertIn("AssertionError: 1 != 2 : 50% of\nthe plant\nat File \"", fails)
        self.assertNotIn(cwd, fails)  # the working directory is cut from the paths
        self.assertIn("in test_fails", fails)
        self.assertIn("AssertionError: 1 == 1", sub)
        self.assertNotIn("\n", "".join(notes))

    def test_a_passing_suite_prints_no_annotation(self):
        command, cwd = self.suite(PLANT.split("class PlantTests")[0]
                                  + "class PlantTests(unittest.TestCase):\n    def test_passes(self):\n        pass\n")
        status, out, notes = self.through_script(command, cwd, "--no-skips")
        self.assertEqual((status, notes), (0, []))
        self.assertIn("Ran 1 test in", out)

    def test_a_crash_is_annotated_with_the_last_lines(self):
        lines = "; ".join(f"print('line {i}')" for i in range(30))
        status, out, notes = self.through_script(
            [sys.executable, "-c", f"import sys; {lines}; sys.stdout.write('no newline'); sys.exit(3)"], ".")
        self.assertEqual(status, 3)
        self.assertEqual(len(notes), 1, out)
        self.assertIn("exited 3; no failing test parsed::last lines of the output:", unescape(notes[0]))
        message = unescape(notes[0]).split("::", 2)[2].split("\n")
        self.assertEqual(message[1:], [f"line {i}" for i in range(11, 30)] + ["no newline"])

    def test_a_signal_is_128_plus_its_number(self):
        status, _, notes = self.through_script([sys.executable, "-c", "import os; os.kill(os.getpid(), 9)"], ".")
        self.assertEqual(status, 137)
        self.assertEqual(len(notes), 1)

    def test_a_command_that_does_not_start(self):
        status, _, notes = self.through_script(["no-such-command-s6t30"], ".")
        self.assertEqual(status, 127)
        self.assertIn("could not start the command", unescape(notes[0]))

    def test_the_bound_of_a_step_and_the_length_of_a_message(self):
        block = ["=" * 70, "FAIL: test_{i} (tests.m.C.test_{i})", "-" * 70, "Traceback (most recent call last):",
                 '  File "tests/m.py", line 3, in test_{i}', "    self.fail()", "AssertionError: " + "x" * 5000, ""]
        output = "\n".join(line.format(i=i) for i in range(25) for line in block)
        output += "\n" + "-" * 70 + "\nRan 25 tests in 0.1s\n\nFAILED (failures=25)\n"
        notes = ci_unittest.annotate(["cmd"], output, 1, cwd="/nowhere")
        self.assertEqual(len(notes), ci_unittest.PER_LEVEL)
        self.assertTrue(notes[8].startswith("::error title=FAIL%3A tests.m.C.test_8::cmd exited 1: Ran 25 tests"), notes[8])
        self.assertTrue(notes[9].startswith("::error title=16 more not annotated::"), notes[9])
        for line in notes[:9]:
            title, message = unescape(line).split("::")[1:3]
            self.assertLessEqual(len(message), ci_unittest.MESSAGE_MAX)
            self.assertTrue(message.endswith("..."))

    def test_a_process_left_holding_the_output_does_not_hold_the_step(self):
        """S6-T30 Verdict, V1: the command exits and leaves a child that sleeps holding its output. The wrapper
        ends GRACE after the last byte arrived: at the command's exit, or at the child's one late line."""
        grace = 0.5
        for status, late in ((3, True), (0, False)):
            with self.subTest(status=status, late=late):
                child_code = ("import sys, time; time.sleep(0.4); print('late line', flush=True); time.sleep(60)"
                              if late else "import time; time.sleep(60)")
                code = ("import subprocess, sys; print('line one', flush=True); "
                        f"child = subprocess.Popen([sys.executable, '-c', {child_code!r}]); "
                        f"print('child', child.pid, flush=True); print('line two', flush=True); sys.exit({status})")
                start = time.monotonic()
                got, out, notes = self.through_script([sys.executable, "-c", code], ".", "--grace", str(grace))
                took = time.monotonic() - start
                child = int(next(line for line in out.splitlines() if line.startswith("child ")).split()[1])
                self.addCleanup(self.end, child)
                self.assertEqual(got, status)
                self.assertGreaterEqual(took, grace + (0.4 if late else 0))
                self.assertLess(took, grace + (0.4 if late else 0) + 2.5, out)
                self.assertIn("line one\nchild ", out)
                self.assertIn("\nline two\n" + ("late line\n" if late else ""), out)
                self.assertEqual(len(notes), 2 if status else 1)
                warning = unescape(notes[-1])
                self.assertTrue(warning.startswith("::warning title=output still open after the command ended::"), notes)
                self.assertIn(f"exited {status}; its output stayed open for more than 0.5 s after that with nothing "
                              "arriving, so ci_unittest.py stopped waiting for it. A process the command left running "
                              "may hold it.", warning)
                if status:
                    self.assertIn("exited 3; no failing test parsed", unescape(notes[0]))
                    self.assertIn("late line", unescape(notes[0]))

    def test_a_stalled_reader_of_the_wrapper_loses_nothing(self):
        """S6-T30 second pass, Y1: the command writes 180 KiB ending in a failure report and exits 1 while
        whoever reads the wrapper's output reads nothing for three times the grace. Time blocked writing is
        not time without input: every byte passes through, the failing test is annotated, no warning."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        exited = Path(folder.name, "exited")
        code = "\n".join([
            "import sys",
            "fill = ('x' * 99 + '\\n') * (180 * 1024 // 100)",
            "report = '\\n'.join(['test_a (tests.m.C) ... FAIL', '', '=' * 70, 'FAIL: test_a (tests.m.C)', '-' * 70,",
            "    'Traceback (most recent call last):', '  File \"tests/m.py\", line 3, in test_a', '    self.fail()',",
            "    'AssertionError: planted', '', '-' * 70, 'Ran 1 test in 0.001s', '', 'FAILED (failures=1)', ''])",
            "sys.stdout.write(fill + report)",
            "sys.stdout.flush()",
            f"open({str(exited)!r}, 'w').close()",
            "sys.exit(1)",
        ])
        expected = subprocess.run([sys.executable, "-c", code], stdout=subprocess.PIPE, timeout=60).stdout
        exited.unlink()
        grace = 0.5
        wrapper = subprocess.Popen([sys.executable, str(self.SCRIPT), "--grace", str(grace), "--", sys.executable, "-c", code],
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        time.sleep(3 * grace)  # the stalled reader
        self.assertTrue(exited.exists(), "the command must have exited while its output was still being passed on")
        out, err = wrapper.communicate(timeout=60)
        self.assertEqual(wrapper.returncode, 1)
        self.assertEqual(err, b"")
        self.assertEqual(out[:len(expected)], expected)  # every byte, in order
        notes = out[len(expected):].decode("utf-8").splitlines()
        self.assertEqual(len(notes), 1, notes)
        self.assertTrue(unescape(notes[0]).startswith("::error title=FAIL: tests.m.C.test_a::"), notes[0])
        self.assertIn("FAILED (failures=1)", unescape(notes[0]))

    @staticmethod
    def end(pid):
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass

    def test_a_command_whose_output_closes_with_it_gets_no_warning(self):
        start = time.monotonic()
        status, out, notes = self.through_script([sys.executable, "-c", "print('done')"], ".")
        self.assertEqual((status, notes), (0, []))
        self.assertEqual(out, "done\n")
        self.assertLess(time.monotonic() - start, ci_unittest.GRACE_S)

    def test_python_3_11_unexpected_successes_with_a_docstring(self):
        output = "\n".join(["=" * 70, "UNEXPECTED SUCCESS: test_a (tests.m.C.test_a)", "The first's docstring.",
                            "UNEXPECTED SUCCESS: test_b (tests.m.C.test_b)", "-" * 70, "Ran 2 tests in 0.0s", "",
                            "FAILED (unexpected successes=2)", ""])
        notes = [unescape(line) for line in ci_unittest.annotate(["cmd"], output, 1, cwd="/nowhere")]
        self.assertEqual([line.split("::")[1] for line in notes],
                         ["error title=UNEXPECTED SUCCESS: tests.m.C.test_a", "error title=UNEXPECTED SUCCESS: tests.m.C.test_b"])

    def test_descriptions_of_python_3_9_and_3_11(self):
        for description, ident in [
            ("test_x (tests.m.C)", "tests.m.C.test_x"),
            ("test_x (tests.m.C.test_x)", "tests.m.C.test_x"),
            ("test_x (tests.m.C.test_x) [a label] (i=1)", "tests.m.C.test_x [a label] (i=1)"),
            ("setUpClass (tests.m.C)", "tests.m.C.setUpClass"),
            ("test_m (unittest.loader._FailedTest.test_m)", "unittest.loader._FailedTest.test_m"),
            ("something else", "something else"),
        ]:
            self.assertEqual(ci_unittest.test_id(description), ident)

    def test_a_skip_is_annotated_only_with_no_skips(self):
        output = "test_a (tests.m.C) ... ok\ntest_b (tests.m.C.test_b) ... skipped 'no zig'\n\nOK (skipped=1)\n"
        self.assertEqual(ci_unittest.annotate(["cmd"], output, 0, cwd="/nowhere"), [])
        notes = [unescape(line) for line in ci_unittest.annotate(["cmd"], output, 0, no_skips=True, cwd="/nowhere")]
        self.assertEqual(notes, [
            "::error title=skipped in a no-skips step: tests.m.C.test_b::cmd\ntest_b (tests.m.C.test_b) ... skipped 'no zig'",
            "::error title=skipped in a no-skips step: output line 4::cmd\nOK (skipped=1)",
        ])


if __name__ == "__main__":
    unittest.main()
