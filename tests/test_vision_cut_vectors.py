"""S8-T5: the vectors of part 13 of the draft specification, how documents are cut into passages, against today's
Python reference with its own choice of the cutter. They lie in `docs/vision/spec/vectors/passages.json`.

Those whose key is not the document's name, or whose owner declares the cutter, are left to
`test_vision_spec_vectors`: the reference knows neither.

V-CUT-047 to V-CUT-054 are taken from the two goldens, whose lists the Python reference made: they show that the
vectors' form carries them, no more. The others were written by hand from the rules."""

import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from src.search_platform import core  # noqa: E402

SPEC = REPO / "docs" / "vision" / "spec"
ALL = json.loads((SPEC / "vectors" / "passages.json").read_text(encoding="utf-8"))["vectors"]
CUT = [v for v in ALL if not {"name", "cut_as"} & set(v["input"])]


class CutVectorTests(unittest.TestCase):
    def test_the_python_reference_cuts_as_every_vector_says(self):
        self.assertGreaterEqual(len(CUT), 56)
        for v in CUT:
            with self.subTest(v["id"]):
                i = v["input"]
                got = [[first, last, len(text)] + [text] * ("text" in i.get("report", []))
                       for first, last, text, *_ in core.file_chunks(i["key"], i["text"])]
                self.assertEqual({"passages": got}, v["expected"], v["about"])

    def test_their_form_is_closed(self):
        self.assertEqual(len({v["id"] for v in ALL}), len(ALL), "an id stands twice")
        for v in ALL:
            with self.subTest(v["id"]):
                self.assertEqual(set(v), {"id", "kind", "rules", "about", "input", "expected"})
                self.assertRegex(v["id"], r"^V-CUT-\d{3}$")
                self.assertEqual(v["kind"], "cut")
                self.assertLessEqual(set(v["input"]), {"key", "name", "cut_as", "text", "report"})

    def test_every_rule_that_a_vector_can_show_has_one_here(self):
        rules = {line[2:14] for line in (SPEC / "13-passages.md").read_text(encoding="utf-8").splitlines()
                 if line.startswith("**SPEC-PASS-")}
        self.assertEqual(len(rules), 12)
        self.assertEqual({r for v in CUT for r in v["rules"]}, rules - {"SPEC-PASS-01"})


if __name__ == "__main__":
    unittest.main()
