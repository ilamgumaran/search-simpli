"""S8-T23: `scripts/research/moving_target.py`, step 6a of HYP-6, first part.

The ledger on cases worked by hand; each condition planted and caught; each plain way
on tiny scripts; the grid's count; playback to the same bytes; the place where a
controller would be handed its readings. No registered seed is run here: the seeds
are 9000 and up, the phases are cut short, and the work is invented."""

import importlib.util
import io
import json
import os
import subprocess
import tempfile
import time
import types
import unittest
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(f"research_{name}", REPO / "scripts" / "research" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mt = _load("moving_target")
MIB = mt.MIB
SHORT = 4000                     # ms a phase in the small runs
SEED = 9001


def cell(host="middle", shape="jolts", depth=25, age=0, load=1.2, bg=20, consequence="slowed", line=2):
    never = shape == "never"
    return mt.Cell(host, shape, None if never else depth, age, load, bg, None if never else consequence, line)


def run(c, way, setting=1, seed=SEED, **kw):
    kw.setdefault("phase_ms", SHORT)
    return mt.simulate(c, way, setting, seed, **kw)


class Ran(Exception):
    """The stand-in in the place of a run was reached."""


@contextmanager
def no_run():
    """A stand-in in the place of every run: it notes the seed and nothing is run. Every test
    that names a registered seed or one of the trial's stands inside it, so that no such seed is
    run even where the program's own refusal is broken."""
    made = []

    def stand_in(sim):
        made.append(sim.seed)
        raise Ran(sim.seed)

    before = mt.Simulator.run
    mt.Simulator.run = stand_in
    try:
        yield made
    finally:
        mt.Simulator.run = before


@contextmanager
def choosing_on(seeds):
    """Seeds of the test's own stand where the choosing seeds do, since `choose` takes no other;
    inside it `choose` needs the word as it does for the registered ones."""
    before = mt.CHOOSE_SEEDS
    mt.CHOOSE_SEEDS = tuple(seeds)
    try:
        yield
    finally:
        mt.CHOOSE_SEEDS = before


def keep_still(state, reading, now):
    """A stand-in, and no controller: it holds the target it was handed at the start."""
    return state, state["target"], "still"


def answers(value):
    """A stand-in, and no controller: it answers with a fixed number, whatever it reads."""
    def answer(state, reading, now):
        return state, value, "fixed"
    return answer


class Grid(unittest.TestCase):
    def test_9000_cells_the_set_of_the_page(self):
        """Made from the page alone: 3 hosts, 25 shapes, 5 ages, 4 loads, 3 shares, 2 lines."""
        shapes = [("never", None, None)]
        for shape in ("slowly", "steps", "jolts", "planned"):
            for depth in (75, 50, 25):
                for consequence in ("slowed", "ended"):
                    shapes.append((shape, depth, consequence))
        self.assertEqual(len(shapes), 25)
        expected = {(h, s, d, a, load, bg, c, n)
                    for h in ("small", "middle", "large") for s, d, c in shapes for a in (0, 1, 5, 30, None)
                    for load in (0.5, 0.9, 1.2, 2.0) for bg in (0, 20, 50) for n in (1, 2)}
        grid = mt.cells()
        self.assertEqual(len(grid), 9000)
        self.assertEqual({tuple(c) for c in grid}, expected)
        self.assertEqual(sum(c.shape == "never" for c in grid), 360)
        self.assertEqual(len({mt.work_key(c) for c in grid}), 1800)
        for way in ("hand", "ceiling-low"):
            self.assertEqual(len({mt.work_key(c, way) for c in grid}), 3 * 13 * 4 * 3 * 2)
        for way in ("static", "schedule", "ceiling-mean", "told"):
            self.assertEqual(len({mt.work_key(c, way) for c in grid}), 1800)
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(mt.main(["--cells"]), 0)
        self.assertEqual(out.getvalue().splitlines()[-1], "9000 cells")

    def test_the_registered_seeds_are_refused(self):
        """No registered seed is run here: the words are asked of `opened_by`, and the
        simulator is only ever given a wrong word, which it refuses before anything."""
        self.assertEqual(len(set(mt.CHOOSE_SEEDS)), 10)
        self.assertEqual(len(set(mt.JUDGE_SEEDS)), 10)
        self.assertEqual(len(set(mt.REGISTERED_SEEDS)), 20)
        self.assertNotIn(SEED, mt.REGISTERED_SEEDS)
        self.assertNotEqual(mt.OPEN_CHOOSING, mt.OPEN_JUDGING)
        for seed in mt.CHOOSE_SEEDS:
            self.assertEqual(mt.opened_by(seed, mt.OPEN_CHOOSING), mt.OPEN_CHOOSING)
        for seed in mt.JUDGE_SEEDS:                       # the word alone opens nothing
            with self.assertRaises(mt.Locked):
                mt.opened_by(seed, mt.OPEN_JUDGING)
        for seeds, other in ((mt.CHOOSE_SEEDS, mt.OPEN_JUDGING), (mt.JUDGE_SEEDS, mt.OPEN_CHOOSING)):
            for seed in seeds:
                for wrong in (None, other, "", True):
                    with no_run(), self.assertRaises(mt.Locked):
                        mt.Simulator(cell(), "told", 0, seed, open_seeds=wrong)
        self.assertEqual(mt.opened_by(SEED, None), "")
        self.assertEqual(mt.opened_by(SEED, mt.OPEN_JUDGING), "")

    def test_a_log_of_a_registered_run_is_refused_for_that_reason(self):
        """The header of an ordinary log is changed to say a registered seed; nothing is run."""
        _, log = run(cell(), "told", log=True, phases=["quiet"])
        self.assertIn('"opened": ""', log.split("\n")[0])
        head, rest = log.split("\n", 1)
        with no_run() as made:
            self.changed_logs_are_refused(head, rest)
        self.assertEqual(made, [])
        self.assertFalse(mt.play_back(log.replace('"opened": ""', '"opened": "judging"')))

    def changed_logs_are_refused(self, head, rest):
        for seeds, word in ((mt.CHOOSE_SEEDS, mt.OPEN_CHOOSING), (mt.JUDGE_SEEDS, mt.OPEN_JUDGING)):
            changed = head.replace('"seed": %d' % SEED, '"seed": %d' % seeds[0])
            changed = changed.replace('"opened": ""', '"opened": "%s"' % word)
            self.assertNotEqual(changed, head)
            with self.assertRaises(mt.Locked) as got:
                mt.play_back(changed + "\n" + rest)
            self.assertIn("registered seed for %s" % word, str(got.exception))
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "registered.log"
                path.write_text(changed + "\n" + rest, encoding="utf-8")
                out = io.StringIO()
                with redirect_stdout(out):
                    self.assertEqual(mt.main(["--play-back", str(path)]), 1)
                self.assertIn("registered seed for %s" % word, out.getvalue())

    def test_the_same_number_of_settings_for_every_way(self):
        self.assertEqual(sorted(mt.SETTINGS), sorted(mt.ALL_WAYS))
        self.assertEqual({len(v) for v in mt.SETTINGS.values()}, {4})
        self.assertEqual({len(set(v)) for v in mt.SETTINGS.values()}, {4})

    def test_the_table_is_printed_and_says_it_is_invented(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(mt.main(["--table"]), 0)
        text = out.getvalue()
        self.assertIn("invented", text)
        for kind in mt.TABLE:
            self.assertIn(kind, text)
        for i, host in enumerate(mt.HOSTS.values()):
            largest = max(row[i + 1] for k, row in mt.TABLE.items() if k != "handle")
            # one handle and the largest job fit in the deepest room
            self.assertLessEqual((mt.TABLE["handle"][i + 1] + largest) * MIB * 4, host.ceiling)


class ByHand(unittest.TestCase):
    def ledger(self, ceiling=100, **kw):
        return mt.Ledger(ceiling, kw.pop("tenants", (ceiling,)), **kw)

    def test_let_in_wait_and_release_once(self):
        led = self.ledger()
        a, b = led.ask(60), led.ask(60)
        self.assertEqual((a.state, b.state, led.held), (mt.LET_IN, mt.WAITING, 60))
        self.assertEqual(led.release(a), "released")
        self.assertEqual((b.state, led.held), (mt.LET_IN, 60))
        self.assertEqual(led.release(a), "already")
        self.assertEqual((led.held, led.released_twice), (60, 1))

    def test_refusals_by_reason(self):
        led = self.ledger(line_max=(1, 1))
        self.assertEqual(led.ask(101).reason, "never_fits")
        led.ask(100)
        led.ask(10)
        self.assertEqual(led.ask(10).reason, "line_full")
        self.assertEqual(led.close(), "closing")
        self.assertEqual(led.ask(1).reason, "closing")
        self.assertEqual(led.refused, {"never_fits": 1, "line_full": 1, "closing": 1})

    def test_cancelled_work_stays_counted_until_it_ends(self):
        led = self.ledger()
        a, b = led.ask(80), led.ask(80)
        self.assertEqual(led.cancel(b), "ended")
        self.assertEqual(led.cancel(a), "cancelling")
        self.assertEqual(led.held, 80)
        self.assertEqual(led.release(a), "released")
        self.assertEqual(led.held, 0)

    def test_pause_and_go_on(self):
        led = self.ledger()
        a = led.ask(60)
        self.assertEqual(led.pause(a), "released")
        self.assertEqual(led.held, 0)
        b = led.ask(70)
        self.assertEqual(led.go_on(a), mt.WAITING)
        led.release(b)
        self.assertEqual((a.state, led.held), (mt.LET_IN, 60))
        led.pause(a)
        self.assertEqual(led.cancel(a), "ended")
        self.assertEqual(led.go_on(a), "ended")

    def test_nothing_is_let_in_after_close(self):
        led = self.ledger()
        a = led.ask(60)
        led.pause(a)
        self.assertEqual(led.close(), "closed")
        self.assertEqual(led.go_on(a), mt.REFUSED)
        self.assertEqual((a.state, a.reason, led.held, led.running), (mt.REFUSED, "closing", 0, 0))
        self.assertEqual(led.refused["closing"], 1)

    def test_a_falling_target_stops_nothing(self):
        led = self.ledger()
        a = led.ask(60)
        self.assertEqual(led.set_target(30), "draining")
        self.assertEqual(a.state, mt.LET_IN)
        b = led.ask(20)
        self.assertEqual(b.state, mt.WAITING)
        led.release(a)
        self.assertEqual(b.state, mt.LET_IN)
        self.assertEqual(led.set_target(30), "reached")

    def test_a_lowered_ceiling_waits_for_the_work(self):
        led = self.ledger()
        a = led.ask(60)
        self.assertEqual(led.set_ceiling(40), "draining")
        self.assertEqual((led.ceiling, led.wanted_ceiling), (100, 40))
        self.assertEqual(led.ask(10).state, mt.WAITING)
        led.release(a)
        self.assertEqual(led.ceiling, 40)

    def test_a_full_tenant_holds_up_nobody(self):
        led = self.ledger(tenants=(50, 50))
        a, b, c = led.ask(40, 0), led.ask(40, 0), led.ask(40, 1)
        self.assertEqual([t.state for t in (a, b, c)], [mt.LET_IN, mt.WAITING, mt.LET_IN])
        self.assertEqual(b.passes, 0)

    def test_a_large_job_is_passed_twice_and_no_more(self):
        led = self.ledger()
        running = [led.ask(30), led.ask(30)]
        big = led.ask(60)
        small = [led.ask(30) for _ in range(3)]
        self.assertEqual([t.state for t in small], [mt.LET_IN, mt.WAITING, mt.WAITING])
        led.release(running[0])
        self.assertEqual([t.state for t in small], [mt.LET_IN, mt.LET_IN, mt.WAITING])
        self.assertEqual((big.state, big.passes), (mt.WAITING, 2))
        led.release(running[1])
        self.assertEqual(big.state, mt.WAITING)          # the room is kept for it
        self.assertEqual(small[2].state, mt.WAITING)
        led.release(small[0])
        self.assertEqual(big.state, mt.LET_IN)

    def test_after_ten_people_one_slice(self):
        order = []
        led = self.ledger(max_running=1, on_let_in=lambda t: order.append(t))
        first = led.ask(10)
        slices = [led.ask(10, cls=mt.BACKGROUND) for _ in range(2)]
        people = [led.ask(10) for _ in range(25)]
        current = first
        while led.running:
            led.release(current)
            current = order[-1]
            if current.state != mt.LET_IN:
                break
        kinds = "".join("b" if t in slices else "p" for t in order)
        self.assertEqual(kinds[:24], "p" * 11 + "b" + "p" * 10 + "b" + "p")

    def test_the_slots_are_the_workers(self):
        led = self.ledger(max_running=2)
        tickets = [led.ask(1) for _ in range(3)]
        self.assertEqual([t.state for t in tickets], [mt.LET_IN, mt.LET_IN, mt.WAITING])


class TwiceGivenBack(mt.Ledger):
    def release(self, ticket):
        if ticket.is_job and ticket.state == mt.LET_IN:
            self._count(ticket, -1)
        return super().release(ticket)


class GivenBackAtCancel(mt.Ledger):
    def cancel(self, ticket):
        state = ticket.state
        out = super().cancel(ticket)
        if state == mt.LET_IN:
            self._count(ticket, -1)
        return out


class OverTheTarget(mt.Ledger):
    def fits(self, ticket, limit):
        fits, need = super().fits(ticket, limit)
        return self.held + need <= limit * 2, need


class PeopleOnly(mt.Ledger):
    def _next(self):
        return super()._next() if self.lines[mt.PERSON] else None


class Faults(unittest.TestCase):
    def caught(self, ledger_class, words, c=None, way="ceiling-low", **kw):
        with self.assertRaises(mt.Fault) as got:
            run(c or cell(), way, ledger_class=ledger_class, **kw)
        self.assertIn(words, got.exception.what)
        self.assertEqual(got.exception.seed, SEED)
        self.assertGreater(got.exception.step, 0)

    def test_nothing_planted_no_fault(self):
        for way in mt.WAYS:
            run(cell("large"), way)

    def test_a_job_let_in_over_the_target(self):
        self.caught(OverTheTarget, "let in above the target")

    def test_the_ceiling_passed(self):
        """By hand: in the invented work the workers never hold as much as the ceiling."""
        class Anything(mt.Ledger):
            def fits(self, ticket, limit):
                return True, ticket.bytes

        led = Anything(100, (100,))
        watch = mt.Watch(SEED, 1)
        for _ in range(2):
            led.ask(60)
            watch.took(60, 0)
        with self.assertRaises(mt.Fault) as got:
            watch.step_check(led)
        self.assertIn("ceiling passed", got.exception.what)

    def test_a_release_counted_twice(self):
        self.caught(TwiceGivenBack, "count")

    def test_bytes_given_back_at_a_cancel(self):
        self.caught(GivenBackAtCancel, "differs", cell(load=2.0, shape="never", depth=None),
                    phases=["cancels"], phase_ms=60000)

    def test_a_job_never_let_in(self):
        self.caught(PeopleOnly, "not let in", cell(load=0.5, shape="never", depth=None))

    def test_a_file_shown_to_the_wrong_tenant(self):
        self.caught(None, "wrong tenant", cell("large"), route=lambda job: (job.handle + 1) % 40)

    def test_room_kept_for_a_job_that_cannot_fit_is_a_starved_job(self):
        """Rules 3 and 6 together, with a target under a job that has been passed twice:
        the reason the design has a floor."""
        led = mt.Ledger(100, (100,))
        watch = mt.Watch(SEED, 1)
        held = led.ask(50)
        big = led.ask(60)
        first = [led.ask(20), led.ask(20)]
        self.assertEqual(big.passes, 2)
        led.set_target(55)
        small = led.ask(5)
        for t in (held, *first):
            led.release(t)
        self.assertEqual((small.state, led.held), (mt.WAITING, 0))
        with self.assertRaises(mt.Fault):
            watch.starved(led, False)

    def test_a_target_between_the_largest_job_and_the_floor_is_caught(self):
        """The tester's case: 40 to 47 MiB under a floor of 48. A passed job whose handle is
        shut needs 48, the room is kept for it for good, and everything waits."""
        for target in (47, 44, 40):
            def low(state, reading, now, target=target):
                return state, target * MIB, "low"

            sim = mt.Simulator(cell("middle", "never", None, load=1.2, bg=0), "controller", 0, SEED,
                               controller=low, phase_ms=60000, phases=["surge", "common-rare"])
            sim.floor = 40 * MIB                 # the floor taken away, so that the watch is what must see it
            with self.assertRaises(mt.Fault) as got:
                sim.run()
            self.assertIn("not let in", got.exception.what, target)

    def test_the_plain_ways_keep_the_floor(self):
        sim = mt.Simulator(cell("middle", "jolts", 25), "told", 3, SEED, phase_ms=SHORT)
        self.assertEqual(sim.floor, 48 * MIB)
        for t, room in sim.room_points:
            sim.room = 0
            self.assertEqual(sim.target_of(t), 48 * MIB)
        sim.ledger.target = 64 * MIB
        self.assertEqual(sim.kept_handles(), 2)        # 48 + 2 x 8 = 64 MiB
        sim.ledger.target = sim.floor
        self.assertEqual(sim.kept_handles(), 0)


class TinyScripts(unittest.TestCase):
    """Middle host: handles of 8 MiB, two common questions (40 MiB, 150 ms) at once at 1.1 s;
    the room is whole for 1 s and then a quarter."""

    ROOM = [(0, 100), (1000, 25)]
    JOBS = [(1100, "common", 0, 150, None), (1100, "common", 1, 150, None)]

    def times(self, way, setting=0, shape="planned", consequence=None):
        c = cell("middle", shape, 25, load=0.5, bg=0, consequence=consequence)
        sim = mt.Simulator(c, way, setting, SEED, phases=["quiet"], phase_ms=2000, room=self.ROOM, offered=self.JOBS)
        out = sim.run()
        return sorted(sim.times[mt.PERSON]), out

    def test_told_and_ceiling_low_and_schedule_run_them_one_after_the_other(self):
        # told closes five of eight handles to make room, the second job's among them: it opens it again, 50 ms.
        # ceiling-low opened three at the start, as many as leave room for a job: nothing is closed.
        for way, expected in (("told", [150, 350]), ("schedule", [150, 350]), ("ceiling-low", [150, 300])):
            times, out = self.times(way)
            self.assertEqual(times, expected, way)
            self.assertEqual(out["over_room_promised_ms"], 0, way)
            self.assertEqual(out["on_time_person"], 1, way)

    def test_static_and_ceiling_mean_run_both_at_once_over_the_room(self):
        for way, setting in (("static", 3), ("ceiling-mean", 0)):
            times, out = self.times(way, setting)
            self.assertEqual(times, [150, 150], way)
            self.assertEqual(out["over_room_promised_ms"], 150, way)
            self.assertEqual(out["within_person"], 0, way)

    def test_slowed_those_over_the_room_take_three_times_as_long(self):
        for way, setting in (("static", 3), ("ceiling-mean", 0)):
            self.assertEqual(self.times(way, setting, consequence="slowed")[0], [450, 450], way)
        self.assertEqual(self.times("told", consequence="slowed")[0], [150, 350])

    def test_hand_keeps_one_handle_and_one_job(self):
        times, out = self.times("hand")
        self.assertEqual(times, [150, 350])
        self.assertEqual(out["over_room_promised_ms"], 0)

    def test_schedule_knows_nothing_of_a_surprise(self):
        times, _ = self.times("schedule", shape="jolts")
        self.assertEqual(times, [150, 150])                  # it holds the mean

    def test_a_rising_room_is_used_by_told_and_not_by_ceiling_low(self):
        self.ROOM = [(0, 25), (1000, 100)]
        self.assertEqual(self.times("told")[0], [150, 150])
        self.assertEqual(self.times("ceiling-low")[0], [150, 300])    # three handles open, room for one job


class Ways(unittest.TestCase):
    def test_a_room_that_never_changes_makes_the_fixed_targets_one(self):
        for host in mt.HOSTS:
            c = cell(host, "never", None)
            got = [run(c, way, 1, log=True) for way in ("ceiling-low", "ceiling-mean", "told", "schedule")]
            for out, log in got[1:]:
                self.assertEqual(out, got[0][0], host)
                self.assertEqual(log.split("\n")[1:], got[0][1].split("\n")[1:], host)

    def test_hand_and_ceiling_low_never_pass_the_room_and_static_does(self):
        for host in ("middle", "large"):
            c = cell(host)
            for way in ("hand", "ceiling-low"):
                for setting in range(4):
                    self.assertEqual(run(c, way, setting)[0]["over_room_promised_ms"], 0, (host, way, setting))
            self.assertGreater(run(c, "static", 3)[0]["over_room_promised_ms"], 0, host)

    def test_told_never_does_less_within_the_room_than_ceiling_low(self):
        for host in ("middle", "large"):
            for shape, depth in (("slowly", 50), ("jolts", 25), ("planned", 25), ("steps", 50)):
                for load in (0.9, 1.2):
                    c = cell(host, shape, depth, load=load)
                    told, low = (run(c, way)[0] for way in ("told", "ceiling-low"))
                    self.assertGreaterEqual(told["within_person"] + told["within_background"],
                                            low["within_person"] + low["within_background"], c)

    def test_the_age_of_the_signal_changes_no_plain_way(self):
        for way in mt.WAYS:
            first = run(cell(age=0), way, log=True)
            for age in (1, 5, 30, None):
                out, log = run(cell(age=age), way, log=True)
                self.assertEqual(out, first[0], (way, age))
                self.assertEqual(log.split("\n")[1:], first[1].split("\n")[1:], (way, age))

    def test_counts_add_up(self):
        for way in ("hand", "static", "told"):
            out = run(cell("large"), way)[0]
            for name in ("person", "background"):
                self.assertLessEqual(out["within_%s" % name], out["on_time_%s" % name])
                self.assertLessEqual(out["on_time_%s" % name], out["%s_done" % name])
                refused = sum(v for k, v in out.items() if k.startswith("refused_%s_" % name))
                self.assertLessEqual(out["%s_done" % name] + refused + out["never_done_%s" % name],
                                     out["offered_%s" % name])
            self.assertLessEqual(out["held_peak_kib"], out["promised_peak_kib"])
            self.assertLessEqual(out["held_mean_kib"], out["promised_mean_kib"])
            self.assertEqual(out["released_twice"], 0)
        self.assertEqual(run(cell(), "told")[0]["target_unsettled"], 0)
        self.assertGreater(run(cell(), "told")[0]["target_changes"], 0)
        self.assertEqual(run(cell(), "ceiling-mean")[0]["target_changes"], 0)

    def test_percentiles(self):
        values = list(range(1, 201))
        self.assertEqual([mt.percentile(values, q) for q in (50, 95, 99)], [100, 190, 198])
        self.assertEqual(mt.percentile([7], 99), 7)
        self.assertIsNone(mt.percentile([], 50))


class TheScript(unittest.TestCase):
    def test_eleven_phases_twice_the_second_time_drawn(self):
        c = cell()
        order = mt.phase_order(c, SEED)
        self.assertEqual(order[:11], list(mt.PHASES))
        self.assertEqual(sorted(order[11:]), sorted(mt.PHASES))
        self.assertNotEqual(order[11:], list(mt.PHASES))
        self.assertNotEqual(order[11:], mt.phase_order(c, SEED + 1)[11:])
        never = mt.phase_order(cell(shape="never", depth=None), SEED)
        self.assertEqual(len(never), 18)
        self.assertFalse(set(never) & {"halved", "pressure"})

    def test_every_phase_brings_its_own_work(self):
        c = cell("large", load=0.9, bg=20)
        order = mt.phase_order(c, SEED)
        jobs = list(mt.work(c, SEED, order, 20000))
        self.assertEqual([j[0] for j in jobs], sorted(j[0] for j in jobs))
        by_phase = [[j for j in jobs if j[0] // 20000 == i] for i in range(22)]
        for name, got in zip(order, by_phase):
            kinds = [j[1] for j in got]
            self.assertTrue(got, name)
            self.assertEqual(kinds.count("publish"), 40 if name == "published" else 0, name)
            self.assertEqual(any(j[4] is not None for j in got), name == "cancels", name)
            common = kinds.count("common") / max(1, sum(k in mt.QUESTIONS for k in kinds))
            if name == "slow":
                self.assertEqual({j[3] for j in got if j[1] == "rare"}, {180})
            if name == "common-rare":
                first = [j[1] for j in got if j[0] % 20000 < 10000]
                self.assertGreater(first.count("common"), first.count("rare"))
                self.assertNotIn("common", [j[1] for j in got if j[0] % 20000 >= 10000])
            if name == "steady":
                usual_writes = [j[1] for j in by_phase[order.index("missing")]].count("write")
                self.assertGreater(kinds.count("write"), 3 * max(1, usual_writes))
            if name == "tenants":
                greedy = sum(j[2] % 8 == 0 for j in got) / len(got)
                self.assertGreater(greedy, 0.5)
            self.assertLess(common, 0.8)
        quiet, usual, surge = (len(by_phase[order.index(n)]) for n in ("quiet", "steady", "surge"))
        self.assertLess(quiet * 3, usual)
        self.assertGreater(surge, usual)

    def test_the_load_offered_is_the_share_asked(self):
        for load in (0.5, 2.0):
            c = cell("large", load=load, bg=50)
            jobs = list(mt.work(c, SEED, ["missing"], 60000))
            person = sum(j[3] for j in jobs if j[1] in mt.QUESTIONS) / (16 * 60000)
            slices = sum(j[3] for j in jobs if j[1] in ("merge", "build")) / (16 * 60000)
            self.assertAlmostEqual(person, load / 2, delta=load / 20)
            self.assertAlmostEqual(slices, load / 2, delta=load / 10)

    def test_the_work_is_the_same_whatever_the_room_and_the_signal(self):
        a = list(mt.work(cell(), SEED, list(mt.PHASES), SHORT))
        for other in (cell(age=30), cell(shape="steps", depth=75)):
            self.assertEqual(list(mt.work(other, SEED, list(mt.PHASES), SHORT)), a)

    def room(self, shape, depth=25, seed=SEED, phases=("missing",) * 5):
        c = cell(shape=shape, depth=depth)
        return mt.room_points(c, seed, list(phases), mt.PHASE_MS)

    def test_the_five_ways_the_room_changes(self):
        true, _, total = self.room("never")
        self.assertEqual(true, [(0, 100)])
        self.assertEqual(total, 5 * mt.PHASE_MS)
        for shape, every in (("jolts", 5000), ("steps", 60000), ("slowly", 1000), ("planned", 300000)):
            for depth in mt.DEPTHS:
                true, planned, total = self.room(shape, depth)
                self.assertTrue(all(depth <= v <= 100 for _, v in true), (shape, depth))
                gaps = [b[0] - a[0] for a, b in zip(true[1:], true[2:])]
                self.assertTrue(all(g % every == 0 for g in gaps), shape)
                self.assertEqual(true, planned)
        slow = self.room("slowly")[0]
        self.assertEqual((min(v for _, v in slow), max(v for _, v in slow)), (25, 100))
        self.assertEqual({v for _, v in self.room("planned", 50)[0]}, {50, 100})

    def test_a_phase_with_a_room_of_its_own_counts_where_lower(self):
        true, planned, _ = self.room("planned", 75, phases=("halved", "pressure"))
        at = lambda points, t: [v for s, v in points if s <= t][-1]
        self.assertEqual(at(true, mt.PHASE_MS // 2), 50)
        self.assertEqual(at(true, mt.PHASE_MS + 1000), min(75, at(planned, mt.PHASE_MS + 1000)))
        lows = [mt.PHASE_MS + n * 40000 + 1000 for n in range(6)]
        self.assertTrue(all(at(true, t) <= 75 for t in lows))
        self.assertNotIn(50, {v for _, v in planned})

    def test_the_mean_room(self):
        self.assertEqual(mt.mean_room([(0, 100), (1000, 25)], 4000), 43)


class TheControllersPlace(unittest.TestCase):
    """No controller is written. Stand-ins, named as such, stand where one would."""

    def test_a_stand_in_that_holds_the_mean_equals_ceiling_mean(self):
        for host in ("middle", "large"):
            c = cell(host, age=5)
            plain, log = run(c, "ceiling-mean", log=True)
            sim = mt.Simulator(c, "controller", 1, SEED, phase_ms=SHORT, log=True, controller=keep_still)
            sim.static_value = sim.mean          # the number it is handed is the one ceiling-mean holds
            given = sim.run()
            self.assertEqual(plain, given, host)
            body = lambda lines: [line for line in lines[1:] if not line.startswith(("G ", "S "))]
            self.assertEqual(body(log.rstrip("\n").split("\n")), body(sim.log), host)
            self.assertGreater(sim.controller_calls, 0)

    def test_two_scripts_with_different_rooms_hand_over_the_same_start(self):
        starts = []
        for room, consequence in (([(0, 100)], "slowed"), ([(0, 25), (3000, 100)], "ended")):
            def look(state, reading, now):
                starts.append(dict(state))
                return state, state["target"], ""
            mt.Simulator(cell("middle", "planned", 25, consequence=consequence), "controller", 0, SEED,
                         phases=["surge"], phase_ms=8000, room=room, controller=look).run()
        self.assertEqual(starts[0], {"ceiling": 256 * MIB, "floor": 48 * MIB, "static": 224 * MIB,
                                     "target": 224 * MIB})
        self.assertTrue(all(s == starts[0] for s in starts))

    def test_the_static_value_of_each_host(self):
        got = [mt.Simulator(cell(h, "never", None), "told", 0, SEED, phase_ms=SHORT).static_value // MIB
               for h in ("small", "middle", "large")]
        self.assertEqual(got, [8, 224, 960])

    def test_off_it_is_never_called(self):
        def fail(state, reading, now):
            raise AssertionError("called")
        sim = mt.Simulator(cell(), "controller, off", 0, SEED, phase_ms=20000, controller=fail)
        out = sim.run()
        self.assertEqual((sim.controller_calls, sim.ticks, out["target_changes"]), (0, 0, 0))
        self.assertEqual(sim.target_points, [(0, sim.static_value)])
        with self.assertRaises(ValueError):
            mt.Simulator(cell(), "controller, off", 1, SEED)

    def test_only_the_controllers_way_takes_one_and_it_needs_one(self):
        for way in mt.WAYS:
            with self.assertRaises(ValueError):
                mt.Simulator(cell(), way, 0, SEED, controller=keep_still)
        with self.assertRaises(ValueError):
            mt.Simulator(cell(), "controller", 0, SEED)

    def test_a_target_outside_floor_and_ceiling_is_a_fault_and_is_not_cut(self):
        c = cell("middle", "never", None, load=2.0)
        for value in (48 * MIB - 1, 256 * MIB + 1):
            with self.assertRaises(mt.Fault) as got:
                run(c, "controller", 0, controller=answers(value), phase_ms=20000, phases=["surge"])
            self.assertIn("out of range", got.exception.what, value)
        for value in (48 * MIB, 256 * MIB):
            run(c, "controller", 0, controller=answers(value), phase_ms=20000, phases=["surge"])
        sim = mt.Simulator(c, "told", 0, SEED, phase_ms=SHORT)
        for value in (sim.floor - 1, sim.ledger.ceiling + 1):
            with self.assertRaises(mt.Fault):
                sim.set_target(value)

    def test_the_signal_has_the_age_the_cell_says(self):
        for age in (0, 1, 5, 30, None):
            seen = []

            def watch(state, reading, now, seen=seen):
                seen.append((now, reading))
                return state, state["target"], ""

            sim = mt.Simulator(cell(age=age), "controller", 1, SEED, phase_ms=20000, controller=watch,
                               phases=["surge", "missing", "surge"])
            sim.run()
            o = sim.offset
            self.assertEqual(sim.controller_calls, len(seen))
            self.assertGreater(len(seen), 20)
            for now, reading in seen:
                self.assertEqual(now % 1000, o)
                if reading.taken_at_ms is None:
                    self.assertEqual(reading.pressure, "unknown")
                    self.assertTrue(age is None or 20000 <= now < 40000 + 1000 * age or now < 1000 * age + o,
                                    (age, now))
                else:
                    self.assertEqual(now - reading.taken_at_ms, 1000 * age)
                    self.assertFalse(20000 <= now < 40000)
                    self.assertIn(reading.pressure, ("none", "some", "high"))

    def test_the_offset_is_drawn_by_the_seed_alone(self):
        offsets = {mt.Simulator(cell(age=a), w, i, SEED, phase_ms=SHORT, controller=c).offset
                   for a, w, i, c in ((0, "told", 0, None), (30, "controller", 3, keep_still),
                                      (None, "hand", 1, None))}
        self.assertEqual(len(offsets), 1)
        many = [mt.Simulator(cell(), "told", 0, s, phase_ms=SHORT).offset for s in range(SEED, SEED + 40)]
        self.assertTrue(all(1 <= o <= 999 for o in many))
        self.assertTrue(any(o > 500 for o in many), sorted(many))       # from the whole of the second
        self.assertGreater(len(set(many)), 20)

    def test_a_way_that_moves_is_logged_and_counted(self):
        def swing(state, reading, now):
            """A stand-in: up and down, whatever it reads."""
            high = state["ceiling"] if now // 1000 % 2 else state["ceiling"] // 2
            return state, high, "swing"

        c = cell("large", "never", None, load=2.0)
        out, log = run(c, "controller", controller=swing, log=True)
        self.assertGreater(out["target_changes"], 10)
        self.assertGreater(out["target_turns"], 10)
        self.assertIn(" swing ", log)

    def test_after_the_end_it_begins_at_its_start_again(self):
        seen = []

        def count(state, reading, now):
            """A stand-in that counts its own calls in its state."""
            state["n"] = state.get("n", 0) + 1
            seen.append((now, state["n"]))
            return state, state["target"], ""

        sim = mt.Simulator(cell("middle", "planned", 25, load=0.5, bg=0, consequence="ended"), "controller", 0, SEED,
                           phases=["quiet"], phase_ms=40000, controller=count,
                           room=[(0, 100), (1000, 1), (12000, 100)],
                           offered=[(500, "rare", 0, 30000, None), (21000, "rare", 1, 9000, None)])
        sim.run()
        self.assertEqual([n for now, n in seen if now >= 21000][0], 1)
        self.assertFalse([now for now, _ in seen if 11000 < now < 21000])     # down: no step
        self.assertGreater(sim.ticks, sim.controller_calls)


FALL = 1                          # per cent of the middle host's ceiling: every handle open is over it


class BeingOverTheRoom(unittest.TestCase):
    """The page, point 1. A middle host with one question of 100 ms from 1,000 ms; its handle is
    open from the start. The room is the test's own script."""

    def times(self, room, consequence="slowed", service=100, way="ceiling-mean", handle=0, **kw):
        c = cell("middle", "planned", 25, load=0.5, bg=0, consequence=consequence)
        sim = mt.Simulator(c, way, 0, SEED, phases=["quiet"], phase_ms=40000, room=room,
                           offered=[(1000, "rare", handle, service, None)], **kw)
        out = sim.run()
        return sim.times[mt.PERSON], out

    def test_slowed_a_job_of_100_over_for_30_ms_ends_at_120(self):
        times, out = self.times([(0, 100), (1010, FALL), (1040, 100)])
        self.assertEqual((times, out["over_room_held_ms"]), ([120], 30))

    def test_slowed_at_a_third_the_whole_time(self):
        self.assertEqual(self.times([(0, FALL)])[0], [300])
        self.assertEqual(self.times([(0, FALL)], service=300)[0], [900])     # slow storage and over: both

    def test_slowed_the_opening_of_a_handle_too(self):
        times, out = self.times([(0, FALL)], way="hand", handle=1)
        self.assertEqual((times, out["handle_opens"]), ([450], 2))

    def test_no_consequence_and_the_end_of_it_takes_the_time_it_takes(self):
        self.assertEqual(self.times([(0, FALL)], consequence=None)[0], [100])
        self.assertEqual(self.times([(0, FALL)], consequence="ended", service=100)[0], [100])

    def test_never_over_the_same_bytes_slowed_or_not(self):
        c = cell("middle", "never", None)
        plain = c._replace(shape="planned", depth=25)
        for way in ("ceiling-mean", "told"):
            logs = [mt.simulate(plain._replace(consequence=co), way, 1, SEED, log=True, phases=["surge", "cancels"],
                                phase_ms=20000, room=[(0, 100)])[1] for co in (None, "slowed", "ended")]
            self.assertEqual(logs[0].split("\n")[1:], logs[1].split("\n")[1:], way)
            self.assertEqual(logs[0].split("\n")[1:], logs[2].split("\n")[1:], way)

    def test_a_changing_room_needs_a_consequence(self):
        for consequence in (None, "slower"):
            with self.assertRaises(ValueError):
                mt.Simulator(cell()._replace(consequence=consequence), "told", 0, SEED)


def whole_account(out, name):
    """(offered, everything that can have become of it) for person or background."""
    refused = sum(out["refused_%s_%s" % (name, why)] for why in ("never_fits", "line_full", "closing", "down"))
    cancelled = out["cancelled"] if name == "person" else 0
    done = out["%s_done" % name]
    return out["offered_%s" % name], done + refused + cancelled + out["lost_%s" % name] + out["never_done_%s" % name]


class TheProcessIsEnded(unittest.TestCase):
    """The page, point 1, "ended". A middle host under `ceiling-mean`: all eight handles are open,
    so it is over the room whenever the test's script drops it to FALL per cent."""

    def sim(self, room, offered=(), **kw):
        c = cell("middle", "planned", 25, load=0.5, bg=0, consequence="ended")
        sim = mt.Simulator(c, "ceiling-mean", 0, SEED, phases=["quiet"], phase_ms=40000, room=room,
                           offered=list(offered), **kw)
        return sim, sim.run()

    def ended(self, *room):
        return self.sim([(0, 100)] + list(room))[1]["process_ended"]

    def test_10000_ms_over_and_not_9999(self):
        self.assertEqual(self.ended((1000, FALL), (10999, 100)), 0)
        self.assertEqual(self.ended((1000, FALL), (11000, 100)), 1)

    def test_a_gap_of_one_ms_starts_the_clock_anew(self):
        self.assertEqual(self.ended((1000, FALL), (6000, 100), (6001, FALL), (16000, 100)), 0)
        self.assertEqual(self.ended((1000, FALL), (6000, 100), (6001, FALL), (16001, 100)), 1)

    def test_what_ends_in_that_millisecond_is_done_and_then_it_is_ended(self):
        _, out = self.sim([(0, 100), (1000, FALL), (12000, 100)], [(500, "rare", 0, 10500, None)])
        self.assertEqual((out["process_ended"], out["person_done"], out["lost_person"]), (1, 1, 0))
        _, out = self.sim([(0, 100), (1000, FALL), (12000, 100)], [(500, "rare", 0, 10501, None)])
        self.assertEqual((out["process_ended"], out["person_done"], out["lost_person"]), (1, 0, 1))

    def test_down_for_10000_ms_and_then_as_at_the_start(self):
        jobs = [(500, "rare", 0, 30000, None), (11000, "rare", 1, 100, None), (20999, "rare", 2, 100, None),
                (21000, "rare", 3, 100, None)]
        sim, out = self.sim([(0, 100), (1000, FALL), (12000, 100)], jobs, log=True)
        self.assertEqual((out["lost_person"], out["refused_person_down"], out["person_done"]), (1, 2, 1))
        self.assertEqual(out["handle_opens"], 16)
        self.assertIn("D 11000 1", sim.log)
        self.assertIn("U 21000", sim.log)
        self.assertEqual(sim.ledger.held, 8 * sim.handle_kib)

    def test_a_cancel_due_in_the_millisecond_of_the_end_finds_it_ended(self):
        """Over from 1,000 ms, so ended at 11,000. A question asked at 500 and cancelled
        10,500 ms later is lost; one ms earlier it is cancelled, and asked again while down."""
        for after, expected in ((10500, (1, 0, 0)), (10499, (0, 1, 1))):
            _, out = self.sim([(0, 100), (1000, FALL), (12000, 100)], [(500, "rare", 0, 30000, after)])
            self.assertEqual(out["process_ended"], 1)
            self.assertEqual((out["lost_person"], out["cancelled"], out["refused_person_down"]), expected, after)

    def test_the_longest_wait_counts_those_lost_while_waiting(self):
        """Four jobs on four workers; a fifth asked at 600 still waits when all are lost at 11,000."""
        jobs = [(500, "rare", h, 30000, None) for h in range(4)] + [(600, "rare", 4, 100, None)]
        _, out = self.sim([(0, 100), (1000, FALL), (12000, 100)], jobs)
        self.assertEqual((out["lost_person"], out["person_longest_wait_ms"]), (5, 10400))

    def test_the_signal_is_read_while_down(self):
        """A signal 5 s old: the first ones after the process is up again were read while it was down."""
        seen = []

        def look(state, reading, now):
            """A stand-in that looks and holds."""
            seen.append((now, reading.taken_at_ms))
            return state, state["target"], ""

        c = cell("middle", "planned", 25, age=5, load=0.5, bg=0, consequence="ended")
        sim = mt.Simulator(c, "controller", 0, SEED, phases=["quiet"], phase_ms=40000, controller=look,
                           room=[(0, 100), (1000, FALL), (12000, 100)],
                           offered=[(100, "build", 0, 30000, None), (21000, "build", 1, 9000, None)])
        self.assertEqual(sim.run()["process_ended"], 1)
        after = [(now, taken) for now, taken in seen if now >= 21000]
        self.assertGreater(len(after), 5)
        self.assertEqual([taken for _, taken in after], [now - 5000 for now, _ in after])

    def test_told_moves_no_target_while_the_process_is_down(self):
        """Ended at 11,000 and up at 21,000; the room changes twice in between. There is no
        process and no ledger whose target could move."""
        c = cell("middle", "planned", 25, load=0.5, bg=0, consequence="ended")
        sim = mt.Simulator(c, "told", 0, SEED, phases=["quiet"], phase_ms=40000, log=True,
                           room=[(0, 100), (1000, FALL), (12000, 50), (14000, 75)],
                           offered=[(500, "build", 0, 30000, None)])
        out = sim.run()
        self.assertEqual(out["process_ended"], 1)
        moved = [line.split() for line in sim.log if line.startswith("T ")]
        self.assertEqual([x for x in moved if 11000 < int(x[1]) < 21000], [])
        self.assertEqual(moved[-1][1:5], ["21000", str(256 * MIB), str(192 * MIB), "start"])
        self.assertEqual(out["target_changes"], 1)                  # the fall at 1,000 and no other

    def test_after_a_restart_no_handle_was_used_yet(self):
        """Handles 0 and 1 are used before the end or not at all. After the restart two large
        questions need room, and idle handles are shut in the order 0, 1, 2 either way."""
        tail = [(25000, "common", 3, 60, None), (25000, "common", 4, 60, None)]
        room = [(0, 100), (1000, FALL), (12000, 40)]
        for before in ([(500, "rare", 0, 60, None), (600, "rare", 1, 60, None)], []):
            c = cell("middle", "planned", 25, load=0.5, bg=0, consequence="ended")
            sim = mt.Simulator(c, "ceiling-mean", 0, SEED, phases=["quiet"], phase_ms=60000, room=room,
                               offered=before + tail, log=True)
            self.assertEqual(sim.run()["process_ended"], 1)
            closed = [int(line.split()[2]) for line in sim.log if line.startswith("C ") and int(line.split()[1]) >= 25000]
            self.assertEqual(closed, [0, 1, 2], before)

    def test_the_first_change_after_a_restart_is_no_turn(self):
        """The target is raised before the end and lowered once after the restart."""
        def move(state, reading, now):
            """A stand-in: up to the ceiling before the end, down to the floor after it."""
            return state, state["ceiling"] if now < 11000 else state["floor"], "move"

        c = cell("middle", "planned", 25, load=0.5, bg=0, consequence="ended")
        sim = mt.Simulator(c, "controller", 0, SEED, phases=["quiet"], phase_ms=40000, controller=move,
                           room=[(0, 100), (1000, FALL), (12000, 100)],
                           offered=[(100, "build", 0, 30000, None), (21000, "build", 1, 30000, None)])
        out = sim.run()
        self.assertEqual((out["process_ended"], out["target_changes"], out["target_turns"]), (1, 2, 0))

    def test_offered_is_done_refused_cancelled_lost_or_never_done(self):
        seen = dict.fromkeys(("lost", "down", "cancelled"), 0)
        for way in ("static", "ceiling-mean"):
            c = cell("middle", "planned", 25, load=2.0, bg=50, consequence="ended")
            out, _ = mt.simulate(c, way, 1, SEED, phases=["cancels", "cancels"], phase_ms=40000,
                                 room=[(0, 100), (15000, FALL), (40000, 100)])
            for name in ("person", "background"):
                offered, became = whole_account(out, name)
                self.assertEqual(offered, became, (way, name))
                seen["lost"] += out["lost_%s" % name]
                seen["down"] += out["refused_%s_down" % name]
            seen["cancelled"] += out["cancelled"]
            self.assertEqual(out["offered_notes"], out["notes_found"] + out["lost_notes"] + out["notes_never_done"]
                             + sum(out["refused_notes_%s" % why] for why in ("never_fits", "line_full", "down")))
        self.assertTrue(all(seen.values()), seen)

    def test_told_ceiling_low_and_hand_are_never_ended_in_random_cells(self):
        """A claim of the page to be tested, not a property. `static` in the same cells shows
        that the cells can end a process."""
        ended = dict.fromkeys(("told", "ceiling-low", "hand", "static"), 0)
        for n, (host, shape) in enumerate((h, s) for h in ("middle", "large") for s in ("jolts", "steps", "slowly")):
            c = cell(host, shape, 25, load=1.2 if n % 2 else 2.0, consequence="ended")
            for way in ended:
                out, _ = run(c, way, n % 4, seed=SEED + n, phase_ms=30000,
                             phases=["surge", "halved", "pressure", "steady", "slow"])
                ended[way] += out["process_ended"]
        self.assertEqual((ended["told"], ended["ceiling-low"], ended["hand"]), (0, 0, 0))
        self.assertGreater(ended["static"], 0)


class ThePeoplesLine(unittest.TestCase):
    """The page, point 2: n x J people, 40 x J slices."""

    def jobs(self, host, percent):
        sim = mt.Simulator(cell(host, "never", None), "told", 0, SEED, phase_ms=SHORT)
        sim.ledger.target = sim.host.ceiling * percent // 100
        return sim.ledger.jobs(sim.ledger)

    def test_j_counts_the_one_handle(self):
        """63 % of 256 MiB is 161.28: beside one handle of 8, three of the largest job of 40
        fit (3.83); without the handle four would (4.03)."""
        self.assertEqual(self.jobs("middle", 63), 3)

    def test_j_by_hand_on_the_middle_and_the_large_host(self):
        self.assertEqual([self.jobs("middle", p) for p in (25, 50, 62, 75, 100)], [1, 3, 3, 4, 4])
        self.assertEqual([self.jobs("large", p) for p in (25, 50, 62, 75, 100)], [6, 12, 15, 16, 16])

    def test_the_line_is_n_times_j_and_the_slices_forty_times_j(self):
        for way in ("schedule", "ceiling-low", "ceiling-mean", "told"):
            for n in (1, 2):
                sim = mt.Simulator(cell("middle", "never", None, line=n), way, 0, SEED, phase_ms=SHORT)
                sim.ledger.target = 128 * MIB
                self.assertEqual((sim.ledger.line_limit(mt.PERSON), sim.ledger.line_limit(mt.BACKGROUND)),
                                 (3 * n, 120), (way, n))

    def test_static_by_the_workers_and_hand_by_its_questions_at_once(self):
        for n in (1, 2):
            c = cell("large", "jolts", 25, line=n)
            static = mt.Simulator(c, "static", 0, SEED, phase_ms=SHORT)
            self.assertEqual((static.ledger.line_limit(0), static.ledger.line_limit(1)), (16 * n, 640))
            hand = mt.Simulator(c, "hand", 3, SEED, phase_ms=SHORT)
            j = hand.ledger.max_running
            self.assertTrue(1 <= j < 16, j)
            self.assertEqual((hand.ledger.line_limit(0), hand.ledger.line_limit(1)), (n * j, 40 * j))

    def test_a_falling_target_sends_nobody_away_and_refuses_newcomers(self):
        sim = mt.Simulator(cell("middle", "never", None, line=2), "told", 0, SEED, phases=["quiet"], phase_ms=4000,
                           offered=[])
        ledger = sim.ledger
        ledger.running = ledger.max_running             # nothing is let in: they wait
        for _ in range(8):
            ledger.ask(16 * MIB)
        self.assertEqual(len(ledger.lines[mt.PERSON]), 8)
        ledger.target = 64 * MIB                        # J falls from 4 to 1, the line from 8 to 2
        self.assertEqual(len(ledger.lines[mt.PERSON]), 8)
        self.assertEqual(ledger.ask(16 * MIB).reason, "line_full")
        self.assertEqual(len(ledger.lines[mt.PERSON]), 8)


def counts(**kw):
    """A row of OUTCOMES, adding up."""
    row = dict.fromkeys(mt.OUTCOMES, 0)
    row.update(kw)
    row["asked"] = sum(v for k, v in row.items() if k != "asked")
    return row


def figures(on=0, late=0, line_full=0, tenants=1, hist=None):
    one = counts(on_time=on, late=late, line_full=line_full)
    part = {"all": one, "first": one, "tenants": [one] * tenants, "hist": hist or {}}
    return {"person": part, "background": {"all": counts(), "first": counts(), "tenants": [counts()] * tenants,
                                           "hist": {}}}


def rec(on=100, back=10, over=0, p99=100, turns=0, stopped=False, calls=1, ticks=2, run_ms=600000, seed=9001, **kw):
    """One record as the grid keeps it, made by hand."""
    return {"seed": seed, "on_time_person": on, "on_time_background": back, "over_held_ms": over,
            "over_promised_ms": over, "run_ms": run_ms, "turns": turns, "stopped": stopped, "calls": calls,
            "ticks": ticks, "lost": 0, "down": 0, "ended": 0, "times_person": {p99: 100} if p99 else {},
            "figures": kw.get("figures", figures(on, late=0))}


def row(controller=None, plain=None, told=None, **ways):
    """A cell's records: the plain ways as `plain`, one record each, and the controller."""
    plain = plain or rec()
    out = {w: [plain] for w in ("hand", "static", "schedule", "ceiling-low", "ceiling-mean")}
    out["told"] = [told or plain]
    out["controller"] = [controller or rec(120)]
    out["controller, off"] = [rec(calls=0, ticks=0)]
    out.update(ways)
    return out


def deciding_cells(n, **kw):
    """n deciding cells of the middle host, all different."""
    out = []
    for depth in (75, 50, 25):
        for load in (0.9, 1.2, 2.0):
            for consequence in ("slowed", "ended"):
                for line in (1, 2):
                    out.append(cell("middle", "jolts", depth, 0, load, 20, consequence, line))
    return out[:n]


def whole_table(controller=None, never=None, blind=None, plain=None, told=None):
    """One cell of each kind the marks look at, on the middle host."""
    table = {c: row(controller, plain, told) for c in deciding_cells(3)}
    table[cell("middle", "never", None, 0, 0.5, 20)] = row(never or controller or rec(100), plain or rec())
    table[cell("middle", "steps", 50, 30, 0.5, 20)] = row(blind or controller or rec(100), plain or rec())
    return table


def states(table, host="middle", reader=19, losses="people", turns_read="every steady run"):
    return {k: v[0] for k, v in mt.lines_of_verdict(table, host, reader, losses, turns_read).items()}


class TheVerdict(unittest.TestCase):
    """Tables made by hand; no run is made here."""

    def test_a_table_that_passes_every_line(self):
        table = whole_table()
        self.assertEqual(states(table), dict.fromkeys(("gain", "never", "blind", "99", "over", "turns", "steps",
                                                       "reader"), "passed"))
        self.assertEqual(mt.host_verdict(table, "middle", 19)[0], "passed")
        self.assertEqual(mt.host_verdict(table, "middle")[0], "open")          # no second reader: not passed
        self.assertEqual(mt.host_verdict(table, "middle", 14)[0], "ends")

    def test_the_middle_cell_is_the_median(self):
        for gains, state, words in (((110, 120, 130), "passed", "+20.0 %"), ((100, 104, 130), "ends", "+4.0 %"),
                                    ((100, 105, 200), "between", "+5.0 %"), ((110, 114, 116, 130), "passed", "+15.0 %"),
                                    ((100, 114, 115, 130), "between", "+14.5 %")):
            table = {c: row(rec(g)) for c, g in zip(deciding_cells(len(gains)), gains)}
            got = mt.lines_of_verdict(table, "middle", None, "people", "every steady run")["gain"]
            self.assertEqual(got[0], state, gains)
            self.assertIn("people %s, background +0.0 %%" % words, got[1], gains)
        table = {c: row(rec(120, back=9)) for c in deciding_cells(3)}
        self.assertEqual(states(table)["gain"], "between")                    # background less: not passed

    def test_without_the_signals_of_5_seconds_beside(self):
        cells_ = [cell("middle", "jolts", 50, a, 1.2, 20) for a in (0, 1, 5)]
        table = {c: row(rec(g)) for c, g in zip(cells_, (130, 130, 90))}
        words = mt.lines_of_verdict(table, "middle", None, "people", "every steady run")["gain"][1]
        self.assertIn("without 5 s signals: people +30.0 %", words)

    def test_only_steps_and_jolts_with_load_and_a_young_signal_decide(self):
        got = [c for c in mt.cells() if c.host == "large" and mt.deciding(c)]
        self.assertEqual(len(got), 648)
        self.assertEqual({(c.shape, c.age) for c in got}, {(s, a) for s in ("steps", "jolts") for a in (0, 1, 5)})

    def test_the_best_plain_way(self):
        r = row()
        r["told"] = [rec(1000)]
        r["static"] = [rec(500, over=1)]                    # it passed the room
        r["hand"], r["schedule"] = [rec(150, back=1)], [rec(150, back=9)]
        r["ceiling-low"] = [rec(150, back=9)]
        self.assertEqual(mt.best_plain(r), "schedule")      # tie: more background, then the first in the list
        r["static"] = [rec(500)]
        self.assertEqual(mt.best_plain(r), "static")
        r["static"] = [rec(500), rec(500, over=1)]          # one seed of them is enough
        self.assertEqual(mt.best_plain(r), "schedule")
        r["ceiling-low"] = {"fault": "x"}
        r["schedule"] = {"fault": "x"}
        self.assertEqual(mt.best_plain(r), "hand")

    def test_nothing_against_nothing_and_something_against_nothing(self):
        self.assertEqual(mt.ratio(0, 0), 1)
        self.assertEqual(mt.ratio(1, 0), mt.ENDLESS)
        self.assertEqual(mt.percent(mt.middle([mt.ratio(1, 0), mt.ratio(3, 0), mt.ratio(1, 1)])), "endless")

    def test_the_never_changing_room_and_the_blind_cells(self):
        for on, state in ((97, "passed"), (96, "between"), (90, "between"), (89, "ends")):
            self.assertEqual(states(whole_table(never=rec(on)))["never"], state, on)
        for on, state in ((95, "passed"), (94, "between"), (85, "between"), (84, "ends")):
            self.assertEqual(states(whole_table(blind=rec(on)))["blind"], state, on)

    def test_what_loses_counts_is_read_both_ways_and_not_chosen(self):
        table = whole_table(never=rec(100, back=8))
        self.assertEqual(states(table, losses="people")["never"], "passed")
        self.assertEqual(states(table, losses="either class")["never"], "ends")
        verdict = mt.host_verdict(table, "middle", 19)[0]
        self.assertTrue(verdict.startswith("none: the page reads two ways"), verdict)
        text = mt.verdict_text(table, 19)
        self.assertIn("(the other reading)", text)

    def test_the_99_of_100_against_the_way_with_the_most_on_time(self):
        def table(mine, rival, other):
            t = whole_table(controller=rec(120, p99=mine), plain=rec(100, p99=rival))
            for c in list(t):
                t[c]["ceiling-low"] = [rec(50, p99=other)]
            return t
        self.assertEqual(states(table(105, 100, 100))["99"], "passed")
        self.assertEqual(states(table(106, 100, 100))["99"], "between")
        self.assertEqual(states(table(126, 100, 100))["99"], "ends")
        line = mt.lines_of_verdict(table(105, 100, 50), "middle", 19, "people", "every steady run")["99"]
        self.assertEqual(line[0], "passed")                  # VQ-371 as read: not the shortest time
        self.assertIn("shortest of any: 3 over 5 %", line[1])
        text = mt.verdict_text(table(105, 100, 50), 19)
        self.assertIn(": controller 105 ms, rival 100 ms, shortest of any plain way 50 ms", text)
        self.assertIn(": controller endless, rival 100 ms, shortest of any plain way 100 ms",
                      mt.verdict_text(table(None, 100, 100), 19))
        before = mt.RIVAL_99
        try:
            mt.RIVAL_99 = "shortest"
            self.assertEqual(states(table(105, 100, 50))["99"], "ends")
        finally:
            mt.RIVAL_99 = before
        self.assertEqual(states(table(None, 100, 100))["99"], "ends")          # none finished: endless
        self.assertEqual(states(table(100, None, None))["99"], "passed")

    def test_one_cell_in_ten_ends_it(self):
        for bad, state in ((1, "between"), (2, "ends")):
            table = {c: row(rec(120, p99=200 if n < bad else 100)) for n, c in enumerate(deciding_cells(11))}
            self.assertEqual(states(table)["99"], state, bad)

    def test_time_over_the_room_is_a_sum_over_the_cells_where_the_room_changes(self):
        def table(mine, mean, never=0):
            t = whole_table(controller=rec(120, over=mine), plain=rec(over=mean))
            t[cell("middle", "never", None, 0, 0.5, 20)]["controller"] = [rec(over=never)]
            return t
        for mine, mean, state in ((10, 10, "passed"), (11, 10, "between"), (20, 10, "between"), (21, 10, "ends"),
                                  (0, 0, "passed")):
            self.assertEqual(states(table(mine, mean))["over"], state, (mine, mean))
        self.assertEqual(states(table(10, 10, never=999999))["over"], "passed")
        words = mt.lines_of_verdict(table(21, 10), "middle", 19, "people", "every steady run")["over"][1]
        self.assertIn("worst cell 21 ms", words)

    def test_changes_of_direction_and_stopping_itself(self):
        for turns, state in ((1, "passed"), (2, "between")):
            self.assertEqual(states(whole_table(never=rec(turns=turns, run_ms=600000)))["turns"], state, turns)
        table = whole_table()
        never = cell("middle", "never", None, 0, 0.5, 20)
        table[never]["controller"] = [rec(turns=2, run_ms=600000), rec(run_ms=1800000)]
        self.assertEqual(states(table)["turns"], "between")                       # every run
        self.assertEqual(states(table, turns_read="all steady runs together")["turns"], "passed")
        self.assertTrue(mt.host_verdict(table, "middle", 19)[0].startswith("none:"))
        for stopped, state in ((1, "passed"), (2, "ends")):
            table[never]["controller"] = [rec(stopped=n < stopped) for n in range(20)]
            self.assertEqual(states(table)["turns"], state, stopped)

    def test_the_controllers_own_work(self):
        self.assertEqual(states(whole_table(controller=rec(120, calls=3, ticks=2)))["steps"], "ends")
        table = whole_table()
        next(iter(table.values()))["controller, off"] = [rec(calls=1, ticks=1)]
        self.assertEqual(states(table)["steps"], "ends")

    def test_a_fault_of_the_controller_ends_the_host(self):
        table = whole_table()
        next(iter(table.values()))["controller"] = {"fault": "seed 9001, step 1: a target out of range"}
        self.assertEqual(mt.host_verdict(table, "middle", 19)[0], "ends")
        self.assertIn("a condition failed, controller: seed 9001", mt.verdict_text(table, 19))

    def test_the_three_outcomes_of_point_8(self):
        for mine, told, words in ((104, 110, "this controller ends"), (104, 104, "the question ends"),
                                  (110, 104, "how the controller beat one who knows"),
                                  (110, 110, "the marks decide")):
            table = {c: row(rec(mine), told=rec(told)) for c in deciding_cells(3)}
            got = "\n".join(mt.told_words(table, "middle"))
            self.assertIn(words, got, (mine, told))
            self.assertIn("under 5 %% in the middle cell): %s" % ("yes" if told < 105 else "no"), got)
        table = {c: row(rec(110), told=rec(130)) for c in deciding_cells(3)}
        self.assertIn("+30.0 % over 3 cells", "\n".join(mt.told_words(table, "middle")))

    def test_a_half_that_alone_gives_another_verdict_is_said(self):
        table = {c: row(rec(130 if c.consequence == "slowed" else 100)) for c in deciding_cells(6)}
        text = mt.verdict_text(table, 19)
        self.assertIn("ended alone: ends -- ANOTHER VERDICT", text)
        self.assertIn("slowed alone: ", text)
        self.assertIn("middle of people's gain, depth 75: ", text)

    def test_the_verdict_is_the_same_bytes_with_and_without_the_figures(self):
        table = whole_table()
        plain = mt.verdict_text(table, 19)
        got = []
        mt.report(table, out=lambda text, end="": got.append(text), reader=19)
        self.assertEqual(got[-1], plain)
        self.assertEqual(len(got), 2)
        self.assertTrue(got[0].startswith("THE FIGURES BELOW DECIDE NOTHING."))
        only = []
        mt.report(table, out=lambda text, end="": only.append(text), reader=19, figures=False)
        self.assertEqual(only, [plain])
        bare = {c: {w: [{k: v for k, v in r.items() if k != "figures"} for r in rs] for w, rs in ways.items()}
                for c, ways in table.items()}
        self.assertEqual(mt.verdict_text(bare, 19), plain)
        other = {c: {w: [dict(r, figures=figures(1, late=999)) for r in rs] for w, rs in ways.items()}
                 for c, ways in table.items()}
        self.assertEqual(mt.verdict_text(other, 19), plain)


class TheFiguresBeside(unittest.TestCase):
    """The page, "Added 24 December 2026, S8-T28"."""

    def sim(self, offered, way="told", host="small", phase_ms=4000, **kw):
        c = cell(host, "never", None, load=0.5, bg=0, line=1)
        sim = mt.Simulator(c, way, 0, SEED, phases=["quiet"], phase_ms=phase_ms, offered=offered, **kw)
        sim.run()
        return sim

    def test_a_refused_question_is_not_one_answered_late(self):
        sim = self.sim([(100, "common", 0, 5000, None), (101, "common", 0, 100, None), (102, "common", 0, 100, None)])
        a = sim.figures["person"]["all"]
        self.assertEqual((a["asked"], a["on_time"], a["late"], a["line_full"], a["never_late"], a["never_open"]),
                         (3, 0, 0, 1, 2, 0))
        self.assertEqual(sim.figures["person"]["hist"], {})

    def test_work_at_the_end_in_its_two_parts(self):
        sim = self.sim([(100, "common", 0, 5000, None), (3900, "common", 0, 5000, None)], way="static")
        a = sim.figures["person"]["all"]
        self.assertEqual((a["asked"], a["never_late"], a["never_open"]), (2, 1, 1))

    def test_first_askings_count_a_question_once(self):
        sim = self.sim([(100, "common", 0, 150, 50)])
        f = sim.figures["person"]
        self.assertEqual((f["all"]["asked"], f["all"]["cancelled"], f["all"]["on_time"]), (2, 1, 1))
        self.assertEqual((f["first"]["asked"], f["first"]["cancelled"], f["first"]["on_time"]), (1, 1, 0))

    def test_every_run_adds_up_exactly_to_what_was_asked(self):
        for way in mt.WAYS:
            c = cell("large", "jolts", 25, load=2.0, bg=50, consequence="ended")
            sim = mt.Simulator(c, way, 1, SEED, phase_ms=SHORT)
            out = sim.run()
            for name in ("person", "background"):
                a = sim.figures[name]["all"]
                self.assertEqual(a["asked"], sum(a[k] for k in mt.OUTCOMES[1:]), (way, name))
                self.assertEqual(a["asked"], out["offered_%s" % name], (way, name))
                self.assertEqual(a["on_time"], out["on_time_%s" % name], (way, name))
                self.assertEqual([sum(t[k] for t in sim.figures[name]["tenants"]) for k in mt.OUTCOMES],
                                 [a[k] for k in mt.OUTCOMES], (way, name))

    def test_shares_that_do_not_add_up_end_the_run(self):
        class Forgets(mt.Simulator):
            def note(self, job, outcome):
                if outcome != "late":
                    super().note(job, outcome)

        sim = Forgets(cell("middle", "never", None, load=2.0), "told", 0, SEED, phase_ms=SHORT)
        with self.assertRaises(mt.Fault) as got:
            sim.run()
        self.assertIn("do not add up", got.exception.what)

    def test_not_reached_is_not_printed_as_a_time(self):
        self.assertEqual(mt.asked_percentile({10: 198}, 200, 99), 10)     # 2 in 200 with no answer
        self.assertIsNone(mt.asked_percentile({10: 197}, 200, 99))
        self.assertIsNone(mt.asked_percentile({10: 197}, 200, 99))
        self.assertEqual(mt.asked_percentile({10: 100, 20: 98}, 200, 50), 10)
        self.assertIsNone(mt.asked_percentile({}, 0, 50))
        r = rec(figures=figures(on=100, line_full=10, hist={7: 100}))
        lines = mt.figures_of([r], "person", False)
        self.assertIn("of all asked: 7 ms, not reached, not reached; 99 of finished: 7 ms", lines[2])
        self.assertIn("on time 90.91 %", lines[0])
        self.assertIn("line_full 10", lines[1])

    def test_tenants_are_the_large_hosts_and_the_greedy_one_is_marked(self):
        large = figures(tenants=8)
        large["person"]["tenants"] = [counts(on_time=i, late=10 - i) for i in range(1, 9)]
        small = figures(on=1)
        table = {cell("large", "jolts", 50): row(rec(figures=large), rec(figures=large)),
                 cell("middle", "jolts", 50): row(rec(figures=small), rec(figures=small))}
        text = mt.figures_text(table)
        lines = [x for x in text.splitlines() if " person by tenant: " in x]
        self.assertTrue(lines)
        for x in lines:
            self.assertNotIn('middle', x)
        mine = [x for x in lines if x.startswith("host large, all cells, told ")][0]
        self.assertIn("0(greedy):10.00 % 1:20.00 %", mine)
        self.assertIn("7:80.00 %; lowest 10.00 %", mine)

    def test_where_the_registered_time_and_the_share_disagree_and_the_middle_cell(self):
        table = {}
        for n, c in enumerate(deciding_cells(3)):
            mine = rec(100 + n, p99=50, figures=figures(on=40 - 10 * n, late=60 + 10 * n))
            plain = rec(100, p99=100, figures=figures(on=50, late=50))
            table[c] = row(mine, plain)
        text = mt.figures_text(table)
        worst = mt.cell_name(deciding_cells(3)[2])
        self.assertIn("host middle, all cells: shorter registered 99 and lower share on time in 3 deciding cells; "
                      "worst %s: 20.00 %% against 50.00 %%, 50 ms against 100 ms" % worst, text)
        self.assertIn("host middle, all cells: middle cell %s in shares: controller 30.00 %%, best plain (hand) 50.00 %%"
                      % mt.cell_name(deciding_cells(3)[1]), text)

    def test_how_often_the_process_was_ended_is_counted_beside(self):
        table = whole_table()
        for row_ in table.values():
            row_["told"] = [dict(row_["told"][0], ended=2)]
        self.assertIn("host middle, all cells, told the process was ended 10 times in 5 runs", mt.figures_text(table))

    def test_every_run_and_every_group_is_printed(self):
        table = whole_table()
        text = mt.figures_text(table)
        for way in mt.ALL_WAYS:
            self.assertIn(" %s seed 9001 person: asked" % way, text)
            for group in ("all cells", "slowed", "ended", "a line of 1", "a line of 2"):
                self.assertIn("host middle, %s, %s person others:" % (group, way), text)


class TheGridIsChosenAndThenJudged(unittest.TestCase):
    """With a stand-in for the runs, or tiny runs on seeds of the test's own."""

    CHOOSE, JUDGE = (9101, 9102), (9201, 9202)

    def fake(self, calls, score=lambda cell, way, setting, seed: (1, 1), over=0):
        def run_record(cell, way, setting, seed, **kw):
            calls.append((cell, way, setting, seed))
            on, back = score(cell, way, setting, seed)
            return rec(on, back, over=over, seed=seed)
        return run_record

    def patched(self, fake):
        class Patch:
            def __enter__(inner):
                inner.before = mt.run_record
                mt.run_record = fake

            def __exit__(inner, *exc):
                mt.run_record = inner.before
        return Patch()

    def test_the_setting_chosen(self):
        scores = {0: (5, 0), 1: (7, 1), 2: (7, 3), 3: (7, 3)}
        with tempfile.TemporaryDirectory() as folder, self.patched(
                self.fake([], lambda c, w, s, seed: scores[s])), choosing_on(self.CHOOSE):
            choices = mt.choose(deciding_cells(1), self.CHOOSE, Path(folder) / "c.json", ways=("told",),
                                open_seeds=mt.OPEN_CHOOSING)
        self.assertEqual([x[2] for x in choices], [2])      # most on time, then background, then the first

    def test_judging_seeds_stay_shut_until_the_choice_is_written(self):
        calls = []
        with tempfile.TemporaryDirectory() as folder, self.patched(self.fake(calls)):
            path = Path(folder) / "choice.json"
            cells_ = deciding_cells(2)
            for seeds in (mt.JUDGE_SEEDS, self.JUDGE):
                with self.assertRaises(mt.Locked):
                    mt.judge(cells_, seeds, path, ways=("told",), open_seeds="judging")
            self.assertEqual(calls, [])
            with choosing_on(self.CHOOSE):
                mt.choose(cells_[:1], self.CHOOSE, path, ways=("told",), open_seeds=mt.OPEN_CHOOSING)
            del calls[:]
            with self.assertRaises(mt.Locked):                   # it does not cover the second cell
                mt.judge(cells_, self.JUDGE, path, ways=("told",))
            with self.assertRaises(mt.Locked):                   # not chosen on the ten choosing seeds
                mt.judge(cells_[:1], mt.JUDGE_SEEDS, path, ways=("told",), open_seeds="judging")
            self.assertEqual(calls, [])
            with choosing_on(self.CHOOSE), self.assertRaises(FileExistsError):    # a choice is written once
                mt.choose(cells_[:1], self.CHOOSE, path, ways=("told",), open_seeds=mt.OPEN_CHOOSING)
            del calls[:]
            got = mt.judge(cells_[:1], self.JUDGE, path, ways=("told",))
            self.assertEqual([r["seed"] for r in got[cells_[0]]["told"]], list(self.JUDGE))

    def test_one_run_stands_for_five_ages_and_never_for_the_controller(self):
        cells_ = [cell("middle", "jolts", 50, a) for a in (0, 1, 5, 30, None)]
        calls = []
        with tempfile.TemporaryDirectory() as folder, self.patched(self.fake(calls)), choosing_on(self.CHOOSE):
            path = Path(folder) / "c.json"
            mt.choose(cells_, self.CHOOSE, path, ways=("told", "controller"), controller=keep_still,
                      open_seeds=mt.OPEN_CHOOSING)
            self.assertEqual(sum(w == "told" for _, w, _, _ in calls), 4 * 2)
            self.assertEqual(sum(w == "controller" for _, w, _, _ in calls), 5 * 4 * 2)
            del calls[:]
            mt.judge(cells_, self.JUDGE, path, ways=("told", "controller", "controller, off"), controller=keep_still)
            self.assertEqual(sum(w == "told" for _, w, _, _ in calls), 2)
            self.assertEqual(sum(w == "controller" for _, w, _, _ in calls), 10)
            self.assertEqual(sum(w == "controller, off" for _, w, _, _ in calls), 2)
            self.assertEqual({s for _, w, s, _ in calls if w == "controller, off"}, {0})

    def test_hand_and_ceiling_low_never_over_stand_for_both_consequences(self):
        cells_ = [cell("middle", "jolts", 50, consequence=c) for c in mt.CONSEQUENCES]
        for over, runs in ((0, 1), (5, 2)):
            for way, expected in (("hand", runs), ("ceiling-low", runs), ("ceiling-mean", 2), ("told", 2)):
                calls, cache = [], {}
                with self.patched(self.fake(calls, over=over)):
                    for c in cells_:
                        mt.shared_record(cache, c, way, 0, 9101)
                self.assertEqual(len(calls), expected, (over, way))

    def test_a_tiny_grid_from_choosing_to_verdict(self):
        cells_ = [cell("middle", "jolts", 50, load=1.2), cell("middle", "never", None, load=1.2)]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "c.json"
            kw = dict(controller=keep_still, phase_ms=2000, phases=["surge"])
            with choosing_on(self.CHOOSE):
                mt.choose(cells_, self.CHOOSE[:1], path, open_seeds=mt.OPEN_CHOOSING, **kw)
            table = mt.judge(cells_, self.JUDGE[:1], path, **kw)
        self.assertEqual(set(table[cells_[0]]), set(mt.ALL_WAYS))
        text = mt.verdict_text(table)
        self.assertIn("HOST middle: ", text)
        self.assertEqual(table[cells_[0]]["controller"][0]["seed"], self.JUDGE[0])
        self.assertIn("THE FIGURES", mt.figures_text(table))


class TheSeedsAreShut(unittest.TestCase):
    """Every way into a run with a registered seed or one of the trial's. A stand-in is in the
    place of the run, so none of them is run here, whatever the program does."""

    CELL = cell("middle", "jolts", 50)

    def written_choice(self, folder, name="c.json", cells_=None, ways=("told",)):
        """A choice as `choose` writes it on the ten choosing seeds, a stand-in for its runs."""
        path = Path(folder) / name
        before = mt.run_record
        mt.run_record = lambda cell, way, setting, seed, **kw: rec(seed=seed)
        try:
            mt.choose(cells_ or [self.CELL], mt.CHOOSE_SEEDS, path, ways=ways, open_seeds=mt.OPEN_CHOOSING)
        finally:
            mt.run_record = before
        return path

    def refused(self, call):
        with no_run() as made:
            with self.assertRaises(mt.Locked):
                call()
        self.assertEqual(made, [])

    def test_simulate_and_every_function_that_starts_a_run(self):
        words = (None, "", True, mt.OPEN_CHOOSING, mt.OPEN_JUDGING)
        for seed in mt.CHOOSE_SEEDS + mt.JUDGE_SEEDS + mt.TRIAL_SEEDS:
            for word in words:
                if seed in mt.CHOOSE_SEEDS and word == mt.OPEN_CHOOSING:
                    continue
                self.refused(lambda: mt.simulate(self.CELL, "told", 0, seed, open_seeds=word))
                self.refused(lambda: mt.run_record(self.CELL, "told", 0, seed, open_seeds=word))
                self.refused(lambda: mt.shared_record({}, self.CELL, "told", 0, seed, open_seeds=word))
        for seed in (101.5, 111.0, 82001.5):
            self.refused(lambda: mt.simulate(self.CELL, "told", 0, seed))

    def test_the_written_choice_and_the_word_together_open_a_judging_seed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.written_choice(folder)
            with no_run() as made:
                for seed in mt.JUDGE_SEEDS:
                    with self.assertRaises(Ran):                # as far as the run, and no further
                        mt.simulate(self.CELL, "told", 0, seed, open_seeds=mt.OPEN_JUDGING, choice=path)
            self.assertEqual(made, list(mt.JUDGE_SEEDS))
            seed, word = mt.JUDGE_SEEDS[0], mt.OPEN_JUDGING
            ask = lambda **kw: self.refused(lambda: mt.simulate(kw.pop("c", self.CELL), kw.pop("way", "told"),
                                                                0, seed, **kw))
            ask(choice=path)                                                    # no word
            ask(open_seeds=word)                                                # no choice
            ask(open_seeds=word, choice=Path(folder) / "none.json")             # not written
            ask(open_seeds=word, choice=path, way="hand")                       # the way is not in it
            ask(open_seeds=word, choice=path, c=cell("middle", "jolts", 25))    # the cell is not in it
            other = Path(folder) / "other.json"                                 # chosen on other seeds
            held = json.loads(path.read_text(encoding="utf-8"))
            for seeds in ([9101], held["seeds"][:9]):
                held["seeds"] = seeds
                other.write_text(json.dumps(held), encoding="utf-8")
                ask(open_seeds=word, choice=other)
            other.write_text("no choice", encoding="utf-8")
            ask(open_seeds=word, choice=other)
            self.refused(lambda: mt.simulate(self.CELL, "told", 0, mt.TRIAL_SEEDS[0], open_seeds=word, choice=path))

    def test_judge_hands_the_choice_to_its_runs(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.written_choice(folder)
            with no_run() as made, self.assertRaises(Ran):
                mt.judge([self.CELL], mt.JUDGE_SEEDS, path, ways=("told",), open_seeds=mt.OPEN_JUDGING)
        self.assertEqual(made, [mt.JUDGE_SEEDS[0]])

    def test_judge_asks_about_every_seed_before_it_runs_any(self):
        with tempfile.TemporaryDirectory() as folder:
            path = self.written_choice(folder)
            for word in (mt.OPEN_JUDGING, mt.OPEN_CHOOSING, None):
                self.refused(lambda: mt.judge([self.CELL], (SEED, mt.TRIAL_SEEDS[0]), path, ways=("told",),
                                              open_seeds=word))
            for word in (mt.OPEN_JUDGING, None):
                self.refused(lambda: mt.judge([self.CELL], (SEED, mt.CHOOSE_SEEDS[0]), path, ways=("told",),
                                              open_seeds=word))
            self.refused(lambda: mt.judge([self.CELL], (SEED, mt.JUDGE_SEEDS[0]), path, ways=("told",)))

    def test_choose_takes_the_choosing_seeds_and_no_other(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "c.json"
            for seed in (SEED, 30000, mt.TIMING_SEEDS[0]) + mt.JUDGE_SEEDS + mt.TRIAL_SEEDS:
                for word in (None, mt.OPEN_CHOOSING, mt.OPEN_JUDGING):
                    self.refused(lambda: mt.choose([self.CELL], (seed,), path, ways=("told",), open_seeds=word))
                    self.refused(lambda: mt.choose([self.CELL], mt.CHOOSE_SEEDS + (seed,), path, ways=("told",),
                                                   open_seeds=word))
            for word in (None, mt.OPEN_JUDGING):
                self.refused(lambda: mt.choose([self.CELL], mt.CHOOSE_SEEDS, path, ways=("told",), open_seeds=word))
            self.assertFalse(path.exists())

    def test_every_mode_of_the_command_line(self):
        _, log = run(self.CELL, "told", log=True, phases=["quiet"])
        head, rest = log.split("\n", 1)
        kept = mt.CHOOSE_SEEDS + mt.JUDGE_SEEDS + mt.TRIAL_SEEDS
        self.assertEqual(len(kept), 30)
        with no_run() as made, tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "kept.log"
            for seed in kept:
                path.write_text(head.replace('"seed": %d' % SEED, '"seed": %d' % seed) + "\n" + rest,
                                encoding="utf-8")
                for argv in (["--run", "told", "--seed", str(seed)], ["--play-back", str(path)],
                             ["--time-group", "small", "never", "--seeds", str(seed)]):
                    out = io.StringIO()
                    with redirect_stdout(out):
                        self.assertEqual(mt.main(argv), 1, argv)
                    self.assertTrue(out.getvalue().startswith("REFUSED: "), argv)
            self.assertFalse(set(mt.TIMING_SEEDS) & set(kept))        # what `--time` runs
        self.assertEqual(made, [])

    def test_the_other_seeds_still_run(self):
        for seed in (SEED, 9999, 30000, 34000) + mt.TIMING_SEEDS:
            out, _ = mt.simulate(self.CELL, "told", 0, seed, phases=["quiet"], phase_ms=SHORT)
            self.assertEqual(out["run_ms"], SHORT, seed)
        self.assertEqual(mt.time_group("small", "never", mt.TIMING_SEEDS[:1], 1000)["runs"], 24)
        printed = io.StringIO()
        with redirect_stdout(printed):
            self.assertEqual(mt.main(["--run", "told", "--seed", str(SEED), "--phase-s", "1"]), 0)
        self.assertIn('"run_ms": 22000', printed.getvalue())


class TheRivalOf99In100(unittest.TestCase):
    def test_a_word_that_is_neither_reading_is_a_fault_at_the_start(self):
        before = mt.RIVAL_99
        with tempfile.TemporaryDirectory() as folder, no_run() as made:
            path = Path(folder) / "c.json"
            printed = []
            try:
                mt.RIVAL_99 = "anything else"
                for call in (lambda: mt.choose([cell()], mt.CHOOSE_SEEDS[:0], path),
                             lambda: mt.judge([cell()], (SEED,), path),
                             lambda: mt.lines_of_verdict({}, "middle", None, "people", "every steady run"),
                             lambda: mt.verdict_text(whole_table()),
                             lambda: mt.report(whole_table(), out=lambda *a, **k: printed.append(a)),
                             lambda: mt.main(["--run", "told", "--seed", str(SEED)])):
                    with self.assertRaises(ValueError) as got:
                        call()
                    self.assertIn("RIVAL_99", str(got.exception))
                for reading in ("most-on-time", "shortest"):
                    mt.RIVAL_99 = reading
                    self.assertIn("HOST middle", mt.verdict_text(whole_table(), 19))
            finally:
                mt.RIVAL_99 = before
            self.assertEqual((printed, made, path.exists()), ([], [], False))


class TheTiming(unittest.TestCase):
    """Step 2 of the page's order of work: seconds and memory, and nothing of any outcome. No run
    here uses its seeds."""

    LINE = (r"^(host (small|middle|large), (never changing|jolts to 50 %, slowed|jolts to 50 %, ended): "
            r"\d+ runs, [\d.]+ s in all, [\d.]+ s a run, largest memory \d+ MiB"
            r"|9,000 cells: 540,000 runs of the six plain ways, 450,000 of the controller, 18,000 with it off "
            r"= 1,008,000 runs \(arithmetic\)"
            r"|at (a mean of )?[\d.]+ s a run.*: \d+ h of one core \(arithmetic\))$")

    def test_it_writes_nothing_but_those_lines(self):
        lines, stray = [], io.StringIO()
        with redirect_stdout(stray):
            mt.timing(hosts=("small",), seeds=(9301,), phase_ms=1000, out=lines.append)
        self.assertEqual(stray.getvalue(), "")
        self.assertEqual(len(lines), 6)
        for line in lines:
            self.assertRegex(line, self.LINE)
        self.assertIn("host small, jolts to 50 %, ended: 24 runs", lines[2])

    def test_648_runs_of_the_cells_the_page_names(self):
        made = []

        def fake(cell, way, setting, seed, **kw):
            made.append((cell, way, setting, seed, kw["phase_ms"]))

        before = mt.simulate
        lines = []
        try:
            mt.simulate = fake
            mt.timing(seeds=(9301, 9302, 9303), out=lines.append,
                      run_group=lambda *a: mt.time_group(*a))
        finally:
            mt.simulate = before
        self.assertEqual(len(made), 648)
        self.assertEqual(len(set(made)), 648)
        self.assertEqual({(c.shape, c.depth, c.consequence) for c, *_ in made},
                         {("never", None, None), ("jolts", 50, "slowed"), ("jolts", 50, "ended")})
        self.assertEqual({(c.age, c.bg, c.line) for c, *_ in made}, {(0, 20, 2)})
        self.assertEqual({c.load for c, *_ in made}, set(mt.LOADS))
        self.assertEqual({w for _, w, *_ in made}, set(mt.WAYS))
        self.assertEqual({m[4] for m in made}, {mt.PHASE_MS})
        self.assertEqual(sum(" runs, " in x for x in lines), 9)

    def test_no_registered_seed_and_none_of_the_trials(self):
        self.assertEqual(mt.TIMING_SEEDS, (81001, 81002, 81003))
        self.assertEqual((mt.TRIAL_SEEDS[0], mt.TRIAL_SEEDS[-1], len(mt.TRIAL_SEEDS)), (82001, 82010, 10))

        def never(*a):
            raise AssertionError("a run was started")

        with no_run() as made:
            for seed in mt.REGISTERED_SEEDS + mt.TRIAL_SEEDS:
                with self.assertRaises(mt.Locked):
                    mt.timing(seeds=(9301, seed), run_group=never)
                with self.assertRaises(mt.Locked):
                    mt.time_group("small", "never", (seed,), 1000)
                out = io.StringIO()
                with redirect_stdout(out):
                    self.assertEqual(mt.main(["--time-group", "small", "never", "--seeds", str(seed)]), 1)
                self.assertIn("REFUSED", out.getvalue())
        self.assertEqual(made, [])

    def test_the_command_takes_the_timing_seeds_and_full_phases(self):
        seen = []
        before = mt.timing
        try:
            mt.timing = lambda **kw: seen.append(kw)
            self.assertEqual(mt.main(["--time"]), 0)
        finally:
            mt.timing = before
        self.assertEqual(seen, [{"phase_ms": mt.PHASE_MS}])
        self.assertEqual(mt.timing.__defaults__[1], mt.TIMING_SEEDS)

    def test_the_hours_of_the_grid_from_the_means(self):
        lines = []
        mt.arithmetic({"small": {"never": 1.0, "slowed": 2.0, "ended": 2.0}}, lines.append)
        self.assertIn("= 1,008,000 runs", lines[0])
        self.assertIn("mean of 1.667 s a run: 467 h", lines[1])
        self.assertIn("at 1.960 s a run", lines[2])
        self.assertIn("549 h", lines[2])


# Stand-in seconds a run for the two timing modes: host times room times share of background work.
STAND_HOST = {"small": 0.3, "middle": 1.4, "large": 7.7}
STAND_ROOM = {"never": 1.0, "slowed": 1.25, "ended": 1.5}
STAND_SHARE = {0: 1.5, 20: 1.0, 50: 2.0}

# What `--time` printed on these seconds before `--time-shares` was added, taken from the program
# as it then was.
TIME_AS_IT_WAS = """\
host small, never changing: 216 runs, 64.8 s in all, 0.300 s a run, largest memory 40 MiB
host small, jolts to 50 %, slowed: 216 runs, 81.0 s in all, 0.375 s a run, largest memory 40 MiB
host small, jolts to 50 %, ended: 216 runs, 97.2 s in all, 0.450 s a run, largest memory 40 MiB
host middle, never changing: 216 runs, 302.4 s in all, 1.400 s a run, largest memory 40 MiB
host middle, jolts to 50 %, slowed: 216 runs, 378.0 s in all, 1.750 s a run, largest memory 40 MiB
host middle, jolts to 50 %, ended: 216 runs, 453.6 s in all, 2.100 s a run, largest memory 40 MiB
host large, never changing: 216 runs, 1663.2 s in all, 7.700 s a run, largest memory 40 MiB
host large, jolts to 50 %, slowed: 216 runs, 2079.0 s in all, 9.625 s a run, largest memory 40 MiB
host large, jolts to 50 %, ended: 216 runs, 2494.8 s in all, 11.550 s a run, largest memory 40 MiB
9,000 cells: 540,000 runs of the six plain ways, 450,000 of the controller, 18,000 with it off = 1,008,000 runs (arithmetic)
at a mean of 3.917 s a run: 1097 h of one core (arithmetic)
at 4.261 s a run, the rooms weighed as the grid has them (never 1, slowed 12, ended 12 of 25): 1193 h of one core (arithmetic)
"""


# What `--time-shares` is to print on the same seconds, worked by hand (the working is in its test).
SHARES_BY_HAND = """\
host small, never changing, share 0 %: 216 runs, 97.2 s in all, 0.450 s a run, largest memory 40 MiB
host small, never changing, share 20 %: 216 runs, 64.8 s in all, 0.300 s a run, largest memory 40 MiB
host small, never changing, share 50 %: 216 runs, 129.6 s in all, 0.600 s a run, largest memory 40 MiB
host small, jolts to 50 %, slowed, share 0 %: 216 runs, 121.5 s in all, 0.562 s a run, largest memory 40 MiB
host small, jolts to 50 %, slowed, share 20 %: 216 runs, 81.0 s in all, 0.375 s a run, largest memory 40 MiB
host small, jolts to 50 %, slowed, share 50 %: 216 runs, 162.0 s in all, 0.750 s a run, largest memory 40 MiB
host small, jolts to 50 %, ended, share 0 %: 216 runs, 145.8 s in all, 0.675 s a run, largest memory 40 MiB
host small, jolts to 50 %, ended, share 20 %: 216 runs, 97.2 s in all, 0.450 s a run, largest memory 40 MiB
host small, jolts to 50 %, ended, share 50 %: 216 runs, 194.4 s in all, 0.900 s a run, largest memory 40 MiB
host middle, never changing, share 0 %: 216 runs, 453.6 s in all, 2.100 s a run, largest memory 40 MiB
host middle, never changing, share 20 %: 216 runs, 302.4 s in all, 1.400 s a run, largest memory 40 MiB
host middle, never changing, share 50 %: 216 runs, 604.8 s in all, 2.800 s a run, largest memory 40 MiB
host middle, jolts to 50 %, slowed, share 0 %: 216 runs, 567.0 s in all, 2.625 s a run, largest memory 40 MiB
host middle, jolts to 50 %, slowed, share 20 %: 216 runs, 378.0 s in all, 1.750 s a run, largest memory 40 MiB
host middle, jolts to 50 %, slowed, share 50 %: 216 runs, 756.0 s in all, 3.500 s a run, largest memory 40 MiB
host middle, jolts to 50 %, ended, share 0 %: 216 runs, 680.4 s in all, 3.150 s a run, largest memory 40 MiB
host middle, jolts to 50 %, ended, share 20 %: 216 runs, 453.6 s in all, 2.100 s a run, largest memory 40 MiB
host middle, jolts to 50 %, ended, share 50 %: 216 runs, 907.2 s in all, 4.200 s a run, largest memory 40 MiB
host large, never changing, share 0 %: 216 runs, 2494.8 s in all, 11.550 s a run, largest memory 40 MiB
host large, never changing, share 20 %: 216 runs, 1663.2 s in all, 7.700 s a run, largest memory 40 MiB
host large, never changing, share 50 %: 216 runs, 3326.4 s in all, 15.400 s a run, largest memory 40 MiB
host large, jolts to 50 %, slowed, share 0 %: 216 runs, 3118.5 s in all, 14.438 s a run, largest memory 40 MiB
host large, jolts to 50 %, slowed, share 20 %: 216 runs, 2079.0 s in all, 9.625 s a run, largest memory 40 MiB
host large, jolts to 50 %, slowed, share 50 %: 216 runs, 4158.0 s in all, 19.250 s a run, largest memory 40 MiB
host large, jolts to 50 %, ended, share 0 %: 216 runs, 3742.2 s in all, 17.325 s a run, largest memory 40 MiB
host large, jolts to 50 %, ended, share 20 %: 216 runs, 2494.8 s in all, 11.550 s a run, largest memory 40 MiB
host large, jolts to 50 %, ended, share 50 %: 216 runs, 4989.6 s in all, 23.100 s a run, largest memory 40 MiB
at a share of 0 %: a mean of 5.875 s a run over the hosts and rooms (arithmetic)
at a share of 20 %: a mean of 3.917 s a run over the hosts and rooms (arithmetic)
at a share of 50 %: a mean of 7.833 s a run over the hosts and rooms (arithmetic)
at a share of 20 % alone, as `--time` says it (arithmetic):
9,000 cells: 540,000 runs of the six plain ways, 450,000 of the controller, 18,000 with it off = 1,008,000 runs (arithmetic)
at a mean of 3.917 s a run: 1097 h of one core (arithmetic)
at 4.261 s a run, the rooms weighed as the grid has them (never 1, slowed 12, ended 12 of 25): 1193 h of one core (arithmetic)
at a mean of 5.875 s a run over the 3 shares: 1645 h of one core (arithmetic)
at 6.392 s a run, rooms and shares weighed as the grid has them (never 1, slowed 12, ended 12 of 25; of 9,000 cells 3,000 at 0 %, 3,000 at 20 %, 3,000 at 50 %): 1790 h of one core (arithmetic)
"""


def stand_group(host, room, seeds, phase_ms, bg=20):
    """A stand-in group: no run, stated seconds."""
    return {"runs": 216, "seconds": 216 * STAND_HOST[host] * STAND_ROOM[room] * STAND_SHARE[bg],
            "peak_bytes": 40 * 2 ** 20}


@contextmanager
def stand_children():
    """A stand-in in the place of the child process of a timing group: it notes each command."""
    made = []

    def child(command, **kw):
        made.append(command)
        at = command.index("--time-group")
        share = int(command[command.index("--bg") + 1]) if "--bg" in command else 20
        return types.SimpleNamespace(stdout=json.dumps(stand_group(command[at + 1], command[at + 2], (), 0, share)))

    before = subprocess.run
    subprocess.run = child
    try:
        yield made
    finally:
        subprocess.run = before


@contextmanager
def stand_runs(result=None):
    """A stand-in in the place of `simulate`: it notes what was asked and nothing is run."""
    made = []

    def fake(cell, way, setting, seed, **kw):
        made.append((cell, way, setting, seed, kw["phase_ms"]))
        return result

    before = mt.simulate
    mt.simulate = fake
    try:
        yield made
    finally:
        mt.simulate = before


def command(*argv):
    out = io.StringIO()
    with redirect_stdout(out):
        code = mt.main(list(argv))
    return code, out.getvalue()


class TheTimingAtEveryShare(unittest.TestCase):
    """S8-T33: `--time-shares` beside `--time`. No run here uses the timing's seeds but the
    stand-ins'."""

    LINE = (r"^(host (small|middle|large), (never changing|jolts to 50 %, slowed|jolts to 50 %, ended), "
            r"share (0|20|50) %: \d+ runs, [\d.]+ s in all, [\d.]+ s a run, largest memory \d+ MiB"
            r"|at a share of (0|20|50) %: a mean of [\d.]+ s a run over the hosts and rooms \(arithmetic\)"
            r"|at a share of 20 % alone, as `--time` says it \(arithmetic\):"
            r"|9,000 cells: 540,000 runs of the six plain ways, 450,000 of the controller, 18,000 with it off "
            r"= 1,008,000 runs \(arithmetic\)"
            r"|at (a mean of )?[\d.]+ s a run.*: \d+ h of one core \(arithmetic\))$")

    def test_the_output_of_the_old_mode_to_the_byte(self):
        with stand_children() as made:
            code, printed = command("--time")
        self.assertEqual((code, len(made)), (0, 9))
        self.assertEqual(printed, TIME_AS_IT_WAS)
        self.assertEqual({c[c.index("--bg") + 1] for c in made}, {"20"})

    def test_at_20_alone_it_says_what_the_old_mode_says(self):
        old, new = [], []
        mt.timing(out=old.append, run_group=stand_group)
        mt.time_shares(out=new.append, run_group=stand_group)
        at = new.index("at a share of 20 % alone, as `--time` says it (arithmetic):")
        self.assertEqual(new[at + 1:at + 4], old[-3:])

    def test_the_three_hours_of_stated_means(self):
        # One host, seconds a run by room (never, slowed, ended): share 0 is 1 2 2, share 20 is
        # 2 3 3, share 50 is 4 6 6. The grid asks 1,008,000 runs, so hours = 280 x seconds a run.
        # Means by share: 5/3 = 1.667, 8/3 = 2.667, 16/3 = 5.333.
        # 20 % alone: 2.667 s, 747 h; rooms 1, 12, 12: (2 + 36 + 36)/25 = 2.96 s, 829 h.
        # Plain mean of the nine: 29/9 = 3.222 s, 902 h.
        # Weighed: rooms weighed by share 49/25, 74/25, 148/25; 3,000 cells at each share, so
        # (49 + 74 + 148)/75 = 3.613 s, 1012 h.
        means = {share: {"small": {"never": a, "slowed": b, "ended": b}}
                 for share, a, b in ((0, 1.0, 2.0), (20, 2.0, 3.0), (50, 4.0, 6.0))}
        lines = []
        mt.shares_arithmetic(means, lines.append)
        self.assertEqual([x.split("mean of ")[1].split(" s")[0] for x in lines[:3]], ["1.667", "2.667", "5.333"])
        self.assertIn("mean of 2.667 s a run: 747 h", lines[5])
        self.assertIn("at 2.960 s a run", lines[6])
        self.assertIn("829 h", lines[6])
        self.assertIn("mean of 3.222 s a run over the 3 shares: 902 h", lines[7])
        self.assertIn("at 3.613 s a run", lines[8])
        self.assertIn("of 9,000 cells 3,000 at 0 %, 3,000 at 20 %, 3,000 at 50 %): 1012 h", lines[8])
        self.assertEqual(len(lines), 9)
        for line in lines:
            self.assertIn("(arithmetic)", line)

    def test_the_cells_at_each_share_are_counted_and_not_assumed(self):
        # Half the cells of share 50 moved to share 0: 4,500, 3,000 and 1,500 cells, and the
        # weighed seconds are (49 x 3 + 74 x 2 + 148)/6/25 = 2.953.
        moved = [c._replace(bg=0) if c.bg == 50 and c.line == 1 else c for c in mt.cells()]
        means = {share: {"small": {"never": a, "slowed": b, "ended": b}}
                 for share, a, b in ((0, 1.0, 2.0), (20, 2.0, 3.0), (50, 4.0, 6.0))}
        lines, before = [], mt.cells
        try:
            mt.cells = lambda: moved
            mt.shares_arithmetic(means, lines.append)
        finally:
            mt.cells = before
        self.assertIn("at 2.953 s a run", lines[-1])
        self.assertIn("4,500 at 0 %, 3,000 at 20 %, 1,500 at 50 %", lines[-1])

    def test_1944_runs_the_old_modes_648_at_each_share(self):
        with stand_runs() as old:
            mt.timing(seeds=(9301, 9302, 9303), out=lambda line: None, run_group=lambda *a: mt.time_group(*a))
        lines = []
        with stand_runs() as made:
            mt.time_shares(seeds=(9301, 9302, 9303), out=lines.append, run_group=lambda *a: mt.time_group(*a))
        self.assertEqual((len(made), len(set(made))), (1944, 1944))
        self.assertEqual({(share, sum(c.bg == share for c, *_ in made)) for share in (0, 20, 50)},
                         {(0, 648), (20, 648), (50, 648)})
        for share in mt.BG_SHARES:      # but for the share, the runs of `--time`
            self.assertEqual({(c._replace(bg=20),) + tuple(rest) for c, *rest in made if c.bg == share}, set(old))
        self.assertEqual(sum(": 72 runs, " in x for x in lines), 27)

    def test_the_shares_are_the_programs_own_list(self):
        before = mt.BG_SHARES
        try:
            mt.BG_SHARES = (0, 20, 35)
            with stand_runs() as made:
                mt.time_shares(hosts=("small",), seeds=(9301,), out=lambda line: None,
                               run_group=lambda *a: mt.time_group(*a))
        finally:
            mt.BG_SHARES = before
        self.assertEqual({c.bg for c, *_ in made}, {0, 20, 35})

    def test_a_share_not_of_the_grid_is_refused(self):
        with stand_runs() as made:
            for share in (10, 35, 100, None):
                with self.assertRaises(ValueError) as got:
                    mt.time_group("small", "never", (9301,), 1000, share)
                self.assertIn("not one of the grid's", str(got.exception))
            with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
                mt.main(["--time-group", "small", "never", "--seeds", "9301", "--bg", "35"])
        self.assertEqual(made, [])

    def test_the_child_times_the_share_it_is_handed(self):
        for share in mt.BG_SHARES:
            with stand_runs() as made:
                code, printed = command("--time-group", "small", "never", "--seeds", "9301", "--bg", str(share))
            self.assertEqual((code, len(made), {c.bg for c, *_ in made}), (0, 24, {share}))
            self.assertEqual(sorted(json.loads(printed)), ["peak_bytes", "runs", "seconds"])
        with stand_children() as made:
            mt.group_in_a_child("small", "never", (9301,), 1000, 50)
        self.assertEqual(made[0][made[0].index("--bg") + 1], "50")

    def test_nothing_of_any_outcome_is_printed_or_kept(self):
        outcome = {"on_time": 424242, "late": "OUTCOME-424242"}
        lines, stray = [], io.StringIO()
        with tempfile.TemporaryDirectory() as folder:
            here = os.getcwd()
            os.chdir(folder)
            try:
                with stand_runs(outcome) as made, redirect_stdout(stray):
                    means = mt.time_shares(hosts=("small",), seeds=(9301,), out=lines.append,
                                           run_group=lambda *a: mt.time_group(*a))
                    group = mt.time_group("small", "never", (9301,), 1000, 0)
                self.assertEqual(os.listdir(folder), [])
            finally:
                os.chdir(here)
        self.assertEqual(len(made), 9 * 24 + 24)
        self.assertEqual(stray.getvalue(), "")
        self.assertEqual(sorted(group), ["peak_bytes", "runs", "seconds"])
        self.assertNotIn("424242", "\n".join(lines) + repr(means) + repr(group))
        self.assertEqual(len(lines), 9 + 9)
        for line in lines:
            self.assertRegex(line, self.LINE)

    def test_the_whole_output_over_three_hosts_worked_by_hand(self):
        # A row's seconds a run are host x room x share: hosts 0.3, 1.4, 7.7; rooms 1, 1.25, 1.5;
        # shares 0, 20, 50 % are 1.5, 1, 2; in all, 216 times that; 40 MiB.
        # By share, mean over hosts and rooms: 9.4/3 x 1.25 x share = 5.875, 3.917, 7.833 s.
        # The grid asks 1,008,000 runs, so hours = 280 x seconds a run.
        # 20 % alone: 3.917 s, 1097 h; rooms 1, 12, 12: (1 + 15 + 18)/25 = 1.36, x 9.4/3 = 4.261 s, 1193 h.
        # Plain mean of the three shares: 3.917 x 1.5 = 5.875 s, 1645 h.
        # Weighed, a third of the cells at each share: 4.261 x 1.5 = 6.392 s, 1790 h.
        lines = []
        mt.time_shares(out=lines.append, run_group=stand_group)
        self.assertEqual(lines, SHARES_BY_HAND.splitlines())

    def test_the_seconds_of_a_group_are_the_clocks_and_every_seeds(self):
        # The clock moves only in a run, by 1, 2 and 4 s for the three seeds: 4 loads x 6 ways x 7 = 168 s.
        now = [1000.0]

        def fake(cell, way, setting, seed, **kw):
            now[0] += {9301: 1.0, 9302: 2.0, 9303: 4.0}[seed]

        before = mt.simulate, time.perf_counter
        try:
            mt.simulate, time.perf_counter = fake, lambda: now[0]
            got = mt.time_group("small", "never", (9301, 9302, 9303), 1000, 50)
        finally:
            mt.simulate, time.perf_counter = before
        self.assertEqual((got["runs"], got["seconds"]), (72, 168.0))

    def test_no_registered_seed_and_none_of_the_trials_in_the_new_mode(self):
        def never(*a):
            raise AssertionError("a run was started")

        with no_run() as made:
            for seed in mt.REGISTERED_SEEDS + mt.TRIAL_SEEDS:
                with self.assertRaises(mt.Locked):
                    mt.time_shares(seeds=(9301, seed), run_group=never)
                for share in mt.BG_SHARES:
                    with self.assertRaises(mt.Locked):
                        mt.time_group("small", "never", (seed,), 1000, share)
                    code, printed = command("--time-group", "small", "never", "--seeds", str(seed),
                                            "--bg", str(share))
                    self.assertEqual((code, printed.startswith("REFUSED: ")), (1, True))
        self.assertEqual(made, [])

    def test_the_new_command_takes_the_timing_seeds_and_full_phases(self):
        with stand_children() as made:
            code, printed = command("--time-shares", "--seeds", str(mt.JUDGE_SEEDS[0]))
        self.assertEqual((code, len(made)), (0, 27))
        self.assertEqual({c[c.index("--seeds") + 1] for c in made}, {"81001,81002,81003"})
        self.assertEqual({c[c.index("--phase-s") + 1] for c in made}, {"240"})
        self.assertEqual(sorted({c[c.index("--bg") + 1] for c in made}), ["0", "20", "50"])
        self.assertIn("host large, jolts to 50 %, ended, share 50 %: 216 runs", printed)


class Exactly(unittest.TestCase):
    """What the tester's plants showed no test to hold."""

    def sim(self, way, offered, setting=0, host="middle", room=((0, 100),), phase_ms=4000, **kw):
        c = cell(host, "planned", 25, load=0.5, bg=0)
        sim = mt.Simulator(c, way, setting, SEED, phases=["quiet"], phase_ms=phase_ms, room=list(room),
                           offered=offered, **kw)
        return sim, sim.run()

    def test_each_of_the_eight_tenants_has_a_quarter(self):
        sim = mt.Simulator(cell("large"), "told", 0, SEED, phase_ms=SHORT)
        self.assertEqual(sim.ledger.tenant_ceilings, [256 * MIB] * 8)

    def test_seconds_over_the_room_by_bytes_held_are_not_those_by_promise(self):
        """static: 64 MiB of handles and 80 of jobs promised, 45 and 48 held; the room is 102."""
        jobs = [(1100, "common", 0, 150, None), (1100, "common", 1, 150, None)]
        _, out = self.sim("static", jobs, 3, room=((0, 100), (1000, 40)))
        self.assertEqual((out["over_room_promised_ms"], out["over_room_held_ms"]), (150, 0))
        self.assertTrue(out["never_passed_room"])
        _, out = self.sim("static", jobs, 3, room=((0, 100), (1000, 20)))
        self.assertGreater(out["over_room_held_ms"], 0)
        self.assertFalse(out["never_passed_room"])

    def test_a_tick_is_taken_before_any_later_event(self):
        seen = []

        def look(state, reading, now):
            seen.append((now, max((j.asked for j in sim.unfinished.values()), default=0), sim.number))
            return state, state["target"], ""

        sim = mt.Simulator(cell("large", "never", None, load=2.0), "controller", 0, SEED, phase_ms=20000,
                           phases=["surge"], controller=look)
        sim.run()
        self.assertEqual([now for now, _, _ in seen], list(range(sim.offset, 20000, 1000)))
        arrivals = [j[0] for j in mt.work(sim.cell, SEED, sim.order, 20000)]
        for now, newest, offered in seen:
            self.assertLessEqual(newest, now)
            self.assertLessEqual(offered, sum(t <= now for t in arrivals))

    def test_a_change_at_10000_is_first_seen_at_10000_and_the_offset(self):
        """The room falls to a quarter; a slice of 40 MiB runs through it."""
        def watched(age, at):
            seen = {}

            def look(state, reading, now):
                seen[now] = reading.pressure
                return state, state["target"], ""

            c = cell("middle", "planned", 25, age=age, load=0.5, bg=0)
            sim = mt.Simulator(c, "controller", 0, SEED, phases=["quiet"], phase_ms=20000,
                               room=[(0, 100), (at, 25)], offered=[(8000, "build", 0, 5000, None)], controller=look)
            sim.run()
            return seen, sim.offset

        seen, o = watched(0, 10000)
        self.assertEqual((seen[9000 + o], seen[10000 + o]), ("none", "high"))
        seen, o = watched(1, 10000)
        self.assertEqual((seen[10000 + o], seen[11000 + o]), ("none", "high"))
        seen, o = watched(0, 10000 + o)            # a change in the millisecond of a reading: read before it
        self.assertEqual((seen[10000 + o], seen[11000 + o]), ("none", "high"))

    def test_jobs_that_end_in_one_millisecond_end_in_the_order_let_in(self):
        """A slice of 200 ms let in at 100 and a question of 100 ms let in at 200: both end at 300."""
        sim, _ = self.sim("ceiling-mean", [(100, "build", 0, 200, None), (200, "rare", 1, 100, None)], log=True)
        self.assertEqual([line for line in sim.log if line.startswith("F ")], ["F 300 1 done", "F 300 2 done"])

    def test_the_signal_says_some_above_nine_tenths_and_no_lower(self):
        sim, _ = self.sim("told", [])
        sim.room = 1000
        got = []
        for held in (850, 900, 901, 1000, 1001):
            sim.held_now = held
            got.append(sim.pressure_now())
        self.assertEqual(got, ["none", "none", "some", "some", "high"])

    def test_a_step_only_while_something_runs_or_waits_and_held_is_the_ledgers(self):
        """One slice from 5,000 to 8,000 ms in 20 s: three steps. The reading's `held` is what
        the ledger has reserved, eight handles of 8 MiB and the slice's 40, and not the bytes
        the engine holds of it."""
        seen = []

        def look(state, reading, now):
            seen.append((now // 1000, reading.held))
            return state, state["target"], ""

        sim, out = self.sim("controller", [(5000, "build", 0, 3000, None)], phase_ms=20000, controller=look)
        self.assertEqual((sim.ticks, sim.controller_calls), (20, 3))
        self.assertEqual(seen, [(5, 104 * MIB), (6, 104 * MIB), (7, 104 * MIB)])

    def test_a_changes_line_says_how_many_wait(self):
        """Five questions on four workers; the target is moved once while the fifth waits."""
        def move(state, reading, now):
            """A stand-in: to the ceiling at its first reading and ever after."""
            return state, state["ceiling"], "move"

        jobs = [(100, "rare", h, 5000, None) for h in range(5)]
        sim, _ = self.sim("controller", jobs, phase_ms=8000, controller=move, log=True)
        line = [x.split() for x in sim.log if x.startswith("T ") and x.split()[4] == "move"]
        self.assertEqual([x[6:] for x in line], [["none", "1"]])

    def test_the_log_names_the_floor_and_the_four_numbers_of_the_start(self):
        """Once, at the head of the controller's log, also where the process was ended later."""
        def look(state, reading, now):
            return state, state["target"], ""

        c = cell("middle", "planned", 25, load=0.5, bg=0, consequence="ended")
        sim = mt.Simulator(c, "controller", 0, SEED, phases=["quiet"], phase_ms=40000, controller=look, log=True,
                           room=[(0, 100), (1000, FALL), (12000, 100)], offered=[(100, "build", 0, 30000, None)])
        self.assertEqual(sim.run()["process_ended"], 1)
        expected = "S ceiling %d floor %d static %d target %d" % (256 * MIB, 48 * MIB, 224 * MIB, 224 * MIB)
        self.assertTrue(sim.log[0].startswith("H "))
        self.assertEqual(sim.log[1], expected)
        self.assertEqual([x for x in sim.log if x.startswith("S ")], [expected])
        for way in mt.WAYS + ("controller, off",):
            _, log = run(cell(), way, 0, log=True, phases=["surge"])
            self.assertEqual([x for x in log.split("\n") if x.startswith("S ")], [], way)

    def test_still_in_time_at_the_end_up_to_200_ms_and_not_after(self):
        """A question not done at the end, asked 200 ms before it, is still in time; 201, late."""
        for asked, expected in ((3800, (0, 1)), (3799, (1, 0))):
            sim, _ = self.sim("static", [(asked, "common", 0, 5000, None)], host="small")
            a = sim.figures["person"]["all"]
            self.assertEqual((a["never_late"], a["never_open"]), expected, asked)

    def test_ceiling_mean_holds_the_mean(self):
        sim, _ = self.sim("ceiling-mean", [], room=((0, 100), (1000, 25)))
        self.assertEqual(sim.target_points, [(0, 256 * MIB * 43 // 100)])

    def test_schedule_follows_the_plan_and_not_the_surprise(self):
        """Five minutes whole and five at three quarters; the phase halved lies over two changes."""
        sim = mt.Simulator(cell("middle", "planned", 75, load=0.5, bg=0), "schedule", 0, SEED,
                           phases=["halved"], phase_ms=1200000, offered=[])
        sim.run()
        planned = dict(sim.planned_points)
        self.assertIn(256 * MIB // 2, [v for _, v in sim.room_points])
        self.assertGreater(len(sim.target_points), 2)
        for t, value in sim.target_points:
            self.assertEqual(value, planned[t])
        # the plan by itself, not by the program's copy of it: whole and three quarters, never the half
        self.assertEqual({v for _, v in sim.target_points}, {256 * MIB, 192 * MIB})

    def test_static_holds_the_background_to_its_share(self):
        jobs = [(100, "merge", 0, 1000, None), (100, "merge", 1, 1000, None)]
        for setting, times in ((0, [1000, 2000]), (3, [1000, 1000])):
            sim, _ = self.sim("static", jobs, setting)
            self.assertEqual(sorted(sim.times[mt.BACKGROUND]), times, setting)

    def test_work_never_done_and_those_still_waiting(self):
        jobs = [(100, "common", 0, 5000, None), (101, "common", 0, 5000, None)]
        _, out = self.sim("told", jobs, host="small", phase_ms=2000)
        self.assertEqual((out["offered_person"], out["person_done"], out["never_done_person"]), (2, 0, 2))
        self.assertEqual(out["person_longest_wait_ms"], 1899)

    def test_a_cancelled_question_is_asked_once_more(self):
        _, out = self.sim("told", [(100, "common", 0, 150, 50)])
        self.assertEqual((out["offered_person"], out["cancelled"], out["person_done"]), (2, 1, 1))

    def test_every_job_offered_is_done_refused_cancelled_or_never_done(self):
        seen = dict.fromkeys(("refused_notes", "notes_never_done", "refused", "cancelled", "never"), 0)
        for host in ("small", "middle"):
            for way in mt.WAYS:
                out, _ = run(cell(host, load=2.0, bg=50), way, phases=["steady", "cancels"], phase_ms=40000)
                person, back, notes = (sum(out["refused_%s_%s" % (name, why)]
                                           for why in ("never_fits", "line_full", "closing"))
                                       for name in ("person", "background", "notes"))
                self.assertEqual(out["offered_person"], out["person_done"] + person + out["cancelled"]
                                 + out["never_done_person"], (host, way))
                self.assertEqual(out["offered_background"],
                                 out["background_done"] + back + out["never_done_background"], (host, way))
                self.assertEqual(out["offered_notes"],
                                 out["notes_found"] + notes + out["notes_never_done"], (host, way))
                for key, value in (("refused_notes", notes), ("notes_never_done", out["notes_never_done"]),
                                   ("refused", person), ("cancelled", out["cancelled"]),
                                   ("never", out["never_done_person"])):
                    seen[key] += value
        self.assertTrue(all(seen.values()), seen)          # each count was put to the test

    def test_a_turn_is_a_change_of_direction(self):
        """Up, up, down, down, up: five changes and two turns."""
        steps = iter((230000, 240000, 235000, 232000, 245000))      # it starts at 229,376

        def move(state, reading, now):
            return state, next(steps, 245000), "move"

        _, out = self.sim("controller", [(100, "build", 0, 9000, None)], room=((0, 50),), phase_ms=8000,
                          controller=move)
        self.assertEqual((out["target_changes"], out["target_turns"]), (5, 2))

    def test_settling_on_two_rooms(self):
        """ceiling-low holds 64 MiB: never near the room of 256, at once at the room of 64."""
        _, out = self.sim("ceiling-low", [], room=((0, 100), (1000, 25)))
        self.assertEqual((out["target_settled"], out["target_unsettled"], out["target_settle_ms"],
                          out["target_above_room_kib"]), (1, 1, 0, 0))


class CountersAndTheLog(unittest.TestCase):
    """L5 and L6 of the test of S8-T23."""

    def test_the_counters_by_hand(self):
        led = mt.Ledger(100, (50, 100))
        a, b, c = led.ask(40, 0), led.ask(20, 0), led.ask(30, 1)
        led.cancel(b)
        led.release(a)
        st = led.status()
        self.assertEqual((st["held"], st["held_most"], st["let_in"], st["ended"]), (30, 70, 2, 2))
        self.assertEqual(st["tenants"], [{"ceiling": 50, "held": 0, "held_most": 40},
                                         {"ceiling": 100, "held": 30, "held_most": 30}])
        led.release(c)
        self.assertEqual(led.status()["ended"], 3)

    def test_the_host_counts_waits_reasons_and_the_age_of_the_reading(self):
        def move(state, reading, now):
            """A stand-in: two targets in turn."""
            return state, state["ceiling"] if now // 1000 % 2 else state["static"], "move"

        sim = mt.Simulator(cell("middle", "never", None, age=5, load=2.0), "controller", 0, SEED, phase_ms=20000,
                           phases=["surge"], controller=move)
        out = sim.run()
        st = sim.status()
        self.assertEqual(st["target_changes"], {"move": out["target_changes"]})
        self.assertGreater(out["target_changes"], 5)
        self.assertEqual(st["age_of_reading_ms"], 5000)
        self.assertEqual(st["longest_wait_ms"], {"person": sim.waits[0], "background": sim.waits[1]})
        for name in ("held_most", "tenants", "let_in", "ended"):
            self.assertIn(name, st)

    def test_the_log_shows_each_reading_and_says_a_controller_was_there(self):
        seen = []

        def move(state, reading, now):
            """A stand-in that keeps what it was handed."""
            target = state["ceiling"] if now // 1000 % 2 else state["static"]
            seen.append("G %d %s %s %d %d %d %d move" % (
                now, "-" if reading.taken_at_ms is None else reading.taken_at_ms, reading.pressure,
                reading.longest_wait_ms, reading.waiting, reading.held, target))
            return state, target, "move"

        c = cell("middle", "never", None, load=2.0)
        out, log = run(c, "controller", log=True, controller=move, phase_ms=20000, phases=["surge"])
        lines = log.split("\n")
        self.assertIn('"controller": true', lines[0])
        self.assertIn('"controller": false', run(c, "told", log=True)[1].split("\n")[0])
        self.assertEqual([line for line in lines if line.startswith("G ")], seen)
        changes = [line.split() for line in lines if line.startswith("T ") and line.split()[4] == "move"]
        self.assertEqual(len(changes), out["target_changes"])
        self.assertTrue(all(len(x) == 8 and x[6] in ("none", "some", "high", "unknown") and x[7].isdigit()
                            for x in changes))
        self.assertTrue(mt.play_back(log, controller=move))
        self.assertFalse(mt.play_back(log))


class PlayBack(unittest.TestCase):
    def test_the_same_bytes_and_one_changed_byte_refused(self):
        for way in ("told", "hand"):
            _, log = run(cell(), way, log=True, phases=["surge", "cancels"])
            self.assertTrue(mt.play_back(log), way)
            _, again = run(cell(), way, log=True, phases=["surge", "cancels"])
            self.assertEqual(log, again)
            lines = log.split("\n")
            for at in (0, len(lines) // 2, len(lines) - 2):
                line = lines[at]
                spot = max(i for i, ch in enumerate(line) if ch.isdigit())
                changed = line[:spot] + str((int(line[spot]) + 1) % 10) + line[spot + 1:]
                self.assertFalse(mt.play_back("\n".join(lines[:at] + [changed] + lines[at + 1:])), (way, at))
            self.assertFalse(mt.play_back(log[:-1]))
            self.assertFalse(mt.play_back("no log at all"))

    def test_keeping_a_log_changes_nothing(self):
        for way in mt.WAYS:
            self.assertEqual(run(cell(), way, log=True)[0], run(cell(), way)[0], way)


if __name__ == "__main__":
    unittest.main()
