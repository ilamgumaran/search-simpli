"""S6-T28 Part 2 (CAP-27): the Python reference of `profile-v1` (`src/search_platform/profile.py`).

- the stored fields of every fixture equal `fixtures/profile/expected.jsonl` (written before the build);
- the 37 invented files of ruling P10 give the kinds and rules recorded in
  `docs/evidence/s6-t28/part2/kinds-p10.json` (their expected kinds committed before the first run);
- the 19 frozen "which files" questions of ruling P9, answered from the stored fields of the judged folder;
- `FolderIndex.profile` and `folder_profile` (CAP-27 FR-47, FR-48): a hidden file answers as an absent one
  (ruling P4), a prefix narrows the files summed and not N and df, pending files and copies, and the
  stored fields carried, made again and dropped by updates (FR-49), mirroring
  `zig/src/tests/profile_service_test.zig`.

All content is invented."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from search_platform import profile  # noqa: E402
from search_platform.core import ReadError  # noqa: E402
from search_platform.folders import FolderIndex, add_change  # noqa: E402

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


Z_TEXT = "# Harbour plan\n\nThe kettle and the lantern on 2026-03-14.\nPay 12.50 GBP.\n"
NOTES_TEXT = "orchard ladder\norchard pebble meadow\nmeadow copper 2025-11-02\n"
SECRET_TEXT = "# Secret\n\nThe orchard key is under the copper pebble.\n"
VAULT_TEXT = "# Vault plans\n\nlantern lantern harbour\n"
BARE_TEXT = "kept nowhere: copper kettle\n"


def index_roots(hidden: bool) -> FolderIndex:
    """The engine test's folder: `b-open` with z.md, its copy, a/notes.txt, a pending file and (hidden)
    secret.txt needing `adults`; `c-bare` keeps no bytes; (hidden) the root `a-vault` needs `adults`."""
    roots = [{"root_id": "b-open", "kind": "host"}, {"root_id": "c-bare", "kind": "host", "retain_source": False}]
    changes = [add_change("b-open", "z.md", Z_TEXT, mtime_ms=1790000000123), add_change("b-open", "copy/z.md", Z_TEXT),
               add_change("b-open", "a/notes.txt", NOTES_TEXT),
               {"op": "pending", "root_id": "b-open", "path": "later.txt", "size": 10},
               add_change("c-bare", "bare.txt", BARE_TEXT)]
    if hidden:
        roots.insert(1, {"root_id": "a-vault", "kind": "host", "required_labels": ["adults"]})
        changes += [add_change("b-open", "secret.txt", SECRET_TEXT, required_labels=["adults"]),
                    add_change("a-vault", "plans.md", VAULT_TEXT)]
    index = FolderIndex()
    index.apply_changes({"roots": roots, "changes": changes})
    return index


def outcome(call, *args, **kwargs):
    try:
        return call(*args, **kwargs)
    except ReadError as error:
        return ("refused", error.code, str(error))


class FolderIndexTests(unittest.TestCase):
    def test_a_hidden_file_answers_as_an_absent_one(self):
        hidden, absent = index_roots(True), index_roots(False)
        for root_id, path, roots in (("b-open", "z.md", None), ("b-open", "a/notes.txt", None),
                                     ("b-open", "secret.txt", None), ("a-vault", "plans.md", None),
                                     ("b-open", "later.txt", None), ("c-bare", "bare.txt", None),
                                     ("b-open", "z.md", ["b-open"])):
            with self.subTest(path=path, roots=roots):
                self.assertEqual(outcome(hidden.profile, root_id, path, roots=roots),
                                 outcome(absent.profile, root_id, path, roots=roots))
        for kwargs in ({}, {"path_prefix": "a/"}, {"roots": ["a-vault"]}, {"path_prefix": "secret"}):
            with self.subTest(**kwargs):
                self.assertEqual(hidden.folder_profile(**kwargs), absent.folder_profile(**kwargs))
        self.assertEqual(outcome(hidden.profile, "b-open", "secret.txt"),
                         ("refused", "not_found", "not indexed or not retained: b-open/secret.txt"))
        self.assertEqual(hidden.profile("b-open", "secret.txt", principal_labels=["adults"])["title"], "# Secret")
        self.assertEqual(hidden.folder_profile(principal_labels=["adults"])["files"], 6)

    def test_a_prefix_narrows_the_files_not_n_and_df(self):
        index = index_roots(False)
        notes = index.profile("b-open", "a/notes.txt")["terms"]
        folder = index.folder_profile(path_prefix="a/")
        self.assertEqual(folder["files"], 1)
        self.assertTrue(notes)
        self.assertEqual(folder["terms"][:len(notes)], notes)

    def test_pending_copies_bytes_not_kept_and_mtime(self):
        index = index_roots(True)
        self.assertIsNone(index.profile("b-open", "later.txt"))
        z = index.profile("b-open", "z.md")
        self.assertEqual((z["kind"], z["title"], z["modified_ms"], z["same_as"]), ("markdown", "Harbour plan", 1790000000123, 1))
        copy = index.profile("b-open", "copy/z.md")
        self.assertEqual((copy["modified_ms"], copy["same_as"], copy["content_hash"]), (None, 1, z["content_hash"]))
        bare = index.profile("c-bare", "bare.txt")
        self.assertEqual((bare["content_hash"], bare["same_as"]), (None, 0))
        folder = index.folder_profile()
        self.assertEqual((folder["files"], folder["not_profiled"]), (4, 1))
        self.assertEqual(folder["copies"], {"files": 2, "groups": 1})
        self.assertEqual(folder["dates"], {"files": 3, "earliest": "2025-11-02", "latest": "2026-03-14"})
        self.assertEqual([(f["root_id"], f["folder"]) for f in folder["folders"]],
                         [("b-open", ""), ("b-open", "a"), ("b-open", "copy"), ("c-bare", "")])

    def test_updates_carry_remake_and_drop(self):
        index = index_roots(True)
        index.apply_changes({"changes": [
            add_change("b-open", "z.md", "- one\n- two\n- three\n", mtime_ms=1790000009999) | {"op": "change"},
            {"op": "move", "root_id": "b-open", "moved_from": "a/notes.txt", "path": "a/notes.csv"},
            {"op": "move", "root_id": "b-open", "moved_from": "copy/z.md", "path": "old/z.md"},
            {"op": "remove", "root_id": "a-vault", "path": "plans.md"}]})
        z = index.profile("b-open", "z.md")
        self.assertEqual((z["kind"], z["lines"], z["modified_ms"], z["same_as"]), ("markdown", 3, 1790000009999, 0))
        moved = index.profile("b-open", "old/z.md")
        self.assertEqual((moved["kind"], moved["title"]), ("markdown", "Harbour plan"))
        renamed = index.profile("b-open", "a/notes.csv")
        self.assertEqual(renamed["path"], "a/notes.csv")
        self.assertEqual({k: renamed[k] for k in STORED},
                         {k: v for k, v in profile.fields("a/notes.csv", NOTES_TEXT.encode()).items()})
        self.assertEqual(outcome(index.profile, "a-vault", "plans.md", principal_labels=["adults"]),
                         ("refused", "not_found", "not indexed or not retained: a-vault/plans.md"))


if __name__ == "__main__":
    unittest.main()
