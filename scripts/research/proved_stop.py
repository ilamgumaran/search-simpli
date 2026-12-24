#!/usr/bin/env python3
"""What does a stop that is proved cost, over many parts of which some are dear to ask?

Step 5a of HYP-5 (docs/vision/research-track/hyp-5-a-stop-that-is-proved.md), on
invented worlds. Outcomes: none < found (a passage holds all the words asked) <
warned (and its file holds the warning word); the goal none < found runs beside
it. A part's bound comes from its dictionary (exact), its card (1 % false alarms,
no false "no") or, with neither, is the top. A part that is away costs its price
and returns nothing. Cost is postings, the price of each part asked and one unit
for each word looked up in a card or a dictionary: a count, never a time. A wrong
outcome with true bounds ends the run with status 1. All figures are counts on
invented data, not measurements of the engine. Left out: time, titles, real text,
ranked lists, vocabularies. The grid sets no budget and hides no file.
"""

from __future__ import annotations

import argparse
import bisect
import itertools
import math
import random
import time

NONE, FOUND, WARNED = 0, 1, 2
NAMES = ("none", "found", "warned")
GOALS = {"warned": WARNED, "found": FOUND}
ALARM, CARD_BITS, ASSUMED_WORDS = 0.01, 9.6, 10000
SEEDS = (1, 2, 3)
WORKLOADS, DEAR = 1000, 100000
INSIDE_FILES, BLOCK = 10000, 128
SUBSET_LIMIT = 8
PLAIN = ("plain-all", "plain-turn")
RUNS = (("fixed order", "fixed", 1), ("plain, all at once", "plain-all", 1),
        ("plain, in turn", "plain-turn", 1), ("cheapest first", "cheapest", 1),
        ("greedy", "greedy", 1), ("highest first", "highest", 1),
        ("plain, four at a time", "plain-turn", 4), ("highest, four at a time", "highest", 4))

class Part:
    """ends[f]: passages in files 0..f; words: for each asked word the sorted passages
    with it; warn: the sorted files with the warning word. `alarm`: words a card says
    "may hold" without reason; `lies` (planted faults): words it denies whatever is
    held; `hidden`: the files the asker may not see."""

    def __init__(self, ends, words, warn, price=0, kind="card", away=False, alarm=(), lies=(),
                 hidden=(), seq=1, card_seq=1):
        self.ends, self.words, self.warn = ends, words, warn
        self.price, self.kind, self.away = price, kind, away
        self.alarm, self.lies, self.hidden = set(alarm), set(lies), set(hidden)
        self.seq, self.card_seq = seq, card_seq
        self._seen, self._read = None, {}

    def file_of(self, passage):
        return bisect.bisect_right(self.ends, passage)

    def seen(self):
        """(words, warn) as this asker may see them; hidden files are not there."""
        if self._seen is None:
            self._seen = ([[p for p in held if self.file_of(p) not in self.hidden] for held in self.words],
                          [f for f in self.warn if f not in self.hidden]) if self.hidden else (self.words, self.warn)
        return self._seen

    def holds(self, j):
        """Does the part hold word j (j == number of asked words: the warning word)?"""
        words, warn = self.seen()
        return bool(warn) if j == len(words) else bool(words[j])

    def says(self, j):
        """What the dictionary or card says of word j."""
        return j not in self.lies and (self.holds(j) or j in self.alarm)

    def read(self, goal):
        """(outcome, postings, passage of the witness or None) by walking the lists."""
        got = self._read.get(goal)
        if got is None:
            words, warn = self.seen()
            postings = sum(map(len, words)) + (len(warn) if goal == WARNED else 0)
            common = words[0]
            for other in words[1:]:
                common = [p for p in common if (at := bisect.bisect_left(other, p)) < len(other) and other[at] == p]
            outcome, witness = (FOUND, common[0]) if common else (NONE, None)
            hit = next((p for p in common if self.file_of(p) in set(warn)), None) if goal == WARNED else None
            if hit is not None:
                outcome, witness = WARNED, hit
            got = self._read[goal] = (outcome, postings, witness)
        return got

class World:
    def __init__(self, parts, k=2, sealed=True, scope=None):
        self.parts, self.k, self.sealed = parts, k, sealed
        self.scope = list(range(len(parts))) if scope is None else list(scope)

class Result:
    """One run: parts asked, read, excluded, left (could still matter); witness; counts."""

    def __init__(self):
        self.outcome, self.decided, self.refused, self.ended = NONE, False, False, False
        self.asked, self.read, self.excluded, self.left, self.lied = [], [], [], [], []
        self.witness = None
        self.postings = self.price = self.checks = self.steps = self.rounds = 0
        self.over_budget = self.outside_scope = 0

    @property
    def cost(self):
        return self.postings + self.price + self.checks

    def view(self):
        """Everything a caller can see of the run, for comparing two worlds byte for byte."""
        return repr((self.outcome, self.decided, self.asked, self.read, self.excluded, self.left, self.witness,
                     self.postings, self.price, self.checks, self.steps, self.rounds, self.lied))

def trusted(part, number, distrust):
    return part.kind != "none" and part.card_seq == part.seq and number not in distrust

def bound_of(world, number, goal, distrust, result):
    """The highest outcome part `number` could still have; each word looked up is counted."""
    part = world.parts[number]
    if not trusted(part, number, distrust):
        return goal
    for j in range(world.k):
        result.checks += 1
        if not part.says(j):
            return NONE
    if goal != WARNED:
        return FOUND
    result.checks += 1
    return WARNED if part.says(world.k) else FOUND

def ask(world, number, goal, result, distrust):
    """Ask one part. Its price is paid even if it is away, and then nothing comes back."""
    part = world.parts[number]
    result.asked.append(number)
    result.price += part.price
    result.outside_scope += number not in world.scope
    if part.away:
        return
    outcome, postings, passage = part.read(goal)
    result.postings += postings
    result.read.append(number)
    if part.kind != "none" and part.card_seq == part.seq:
        if any(part.holds(j) and not part.says(j) for j in range(world.k + (goal == WARNED))):
            result.lied.append(number)
            distrust.add(number)
    if outcome > result.outcome:
        result.outcome = outcome
        result.witness = (number, passage, part.seq)

def queue_of(world, way, goal, result, distrust):
    """(bounds, order of asking). Plain skips by the asked words only and keeps no bounds."""
    parts = world.parts
    look_for = FOUND if way in PLAIN else goal
    bounds = {n: bound_of(world, n, look_for, distrust, result) for n in world.scope}
    result.excluded = [n for n in world.scope if bounds[n] == NONE]
    if way in PLAIN:
        queue = [n for n in world.scope if bounds[n] != NONE]
        return {}, sorted(queue, key=lambda n: (parts[n].price, n)) if way == "plain-turn" else queue
    gain = {}
    if way == "greedy":                   # the words the part could add; all of them if nothing is known
        words = world.k + (goal == WARNED)
        gain = {n: sum(parts[n].says(j) for j in range(words)) if trusted(parts[n], n, distrust) else words
                for n in bounds}
    keys = {"fixed": lambda n: n, "cheapest": lambda n: (parts[n].price, n),
            "highest": lambda n: (-bounds[n], parts[n].price, n),
            "greedy": lambda n: (-gain[n] / (parts[n].price + 1), n)}
    return bounds, sorted(bounds, key=keys[way])

def run(world, goal_name, way, width=1, budget=None, distrust=None, revoke_after=None):
    """One way over one world. `budget`: parts that may be asked; `distrust`: parts whose
    card a read showed false, kept by the caller; `revoke_after`: rights then end."""
    result = Result()
    if goal_name not in GOALS:
        result.refused = True             # "all passages on this subject" cannot be proved
        return result
    goal = GOALS[goal_name]
    distrust = set() if distrust is None else distrust
    plain = way in PLAIN
    bounds, queue = queue_of(world, way, goal, result, distrust)
    if way == "plain-all":
        width = max(1, len(queue))
    at = 0
    while True:
        if revoke_after is not None and len(result.asked) >= revoke_after:
            stop = Result()
            stop.ended, stop.outcome = True, None     # nothing read before is shown
            return stop
        if plain:
            result.steps += 1
            if result.outcome == goal and way == "plain-turn":
                break
            batch = queue[at:at + width]
            at += len(batch)
        else:
            unread = [bounds[n] for n in bounds if n not in result.read]
            result.steps += 1 + len(unread)
            may = max(unread, default=NONE)
            if result.outcome >= may and (world.sealed or result.outcome == goal):
                break
            batch = [n for n in queue if n not in result.asked and bounds[n] > result.outcome][:width]
        if budget is not None:
            batch = batch[:max(0, budget - len(result.asked))]
        if not batch:
            break
        result.rounds += 1
        for n in batch:
            ask(world, n, goal, result, distrust)
    result.over_budget += budget is not None and len(result.asked) > budget
    rest = [n for n in (queue if plain else bounds)
            if n not in result.read and (plain or bounds[n] > result.outcome)]
    result.decided = result.outcome == goal or (world.sealed and not rest)
    result.left = [] if result.decided else rest
    return result

def oracle(world, goal_name):
    """Truth, by the definition: every part, every visible file, every passage with all words."""
    best = NONE
    for n in world.scope:
        part = world.parts[n]
        holding = set(part.words[0]).intersection(*part.words[1:])
        for f, (start, end) in enumerate(zip([0, *part.ends], part.ends) if holding else ()):
            if f not in part.hidden and any(p in holding for p in range(start, end)):
                best = max(best, WARNED if goal_name == "warned" and f in part.warn else FOUND)
    return best

def known(world, goal_name):
    """(goal, words looked up, the bound of each part in scope) for the floor."""
    goal, look = GOALS[goal_name], Result()
    bounds = {n: bound_of(world, n, goal, (), look) for n in world.scope}
    return goal, look.checks, bounds

def floor(world, goal_name, truth):
    """The cheapest possible proof by formula: (cost, parts asked) or None."""
    goal, cost, bounds = known(world, goal_name)
    must = [n for n in world.scope if bounds[n] > truth]
    if (not world.sealed and truth != goal) or any(world.parts[n].away for n in must):
        return None
    reads = [world.parts[n].read(goal) for n in must]
    cost += sum(world.parts[n].price for n in must) + sum(postings for _, postings, _ in reads)
    if truth > NONE and truth not in [outcome for outcome, _, _ in reads]:
        witnesses = [(world.parts[n].price + world.parts[n].read(goal)[1], n) for n in world.scope
                     if not world.parts[n].away and n not in must and bounds[n] >= truth
                     and world.parts[n].read(goal)[0] == truth]
        if not witnesses:
            return None
        least, n = min(witnesses)
        cost += least
        must.append(n)
    return cost, sorted(must)

def subset_floor(world, goal_name):
    """The cheapest proof by looking at every subset of reads; the cost or None."""
    goal, checks, bounds = known(world, goal_name)
    reads = {n: world.parts[n].read(goal) for n in world.scope if not world.parts[n].away}
    costs = []
    for chosen in itertools.chain.from_iterable(itertools.combinations(reads, i) for i in range(len(reads) + 1)):
        have = max((reads[n][0] for n in chosen), default=NONE)
        may = max((bounds[n] for n in world.scope if n not in chosen), default=NONE)
        if have >= may and (world.sealed or have == goal):
            costs.append(checks + sum(world.parts[n].price + reads[n][1] for n in chosen))
    return min(costs, default=None)

def positions(r, n, p):
    """The passages (or files) of 0..n-1 that a chance p picks, by geometric gaps."""
    lq = math.log(1.0 - p)
    out, i = [], int(math.log(1.0 - r.random()) / lq)
    while i < n:
        out.append(i)
        i += 1 + int(math.log(1.0 - r.random()) / lq)
    return out

def draw_words(r, ends, k, p, together):
    """Where the k asked words stand in one part of `ends[-1]` passages."""
    words = [positions(r, ends[-1], p) for _ in range(k)]
    if together == "often":               # where the first stands, each other with 0.9
        first = set(words[0])
        for j in range(1, k):
            held = {x for x in words[j] if x not in first}
            held.update(x for x in words[0] if r.random() < 0.9)
            words[j] = sorted(held)
    elif together == "never":             # one word a passage; then the others go into the first's files
        owner = {}
        for j, x in ((j, x) for j in range(k) for x in words[j]):
            owner.setdefault(x, []).append(j)
        taken = {x: (js[0] if len(js) == 1 else js[r.randrange(len(js))]) for x, js in owner.items()}
        for f in sorted({bisect.bisect_right(ends, x) for x, j in taken.items() if j == 0}):
            start = ends[f - 1] if f else 0
            for j in range(1, k):
                if any(taken.get(x) == j for x in range(start, ends[f])):
                    continue
                free = [x for x in range(start, ends[f]) if x not in taken]
                if free and r.random() < 0.9:
                    taken[free[r.randrange(len(free))]] = j
        words = [sorted(x for x in taken if taken[x] == j) for j in range(k)]
    return words

def draw_ends(r, files):
    return list(itertools.accumulate(int(r.random() * 6) + 1 for _ in range(files)))

def make_world(r, cell):
    parts, k = [], cell["k"]
    for _ in range(cell["parts"]):
        files = 1 + int(r.random() * 40)
        ends = draw_ends(r, files)
        words = draw_words(r, ends, k, cell["p"], cell["together"])
        warn = positions(r, files, cell["warning"])
        price = int(cell["price"] * 10 ** r.random()) if cell["price"] else 0
        kind = "dict" if cell["bounds"] == "dict" else "card"
        if cell["bounds"] == "eighth" and r.random() < 0.125:
            kind = "none"
        part = Part(ends, words, warn, price, kind, cell["away"] > 0 and r.random() < cell["away"])
        if kind == "card":
            part.alarm = {j for j in range(k + 1) if r.random() < ALARM and not part.holds(j)}
        parts.append(part)
    return World(parts, k)

def make_cell(parts=16, price=DEAR, bounds="card", together="chance", k=2, p=0.01, warning=0.2, away=0.0):
    return dict(parts=parts, price=price, bounds=bounds, together=together, k=k, p=p, warning=warning, away=away)

SMALLEST = make_cell()

def grid():
    """Ruling 10: 108 core cells and 12 around the smallest refutation."""
    cells = [make_cell(parts=parts, price=price, bounds=bounds, together=together)
             for parts in (4, 16, 64) for price in (0, 1000, DEAR, 10000000)
             for bounds in ("dict", "card", "eighth") for together in ("chance", "often", "never")]
    changes = (dict(k=3), dict(k=4), dict(p=0.001), dict(p=0.1), dict(warning=0.01), dict(away=0.1))
    return cells + [make_cell(price=price, **change) for price in (DEAR, 10000000) for change in changes]

def name_of(cell):
    return (f"parts={cell['parts']:2} price={cell['price']:8} bounds={cell['bounds']:6} "
            f"words={cell['together']:6} k={cell['k']} p={cell['p']:g} warn={cell['warning']:g} away={cell['away']:g}")

class Wrong(Exception):
    """An outcome that differs from the truth although every bound is true."""

def saving(candidate, plain):
    return 1 - candidate / plain if plain else 0.0

class Cell:
    """The sums of one cell and seed, for one goal."""

    def __init__(self):
        keys = ("cost", "plain", "decided", "asked", "rounds", "postings", "checks", "steps", "only", "only_plain")
        self.ways = {name: dict.fromkeys(keys, 0) for name, _, _ in RUNS}
        self.floor_cost = self.floor_plain = 0
        self.away_worlds = self.proved_away_plain = self.proved_away_rule = 0
        self.faults = self.subsets = 0

    def add(self, world, goal_name):
        truth = oracle(world, goal_name)
        results = {}
        for name, way, width in RUNS:
            res = results[name] = run(world, goal_name, way, width)
            if res.decided and res.outcome != truth:
                raise Wrong(f"{name}, goal {goal_name}: said {NAMES[res.outcome]}, truth {NAMES[truth]}")
            self.faults += res.over_budget + res.outside_scope
        for name, _, width in RUNS:
            res, sums = results[name], self.ways[name]
            rival = results["plain, four at a time" if width == 4 else "plain, in turn"]
            sums["decided"] += res.decided
            sums["asked"] += len(res.asked)
            for key in ("rounds", "postings", "checks", "steps"):
                sums[key] += getattr(res, key)
            if res.decided and rival.decided:
                sums["cost"] += res.cost
                sums["plain"] += rival.cost
            else:
                sums["only"] += res.decided
                sums["only_plain"] += rival.decided
        low = floor(world, goal_name, truth)
        plain = results["plain, in turn"]
        if low is not None and plain.decided:
            self.floor_cost += low[0]
            self.floor_plain += plain.cost
        if len(world.parts) <= SUBSET_LIMIT:
            self.subsets += 1
            if subset_floor(world, goal_name) != (None if low is None else low[0]):
                raise Wrong(f"the floor's formula differs from the best of all subsets, goal {goal_name}")
        if any(p.away for p in world.parts):
            self.away_worlds += 1
            self.proved_away_plain += plain.decided
            self.proved_away_rule += results["highest first"].decided

    def saving(self, name):
        return saving(self.ways[name]["cost"], self.ways[name]["plain"])

def measure(cell, seed, workloads):
    """{goal name: Cell} for one cell and one seed; both goals see the same worlds."""
    r = random.Random(f"{seed}|{name_of(cell)}")
    out = {goal: Cell() for goal in GOALS}
    for _ in range(workloads):
        world = make_world(r, cell)
        for goal in GOALS:
            out[goal].add(world, goal)
    return out

def verdict(faults, one, four):
    """HYP-5's marks: (word, why). `one`, `four`: seed -> the savings of its dear cells."""
    if faults:
        return "refuted", f"{faults} wrong outcomes, reads over the budget or reads outside the scope"
    if all(s < 0.10 for cells in one.values() for s in cells):
        return "refuted", "under 10 % less cost in every dear cell of every seed"

    def count(table, mark):
        got = {seed: (sum(s >= mark for s in cells), len(cells)) for seed, cells in table.items()}
        told = ", ".join(f"seed {seed}: {n} of {total}" for seed, (n, total) in got.items())
        return all(2 * n >= total for n, total in got.values()), told

    enough, told = count(one, 0.25)
    if not enough:
        return "open", f"fewer than half of the dear cells save 25 % for some seed ({told}), and some cell saves 10 %"
    kept, four_told = count(four, 0.10)
    if not kept:
        return "open", f"the saving is there one by one and under 10 % at four at a time in most dear cells ({four_told})"
    return "passed", f"25 % less in at least half of the dear cells ({told}); 10 % or more at four at a time ({four_told})"

# The cell inside one index: word lists as blocks of 128 postings, dictionary at hand.

def find(blocks, lasts, value, key, touched):
    """Is `value` in the list? The block headers give the one block to decode;
    `touched` holds the postings of each block decoded."""
    at = bisect.bisect_left(lasts, value)
    if at == len(blocks):
        return False
    touched[key, at] = len(blocks[at])
    i = bisect.bisect_left(blocks[at], value)
    return i < len(blocks[at]) and blocks[at][i] == value

def inside(part, goal_name):
    """(outcome, plain postings, proved postings, proved steps): plain is the
    intersection, shortest list first; proved takes the blocks of the shortest list
    by highest bound, the bounds from the block headers."""
    goal = GOALS[goal_name]
    blocks_of = lambda postings: [postings[i:i + BLOCK] for i in range(0, len(postings), BLOCK)]
    lists = [blocks_of(held) for held in sorted(part.words, key=len)]
    lasts = [[b[-1] for b in blocks] for blocks in lists]
    warn = blocks_of(part.warn)
    warn_lasts = [b[-1] for b in warn]

    def work(at, touched):
        touched[0, at] = len(lists[0][at])
        best = NONE
        for p in lists[0][at]:
            if all(find(lists[i], lasts[i], p, i, touched) for i in range(1, len(lists))):
                if goal == WARNED and find(warn, warn_lasts, part.file_of(p), "warn", touched):
                    return WARNED
                best = FOUND
                if goal == FOUND:
                    break
        return best

    plain, outcome = {}, NONE
    for at in range(len(lists[0])):
        outcome = max(outcome, work(at, plain))
        if outcome == goal:
            break
    steps, bounds = 0, []
    for block in lists[0]:
        low, high, bound = block[0], block[-1], goal
        for i in range(1, len(lists)):
            steps += 1
            j = bisect.bisect_left(lasts[i], low)
            if j == len(lists[i]) or lists[i][j][0] > high:
                bound = NONE
                break
        if bound == WARNED:
            steps += 1
            j = bisect.bisect_left(warn_lasts, part.file_of(low))
            if j == len(warn) or warn[j][0] > part.file_of(high):
                bound = FOUND
        bounds.append(bound)
    proved, have = {}, NONE
    for at in sorted(range(len(bounds)), key=lambda at: (-bounds[at], at)):
        steps += 1
        if have >= bounds[at]:
            break
        have = max(have, work(at, proved))
    if have != outcome:
        raise Wrong(f"inside one index: proved {NAMES[have]}, plain {NAMES[outcome]}")
    return outcome, sum(plain.values()), sum(proved.values()), steps

def inside_cell(seed, workloads):
    """{goal: [plain postings, proved postings, steps of the proof]} summed."""
    r = random.Random(f"{seed}|inside")
    sums = {goal: [0, 0, 0] for goal in GOALS}
    for _ in range(workloads):
        ends = draw_ends(r, INSIDE_FILES)
        words = draw_words(r, ends, SMALLEST["k"], SMALLEST["p"], SMALLEST["together"])
        part = Part(ends, words, positions(r, INSIDE_FILES, SMALLEST["warning"]))
        world = World([part], SMALLEST["k"])
        for goal in GOALS:
            outcome, *counts = inside(part, goal)
            if outcome != oracle(world, goal):
                raise Wrong("inside one index: an outcome differs from the oracle")
            sums[goal] = [a + b for a, b in zip(sums[goal], counts)]
    return sums

def pc(x):
    return f"{100 * x:6.1f}"

def way_table(results, seed, goal, indices, workloads):
    """One line a way, its sums over the cells `indices`."""
    n = len(indices) * workloads
    for name, _, _ in RUNS:
        sums = [results[seed][i][goal].ways[name] for i in indices]
        t = {key: sum(x[key] for x in sums) for key in sums[0]}
        print(f"    {name:24} saving {pc(saving(t['cost'], t['plain']))} %; decided {t['decided']} of {n}; only this "
              f"way {t['only']}, only plain {t['only_plain']}; per workload asked {t['asked'] / n:.2f}, rounds "
              f"{t['rounds'] / n:.2f}, postings {t['postings'] / n:.1f}, words looked up {t['checks'] / n:.1f}, "
              f"steps {t['steps'] / n:.1f}")
    low = sum(results[seed][i][goal].floor_cost for i in indices)
    base = sum(results[seed][i][goal].floor_plain for i in indices)
    print(f"    {'floor (formula)':24} saving {pc(saving(low, base))} %")

def report_cells(results, cells, dear, workloads):
    """The cell lines, the dear cells and the ways; returns the savings of each goal."""
    print("saving of the highest first against the plain way in turn, per cell, seeds 1 2 3 (D = dear cell):")
    print("  one at a time | four at a time, goal warned || goal found, one at a time")
    for i, cell in enumerate(cells):
        values = [" ".join(pc(results[s][i][goal].saving(name)) for s in SEEDS) for goal, name in
                  (("warned", "highest first"), ("warned", "highest, four at a time"), ("found", "highest first"))]
        print(f"{'D' if i in dear else ' '} {name_of(cell)} | {values[0]} | {values[1]} || {values[2]}")
    marks = {}
    for goal in GOALS:
        marks[goal] = tuple({s: [results[s][i][goal].saving(name) for i in dear] for s in SEEDS}
                            for name in ("highest first", "highest, four at a time"))
        print(f"goal {goal}, {len(dear)} dear cells, by seed:")
        for label, table in zip(("one at a time", "four at a time"), marks[goal]):
            for s in SEEDS:
                v = sorted(table[s])
                print(f"  {label}, seed {s}: 25 % or more in {sum(x >= 0.25 for x in v)}, 10 % or more in "
                      f"{sum(x >= 0.10 for x in v)}, under 10 % in {sum(x < 0.10 for x in v)}; saving least "
                      f"{pc(v[0]).strip()}, median {pc(v[len(v) // 2]).strip()}, most {pc(v[-1]).strip()} %")
    print("per way, all dear cells together (cost against the plain way in turn over the workloads both decide;"
          " four at a time against the plain way four at a time):")
    for goal in GOALS:
        for s in SEEDS:
            print(f"  goal {goal}, seed {s}:")
            way_table(results, s, goal, dear, workloads)
    return marks

def report(results, inside_sums, workloads):
    """Print the figures and the verdict."""
    cells = grid()
    dear = [i for i, c in enumerate(cells) if c["price"] >= DEAR]
    print(f"grid: {len(cells)} cells, {len(dear)} dear; seeds {', '.join(map(str, SEEDS))}; {workloads} workloads "
          "a cell and seed; goals: warned (marked), found (not marked)")
    marks = report_cells(results, cells, dear, workloads)
    print(f"smallest refutation ({name_of(SMALLEST)}), goal warned:")
    for s in SEEDS:
        print(f"  seed {s}:")
        way_table(results, s, "warned", [cells.index(SMALLEST)], workloads)
    away = [i for i, c in enumerate(cells) if c["away"]]
    for goal in GOALS:
        for s in SEEDS:
            rows = [results[s][i][goal] for i in away]
            worlds, plain, rule = (sum(getattr(x, key) for x in rows)
                                   for key in ("away_worlds", "proved_away_plain", "proved_away_rule"))
            print(f"outcome proved although a part is away, goal {goal}, seed {s} (no mark): of {worlds} workloads "
                  f"with a part away, plain way {pc(plain / max(1, worlds)).strip()} %, proved stop "
                  f"{pc(rule / max(1, worlds)).strip()} %")
    print(f"inside one index ({INSIDE_FILES} files, blocks of {BLOCK} postings, two words at 1 in 100, warning 1 in 5):")
    for goal in GOALS:
        for s in SEEDS:
            plain, proved, steps = inside_sums[s][goal]
            print(f"  goal {goal}, seed {s}: per workload plain intersection {plain / workloads:.1f} postings; proved "
                  f"stop {proved / workloads:.1f} postings and {steps / workloads:.1f} steps of the proof; proved "
                  f"against plain {pc(saving(proved + steps, plain)).strip()} % less cost")
    print(f"cards: {CARD_BITS} bits a word, {CARD_BITS / 8:g} bytes a word held; the world draws no vocabulary, so at "
          f"an assumed {ASSUMED_WORDS} different words a part: {int(ASSUMED_WORDS * CARD_BITS / 8)} bytes a part")
    every = [results[s][i][goal] for s in SEEDS for i in range(len(cells)) for goal in GOALS]
    faults = sum(x.faults for x in every)
    print(f"checks: every decided outcome equal to the oracle's; reads over a budget or outside the scope: {faults} "
          f"(the grid sets no budget and no part outside the scope); floor equal to the best of all subsets in "
          f"{sum(x.subsets for x in every)} worlds of up to {SUBSET_LIMIT} parts, counted per goal")
    word, why = verdict(faults, *marks["warned"])
    print(f"VERDICT for the goal with a warning word: {word.upper()}: {why}")

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workloads", type=int, default=WORKLOADS, help="workloads for each cell and seed")
    parser.add_argument("--timing", action="store_true", help="run the grid and print only how long it took")
    args = parser.parse_args(argv)
    if args.workloads < 1:
        parser.error("workloads is 1 or more")
    began = time.time()
    try:
        results = {s: [measure(cell, s, args.workloads) for cell in grid()] for s in SEEDS}
        inside_sums = {s: inside_cell(s, args.workloads) for s in SEEDS}
    except Wrong as error:
        print(f"WRONG OUTCOME with true bounds: {error}")
        print("VERDICT: REFUTED (nothing else is read from this run)")
        return 1
    if not args.timing:
        report(results, inside_sums, args.workloads)
    print(f"{time.time() - began:.0f} s for {args.workloads} workloads a cell and seed")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
