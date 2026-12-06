"""End-to-end checks for the opt-in lexical-first expansion command."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_apply_filename_index import add
from test_direct_search import build_searchd, write_tree


class QueryExpansionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1":
            raise unittest.SkipTest("SEARCH_SIMPLI_NO_ZIG=1")
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.root = Path(scratch.name)
        cls.binary = build_searchd(cls.root)
        source = cls.root / "source"
        cls.index = cls.root / "index"
        write_tree(source, {
            "docs/exact.txt": "Kestrel flies at dawn.\n",
            "docs/alternate.txt": "Falcon eats mice.\n",
            "notes/other.txt": "Falcon perches in the woods.\n",
        })
        built = subprocess.run(
            [str(cls.binary), "index", str(source), "--out", str(cls.index)],
            check=True, capture_output=True, timeout=20,
        )
        if built.stderr:
            raise AssertionError(built.stderr.decode())

    def command(self, query, *args, mode="expand"):
        return subprocess.run(
            [str(self.binary), mode, str(self.index), query, *map(str, args)],
            text=True, capture_output=True, timeout=10,
        )

    def evidence(self, query, *args):
        result = self.command(query, *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["evidence"]

    def rules(self, **overrides):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        path = Path(scratch.name) / "rewrites.json"
        table = {
            "version": 1, "model": "test-2d", "dimensions": 2,
            "rows": [
                {"query": "small hunter", "alternatives": ["falcon"],
                 "intent": "bird", "vector": [1, 0]},
                {"query": "flight at sunrise", "alternatives": ["kestrel"],
                 "intent": "other", "vector": [1, 0]},
                {"query": "bird of prey", "alternatives": ["falcon"]},
            ],
        }
        table.update(overrides)
        path.write_text(json.dumps(table), encoding="utf-8")
        return path

    def test_original_first_alternates_fill_and_duplicate_chunks_do_not_repeat(self):
        hits = self.evidence("kestrel", "--alternate", "falcon", "--alternate", "falcon",
                             "--alternate", "kestrel falcon", "--path-prefix", "docs/")
        self.assertEqual([(x["path"], x["origin"]) for x in hits],
                         [("docs/exact.txt", "original"), ("docs/alternate.txt", "supplied")])
        self.assertIn("Falcon eats mice", hits[1]["content"])
        self.assertEqual((hits[1]["start_line"], hits[1]["end_line"]), (1, 1))
        self.assertEqual(hits[1]["matched_query"], "falcon")
        first = self.evidence("kestrel", "--alternate", "falcon", "--top-k", "1")
        self.assertEqual(first[0]["path"], "docs/exact.txt")
        lazy = self.evidence("kestrel", "--rules", "/nonexistent", "--top-k", "1")
        self.assertEqual(lazy[0]["path"], "docs/exact.txt")

    def test_single_alternate_recovers_a_lexical_miss_without_changing_default(self):
        plain = self.command("small hunter", mode="evidence")
        self.assertEqual(plain.returncode, 0, plain.stderr)
        self.assertEqual(json.loads(plain.stdout)["evidence"], [])
        self.assertEqual(self.evidence("small hunter", "--alternate", "falcon")[0]["origin"], "supplied")

    def test_exact_rules_do_not_need_vectors_and_supplied_terms_override_rules(self):
        rules = self.rules()
        self.assertEqual(self.evidence("bird of prey", "--rules", rules)[0]["origin"], "rule")
        # When explicit expansions are supplied, no rewrite file is read.
        hits = self.evidence("bird of prey", "--rules", "/nonexistent", "--alternate", "kestrel")
        self.assertEqual(hits[0]["path"], "docs/exact.txt")

    def test_token_rule_preserves_the_rest_of_the_query(self):
        rules = self.rules(rows=[{"kind": "token", "query": "hunter", "alternatives": ["falcon"]}])
        hits = self.evidence("small hunter 12", "--rules", rules, "--path-prefix", "docs/")
        self.assertEqual(hits[0]["matched_query"], "small falcon 12")
        self.assertEqual(hits[0]["path"], "docs/alternate.txt")
        self.assertEqual(self.evidence("small hunters 12", "--rules", rules), [])

    def test_duplicate_token_rules_do_not_exhaust_the_four_slots(self):
        row = {"kind": "token", "query": "hunter", "alternatives": ["unmatched"]}
        rules = self.rules(rows=[row] * 4 + [
            {"kind": "token", "query": "hunter", "alternatives": ["falcon"]},
        ])
        hits = self.evidence("small hunter", "--rules", rules, "--path-prefix", "docs/")
        self.assertEqual([(x["path"], x["matched_query"]) for x in hits],
                         [("docs/alternate.txt", "small falcon")])

    def test_title_only_match_is_navigation_not_body_evidence(self):
        plain = self.command("alternate", mode="evidence")
        self.assertEqual(plain.returncode, 0, plain.stderr)
        self.assertIn("docs/alternate.txt", [x["path"] for x in json.loads(plain.stdout)["evidence"]])
        self.assertEqual(self.evidence("alternate"), [])

    def test_mini_vector_is_opt_in_and_checks_intent(self):
        rules = self.rules()
        self.assertEqual(self.evidence("avian attacker", "--rules", rules), [])
        self.assertEqual(self.evidence("avian attacker", "--rules", rules, "--mini-vector",
                                       "test-2d", "unknown", "[1,0]"), [])
        hits = self.evidence("avian attacker", "--rules", rules, "--mini-vector",
                             "test-2d", "bird", "[1,0]", "--path-prefix", "docs/")
        self.assertEqual([(x["path"], x["origin"]) for x in hits],
                         [("docs/alternate.txt", "local_vector")])

    def test_invalid_vector_or_model_does_not_return_evidence(self):
        rules = self.rules()
        for model, vector, error in [
            ("wrong", "[1,0]", "RewriteModelMismatch"),
            ("test-2d", "[1]", "InvalidVectorDimension"),
            ("test-2d", "[0,0]", "InvalidVectorValue"),
        ]:
            with self.subTest(model=model, vector=vector):
                r = self.command("avian attacker", "--rules", rules, "--mini-vector",
                                 model, "bird", vector)
                self.assertEqual(r.returncode, 1, r.stderr)
                self.assertEqual(r.stdout, "")
                self.assertIn(error, r.stderr)

    def test_label_protected_passage_is_not_found_by_an_alternate(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        root = Path(scratch.name)
        index = root / "index"
        index.mkdir()
        changes = root / "changes.json"
        changes.write_text(json.dumps({
            "roots": [{"root_id": "notes", "label": "Notes", "kind": "host"}],
            "changes": [
                add("notes", "public.txt", "Falcon spends the winter here.\n"),
                add("notes", "restricted.txt", "Falcon protected ornament.\n",
                    required_labels=["restricted"]),
            ],
        }), encoding="utf-8")
        subprocess.run([str(self.binary), "apply", str(index), "--changes", str(changes)],
                       check=True, capture_output=True, timeout=20)
        result = subprocess.run(
            [str(self.binary), "expand", str(index), "small hunter", "--alternate", "falcon"],
            text=True, capture_output=True, check=True, timeout=10,
        )
        hits = json.loads(result.stdout)["evidence"]
        self.assertEqual(len(hits), 1)
        self.assertTrue(hits[0]["path"].endswith("public.txt"))
        self.assertNotIn("restricted", result.stdout)
        self.assertNotIn("protected ornament", result.stdout)

    def test_bounded_options_fail_before_search(self):
        r = self.command("kestrel", "--top-k", "101")
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertEqual(r.stdout, "")
