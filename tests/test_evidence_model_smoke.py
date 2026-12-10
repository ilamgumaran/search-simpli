from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import evidence_model_smoke as smoke


class ModelSmokeTests(unittest.TestCase):
    def test_both_languages_get_identical_retrieval_and_a_budget_boundary(self):
        cases = smoke.fixtures()
        self.assertEqual([q["language"] for q in cases], ["en"] * 3 + ["ta"] * 3)
        for case in cases:
            with self.subTest(case=case["id"]):
                small = smoke.pack(case["units"], 4096, "prefix")
                full = smoke.pack(case["units"], 6000, "prefix")
                self.assertEqual([u["path"] for u in small], ["A"])
                self.assertEqual([u["path"] for u in full], ["A", "B"])
                prompt = smoke.payload(case, full)
                self.assertIn(case["question"], prompt["messages"][1]["content"])
                self.assertEqual(prompt["model"], smoke.MODEL_ALIAS)

    def test_correct_guess_without_visible_evidence_is_not_grounded(self):
        case = smoke.fixtures()[1]
        output = {"answer": "MAPLE-35", "citations": ["B"]}
        small = case["units"][:1]
        self.assertTrue(smoke.grade(case, small, output)["answer_correct"])
        self.assertFalse(smoke.grade(case, small, output)["grounded_answer"])
        self.assertTrue(smoke.grade(case, case["units"], output)["grounded_answer"])

    def test_unavailable_answer_needs_a_qualified_abstention(self):
        case = smoke.fixtures()[2]
        for answer, correct in [("INCOMPLETE", True), ("ABSTAIN", False), ("COPPER-72", False)]:
            self.assertEqual(smoke.grade(case, case["units"], {"answer": answer, "citations": []})
                             ["abstention_correct"], correct)

    def test_runner_counts_server_tokens_and_rejects_wrong_model(self):
        response = {"model": smoke.MODEL_ALIAS, "usage": {"prompt_tokens": 42},
                    "choices": [{"message": {"content": json.dumps({"answer": "ABSTAIN", "citations": []})}}]}
        with patch.object(smoke, "request", return_value=(200, response)):
            rows = smoke.run(1)
        self.assertEqual(len(rows), 12)
        self.assertTrue(all(r["prompt_tokens"] == 42 for r in rows))
        response["model"] = "wrong"
        with patch.object(smoke, "request", return_value=(200, response)), self.assertRaises(ValueError):
            smoke.run(1)


if __name__ == "__main__":
    unittest.main()
