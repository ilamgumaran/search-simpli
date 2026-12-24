"""S9-T2 (the vision's tool T-08): `scripts/gen_phone_shape.py`.

The script writes the same bytes every time. The kept digests below are of
two small shapes and of the full one (1,700 read files and 80,000 waiting
entries), which is made once on every run to hold the script's defaults.
`PHONE_SHAPE_LONG=1` makes the full one twice and compares the runs, and, with
an engine, prints on stderr the bytes each named change writes. No figure is a
bar here.

The engine part builds `searchd` (or takes `$SEARCHD_BINARY`) and applies the
requests; `SEARCH_SIMPLI_NO_ZIG=1` skips it. All names are invented."""

import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
SCRIPT = SCRIPTS / "gen_phone_shape.py"

LONG = os.environ.get("PHONE_SHAPE_LONG") == "1"
SMALL = ["--read", "40", "--waiting", "600", "--read-slice", "15", "--waiting-slice", "250"]
SMALL_DIGESTS = {
    "files_sha256": "ccd93d8cbb481e18b4263c4dfc945ac58b5adee969d1d59ffe0a0756cbddca08",
    "requests_sha256": "e1b37dc08179bcc84f46a9009b68f02a278540f4f729f08ad12e791fb73f286d",
}
LONG_NAMES = SMALL + ["--path-mean", "155"]
LONG_NAMES_DIGESTS = {
    "files_sha256": "ccd93d8cbb481e18b4263c4dfc945ac58b5adee969d1d59ffe0a0756cbddca08",
    "requests_sha256": "f54eb973f143b92a76826acd8c3c0e84d82f1cd7bf68a1055b3a168d92c23225",
}
FULL_DIGESTS = {
    "files_sha256": "138e493f38a58e9f45891a602a128c278119b2a811a99877d8d1a92acadbfeaf",
    "requests_sha256": "2b0ea153c32c1534178b475171ec615dcd20941e88e99e5917dd844b5a250ff8",
}


def generate(out_dir: Path, arguments: list, script: Path = SCRIPT, hash_seed: str = "1") -> dict:
    """One run in a process of its own; its summary."""
    environment = dict(os.environ, PYTHONHASHSEED=hash_seed, PYTHONPATH=str(SCRIPTS),
                       PYTHONDONTWRITEBYTECODE="1")
    done = subprocess.run([sys.executable, str(script), str(out_dir), *arguments],
                          capture_output=True, text=True, encoding="utf-8", env=environment,
                          timeout=600)
    if done.returncode != 0:
        raise AssertionError(f"gen_phone_shape failed ({done.returncode}):\n{done.stderr}")
    return json.loads(done.stdout)


def contents(top: Path) -> dict:
    return {p.relative_to(top).as_posix(): p.read_bytes() for p in sorted(top.rglob("*")) if p.is_file()}


def requests_of(out_dir: Path) -> list:
    return [json.loads(p.read_bytes()) for p in sorted((out_dir / "requests").glob("base-*.json"))]


def change_of(out_dir: Path, name: str) -> list:
    return json.loads((out_dir / "requests" / f"change-{name}.json").read_bytes())["changes"]


def digests(summary: dict) -> dict:
    return {key: summary[key] for key in ("files_sha256", "requests_sha256")}


class Scratch(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.tmp = Path(scratch.name)


class SameBytesTests(Scratch):
    def two_runs(self, name: str, arguments: list, script: Path = SCRIPT) -> tuple:
        """Two runs that differ in what a run may differ in: the process and
        Python's string hashing."""
        first, second = self.tmp / f"{name}-1", self.tmp / f"{name}-2"
        return (generate(first, arguments, script, "1"), generate(second, arguments, script, "2"),
                first, second)

    def check_same(self, summary_1: dict, summary_2: dict, first: Path, second: Path) -> None:
        self.assertEqual(digests(summary_1), digests(summary_2), "the second run wrote other bytes")
        self.assertEqual(contents(first), contents(second), "the second run wrote other bytes")

    def test_two_runs_write_the_kept_bytes(self) -> None:
        one, two, first, second = self.two_runs("small", SMALL)
        self.check_same(one, two, first, second)
        self.assertEqual(digests(one), SMALL_DIGESTS)

    def test_long_names_write_the_kept_bytes(self) -> None:
        one, two, first, second = self.two_runs("long-names", LONG_NAMES)
        self.check_same(one, two, first, second)
        self.assertEqual(digests(one), LONG_NAMES_DIGESTS)
        self.assertAlmostEqual(one["waiting_path_bytes"]["mean"], 155, delta=2)

    def test_a_run_that_differs_the_second_time_is_caught(self) -> None:
        """The planted fault: a copy of the script whose draws depend on the
        process as well as on the seed."""
        source = SCRIPT.read_text(encoding="utf-8")
        line = "self.rng = random.Random(seed)"
        self.assertEqual(source.count(line), 1, "the line the fault is planted in has moved")
        faulty = self.tmp / "gen_phone_shape_faulty.py"
        faulty.write_text(source.replace(line, "self.rng = random.Random(seed + __import__('os').getpid())"),
                          encoding="utf-8")
        one, two, first, second = self.two_runs("faulty", SMALL, faulty)
        with self.assertRaisesRegex(AssertionError, "other bytes"):
            self.check_same(one, two, first, second)

    def test_the_digest_sees_one_changed_byte(self) -> None:
        sys.path.insert(0, str(SCRIPTS))
        self.addCleanup(sys.path.remove, str(SCRIPTS))
        from gen_phone_shape import tree_digest

        top = self.tmp / "tree"
        (top / "a").mkdir(parents=True)
        (top / "a" / "one").write_bytes(b"one")
        before = tree_digest(top)
        (top / "a" / "two").write_bytes(b"")
        with_two = tree_digest(top)
        (top / "a" / "one").write_bytes(b"onf")
        self.assertEqual(len({before, with_two, tree_digest(top)}), 3)

    def test_the_defaults_write_the_kept_full_shape(self) -> None:
        """One run with no argument: the only thing that holds the script's
        own counts, folders and slices."""
        summary = generate(self.tmp / "defaults", [])
        self.assertEqual(digests(summary), FULL_DIGESTS)

    @unittest.skipUnless(LONG, "PHONE_SHAPE_LONG=1 makes the full shape twice")
    def test_the_full_shape_writes_the_kept_bytes(self) -> None:
        one, two, first, second = self.two_runs("full", [])
        self.check_same(one, two, first, second)
        self.assertEqual(digests(one), FULL_DIGESTS)
        self.assertEqual((one["read_files"], one["waiting_entries"]), (1700, 80000))
        self.assertAlmostEqual(one["waiting_path_bytes"]["mean"], 48, delta=0.5)


class ShapeTests(Scratch):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.out = cls.tmp / "shape"
        cls.summary = generate(cls.out, SMALL)
        cls.base = [change for request in requests_of(cls.out) for change in request["changes"]]
        cls.reads = [c for c in cls.base if c["op"] == "add"]
        cls.waits = [c for c in cls.base if c["op"] == "pending"]

    def test_counts_roots_and_slices(self) -> None:
        self.assertEqual((len(self.reads), len(self.waits)), (40, 600))
        self.assertEqual([len(r["changes"]) for r in requests_of(self.out)], [15, 15, 10, 250, 250, 100])
        roots = requests_of(self.out)[0]["roots"]
        self.assertEqual(len(roots), 4)
        self.assertEqual(sum(1 for r in roots if "required_labels" in r), 1)
        self.assertEqual({c["root_id"] for c in self.base}, {r["root_id"] for r in roots})
        keys = [(c["root_id"], c["path"].encode("utf-8")) for c in self.base]
        self.assertEqual(len(set(keys)), len(keys), "a path twice")
        self.assertEqual(self.summary["label_sets"], 4)
        labelled = sum(1 for c in self.base if c.get("required_labels"))
        self.assertEqual(labelled, self.summary["labelled_entries"])
        self.assertTrue(0 < labelled < len(self.base) / 4)

    def test_the_files_are_the_read_files(self) -> None:
        written = contents(self.out / "files")
        self.assertEqual(sorted(written), sorted(f"{c['root_id']}/{c['path']}" for c in self.reads))
        self.assertTrue(all(950 <= len(data) <= 3001 for data in written.values()))
        for c in self.reads:
            self.assertEqual(written[f"{c['root_id']}/{c['path']}"], base64.b64decode(c["content_base64"]),
                             f"{c['path']}: the file is not the request's text")

    def test_waiting_entries_carry_the_labels_of_the_rule(self) -> None:
        """By the entry's place among the waiting ones: one in 50 has two
        labels, one in 20 the second, one in 10 the first, the others none."""
        labels = [c.get("required_labels", []) for c in self.waits]
        first, second = labels[3], labels[7]
        self.assertEqual((len(first), len(second)), (1, 1), "a waiting entry lost its label")
        self.assertNotEqual(first, second)
        for number, got in enumerate(labels):
            if number % 50 == 9:
                wanted = first + second
            elif number % 20 == 7:
                wanted = second
            elif number % 10 == 3:
                wanted = first
            else:
                wanted = []
            self.assertEqual(got, wanted, f"waiting entry {number}")

    def test_the_hard_names(self) -> None:
        paths = [c["path"] for c in self.waits]
        names = [p.rsplit("/", 1)[1] for p in paths]
        self.assertEqual(sum(1 for n in names if any("\u0b80" <= ch <= "\u0bff" for ch in n)), 2)
        self.assertEqual(sum(1 for n in names if n.startswith(".")), 2)
        self.assertEqual(sum(1 for p in paths if len(p.encode("utf-8")) == 240), 2)
        decomposed = [p for p in paths if unicodedata.normalize("NFC", p) != p]
        self.assertEqual(len(decomposed), 2)
        self.assertTrue(all(unicodedata.normalize("NFC", p) in paths for p in decomposed))

    def test_the_named_changes(self) -> None:
        self.assertEqual(self.summary["changes"], ["add", "file", "nothing", "read", "remove", "rename"])
        held = {(c["root_id"], c["path"]): c["op"] for c in self.base}
        (one,) = change_of(self.out, "file")
        self.assertEqual((one["op"], held[one["root_id"], one["path"]]), ("change", "add"))
        (one,) = change_of(self.out, "add")
        self.assertEqual(one["op"], "pending")
        self.assertNotIn((one["root_id"], one["path"]), held)
        for name, op in (("remove", "remove"), ("read", "add")):
            (one,) = change_of(self.out, name)
            self.assertEqual((one["op"], held[one["root_id"], one["path"]]), (op, "pending"))
        (one,) = change_of(self.out, "read")
        self.assertTrue(base64.b64decode(one["content_base64"]).strip(), "change-read has no text")
        (one,) = change_of(self.out, "remove")
        self.assertRegex(one["path"], r"\A[a-z]+-[a-z]+-\d{4}/[a-z]+-[a-z]+-\d{6}\.[a-z0-9]+\Z",
                         "change-remove takes a name that is not ordinary")
        (one,) = change_of(self.out, "rename")
        self.assertEqual((one["op"], held[one["root_id"], one["moved_from"]]), ("move", "add"))
        self.assertNotIn((one["root_id"], one["path"]), held)
        self.assertEqual(change_of(self.out, "nothing"), [])

    def test_no_waiting_entry_leaves_two_changes_out(self) -> None:
        summary = generate(self.tmp / "none", ["--read", "5", "--waiting", "0"])
        self.assertEqual(summary["changes"], ["add", "file", "nothing", "rename"])
        self.assertEqual(summary["base_requests"], 1)

    def test_a_folder_that_is_not_empty_is_left_alone(self) -> None:
        before = contents(self.out)
        with self.assertRaisesRegex(AssertionError, r"failed \(2\)"):
            generate(self.out, SMALL)
        self.assertEqual(contents(self.out), before)


def build_searchd(scratch: Path) -> Path:
    override = os.environ.get("SEARCHD_BINARY")
    if override:
        return Path(override)
    if shutil.which("zig") is None:
        raise AssertionError("zig is not on PATH and SEARCHD_BINARY is not set")
    prefix = scratch / "prefix"
    # The long run prints bytes, which do not depend on the build mode; the
    # release build keeps its 20 writes of the full shape short.
    mode = ["-Doptimize=ReleaseFast"] if LONG else []
    built = subprocess.run(["zig", "build", *mode, "--prefix", str(prefix)], cwd=ROOT / "zig",
                           capture_output=True, text=True, timeout=540)
    if built.returncode != 0:
        raise AssertionError("zig build failed:\n" + built.stderr)
    return prefix / "bin" / "searchd"


def apply(searchd: Path, index: Path, request: Path) -> dict:
    done = subprocess.run([str(searchd), "apply", str(index), "--changes", str(request),
                           "--filename-index", "--json"], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=300)
    if done.returncode != 0:
        raise AssertionError(f"apply {request.name} failed ({done.returncode}):\n{done.stderr}")
    return json.loads(done.stdout)


def files_of(index: Path) -> dict:
    """Name of each file of the index, and what tells that it was written."""
    return {p.name: (p.stat().st_ino, p.stat().st_mtime_ns, p.stat().st_size)
            for p in index.iterdir() if p.is_file()}


def written_by(before: dict, after: dict) -> dict:
    """The size of each file that is new or was replaced."""
    return {name: stamp[2] for name, stamp in after.items() if before.get(name) != stamp}


def build_and_change(searchd: Path, out: Path, work: Path) -> tuple:
    """Build the index of `out` under `work`, then apply each named change to
    a copy of it: (reports of the base requests, {change: (report, written)})."""
    index = work / "base"
    reports = [apply(searchd, index, p) for p in sorted((out / "requests").glob("base-*.json"))]
    changes = {}
    for request in sorted((out / "requests").glob("change-*.json")):
        name = request.stem[len("change-"):]
        copy = work / f"after-{name}"
        shutil.copytree(index, copy)
        before = files_of(copy)
        report = apply(searchd, copy, request)
        changes[name] = (report, written_by(before, files_of(copy)))
    return reports, changes


def figures(written: dict) -> tuple:
    """(bytes written, bytes of `MANIFEST` and the state section among them)."""
    listed = sum(size for name, size in written.items()
                 if name == "MANIFEST" or name.endswith(".hybstate"))
    return sum(written.values()), listed


class EngineTests(Scratch):
    @classmethod
    def setUpClass(cls) -> None:
        if os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1":
            raise unittest.SkipTest("SEARCH_SIMPLI_NO_ZIG=1: this environment deliberately has no Zig (CI)")
        super().setUpClass()
        cls.searchd = build_searchd(cls.tmp)

    def built(self, name: str, arguments: list) -> tuple:
        out = self.tmp / f"{name}-shape"
        summary = generate(out, arguments)
        reports, changes = build_and_change(self.searchd, out, self.tmp / name)
        self.assertEqual(sum(r["added"] for r in reports), summary["read_files"])
        self.assertEqual(sum(r["pending"] for r in reports), summary["waiting_entries"])
        for report in reports + [report for report, _ in changes.values()]:
            self.assertEqual((report["rejected"], report["conflicts"]), ([], []))
        return reports, changes

    def test_the_engine_takes_every_request(self) -> None:
        _, changes = self.built("small", SMALL)
        counted = ("added", "changed", "removed", "moved", "pending")
        got = {name: {k: report[k] for k in counted if report[k]} for name, (report, _) in changes.items()}
        self.assertEqual(got, {"add": {"pending": 1}, "file": {"changed": 1}, "nothing": {},
                               "read": {"added": 1}, "remove": {"removed": 1}, "rename": {"moved": 1}})
        self.assertIs(changes["nothing"][0].get("published"), False)
        self.assertEqual(changes["nothing"][1].get("MANIFEST"), None)
        self.assertIn("MANIFEST", changes["remove"][1])

    @unittest.skipUnless(LONG, "PHONE_SHAPE_LONG=1 makes the full shape")
    def test_the_bytes_each_change_writes_on_the_full_shape(self) -> None:
        _, changes = self.built("full", [])
        for name, (_, written) in changes.items():
            total, listed = figures(written)
            share = f"{100 * listed / total:.1f}" if total else "-"
            print(f"\nphone shape, change {name}: {total} bytes written, "
                  f"MANIFEST and state {listed} ({share} %)", file=sys.stderr)


if __name__ == "__main__":
    unittest.main()
