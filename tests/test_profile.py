"""S6-T28 Part 2 (CAP-27): the Python reference of `profile-v1` (`src/search_platform/profile.py`).

- the stored fields of every fixture equal `fixtures/profile/expected.jsonl` (written before the build);
- the 37 invented files of ruling P10 give the kinds and rules recorded in
  `docs/evidence/s6-t28/part2/kinds-p10.json` (their expected kinds committed before the first run);
- the 19 frozen "which files" questions of ruling P9, answered from the stored fields of the judged folder.

All content is invented."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from search_platform import profile  # noqa: E402

FOLDER = ROOT / "fixtures" / "profile" / "folder"
EXPECTED = ROOT / "fixtures" / "profile" / "expected.jsonl"
KINDS = ROOT / "fixtures" / "profile" / "kinds"
KINDS_RUN = ROOT / "docs" / "evidence" / "s6-t28" / "part2" / "kinds-p10.json"
STORED = ("kind", "bytes", "lines", "scripts", "title", "headings", "dates", "numbers", "table")


class FixtureTests(unittest.TestCase):
    def test_every_fixture_gives_its_expected_stored_fields(self):
        items = [json.loads(line) for line in EXPECTED.read_text(encoding="utf-8").splitlines() if line]
        self.assertEqual(len(items), 22)
        for item in items:
            record = item["record"]
            data = (FOLDER / record["path"]).read_bytes()
            with self.subTest(path=record["path"]):
                self.assertEqual(profile.fields(record["path"], data), {k: record[k] for k in STORED})
                self.assertEqual(profile.decide(record["path"], data)["rule"], item["rule"])

    def test_the_kind_files_of_ruling_p10(self):
        run = json.loads(KINDS_RUN.read_text(encoding="utf-8"))
        labels = json.loads((ROOT / "fixtures" / "profile" / "kinds-expected.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(run["files"]), sorted(labels["files"]))
        for path, row in run["files"].items():
            decided = profile.decide(path, (KINDS / path).read_bytes())
            with self.subTest(path=path):
                self.assertEqual((decided["kind"], decided["rule"]), (row["kind"], row["rule"]))
                self.assertEqual(row["expected"], labels["files"][path]["kind"])
        self.assertEqual(run["misses"], ["inbox/config", "wrong/letter.json", "wrong/notes.csv"])
        self.assertEqual((run["exact"], run["total"]), (34, 37))

    def test_record_keys_are_in_the_contract_order(self):
        stored = profile.fields("a.txt", b"one\n")
        record = profile.record("r-one", "a.txt", stored, terms=[], modified_ms=None, content_hash=None, same_as=0)
        self.assertEqual(list(record), ["root_id", "path", "kind", "bytes", "lines", "scripts", "title", "headings",
                                        "terms", "dates", "numbers", "table", "modified_ms", "content_hash",
                                        "same_as"])

    def test_character_classes_are_unicode_categories(self):
        # A Tamil number sign (No) is not a letter: it does not make a term, but it counts for `scripts`.
        self.assertFalse(profile.term_kept("௰௱"))
        self.assertTrue(profile.term_kept("தம"))
        # Python's str.isalnum() holds for U+00B2 (No) and U+0660 (Nd) alike; `_alnum` is L* or N*.
        self.assertTrue(profile._alnum("²") and profile._alnum("٠"))
        self.assertFalse(profile._alnum("்"))  # a mark
        # A JSON key with a lone surrogate escape becomes U+FFFD; a pair is joined.
        ok, keys = profile.json_scan('{"\\ud83d\\ude00": 1, "\\udc00": 2}', True)
        self.assertTrue(ok)
        self.assertEqual(keys, ["\U0001f600", "�"])

    def test_extension_lowers_ascii_only(self):
        self.assertEqual(profile.extension("a/B.CSV"), ".csv")
        self.assertEqual(profile.extension("a/b.mK"), ".mK")  # KELVIN SIGN is not k here


class WhichFilesTests(unittest.TestCase):
    def test_the_frozen_questions_from_stored_fields(self):
        import gen_text_search_corpus as corpus_mod
        import which_files_questions as questions_mod

        corpus = corpus_mod.build_corpus()
        records = [dict(profile.fields(p, corpus[p]), path=p) for p in sorted(corpus, key=lambda p: p.encode("utf-8"))]
        data = json.loads((ROOT / "fixtures" / "text-search" / "which-files.json").read_text(encoding="utf-8"))
        result = questions_mod.score(data, records)
        self.assertEqual(result["questions"], 19)
        self.assertGreaterEqual(result["exact"], 17)
        empty = next(r for r in result["rows"] if r["id"] == "script-tamil-home")
        self.assertEqual((empty["answer"], empty["returned"]), (0, 0))


if __name__ == "__main__":
    unittest.main()
