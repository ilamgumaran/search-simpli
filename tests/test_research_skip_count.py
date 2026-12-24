"""S8-T14: `scripts/research/skip_count.py`, on collections of 2,000 passages.

Every answer of every bound must equal the exhaustive one, and the counts of a
few fixed cases are held. The counts are of invented data; the research's table
(100,000 and 5,000 passages) is reproduced by the program's command, not here."""

import importlib.util
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(f"research_{name}", REPO / "scripts" / "research" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


skip = _load("skip_count")

# (words, k) -> postings of the 40 questions, then (scored, blocks touched) by mode.
HELD = {
    True: {
        (1, 10): (8989, {"term": (8989, 95), "listbest": (8989, 95), "corner": (7848, 82), "frontier": (6522, 69)}),
        (3, 10): (25222, {"term": (11247, 242), "listbest": (10961, 242), "corner": (11129, 242), "frontier": (10640, 240)}),
        (3, 100): (25222, {"term": (21048, 267), "listbest": (20955, 267), "corner": (20537, 266), "frontier": (19552, 265)}),
    },
    False: {
        (1, 10): (9924, {"term": (9924, 100), "listbest": (9924, 100), "corner": (9924, 100), "frontier": (9383, 91)}),
        (5, 10): (46384, {"term": (16416, 474), "listbest": (14899, 474), "corner": (15832, 474), "frontier": (14651, 474)}),
    },
}


class SkipCountTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.collections = {local: skip.Collection(2000, 1, local) for local in (True, False)}

    def test_counts_of_the_fixed_cases(self):
        # `measure` raises when an answer is not the exhaustive one.
        for local, cases in HELD.items():
            for (size, k), (postings, modes) in cases.items():
                with self.subTest(local=local, words=size, k=k):
                    row = skip.measure(self.collections[local], size, k)
                    self.assertEqual(row["postings"], postings)
                    self.assertEqual(row["modes"], modes)

    def test_every_answer_equals_the_exhaustive_one(self):
        for local, collection in self.collections.items():
            for size in skip.WORDS_OF.values():
                for k in (1, 3, 10, 100):
                    for question in skip.questions(collection, size)[:10]:
                        want = skip.exhaustive(question, k)
                        for mode in skip.MODES:
                            with self.subTest(local=local, words=size, k=k, mode=mode):
                                self.assertEqual(skip.search(collection, question, k, mode)[0], want)

    def test_a_bound_that_is_no_bound_is_caught(self):
        # With bounds far too low the search must lose answers: the comparison can fail.
        collection = skip.Collection(2000, 1, True)
        for words in collection.lists.values():
            words.term_bound /= 100
        with self.assertRaises(AssertionError):
            skip.measure(collection, 3, 10)


if __name__ == "__main__":
    unittest.main()
