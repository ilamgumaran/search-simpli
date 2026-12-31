"""S8-T51, ruling 13: HYP-9's records worked again in the test's own arithmetic on a set at the brief's
counts, and every figure a mark reads compared. What is only shown is not worked here."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for folder in ("scripts/research", "scripts", "src", "tests"):
    sys.path.insert(0, str(ROOT / folder))
import research_own_arithmetic as own  # noqa: E402
import research_rich_set as rich  # noqa: E402
import word_weights as script  # noqa: E402

COMMIT = "0123456789abcdef0123456789abcdef01234567"


class Held(unittest.TestCase):
    def held(self, got, expected, where=""):
        """The same keys, the same words and counts, floats to nine places."""
        if isinstance(expected, dict):
            for key, value in expected.items():
                self.assertIn(key, got, where)
                self.held(got[key], value, f"{where}.{key}")
        elif isinstance(expected, float):
            self.assertIsInstance(got, float, where)
            self.assertAlmostEqual(got, expected, delta=1e-9, msg=where)
        else:
            self.assertEqual(got, expected, where)


class TheJudgedRecord(Held):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory()
        cls.tmp = Path(cls.scratch.name).resolve()
        cls.set = rich.write_set(cls.tmp / "set")
        cls.libs = own.libraries(cls.set)
        cls.factors, cls.factor = own.tuning(cls.libs)
        cls.tuned = script.tune(cls.set, cls.tmp / "tune")
        with mock.patch.object(script, "shown", lambda *a, **k: {}):
            cls.judged = script.judge(cls.set, cls.tmp / "judge", cls.tuned["chosen"], COMMIT,
                                      say=lambda *a, **k: None)

    @classmethod
    def tearDownClass(cls):
        cls.scratch.cleanup()

    def test_the_set_is_rich_enough(self):
        """What the comparison needs, so that a fault can show."""
        for lib in self.libs:
            counts = {k: sum(r["kind"] == k for r in lib.rows) for k, _ in rich.COUNTS}
            self.assertEqual(counts, dict(rich.COUNTS))
            self.assertEqual(sum(r["kind"] == "pair" for r in lib.rows), 80)
            self.assertEqual(sum(r["kind"] == "one-sided" for r in lib.rows), 20)
            over = [r for r in lib.rows for a in r["answers"]
                    if not any(c["path"] == a["path"] and c["start_line"] <= a["start_line"]
                               and c["end_line"] >= a["end_line"] for c in lib.chunks)]
            self.assertTrue(over, "no mark runs over a passage's end")
        self.assertTrue(any(lib.ranked(r["question"], self.factor)[0][:10]
                            != lib.ranked(r["question"], self.factor, ("text",))[0][:10]
                            for lib in self.libs for r in own.ordinary(lib, "judging")),
                        "the factor on the file name changes no list")
        losses = {f["net_loss"] for f in self.factors}
        self.assertTrue(max(losses) > 0 and min(losses) <= 0, losses)

    def test_the_tuning_half(self):
        self.assertEqual(len(self.tuned["factors"]), 9)
        for got, expected in zip(self.tuned["factors"], self.factors):
            self.held(got, expected, f"factor {expected['factor']}")
        self.assertEqual(self.tuned["chosen"], self.factor)

    def test_the_judged_record(self):
        self.held(self.judged, own.judging9(self.libs, self.factor))
        self.assertEqual(self.judged["factor"], self.factor)


class UnequalParts(Held):
    """One writer with more questions than the other: a mean of the two sets' means is not one mean."""

    def test_the_tuning_figures(self):
        with tempfile.TemporaryDirectory() as scratch:
            tmp = Path(scratch).resolve()
            root = rich.write_set(tmp / "set", extra_b=40)
            libs = own.libraries(root)
            self.assertNotEqual(*(len(own.ordinary(lib, "tuning")) for lib in libs))
            factors, factor = own.tuning(libs)
            d = own.differences(libs, "tuning", factor)
            every = [x for values in d.values() for x in values]
            self.assertGreater(abs(own.mean(every) - own.mean([own.mean(v) for v in d.values()])), 1e-6)
            tuned = script.tune(root, tmp / "out")
        for got, expected in zip(tuned["factors"], factors):
            self.held(got, expected, f"factor {expected['factor']}")
        self.assertEqual(tuned["chosen"], factor)


if __name__ == "__main__":
    unittest.main()
