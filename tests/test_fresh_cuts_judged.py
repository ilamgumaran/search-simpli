"""S8-T51, ruling 13: HYP-7b's records worked again in the test's own arithmetic on a set at the brief's
counts, and every figure a mark reads compared. What is only shown is not worked here."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for folder in ("scripts/research", "scripts", "src", "tests"):
    sys.path.insert(0, str(ROOT / folder))
import fresh_cuts as script  # noqa: E402
import research_own_arithmetic as own  # noqa: E402
import research_rich_set as rich  # noqa: E402
import word_weights as words  # noqa: E402
from test_word_weights_judged import COMMIT, Held  # noqa: E402

SEED = "one"


class TheJudgedRecord(Held):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory()
        cls.tmp = Path(cls.scratch.name).resolve()
        cls.set = rich.write_set(cls.tmp / "set", SEED)
        cls.libs = own.libraries(cls.set)
        cls.expected = own.judging7(cls.libs)
        tuned = script.tune(cls.set, cls.tmp / "tune")
        cls.named = tuned["named"]
        with mock.patch.object(script, "shown", lambda *a, **k: {}):
            cls.judged = script.judge(cls.set, cls.tmp / "judge", cls.tmp / "tune" / script.NAMED_FILE,
                                      tuned["named_sha256"], COMMIT, say=lambda *a, **k: None)

    @classmethod
    def tearDownClass(cls):
        cls.scratch.cleanup()

    def test_the_set_is_rich_enough(self):
        """What the comparison needs, so that a fault can show."""
        fixed, chosen = self.expected["named"]["balanced"]
        self.assertGreater(fixed["values"]["N"], 1)
        self.assertNotEqual(self.expected["without_the_limit"], chosen, "the limit of harm decides nothing")
        self.assertNotEqual(self.expected["swapped"], (fixed, chosen), "changed over names the same")
        below = 0
        for lib in self.libs:
            for row in own.ordinary(lib, "judging") + own.ordinary(lib, "tuning"):
                order = lib.ranked(row["question"])[0]
                below += bool(lib.right(row) & set(order[50:100]))
        self.assertGreater(below, 5)
        groups = [g for lib in self.libs for r in lib.rows for g in lib.groups(r["question"]).values()]
        self.assertTrue(any(len(g) > 1 for g in groups))
        self.assertTrue(any(part["held_zero"] for part in self.expected["parts"].values())
                        or any(self.expected["tuning_held_zero"].values()))

    def test_every_unit(self):
        """The rarity and the forms that (e) and (eb) read, question by question."""
        for lib, part in zip(self.libs, words.load_set(self.set)):
            for row in lib.rows:
                got = script.units(part.model, row["question"])
                held, asked = lib.unit(row["question"])
                self.assertAlmostEqual(got["held"], held, delta=1e-9, msg=row["question"])
                self.assertAlmostEqual(got["asked"], asked, delta=1e-9, msg=row["question"])

    def test_the_named_file(self):
        for aim, (fixed, chosen) in self.expected["named"].items():
            got = self.named["depths"]["whole"][aim]
            self.assertEqual((got["fixed"], got["cut"]), (fixed, chosen), aim)
        self.assertEqual(self.named["held_zero"], self.expected["tuning_held_zero"])
        self.assertEqual(self.named["missed_by_the_list"], self.expected["tuning_missed"])

    def test_each_part(self):
        for writer, expected in self.expected["parts"].items():
            got = self.judged["parts"][writer]
            self.assertEqual(got["verdict"], expected["verdict"], writer)
            self.held(got["cut"]["cut"], expected["cut"], f"{writer} cut")
            self.held(got["cut"]["fixed"], expected["fixed"], f"{writer} number")
            self.held(got["cut"]["minus_fixed"]["F"], {"low": expected["low"], "high": expected["high"]}, writer)
            self.held(got["oracle_F"], expected["oracle_F"], f"{writer} oracle")
            self.held(got["changed_over"]["cut"], expected["changed_over_cut"], f"{writer} changed over")
            self.held(got["changed_over"]["fixed"], expected["changed_over_fixed"], f"{writer} changed over")
            self.assertEqual(got["missed_by_the_list"], expected["missed"], writer)
            self.assertEqual(self.judged["held_zero"][writer], expected["held_zero"], writer)
        over = self.judged["changed_over_named"]["balanced"]
        self.assertEqual((over["fixed"], over["cut"]), self.expected["swapped"])
        self.assertEqual(self.judged["sentence"], self.expected["sentence"])

    def test_the_other_aims(self):
        for aim, expected in self.expected["other_aims"].items():
            got = self.judged["other_aims"][aim]
            self.assertEqual((got["met"], got["worth_offering"]), (expected["met"], expected["worth_offering"]), aim)
            for writer, entry in expected["parts"].items():
                if entry is None:
                    self.assertIsNone(got["parts"][writer], aim)
                    continue
                self.held(got["parts"][writer]["cut"], entry["cut"], f"{aim} {writer} cut")
                self.held(got["parts"][writer]["fixed"], entry["fixed"], f"{aim} {writer} number")


if __name__ == "__main__":
    unittest.main()
