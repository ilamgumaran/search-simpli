"""S8-T23: `scripts/research/moving_target.py`, step 6a of HYP-6, first part.

The ledger on cases worked by hand; each condition planted and caught; each plain way
on tiny scripts; the grid's count; playback to the same bytes; the place where a
controller would be handed its readings. No registered seed is run here: the seeds
are 9000 and up, the phases are cut short, and the work is invented."""

import importlib.util
import io
import unittest
from contextlib import redirect_stdout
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


def cell(host="middle", shape="jolts", depth=25, age=0, load=1.2, bg=20):
    return mt.Cell(host, shape, None if shape == "never" else depth, age, load, bg)


def run(c, way, setting=1, seed=SEED, **kw):
    kw.setdefault("phase_ms", SHORT)
    return mt.simulate(c, way, setting, seed, **kw)


def keep_still(state, reading, now):
    return state, state["target"], "still"


class Grid(unittest.TestCase):
    def test_2340_cells_all_different(self):
        grid = mt.cells()
        self.assertEqual(len(grid), 2340)
        self.assertEqual(len(set(grid)), 2340)
        self.assertEqual(len({mt.work_key(c) for c in grid}), 468)
        self.assertEqual({c.host for c in grid}, {"small", "middle", "large"})
        self.assertEqual(sum(c.shape == "never" for c in grid), 180)
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(mt.main(["--cells"]), 0)
        self.assertEqual(out.getvalue().splitlines()[-1], "2340 cells")

    def test_the_registered_seeds_are_refused(self):
        self.assertEqual(len(set(mt.CHOOSE_SEEDS)), 10)
        self.assertEqual(len(set(mt.JUDGE_SEEDS)), 10)
        self.assertEqual(len(set(mt.REGISTERED_SEEDS)), 20)
        self.assertNotIn(SEED, mt.REGISTERED_SEEDS)
        for seed in mt.REGISTERED_SEEDS:
            with self.assertRaises(ValueError):
                mt.Simulator(cell(), "told", 0, seed)

    def test_the_same_number_of_settings_for_every_way(self):
        self.assertEqual(sorted(mt.SETTINGS), sorted(mt.WAYS))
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

    def times(self, way, setting=0, shape="planned"):
        c = cell("middle", shape, 25, load=0.5, bg=0)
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
    def test_a_way_that_never_moves_is_ceiling_mean_byte_for_byte(self):
        for host in ("middle", "large"):
            c = cell(host, age=5)
            plain, log = run(c, "ceiling-mean", log=True)
            given, again = run(c, "ceiling-mean", log=True, controller=keep_still)
            self.assertEqual(log, again, host)
            self.assertEqual(plain, given, host)

    def test_the_signal_has_the_age_the_cell_says(self):
        for age in (0, 1, 5, 30, None):
            seen = []

            def watch(state, reading, now, seen=seen):
                seen.append((now, reading))
                return state, state["target"], ""

            sim = mt.Simulator(cell(age=age), "ceiling-mean", 1, SEED, phase_ms=20000, controller=watch,
                               phases=["surge", "missing", "surge"])
            sim.run()
            self.assertEqual(sim.controller_calls, len(seen))
            self.assertGreater(len(seen), 20)
            for now, reading in seen:
                self.assertEqual(now % 1000, 0)
                if reading.taken_at_ms is None:
                    self.assertEqual(reading.pressure, "unknown")
                    self.assertTrue(age is None or 20000 <= now < 40000 + 1000 * age or now < 1000 * age, (age, now))
                else:
                    self.assertEqual(now - reading.taken_at_ms, 1000 * age)
                    self.assertFalse(20000 <= now < 40000)
                    self.assertIn(reading.pressure, ("none", "some", "high"))

    def test_a_way_that_moves_is_logged_and_counted(self):
        def swing(state, reading, now):
            high = state["ceiling"] if now // 1000 % 2 else state["ceiling"] // 2
            return state, high, "swing"

        c = cell("large", "never", None, load=2.0)
        out, log = run(c, "ceiling-mean", controller=swing, log=True)
        self.assertGreater(out["target_changes"], 10)
        self.assertGreater(out["target_turns"], 10)
        self.assertIn(" swing ", log)

    def test_only_ceiling_mean_is_taken_over(self):
        with self.assertRaises(ValueError):
            mt.Simulator(cell(), "told", 0, SEED, controller=keep_still)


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
