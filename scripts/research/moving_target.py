#!/usr/bin/env python3
"""HYP-6, step 6a, first part: a ledger of resources under a room that changes, simulated.

The page docs/vision/research-track/hyp-6-a-target-that-moves.md is the specification and
docs/vision/design/resources-across-work.md gives the ledger. Here are the ledger, the
invented work, the simulator with a clock of its own and every plain way of setting the
ledger's target: hand, static, schedule, ceiling-low, ceiling-mean and told. No
controller is written here; the way `controller` (with `simulate(..., controller=...)`)
is the one place where one would be handed four numbers at the start and then its
readings. Nothing here uses the 20 registered seeds or the trial's ten: `opened_by` is the
one place that knows them, and every way into a run asks it.

Every run is decided by its seed (all chance comes from random.Random) and uses only
integer milliseconds and KiB. There is no thread and no real time in a run. Every number
in the table of jobs is invented and measured by nobody.
"""

from __future__ import annotations

import argparse
import bisect
import heapq
import json
import math
import os
import random
import sys
from collections import deque, namedtuple
from fractions import Fraction

# ---------------------------------------------------------------- the registered seeds

CHOOSE_SEEDS = tuple(range(101, 111))      # ten to choose settings
JUDGE_SEEDS = tuple(range(111, 121))       # ten to judge
REGISTERED_SEEDS = CHOOSE_SEEDS + JUDGE_SEEDS
TRIAL_SEEDS = tuple(range(82001, 82011))   # step 4's trial, a later task's: no mode runs them yet
OPEN_CHOOSING, OPEN_JUDGING = "choosing", "judging"     # the two words that go with them


class Locked(ValueError):
    """A registered seed or one of the trial's, and not what opens it."""


def opened_by(seed, word, choice=None, cells_=(), ways=()):
    """The one place that knows the seeds; every way into a run asks it. Returns the word under
    which `seed` is used: "" for a seed that is neither registered nor the trial's. A choosing
    seed needs its word. A judging seed needs its word and the written choice (`choice`, the
    file), whole for the cells and ways asked: the word alone opens nothing. A seed of the trial
    is opened by nothing here. Raises `Locked` otherwise."""
    if not isinstance(seed, int):              # 111.5 would draw what 111 draws
        raise Locked("a seed is a whole number, not %r" % (seed,))
    if seed in TRIAL_SEEDS:
        raise Locked("seed %d is one of the trial's: no mode of this program runs it yet" % seed)
    for seeds, its_word in ((CHOOSE_SEEDS, OPEN_CHOOSING), (JUDGE_SEEDS, OPEN_JUDGING)):
        if seed in seeds:
            if word != its_word:
                raise Locked("seed %d is a registered seed for %s: kept for the registered run, "
                             "and used only with the word %r" % (seed, its_word, its_word))
            if its_word == OPEN_JUDGING:
                if choice is None:
                    raise Locked("seed %d is a registered seed for %s: the word alone opens nothing, "
                                 "the written choice is needed too" % (seed, its_word))
                if read_choice(choice, cells_, ways)[1] != CHOOSE_SEEDS:
                    raise Locked("the choice was not made on the ten choosing seeds: the judging seeds stay shut")
            return its_word
    return ""

# ---------------------------------------------------------------- the invented table

MIB = 1024                                  # KiB in a MiB
Host = namedtuple("Host", "name workers handles tenants ceiling")      # ceiling in KiB
HOSTS = {
    "small": Host("small", 1, 1, 1, 32 * MIB),
    "middle": Host("middle", 4, 8, 1, 256 * MIB),
    "large": Host("large", 16, 40, 8, 1024 * MIB),
}

# kind: (milliseconds on one worker, MiB small, MiB middle, MiB large, held per cent of the promise)
TABLE = {
    "handle": (50, 2, 8, 8, 70),             # opening a handle; its bytes are base plus kept_bytes
    "rare": (60, 2, 8, 8, 60),               # a question with rare words
    "ordinary": (100, 4, 16, 16, 60),        # a question with ordinary words
    "common": (150, 6, 40, 40, 60),          # a question with common words
    "write": (80, 2, 8, 8, 80),              # a new note published, so that it can be found
    "merge": (1000, 4, 24, 24, 80),          # a slice of a merge
    "build": (2000, 6, 40, 40, 80),          # a slice of a build
    "publish": (1500, 6, 40, 40, 80),        # a new index published beside the old one
}
QUESTIONS = ("rare", "ordinary", "common")
PERSON, BACKGROUND = 0, 1                   # the ledger's two classes
CLASS_OF = {kind: PERSON if kind in QUESTIONS else BACKGROUND for kind in TABLE}
MIX_USUAL = (0.4, 0.4, 0.2)                 # rare, ordinary, common
MIX_COMMON = (0.1, 0.2, 0.7)
MIX_RARE = (0.8, 0.2, 0.0)
MEAN_QUESTION_MS = sum(p * TABLE[k][0] for p, k in zip(MIX_USUAL, QUESTIONS))
MEAN_SLICE_MS = (TABLE["merge"][0] + TABLE["build"][0]) / 2
PERSON_ON_TIME_MS, SLICE_ON_TIME_MS = 200, 60000
# The people's line holds n x J, n a setting of the grid and J the jobs that may run at once (page,
# point 2); the line of background work holds what can be cleared within its mark, for each of J.
SLICES_PER_J = int(SLICE_ON_TIME_MS // MEAN_SLICE_MS)    # 40
PASSES = 2                                  # rule 6
IN_A_ROW = 10                               # rule 7
TENANT_SHARE = 4                            # where there are tenants, each may hold a quarter
OPEN_MS = TABLE["handle"][0]
WRITES_PER_WORKER_S, WRITES_STEADY_PER_WORKER_S = 0.02, 0.2
RETRY_MS = 100

# ---------------------------------------------------------------- the phases and the room

PHASE_MS = 240000
PHASES = ("quiet", "surge", "steady", "halved", "common-rare", "slow", "missing",
          "cancels", "pressure", "tenants", "published")
ROOM_PHASES = ("halved", "pressure")        # left out where the room never changes
SHAPES = ("never", "slowly", "steps", "jolts", "planned")
DEPTHS = (75, 50, 25)
AGES = (0, 1, 5, 30, None)                  # seconds; None: the signal is missing
LOADS = (0.5, 0.9, 1.2, 2.0)
BG_SHARES = (0, 20, 50)
SLOW_BY = 3
CANCEL_SHARE = 0.25
GREEDY_SHARE = 0.6
SURGE_BY = 2.5
QUIET_BY = 0.2

FULL_RATE = 3                                # thirds of a millisecond of work done in a millisecond
SLOWED_RATE = 1                              # and where the bytes held are above the room, if slowed
ENDED_AFTER_MS = 10000                       # held above the room this long without a break: the process ends
DOWN_MS = 10000                              # and is down this long
# What being over the true room does, and how long the people's line is (n). A room that never
# changes has no consequence: it is None there.
CONSEQUENCES = ("slowed", "ended")
LINES = (1, 2)
NEVER_OVER_STANDS_FOR_BOTH = ("hand", "ceiling-low")     # page, point 9
Cell = namedtuple("Cell", "host shape depth age load bg consequence line", defaults=(None, 2))


def cells():
    """All cells of the registered grid, in a fixed order: 9,000."""
    shapes = [("never", None, None)] + [(s, d, c) for s in SHAPES[1:] for d in DEPTHS for c in CONSEQUENCES]
    out = [Cell(h, s, d, a, load, bg, c, n) for h in HOSTS for s, d, c in shapes for a in AGES for load in LOADS
           for bg in BG_SHARES for n in LINES]
    if len(out) != 9000 or len(set(out)) != 9000:
        raise AssertionError("the grid has %d cells, not 9,000" % len(out))
    return out


def work_key(cell, way=None):
    """What decides the run of a way that reads no signal: the cell without its age. For `hand`
    and `ceiling-low` also without its consequence, but only for a run that was never over the
    room (who reuses a run must look at that)."""
    key = cell._replace(age=0)
    return key._replace(consequence=None) if way in NEVER_OVER_STANDS_FOR_BOTH else key


def phase_order(cell, seed):
    """The eleven phases in the page's order, then once more in an order drawn by seed."""
    base = [p for p in PHASES if not (cell.shape == "never" and p in ROOM_PHASES)]
    drawn = list(base)
    random.Random("%d|order" % seed).shuffle(drawn)
    return base + drawn


def room_points(cell, seed, order, phase_ms):
    """[(t_ms, per cent of the ceiling)] where the true room changes, and the planned part
    of it (what a schedule may know). A phase's own room counts where it is lower."""
    total = len(order) * phase_ms
    r = random.Random("%d|room|%s|%s" % (seed, cell.shape, cell.depth))
    depth = cell.depth
    shape = [(0, 100)] if cell.shape == "never" else []
    if cell.shape == "slowly":                  # five minutes down, five up, a value each second
        half = 300000
        start = 1000 * r.randrange(2 * half // 1000)
        for t in range(0, total, 1000):
            x = (t + start) % (2 * half)
            x = x if x <= half else 2 * half - x
            shape.append((t, 100 - (100 - depth) * x // half))
    elif cell.shape in ("steps", "jolts"):
        every = 60000 if cell.shape == "steps" else 5000
        shape = [(t, r.randint(depth, 100)) for t in range(0, total, every)]
    elif cell.shape == "planned":               # five minutes full, five low, at hours known before
        half = 300000
        start = r.randrange(2 * half)
        shape = [(0, 100 if start < half else depth)]
        t = half - start % half
        while t < total:
            shape.append((t, 100 if ((t + start) // half) % 2 == 0 else depth))
            t += half
    own = []                                    # (from, to, per cent)
    for i, name in enumerate(order):
        base = i * phase_ms
        if name == "halved":
            own.append((base + phase_ms // 4, base + 3 * phase_ms // 4, 50))
        elif name == "pressure" and depth is not None:
            for n in range(6):
                a = base + n * phase_ms // 6
                own.append((a, a + phase_ms // 12, depth))
    at = {t for t, _ in shape} | {t for a, b, _ in own for t in (a, b)}
    times, values = [t for t, _ in shape], [v for _, v in shape]
    true = []
    for t in sorted(x for x in at if x < total):
        value = values[bisect.bisect_right(times, t) - 1]
        for a, b, v in own:
            if a <= t < b:
                value = min(value, v)
        if not true or true[-1][1] != value:
            true.append((t, value))
    planned = []
    for t, v in shape:
        if not planned or planned[-1][1] != v:
            planned.append((t, v))
    return true, planned, total


def mean_room(points, total):
    """The room's mean over the run, in per cent, rounded down."""
    area = 0
    for i, (t, v) in enumerate(points):
        end = points[i + 1][0] if i + 1 < len(points) else total
        area += (end - t) * v
    return area // total


# ---------------------------------------------------------------- the work

# what a phase offers: (from, to, load factor, mix, slow factor, greedy share, cancel share, writes per worker s)
def segments(name, phase_ms):
    a, b = 0, phase_ms
    usual = (a, b, 1.0, MIX_USUAL, 1, 0.0, 0.0, WRITES_PER_WORKER_S)

    def seg(start=a, end=b, factor=1.0, mix=MIX_USUAL, slow=1, greedy=0.0, cancel=0.0, writes=WRITES_PER_WORKER_S):
        return (start, end, factor, mix, slow, greedy, cancel, writes)

    if name == "quiet":
        return [seg(factor=QUIET_BY)]
    if name == "surge":
        one, two = phase_ms * 3 // 8, phase_ms * 5 // 8
        return [seg(end=one), seg(start=one, end=two, factor=SURGE_BY), seg(start=two)]
    if name == "steady":
        return [seg(writes=WRITES_STEADY_PER_WORKER_S)]
    if name == "common-rare":
        return [seg(end=b // 2, mix=MIX_COMMON), seg(start=b // 2, mix=MIX_RARE)]
    if name == "slow":
        return [seg(slow=SLOW_BY)]
    if name == "cancels":
        return [seg(cancel=CANCEL_SHARE)]
    if name == "tenants":
        return [seg(greedy=GREEDY_SHARE)]
    return [usual]


def work(cell, seed, order, phase_ms):
    """The jobs offered, in order of arrival: (t, kind, handle, service_ms, cancel_after or None).
    The same for every way, shape, depth and age: it depends on the seed, the host, the load,
    the background share and the order of phases."""
    host = HOSTS[cell.host]
    tag = "%d|work|%s|%s|%d" % (seed, cell.host, cell.load, cell.bg)
    weights, acc = [], 0.0
    for i in range(host.handles):
        acc += 1.0 / (i + 1)
        weights.append(acc)
    greedy_handles = [h for h in range(host.handles) if h % host.tenants == 0] if host.tenants > 1 else [0]
    bg_share = cell.bg / 100.0
    for i, name in enumerate(order):
        base = i * phase_ms
        r = random.Random("%s|%d|%s" % (tag, i, name))
        publishes = sorted(base + r.randrange(phase_ms) for _ in range(host.handles)) if name == "published" else []
        published = 0
        for start, end, factor, mix, slow, greedy, cancel, writes in segments(name, phase_ms):
            question_rate = (1 - bg_share) * cell.load * factor * host.workers / MEAN_QUESTION_MS
            slice_rate = bg_share * cell.load * factor * host.workers / MEAN_SLICE_MS
            write_rate = writes * host.workers / 1000.0
            rate = question_rate + slice_rate + write_rate
            t = float(base + start)
            stop = base + end
            to_question, to_slice = question_rate / rate, (question_rate + slice_rate) / rate
            to_rare, to_ordinary = mix[0], mix[0] + mix[1]
            random_, log = r.random, math.log
            while True:
                t -= log(1.0 - random_()) / rate
                if t >= stop:
                    break
                now = int(t)
                while published < len(publishes) and publishes[published] <= now:
                    yield publishes[published], "publish", published, TABLE["publish"][0] * slow, None
                    published += 1
                what = random_()
                cancel_after = None
                if greedy and random_() < greedy:
                    handle = greedy_handles[int(random_() * len(greedy_handles))]
                else:
                    handle = bisect.bisect_left(weights, random_() * acc)
                if what < to_question:
                    mixed = random_()
                    kind = "rare" if mixed < to_rare else "ordinary" if mixed < to_ordinary else "common"
                    if cancel and random_() < cancel:
                        cancel_after = 20 + int(random_() * 281)
                elif what < to_slice:
                    kind = "merge" if random_() < 0.5 else "build"
                else:
                    kind = "write"
                yield now, kind, handle, TABLE[kind][0] * slow, cancel_after
        while published < len(publishes):
            yield publishes[published], "publish", published, TABLE["publish"][0], None
            published += 1


# ---------------------------------------------------------------- the ledger

WAITING, LET_IN, CANCELLING, PAUSED, ENDED, REFUSED = "waiting", "let_in", "cancelling", "paused", "ended", "refused"
NO_LIMIT = 1 << 60


class Ticket:
    __slots__ = ("bytes", "tenant", "cls", "state", "reason", "passes", "data", "is_job")

    def __init__(self, bytes_, tenant, cls, data=None, is_job=True):
        self.bytes, self.tenant, self.cls, self.data, self.is_job = bytes_, tenant, cls, data, is_job
        self.state, self.reason, self.passes = WAITING, None, 0


class OpenGate:
    """What the host adds to the ledger's question: here, nothing."""

    def allowed(self, ticket):
        return True

    def class_open(self, cls):
        """False where no job of the class may go now: its line need not be read."""
        return True

    def extra(self, ticket):
        return 0

    def make_room(self, ticket, need):
        pass

    def freeable(self, but=None):
        """Bytes the host could give back for a waiting job (`but` is that job's ticket)."""
        return 0

    def trim(self):
        pass


class Ledger:
    """The design's ledger: one sum over jobs and handles, tickets, a line in order.
    `max_running` is the host's one job for each worker, `gate` the host's own say
    (a handle to be opened costs its bytes too, `extra`). Calls end with `pump`, which
    lets in what may go and tells `on_let_in`."""

    def __init__(self, ceiling, tenant_ceilings=(NO_LIMIT,), max_running=NO_LIMIT, line_max=(NO_LIMIT, NO_LIMIT),
                 gate=None, on_let_in=None, smallest=1, jobs=None):
        self.ceiling = self.wanted_ceiling = self.target = ceiling
        self.held = self.running = 0
        self.tenant_ceilings = list(tenant_ceilings)
        self.tenant_held = [0] * len(self.tenant_ceilings)
        self.lines = ([], [])                   # people, background
        self.max_running, self.line_max = max_running, line_max
        self.jobs = jobs                         # J, asked of the ledger as it is now; None: line_max is the length
        self.gate = gate or OpenGate()
        self.on_let_in = on_let_in or (lambda ticket: None)
        self.smallest = smallest                # no job is smaller: nothing fits in less room
        self.closing = self.pumping = False
        self.people_in_row = 0
        self.refused = {"never_fits": 0, "line_full": 0, "closing": 0}
        self.released_twice = 0
        self.let_in_count = self.ended_count = 0     # jobs let in, and jobs that have ended
        self.held_most = 0
        self.tenant_held_most = [0] * len(self.tenant_ceilings)
        self.passed = 0                          # waiting jobs passed twice

    def _leaves_the_line(self, ticket):
        if ticket.passes >= PASSES:
            self.passed -= 1

    def line_limit(self, cls):
        """The most that may wait. A target that falls sends nobody away; newcomers are refused."""
        return self.line_max[cls] if self.jobs is None else self.line_max[cls] * self.jobs(self)

    def limit(self):
        return self.target if self.target < self.wanted_ceiling else self.wanted_ceiling

    def _refuse(self, ticket, reason):
        ticket.state, ticket.reason = REFUSED, reason
        self.refused[reason] += 1
        return ticket

    def ask(self, bytes_, tenant=0, cls=PERSON, data=None):
        return self.enter(Ticket(bytes_, tenant, cls, data))

    def enter(self, ticket):
        """`ask` with a ticket the caller made, so that it knows it before it is let in."""
        if self.closing:
            return self._refuse(ticket, "closing")
        if ticket.bytes > self.ceiling or ticket.bytes > self.tenant_ceilings[ticket.tenant]:
            return self._refuse(ticket, "never_fits")
        line = self.lines[ticket.cls]
        if len(line) >= self.line_limit(ticket.cls):
            return self._refuse(ticket, "line_full")
        line.append(ticket)
        self.pump()
        return ticket

    def take(self, bytes_, tenant=0):
        """A handle's reservation, taken together with the job that opens it."""
        ticket = Ticket(bytes_, tenant, PERSON, is_job=False)
        ticket.state = LET_IN
        self._count(ticket, 1)
        return ticket

    def _count(self, ticket, sign):
        self.held += sign * ticket.bytes
        self.tenant_held[ticket.tenant] += sign * ticket.bytes
        if sign > 0:
            self.held_most = max(self.held_most, self.held)
            self.tenant_held_most[ticket.tenant] = max(self.tenant_held_most[ticket.tenant],
                                                       self.tenant_held[ticket.tenant])
        if ticket.is_job:
            self.running += sign

    def _give_back(self, ticket):
        self._count(ticket, -1)
        if self.wanted_ceiling < self.ceiling and self.held <= self.wanted_ceiling:
            self.ceiling = self.wanted_ceiling

    def release(self, ticket):
        if ticket.state in (LET_IN, CANCELLING):
            ticket.state = ENDED
            self.ended_count += ticket.is_job
            self._give_back(ticket)
            if self.lines[0] or self.lines[1]:
                self.pump()
            return "released"
        if ticket.state == PAUSED:
            ticket.state = ENDED
            self.ended_count += 1
            return "released"
        self.released_twice += 1
        return "already"

    def cancel(self, ticket):
        if ticket.state == WAITING:
            self.lines[ticket.cls].remove(ticket)
            self._leaves_the_line(ticket)
            ticket.state = ENDED
            self.ended_count += 1
            self.pump()
            return "ended"
        if ticket.state == LET_IN:
            ticket.state = CANCELLING            # its bytes stay counted until the work has stopped
            return "cancelling"
        if ticket.state == CANCELLING:
            return "cancelling"
        self.ended_count += ticket.state == PAUSED
        ticket.state = ENDED
        return "ended"

    def pause(self, ticket):
        if ticket.state != LET_IN:
            return "already"
        ticket.state = PAUSED
        self._give_back(ticket)
        self.pump()
        return "released"

    def go_on(self, ticket):
        if ticket.state != PAUSED:
            return "ended"
        if self.closing:                         # as `ask`: nothing more is let in
            return self._refuse(ticket, "closing").state
        ticket.state, ticket.passes = WAITING, 0
        self.lines[ticket.cls].append(ticket)
        self.pump()
        return ticket.state

    def set_target(self, bytes_):
        falls = bytes_ < self.target
        self.target = min(bytes_, self.ceiling)
        if falls:                                # kept lists that nobody reads are trimmed first
            self.pumping = True
            try:
                self.gate.trim()
            finally:
                self.pumping = False
        self.pump()
        return "reached" if self.held <= self.limit() else "draining"

    def set_ceiling(self, bytes_):
        self.wanted_ceiling = bytes_
        if self.held <= bytes_:
            self.ceiling = bytes_
            self.target = min(self.target, bytes_)
            self.pump()
            return "in_force"
        self.pump()
        return "draining"

    def close(self):
        self.closing = True
        for line in self.lines:
            for ticket in line:
                ticket.state = ENDED
                self.ended_count += 1
            del line[:]
        self.passed = 0
        return "closed" if self.held == 0 else "closing"

    def status(self):
        return {"ceiling": self.ceiling, "wanted_ceiling": self.wanted_ceiling, "target": self.target,
                "held": self.held, "held_most": self.held_most,
                "tenants": [{"ceiling": c, "held": h, "held_most": m} for c, h, m in
                            zip(self.tenant_ceilings, self.tenant_held, self.tenant_held_most)],
                "let_in": self.let_in_count, "ended": self.ended_count,
                "waiting": len(self.lines[0]) + len(self.lines[1]),
                "released_twice": self.released_twice, "refused": dict(self.refused)}

    def fits(self, ticket, limit):
        """(fits now, need): the tenant and the host's say are asked apart, in `open_to`."""
        need = ticket.bytes + self.gate.extra(ticket)
        return self.held + need <= limit, need

    def open_to(self, ticket):
        """Not held up by its tenant's ceiling or by the host: such a job holds up nobody."""
        gate = self.gate
        if not gate.allowed(ticket):
            return False
        cap = self.tenant_ceilings[ticket.tenant]
        if cap >= self.ceiling:                  # no tenant of its own: the one sum decides
            return True
        return self.tenant_held[ticket.tenant] + ticket.bytes + gate.extra(ticket) <= cap

    def _kept(self):
        """The first job that has been passed twice: the room is kept for it."""
        if not self.passed:
            return None
        for line in self.lines:
            for ticket in line:
                if ticket.passes >= PASSES and self.open_to(ticket):
                    return ticket
        return None

    def _next(self):
        limit = self.limit()
        if limit - self.held < self.smallest and limit - self.held + self.gate.freeable() < self.smallest:
            return None
        people, back = self.lines
        kept = self._kept()
        if kept is not None:
            fits, need = self.fits(kept, limit)
            if not fits:
                self.gate.make_room(kept, need)
                fits, need = self.fits(kept, limit)
            return kept if fits else None
        forced = self.people_in_row >= IN_A_ROW and bool(back)
        blocked = []
        for line in ((back, people) if forced else (people, back)):
            if line is back and not self.gate.class_open(BACKGROUND):
                continue
            for ticket in line:
                if blocked and ticket.bytes > limit - self.held:
                    blocked.append(ticket)       # it cannot fit; whether it counts is asked when one does
                    continue
                if not self.open_to(ticket):
                    continue
                fits, need = self.fits(ticket, limit)
                if not fits and not blocked:
                    self.gate.make_room(ticket, need)
                    fits, need = self.fits(ticket, limit)
                if fits:
                    for other in blocked:
                        if self.open_to(other):
                            other.passes += 1
                            self.passed += other.passes == PASSES
                    return ticket
                if forced and line is back:
                    return None                  # the slice goes next: the room is kept for it
                blocked.append(ticket)
        return None

    def pump(self):
        if self.pumping:                         # a handle closed to make room: the outer pump goes on
            return
        self.pumping = True
        try:
            self._let_in_all()
        finally:
            self.pumping = False

    def _let_in_all(self):
        while self.running < self.max_running and (self.lines[0] or self.lines[1]):
            before = self.held
            ticket = self._next()
            if ticket is None:
                if self.held < before:           # room was made and may free a tenant seen as full
                    continue
                break
            line = self.lines[ticket.cls]
            line.remove(ticket)
            self._leaves_the_line(ticket)
            ticket.state = LET_IN
            self.let_in_count += 1
            if ticket.cls == PERSON:
                self.people_in_row = self.people_in_row + 1 if self.lines[BACKGROUND] else 0
            else:
                self.people_in_row = 0
            self._count(ticket, 1)
            self.on_let_in(ticket)


# ---------------------------------------------------------------- the conditions

class Fault(Exception):
    """A condition of the page failed: the run ends and the way that failed with it."""

    def __init__(self, seed, step, what):
        super().__init__("seed %d, step %d: %s" % (seed, step, what))
        self.seed, self.step, self.what = seed, step, what


class Watch:
    """The host's own account of what it has started and ended, beside the ledger's."""

    def __init__(self, seed, tenants):
        self.seed, self.step = seed, 0
        self.held = 0
        self.tenant_held = [0] * tenants

    def fail(self, what):
        raise Fault(self.seed, self.step, what)

    def took(self, bytes_, tenant):
        self.held += bytes_
        self.tenant_held[tenant] += bytes_

    def gave(self, bytes_, tenant):
        self.held -= bytes_
        self.tenant_held[tenant] -= bytes_

    def let_in(self, ledger, ticket):
        if self.held > ledger.limit():
            self.fail("let in above the target: %d held, limit %d" % (self.held, ledger.limit()))
        if self.tenant_held[ticket.tenant] > ledger.tenant_ceilings[ticket.tenant]:
            self.fail("a tenant's ceiling passed")

    def step_check(self, ledger):
        if ledger.held < 0 or min(ledger.tenant_held) < 0 or ledger.running < 0:
            self.fail("a count below zero")
        if ledger.held > ledger.ceiling:
            self.fail("the ledger's ceiling passed: %d held, ceiling %d" % (ledger.held, ledger.ceiling))
        if ledger.held != self.held or ledger.tenant_held != self.tenant_held:
            self.fail("the ledger's count differs from the work there is: %d, %d" % (ledger.held, self.held))

    def starved(self, ledger, heads_only):
        """A job that fits and is not let in, while nothing keeps the room for another.
        The job whose turn it is also "fits" where closing idle handles would make it fit."""
        if ledger.running >= ledger.max_running:
            return
        limit = ledger.limit()
        kept = ledger._kept()
        need = None if kept is None else ledger.fits(kept, limit)[1]     # its handle's bytes with its own
        if kept is not None and ledger.held + need > limit >= need:
            if not self.would_fit(ledger, kept, limit):
                return                           # the room is kept for a job that can still fit
        people, back = ledger.lines
        if not ledger.gate.class_open(BACKGROUND):
            back = []                            # none of them may go now
        first_back = next((t for t in back if ledger.open_to(t)), None)
        forced = ledger.people_in_row >= IN_A_ROW and first_back is not None
        turn = first_back if forced else next((t for line in (people, back) for t in line if ledger.open_to(t)), None)
        if kept is None and turn is not None:
            if self.would_fit(ledger, turn, limit):
                self.fail("a job that fits is not let in: %d bytes, %d held, limit %d, its turn"
                          % (turn.bytes, ledger.held, limit))
            if forced and ledger.fits(turn, limit)[1] <= limit:
                return                           # rule 7: the slice that can go next does
        for line in (people, back):
            for ticket in (line[:1] if heads_only else line):
                if ledger.open_to(ticket) and ledger.fits(ticket, limit)[0]:
                    self.fail("a job that fits is not let in: %d bytes, %d held, limit %d"
                              % (ticket.bytes, ledger.held, limit))

    def would_fit(self, ledger, ticket, limit):
        need = ledger.fits(ticket, limit)[1]
        return need <= limit - ledger.held + ledger.gate.freeable(ticket)


# ---------------------------------------------------------------- the ways

WAYS = ("hand", "static", "schedule", "ceiling-low", "ceiling-mean", "told")    # the plain ways
CONTROLLER, CONTROLLER_OFF = "controller", "controller, off"
ALL_WAYS = WAYS + (CONTROLLER, CONTROLLER_OFF)
# Four settings for each way; the choosing seeds choose one by its place in the list.
SETTINGS = {
    "hand": (0.125, 0.25, 0.5, 0.75),         # share of the lowest room given to kept handles
    "static": (0.25, 0.5, 0.75, 1.0),         # share of the workers background work may take
    "schedule": (0.0, 0.25, 0.5, 0.75),       # share of the handles kept open however much room is wanted
    "ceiling-low": (0.0, 0.25, 0.5, 0.75),
    "ceiling-mean": (0.0, 0.25, 0.5, 0.75),
    "told": (0.0, 0.25, 0.5, 0.75),
    CONTROLLER: (0.0, 0.25, 0.5, 0.75),       # as told: the handle share, and nothing of its own
    CONTROLLER_OFF: (0.0, 0.25, 0.5, 0.75),   # it takes the first and no other
}

Reading = namedtuple("Reading", "taken_at_ms pressure longest_wait_ms waiting held")


# What can become of an asking. "asked" is the number; the others add up to it, exactly.
OUTCOMES = ("asked", "on_time", "late", "never_fits", "line_full", "closing", "down", "cancelled", "lost",
            "never_late", "never_open")          # never done: already late when the run ended, or still in time


def asked_percentile(hist, asked, q):
    """The time within which q in 100 of all `asked` were answered; `hist` counts the answered ones
    by their ms. None where it is not reached: an asking with no answer counts as endless."""
    need = (asked * q + 99) // 100
    seen = 0
    for ms in sorted(hist):
        seen += hist[ms]
        if seen >= need > 0:
            return ms
    return None


class Job:
    __slots__ = ("number", "kind", "cls", "handle", "tenant", "asked", "service", "cancel_after", "ticket",
                 "ran_over", "over_epoch", "extra_ms", "served", "retried")

    def __init__(self, number, kind, handle, tenant, asked, service, cancel_after, retried=False):
        self.number, self.kind, self.cls = number, kind, CLASS_OF[kind]
        self.handle, self.tenant, self.asked, self.service = handle, tenant, asked, service
        self.cancel_after, self.retried = cancel_after, retried
        self.ticket = None
        self.ran_over = False
        self.over_epoch = self.extra_ms = 0
        self.served = None


def percentile(values, q):
    """Nearest rank; None where there is nothing."""
    return values[max(0, (len(values) * q + 99) // 100 - 1)] if values else None


class Simulator:
    """One run: a cell, a way, a setting's place and a seed."""

    ledger_class = Ledger

    def __init__(self, cell, way, setting=0, seed=1, *, log=False, controller=None, period_ms=1000,
                 phase_ms=PHASE_MS, phases=None, ledger_class=None, route=None, room=None, offered=None,
                 open_seeds=None, choice=None):
        if way not in ALL_WAYS:
            raise ValueError("no such way: %s" % way)
        self.opened = opened_by(seed, open_seeds, choice, (cell,), (way,))
        if controller is not None and way not in (CONTROLLER, CONTROLLER_OFF):
            raise ValueError("a controller has its own way, and no other")
        if controller is None and way == CONTROLLER:
            raise ValueError("the way `controller` needs one to be given; none is written here")
        if way == CONTROLLER_OFF and setting != 0:
            raise ValueError("`controller, off` has the first setting")
        if cell.consequence not in (None,) + CONSEQUENCES:
            raise ValueError("no such consequence: %r" % (cell.consequence,))
        if cell.consequence is None and cell.shape != "never" and room is None:
            raise ValueError("a room that changes needs a consequence; only a script with its own room has none")
        self.cell, self.way, self.setting, self.seed = cell, way, setting, seed
        self.slowed = cell.consequence == "slowed"
        self.ends = cell.consequence == "ended"
        self.value = SETTINGS[way][setting]
        self.controller, self.period_ms = controller, period_ms
        self.phase_ms = phase_ms
        self.route = route or (lambda job: job.handle)
        host = self.host = HOSTS[cell.host]
        col = list(HOSTS).index(cell.host) + 1
        self.kib = {kind: row[col] * MIB for kind, row in TABLE.items()}
        self.held_pct = {kind: row[4] for kind, row in TABLE.items()}
        self.handle_kib = self.kib["handle"]
        self.largest = max(v for k, v in self.kib.items() if k != "handle")
        self.floor = self.handle_kib + self.largest
        # what `static` promises at most: every handle and the largest job on every worker (page, point 4)
        self.static_value = min(host.ceiling, host.handles * self.handle_kib + host.workers * self.largest)
        self.offset = random.Random("%d|offset" % seed).randrange(1, 1000)   # ms after each whole second
        self.order = list(phases) if phases is not None else phase_order(cell, seed)
        true, planned, self.total = room_points(cell, seed, self.order, phase_ms)
        if room is not None:                     # a tiny script for a test: its room, all of it planned
            true = planned = list(room)
        self.offered = offered                   # and its own jobs, as `work` yields them
        ceiling = host.ceiling
        self.room_points = [(t, ceiling * v // 100) for t, v in true]
        self.planned_points = [(t, ceiling * v // 100) for t, v in planned]
        self.lowest = min(v for _, v in self.room_points)
        self.mean = ceiling * mean_room(true, self.total) // 100
        self.log = [] if log else None

        self.watch = Watch(seed, host.tenants)
        self.open = [None] * host.handles        # the handle's ticket while it is open
        self.busy = [0] * host.handles
        self.used = [0] * host.handles
        self.open_count = 0
        self.cap_handles = host.handles
        self.cap_back = NO_LIMIT
        self.back_running = 0
        self.keep = 0
        max_running = host.workers
        limit = ceiling
        tenant_ceilings = [ceiling // TENANT_SHARE if host.tenants > 1 else ceiling] * host.tenants
        if way == "hand":
            h = min(host.handles, int(self.value * self.lowest) // self.handle_kib,
                    (self.lowest - self.largest) // self.handle_kib)     # and the largest job still fits
            h = max(1, h)
            max_running = min(host.workers, max(1, (self.lowest - h * self.handle_kib) // self.largest))
            self.cap_handles = h
        elif way == "static":
            self.cap_back = max(1, int(self.value * host.workers + 0.999999))
        else:
            self.keep = int(self.value * host.handles)
        if way in ("hand", "static"):
            limit, tenant_ceilings = NO_LIMIT, [NO_LIMIT] * host.tenants
            j = max_running if way == "hand" else host.workers
            line_max, jobs = (cell.line * j, SLICES_PER_J * j), None
        else:
            line_max, jobs = (cell.line, SLICES_PER_J), self.jobs_under
        def new_ledger():                        # and another after the process was ended
            return (ledger_class or self.ledger_class)(
                limit, tenant_ceilings, max_running, line_max, gate=self, on_let_in=self.let_in,
                smallest=min(v for k, v in self.kib.items() if k != "handle"), jobs=jobs)
        self.new_ledger = new_ledger
        self.ledger = new_ledger()
        self.down = False
        self.over_since = None                   # the first of the unbroken milliseconds over the room
        self.released_twice_before = 0           # of ledgers that are gone

        self.events = []                         # (t, order, serial, what, payload)
        self.running = []                        # heap of (work_done at which it ends, serial, job)
        self.due = deque()                       # ended in this millisecond, in the order they were let in
        self.work_done = 0                       # thirds of a millisecond a running job has done, since the start
        self.serial = 0
        self.now = 0
        self.number = 0
        self.room = self.room_points[0][1]
        self.promised = self.held_now = 0
        self.last = 0
        self.over_promised = self.over_held = False
        self.over_epoch = 0
        self.over_promised_ms = self.over_held_ms = 0
        self.promised_area = self.held_area = self.promised_peak = self.held_peak = 0
        self.target_points = []
        self.changes = self.turns = 0
        self.direction = 0
        self.counts = {k: 0 for k in (
            "offered_person", "offered_background", "offered_notes", "on_time_person", "on_time_background",
            "within_person", "within_background", "cancelled", "handle_opens",
            "refused_person_never_fits", "refused_person_line_full", "refused_person_closing",
            "refused_background_never_fits", "refused_background_line_full", "refused_background_closing",
            "refused_notes_never_fits", "refused_notes_line_full", "refused_notes_closing",
            "refused_person_down", "refused_background_down", "refused_notes_down",
            "lost_person", "lost_background", "lost_notes", "process_ended")}
        self.controller_calls = 0                # not among the figures: a way that never moves must equal them
        self.ticks = 0                           # the moments at which the signal was read and a step could be
        self.stopped = False                     # the controller said it stopped itself
        self.state = None                        # the controller's
        self.tally = {}                          # (class, tenant, first asking) -> counts by OUTCOMES
        self.figures = None
        self.reason_counts = {}                  # changes of the target by their reason
        self.last_age = None                     # of the last reading handed over
        self.times = ([], [])
        self.notes = []
        self.waits = [0, 0]
        self.unfinished = {}

    # -- the gate the ledger asks ------------------------------------------------

    def jobs_under(self, ledger):
        """J for a way with a ledger: how many of the host's largest job fit beside one handle
        under the target in force, at least 1 and at most the workers."""
        fit = max(0, ledger.limit() - self.handle_kib) // self.largest
        return min(self.host.workers, max(1, fit))

    def allowed(self, ticket):
        job = ticket.data
        if not self.class_open(job.cls):
            return False
        h = job.handle
        if self.open[h] is None and self.open_count >= self.cap_handles:
            return self.idle() is not None
        return True

    def class_open(self, cls):
        return cls != BACKGROUND or self.back_running < self.cap_back

    def extra(self, ticket):
        return 0 if self.way == "static" or self.open[ticket.data.handle] is not None else self.handle_kib

    def idle(self, but=None):
        """The open handle that nobody reads and that was used longest ago."""
        best = None
        for h in range(self.host.handles):
            if self.open[h] is not None and not self.busy[h] and h != but:
                if best is None or self.used[h] < self.used[best]:
                    best = h
        return best

    def kept_handles(self):
        """Handles a waiting job may not take room from: never so many that the largest job cannot fit."""
        spare = max(0, self.ledger.limit() - self.floor) // self.handle_kib
        return min(self.keep, spare)

    def freeable(self, but=None):
        if self.way in ("hand", "static"):
            return 0
        own = None if but is None else but.data.handle
        idle = sum(1 for h in range(self.host.handles) if self.open[h] is not None and not self.busy[h] and h != own)
        return self.handle_kib * max(0, min(idle, self.open_count - self.kept_handles()))

    def trim(self):
        keep = self.kept_handles()
        while self.ledger.held > self.ledger.target and self.open_count > keep:
            h = self.idle()
            if h is None:
                return
            self.close_handle(h)

    def make_room(self, ticket, need):
        """Without a call that lowers what a handle keeps, the host closes idle handles."""
        if self.way in ("hand", "static"):
            return
        ledger = self.ledger
        keep = self.kept_handles()
        while ledger.held + need > ledger.limit() and self.open_count > keep:
            h = self.idle(but=ticket.data.handle)
            if h is None:
                return
            self.close_handle(h)

    # -- handles and jobs -----------------------------------------------------------

    def open_handle(self, h):
        tenant = h % self.host.tenants
        self.account()
        self.open[h] = self.ledger.take(self.handle_kib, tenant)
        self.open_count += 1
        self.counts["handle_opens"] += 1
        self.watch.took(self.handle_kib, tenant)
        self.move(self.handle_kib, self.held_pct["handle"])
        if self.log is not None:
            self.log.append("O %d %d" % (self.now, h))

    def close_handle(self, h):
        ticket = self.open[h]
        self.open[h] = None
        self.open_count -= 1
        self.account()
        self.watch.gave(ticket.bytes, ticket.tenant)
        self.ledger.release(ticket)
        self.move(-ticket.bytes, self.held_pct["handle"])
        if self.log is not None:
            self.log.append("C %d %d" % (self.now, h))

    def let_in(self, ticket):
        job = ticket.data
        h = self.route(job)
        if h % self.host.tenants != job.tenant:
            self.watch.fail("a file shown to the wrong tenant: handle %d, tenant %d" % (h, job.tenant))
        if self.open[h] is None:
            if self.open_count >= self.cap_handles:
                self.close_handle(self.idle())
            self.open_handle(h)
            job.extra_ms = OPEN_MS
        self.account()
        self.watch.took(ticket.bytes, ticket.tenant)
        self.watch.let_in(self.ledger, ticket)
        self.move(ticket.bytes, self.held_pct[job.kind])
        self.busy[h] += 1
        self.used[h] = self.now
        job.served = h
        if job.cls == BACKGROUND:
            self.back_running += 1
        job.over_epoch = self.over_epoch
        job.ran_over = self.over_promised
        wait = self.now - job.asked
        if wait > self.waits[job.cls]:
            self.waits[job.cls] = wait
        self.serial += 1
        heapq.heappush(self.running, (self.work_done + FULL_RATE * (job.service + job.extra_ms), self.serial, job))
        if self.log is not None:
            self.log.append("I %d %d %s %d %d" % (self.now, job.number, job.kind, ticket.bytes, h))

    def push(self, t, order, what, payload):
        self.serial += 1
        heapq.heappush(self.events, (t, order, self.serial, what, payload))

    # -- accounting -------------------------------------------------------------------

    def account(self):
        dt = self.now - self.last
        if dt:
            self.promised_area += self.promised * dt
            self.held_area += self.held_now * dt
            if self.over_promised:
                self.over_promised_ms += dt
            if self.over_held:
                self.over_held_ms += dt
            self.work_done += dt * self.rate()
            if not self.over_held:
                self.over_since = None
            elif self.over_since is None:
                self.over_since = self.last
            self.last = self.now

    def rate(self):
        return SLOWED_RATE if self.slowed and self.over_held else FULL_RATE

    def next_end(self, total):
        """The first whole millisecond at which a running job has no work left, as the room is now."""
        if self.due:
            return self.now
        if not self.running:
            return total
        rate = self.rate()
        return self.last + max(0, (self.running[0][0] - self.work_done + rate - 1) // rate)

    def next_kill(self, total):
        """The millisecond at which the system ends the process: the one at which the held bytes
        have been above the room for ENDED_AFTER_MS without a break."""
        if not self.ends or self.down:
            return total
        since = self.over_since
        if self.over_held:
            return (self.last if since is None else since) + ENDED_AFTER_MS
        if since is not None and self.last - since >= ENDED_AFTER_MS:
            return self.last                     # an end or a change of this millisecond came first
        return total

    def kill(self):
        """All that runs or waits is lost; the ledger and the handles are gone."""
        self.account()
        self.counts["process_ended"] += 1
        lost = 0
        for job in self.unfinished.values():
            ticket = job.ticket
            if ticket.state == WAITING:
                self.waits[job.cls] = max(self.waits[job.cls], self.now - job.asked)
            if ticket.state != CANCELLING:       # a cancelled one is counted as cancelled already
                self.counts["lost_%s" % self.name_of(job.kind)] += 1
                self.note(job, "lost")
                lost += 1
            ticket.state = ENDED
        self.unfinished.clear()
        del self.running[:]
        self.due.clear()
        self.released_twice_before += self.ledger.released_twice
        self.ledger = self.new_ledger()
        self.open = [None] * self.host.handles
        self.busy = [0] * self.host.handles
        self.used = [0] * self.host.handles  # it begins as at the start: no handle was used,
        self.direction = 0                   # and the target has not moved either way
        self.open_count = self.back_running = 0
        self.watch.held = 0
        self.watch.tenant_held = [0] * self.host.tenants
        self.promised = self.held_now = 0
        self.over()
        self.over_since = None
        self.down = True
        if self.log is not None:
            self.log.append("D %d %d" % (self.now, lost))
        self.push(self.now + DOWN_MS, 0, "up", None)

    def up_again(self):
        self.account()
        self.down = False
        if self.log is not None:
            self.log.append("U %d" % self.now)
        self.start_way()

    def take_ended(self):
        """The next job that ends now. Those that end in one millisecond go in the order let in."""
        if not self.due:
            self.account()
            ended = []
            while self.running and self.running[0][0] <= self.work_done:
                _, serial, job = heapq.heappop(self.running)
                ended.append((serial, job))
            self.due.extend(job for _, job in sorted(ended, key=lambda pair: pair[0]))
        return self.due.popleft()

    def move(self, bytes_, pct):
        self.promised += bytes_
        self.held_now += bytes_ * pct // 100 if bytes_ >= 0 else -((-bytes_) * pct // 100)
        if self.promised > self.promised_peak:
            self.promised_peak = self.promised
        if self.held_now > self.held_peak:
            self.held_peak = self.held_now
        self.over()

    def over(self):
        now = self.promised > self.room
        if now and not self.over_promised:
            self.over_epoch += 1
        self.over_promised = now
        self.over_held = self.held_now > self.room

    def set_target(self, value, reason="", age=None, reading=None):
        if not self.floor <= value <= self.ledger.ceiling:     # not cut to size: it is a fault
            self.watch.fail("a target out of range: %s, floor %d, ceiling %d"
                            % (value, self.floor, self.ledger.ceiling))
        old = self.ledger.target
        if value == old:
            return
        self.changes += 1
        self.reason_counts[reason or "-"] = self.reason_counts.get(reason or "-", 0) + 1
        direction = 1 if value > old else -1
        if self.direction and direction != self.direction:
            self.turns += 1
        self.direction = direction
        self.target_points.append((self.now, value))
        if self.log is not None:
            line = "T %d %d %d %s %s" % (self.now, old, value, reason or "-", "-" if age is None else age)
            if reading is not None:              # a change by a reading says what was read
                line += " %s %d" % (reading.pressure, reading.waiting)
            self.log.append(line)
        self.ledger.set_target(value)

    # -- arrivals and ends ----------------------------------------------------------

    @staticmethod
    def name_of(kind):
        """Under what the counts know a job: a note apart from a slice."""
        return "notes" if kind == "write" else "person" if CLASS_OF[kind] == PERSON else "background"

    def note(self, job, outcome):
        """Count what became of an asking; notes have no mark of their own and are not in the shares."""
        if job.kind == "write":
            return
        key = (job.cls, job.tenant, not job.retried)
        row = self.tally.get(key)
        if row is None:
            row = self.tally[key] = [0] * len(OUTCOMES)
        row[OUTCOMES.index(outcome)] += 1

    def make_figures(self):
        """The figures beside the verdict (page, "Added 24 December 2026, S8-T28"): they decide nothing."""
        for job in self.unfinished.values():
            if job.ticket.state != CANCELLING and job.kind != "write":
                mark = PERSON_ON_TIME_MS if job.cls == PERSON else SLICE_ON_TIME_MS
                self.note(job, "never_late" if self.total - job.asked > mark else "never_open")
        for key, row in self.tally.items():
            if row[0] != sum(row[1:]):
                self.watch.fail("the figures do not add up for %s: asked %d, become %d" % (key, row[0], sum(row[1:])))

        def total(rows):
            return dict(zip(OUTCOMES, [sum(column) for column in zip(*rows)] or [0] * len(OUTCOMES)))

        out = {}
        for cls, name in ((PERSON, "person"), (BACKGROUND, "background")):
            mine = [(key, row) for key, row in self.tally.items() if key[0] == cls]
            hist = {}
            for ms in self.times[cls]:
                hist[ms] = hist.get(ms, 0) + 1
            out[name] = {"all": total([row for _, row in mine]),
                         "first": total([row for key, row in mine if key[2]]),
                         "tenants": [total([row for key, row in mine if key[1] == t]) for t in range(self.host.tenants)],
                         "hist": hist}
        return out

    def arrive(self, kind, handle, service, cancel_after, retried=False):
        self.number += 1
        job = Job(self.number, kind, handle, handle % self.host.tenants, self.now, service, cancel_after, retried)
        c = self.counts
        if kind == "write":
            c["offered_notes"] += 1
        elif job.cls == PERSON:
            c["offered_person"] += 1
        else:
            c["offered_background"] += 1
        if self.log is not None:
            self.log.append("A %d %d %s %d" % (self.now, job.number, kind, handle))
        self.note(job, "asked")
        if self.down:
            self.note(job, "down")
            c["refused_%s_down" % self.name_of(kind)] += 1
            if self.log is not None:
                self.log.append("X %d %d down" % (self.now, job.number))
            return
        self.unfinished[job.number] = job
        ticket = job.ticket = Ticket(self.kib[kind], job.tenant, job.cls, job)
        self.ledger.enter(ticket)
        if ticket.state == REFUSED:
            del self.unfinished[job.number]
            self.note(job, ticket.reason)
            c["refused_%s_%s" % (self.name_of(kind), ticket.reason)] += 1
            if self.log is not None:
                self.log.append("X %d %d %s" % (self.now, job.number, ticket.reason))
        elif cancel_after is not None:
            self.push(self.now + cancel_after, 2, "cancel", job)

    def finish(self, job):
        ticket = job.ticket
        cancelled = ticket.state == CANCELLING
        h = job.served
        self.account()
        over_while = job.ran_over or job.over_epoch != self.over_epoch or self.over_promised
        self.busy[h] -= 1
        self.used[h] = self.now
        if job.cls == BACKGROUND:
            self.back_running -= 1
        self.watch.gave(ticket.bytes, ticket.tenant)
        self.move(-ticket.bytes, self.held_pct[job.kind])
        self.ledger.release(ticket)
        del self.unfinished[job.number]
        if self.log is not None:
            self.log.append("F %d %d %s" % (self.now, job.number, "cancelled" if cancelled else "done"))
        if cancelled:
            return
        took = self.now - job.asked
        if job.kind == "write":
            self.notes.append(took)
            return
        self.times[job.cls].append(took)
        if job.cls == PERSON:
            on_time = took <= PERSON_ON_TIME_MS
            name = "person"
        else:
            on_time = took <= SLICE_ON_TIME_MS
            name = "background"
        self.note(job, "on_time" if on_time else "late")
        if on_time:
            self.counts["on_time_%s" % name] += 1
            if not over_while:
                self.counts["within_%s" % name] += 1

    def cancel(self, job):
        ticket = job.ticket
        if ticket.state not in (WAITING, LET_IN):
            return
        self.counts["cancelled"] += 1
        self.note(job, "cancelled")
        if self.log is not None:
            self.log.append("K %d %d" % (self.now, job.number))
        if self.ledger.cancel(ticket) == "ended":
            del self.unfinished[job.number]
        if not job.retried:
            self.push(self.now + RETRY_MS, 3, "retry", job)

    # -- the controller's place -------------------------------------------------------

    def pressure_now(self):
        """The invented signal: how near what the engine holds is to the room that is free."""
        if self.held_now > self.room:
            return "high"
        return "some" if self.held_now * 10 > self.room * 9 else "none"

    def signal_missing(self, t):
        return self.order[min(t // self.phase_ms, len(self.order) - 1)] == "missing"

    def reading(self, history):
        """The signal as old as the cell says, with the ledger's counts of now."""
        age = self.cell.age
        ledger = self.ledger
        waiting = len(ledger.lines[0]) + len(ledger.lines[1])
        longest = max((self.now - line[0].data.asked for line in ledger.lines if line), default=0)
        taken, pressure = None, "unknown"
        if age is not None and not self.signal_missing(self.now):
            i = bisect.bisect_right(history[0], self.now - age * 1000) - 1
            if i >= 0 and not self.signal_missing(history[0][i]):
                taken, pressure = history[0][i], history[1][i]
        return Reading(taken, pressure, longest, waiting, ledger.held)

    def status(self):
        """The design's counters: the ledger's, and what only the host has a clock for."""
        out = self.ledger.status()
        out["longest_wait_ms"] = {"person": self.waits[PERSON], "background": self.waits[BACKGROUND]}
        out["target_changes"] = dict(self.reason_counts)
        out["age_of_reading_ms"] = self.last_age
        return out

    # -- the run -----------------------------------------------------------------------

    def start_way(self):
        ledger = self.ledger
        open_at_start = self.host.handles
        if self.way == "hand":
            open_at_start = self.cap_handles
        elif self.way != "static":
            ledger.target = min(self.target_of(self.now), ledger.ceiling)
            self.target_points.append((self.now, ledger.target))
            if self.log is not None and self.way == CONTROLLER and not self.now:    # once, at the head
                self.log.append("S ceiling %d floor %d static %d target %d"
                                % (ledger.ceiling, self.floor, self.static_value, ledger.target))
            if self.log is not None:
                self.log.append("T %d %d %d start -" % (self.now, ledger.ceiling, ledger.target))
            if self.way == CONTROLLER:           # four numbers known from the host, and nothing else
                self.state = {"ceiling": ledger.ceiling, "floor": self.floor, "static": self.static_value,
                              "target": ledger.target}
            open_at_start = min(open_at_start, max(0, ledger.target - self.largest) // self.handle_kib)
        for h in range(open_at_start):
            tenant = h % self.host.tenants
            if ledger.tenant_held[tenant] + self.handle_kib <= ledger.tenant_ceilings[tenant]:
                self.open_handle(h)

    def target_of(self, t):
        """The target of a way at time t; a plain way's is never under the floor. The controller's
        is its start: the `static` value."""
        if self.way in (CONTROLLER, CONTROLLER_OFF):
            value = self.static_value
        elif self.way == "ceiling-low":
            value = self.lowest
        elif self.way == "ceiling-mean":
            value = self.mean
        elif self.way == "told":
            value = self.room
        elif self.cell.shape == "planned":     # schedule: the planned hours, and no surprise
            value = self.planned_points[bisect.bisect_right(self.planned_times, t) - 1][1]
        else:                                  # nothing is planned: it holds the mean
            value = self.mean
        return max(value, self.floor)

    def run(self):
        self.planned_times = [t for t, _ in self.planned_points]
        way = self.way
        total = self.total
        for t, room in self.room_points[1:]:
            self.push(t, 0, "room", room)
        if way == "schedule" and self.cell.shape == "planned":
            for t, _ in self.planned_points[1:]:
                self.push(t, 0, "plan", None)
        if self.log is not None:
            self.log.append(self.header())
        self.start_way()
        history = ([], [])
        next_tick = self.offset if way == CONTROLLER else None       # off: no step, no reading, no clock
        source = work(self.cell, self.seed, self.order, self.phase_ms) if self.offered is None else iter(self.offered)
        coming = next(source, None)
        events = self.events
        watch = self.watch
        next_full = 0
        while True:
            # what comes first in the millisecond: a change of the room or the plan (0), an end (1),
            # a cancel (2), an arrival of the work (2.5), a second asking (3)
            event = (events[0][0], events[0][1]) if events else (total, 9)
            ending = (self.next_end(total), 1)
            killing = (self.next_kill(total), 1.5)       # after the changes and the ends of its millisecond
            coming_at = (coming[0] if coming is not None else total, 2.5)
            first = min(event, ending, killing, coming_at)
            t_now = first[0]
            # the signal is read, and the step taken, before every event of its millisecond
            if next_tick is not None and next_tick <= t_now and next_tick < total:
                self.now = next_tick
                self.account()
                history[0].append(self.now)
                history[1].append(self.pressure_now())
                self.ticks += 1
                ledger = self.ledger
                if not self.down and (ledger.running or ledger.lines[0] or ledger.lines[1]):
                    self.controller_calls += 1
                    reading = self.reading(history)
                    self.state, target, reason = self.controller(self.state, reading, self.now)
                    age = None if reading.taken_at_ms is None else self.now - reading.taken_at_ms
                    if not self.floor <= target <= ledger.ceiling:
                        watch.fail("the controller's target out of range: %s, floor %d, ceiling %d"
                                   % (target, self.floor, ledger.ceiling))
                    self.stopped = self.stopped or str(reason).startswith("stop")
                    self.last_age = age
                    if self.log is not None:     # every reading handed over, and what was answered
                        self.log.append("G %d %s %s %d %d %d %d %s" % (
                            self.now, "-" if reading.taken_at_ms is None else reading.taken_at_ms, reading.pressure,
                            reading.longest_wait_ms, reading.waiting, reading.held, int(target), reason or "-"))
                    self.set_target(int(target), reason, age, reading)
                    watch.step_check(ledger)
                    watch.starved(ledger, False)
                next_tick += self.period_ms
                continue
            if t_now >= total:
                break
            self.now = t_now
            watch.step += 1
            if first == ending:
                self.finish(self.take_ended())
            elif first == killing:
                self.kill()
            elif first == event:
                _, _, _, what, payload = heapq.heappop(events)
                if what == "room":
                    self.account()
                    self.room = payload
                    self.over()
                    if self.log is not None:
                        self.log.append("R %d %d" % (t_now, payload))
                    if way == "told" and not self.down:
                        self.set_target(max(payload, self.floor), "room")
                elif what == "plan":
                    if not self.down:
                        self.set_target(self.target_of(t_now), "plan")
                elif what == "up":
                    self.up_again()
                elif what == "cancel":
                    self.cancel(payload)
                else:
                    self.arrive(payload.kind, payload.handle, payload.service, None, retried=True)
            else:
                _, kind, handle, service, cancel_after = coming
                self.arrive(kind, handle, service, cancel_after)
                coming = next(source, None)
            ledger = self.ledger
            watch.step_check(ledger)
            if ledger.lines[0] or ledger.lines[1]:
                full = t_now >= next_full
                if full:
                    next_full = t_now + 1000
                watch.starved(ledger, not full)
        self.now = total
        self.account()
        out = self.result()
        self.figures = self.make_figures()
        return out

    def header(self):
        cell = self.cell
        return "H " + json.dumps({"cell": list(cell), "way": self.way, "setting": self.setting, "seed": self.seed,
                                  "opened": self.opened, "controller": self.way == CONTROLLER,
                                  "offset_ms": self.offset,
                                  "phase_ms": self.phase_ms, "phases": self.order, "period_ms": self.period_ms},
                                 sort_keys=True)

    def settle(self):
        """(times settled, ms until the target stayed within a tenth of the room, times not settled,
        the furthest the target stood above the room), for each stay of the true room."""
        if not self.target_points:
            return 0, 0, 0, 0
        settled = spent = unsettled = above = 0
        points = self.room_points
        times = [t for t, _ in self.target_points]
        for i, (start, room) in enumerate(points):
            end = points[i + 1][0] if i + 1 < len(points) else self.total
            j = bisect.bisect_right(times, start) - 1
            since, k = start, j
            while k < len(times) and (k == j or times[k] < end):
                at = max(times[k], start)
                value = self.target_points[k][1]
                stop = times[k + 1] if k + 1 < len(times) and times[k + 1] < end else end
                above = max(above, value - room) if stop > at else above
                if abs(value - room) * 10 > room:
                    since = stop
                k += 1
            if since >= end:
                unsettled += 1
            else:
                settled += 1
                spent += since - start
        return settled, spent, unsettled, above

    def result(self):
        ledger = self.ledger
        out = dict(self.counts)
        for cls, name in ((PERSON, "person"), (BACKGROUND, "background")):
            values = sorted(self.times[cls])
            for q in (50, 95, 99):
                out["%s_ms_%d" % (name, q)] = percentile(values, q)
            out["%s_done" % name] = len(values)
            waiting = [self.total - t.data.asked for t in ledger.lines[cls]]
            out["%s_longest_wait_ms" % name] = max([self.waits[cls]] + waiting)
        never = {PERSON: 0, BACKGROUND: 0}
        notes_never = 0
        for job in self.unfinished.values():
            if job.ticket.state == CANCELLING:
                continue
            if job.kind == "write":
                notes_never += 1
            else:
                never[job.cls] += 1
        out["notes_never_done"] = notes_never
        out["never_done_person"], out["never_done_background"] = never[PERSON], never[BACKGROUND]
        notes = sorted(self.notes)
        out["notes_found"] = len(notes)
        for q in (50, 95, 99):
            out["note_ms_%d" % q] = percentile(notes, q)
        out["note_ms_most"] = notes[-1] if notes else None
        out["promised_peak_kib"], out["held_peak_kib"] = self.promised_peak, self.held_peak
        out["promised_mean_kib"] = self.promised_area // self.total
        out["held_mean_kib"] = self.held_area // self.total
        out["over_room_promised_ms"], out["over_room_held_ms"] = self.over_promised_ms, self.over_held_ms
        out["never_passed_room"] = self.over_held_ms == 0        # by the bytes held, as everywhere on the page
        out["target_changes"], out["target_turns"] = self.changes, self.turns
        (out["target_settled"], out["target_settle_ms"], out["target_unsettled"],
         out["target_above_room_kib"]) = self.settle()
        out["released_twice"] = self.released_twice_before + ledger.released_twice
        out["run_ms"] = self.total
        if self.log is not None:
            self.log.append("END " + json.dumps(out, sort_keys=True))
        return out


def simulate(cell, way, setting=0, seed=1, **kw):
    """(result, log text or None) of one run."""
    sim = Simulator(cell, way, setting, seed, **kw)
    out = sim.run()
    return out, None if sim.log is None else "\n".join(sim.log) + "\n"


def play_back(text, **kw):
    """Run again what the log's header says and compare the whole log, byte for byte.
    True where the same bytes come out; False where the log was changed or cannot be read.
    A log of a registered seed raises `Locked` unless the caller gives the word itself
    (`open_seeds`) and, for a judging seed, the written choice (`choice`): the header's own
    word opens nothing. A log of a seed of the trial always raises it."""
    try:
        head = json.loads(text.split("\n", 1)[0][2:])
        cell = Cell(*head["cell"])
        _, again = simulate(cell, head["way"], head["setting"], head["seed"], log=True, phase_ms=head["phase_ms"],
                            phases=head["phases"], period_ms=head["period_ms"], **kw)
    except Locked:
        raise
    except (ValueError, KeyError, TypeError, IndexError, Fault):
        return False
    return again == text


# ---------------------------------------------------------------- the grid: choosing, then judging

# Nothing below runs by itself and nothing here has been run with a registered seed. A registered
# seed still needs its word (`open_seeds`), and a judging seed also the written choice (`opened_by`).

PLAIN_BEST = ("hand", "schedule", "ceiling-low", "ceiling-mean")      # and `static` where it never passed


def record(sim, out):
    """What the verdict and the figures need of one run."""
    hist = {}
    for ms in sim.times[PERSON]:
        hist[ms] = hist.get(ms, 0) + 1
    return {"seed": sim.seed, "on_time_person": out["on_time_person"], "on_time_background": out["on_time_background"],
            "over_held_ms": out["over_room_held_ms"], "over_promised_ms": out["over_room_promised_ms"],
            "run_ms": out["run_ms"], "turns": out["target_turns"], "stopped": sim.stopped,
            "calls": sim.controller_calls, "ticks": sim.ticks, "lost": out["lost_person"] + out["lost_background"],
            "down": out["refused_person_down"] + out["refused_background_down"], "ended": out["process_ended"],
            "times_person": hist, "figures": sim.figures}


def run_record(cell, way, setting, seed, **kw):
    """One run as the grid keeps it; a failed condition ends the way, and is kept as such."""
    sim = Simulator(cell, way, setting, seed, **kw)
    try:
        out = sim.run()
    except Fault as fault:
        return {"fault": str(fault)}
    return record(sim, out)


def shared_record(cache, cell, way, setting, seed, **kw):
    """`run_record`, run once where one run stands for several cells (page, point 9): the five ages
    of a way that reads no signal; and both consequences of `hand` or `ceiling-low` where the run was
    never over the room. Never for the controller."""
    if way == CONTROLLER:
        return run_record(cell, way, setting, seed, **kw)
    own = (cell._replace(age=0), way, setting, seed)
    both = (work_key(cell, way), way, setting, seed)
    if way in NEVER_OVER_STANDS_FOR_BOTH and both in cache:
        return cache[both]
    if own not in cache:
        got = run_record(cell, way, setting, seed, **kw)
        stands = way in NEVER_OVER_STANDS_FOR_BOTH and "fault" not in got and got["over_held_ms"] == 0
        cache[both if stands else own] = got
        return got
    return cache[own]


def cell_name(cell):
    return json.dumps(list(cell))


def settings_of(way):
    return range(1) if way == CONTROLLER_OFF else range(len(SETTINGS[way]))


def choose(cells_, seeds, path, ways=WAYS + (CONTROLLER,), controller=None, open_seeds=None, **kw):
    """In each cell by itself and for each way, the setting with the most work of people on time,
    summed over the choosing seeds; on a tie the most background work on time, then the first.
    Written to `path`, a new file, before anything is judged. Takes the choosing seeds and
    no other."""
    check_rival()
    seeds = tuple(seeds)
    other = [seed for seed in seeds if seed not in CHOOSE_SEEDS]
    if other:
        raise Locked("the choice is made on the choosing seeds and no other: %s" % other)
    cache, choices = {}, []
    for cell in cells_:
        for way in ways:
            if way == CONTROLLER_OFF:
                continue                                        # compared with nobody: nothing is chosen
            best, faults = None, []
            for setting in settings_of(way):
                got = [shared_record(cache, cell, way, setting, seed, open_seeds=open_seeds,
                                     controller=controller if way == CONTROLLER else None, **kw) for seed in seeds]
                bad = [r["fault"] for r in got if "fault" in r]
                if bad:
                    faults.extend(bad)
                    continue
                score = (sum(r["on_time_person"] for r in got), sum(r["on_time_background"] for r in got))
                if best is None or score > best[0]:
                    best = (score, setting)
            fault = faults[0] if faults else None
            choices.append([list(cell), way, None if best is None else best[1], fault])
    with open(path, "x", encoding="utf-8") as f:
        json.dump({"seeds": list(seeds), "choices": choices}, f)
    return choices


_CHOICES = {}                    # a file as read, so that every run of a grid need not parse it again


def read_choice(path, cells_, ways):
    """{(cell, way): (setting, fault)} from a written choice that covers every cell and way asked."""
    try:
        stat = os.stat(path)
        key = (os.fspath(path), stat.st_ino, stat.st_mtime_ns, stat.st_size)
        if key not in _CHOICES:
            with open(path, encoding="utf-8") as f:
                held = json.load(f)
            _CHOICES[key] = ({(cell_name(c), way): (setting, fault) for c, way, setting, fault in held["choices"]},
                             tuple(held["seeds"]))
        chosen, seeds = _CHOICES[key]
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise Locked("no written choice: the judging seeds stay shut (%s)" % error) from None
    missing = [(cell, way) for cell in cells_ for way in ways
               if way != CONTROLLER_OFF and (cell_name(cell), way) not in chosen]
    if missing:
        raise Locked("the choice does not cover %d cells and ways: the judging seeds stay shut" % len(missing))
    return chosen, seeds


def judge(cells_, seeds, path, ways=WAYS + (CONTROLLER, CONTROLLER_OFF), controller=None, open_seeds=None, **kw):
    """{cell: {way: [one record for each judging seed] or {"fault": ...}}}, with the settings of the
    choice written at `path`. Without that file nothing is run."""
    check_rival()
    seeds = tuple(seeds)
    chosen = read_choice(path, cells_, ways)[0]
    for seed in seeds:                       # all of them, before the first run
        opened_by(seed, open_seeds, path, cells_, ways)
    cache, table = {}, {}
    for cell in cells_:
        row = table[cell] = {}
        for way in ways:
            setting, fault = (0, None) if way == CONTROLLER_OFF else chosen[(cell_name(cell), way)]
            if setting is None:
                row[way] = {"fault": fault}
                continue
            got = [shared_record(cache, cell, way, setting, seed, open_seeds=open_seeds, choice=path,
                                 controller=controller if way in (CONTROLLER, CONTROLLER_OFF) else None, **kw)
                   for seed in seeds]
            bad = [r["fault"] for r in got if "fault" in r] + ([fault] if fault else [])
            row[way] = {"fault": bad[0]} if bad else got
    return table


# ---------------------------------------------------------------- the registered verdict

RIVAL_99 = "most-on-time"        # VQ-371 as read; the other reading is "shortest". The maintainer may overrule.
RIVAL_99_READINGS = ("most-on-time", "shortest")
LOSS_READINGS = ("people", "either class")                        # what "loses" counts: not chosen
TURN_READINGS = ("every steady run", "all steady runs together")  # "1 in 10 min": not chosen
ENDLESS = float("inf")


def check_rival():
    """A word in `RIVAL_99` that is neither reading is a fault, said before anything is done."""
    if RIVAL_99 not in RIVAL_99_READINGS:
        raise ValueError("RIVAL_99 is %r: the two readings of VQ-371 are %r and %r" % ((RIVAL_99,) + RIVAL_99_READINGS))


def deciding(cell):
    """The cells that decide: the room changes in steps or jolts, work waits, a signal at most 5 s old."""
    return cell.shape in ("steps", "jolts") and cell.load >= 0.9 and cell.age in (0, 1, 5)


def total_of(records, key):
    return sum(r[key] for r in records)


def is_clean(row, way):
    return isinstance(row.get(way), list)


def candidates(row):
    """The plain ways that may be the best of a cell, in the page's order."""
    ways = [w for w in PLAIN_BEST if is_clean(row, w)]
    if is_clean(row, "static") and all(r["over_held_ms"] == 0 for r in row["static"]):
        ways.append("static")
    return ways


def best_plain(row):
    """The best of them: most work of people on time, then background's, then the first."""
    ways = candidates(row)
    if not ways:
        return None
    return max(ways, key=lambda w: (total_of(row[w], "on_time_person"), total_of(row[w], "on_time_background"),
                                    -WAYS.index(w)))


def ratio(mine, theirs):
    if theirs:
        return Fraction(mine, theirs)
    return Fraction(1) if not mine else ENDLESS


def middle(values):
    """The median; of an even number the mean of the two middle ones."""
    v = sorted(values)
    if not v:
        return None
    a, b = v[(len(v) - 1) // 2], v[len(v) // 2]
    return a if a == b else (a + b) / 2


def pooled(records, key="times_person"):
    hist = {}
    for r in records:
        for ms, n in r[key].items():
            hist[ms] = hist.get(ms, 0) + n
    return hist


def time_99(records):
    """The registered 99 in 100: over finished questions of all judging seeds. None: none finished."""
    hist = pooled(records)
    return asked_percentile(hist, sum(hist.values()), 99)


def longer(mine, theirs, num, den):
    """Is `mine` longer than theirs x num / den? None is endless."""
    if theirs is None:
        return False
    return mine is None or mine * den > theirs * num


def shortest_99(row):
    times = [t for t in (time_99(row[w]) for w in candidates(row)) if t is not None]
    return min(times) if times else None


def rival_99(row):
    return shortest_99(row) if RIVAL_99 == "shortest" else time_99(row[best_plain(row)])


def lines_of_verdict(table, host, reader, losses, turns_read, where=lambda cell: True):
    """{line: (state, words)} for one host; state: passed, ends, between, "not given" or "no cells"."""
    check_rival()
    rows = [(c, row) for c, row in table.items() if c.host == host and where(c)]
    ok = [(c, row) for c, row in rows if is_clean(row, CONTROLLER) and best_plain(row) is not None]
    out = {}

    def gains(cells_, key, of=CONTROLLER):
        return [ratio(total_of(row[of], key), total_of(row[best_plain(row)], key))
                for _, row in cells_ if is_clean(row, of)]

    decide = [(c, row) for c, row in ok if deciding(c)]
    people, back = middle(gains(decide, "on_time_person")), middle(gains(decide, "on_time_background"))
    if people is None:
        out["gain"] = ("no cells", "no deciding cell")
    else:
        state = ("passed" if people >= Fraction(115, 100) and back >= 1
                 else "ends" if people < Fraction(105, 100) else "between")
        no5 = middle(gains([x for x in decide if x[0].age != 5], "on_time_person"))
        out["gain"] = (state, "middle of %d deciding cells: people %s, background %s; without 5 s signals: people %s"
                       % (len(decide), percent(people), percent(back), percent(no5)))

    def lost(cells_, other, limit_pass, limit_end):
        """The cells that lose more than each limit, against `other` of each cell."""
        worse = [0, 0]
        for _, row in cells_:
            rival = other(row)
            if rival is None:
                continue
            classes = ("on_time_person",) if losses == "people" else ("on_time_person", "on_time_background")
            for n, limit in enumerate((limit_pass, limit_end)):
                worse[n] += any(total_of(row[CONTROLLER], k) * 100 < total_of(row[rival], k) * (100 - limit)
                                for k in classes)
        state = "ends" if worse[1] else "passed" if not worse[0] else "between"
        return state, "%d cells: %d lose over %d %%, %d over %d %%" % (len(cells_), worse[0], limit_pass, worse[1],
                                                                      limit_end)

    never = [(c, row) for c, row in ok if c.shape == "never"]
    out["never"] = lost(never, best_plain, 3, 10) if never else ("no cells", "no cell where the room never changes")
    old = [(c, row) for c, row in ok if c.age in (30, None) and is_clean(row, "ceiling-low")]
    out["blind"] = (lost(old, lambda row: "ceiling-low", 5, 15) if old
                    else ("no cells", "no cell with a signal 30 s old or missing"))

    if decide:
        mine = [(time_99(row[CONTROLLER]), rival_99(row), row) for _, row in decide]
        over5 = sum(longer(a, b, 105, 100) for a, b, _ in mine)
        over25 = sum(longer(a, b, 125, 100) for a, b, _ in mine)
        short = sum(longer(a, shortest_99(row), 105, 100) for a, _, row in mine)
        state = "ends" if over25 * 10 >= len(mine) else "passed" if not over5 else "between"
        out["99"] = (state, "%d deciding cells against the %s plain way: %d over 5 %% longer, %d over 25 %%; beside, "
                     "against the shortest of any: %d over 5 %%" % (len(mine), RIVAL_99, over5, over25, short))
    else:
        out["99"] = ("no cells", "no deciding cell")

    moving = [(c, row) for c, row in rows if c.shape != "never" and is_clean(row, CONTROLLER)
              and is_clean(row, "ceiling-mean")]
    if moving:
        ctl = sum(total_of(row[CONTROLLER], "over_held_ms") for _, row in moving)
        mean = sum(total_of(row["ceiling-mean"], "over_held_ms") for _, row in moving)
        worst, at = max((total_of(row[CONTROLLER], "over_held_ms"), cell_name(c)) for c, row in moving)
        promised = [sum(total_of(row[w], "over_promised_ms") for _, row in moving) for w in (CONTROLLER, "ceiling-mean")]
        state = "passed" if ctl <= mean else "ends" if ctl > 2 * mean else "between"
        out["over"] = (state, "held: %d ms, ceiling-mean %d ms; worst cell %d ms %s; by promise, beside: %d and %d ms"
                       % (ctl, mean, worst, at, promised[0], promised[1]))
    else:
        out["over"] = ("no cells", "no cell where the room changes")

    steady = [r for c, row in rows if c.shape == "never" and is_clean(row, CONTROLLER) for r in row[CONTROLLER]]
    if steady:
        stopped = sum(r["stopped"] for r in steady)
        if turns_read == "every steady run":
            quiet = all(r["turns"] * 600000 <= r["run_ms"] for r in steady)
        else:
            quiet = total_of(steady, "turns") * 600000 <= total_of(steady, "run_ms")
        state = "ends" if stopped * 20 > len(steady) else "passed" if quiet else "between"
        out["turns"] = (state, "%d steady runs: %d changes of direction, stopped itself in %d"
                        % (len(steady), total_of(steady, "turns"), stopped))
    else:
        out["turns"] = ("no cells", "no steady run")

    work = [r for _, row in rows if is_clean(row, CONTROLLER) for r in row[CONTROLLER]]
    off = [r for _, row in rows if is_clean(row, CONTROLLER_OFF) for r in row[CONTROLLER_OFF]]
    over_steps = sum(r["calls"] > r["ticks"] or r["ticks"] > r["run_ms"] // 1000 + 1 for r in work)
    off_worked = sum(r["calls"] > 0 or r["ticks"] > 0 for r in off)
    out["steps"] = (("no cells", "no run") if not work else
                    ("ends" if over_steps or off_worked else "passed",
                     "%d runs: %d with more steps than periods; %d runs off: %d with work" % (
                         len(work), over_steps, len(off), off_worked)))
    out["reader"] = (("not given", "a second reader's mark is not computed by this program") if reader is None else
                     ("passed" if reader >= 19 else "ends" if reader < 15 else "between", "%d of 20" % reader))
    return out


def endless_or_ms(value):
    return "endless" if value is None else "%d ms" % value


def percent(value):
    if value is None:
        return "-"
    return "endless" if value == ENDLESS else "%+.1f %%" % (float(value - 1) * 100)


def told_words(table, host, where=lambda cell: True):
    """What the middle cell of `told` says beside the controller's (page, point 8)."""
    decide = [row for c, row in table.items() if c.host == host and where(c) and deciding(c)
              and is_clean(row, CONTROLLER) and is_clean(row, "told") and best_plain(row) is not None]
    if not decide:
        return ["told: no deciding cell"]
    gain = {w: middle([ratio(total_of(row[w], "on_time_person"), total_of(row[best_plain(row)], "on_time_person"))
                       for row in decide]) for w in (CONTROLLER, "told")}
    low, told_low = gain[CONTROLLER] < Fraction(105, 100), gain["told"] < Fraction(105, 100)
    if low:
        says = ("the question ends: knowing the room is worth under 5 %" if told_low else
                "this controller ends: knowing the room is worth something, and it did not get it")
    elif told_low:
        says = "the marks decide; the report must say how the controller beat one who knows"
    else:
        says = "the marks decide"
    return ["told, what knowing the room is worth to this ledger: %s over %d cells" % (percent(gain["told"]),
                                                                                      len(decide)),
            says, "as first registered (told under 5 %% in the middle cell): %s" % ("yes" if told_low else "no")]


def host_verdict(table, host, reader=None, where=lambda cell: True):
    """(verdict, {(losses, turns): lines}). The verdict is "passed", "ends", "open", or says that the
    page's two readings differ."""
    rows = [(c, row) for c, row in table.items() if c.host == host and where(c)]
    faults = [row[CONTROLLER]["fault"] for _, row in rows
              if isinstance(row.get(CONTROLLER), dict)]
    faults += [row[CONTROLLER_OFF]["fault"] for _, row in rows if isinstance(row.get(CONTROLLER_OFF), dict)]
    got, verdicts = {}, {}
    for losses in LOSS_READINGS:
        for turns_read in TURN_READINGS:
            lines = got[(losses, turns_read)] = lines_of_verdict(table, host, reader, losses, turns_read, where)
            states = [state for state, _ in lines.values()]
            verdicts[(losses, turns_read)] = ("ends" if faults or "ends" in states
                                              else "passed" if all(s == "passed" for s in states) else "open")
    if len(set(verdicts.values())) == 1:
        verdict = verdicts[(LOSS_READINGS[0], TURN_READINGS[0])]
    else:
        verdict = "none: the page reads two ways here (" + "; ".join(
            "%s, %s: %s" % (a, b, v) for (a, b), v in sorted(verdicts.items())) + ")"
    return verdict, got


def halves():
    """The parts of the cells that are judged apart too. A room that never changes is in both."""
    for consequence in CONSEQUENCES:
        yield consequence, lambda c, k=consequence: c.consequence in (None, k)
    for line in LINES:
        yield "a line of %d" % line, lambda c, n=line: c.line == n


def verdict_text(table, reader=None):
    """The registered verdict, host by host. It reads no figure that only stands beside it."""
    out = []
    for host in HOSTS:
        rows = [(c, row) for c, row in table.items() if c.host == host]
        if not rows:
            continue
        verdict, got = host_verdict(table, host, reader)
        out.append("HOST %s: %s" % (host, verdict))
        for way in (CONTROLLER, CONTROLLER_OFF):
            for _, row in rows:
                if isinstance(row.get(way), dict):
                    out.append("  a condition failed, %s: %s" % (way, row[way]["fault"]))
                    break
        left = sorted({w for _, row in rows for w in WAYS if isinstance(row.get(w), dict)})
        if left:
            out.append("  plain ways left out of the best where a condition failed: %s" % ", ".join(left))
        first = got[(LOSS_READINGS[0], TURN_READINGS[0])]
        for name, (state, words) in first.items():
            others = {(lines[name][0], lines[name][1]) for lines in got.values()} - {(state, words)}
            out.append("  %-6s %-9s %s" % (name, state, words))
            for other_state, other in sorted(others):
                out.append("  %-6s %-9s %s (the other reading)" % (name, other_state, other))
        out.extend("  " + line for line in told_words(table, host))
        for title, where in halves():
            alone = host_verdict(table, host, reader, where)[0]
            out.append("  %s alone: %s%s" % (title, alone, "" if alone == verdict else
                                             " -- ANOTHER VERDICT THAN THE WHOLE"))
        decide = [(c, row) for c, row in rows if deciding(c) and is_clean(row, CONTROLLER)
                  and best_plain(row) is not None]
        for c, row in decide:                      # VQ-371: the shortest time stands beside the rival's
            out.append("  99 of 100 in %s: controller %s, rival %s, shortest of any plain way %s" % (
                cell_name(c), endless_or_ms(time_99(row[CONTROLLER])), endless_or_ms(rival_99(row)),
                endless_or_ms(shortest_99(row))))
        for name in ("shape", "age", "load", "depth"):
            for value in sorted({getattr(c, name) for c, _ in decide}, key=repr):
                gain = middle([ratio(total_of(row[CONTROLLER], "on_time_person"),
                                     total_of(row[best_plain(row)], "on_time_person"))
                               for c, row in decide if getattr(c, name) == value])
                out.append("  middle of people's gain, %s %s: %s" % (name, value, percent(gain)))
    return "".join(line + "\n" for line in out)


# ---------------------------------------------------------------- the figures beside the verdict

REFUSALS = ("never_fits", "line_full", "closing", "down")


def summed(records, name):
    """The figures of several runs as one: the counts added, the times pooled."""
    figs = [r["figures"][name] for r in records]
    out = {part: {o: sum(f[part][o] for f in figs) for o in OUTCOMES} for part in ("all", "first")}
    out["tenants"] = [{o: sum(f["tenants"][t][o] for f in figs) for o in OUTCOMES}
                      for t in range(len(figs[0]["tenants"]))]
    out["hist"] = pooled([f for f in figs], "hist")
    return out


def share(counts):
    return "-" if not counts["asked"] else "%.2f %%" % (100.0 * counts["on_time"] / counts["asked"])


def shown(value):
    return "not reached" if value is None else "%d ms" % value


def figures_of(records, name, large):
    """The lines for one class of one group of runs."""
    f = summed(records, name)
    a, first = f["all"], f["first"]
    times = [shown(asked_percentile(f["hist"], a["asked"], q)) for q in (50, 95, 99)]
    finished = asked_percentile(f["hist"], sum(f["hist"].values()), 99)
    out = ["%s: asked %d, on time %s; first askings %d, on time %s"
           % (name, a["asked"], share(a), first["asked"], share(first)),
           "%s others: late %d, refused %s, cancelled %d, lost %d, never done %d already late and %d still in time"
           % (name, a["late"], " ".join("%s %d" % (k, a[k]) for k in REFUSALS), a["cancelled"], a["lost"],
              a["never_late"], a["never_open"]),
           "%s times of 50, 95, 99 of all asked: %s, %s, %s; 99 of finished: %s" % (
               name, times[0], times[1], times[2], "-" if finished is None else "%d ms" % finished)]
    if large:
        shares = [(100.0 * t["on_time"] / t["asked"]) if t["asked"] else None for t in f["tenants"]]
        known = [s for s in shares if s is not None]
        out.append("%s by tenant: %s; lowest %s" % (name, " ".join(
            "%d%s:%s" % (i, "(greedy)" if i == 0 else "", "-" if s is None else "%.2f %%" % s)
            for i, s in enumerate(shares)), "-" if not known else "%.2f %%" % min(known)))
    return out


def figures_text(table):
    """What stands beside the verdict and decides nothing (page, "Added 24 December 2026, S8-T28")."""
    out = ["THE FIGURES BELOW DECIDE NOTHING."]
    ways = [w for w in ALL_WAYS if any(is_clean(row, w) for row in table.values())]
    for cell, row in table.items():
        for way in ways:
            if is_clean(row, way):
                for r in row[way]:
                    for name in ("person", "background"):
                        for line in figures_of([r], name, cell.host == "large"):
                            out.append("run %s %s seed %d %s" % (cell_name(cell), way, r["seed"], line))
    groups = [("all cells", lambda c: True)] + list(halves())
    for host in HOSTS:
        for title, where in groups:
            for way in ways:
                records = [r for c, row in table.items() if c.host == host and where(c) and is_clean(row, way)
                           for r in row[way]]
                if not records:
                    continue
                out.append("host %s, %s, %s the process was ended %d times in %d runs" % (
                    host, title, way, total_of(records, "ended"), len(records)))
                for name in ("person", "background"):
                    out.extend("host %s, %s, %s %s" % (host, title, way, line)
                               for line in figures_of(records, name, host == "large"))
        rows = [(c, row) for c, row in table.items() if c.host == host and deciding(c)
                and is_clean(row, CONTROLLER) and best_plain(row) is not None]
        if not rows:
            continue
        for title, where in groups:
            apart = []
            for c, row in rows:
                if not where(c):
                    continue
                mine, best = row[CONTROLLER], row[best_plain(row)]
                a, b = time_99(mine), time_99(best)
                mine_share, best_share = shares_of(mine), shares_of(best)
                if a is not None and (b is None or a < b) and mine_share < best_share:
                    apart.append((best_share - mine_share, cell_name(c), mine_share, best_share, a, b))
            out.append("host %s, %s: shorter registered 99 and lower share on time in %d deciding cells%s" % (
                host, title, len(apart), "" if not apart else "; worst %s: %.2f %% against %.2f %%, %s against %s"
                % ((max(apart)[1],) + tuple(100.0 * float(x) for x in max(apart)[2:4])
                   + tuple("endless" if t is None else "%d ms" % t for t in max(apart)[4:]))))
            chosen = sorted(((ratio(total_of(row[CONTROLLER], "on_time_person"),
                                    total_of(row[best_plain(row)], "on_time_person")), cell_name(c), c, row)
                             for c, row in rows if where(c)), key=lambda item: (item[0], item[1]))
            for _, name, c, row in chosen[(len(chosen) - 1) // 2:len(chosen) // 2 + 1]:
                out.append("host %s, %s: middle cell %s in shares: controller %.2f %%, best plain (%s) %.2f %%" % (
                    host, title, name, 100.0 * float(shares_of(row[CONTROLLER])), best_plain(row),
                    100.0 * float(shares_of(row[best_plain(row)]))))
    return "".join(line + "\n" for line in out)


def shares_of(records):
    """The share of people's asked work that was on time, as a fraction."""
    on = sum(r["figures"]["person"]["all"]["on_time"] for r in records)
    asked = sum(r["figures"]["person"]["all"]["asked"] for r in records)
    return Fraction(on, asked) if asked else Fraction(0)


def report(table, out=print, reader=None, figures=True):
    """The figures, then the registered verdict, which is the same bytes with and without them."""
    check_rival()
    if figures:
        out(figures_text(table), end="")
    out(verdict_text(table, reader), end="")


# ---------------------------------------------------------------- the program

def print_table(out=print):
    out("THE INVENTED TABLE: every number in it is invented and measured by nobody.")
    out("%-9s %9s %7s %7s %7s %6s  %s" % ("kind", "ms", "small", "middle", "large", "held", "class"))
    for kind, (ms, small, middle, large, held) in TABLE.items():
        cls = "-" if kind == "handle" else "person" if CLASS_OF[kind] == PERSON else "background"
        out("%-9s %9d %7s %7s %7s %5d%%  %s" % (kind, ms, "%d MiB" % small, "%d MiB" % middle,
                                             "%d MiB" % large, held, cls))
    for h in HOSTS.values():
        out("host %-6s %2d workers, %2d handles, %d tenants, ceiling %d MiB"
            % (h.name, h.workers, h.handles, h.tenants, h.ceiling // MIB))
    out("phases of %d s; a question is on time within %d ms, a slice within %d ms"
        % (PHASE_MS // 1000, PERSON_ON_TIME_MS, SLICE_ON_TIME_MS))


# The timing mode (page, "The proposed order of work", step 2): seconds and memory, and nothing of any
# outcome. Its seeds are used for nothing else.
TIMING_SEEDS = (81001, 81002, 81003)
TIMING_ROOMS = {"never": ("never changing", "never", None, None),
                "slowed": ("jolts to 50 %, slowed", "jolts", 50, "slowed"),
                "ended": ("jolts to 50 %, ended", "jolts", 50, "ended")}
TIMING_BG, TIMING_LINE, TIMING_SETTING = 20, 2, 1
GRID_ROOMS = {"never": 1, "slowed": 12, "ended": 12}    # shapes of the grid that each stands for, of 25


def refuse_for_timing(seeds):
    bad = [seed for seed in seeds if seed in REGISTERED_SEEDS or seed in TRIAL_SEEDS]
    if bad:
        raise Locked("the timing takes no registered seed and none of the trial's: %s" % bad)


def time_group(host, room, seeds, phase_ms, bg=TIMING_BG):
    """In a process of its own: every load and plain way of one host, room and share of background
    work, each seed. Only the number of runs, their seconds and the largest memory of the process
    come out."""
    import resource
    import time
    refuse_for_timing(seeds)
    if bg not in BG_SHARES:
        raise ValueError("a share of background work of %r %% is not one of the grid's: %s" % (bg, BG_SHARES))
    _, shape, depth, consequence = TIMING_ROOMS[room]
    runs, seconds = 0, 0.0
    for load in LOADS:
        cell = Cell(host, shape, depth, 0, load, bg, consequence, TIMING_LINE)
        for way in WAYS:
            for seed in seeds:
                began = time.perf_counter()
                simulate(cell, way, TIMING_SETTING, seed, phase_ms=phase_ms)
                seconds += time.perf_counter() - began
                runs += 1
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {"runs": runs, "seconds": seconds,
            "peak_bytes": peak if sys.platform == "darwin" else peak * 1024}


def group_in_a_child(host, room, seeds, phase_ms, bg=TIMING_BG):
    import subprocess
    done = subprocess.run([sys.executable, __file__, "--time-group", host, room, "--seeds",
                           ",".join(map(str, seeds)), "--phase-s", str(phase_ms // 1000), "--bg", str(bg)],
                          stdout=subprocess.PIPE, check=True, universal_newlines=True)
    return json.loads(done.stdout)


def runs_of_the_grid():
    """The runs the registered grid asks: of the plain ways, of the controller, with it off, and all."""
    distinct = len({work_key(c) for c in cells()})
    plain = distinct * len(WAYS) * (len(SETTINGS["told"]) * len(CHOOSE_SEEDS) + len(JUDGE_SEEDS))
    controlled = len(cells()) * (len(SETTINGS[CONTROLLER]) * len(CHOOSE_SEEDS) + len(JUDGE_SEEDS))
    off = distinct * len(JUDGE_SEEDS)
    return plain, controlled, off, plain + controlled + off


def arithmetic(means, out=print):
    """The hours of the registered grid from the mean seconds of a run, {host: {room: seconds}}."""
    plain, controlled, off, every = runs_of_the_grid()
    out("{:,} cells: {:,} runs of the six plain ways, {:,} of the controller, {:,} with it off = {:,} runs "
        "(arithmetic)".format(len(cells()), plain, controlled, off, every))
    flat = [value for rooms in means.values() for value in rooms.values()]
    mean = sum(flat) / len(flat)
    out("at a mean of %.3f s a run: %.0f h of one core (arithmetic)" % (mean, every * mean / 3600))
    weighed = sum(sum(rooms[r] * n for r, n in GRID_ROOMS.items()) / sum(GRID_ROOMS.values())
                  for rooms in means.values()) / len(means)
    out("at %.3f s a run, the rooms weighed as the grid has them (never %d, slowed %d, ended %d of %d): "
        "%.0f h of one core (arithmetic)" % ((weighed,) + tuple(GRID_ROOMS.values())
                                             + (sum(GRID_ROOMS.values()), every * weighed / 3600)))


def timing(hosts=tuple(HOSTS), seeds=TIMING_SEEDS, phase_ms=PHASE_MS, out=print, run_group=group_in_a_child):
    """Seconds and the largest memory for each host and consequence, then the arithmetic."""
    refuse_for_timing(seeds)
    means = {}
    for host in hosts:
        means[host] = {}
        for room, (title, *_) in TIMING_ROOMS.items():
            got = run_group(host, room, seeds, phase_ms)
            means[host][room] = got["seconds"] / got["runs"]
            out("host %s, %s: %d runs, %.1f s in all, %.3f s a run, largest memory %.0f MiB"
                % (host, title, got["runs"], got["seconds"], means[host][room], got["peak_bytes"] / 2 ** 20))
    arithmetic(means, out)
    return means


def shares_arithmetic(means, out=print):
    """The hours of the registered grid said three ways from the mean seconds of a run,
    {share: {host: {room: seconds}}}: at the share of `--time` alone, at the plain mean over the
    shares, and with rooms and shares weighed as the grid has them."""
    every = runs_of_the_grid()[3]
    for share, hosts in means.items():
        values = [value for rooms in hosts.values() for value in rooms.values()]
        out("at a share of %d %%: a mean of %.3f s a run over the hosts and rooms (arithmetic)"
            % (share, sum(values) / len(values)))
    out("at a share of %d %% alone, as `--time` says it (arithmetic):" % TIMING_BG)
    arithmetic(means[TIMING_BG], out)
    flat = [value for hosts in means.values() for rooms in hosts.values() for value in rooms.values()]
    mean = sum(flat) / len(flat)
    out("at a mean of %.3f s a run over the %d shares: %.0f h of one core (arithmetic)"
        % (mean, len(means), every * mean / 3600))
    at_share = dict.fromkeys(means, 0)
    for c in cells():
        at_share[c.bg] += 1
    total = sum(at_share.values())
    weighed = 0.0
    for share, hosts in means.items():
        of_share = sum(sum(rooms[r] * n for r, n in GRID_ROOMS.items()) / sum(GRID_ROOMS.values())
                       for rooms in hosts.values()) / len(hosts)
        weighed += of_share * at_share[share] / total
    counted = ", ".join("{:,} at {} %".format(n, share) for share, n in at_share.items())
    out("at {:.3f} s a run, rooms and shares weighed as the grid has them (never {}, slowed {}, ended {} of {}; "
        "of {:,} cells {}): {:.0f} h of one core (arithmetic)".format(
            weighed, *GRID_ROOMS.values(), sum(GRID_ROOMS.values()), total, counted, every * weighed / 3600))


def time_shares(hosts=tuple(HOSTS), seeds=TIMING_SEEDS, phase_ms=PHASE_MS, out=print, run_group=group_in_a_child):
    """`timing` at every share of background work of the grid: seconds and the largest memory for
    each host, consequence and share, then the arithmetic. Nothing of any outcome."""
    refuse_for_timing(seeds)
    means = {share: {host: {} for host in hosts} for share in BG_SHARES}
    for host in hosts:
        for room, (title, *_) in TIMING_ROOMS.items():
            for share in BG_SHARES:
                got = run_group(host, room, seeds, phase_ms, share)
                means[share][host][room] = got["seconds"] / got["runs"]
                out("host %s, %s, share %d %%: %d runs, %.1f s in all, %.3f s a run, largest memory %.0f MiB"
                    % (host, title, share, got["runs"], got["seconds"], means[share][host][room],
                       got["peak_bytes"] / 2 ** 20))
    shares_arithmetic(means, out)
    return means


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--table", action="store_true", help="print the invented table")
    parser.add_argument("--cells", action="store_true", help="list the 9,000 cells")
    parser.add_argument("--time", action="store_true",
                        help="seconds and memory alone: seeds %d to %d" % (TIMING_SEEDS[0], TIMING_SEEDS[-1]))
    parser.add_argument("--time-shares", action="store_true",
                        help="as --time, at every share of background work of the grid")
    parser.add_argument("--time-group", nargs=2, metavar=("HOST", "ROOM"), help=argparse.SUPPRESS)
    parser.add_argument("--seeds", help=argparse.SUPPRESS)
    parser.add_argument("--run", choices=WAYS, help="one run of one way in one cell")
    parser.add_argument("--host", choices=list(HOSTS), default="middle")
    parser.add_argument("--shape", choices=SHAPES, default="jolts")
    parser.add_argument("--depth", type=int, choices=DEPTHS, default=50)
    parser.add_argument("--age", type=int, choices=[a for a in AGES if a is not None], default=0)
    parser.add_argument("--load", type=float, choices=LOADS, default=0.9)
    parser.add_argument("--bg", type=int, choices=BG_SHARES, default=20)
    parser.add_argument("--consequence", choices=CONSEQUENCES, default="slowed")
    parser.add_argument("--line", type=int, choices=LINES, default=2)
    parser.add_argument("--setting", type=int, choices=range(4), default=1)
    parser.add_argument("--seed", type=int, default=7001, help="not a registered seed and not one of the trial's")
    parser.add_argument("--phase-s", type=int, default=PHASE_MS // 1000, help="shorter phases for a smoke run")
    parser.add_argument("--log", action="store_true", help="with --run: print the log instead of the figures")
    parser.add_argument("--play-back", metavar="FILE", help="run a log again and compare the bytes")
    args = parser.parse_args(argv)
    check_rival()
    grid = cells()
    if args.play_back:
        with open(args.play_back, encoding="utf-8", newline="") as f:
            try:
                same = play_back(f.read())
            except Locked as locked:
                print("REFUSED: %s" % locked)
                return 1
        print("the same bytes" if same else "REFUSED: the log does not play back")
        return 0 if same else 1
    if args.cells:
        for c in grid:
            print(c.host, c.shape, c.depth, c.age, c.load, c.bg, c.consequence, c.line)
        print("%d cells" % len(grid))
        return 0
    if args.time:
        timing(phase_ms=args.phase_s * 1000)
        return 0
    if args.time_shares:
        time_shares(phase_ms=args.phase_s * 1000)
        return 0
    if args.time_group:
        seeds = tuple(int(x) for x in args.seeds.split(",")) if args.seeds else TIMING_SEEDS
        try:
            got = time_group(args.time_group[0], args.time_group[1], seeds, args.phase_s * 1000, args.bg)
        except Locked as locked:
            print("REFUSED: %s" % locked)
            return 1
        print(json.dumps(got))
        return 0
    if args.run:
        depth = None if args.shape == "never" else args.depth
        cell = Cell(args.host, args.shape, depth, args.age, args.load, args.bg,
                    None if args.shape == "never" else args.consequence, args.line)
        try:
            out, log = simulate(cell, args.run, args.setting, args.seed, phase_ms=args.phase_s * 1000, log=args.log)
        except Fault as fault:
            print("FAULT: %s" % fault)
            return 1
        except Locked as locked:
            print("REFUSED: %s" % locked)
            return 1
        print(log if args.log else json.dumps(out, indent=1, sort_keys=True), end="" if args.log else "\n")
        return 0
    print_table()
    print("%d cells" % len(grid))
    return 0


if __name__ == "__main__":
    sys.exit(main())
