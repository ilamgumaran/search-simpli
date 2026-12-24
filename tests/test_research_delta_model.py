"""S8-T14: `scripts/research/delta_model.py`, a few cells of the research's two tables.

The cells are megabytes of index written for each publish, in an invented stream
of changes (fixed seed 1), rounded as the tables round them. The other rows are
reproduced by the program's command, not here."""

import importlib.util
import math
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(f"research_{name}", REPO / "scripts" / "research" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


delta = _load("delta_model")


def mb(value):
    return f"{value / 1e6:.3f}"


class DeltaModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {(files, changed): delta.row(files, changed) for files, changed in ((400, 1), (1700, 1), (1700, 50))}

    def test_one_file_a_publish(self):
        for files, whole, two, d3, segments in ((400, "1.160", "0.080", "1.138", "0.036"),
                                                (1700, "4.930", "0.167", "1.692", "0.093")):
            with self.subTest(files=files):
                x = self.rows[files, 1]
                self.assertEqual(x["publishes"], 20000)
                self.assertEqual((mb(x["whole"]), mb(x["square_root"][0]), mb(x["d3"][0]), mb(x["segments"][0])),
                                 (whole, two, d3, segments))

    def test_fifty_files_a_publish(self):
        x = self.rows[1700, 50]
        self.assertEqual(x["publishes"], 3000)
        self.assertEqual((mb(x["square_root"][0]), mb(x["segments"][0])), ("1.089", "0.933"))

    def test_the_square_root_rule_makes_delta_and_fold_cost_the_same(self):
        # A delta of at most D files, written whole, costs D/2 files a publish on
        # average; the base is written once in D/k publishes, N*k/D a publish.
        for files, changed in ((400, 1), (1700, 1), (1700, 50), (48000, 1), (170000, 50)):
            with self.subTest(files=files, changed=changed):
                exact = math.sqrt(2 * files * changed)
                self.assertAlmostEqual(exact / 2, files * changed / exact)
                fold_at = delta.square_root_fold(files, changed)
                self.assertEqual(fold_at, int(exact))
                cost = lambda d: d / 2 + files * changed / d
                self.assertLess(cost(fold_at), cost(fold_at / 2))
                self.assertLess(cost(fold_at), cost(fold_at * 2))
        self.assertEqual(delta.square_root_fold(1700, 1), 58)
        self.assertEqual(delta.square_root_fold(1, 50), 50)        # never below one publish

    def test_under_one_megabyte_a_change_up_to_about_59_000_files(self):
        # The mean of the rule is near ANCHOR * sqrt(2 * N) for one file a publish.
        self.assertEqual(round((1e6 / delta.ANCHOR) ** 2 / 2, -3), 59000)

    def test_bytes_per_byte_changed_and_folds_at_the_phone_shape(self):
        x = self.rows[1700, 1]
        self.assertEqual(int(x["square_root"][0] / delta.ANCHOR), 57)      # "about 57"
        self.assertEqual(int(x["segments"][0] / delta.ANCHOR), 32)         # "32"
        self.assertEqual(round(1000 * x["square_root"][2] / x["publishes"]), 17)
        self.assertEqual(x["square_root"][1], x["whole"])                  # the worst publish is a whole rewrite


if __name__ == "__main__":
    unittest.main()
