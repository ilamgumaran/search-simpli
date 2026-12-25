"""S6-T36 ruling 34: scripts/check_test_counts.py annotates a failing Zig run for GitHub.

The outputs below are trimmed copies of what Zig 0.16.0's build runner and test runner print
for a failing test, a panic in a test and a leak (a scratch file of three tests, run with
`zig build test --summary all` and with `zig test`), with their paths replaced by neutral
ones and the tests renamed. Each goes through `--log`, with `GITHUB_ACTIONS` set in the
environment of the test; no Zig is needed."""

from __future__ import annotations

import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import check_test_counts  # noqa: E402

SUMMARY = """\

Build Summary: 1/3 steps succeeded (1 failed); 1/4 tests passed (2 failed, 1 crashed)
test transitive failure
+- run test 1 pass, 2 fail, 1 crash (4 total); 1 leaks
   +- compile test Debug native cached 66ms MaxRSS:31M

error: the following build command failed with exit code 1:
.zig-cache/o/0123/build /opt/zig/zig /opt/zig/lib /work/zig .zig-cache /work/cache --seed 0x1 test --summary all
"""

FAILING = """\
test
+- run test 1 pass, 2 fail, 1 crash (4 total); 1 leaks
error: 'plant.test.totals differ' failed:
       expected 3, found 4
       /opt/zig/lib/std/testing.zig:118:17: 0x102e49ae3 in expectEqualInner__anon_36295 (test)
                       return error.TestExpectedEqual;
                       ^
       /opt/zig/lib/std/testing.zig:83:5: 0x102e49b73 in expectEqual (test)
           return expectEqualInner(T, expected, actual);
           ^
       /work/zig/plant.zig:3:5: 0x102e49bb3 in test.totals differ (test)
           try std.testing.expectEqual(@as(u32, 3), @as(u32, 4));
           ^
error: 'plant.test.flag is set' failed:
       /opt/zig/lib/std/testing.zig:615:14: 0x102e499cb in expect (test)
           if (!ok) return error.TestUnexpectedResult;
                    ^
       /work/zig/plant.zig:6:5: 0x102e49a47 in test.flag is set (test)
           try std.testing.expect(false);
           ^
failed command: ./.zig-cache/o/0123/test --cache-dir=./.zig-cache --seed=0x1 --listen=-
""" + SUMMARY

PANIC = """\
test
+- run test 3 pass, 1 crash (4 total)
error: 'plant.test.index' terminated with signal ABRT with stderr:
       thread 143598333 panic: index out of bounds: index 5, len 3
       /work/zig/plant.zig:12:6: 0x102e4998f in test.index (test)
           a[i] = 1;
            ^
       /opt/zig/lib/compiler/test_runner.zig:140:68: 0x102e2712f in mainServer (test)
                       const status: TestResults.Status = if (test_fn.func()) |v| s: {
                                                                          ^
       /opt/zig/lib/compiler/test_runner.zig:71:26: 0x102e277df in main (test)
               return mainServer(init) catch |err| panic("internal test runner failure: {t}", .{err});
                                ^
       /opt/zig/lib/std/start.zig:699:88: 0x102e255a3 in callMain (test)
failed command: ./.zig-cache/o/0123/test --cache-dir=./.zig-cache --seed=0x1 --listen=-
""" + SUMMARY

LEAK = """\
test
+- run test 4 pass (4 total); 1 leaks
error: 'plant.test.keeps a buffer' leaked 1 allocations:
       [DebugAllocator] (err): memory address 0x1033a0000 leaked:
       /work/zig/plant.zig:15:46: 0x102e49843 in test.keeps a buffer (test)
           const p = try std.testing.allocator.alloc(u8, 16);
                                                    ^
       /opt/zig/lib/compiler/test_runner.zig:140:68: 0x102e2712f in mainServer (test)
failed command: ./.zig-cache/o/0123/test --cache-dir=./.zig-cache --seed=0x1 --listen=-
""" + SUMMARY

# `zig test`'s own runner form, with a segmentation fault ending the run
RUNNER = """\
1/3 plant.test.totals differ...expected 3, found 4
FAIL (TestExpectedEqual)
/work/zig/plant.zig:3:5: 0x102fb1bb3 in test.totals differ (test)
    try std.testing.expectEqual(@as(u32, 3), @as(u32, 4));
    ^
2/3 plant.test.index...thread 1 panic: index out of bounds: index 5, len 3
/work/zig/plant.zig:12:6: 0x102fb198f in test.index (test)
    a[i] = 1;
     ^
error: the following test command terminated with signal SEGV:
.zig-cache/o/0123/test --seed=0x1
"""

UNRECOGNISED = "\n".join(["line %d of something odd" % n for n in range(1, 60)]) + """
error: the following build command failed with exit code 1:
.zig-cache/o/0123/build test
"""

PASSING = """\
Build Summary: 15/15 steps succeeded; 579/588 tests passed (9 skipped)
test success
+- run test core 253 pass (253 total) 35s MaxRSS:412M
"""


def noisy(own: str, trace: str = "", noise: int = 90, width: int = 60) -> str:
    """A failing test's block as the build runner prints it: what earlier, passing tests wrote to
    standard error comes first, the failing test's own lines last (S6-T72)."""
    before = "".join(f"       conformance: invented count line {n:03d} {'.' * width}\n" for n in range(noise))
    body = "".join(f"       {line}\n" for line in own.splitlines())
    return "error: 'p.test.sweep' failed:\n" + before + body + trace + SUMMARY


TRACE = """\
       /opt/zig/lib/std/testing.zig:615:14: 0x102e499cb in expect (test)
           if (!ok) return error.TestUnexpectedResult;
                    ^
       /work/zig/p.zig:110:9: 0x102e49a47 in test.sweep (test)
           try std.testing.expect(!after_release_mapped);
           ^
"""


def listing_lines() -> str:
    """A Build Summary tree of the repository's listing, every step as listed, so no count problem arises."""
    expected, _ = check_test_counts.listing(REPO)
    lines = ["Build Summary: 3/4 steps succeeded (1 failed)", "test transitive failure"]
    for label, (_, count) in expected.items():
        lines.append(f"+- run test {label} {count} pass ({count} total) 1s".replace("test  ", "test "))
    return "\n".join(lines) + "\n"


def eleven_failures() -> str:
    blocks = []
    for n in range(11):
        blocks.append(f"error: 'plant.test.case {n}' failed:\n       expected {n}, found 0\n"
                      f"       /work/zig/plant.zig:{n + 1}:5: 0x1{n:02x} in test.case {n} (test)\n"
                      f"           try std.testing.expectEqual({n}, 0);\n           ^\n")
    return "test\n" + "".join(blocks) + "\n" + listing_lines()


def passing_then(failing: str) -> str:
    """A passing step that wrote to standard error (` w`), then a failing one, then the summary."""
    return ("test\n+- run test vectors w\nvectors: total=3 passed=3\n"
            "failed command: ./.zig-cache/o/aaaa/test --listen=-\n\n" + failing + "\n" + listing_lines())


def unescape(line: str) -> str:
    return line.replace("%0A", "\n").replace("%3A", ":").replace("%2C", ",").replace("%25", "%")


class ZigAnnotationTests(unittest.TestCase):
    def run_log(self, text: str, github: bool = True, extra=()):
        """(exit code, standard output) of `--log` on `text`; `GITHUB_ACTIONS` set or removed."""
        env = {k: v for k, v in os.environ.items() if k != "GITHUB_ACTIONS"}
        if github:
            env["GITHUB_ACTIONS"] = "true"
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, env, clear=True):
            log = Path(tmp) / "run.txt"
            log.write_text(text, encoding="utf-8")
            out = io.StringIO()
            with redirect_stdout(out):
                code = check_test_counts.main(["--root", str(REPO), "--log", str(log), *extra])
        return code, out.getvalue()

    def errors(self, text: str, **kw):
        _, out = self.run_log(text, **kw)
        return [unescape(line) for line in out.splitlines() if line.startswith("::error")]

    def zig_notes(self, text: str):
        return [n for n in self.errors(text) if "test count problem" not in n and "static check" not in n]

    def test_a_failing_tests_name_and_expectation_reach_an_annotation(self):
        notes = self.zig_notes(FAILING)
        self.assertEqual(len(notes), 2, notes)
        self.assertIn("title=failed: plant.test.totals differ::", notes[0])
        self.assertIn("expected 3, found 4", notes[0])
        self.assertIn("at /opt/zig/lib/std/testing.zig:118:17", notes[0])
        self.assertIn("/work/zig/plant.zig:3:5", notes[0])
        self.assertIn("step: run test", notes[0])
        self.assertIn("title=failed: plant.test.flag is set::", notes[1])
        self.assertIn("/work/zig/plant.zig:6:5", notes[1])

    def test_the_tests_own_frame_is_named_when_library_frames_come_first(self):
        text = ("error: 'p.test.deep' failed:\n       boom\n"
                + "".join(f"       /opt/zig/lib/std/a.zig:{n}:1: 0x1 in f{n} (test)\n           x\n           ^\n"
                          for n in range(1, 5))
                + "       /work/zig/p.zig:9:5: 0x2 in test.deep (test)\n           try mine();\n           ^\n"
                + SUMMARY)
        note = self.zig_notes(text)[0]
        self.assertIn("code: /work/zig/p.zig:9:5 in test.deep (test)", note)
        self.assertIn("source: try mine();", note)
        self.assertNotIn("f4", note)

    def test_a_panics_line_and_first_frame_reach_an_annotation(self):
        notes = self.zig_notes(PANIC)
        self.assertEqual(len(notes), 1, notes)
        self.assertIn("title=panic: plant.test.index::", notes[0])
        self.assertIn("panic: index out of bounds: index 5, len 3", notes[0])
        self.assertIn("at /work/zig/plant.zig:12:6 in test.index (test)", notes[0])
        self.assertIn("terminated with signal ABRT", notes[0])

    def test_a_leak_report_reaches_an_annotation(self):
        notes = self.zig_notes(LEAK)
        self.assertEqual(len(notes), 1, notes)
        self.assertIn("title=leak: plant.test.keeps a buffer::", notes[0])
        self.assertIn("leaked 1 allocations", notes[0])
        self.assertIn("at /work/zig/plant.zig:15:46 in test.keeps a buffer (test)", notes[0])

    def test_the_test_runners_own_lines_are_read_too(self):
        notes = self.zig_notes(RUNNER + listing_lines())
        self.assertEqual(len(notes), 3, notes)
        self.assertIn("title=failed: plant.test.totals differ::", notes[0])
        self.assertIn("FAIL (TestExpectedEqual)", notes[0])
        self.assertIn("title=panic: plant.test.index::", notes[1])
        self.assertIn("index out of bounds", notes[1])
        self.assertIn("terminated with signal SEGV", notes[2])

    def test_a_crash_with_no_named_test_gives_the_failed_command(self):
        text = "Segmentation fault at address 0x0\nfailed command: ./t --listen=-\n" + listing_lines()
        notes = self.zig_notes(text)
        self.assertEqual(len(notes), 1, notes)
        self.assertIn("title=failed command: a test binary failed::", notes[0])
        self.assertIn("failed command: ./t --listen=-", notes[0])

    def test_a_passing_steps_binary_is_not_annotated_when_another_step_fails_after_it(self):
        named = ("test\n+- run test core 1 pass, 1 fail (2 total)\nerror: 'plant.test.flag is set' failed:\n"
                 "       expected 3, found 4\nfailed command: ./.zig-cache/o/bbbb/test --listen=-\n")
        notes = self.zig_notes(passing_then(named))
        self.assertEqual(len(notes), 1, notes)
        self.assertIn("title=failed: plant.test.flag is set::", notes[0])
        silent = ("test\n+- run test core failure\nSegmentation fault at address 0x0\n"
                  "failed command: ./.zig-cache/o/bbbb/test --listen=-\n")
        notes = self.zig_notes(passing_then(silent))
        self.assertEqual(len(notes), 1, notes)
        self.assertIn("title=failed command: a test binary failed::", notes[0])
        self.assertIn("o/bbbb/test", notes[0])

    def test_unrecognised_output_gives_its_last_forty_lines(self):
        notes = self.zig_notes(UNRECOGNISED)
        self.assertEqual(len(notes), 1, notes)
        self.assertIn("title=zig build test failed; no failure recognised::", notes[0])
        self.assertIn("line 59 of something odd", notes[0])
        self.assertIn("line 22 of something odd", notes[0])
        self.assertNotIn("line 21 of something odd", notes[0])
        self.assertEqual(notes[0].count("\n"), 40)

    def test_eleven_failures_give_nine_annotations_and_a_tenth_with_the_count(self):
        _, out = self.run_log(eleven_failures())
        errors = [line for line in out.splitlines() if line.startswith("::error")]
        self.assertEqual(len(errors), check_test_counts.ANNOTATION_PER_LEVEL, out)
        for n in range(9):
            self.assertIn(f"plant.test.case {n}", unescape(errors[n]))
        self.assertIn("title=" + "2 more not annotated", unescape(errors[9]))
        self.assertNotIn("case 9", "".join(errors))

    def test_one_line_each_and_at_most_three_thousand_characters(self):
        long_body = "".join(f"       {'x' * 200} {n}\n" for n in range(40))
        _, out = self.run_log("error: 'p.test.big' failed:\n" + long_body + SUMMARY)
        errors = [line for line in out.splitlines() if line.startswith("::error")]
        self.assertTrue(errors)
        for line in errors:
            self.assertLessEqual(len(unescape(line).split("::", 1)[1]), check_test_counts.MESSAGE_MAX)
        self.assertIn("more lines in the log", unescape(errors[0]))

    def test_the_failing_tests_last_lines_reach_the_note_though_other_tests_wrote_first(self):
        note = self.zig_notes(noisy("sweep: sequence 5 done\nsweep: step 0 of sequence 6"))[0]
        self.assertIn("sweep: sequence 5 done\nsweep: step 0 of sequence 6", note)
        self.assertIn("more lines in the log", note)
        self.assertNotIn("count line 000", note)

    def test_an_expected_and_found_line_far_above_the_end_is_still_carried(self):
        own = "expected 3, found 4\n" + "\n".join(f"sweep: after the difference {n}" for n in range(60))
        note = self.zig_notes(noisy(own))[0]
        self.assertIn("expected 3, found 4", note)
        self.assertIn("sweep: after the difference 59", note)
        self.assertLess(note.index("expected 3, found 4"), note.index("sweep: after the difference 59"))

    def test_the_line_of_the_failing_check_comes_before_the_tail_and_none_of_the_trace_is_lost(self):
        note = self.zig_notes(noisy("sweep: the test's own last line", TRACE))[0]
        self.assertIn("source: try std.testing.expect(!after_release_mapped);", note)
        self.assertIn("at /work/zig/p.zig:110:9 in test.sweep (test)", note)
        self.assertIn("sweep: the test's own last line", note)
        self.assertLess(note.index("/work/zig/p.zig:110:9"), note.index("sweep: the test's own last line"))

    def test_long_lines_do_not_push_the_last_line_out_of_the_message(self):
        own = "\n".join(f"sweep: long {n:02d} {'y' * 280}" for n in range(40)) + "\nsweep: THE LAST LINE"
        _, out = self.run_log(noisy(own, TRACE, width=280))
        message = unescape(next(line for line in out.splitlines() if line.startswith("::error"))).split("::", 1)[1]
        self.assertLessEqual(len(message), check_test_counts.MESSAGE_MAX)
        self.assertIn("sweep: THE LAST LINE", message)
        self.assertNotIn("...\n", message[-4:])

    def test_count_problems_are_annotated_too(self):
        errors = self.errors(PASSING.replace("core 253 pass (253 total)", "core 252 pass (252 total)"))
        self.assertTrue(any("title=test count problem::" in e and "run test core" in e for e in errors), errors)

    def test_without_github_actions_no_annotation_is_printed(self):
        for text in (FAILING, PANIC, LEAK, UNRECOGNISED, eleven_failures()):
            _, out = self.run_log(text, github=False)
            self.assertNotIn("::error", out)
            self.assertNotIn("::warning", out)

    def test_the_output_is_the_same_with_and_without_github_actions_but_for_the_annotations(self):
        _, plain = self.run_log(FAILING, github=False)
        _, github = self.run_log(FAILING)
        kept = [line for line in github.splitlines(True) if not line.startswith("::error")]
        self.assertEqual("".join(kept), plain)

    def test_a_passing_run_prints_no_annotation(self):
        # the listing is the repository's, so a log of it passing is built as the existing tests do
        expected, _ = check_test_counts.listing(REPO)
        lines = ["Build Summary: ok", "test success"]
        for label, (_, count) in expected.items():
            lines.append(f"+- run test {label} {count} pass ({count} total) 1s".replace("test  ", "test "))
        code, out = self.run_log("\n".join(lines) + "\n")
        self.assertEqual(code, 0, out)
        self.assertNotIn("::error", out)
        self.assertIn("check_test_counts: OK", out)


if __name__ == "__main__":
    unittest.main()
