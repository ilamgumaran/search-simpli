"""S8-T5: more vectors for part 13 of the draft specification, how documents are cut into passages.

They lie in `tests/fixtures/vision-cut-vectors.json` and not beside the first seventeen, because the specification
was being corrected by another task when they were written. Their form is that of
`docs/vision/spec/vectors/passages.json`, and their numbers go on from there, so that they can be joined to it as
they are; this file then goes.

The first 29 were written by hand from the rules, lines and windows both. The last eight are taken from the two
goldens, whose lists today's Python reference made: they show that the vectors' form carries them, no more."""

import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from src.search_platform import core  # noqa: E402

SPEC = REPO / "docs" / "vision" / "spec"
MORE = json.loads((REPO / "tests" / "fixtures" / "vision-cut-vectors.json").read_text(encoding="utf-8"))["vectors"]
FIRST = json.loads((SPEC / "vectors" / "passages.json").read_text(encoding="utf-8"))["vectors"]


class CutVectorTests(unittest.TestCase):
    def test_the_python_reference_cuts_as_every_vector_says(self):
        for v in MORE:
            with self.subTest(v["id"]):
                i = v["input"]
                got = [[first, last, len(text)] + [text] * ("text" in i.get("report", []))
                       for first, last, text, *_ in core.file_chunks(i["key"], i["text"])]
                self.assertEqual({"passages": got}, v["expected"], v["about"])

    def test_they_can_be_joined_to_the_first_ones_as_they_are(self):
        ids = {v["id"] for v in FIRST} | {v["id"] for v in MORE}
        self.assertEqual(len(ids), len(FIRST) + len(MORE), "an id stands twice")
        for v in MORE:
            with self.subTest(v["id"]):
                self.assertEqual(set(v), {"id", "kind", "rules", "about", "input", "expected"})
                self.assertRegex(v["id"], r"^V-CUT-\d{3}$")
                self.assertEqual(v["kind"], "cut")
                self.assertLessEqual(set(v["input"]), {"key", "text", "report"})

    def test_every_rule_that_a_vector_can_show_has_one_here(self):
        rules = {line[2:14] for line in (SPEC / "13-passages.md").read_text(encoding="utf-8").splitlines()
                 if line.startswith("**SPEC-PASS-")}
        self.assertEqual(len(rules), 12)
        self.assertEqual({r for v in MORE for r in v["rules"]}, rules - {"SPEC-PASS-01"})


if __name__ == "__main__":
    unittest.main()
