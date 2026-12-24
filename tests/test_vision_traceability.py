"""The test plan names every rule, failure and step, and names nothing that is not there (S8-T4, ruling 6).

It reads texts only: that a row stands in a table, not that the test in the row is a good one.
"""

from __future__ import annotations

import json
import re
import unittest
from collections import Counter
from pathlib import Path

VISION = Path(__file__).resolve().parent.parent / "docs" / "vision"
SPEC = VISION / "spec"
PLAN = VISION / "test-plan"
RULE = re.compile(r"^\*\*(SPEC-[A-Z]+-\d{2})\.\*\* ", re.M)
TEST_ID = re.compile(r"\bVT-[A-Z]+-\d{2}\b")
LINK = re.compile(r"\]\(([^()\s]+)\)")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def rows(path: Path, pattern: str) -> Counter:
    """How often each id stands in the first cell of a table's row."""
    return Counter(re.findall(rf"^\| \**({pattern})\** \|", read(path), re.M))


def rules() -> Counter:
    return Counter(rule for path in SPEC.glob("[0-9][0-9]-*.md") for rule in RULE.findall(read(path)))


class TestPlanNamesEverything(unittest.TestCase):
    def assert_once_each(self, wanted: Counter, found: Counter) -> None:
        self.assertGreater(len(wanted), 0, "the source names nothing: the pattern no longer fits it")
        self.assertEqual([], [name for name, times in wanted.items() if times != 1], "named twice in the source")
        self.assertEqual([], sorted(set(wanted) - set(found)), "missing in the plan")
        self.assertEqual([], sorted(set(found) - set(wanted)), "in the plan, but not in the source")
        self.assertEqual([], [name for name, times in found.items() if times != 1], "twice in the plan")

    def test_every_rule_stands_once_in_by_rule(self) -> None:
        self.assert_once_each(rules(), rows(PLAN / "by-rule.md", r"SPEC-[A-Z]+-\d{2}"))

    def test_every_vector_names_rules_that_exist(self) -> None:
        known = set(rules())
        files = sorted((SPEC / "vectors").glob("*.json"))
        self.assertTrue(files)
        for path in files:
            for vector in json.loads(read(path))["vectors"]:
                self.assertTrue(vector["rules"], vector["id"])
                self.assertEqual(set(), set(vector["rules"]) - known, vector["id"])

    def test_every_failure_stands_once_in_by_failure(self) -> None:
        self.assert_once_each(
            rows(VISION / "failure-register.md", r"F-\d+"), rows(PLAN / "by-failure.md", r"F-\d+")
        )

    def test_every_decision_stands_once_in_by_principle(self) -> None:
        source = VISION / "decisions.md"
        decisions = rows(source, r"VD-\d+") + Counter(re.findall(r"^### (VD-\d+)\b", read(source), re.M))
        self.assert_once_each(decisions, rows(PLAN / "by-principle.md", r"VD-\d+"))

    def test_every_step_has_its_section_in_by_step(self) -> None:
        order = read(VISION / "design" / "order.md")
        steps = set(re.findall(r"^\| \*\*([A-F]\d)\*\* \|", order, re.M))
        # The steps of parts G and H stand in sentences: "G1 several segments read; G2 ...".
        steps |= set(re.findall(r"(?:^|; )([GH]\d) ", order, re.M))
        self.assert_once_each(
            Counter(steps), Counter(re.findall(r"^## ([A-H]\d)\. ", read(PLAN / "by-step.md"), re.M))
        )
        self.assertEqual(set("ABCDEFGH"), {step[0] for step in steps}, "a part of the order was not read")

    def test_every_test_id_is_defined_once_and_every_used_one_is_defined(self) -> None:
        defined = Counter(re.findall(r"^\| \*\*(VT-[A-Z]+-\d{2})\*\* \|", read(PLAN / "by-step.md"), re.M))
        self.assertTrue(defined)
        self.assertEqual([], [name for name, times in defined.items() if times != 1])
        for path in VISION.rglob("*.md"):
            self.assertEqual(set(), set(TEST_ID.findall(read(path))) - set(defined), path.name)

    def test_a_row_without_a_test_says_what_stands_in_its_place(self) -> None:
        for name in ("by-rule.md", "by-failure.md", "by-principle.md"):
            for line in read(PLAN / name).splitlines():
                if " | — |" in line:
                    self.assertGreater(len(line.rstrip(" |").rsplit(" | ", 1)[1]), 15, line)

    def test_every_relative_link_arrives_at_a_file(self) -> None:
        broken = []
        for path in VISION.rglob("*.md"):
            for target in LINK.findall(re.sub(r"```.*?```", "", read(path), flags=re.S)):
                if re.match(r"[a-z]+:", target) or target.startswith("#"):
                    continue
                if not (path.parent / target.split("#", 1)[0]).exists():
                    broken.append(f"{path.relative_to(VISION)}: {target}")
        self.assertEqual([], broken)


if __name__ == "__main__":
    unittest.main()
