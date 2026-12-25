#!/usr/bin/env python3
"""HYP-6, step 6a, first part: a ledger of resources under a room that changes, simulated.

The page docs/vision/research-track/hyp-6-a-target-that-moves.md is the specification and
docs/vision/design/resources-across-work.md gives the ledger. Here are the ledger, the
invented work, the simulator with a clock of its own and every plain way of setting the
ledger's target: hand, static, schedule, ceiling-low, ceiling-mean and told. No
controller is written here; the way `controller` (with `simulate(..., controller=...)`)
is the one place where one would be handed four numbers at the start and then its
readings. Nothing here uses the 20 registered seeds, and `simulate` refuses them unless
told otherwise.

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
import random
import sys
from collections import deque, namedtuple

# ---------------------------------------------------------------- the registered seeds

CHOOSE_SEEDS = tuple(range(101, 111))      # ten to choose settings
JUDGE_SEEDS = tuple(range(111, 121))       # ten to judge
REGISTERED_SEEDS = CHOOSE_SEEDS + JUDGE_SEEDS
OPEN_CHOOSING, OPEN_JUDGING = "choosing", "judging"     # the two words that open them


class Locked(ValueError):
    """A registered seed, and not the word that opens it."""


def opened_by(seed, word):
    """The word under which `seed` is used: "" for a seed that is not registered,
    else `word` where it is the one for that seed. Raises `Locked` where it is not."""
    for seeds, its_word in ((CHOOSE_SEEDS, OPEN_CHOOSING), (JUDGE_SEEDS, OPEN_JUDGING)):
        if seed in seeds:
            if word != its_word:
                raise Locked("seed %d is a registered seed for %s: kept for the registered run, "
                             "and used only with the word %r" % (seed, its_word, its_word))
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
                 open_seeds=None):
        if way not in ALL_WAYS:
            raise ValueError("no such way: %s" % way)
        self.opened = opened_by(seed, open_seeds)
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
                lost += 1
            ticket.state = ENDED
        self.unfinished.clear()
        del self.running[:]
        self.due.clear()
        self.released_twice_before += self.ledger.released_twice
        self.ledger = self.new_ledger()
        self.open = [None] * self.host.handles
        self.busy = [0] * self.host.handles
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
        if self.down:
            c["refused_%s_down" % self.name_of(kind)] += 1
            if self.log is not None:
                self.log.append("X %d %d down" % (self.now, job.number))
            return
        self.unfinished[job.number] = job
        ticket = job.ticket = Ticket(self.kib[kind], job.tenant, job.cls, job)
        self.ledger.enter(ticket)
        if ticket.state == REFUSED:
            del self.unfinished[job.number]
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
        if on_time:
            self.counts["on_time_%s" % name] += 1
            if not over_while:
                self.counts["within_%s" % name] += 1

    def cancel(self, job):
        ticket = job.ticket
        if ticket.state not in (WAITING, LET_IN):
            return
        self.counts["cancelled"] += 1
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
        return self.result()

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
    (`open_seeds`): the header's own word opens nothing."""
    try:
        head = json.loads(text.split("\n", 1)[0][2:])
        opened_by(head["seed"], kw.get("open_seeds"))
        cell = Cell(*head["cell"])
        _, again = simulate(cell, head["way"], head["setting"], head["seed"], log=True, phase_ms=head["phase_ms"],
                            phases=head["phases"], period_ms=head["period_ms"], **kw)
    except Locked:
        raise
    except (ValueError, KeyError, TypeError, IndexError, Fault):
        return False
    return again == text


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


TIMING_CELLS = [(s, d, load, bg) for load in LOADS for s, d, bg in
                (("never", None, 20), ("slowly", 50, 0), ("jolts", 25, 50), ("steps", 75, 20), ("planned", 50, 20))]


def time_runs(hosts, ways, phase_ms, count, first_seed, out=print):
    """Median seconds of `count` runs of each host, over loads, shapes and ways; wall time
    is read here, around a run, and nowhere inside one."""
    import time
    medians = {}
    for host in hosts:
        took = []
        for n in range(count):
            shape, depth, load, bg = TIMING_CELLS[n % len(TIMING_CELLS)]
            cell = Cell(host, shape, depth, 0, load, bg)
            way = ways[n % len(ways)]
            began = time.perf_counter()
            simulate(cell, way, 1, first_seed + n, phase_ms=phase_ms)
            took.append(time.perf_counter() - began)
            out("  %s %s %s depth=%s load=%s bg=%d seed %d: %.2f s"
                % (host, way, shape, depth, load, bg, first_seed + n, took[-1]))
        took.sort()
        medians[host] = ((took[(count - 1) // 2] + took[count // 2]) / 2, sum(took) / count)
        out("%s: median %.2f s, mean %.2f s of %d runs" % ((host,) + medians[host] + (count,)))
    return medians


def arithmetic(medians, cores, out=print):
    """The full grid from the mean seconds of a run of each host."""
    ways = len(WAYS)
    per_cell = sum(m[1] for m in medians.values()) / len(medians)
    every = 2340 * ways * len(REGISTERED_SEEDS)
    out("2,340 cells x %d ways x 20 seeds = %d runs x %.2f s = %.0f h on one core, %.0f h on %d cores (arithmetic)"
        % (ways, every, per_cell, every * per_cell / 3600, every * per_cell / 3600 / cores, cores))
    distinct = len({work_key(c) for c in cells()})
    once = distinct * ways * len(REGISTERED_SEEDS)
    out("these ways read no signal, so the five ages are one run: %d cells, %d runs = %.0f h on one core, "
        "%.0f h on %d cores" % (distinct, once, once * per_cell / 3600, once * per_cell / 3600 / cores, cores))
    chosen = distinct * ways * (len(SETTINGS["told"]) * len(CHOOSE_SEEDS) + len(JUDGE_SEEDS))
    out("with the choosing (4 settings x 10 seeds, then 10 to judge): %d runs = %.0f h on one core, %.0f h on %d cores"
        % (chosen, chosen * per_cell / 3600, chosen * per_cell / 3600 / cores, cores))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--table", action="store_true", help="print the invented table")
    parser.add_argument("--cells", action="store_true", help="list the 9,000 cells")
    parser.add_argument("--time", type=int, metavar="N", help="time N runs of each host (seeds from --seed)")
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
    parser.add_argument("--seed", type=int, default=7001, help="not one of the 20 registered seeds")
    parser.add_argument("--phase-s", type=int, default=PHASE_MS // 1000, help="shorter phases for a smoke run")
    parser.add_argument("--log", action="store_true", help="with --run: print the log instead of the figures")
    parser.add_argument("--play-back", metavar="FILE", help="run a log again and compare the bytes")
    parser.add_argument("--cores", type=int, default=None, help="with --time: cores for the arithmetic")
    args = parser.parse_args(argv)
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
    if args.time is not None:
        if any(args.seed + n in REGISTERED_SEEDS for n in range(args.time)):
            parser.error("those seeds include registered ones")
        import os
        medians = time_runs(HOSTS, WAYS, args.phase_s * 1000, args.time, args.seed)
        arithmetic(medians, args.cores or os.cpu_count() or 1)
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
        print(log if args.log else json.dumps(out, indent=1, sort_keys=True), end="" if args.log else "\n")
        return 0
    print_table()
    print("%d cells" % len(grid))
    return 0


if __name__ == "__main__":
    sys.exit(main())
