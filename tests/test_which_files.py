"""S6-T28 (plan step H4, ruling P9): the "which files" question set of `profile`, frozen.

`fixtures/text-search/which-files.json` is written by `scripts/which_files_questions.py` from the judged folder of
S6-T22 (its `corpus_sha256` unchanged) and the kind labels committed in `5c3b422`, and frozen by a digest per
question (`fixtures/text-search/which-files-digests.json`), committed before the build's first scored run.
Checked here without the engine. The score from profiles is in `tests/test_profile.py`.
All content is invented."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import which_files_questions as questions_mod  # noqa: E402

FIXTURE = ROOT / "fixtures" / "text-search" / "which-files.json"
DIGESTS = ROOT / "fixtures" / "text-search" / "which-files-digests.json"


class WhichFilesSetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = FIXTURE.read_text(encoding="utf-8")
        cls.data = json.loads(cls.text)

    def test_fixture_is_what_the_script_writes(self):
        self.assertEqual(self.text, questions_mod.render())

    def test_every_question_matches_its_frozen_digest(self):
        frozen = json.loads(DIGESTS.read_text(encoding="utf-8"))
        self.assertEqual(DIGESTS.read_text(encoding="utf-8"), questions_mod.render_digests(self.data))
        now = {q["id"]: questions_mod.question_digest(q) for q in self.data["questions"]}
        self.assertEqual(len(now), 19)
        self.assertEqual(now, frozen["questions"])

    def test_any_edit_to_a_question_changes_its_digest(self):
        by_id = {q["id"]: q for q in self.data["questions"]}
        edits = {
            "kind": lambda q: q["request"].update(kind="log"),
            "prefix": lambda q: q["request"].update(path_prefix="home/"),
            "a file dropped": lambda q: q["expect"]["files"].pop(),
            "the question text": lambda q: q.update(question=q["question"] + "?"),
        }
        for name, edit in edits.items():
            q = json.loads(json.dumps(by_id["kind-table"]))
            before = questions_mod.question_digest(q)
            edit(q)
            self.assertNotEqual(before, questions_mod.question_digest(q), name)

    def test_shape_of_the_set(self):
        types = [q["type"] for q in self.data["questions"]]
        self.assertEqual({t: types.count(t) for t in set(types)}, {"kind": 8, "script": 3, "date": 4, "column": 4})
        empty = [q["id"] for q in self.data["questions"] if not q["expect"]["files"]]
        self.assertEqual(empty, ["script-tamil-home"])
        self.assertEqual(sum(len(q["expect"]["files"]) for q in self.data["questions"]), 183)


if __name__ == "__main__":
    unittest.main()
