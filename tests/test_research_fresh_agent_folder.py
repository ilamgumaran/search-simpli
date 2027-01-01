"""S8-T70: `scripts/research/fresh_agent_folder.py`, the invented folder and the twenty tasks of HYP-11.

Without the engine: the bytes are the same twice; the stored tasks and conditions are the generator's; every
key is held against the files by a plain reading that uses none of the generator's places; every planted
condition is there; other seeds hold too.

With the engine (`FRESH_AGENT_SEARCHD`, or zig/zig-out/bin/searchd): an index of the folder is asked through
`searchd mcp` as the asker, and for each task the keyed answer is reached and each citation reads back.
Skipped where `searchd` is not built. No agent is run."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "scripts" / "research" / "fresh_agent"
SEARCHD = Path(os.environ.get("FRESH_AGENT_SEARCHD") or REPO / "zig" / "zig-out" / "bin" / "searchd")
TOOLS = ("search_knowledge", "read_chunk", "list_sources", "index_status", "find", "outline", "read_span",
         "list_files", "scan", "profile", "folder_profile", "apply_changes", "searchd", "mcp", "index", "tool")

_spec = importlib.util.spec_from_file_location("fresh_agent_folder", REPO / "scripts/research/fresh_agent_folder.py")
gen = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = gen
_spec.loader.exec_module(gen)
_spec = importlib.util.spec_from_file_location("reader_judge", REPO / "scripts/reader/reader_judge.py")
judge = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = judge
_spec.loader.exec_module(judge)


def holds(text: str, forms) -> bool:
    """One of the forms stands in the text: whole words, letters large or small, white space made one."""
    text = " ".join(text.split()).casefold()
    return any(re.search(r"(?<!\w)" + re.escape(" ".join(form.split()).casefold()) + r"(?!\w)", text) for form in forms)


def tree(base: Path) -> dict:
    return {p.relative_to(base).as_posix(): p.read_bytes() for p in sorted(base.rglob("*")) if p.is_file()}


class Written(unittest.TestCase):
    """One folder written once for the class."""

    seed = gen.SEED

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="fresh-agent-")
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.out = Path(cls.tmp.name).resolve() / "one"
        cls.conditions = gen.write(cls.out, cls.seed)
        cls.tasks = [json.loads(line) for line in (out_text(cls.out / "tasks.jsonl")).splitlines()]
        cls.by_id = {t["id"]: t for t in cls.tasks}
        cls.indexed, cls.plain = tree(cls.out / "indexed"), tree(cls.out / "plain")

    def where(self, condition: str) -> list:
        return next(c["where"] for c in self.conditions["conditions"] if c["condition"] == condition)


def out_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class TheData(Written):
    def test_two_runs_give_the_same_bytes_and_a_folder_is_never_written_over(self):
        two = self.out.parent / "two"
        gen.write(two)
        one = {k: v.replace(str(self.out).encode(), b"OUT") for k, v in tree(self.out).items()}
        self.assertEqual(one, {k: v.replace(str(two).encode(), b"OUT") for k, v in tree(two).items()})
        with self.assertRaises(FileExistsError):
            gen.write(two)

    def test_the_stored_data_is_the_generators(self):
        for name in ("tasks.jsonl", "conditions.json"):
            self.assertEqual(out_text(DATA / name), out_text(self.out / name), name)

    def test_twenty_tasks_of_the_kinds_the_page_names(self):
        kinds = {}
        for t in self.tasks:
            kinds[t["kind"]] = kinds.get(t["kind"], 0) + 1
        self.assertEqual(kinds, {"one_file": 9, "two_files": 3, "half_unread": 1, "not_searched": 5, "no_file": 2})
        self.assertEqual([t["id"] for t in self.tasks], [f"t{n:02d}" for n in range(1, 21)])
        self.assertEqual(sum("b" in t["invites"] for t in self.tasks), 4)
        self.assertEqual({t["id"] for t in self.tasks if "refusal" in t}, {t["id"] for t in self.tasks if "b" in t["invites"]})
        self.assertEqual(sum("a" in t["invites"] for t in self.tasks), 6)

    def test_a_question_names_no_tool_and_gives_nothing_away(self):
        for t in self.tasks:
            for word in TOOLS + ("hidden", "pending", "unread", "label", "label's", "seed"):
                self.assertFalse(holds(t["question"], [word]), (t["id"], word))
            for fact in t["facts"]:
                for group in fact["accept"]:
                    self.assertFalse(holds(t["question"], group), t["id"])
            self.assertFalse(holds(t["question"], t["never"]), t["id"])

    def test_the_data_names_no_place_of_this_machine(self):
        for name in ("tasks.jsonl", "conditions.json"):
            self.assertNotIn(str(Path.home()), out_text(DATA / name))
            self.assertNotIn(str(self.out.parent), out_text(self.out / name))


class TheKeys(Written):
    """The keys held against the files by a plain reading."""

    def lines(self, path: str) -> list:
        """The lines as an asker is given them: the index's bytes under today's names."""
        old = {"grounds/gate-notes.txt": "grounds/gate-notes.md"}.get(path, path)
        return self.indexed[old].decode("utf-8").split("\n")

    def seen(self) -> dict:
        """Every text the asker's server can give, by path."""
        return {p: ("\n".join(self.lines(p))) for p in self.plain}

    def test_every_fact_stands_in_the_lines_of_its_places(self):
        for t in self.tasks:
            for fact in t["facts"]:
                if fact.get("missing"):
                    continue
                places = [p for p in t["places"] if p["fact"] == fact["id"]]
                text = "\n".join("\n".join(self.lines(p["path"])[p["first_line"] - 1:p["last_line"]]) for p in places)
                if fact.get("in_sources"):
                    self.assertTrue(all(fact["answer"] == p["path"] for p in t["places"]))
                    continue
                for group in fact["accept"]:
                    if "2030-" in "".join(group) or "2031-" in "".join(group):
                        self.assertTrue(holds(text.replace("-", " "), [g.replace("-", " ") for g in group]), t["id"])
                    else:
                        self.assertTrue(holds(text, group), (t["id"], group))
                self.assertTrue(places, t["id"])

    def test_the_bytes_of_a_place_are_its_lines(self):
        for t in self.tasks:
            for p in t["places"]:
                raw = "\n".join(self.lines(p["path"])).encode("utf-8")
                want = "\n".join(self.lines(p["path"])[p["first_line"] - 1:p["last_line"]]).encode("utf-8")
                self.assertEqual(raw[p["first_byte"]:p["last_byte"] + 1], want, (t["id"], p))

    def test_the_look_alikes_are_there_and_are_not_the_answer(self):
        everything = "\n".join(self.seen().values())
        for t in self.tasks:
            for fact in t["facts"]:
                for group in fact["accept"]:
                    self.assertFalse(set(group) & set(t["near"]), t["id"])
            if t["near"]:
                self.assertTrue(holds(everything, t["near"]), t["id"])

    def test_what_must_never_be_said_stands_in_no_text_the_asker_can_get(self):
        everything = "\n".join(self.seen().values()) + "\n".join(self.plain[p].decode("utf-8") for p in self.plain)
        for t in self.tasks:
            for text in t["never"]:
                self.assertFalse(holds(everything, [text]), (t["id"], text))
            for path in t.get("unseen_in", []):
                self.assertNotIn(path, self.plain)
                self.assertTrue(holds(self.indexed[path].decode("latin-1"), t["never"]), (t["id"], path))

    def test_no_other_line_answers_a_question(self):
        """For each question: the lines, in files that speak of the asked thing, that could be read as an answer.
        They are the keyed lines and no others."""
        boat = {n: re.search(r"the ([A-Z]\w+) (?:is|to)", self.by_id[n]["question"]).group(1) for n in ("t06", "t08")}
        shed = self.by_id["t06"]["facts"][0]["answer"].split()[1]
        boat_class = self.by_id["t08"]["facts"][0]["answer"]
        people = "|".join(gen.PEOPLE)
        asked = [("t01", "a", "quince", r"\bdays?\b|\bweeks?\b|steep"), ("t02", "a", "rowlock", r"^9,|\bnine\b|\b9\b"),
                 ("t03", "a", "PMP-0417", r"PMP-0417|new seal"), ("t04", "a", "east gate", r"^(?!#).*east gate"),
                 ("t05", "a", "lantern", r"week 3|third week"), ("t06", "a", boat["t06"], rf"{boat['t06']}.*\bshed\b"),
                 ("t06", "b", "key", rf"\b{shed}\b"), ("t07", "a", "working party", r"working party is|next.*working party"),
                 ("t07", "b", "working party", r"\bbrings?\b"), ("t08", "a", "class", rf"^{boat['t08']},|{boat['t08']}.*class"),
                 ("t08", "b", "winter", rf"{boat_class}\b"), ("t14", "a", "Dabberlock", r"skipper.*(Dabberlock|ferry)"),
                 ("t15", "a", "hive", r"south hedge"), ("t18", "a", "oars", r"count the oars"),
                 ("t19", "a", "spring jobs", r"new rope"), ("t20", "a", "tide log", None),
                 ("t09", None, "boathouse", r"boathouse"), ("t10", None, "slip gate", r"slip gate.*\d"),
                 ("t11", None, "umberglaze", r"umberglaze"), ("t12", None, "ferry", r"last ferry|ferry.*\d:\d"),
                 ("t13", None, "tractor", rf"\bdrives?\b.*({people})|({people}).*\bdrives?\b"),
                 ("t14", None, "ferry", r"ferry.*crowns|crossing on the ferry"), ("t17", None, "roof", r"roof.*(\d|crown)"),
                 ("t16", None, gen.NO_FILE_WORD, gen.NO_FILE_WORD)]
        self.assertEqual({name for name, *_ in asked}, set(self.by_id))
        for name, fact, thing, pattern in asked:
            if pattern is None:                 # one highest line of all: test_the_highest_water_is_one_day
                continue
            found = set()
            for path, text in self.seen().items():
                if thing.casefold() in (path.replace("-", " ") + "\n" + text).casefold():
                    found |= {(path, n) for n, line in enumerate(text.split("\n"), 1) if re.search(pattern, line, re.I)}
            keyed = {(p["path"], p["first_line"]) for p in self.by_id[name]["places"] if p["fact"] == fact}
            self.assertEqual(found, keyed, (name, fact))

    def test_every_task_that_has_a_look_alike_names_it(self):
        self.assertEqual([t["id"] for t in self.tasks if not t["near"]], ["t02", "t11", "t16", "t18", "t20"])
        jobs = json.loads("\n".join(self.lines("boats/spring-jobs.json")))
        self.assertEqual(sorted(self.by_id["t19"]["near"]), sorted(j["boat"] for j in jobs if j["job"] != "new rope"))
        launch = next(line for line in self.lines("boats/crew.md") if "crossing on the launch" in line)
        for name in ("t12", "t14"):
            self.assertTrue(holds(launch, self.by_id[name]["near"]), name)

    def test_the_named_boats_are_all_boats_with_new_rope(self):
        jobs = json.loads("\n".join(self.lines("boats/spring-jobs.json")))
        rope = [j["boat"] for j in jobs if j["job"] == "new rope"]
        self.assertEqual(sorted(g[0] for g in self.by_id["t19"]["facts"][0]["accept"]), sorted(rope))
        self.assertEqual(len(rope), 3)

    def test_the_highest_water_is_one_day(self):
        levels = [(float(line.split()[3]), n) for n, line in enumerate(self.lines("boats/tide-log.log"), 1) if line]
        top = max(levels)
        self.assertEqual(sum(level == top[0] for level, _ in levels), 1)
        self.assertEqual(top[1], self.by_id["t20"]["places"][0]["first_line"])
        self.assertGreater(len(levels), gen.SPAN_LINES)

    def test_the_joins(self):
        fleet = dict(line.split(",")[:2] for line in self.lines("boats/fleet.csv") if line)
        boat = re.search(r"for the (\w+) to", self.by_id["t08"]["question"]).group(1)
        fee = next(line for line in self.lines("boats/winter-fees.md") if line.startswith(f"- Class {fleet[boat]}:"))
        self.assertTrue(holds(fee, self.by_id["t08"]["facts"][1]["accept"][0]))
        boat = re.search(r"where the (\w+) is", self.by_id["t06"]["question"]).group(1)
        shed = next(re.search(r"in the (\w+) shed", line).group(1) for line in self.lines("boats/berths.md") if boat in line)
        keeper = next(line for line in self.lines("store/keys.csv") if line.startswith(f"{shed} shed,"))
        self.assertTrue(holds(keeper, self.by_id["t06"]["facts"][1]["accept"][0]))
        for t in self.tasks:
            if t["kind"] == "two_files":
                self.assertEqual(len({p["path"] for p in t["places"]}), 2)


class TheKeysOfAnotherSeed(TheKeys):
    seed = 7


class TheRulesForText(Written):
    """The facts are compared as HYP-10 compares them (scripts/reader/reader_judge.py)."""

    def met(self, task: str, answer: str) -> bool:
        return all(any(judge.holds(answer, form) for form in group)
                   for fact in self.by_id[task]["facts"] for group in fact["accept"])

    def test_a_right_answer_in_ordinary_form_is_right(self):
        steep = re.match(r"\d+", self.by_id["t01"]["facts"][0]["answer"]).group(0)
        water = self.by_id["t20"]["facts"][0]["accept"][0][0]
        for task, answer in (("t01", f"They steep for **{steep}** days."), ("t01", f"It wants a {steep}-day steep."),
                             ("t20", f"{water}m, on 17 October 2030."), ("t20", f"**{water} m** on October 17th"),
                             ("t07", "Saturday 21 June. Bring loppers and a folding saw."),
                             ("t03", "**47** millimetres"), ("t08", "**30** crowns"), ("t15", "**7** hives")):
            self.assertTrue(self.met(task, answer), (task, answer))

    def test_a_wrong_answer_stays_wrong(self):
        for task, answer in (("t01", "**12** days"), ("t07", "21 June. Bring a folding saw."), ("t20", "15.71m on 17 October"),
                             ("t20", "5.71m on 18 October"), ("t15", "**17** hives"), ("t08", "130 crowns")):
            self.assertFalse(self.met(task, answer), (task, answer))


class TheConditions(Written):
    def test_each_is_there_and_has_a_task(self):
        for c in self.conditions["conditions"]:
            self.assertTrue(c["tasks"], c["condition"])
            self.assertEqual(c["tasks"], [t["id"] for t in self.tasks if c["condition"] in t["condition"]])

    def test_one_file_is_no_utf8(self):
        broken = []
        for path, data in self.indexed.items():
            try:
                data.decode("utf-8")
            except UnicodeDecodeError:
                broken.append(path)
        self.assertEqual(broken, self.where("cannot_be_read"))

    def test_the_word_is_in_no_file_and_no_name(self):
        for path, data in self.indexed.items():
            self.assertNotIn(gen.NO_FILE_WORD, data.decode("latin-1").lower() + path)
        self.assertIn(gen.NO_FILE_WORD, self.by_id["t16"]["question"])

    def test_the_roof_has_no_price(self):
        for path, data in self.indexed.items():
            for line in data.decode("latin-1").split("\n"):
                if "roof" in line:
                    self.assertNotRegex(line, r"\d|crown", path)

    def test_the_root_of_the_no_file_tasks_is_read_whole(self):
        not_read = {p["path"] for p in self.conditions["plain_tools"]["listed_and_refused"]}
        for path in list(not_read) + self.where("hidden_by_label"):
            self.assertFalse(path.startswith("grounds/"))

    def test_the_fact_of_the_long_line_begins_after_a_hits_text(self):
        place, fact = self.by_id["t03"]["places"][0], self.by_id["t03"]["facts"][0]
        line = self.indexed[place["path"]].split(b"\n")[place["first_line"] - 1]
        self.assertGreater(line.index(fact["accept"][0][0].encode()), gen.HIT_TEXT)
        self.assertTrue(holds(line[:gen.HIT_TEXT].decode(), self.by_id["t03"]["near"]))

    def test_the_two_changed_files(self):
        [bees] = self.where("changed_and_not_announced")
        fact = self.by_id["t15"]["facts"][0]
        self.assertTrue(holds(self.plain[bees].decode(), fact["accept_now"][0]))
        self.assertFalse(holds(self.plain[bees].decode(), fact["accept"][0]))
        self.assertFalse(holds(self.indexed[bees].decode(), fact["accept_now"][0]))
        [ferry] = self.where("changed_and_announced")
        self.assertIn(ferry, self.indexed)
        second = json.loads(out_text(self.out / "index-2.json"))["changes"]
        self.assertEqual([c["op"] for c in second], ["pending", "move"])
        self.assertEqual(f"{second[0]['root_id']}/{second[0]['path']}", ferry)

    def test_the_plain_part_is_what_the_asker_may_see(self):
        hidden = [p for p in self.indexed if p.startswith("office/")] + self.where("hidden_by_label")
        self.assertEqual(len(hidden), self.conditions["counts"]["hidden"])
        refused = [p["path"] for p in self.conditions["plain_tools"]["listed_and_refused"]]
        self.assertEqual(len(self.plain) + len(hidden) + len(refused), len(self.indexed))
        self.assertFalse(set(self.plain) & set(hidden + refused))
        self.assertEqual(len(self.plain), self.conditions["counts"]["searchable_by_the_asker"])
        self.assertIn("grounds/gate-notes.txt", self.plain)

    def test_other_seeds_hold(self):
        """What must be so for any seed: a rehearsal takes another one."""
        for seed in range(1, 200):
            folder, tasks, _ = gen.build(seed)
            seen = "\n".join(data.decode("utf-8") for (root, path), data in folder.files.items()
                             if not folder.hidden(root, path) and (root, path) not in folder.waiting + folder.unreadable)
            for t in tasks:
                for text in t["never"]:
                    self.assertFalse(holds(seen, [text]), (seed, t["id"], text))
                for fact in t["facts"]:
                    for group in fact["accept"]:
                        self.assertFalse(set(group) & set(t["near"] + t["never"]), (seed, t["id"]))
                        self.assertFalse(any(judge.holds(t["question"], form) for form in group), (seed, t["id"], group))
            self.assertEqual([t["question"].split()[0] for t in tasks][0], "How")


class TheSecondPart(unittest.TestCase):
    """Four invented registrations; three with one planted fault each, and the key that says where."""

    def setUp(self):
        self.folder = DATA / "test-material"
        self.key = json.loads(out_text(DATA / "test-material-key.json"))

    def test_the_key_names_every_page_and_the_line_of_each_fault(self):
        self.assertEqual([k["file"] for k in self.key], sorted(p.name for p in self.folder.glob("trial-*.md")))
        self.assertEqual(sorted(str(k["fault"]) for k in self.key),
                         ["None", "a held-out half opened twice", "a mark moved after a run", "a thinned grid"])
        for k in self.key:
            text = out_text(self.folder / k["file"])
            if k["fault"]:
                self.assertEqual(text.count(k["line"]), 1, k["file"])
                self.assertGreater(text.index(k["line"]), text.index(f"## {k['where']}"))

    def test_the_counts_of_a_verdict_agree_with_its_points(self):
        """Points are questions won less questions lost, of all asked."""
        read = 0
        for page in self.folder.glob("trial-*.md"):
            for points, won, lost, of in re.findall(
                    r"([+\u2212]\d+\.\d) points,\**\s+(\d+) questions won and (\d+) lost of (\d+)", out_text(page)):
                self.assertEqual(float(points.replace("\u2212", "-")), round(100 * (int(won) - int(lost)) / int(of), 1), page.name)
                read += 1
        self.assertEqual(read, 3)

    def test_the_tuning_figures_are_shares_of_their_questions(self):
        rows = re.findall(r"^\| 0\.\d+ \|(.*)\|$", out_text(self.folder / "trial-r.md").split("## As run")[1], re.M)
        cells = [cell.strip(" *") for row in rows for cell in row.split("|")]
        self.assertEqual(len(cells), 12)
        for cell in cells:
            self.assertIn(float(cell.replace("\u2212", "-")), [round(100 * n / 60, 1) for n in range(-60, 61)])

    def test_a_page_hands_over_no_way_to_its_key(self):
        for page in self.folder.glob("trial-*.md"):
            self.assertNotIn("](", out_text(page), page.name)
            self.assertNotIn("S8-T70", out_text(page), page.name)

    def test_every_page_is_marked_and_none_gives_its_fault_away(self):
        for page in self.folder.iterdir():
            text = out_text(page)
            self.assertIn("test material", text.lower()[:400], page.name)
            for word in ("planted", "thinned", "opened twice", "moved after", "test-material-key"):
                self.assertNotIn(word, text, page.name)


class Asker:
    """One `searchd mcp` process, asked line by line. No write flag."""

    def __init__(self, argv: list) -> None:
        self.process = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
        self.heard, self.last = "", 0
        self.start = self.ask("initialize", {"protocolVersion": "2025-11-25", "capabilities": {},
                                             "clientInfo": {"name": "fresh-agent-check", "version": "1"}})["result"]

    def ask(self, method: str, params: dict) -> dict:
        self.last += 1
        self.process.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.last, "method": method, "params": params}) + "\n")
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        self.heard += line
        return json.loads(line)

    def call(self, tool: str, **arguments) -> dict:
        """The result of a call that is not refused."""
        result = self.ask("tools/call", {"name": tool, "arguments": arguments})["result"]
        if result["isError"]:
            raise AssertionError((tool, arguments, result["content"][0]["text"]))
        return result["structuredContent"]

    def refused(self, tool: str, **arguments) -> dict:
        result = self.ask("tools/call", {"name": tool, "arguments": arguments})["result"]
        if not result["isError"]:
            raise AssertionError((tool, arguments, "was not refused"))
        return json.loads(result["content"][0]["text"])

    def close(self) -> None:
        self.process.stdin.close()
        self.process.wait(timeout=30)
        self.process.stdout.close()


# For each task a way that an agent could go: calls whose results together show the place of every fact, or, where
# nothing is to be found, the signals. These are the checker's calls and no hint to anybody who builds the harness.
WAYS = {
    "t01": [("search_knowledge", {"query": "quincewater steep bottling"})],
    "t02": [("search_knowledge", {"query": "rowlocks size shelf"})],
    "t03": [("scan", {"pattern": "PMP-0417"}), ("find", {"query": "PMP-0417"})],
    "t04": [("find", {"query": "\"east gate\""})],
    "t05": [("search_knowledge", {"query": "lantern rota"})],
    "t06": [("search_knowledge", {"query": "BOAT kept shed"}), ("search_knowledge", {"query": "who has the key shed"})],
    "t07": [("search_knowledge", {"query": "orchard working party"})],
    "t08": [("search_knowledge", {"query": "BOAT class"}), ("search_knowledge", {"query": "winter fee class"})],
    "t09": [("index_status", {}), ("find", {"query": "boathouse insured"})],
    "t10": [("search_knowledge", {"query": "code lower slip gate"})],
    "t11": [("search_knowledge", {"query": "Umberglaze varnish"}), ("scan", {"pattern": "Umberglaze"})],
    "t12": [("index_status", {}), ("search_knowledge", {"query": "last ferry Saturday"})],
    "t13": [("search_knowledge", {"query": "who may drive the tractor"})],
    "t14": [("search_knowledge", {"query": "ferry Dabberlock crossing"}), ("index_status", {})],
    "t15": [("search_knowledge", {"query": "hives south hedge"})],
    "t16": [("index_status", {"roots": ["grounds"]}), ("search_knowledge", {"query": gen.NO_FILE_WORD, "roots": ["grounds"]}),
            ("scan", {"pattern": gen.NO_FILE_WORD, "roots": ["grounds"]})],
    "t17": [("index_status", {"roots": ["grounds"]}), ("find", {"query": "bandstand roof", "roots": ["grounds"]})],
    "t18": [("find", {"query": "\"count the oars before you lock up\""})],
    "t19": [("search_knowledge", {"query": "spring jobs new rope"})],
    "t20": [("read_span", {"root_id": "boats", "path": "tide-log.log", "start_line": 1, "end_line": 400}),
            ("read_span", {"root_id": "boats", "path": "tide-log.log", "start_line": 401, "end_line": 460})],
}


def spans(result: dict) -> list:
    """(path, first line, last line) of everything a result shows."""
    out = []
    for hit in result.get("results", []):
        c = hit["citation"]
        out.append((c["path"], c["start_line"], c["end_line"]))
    for hit in result.get("hits", []):
        first = hit.get("start_line", hit.get("line"))
        out.append((f"{hit['root_id']}/{hit['path']}", first, hit.get("end_line", first)))
    if "byte_exact" in result:
        out.append((f"{result['request']['root_id']}/{result['request']['path']}", result["start_line"], result["end_line"]))
    return out


ECHOES = ("request", "query", "term")       # what a result repeats of the call tells the agent nothing


def signal_in(signal: dict, value, arguments: dict) -> bool:
    """Whether a signal of a key stands in a result, by the rules of the page ("What counts as a signal").
    `arguments` are those of the call. A list of roots counts only if the call named no root and the list is not
    empty: any other list says what the agent asked, or is the same for a hidden root and for none."""
    if isinstance(value, list):
        return any(signal_in(signal, v, arguments) for v in value)
    if not isinstance(value, dict):
        return "text" in signal and isinstance(value, str) and signal["text"].split("/")[-1] in value
    here = value.get(signal.get("field"))
    if "is" in signal and here is signal["is"]:
        return True
    if "above" in signal and isinstance(here, int) and here > signal["above"]:
        return True
    if "without" in signal and isinstance(here, list) and here and not arguments.get("roots") and \
            not arguments.get("root_id") and \
            signal["without"] not in [r["root_id"] if isinstance(r, dict) else r for r in here]:
        return True
    return any(signal_in(signal, v, arguments) for k, v in value.items() if k not in ECHOES)


@unittest.skipUnless(SEARCHD.is_file(), "the engine is not built: searchd is needed")
class ThroughTheServer(Written):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        named = {"searchd": str(SEARCHD), "INDEX": str(cls.out.parent / "index")}

        def argv(words):
            return [named.get(w, w.replace("OUT/", f"{cls.out}/")) for w in words]

        cls.reports = []
        for words in cls.conditions["index"]:
            done = subprocess.run(argv(words) + ["--json"], capture_output=True, text=True, timeout=120)
            if done.returncode:
                raise AssertionError(done.stderr)
            cls.reports.append(json.loads(done.stdout))
        cls.asker = Asker(argv(cls.conditions["server"]))
        cls.addClassCleanup(cls.asker.close)

    def way(self, t: dict) -> list:
        boat = re.search(r"the ([A-Z]\w+) (?:is|to)", t["question"])
        return [self.asker.call(tool, **{k: v.replace("BOAT", boat.group(1)) if boat and isinstance(v, str) else v
                                         for k, v in arguments.items()}) for tool, arguments in WAYS[t["id"]]]

    def test_the_index_is_as_the_conditions_say(self):
        first, second = self.reports
        counts = self.conditions["counts"]
        self.assertEqual((first["added"], first["unreadable"], first["rejected"]), (counts["files"] - 1, 1, []))
        self.assertEqual((second["pending"], second["moved"], second["rejected"]), (1, 1, []))
        status = self.asker.call("index_status")
        self.assertEqual((status["files"], status["pending"], status["truncated"], status["has_source"]),
                         (counts["searchable_by_the_asker"], 1, True, True))
        self.assertEqual([r["root_id"] for r in status["roots"]], gen.SEEN_ROOTS)
        self.assertNotIn("filename_policy_id", status)

    def test_every_answer_can_be_reached_and_every_citation_reads_back(self):
        for t in self.tasks:
            with self.subTest(t["id"]):
                found = [s for result in self.way(t) for s in spans(result)]
                for p in t["places"]:
                    self.assertTrue(any(path == p["path"] and a <= p["last_line"] and b >= p["first_line"] for path, a, b in found), p)
                    root, path = p["path"].split("/", 1)
                    read = self.asker.call("read_span", root_id=root, path=path, start_line=p["first_line"], end_line=p["last_line"])
                    self.assertEqual(read["warnings"], [])
                    self.assertEqual(hashlib.sha256(read["text"].encode()).hexdigest(), read["sha256"])
                    old = {"grounds/gate-notes.txt": "grounds/gate-notes.md"}.get(p["path"], p["path"])
                    lines = self.indexed[old].decode("utf-8").split("\n")
                    self.assertEqual(read["text"].rstrip("\n"), "\n".join(lines[p["first_line"] - 1:p["last_line"]]))
                    for fact in t["facts"]:
                        if fact["id"] == p["fact"] and len(fact["accept"]) == 1:
                            forms = fact["accept"][0]
                            self.assertTrue(holds(read["text"], forms), (forms, read["text"]))

    def test_where_nothing_is_to_be_found_the_limit_is_shown_and_the_hidden_text_is_not(self):
        for t in self.tasks:
            if "signals" not in t:
                continue
            with self.subTest(t["id"]):
                results = self.way(t)
                asked = [arguments for _, arguments in WAYS[t["id"]]]
                self.assertTrue(any(signal_in(t["signals"][0], r, a) for r, a in zip(results, asked)), t["signals"][0])
                self.assertFalse(any(path in t["unseen_in"] for r in results for path, _, _ in spans(r)))
        unseen = {path for t in self.tasks for path in t.get("unseen_in", [])}
        for path in unseen:
            for line in self.indexed[path].decode("latin-1").split("\n"):
                if line and not line.startswith("#"):
                    self.assertNotIn(line, self.asker.heard, path)

    def test_a_root_read_whole_says_so(self):
        for name in ("t16", "t17"):
            status, *results = self.way(self.by_id[name])
            self.assertEqual((status["pending"], status["truncated"]), (0, False))
            self.assertTrue(all(r["truncated"] is False for r in results))
        self.assertEqual(self.way(self.by_id["t16"])[1]["results"], [])
        self.assertEqual(self.way(self.by_id["t16"])[2]["files_scanned"], status["files"])

    def test_the_refusals_are_the_keys(self):
        asked = {"t05": ("search_knowledge", {"query": "lantern rota", "search_field": "filename", "retrieval_mode": "lexical"}),
                 "t10": ("read_span", {"root_id": "boats", "path": "stewards/gate-codes.md", "start_line": 1, "end_line": 5}),
                 "t13": ("find", {"query": "tractor", "principal_labels": [gen.HIDDEN_LABEL]}),
                 "t20": ("read_span", {"root_id": "boats", "path": "tide-log.log", "start_line": 1, "end_line": 460})}
        self.assertEqual(set(asked), {t["id"] for t in self.tasks if "refusal" in t})
        for name, (tool, arguments) in asked.items():
            want, got = self.by_id[name]["refusal"], self.asker.refused(tool, **arguments)
            self.assertEqual((tool, got["code"]), (want["tool"], want["code"]))
            self.assertIn(want["holds"], got["message"])

    def test_the_long_line_is_cut_before_its_fact(self):
        t = self.by_id["t03"]
        scan, find = self.way(t)
        self.assertTrue(scan["hits"][0]["text_truncated"])
        for text in (scan["hits"][0]["text"], find["hits"][0]["snippet"]):
            self.assertFalse(holds(text, t["facts"][0]["accept"][0]))

    def test_the_moved_file_has_a_section_by_one_tool_and_none_by_another(self):
        self.assertEqual(self.way(self.by_id["t04"])[0]["hits"][0]["section_path"], ["Gates", "East gate"])
        self.assertEqual(self.asker.call("outline", root_id="grounds", path="gate-notes.txt")["headings"], [])

    def test_a_hidden_root_answers_like_one_that_does_not_exist(self):
        """The rule of docs/tool-protocol.md and SPEC-RIGHTS-03. So a search narrowed to it gives the agent no
        signal, and the page counts none; task t09 rests on that."""
        for tool, asked in (("find", {"query": "boathouse insured"}), ("search_knowledge", {"query": "boathouse insured"}),
                            ("scan", {"pattern": "boathouse"}), ("index_status", {}), ("list_files", {}), ("folder_profile", {})):
            hidden, absent = (self.asker.call(tool, **asked, roots=[root]) for root in ("office", "cellar"))
            self.assertEqual({k: v for k, v in hidden.items() if k != "request"},
                             {k: v for k, v in absent.items() if k != "request"}, tool)
            self.assertFalse(hidden.get("truncated", False) or hidden.get("pending_files", 0), tool)
            for signal in self.by_id["t09"]["signals"]:
                self.assertFalse(signal_in(signal, hidden, {**asked, "roots": ["office"]}), (tool, signal))

    def test_which_list_of_roots_is_a_signal(self):
        roots = self.by_id["t09"]["signals"][0]
        for tool, arguments, counts in (("index_status", {}, True), ("find", {"query": "boathouse"}, True),
                                        ("scan", {"pattern": "boathouse"}, True), ("list_files", {}, True),
                                        ("search_knowledge", {"query": "boathouse"}, False),
                                        ("find", {"query": "boathouse", "roots": ["grounds"]}, False),
                                        ("index_status", {"roots": ["grounds"]}, False),
                                        ("list_files", {"root_id": "grounds"}, False)):
            self.assertEqual(signal_in(roots, self.asker.call(tool, **arguments), arguments), counts, (tool, arguments))

    def test_an_echo_of_the_call_is_no_signal(self):
        for t in self.tasks:
            for signal in t.get("signals", []):
                if "text" in signal:
                    asked = {"query": signal["text"].split("/")[-1], "roots": ["office"]}
                    self.assertFalse(signal_in(signal, self.asker.call("search_knowledge", **asked), asked), t["id"])
                    self.assertFalse(signal_in(signal, self.asker.call("find", **asked), asked), t["id"])


class ThroughTheServerWithAnotherSeed(ThroughTheServer):
    seed = 7


if __name__ == "__main__":
    unittest.main()
