"""S8-T7: the design's rules for which older generations stay, as a model that runs.

The text is `docs/vision/design/store.md`, sections 2 and 2a. There is no engine code
for it yet; this file is what step B1 is first compared with. A folder is a dictionary
of names. Every publish, import, fresh build, prune and cleanup is a sequence of single
steps, and it may die after each of them, or fail at each of them and clean up.

`DESIGNED` holds the rules as S8-T6 wrote them, `RULES` as they stand now. Each rule is a
switch of its own, so a case can show which one mends it. The third reading of
23 December 2026 found the faults; the cases carry its numbers.

Left out: two writers at once (there is a lock), and a file system that keeps a later
rename and loses an earlier one.

The suite runs a short search. The long one, two minutes and some millions of publishes:
    VISION_RETENTION_LONG=1 python3 -m unittest tests.test_vision_retention_model
"""

from __future__ import annotations

import os
import random
import unittest
from dataclasses import dataclass, replace

LONG = bool(os.environ.get("VISION_RETENTION_LONG"))
KINDS = ("documents", "lexical", "source", "names", "state")
CHANGED = {"wait": ("state",), "text": ("documents", "lexical", "source", "state"), "all": KINDS}
BAD = "cannot be read"


@dataclass(frozen=True)
class Rules:
    only_saved_tables: bool = True      # (a) no second way to count as complete
    every_writer_saves: bool = True     # (b) every replacement of MANIFEST saves it first
    fresh_keeps_nothing: bool = True    # (c)
    cleanup_by_list: bool = True        # (d) a failed publish removes what it created
    unreadable_is_gone: bool = True     # (e) one bad table does not stop removal
    # The author's additions, each found by this model or by reading today's code:
    old_form_saved_too: bool = True     # the saved copy may have today's form (after an import)
    recovery_keeps_nothing: bool = True  # an update that could not open the last generation
    no_cleanup_after_rename: bool = True  # once the renaming of MANIFEST was tried
    want_is_not_damage: bool = True     # no memory, no free handle: this prune does nothing


RULES = Rules()
DESIGNED = Rules(*[False] * 9)
RULED = Rules(*[True] * 5, *[False] * 4)       # the five rules without the author's four


def name_of(kind: str, number: int) -> str:
    return f"{kind}-{number}.hyb"


def saved(number: int) -> str:
    return name_of("manifest", number)


def number_of(name: str) -> int:
    return int(name[name.rindex("-") + 1:-4])


@dataclass(frozen=True)
class Table:
    """What a MANIFEST says: its number, its form, and for each kind a file and its bytes."""
    number: int
    form: str                                   # "table", or "old" for the form of today
    entries: tuple                              # (kind, file name, version of the bytes)
    since: int = 0                              # `table_since`, which only DESIGNED uses

    def names(self) -> set:
        return {name for _, name, _ in self.entries}


@dataclass(frozen=True)
class Op:
    """One call. `writer`: update, fresh, import (the library with tables), old_update,
    old_import (a library from before them), or an accident: unreadable, damage, lose,
    manifest."""
    writer: str
    keep: int | None = None
    change: str = "wait"
    want: bool = False                          # the prune cannot get memory to read a table


class Folder:
    def __init__(self) -> None:
        self.files: dict = {}                   # name -> Table, BAD, or (version, whole?)
        self.pointer = 0                        # INDEX-STATE.json
        self.content = dict.fromkeys(KINDS, 1)  # what the host's files give now
        self.published: dict = {}               # number -> Table: the truth
        self.owed: frozenset = frozenset()      # older generations somebody was promised
        self.excused = 0                        # a generation an accident has broken

    def copy(self) -> Folder:
        other = Folder.__new__(Folder)
        other.files, other.pointer, other.content = dict(self.files), self.pointer, dict(self.content)
        other.published, other.owed, other.excused = dict(self.published), self.owed, self.excused
        return other

    def current(self) -> Table | None:
        table = self.files.get("MANIFEST")
        return table if isinstance(table, Table) else None

    def numbered(self) -> list:
        return [name for name in self.files if name != "MANIFEST"]

    def whole(self, table: Table) -> bool:
        return all(name in self.files for name in table.names())


# ------------------------------------------------------------- the prunes --

def looks_complete(folder: Folder, number: int, since: int, rules: Rules) -> set | None:
    """The files of an older generation that counts as complete, or None."""
    table = folder.files.get(saved(number))
    if isinstance(table, Table) and table.number == number and folder.whole(table):
        return table.names() | {saved(number)}
    if not rules.only_saved_tables and number < since:
        own = {n for n in folder.numbered() if number_of(n) == number and n != saved(number)}
        if {name_of("documents", number), name_of("lexical", number)} <= own:
            return own
    return None


def prune(folder: Folder, op: Op, rules: Rules):
    now = folder.current()
    since = now.since if now.form == "table" else now.number
    stay, kept = now.names(), 0
    below = [n for n in folder.numbered() if number_of(n) < now.number]
    for number in sorted({number_of(n) for n in below}, reverse=True):
        if kept >= op.keep - 1:
            break
        if saved(number) in folder.files:
            if op.want and rules.want_is_not_damage:
                return
            if op.want or folder.files[saved(number)] == BAD:
                if rules.unreadable_is_gone:
                    continue
                return                          # as designed: "nothing is removed this time"
        files = looks_complete(folder, number, since, rules)
        if files is not None:
            stay, kept = stay | files, kept + 1
    for name in sorted((n for n in below if n not in stay), key=lambda n: (not n.startswith("manifest-"), n)):
        yield "remove", name


def prune_of_today(folder: Folder, op: Op):
    """`lifecycle.pruneSupersededWithSource`: documents and lexical there, and nothing else asked."""
    now = folder.current()
    known = sorted(n for n in folder.numbered()
                   if number_of(n) < now.number and not n.startswith("manifest-") and n not in now.names())
    complete = sorted((number_of(n) for n in known if n.startswith("documents-")
                       and name_of("lexical", number_of(n)) in folder.files), reverse=True)[:op.keep - 1]
    for name in known:
        if number_of(name) not in complete:
            yield "remove", name


# ------------------------------------------------------------ the writers --

def refuses(folder: Folder, op: Op) -> bool:
    """Writers that read the present MANIFEST and stop there, by the code of today."""
    held = folder.files.get("MANIFEST")
    if op.writer in ("import", "old_import"):
        return False                            # what cannot be decoded counts as absent
    if held == BAD or op.writer == "old_update" and isinstance(held, Table) and held.form == "table":
        return True
    if op.writer in ("update", "old_update") and isinstance(held, Table) and folder.whole(held):
        return any(not folder.files[n][1] for n in held.names())    # the checksum of the last generation
    return False


def next_number(folder: Folder, op: Op) -> int:
    old = op.writer.startswith("old_")
    numbers = [number_of(n) for n in folder.numbered()
               if not old or n.startswith(("documents-", "lexical-", "names-", "state-"))]
    now = folder.current()
    if now and not (old and now.form == "table"):
        numbers.append(now.number)
    return max([*numbers, folder.pointer, 0]) + 1


def publish(folder: Folder, op: Op, rules: Rules):
    """The steps of one publish. What it yields is done before it goes on."""
    old, last = op.writer.startswith("old_"), folder.current()
    number = next_number(folder, op)
    lost = last is not None and not folder.whole(last)
    keeps = last is not None and last.form == "table" and (
        op.writer == "update" and not (lost and rules.recovery_keeps_nothing)
        or op.writer == "fresh" and not rules.fresh_keeps_nothing)
    before = {kind: (name, version) for kind, name, version in last.entries} if keeps else {}
    entries = []
    for kind in KINDS:
        version = folder.content[kind]
        if kind in before and before[kind][1] == version:
            entries.append((kind, before[kind][0], version))
            continue
        entries.append((kind, name_of(kind, number), version))
        yield "write", name_of(kind, number), (version, True)
    if not old and last is not None:
        if rules.every_writer_saves:
            save = last.form == "table" or rules.old_form_saved_too
        else:
            save = op.writer in ("update", "fresh") and last.form == "table" and op.keep != 1
        if save and folder.files.get(saved(last.number)) != last:
            yield "write", saved(last.number), last
    yield "check", [name for _, name, _ in entries]
    form = "old" if old or op.writer == "import" else "table"
    since = last.since if last and last.form == "table" else number
    yield "manifest", Table(number, form, tuple(entries), since if form == "table" else 0)
    if op.keep is not None:
        yield from prune_of_today(folder, op) if old else prune(folder, op, rules)
    if op.writer in ("update", "fresh", "old_update"):
        yield "pointer", number


def replaced(folder: Folder, op: Op, table: Table) -> None:
    """MANIFEST is renamed: what is owed to readers from now on."""
    last = folder.current()
    folder.files["MANIFEST"] = table
    folder.published[table.number] = table
    if op.writer.startswith("old_"):
        return                                  # it promises nothing about files kept across generations
    owed = set(folder.owed)
    if last is None:                            # MANIFEST cannot be read: no one knows its number
        owed |= whole_by_table(folder)
    elif folder.whole(last):
        owed.add(last.number)
    if op.keep is not None:
        owed = set(sorted(owed, reverse=True)[:op.keep - 1])
    folder.owed = frozenset(owed)


def clean_up(folder: Folder, created: list, table_names: list, rules: Rules, dies: int | None) -> None:
    """After a failed publish. `table_names`: what today's code goes by."""
    names = created if rules.cleanup_by_list else table_names
    for n, name in enumerate(names):
        if n == dies:
            return
        folder.files.pop(name, None)


def run(folder: Folder, op: Op, rules: Rules, end: tuple = ("ends",)) -> str:
    """`end`: ("ends",); ("dies", n) after n steps; ("fails", n, m) at step n, its cleanup dying
    after m removals (None: it ends); ("unsure",): MANIFEST is renamed, and the call says it was
    not; ("stuck", n): the removal at step n fails. Says what became of it."""
    accident = {"unreadable": _unreadable, "damage": _damage, "lose": _lose, "manifest": _manifest}
    if op.writer in accident:
        accident[op.writer](folder)
        return "accident"
    if refuses(folder, op):
        return "refused"
    if op.writer.startswith("old_") or op.writer in ("import", "fresh"):
        changed = ("state",)
    else:
        changed = CHANGED[op.change]
    for kind in changed:
        folder.content[kind] += 1
    number, created, seen = next_number(folder, op), [], 0
    prev = folder.current()
    keeps_now = prev.names() if prev else set()
    for step in publish(folder, op, rules):
        what = step[0]
        if end == ("dies", seen):
            break
        failed = end[0] == "fails" and end[1] == seen and what in ("write", "check", "manifest")
        if what == "check" and any(name not in folder.files for name in step[1]):
            failed = True
        unsure = end[0] == "unsure" and what == "manifest"
        if unsure:
            replaced(folder, op, step[1])
        if failed or unsure:
            if not (unsure and rules.no_cleanup_after_rename):
                # Today: every section the new MANIFEST names, kept ones too.
                names = [name_of(kind, number) if name_of(kind, number) in created else name
                         for kind in KINDS for name in sorted(keeps_now) if name.startswith(kind)]
                clean_up(folder, created, names, rules, end[2] if end[0] == "fails" and len(end) > 2 else None)
            return "failed"
        if what == "write":
            folder.files[step[1]] = step[2]
            created.append(step[1])
        elif what == "manifest":
            replaced(folder, op, step[1])
        elif what == "remove":
            if end != ("stuck", seen):
                del folder.files[step[1]]
        elif what == "pointer":
            folder.pointer = step[1]
        seen += 1
    else:
        if op.writer.startswith("old_"):
            _after_old(folder)
        return "ended"
    if op.writer.startswith("old_"):
        _after_old(folder)
    return "died"


def _after_old(folder: Folder) -> None:
    """An older library's prune may have taken files of a generation it knows nothing of. And
    it may replace one whose table a dead write of ours had saved already."""
    folder.owed = frozenset(whole_by_table(folder))


def whole_by_table(folder: Folder) -> set:
    now = folder.current()
    return {t.number for name, t in folder.files.items() if name.startswith("manifest-") and isinstance(t, Table)
            and (now is None or t.number < now.number) and folder.whole(t)}


# ----------------------------------------------------------- the accidents --

def _unreadable(folder: Folder) -> None:
    """The newest saved table lies on a bad sector."""
    tables = [n for n in folder.numbered() if n.startswith("manifest-") and folder.files[n] != BAD]
    if tables:
        name = max(tables, key=number_of)
        folder.files[name] = BAD
        folder.owed -= {number_of(name)}


def _damage(folder: Folder) -> None:
    """One byte in the body of the present documents file; length and header stay right."""
    now = folder.current()
    if now and (name := now.entries[0][1]) in folder.files:
        folder.files[name] = (folder.files[name][0], False)


def _lose(folder: Folder) -> None:
    now = folder.current()
    if now and (name := now.entries[0][1]) in folder.files:
        del folder.files[name]
        folder.excused = now.number
        folder.owed = frozenset(n for n in folder.owed if name not in folder.published[n].names())


def _manifest(folder: Folder) -> None:
    if "MANIFEST" in folder.files:
        folder.files["MANIFEST"] = BAD


# -------------------------------------------------------------- the checks --

def faults(folder: Folder, op: Op, end: tuple, outcome: str, rules: Rules) -> set:
    found, now = set(), folder.current()
    if op.writer in ("update", "fresh", "import") and end == ("ends",) and outcome == "failed":
        found.add("a write that can never succeed")
    if now is None:
        return found
    if now.number != folder.excused and not folder.whole(now):
        found.add("the current generation lacks a file")
    if outcome == "ended" and op.writer in ("fresh", "import") \
            and any(not folder.files[n][1] for n in now.names() if n in folder.files):
        found.add("a rebuild names a damaged file")
    for number in folder.owed:
        if number < now.number and not folder.whole(folder.published[number]):
            found.add("a promised generation lacks a file")
        elif number < now.number and not isinstance(folder.files.get(saved(number)), Table) \
                and rules.only_saved_tables:
            found.add("a promised generation has no table")
    since = now.since if now.form == "table" else now.number
    below = [n for n in folder.numbered() if number_of(n) < now.number]
    named = now.names()
    for number in sorted({number_of(n) for n in below}, reverse=True):
        files = looks_complete(folder, number, since, rules)
        if files is None:
            continue
        if number not in folder.published:
            found.add("complete by the rule, and never published")
        elif not folder.published[number].names() <= files:
            found.add("complete by the rule, and lacks a file")
    if outcome == "ended" and end == ("ends",) and op.keep is not None and not op.want \
            and op.writer in ("update", "fresh", "import"):
        kept = 0
        for number in sorted({number_of(n) for n in below}, reverse=True):
            if kept < op.keep - 1 and (files := looks_complete(folder, number, since, rules)) is not None:
                named, kept = named | files, kept + 1
        if set(below) - named:
            found.add("files nobody names are still there after a prune")
    return found


def ends_of(folder: Folder, op: Op, rules: Rules) -> list:
    """Every way this call can end from here."""
    if op.writer in ("unreadable", "damage", "lose", "manifest") or refuses(folder, op):
        return [("ends",)]
    trial, steps = folder.copy(), []
    for kind in CHANGED[op.change] if op.writer == "update" else ("state",):
        trial.content[kind] += 1
    for step in publish(trial, op, rules):
        steps.append(step[0])
        if step[0] == "check" and any(name not in trial.files for name in step[1]):
            break
        if step[0] == "write":
            trial.files[step[1]] = step[2]
        elif step[0] == "manifest":
            trial.files["MANIFEST"] = step[1]
        elif step[0] == "remove":
            del trial.files[step[1]]
    out = [("ends",)] + [("dies", n) for n in range(len(steps))]
    if op.writer.startswith("old_"):
        return out                              # its own failures are today's, and tested today
    for n, what in enumerate(steps):
        if what in ("write", "check", "manifest"):
            out += [("fails", n, None)] + ([("fails", n, 1)] if n > 1 else [])
        if what == "manifest":
            out.append(("unsure",))
        if what == "remove":
            out.append(("stuck", n))
    return out


class Search:
    """Runs sequences, and holds the shortest that shows each fault."""

    def __init__(self, rules: Rules) -> None:
        self.rules, self.found, self.publishes, self.sequences = rules, {}, 0, 0

    def step(self, folder: Folder, op: Op, end: tuple, history: tuple) -> tuple:
        outcome = run(folder, op, self.rules, end)
        self.publishes += outcome in ("ended", "died", "failed")
        history += ((op, end),)
        for fault in faults(folder, op, end, outcome, self.rules):
            if fault not in self.found or len(history) < len(self.found[fault]):
                self.found[fault] = history
        return history

    def every(self, ops: list, depth: int, folder: Folder | None = None, history: tuple = ()) -> None:
        folder = folder or Folder()
        for op in ops:
            for end in ends_of(folder, op, self.rules):
                child = folder.copy()
                longer = self.step(child, op, end, history)
                self.sequences += 1
                if depth > 1:
                    self.every(ops, depth - 1, child, longer)

    def walks(self, count: int, length: int, seed: int, writers: tuple, keeps: tuple = (1, 2, 3, 20, None)) -> None:
        rng = random.Random(seed)
        for _ in range(count):
            folder, history = Folder(), ()
            keep = rng.choice(keeps)
            for _ in range(length):
                if rng.random() < 0.2:          # most hosts say one number for ever
                    keep = rng.choice(keeps)
                op = Op(rng.choice(writers), keep, rng.choice(("wait", "wait", "wait", "text", "all")), rng.random() < 0.03)
                end = rng.choice(ends_of(folder, op, self.rules)) if rng.random() < 0.3 else ("ends",)
                history = self.step(folder, op, end, history)
            self.sequences += 1


def play(rules: Rules, *calls) -> tuple:
    """A sequence by hand. Each call: an Op, or (Op, end). Gives the folder and all faults seen."""
    folder, seen = Folder(), set()
    for call in calls:
        op, end = call if isinstance(call, tuple) else (call, ("ends",))
        seen |= faults(folder, op, end, run(folder, op, rules, end), rules)
    return folder, seen


def update(keep=None, change="wait", **more) -> Op:
    return Op("update", keep, change, **more)


WRITERS = ("update",) * 8 + ("fresh", "import")
ACCIDENTS = ("unreadable", "damage", "lose", "manifest")
OLDER = ("old_update", "old_import")


class TestReadersFaults(unittest.TestCase):
    """What the third reading found: each fails on the design as it was, and passes now."""

    def mended(self, fault: str, *calls) -> Folder:
        _, before = play(DESIGNED, *calls)
        self.assertIn(fault, before, "the case no longer shows the fault it was written for")
        folder, now = play(RULES, *calls)
        self.assertEqual(set(), now)
        return folder

    def test_1a_a_killed_write_of_the_older_library_then_the_upgrade(self) -> None:
        folder = self.mended("complete by the rule, and never published",
                             Op("old_update", 2), (Op("old_update", 2), ("dies", 2)), update(2))
        self.assertEqual(frozenset({1}), folder.owed)
        _, before = play(DESIGNED, Op("old_update", 2), (Op("old_update", 2), ("dies", 2)), update(2))
        self.assertIn("a promised generation lacks a file", before)

    def test_1b_an_import_sets_the_mark_anew_above_generations_that_share_files(self) -> None:
        self.mended("complete by the rule, and lacks a file",
                    update(2), update(2, "text"), update(2), update(2), Op("import"), update(), update(20))

    def test_1c_a_killed_write_below_a_mark_set_anew(self) -> None:
        self.mended("complete by the rule, and never published",
                    update(20), (update(20, "text"), ("dies", 2)), Op("import", 20), update(20))

    def test_2_an_import_saves_what_it_replaces(self) -> None:
        folder = self.mended("a promised generation lacks a file", update(2), update(2), Op("import", 2))
        self.assertEqual(frozenset({2}), folder.owed)

    def test_3_a_fresh_build_names_no_damaged_file(self) -> None:
        self.mended("a rebuild names a damaged file", update(2), Op("damage"), Op("fresh", 2))

    def test_4_a_failed_publish_leaves_the_current_files_alone(self) -> None:
        folder = self.mended("the current generation lacks a file", update(2), (update(2), ("fails", 0, None)))
        self.assertEqual(1, folder.current().number)

    def test_5_one_table_that_cannot_be_read_does_not_stop_removal(self) -> None:
        calls = [update(3), update(3), update(3), Op("unreadable"), *[update(3)] * 4]
        folder = self.mended("files nobody names are still there after a prune", *calls)
        self.assertNotIn(BAD, folder.files.values())
        stuck, _ = play(DESIGNED, *calls[:4], update(20), *[update(20)] * 6)
        self.assertIn(BAD, stuck.files.values(), "as designed the bad table lies there for ever")

    def test_6_a_file_that_a_sync_service_has_not_brought_yet(self) -> None:
        """**Not mended, and said so**: F-105, VQ-304. No rule here can tell late from lost."""
        for rules in (DESIGNED, RULES):
            lost = 0
            here, _ = play(rules, update(2), update(2, "text"), update(2))
            table = here.files[saved(2)]
            late = sorted((table.names() | {saved(2)}) - here.current().names())
            for name in late:
                other = here.copy()
                del other.files[name]
                run(other, update(2), rules)
                lost += not all(n in other.files or n == name for n in late)
            self.assertEqual((2, 2), (len(late), lost))
            self.assertTrue(other.whole(other.current()), "the current generation is never touched")

    def test_7_the_size_of_a_saved_table(self) -> None:
        def size(skipped: int) -> int:          # store.md, "What it costs"
            return 64 + 7 * 64 + 167 + 502 + 100 * skipped
        self.assertEqual(1_181, size(0))
        self.assertEqual(1_001_181, size(10_000))
        self.assertEqual(19_022_439, 19 * size(10_000))


class TestAuthorsAdditions(unittest.TestCase):
    """The five rules as ruled still leave four gaps. Each case fails without its own switch."""

    def needs(self, switch: str, fault: str, *calls) -> None:
        self.assertIn(fault, play(replace(RULES, **{switch: False}), *calls)[1])
        self.assertEqual(set(), play(RULES, *calls)[1])

    def test_the_saved_copy_may_have_the_form_of_today(self) -> None:
        self.needs("old_form_saved_too", "a promised generation lacks a file", Op("import", 2), update(2))

    def test_an_update_that_lost_a_file_keeps_none(self) -> None:
        self.needs("recovery_keeps_nothing", "a write that can never succeed", update(2), Op("lose"), update(2))

    def test_no_cleanup_once_the_renaming_was_tried(self) -> None:
        self.needs("no_cleanup_after_rename", "the current generation lacks a file",
                   update(2), (update(2), ("unsure",)))

    def test_want_of_memory_is_not_a_damaged_table(self) -> None:
        self.needs("want_is_not_damage", "a promised generation lacks a file",
                   update(3), update(3, "text"), update(3, want=True))


class TestOtherCases(unittest.TestCase):
    def test_a_reader_on_an_old_generation(self) -> None:
        """It has read MANIFEST and opened nothing. Nineteen more publishes, and it still can."""
        folder, _ = play(RULES, update(20), update(20, "text"))
        held = folder.current()
        for n in range(19):
            self.assertTrue(folder.whole(held), n)
            run(folder, update(20), RULES)
        self.assertTrue(folder.whole(held))
        run(folder, update(20), RULES)
        self.assertFalse(folder.files.get(saved(held.number)))
        self.assertIn(held.entries[0][1], folder.files, "the current one still uses its documents")

    def test_thirty_generations_share_one_file(self) -> None:
        for keep in (1, 2, 3, 20, None):
            folder, seen = play(RULES, *[update(keep)] * 30)
            self.assertEqual(set(), seen)
            self.assertIn(name_of("documents", 1), folder.files)
            stay = 29 if keep is None else keep - 1
            self.assertEqual(stay, sum(n.startswith("manifest-") for n in folder.files))
            self.assertEqual(4 + 1 + 2 * stay + 1, len(folder.files))

    def test_at_the_upgrade_only_the_generation_replaced_stays(self) -> None:
        folder, seen = play(RULES, Op("old_update", 3), Op("old_update", 3), Op("old_update", 3), update(3))
        self.assertEqual(set(), seen)
        self.assertEqual({3, 4}, {number_of(n) for n in folder.numbered()})

    def test_a_folder_an_older_library_imports_into(self) -> None:
        folder, seen = play(RULES, update(3), update(3), update(3), Op("old_import", 2), update(3))
        self.assertEqual(set(), seen)
        self.assertEqual(frozenset({1, 4}), folder.owed, "2 lost its state file; 3 was replaced, and nobody saved it")

    def test_two_prunes_clear_what_a_dead_or_failed_write_left(self) -> None:
        for writer in ("update", "fresh", "import"):
            start, _ = play(RULES, update(3), update(3, "text"), update(3))
            for end in ends_of(start, Op(writer, 2), RULES):
                folder = start.copy()
                run(folder, Op(writer, 2), RULES, end)
                run(folder, update(2), RULES)
                run(folder, update(2), RULES)
                needed = folder.current().names() | {saved(max(folder.owed))} | folder.published[max(folder.owed)].names()
                self.assertEqual(needed, set(folder.numbered()), (writer, end))


class TestManySequences(unittest.TestCase):
    def nothing(self, search: Search) -> None:
        self.assertEqual({}, search.found, f"{search.publishes} publishes")

    def test_every_short_sequence(self) -> None:
        search = Search(RULES)
        search.every([update(k, c) for k in (1, 2, None) for c in ("wait", "text")] + [Op("import", 2)], 2)
        search.every([Op(w, 2) for w in ("update", "fresh", "import", *OLDER, *ACCIDENTS)], 2)
        self.nothing(search)
        self.assertGreater(search.publishes, 10_000)

    def test_random_sequences(self) -> None:
        for n, writers in enumerate((("update",), WRITERS, WRITERS + ACCIDENTS, WRITERS + OLDER, WRITERS + OLDER + ACCIDENTS)):
            search = Search(RULES)
            search.walks(80, 30, 100 + n, writers)
            self.nothing(search)

    def test_the_search_finds_the_faults_of_the_design_as_it_was(self) -> None:
        """A search that finds nothing is worth something only if it could have found something."""
        search = Search(DESIGNED)
        search.walks(100, 25, 1, WRITERS + OLDER + ACCIDENTS)
        self.assertEqual({
            "a promised generation lacks a file", "a rebuild names a damaged file",
            "a write that can never succeed", "complete by the rule, and lacks a file",
            "complete by the rule, and never published", "files nobody names are still there after a prune",
            "the current generation lacks a file"}, set(search.found))

    @unittest.skipUnless(LONG, "two minutes; VISION_RETENTION_LONG=1 runs it")
    def test_long(self) -> None:
        for label, rules in (("as designed", DESIGNED), ("the five rules alone", RULED), ("now", RULES)):
            total = Search(rules)
            total.every([Op(w, k) for w in ("update", "import") for k in (2, None)] + [update(20, "text")], 3)
            total.every([Op(w, 2) for w in ("update", "fresh", "import", *OLDER, *ACCIDENTS)], 3)
            for n, writers in enumerate((("update",), WRITERS, WRITERS + ACCIDENTS, WRITERS + OLDER,
                                         WRITERS + OLDER + ACCIDENTS)):
                total.walks(2_000, 30, n, writers)
            print(f"\n{label}: {total.sequences} sequences, {total.publishes} publishes")
            for fault, history in total.found.items():
                print("  ", fault, "<-", "; ".join(f"{o.writer} {o.change} keep={o.keep}{' want' * o.want} {e}" for o, e in history))
            if rules is RULES:
                self.nothing(total)


if __name__ == "__main__":
    unittest.main()
