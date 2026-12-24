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
TASKS = VISION / "tasks"
TASK_FILE = re.compile(r"^(?:([A-H]\d)[a-z]?|T-(\d{2}))-[a-z0-9-]+\.md$")
HEADER = ("State", "Ready", "Depends on", "Needs from the maintainer", "Size", "Who", "What moves", "Phone")
FULL = ["Why", "What", "Not in this task", "Acceptance", "Tests to write", "Stop and ask", "For the tester", "On a phone", "Risks", "Least sure of"]
SHORT = ["Why", "What", "Tests named in the plan", "What must be designed before this is cut in detail", "Least sure of"]


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def rows(path: Path, pattern: str) -> Counter:
    """How often each id stands in the first cell of a table's row."""
    return Counter(re.findall(rf"^\| \**({pattern})\** \|", read(path), re.M))


def rows_starting(path: Path, pattern: str) -> list[str]:
    """The ids of a table whose first cell goes on after the id: `| **TB-01 Vector runner** |`."""
    return re.findall(rf"^\| \*\*({pattern}) ", read(path), re.M)


def steps() -> set[str]:
    order = read(VISION / "design" / "order.md")
    # The steps of parts G and H stand in sentences: "G1 several segments read; G2 ...".
    return set(re.findall(r"^\| \*\*([A-F]\d)\*\* \|", order, re.M)) | set(re.findall(r"(?:^|; )([GH]\d) ", order, re.M))


def rules() -> Counter:
    return Counter(rule for path in SPEC.glob("[0-9][0-9]-*.md") for rule in RULE.findall(read(path)))


WORDS = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()


def number(said: str) -> int | str:
    """`16` or `sixteen` as 16; any other word as itself, which equals no count."""
    if said.isdigit():
        return int(said)
    return WORDS.index(said.lower()) + 1 if said.lower() in WORDS else said


def vectors() -> list[dict]:
    return [vector for path in sorted((SPEC / "vectors").glob("*.json")) for vector in json.loads(read(path))["vectors"]]


def dicts(value: object):
    """Every object inside a value, itself included."""
    if isinstance(value, dict):
        yield value
        value = list(value.values())
    if isinstance(value, list):
        for part in value:
            yield from dicts(part)


def counted_places() -> list[tuple[str, str, list[int]]]:
    """(page, sentence, true numbers) for each place under `docs/vision` that says how many vectors of a kind,
    or with a property, there are (S9-T13). Each pair of parentheses in the sentence is one number."""
    all_vectors = vectors()
    kinds = Counter(vector["kind"] for vector in all_vectors)

    def of(*names: str) -> int:
        return sum(kinds[name] for name in names)

    titled = sum(vector["kind"] == "score" and vector["input"]["evidence"]["title_length"] is not None for vector in all_vectors)

    def values_of_b(plan: dict) -> set:
        """The `b` of each field of `norms`, and of the title part where the plan has one."""
        title = plan.get("title_part")
        fields = [*plan["norms"].values(), *([title] if isinstance(title, dict) else [])]
        return {field.get("b") for field in fields}

    unlike_b = sum(
        any(len(values_of_b(part)) > 1 for part in dicts(vector["input"]) if isinstance(part.get("norms"), dict))
        for vector in all_vectors
    )
    scoring = of("contribution", "number")
    plans = of("plan", "plan_id", "score", "step", "bound", "words", "canonical")
    joins = [of(name) for name in ("tree", "pages", "unlike", "askers", "beat")]
    sets = of("cover", "state", "fresh", "recompute")
    messages = of("message", "fetch", "children")
    a1, a2, a3 = "tasks/A1-prepared-kernel.md", "tasks/A2-plan-and-one-loop.md", "tasks/A3-one-join.md"
    e1, e2 = "tasks/E1-several-indexes-one-ranking.md", "tasks/E2-a-set-for-hosts.md"
    h1, t01 = "tasks/H1-node-and-simulator.md", "tasks/T-01-vector-runner.md"
    by_rule, by_step = "test-plan/by-rule.md", "test-plan/by-step.md"

    def step_row(test: str, sentence: str) -> str:
        return rf"(?m)^\| \*\*{test}\*\* \|.*{sentence}"

    def rule_row(rule: str, sentence: str) -> str:
        return rf"(?m)^\| {rule} \|.*{sentence}"

    return [
        ("open-questions.md", r"(?m)^\| VQ-106 \|.*?(\d+) vectors since suite 0\.3", [of("cut")]),
        ("spec/13-passages.md", r"\(V-CUT-001 to V-CUT-(\d+)\)", [of("cut")]),
        (a1, r"all (\d+) vectors of the kinds `contribution` and `number`", [scoring]),
        (a1, r"\| D-VEC, (\d+) vectors \|", [scoring]),
        (a2, r"since (\d+) vectors of the specification use different ones", [unlike_b]),
        (a2, r"VT-PLAN-01: (\d+) vectors", [plans]),
        (a3, r"of the (\d+) vectors of the kind `tree`", [of("tree")]),
        (a3, r"the two numbers add up to (\d+)", [of("tree")]),
        (e1, r"the (\d+) vectors of the kinds `tree` \((\d+)\), `pages` \((\d+)\), `unlike` \((\d+)\), `askers` \((\d+)\) and `beat` \((\d+)\)", [sum(joins), *joins]),
        (e2, r"the (\d+) vectors of the kinds `cover`, `state`, `fresh`, `recompute`", [sets]),
        (h1, r"the (\d+) vectors of the kinds `message`, `fetch` and `children`", [messages]),
        (t01, r"claims `number` \((\d+)\)", [of("number")]),
        (t01, r"and `contribution` \((\d+)\)", [of("contribution")]),
        (t01, r"`cut` \((\d+)\)", [of("cut")]),
        (t01, r"(\d+) vectors of `number` and `contribution`", [scoring]),
        (by_rule, rule_row("SPEC-TEXT-03", r"the (\w+) vectors in VT-PLAN-01"), [of("words")]),
        (by_rule, rule_row("SPEC-SCORE-06", r"All (\w+) vectors of one word's part"), [of("contribution")]),
        (by_rule, rule_row("SPEC-SCORE-09", r"The (\w+) vectors with a title"), [titled]),
        (by_rule, rule_row("SPEC-SCORE-10", r"The (\w+) vectors at the edges of a step"), [of("step")]),
        (by_rule, rule_row("SPEC-SCORE-12", r"The (\w+) bounds;"), [of("bound")]),
        (by_rule, rule_row("SPEC-MSG-06", r"The (\w+) vectors of numbers"), [of("number")]),
        (by_rule, rule_row("SPEC-MSG-07", r"The (\w+) canonical vectors"), [of("canonical")]),
        (by_rule, rule_row("SPEC-MSG-13", r"The (\w+) vectors of states"), [of("state")]),
        (by_rule, rule_row("SPEC-RIGHTS-12", r"The (\w+) vectors of freshness"), [of("fresh")]),
        (by_step, step_row("VT-KERN-01", r"D-VEC, (\d+) vectors"), [scoring]),
        (by_step, step_row("VT-PLAN-01", r"D-VEC, (\d+) vectors"), [plans]),
        (by_step, step_row("VT-LIST-02", r"D-VEC, from the (\d+) of that kind"), [of("tree")]),
        (by_step, step_row("VT-SET-02", r"D-VEC, (\d+) vectors"), [sum(joins)]),
        (by_step, step_row("VT-SET-06", r"D-VEC, (\d+) vectors"), [sets]),
        (by_step, step_row("VT-NET-03", r"D-VEC, (\d+) vectors"), [messages]),
        (by_step, step_row("VT-NET-13", r"`erase`, D-VEC, (\d+) vectors"), [of("erase")]),
    ]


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
        self.assert_once_each(
            Counter(steps()), Counter(re.findall(r"^## ([A-H]\d)\. ", read(PLAN / "by-step.md"), re.M))
        )
        self.assertEqual(set("ABCDEFGH"), {step[0] for step in steps()}, "a part of the order was not read")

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


class TablesAgree(unittest.TestCase):
    """What one table says of a test, a count or a tool, against the table it was taken from (S8-T9, rulings 1 and 10)."""

    maxDiff = None  # a failure names every page (S9-T13, ruling 9)

    @staticmethod
    def sections() -> list[tuple[str, str]]:
        """(`Today` or the step's name, its text) for each part of by-step, in its order."""
        found = re.findall(r"^## (Today|[A-H]\d)\b(.*?)(?=^## |\Z)", read(PLAN / "by-step.md"), re.M | re.S)
        return [(name, text) for name, text in found]

    def test_step_and_layer_of_a_row_are_those_of_its_tests_definition(self) -> None:
        defined = {
            test: (layer, step)
            for step, text in self.sections()
            for test, layer in re.findall(r"^\| \*\*(VT-[A-Z]+-\d{2})\*\* \| ([^|]+) \|", text, re.M)
        }
        self.assertGreater(len(defined), 100)
        wrong, seen = [], 0
        for name in ("by-rule.md", "by-failure.md"):
            for line in read(PLAN / name).splitlines():
                cells = [cell.strip() for cell in line.strip("|").split("|")]
                if len(cells) == 6 and TEST_ID.fullmatch(cells[2]):
                    seen += 1
                    if (cells[3], cells[4].capitalize()) != defined[cells[2]]:
                        wrong.append(f"{name}: {cells[0]} says {cells[3]}, {cells[4]}; {cells[2]} is {defined[cells[2]]}")
        self.assertGreater(seen, 200, "the tables have another form than this reads")
        self.assertEqual([], wrong)

    def test_counts_said_in_words_are_the_tables_own(self) -> None:
        for name, pattern in (("by-rule.md", r"SPEC-[A-Z]+-\d{2}"), ("by-failure.md", r"F-\d+")):
            text = read(PLAN / name)
            said = re.search(r"^\*\*Counted:\*\* (\d+) \w+; (\d+) have (?:an engine|a) test, (\d+) have none", text, re.M)
            self.assertIsNotNone(said, name)
            lines = re.findall(rf"^\| (?:{pattern}) \|.*$", text, re.M)
            without = [line for line in lines if line.split(" | ")[2].strip() == "—"]
            self.assertEqual([len(lines), len(lines) - len(without), len(without)], [int(n) for n in said.groups()], name)
            if name == "by-rule.md":
                said = re.search(r"^(\d+) of the (\d+) rules have no test.*?(?=^## )", read(PLAN / "not-testable-yet.md"), re.M | re.S)
                self.assertEqual([len(without), len(lines)], [int(said[1]), int(said[2])], "not-testable-yet.md")
                listed = re.findall(r"^\| [^|]+ \| (SPEC-[^|]+) \|$", said[0], re.M)
                self.assertEqual(
                    sorted(re.match(r"\| (\S+)", line)[1] for line in without),
                    sorted(rule for cell in listed for rule in re.findall(pattern, cell)),
                    "the list in not-testable-yet.md",
                )

    def test_the_front_page_counts_what_there_is(self) -> None:
        front = read(VISION / "README.md")
        decisions = set(re.findall(r"^(?:### |\| )(VD-\d+)", read(VISION / "decisions.md"), re.M))
        failures = set(re.findall(r"^\| (F-\d+) \|", read(VISION / "failure-register.md"), re.M))
        vectors = sum(
            len(json.loads(path.read_text(encoding="utf-8"))["vectors"])
            for path in (VISION / "spec" / "vectors").glob("*.json")
        )
        rules = len(re.findall(r"^\| SPEC-", read(PLAN / "by-rule.md"), re.M))
        for said in (
            f"| {len(decisions)} recommendations;",
            f"| {len(failures)} ways to fail |",
            f"{rules} rules in 13 parts",
            f"{vectors} vectors",
        ):
            self.assertIn(said, front)

    def test_every_page_that_counts_the_vectors_has_todays_count(self) -> None:
        """S9-T8. `reviews/` holds dated records and is left out. A count of some kinds only is far below half of
        all, and is not read as the total; H1's, of three named kinds, is held by itself."""
        kinds = Counter(
            vector["kind"] for path in (SPEC / "vectors").glob("*.json") for vector in json.loads(read(path))["vectors"]
        )
        total = sum(kinds.values())
        found: dict[str, list[int]] = {}
        wrong = []
        for path in sorted(VISION.rglob("*.md")):
            name = path.relative_to(VISION).as_posix()
            if name.startswith("reviews/"):
                continue
            text = read(path)
            said = [(int(n), total) for n in re.findall(
                r"(?<![\d,.])(\d+) (?:vectors\b|worked examples\b|inputs with\b|in \d+ kinds\b)", text)]
            said = [(n, true) for n, true in said if total // 2 <= n <= 2 * total]
            said += [(int(n), kinds["message"] + kinds["fetch"] + kinds["children"]) for n in re.findall(
                r"(\d+) vectors of the kinds `message`, `fetch` and `children`", text)]
            if said:
                found[name] = [n for n, _ in said]
                wrong += [f"{name}: says {n}, there are {true}" for n, true in said if n != true]
        self.assertEqual([], wrong)
        today = {
            "README.md", "spec/README.md", "test-plan/README.md", "test-plan/data.md",
            "tasks/T-01-vector-runner.md", "tasks/H1-node-and-simulator.md",
        }
        self.assertEqual([], sorted(today - set(found)), f"no count read here; pages found: {sorted(found)}")

    def test_every_count_of_vectors_by_kind_is_the_files_own(self) -> None:
        """S9-T13. The places are listed in `counted_places`: a sentence reworded or gone fails here, it does not
        leave the test. A count in a new place is held only once it is listed there."""
        unread, wrong = [], []
        for page, sentence, true in counted_places():
            found = re.findall(sentence, read(VISION / page))
            if not found:
                unread.append(f"{page}: {sentence}")
            for match in found:
                said = [number(word) for word in (match if isinstance(match, tuple) else (match,))]
                if said != true:
                    wrong.append(f"{page}: says {said}, there are {true}: {sentence}")
        self.assertEqual([], wrong)
        self.assertEqual([], unread, "no count read at these places")

    def test_every_kind_of_vector_has_a_step_and_its_true_count(self) -> None:
        kinds: dict[str, int] = {}
        for path in (VISION / "spec" / "vectors").glob("*.json"):
            for vector in json.loads(path.read_text(encoding="utf-8"))["vectors"]:
                kinds[vector["kind"]] = kinds.get(vector["kind"], 0) + 1
        given: set[str] = set()
        for line in read(PLAN / "by-step.md").splitlines():
            if not line.startswith("| **VT-"):
                continue
            named = {word for word in re.findall(r"`(\w+)`", line) if word in kinds}
            stated = re.search(r"D-VEC, (\d+) vectors", line)
            if stated:
                kind_cell = line.split("|")[3] if " kind" in line.split("|")[3] else line
                counted = {word for word in re.findall(r"`(\w+)`", kind_cell) if word in kinds}
                self.assertEqual(sum(kinds[kind] for kind in counted), int(stated[1]), line[:60])
            if re.search(r"\bkinds? ", line):
                given |= named
        self.assertEqual(set(kinds), given)

    def test_the_vectors_of_a_rule_are_those_that_name_it(self) -> None:
        named: dict[str, set[str]] = {}
        for path in (VISION / "spec" / "vectors").glob("*.json"):
            for vector in json.loads(path.read_text(encoding="utf-8"))["vectors"]:
                for rule in vector["rules"]:
                    named.setdefault(rule, set()).add(vector["id"])
        by_rule = read(PLAN / "by-rule.md")
        for rule, cell in re.findall(r"^\| (SPEC-[A-Z]+-\d\d) \| ([^|]*) \|", by_rule, re.M):
            said = set()
            for kind, numbers in re.findall(r"V-([A-Z]+)-((?:\d{3}(?:–\d{3})?(?:, )?)+)", cell):
                for first, last in re.findall(r"(\d{3})(?:–(\d{3}))?", numbers):
                    said |= {f"V-{kind}-{n:03}" for n in range(int(first), int(last or first) + 1)}
            self.assertEqual(named.get(rule, set()), said, rule)
        counted = re.search(r"(\d+) rules are named by a vector, (\d+) by none", by_rule)
        total = len(re.findall(r"^\| SPEC-", by_rule, re.M))
        self.assertEqual((len(named), total - len(named)), (int(counted[1]), int(counted[2])))

    def test_the_table_of_phones_names_the_steps_that_say_phone(self) -> None:
        table = read(PLAN / "README.md").split("**Which step asks for what", 1)[1].split("\n## ", 1)[0]
        listed = {step: cells for cells in re.findall(r"^\| ([A-H]\d[^|]*) \| ([^|]+) \|", table, re.M) for step in self.expanded(cells[0])}
        self.assertEqual([], [step for step, _ in self.sections()[1:] if step not in listed], "not in the table of phones")
        for step, text in self.sections()[1:]:
            again = re.search(r"^- \*\*Phone again:\*\* (.+)$", text, re.M)[1].strip("*")
            self.assertEqual(again.startswith("No"), listed[step][1].startswith("nothing beyond"), f"{step}: {again}")

    @staticmethod
    def expanded(cell: str) -> list[str]:
        """`A0, D4 to D7` as A0, D4, D5, D6, D7."""
        out = []
        for first, last in re.findall(r"([A-H]\d)(?: to ([A-H]\d))?", cell):
            out += [first[0] + str(n) for n in range(int(first[1]), int((last or first)[1]) + 1)]
        return out

    def test_no_step_needs_a_tool_that_comes_later(self) -> None:
        """A tool's first user, by its own row, stands before or at every step that names the tool or the data it makes."""
        order = [name for name, _ in self.sections()]
        tools = re.findall(r"^\| \*\*(TB-\d{2}) [^|]*\*\* \| ([^|]+) \| [^|]+ \| \*\*([A-H]\d)\*\*", read(PLAN / "to-build.md"), re.M)
        self.assertEqual(len(rows_starting(PLAN / "to-build.md", r"TB-\d{2}")), len(tools), "a row whose first user is not read")
        late = []
        for tool, what, first in tools:
            made = re.findall(r"[Mm]aker of (D-[A-Z]+)", what)
            users = {name for name, text in self.sections() if any(re.search(rf"\b{word}\b", text) for word in [tool, *made])}
            for path in TASKS.glob("[A-H][0-9]*.md"):
                named = re.findall(r"^(?:- \*\*Tools first:\*\*|\*\*Tools needed first:\*\*) (.+)$", read(path), re.M)
                if any(tool.replace("TB", "T") in part or tool in part for part in named):
                    users.add(path.name[:2])
            late += [f"{step} needs {tool}, first needed by {first}" for step in sorted(users) if order.index(step) < order.index(first)]
        self.assertEqual([], late)


class TasksNameEverything(unittest.TestCase):
    """The drafts of `docs/vision/tasks/` (S8-T5, ruling 8). That a task is a good one, no test can say."""

    def setUp(self) -> None:
        self.files = {path.name: read(path) for path in sorted(TASKS.glob("*.md")) if path.name != "README.md"}
        self.assertTrue(self.files)

    @staticmethod
    def identity(name: str) -> str:
        """`B1a` of `B1a-section-table-and-readers.md`, `T-08` of `T-08-phone-shaped-index.md`."""
        return re.match(r"(T-\d{2}|[A-H]\d[a-z]?)-", name).group(1)

    def field(self, name: str, key: str) -> str:
        found = re.findall(rf"^- \*\*{key}:\*\* (.+)$", self.files[name], re.M)
        self.assertEqual(1, len(found), f"{name}: {key}")
        return found[0]

    def test_every_step_has_its_file_and_every_file_a_step_or_a_tool(self) -> None:
        tools = Counter(rows_starting(PLAN / "to-build.md", r"TB-\d{2}"))
        self.assertTrue(tools)
        cut = Counter()
        for name, text in self.files.items():
            fits = TASK_FILE.match(name)
            self.assertIsNotNone(fits, name)
            step, tool = fits.groups()
            self.assertTrue(text.startswith(f"# {self.identity(name)}. "), name)
            if step:
                cut[step] += 1
                self.assertIn(step, steps(), name)
                self.assertTrue(self.field(name, "Step").startswith(step + " "), name)
            else:
                self.assertIn(f"TB-{tool}", tools, name)
                self.assertTrue(self.field(name, "Tool").startswith(f"TB-{tool} "), name)
        self.assertEqual(set(), steps() - set(cut), "a step without a task")
        for step, times in cut.items():
            whole = [name for name in self.files if name.startswith(step + "-")]
            self.assertTrue(times == len(whole) == 1 or (not whole and times > 1), f"{step}: whole and cut in parts")

    def test_every_task_has_its_headings_in_order(self) -> None:
        for name, text in self.files.items():
            headings = re.findall(r"^## (.+)$", text, re.M)
            if headings[:1] == ["Before this task can start"]:
                headings = headings[1:]
            self.assertEqual(SHORT if name[0] in "FGH" else FULL, headings, name)
            for part in re.split(r"^## ", text, flags=re.M)[1:]:
                self.assertGreater(len(part.split("\n", 1)[1].strip()), 3, f"{name}: nothing under {part[:30]!r}")
            for key in HEADER:
                self.field(name, key)
            state = self.field(name, "State")
            filed = re.match(r"Filed as \[(S\d+-T\d+)\]\(\.\./\.\./tasks/\1\.md\)", state)
            self.assertTrue(state.startswith("Proposed, not started") or filed, name)
            if filed:
                self.assertTrue((VISION.parent / "tasks" / (filed.group(1) + ".md")).is_file(), name)

    def test_every_id_a_task_names_exists(self) -> None:
        known = {
            r"\bVD-\d+\b": rows(VISION / "decisions.md", r"VD-\d+") + Counter(re.findall(r"^### (VD-\d+)\b", read(VISION / "decisions.md"), re.M)),
            r"\bF-\d+\b": rows(VISION / "failure-register.md", r"F-\d+"),
            r"\bVQ-\d+\b": rows(VISION / "open-questions.md", r"VQ-\d+"),
            r"\bSPEC-[A-Z]+-\d{2}\b": rules(),
            r"\bTB-\d{2}\b": Counter(re.findall(r"\bTB-\d{2}\b", read(PLAN / "to-build.md"))),
            r"\bT-\d{2}\b": Counter(self.identity(name) for name in self.files),
        }
        for name, text in [*self.files.items(), ("README.md", read(TASKS / "README.md"))]:
            for pattern, there in known.items():
                self.assertTrue(there, pattern)
                self.assertEqual(set(), set(re.findall(pattern, text)) - set(there), name)
            for used in re.findall(r"^- \*\*Depends on:\*\* (.+)$", text, re.M):
                needs = set(re.findall(r"\b[A-H]\d[a-z]?\b", used))
                self.assertEqual(set(), needs - {self.identity(other) for other in self.files}, name)

    def test_every_test_of_a_step_is_named_by_its_task(self) -> None:
        for part in re.split(r"^## (?=[A-H]\d\. )", read(PLAN / "by-step.md"), flags=re.M)[1:]:
            wanted = set(re.findall(r"^\| \*\*(VT-[A-Z]+-\d{2})\*\* \|", part, re.M))
            # In the task's own list of tests: a test named only in passing would not be written.
            named = {
                test for name, text in self.files.items() if name.startswith(part[:2])
                for listed in re.findall(r"^## Tests (?:to write|named in the plan)$(.*?)^## ", text, re.M | re.S)
                for test in TEST_ID.findall(listed)
            }
            self.assertEqual(set(), wanted - named, part[:2])

    def test_the_index_lists_every_file_once(self) -> None:
        index = read(TASKS / "README.md")
        table = re.findall(r"^\| \*\*([\w-]+)\*\* \| \[[^\]]+\]\(([^)]+)\) \| ([^|]+) \| ([^|]+) \|", index, re.M)
        self.assertEqual([], sorted((Counter(list(self.files)) - Counter(row[1] for row in table)).elements()), "not in the index")
        self.assertEqual([], sorted((Counter(row[1] for row in table) - Counter(list(self.files))).elements()), "twice, or no such file")
        for identity, name, ready, needs in table:
            self.assertEqual(self.identity(name), identity)
            self.assertEqual(self.field(name, "Ready").startswith("yes"), ready.startswith("yes"), name)
            pattern = r"\b[A-H]\d[a-z]?\b"
            self.assertEqual(set(re.findall(pattern, self.field(name, "Depends on"))), set(re.findall(pattern, needs)), name)


if __name__ == "__main__":
    unittest.main()
