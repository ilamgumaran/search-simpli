"""S1-T8 criterion 3 pin: run the real `searchd` binary and read its exit
statuses, so a usage error (2), a failure of the work (1) and `--help` (stdout,
0) cannot drift together. Zig unit tests cannot see `main.zig`'s exit paths.

Finding the binary: `$SEARCHD_BINARY` if set; otherwise one `zig build
--prefix <tmp>` (Debug) of `zig/`, which needs `zig` on PATH (the env file
puts it there). The test fails, not skips, if neither is available, with one
exception: `SEARCH_SIMPLI_NO_ZIG=1`, which the CI workflow sets because its runner
deliberately has no Zig. Only that explicit opt-out skips; nothing implicit does."""

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_GENERATION = "18446744073709551615"
MAX_TRACES = (
    "MANIFEST",
    "INDEX-STATE.json",
    f"documents-{MAX_GENERATION}.hybseg",
    f"lexical-{MAX_GENERATION}.hyblex",
)
# S1-T23: the six names `nextFreeGeneration` probes for each candidate.
SLOT_PATTERNS = (
    "documents-{}.hybseg",
    "lexical-{}.hyblex",
    "source-{}.hybsrc",
    "filenames-{}.hybseg",
    "filename-lexical-{}.hyblex",
    "state-{}.hybstate",
)


def entries(directory: Path) -> dict:
    """Every entry by name: a link's target text, a regular file's bytes, or
    "<dir>"; nothing is followed."""
    found = {}
    for path in directory.iterdir():
        if path.is_symlink():
            found[path.name] = ("link", os.readlink(path))
        elif path.is_file():
            found[path.name] = ("file", path.read_bytes())
        else:
            found[path.name] = ("dir", None)
    return found


class CliProcessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1":
            raise unittest.SkipTest(
                "SEARCH_SIMPLI_NO_ZIG=1: this environment deliberately has no Zig (CI); "
                "run locally with the pinned toolchain"
            )
        cls.scratch = tempfile.TemporaryDirectory()
        override = os.environ.get("SEARCHD_BINARY")
        if override:
            cls.binary = Path(override)
        else:
            if shutil.which("zig") is None:
                raise AssertionError("zig is not on PATH and SEARCHD_BINARY is not set")
            prefix = Path(cls.scratch.name) / "prefix"
            built = subprocess.run(
                ["zig", "build", "--prefix", str(prefix)],
                cwd=ROOT / "zig", capture_output=True, text=True,
            )
            if built.returncode != 0:
                raise AssertionError("zig build failed:\n" + built.stderr)
            cls.binary = prefix / "bin" / "searchd"
        if not cls.binary.is_file():
            raise AssertionError(f"no searchd binary at {cls.binary}")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.scratch.cleanup()

    def run_searchd(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [str(self.binary), *args], capture_output=True, text=True,
            stdin=subprocess.DEVNULL, timeout=60,
        )

    def test_usage_error_exits_2_with_exactly_one_stderr_line(self) -> None:
        result = self.run_searchd("frobnicate")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertEqual(len(result.stderr.splitlines()), 1, result.stderr)

    def test_invalid_value_exits_2_before_any_work(self) -> None:
        out = Path(self.scratch.name) / "generation-zero-out"
        folder = Path(self.scratch.name) / "docs"
        folder.mkdir(exist_ok=True)
        (folder / "a.md").write_text("hello\n", encoding="utf-8")
        result = self.run_searchd("index", str(folder), "--out", str(out), "--generation", "0")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertEqual(len(result.stderr.splitlines()), 1, result.stderr)
        self.assertFalse(out.exists(), "a usage error must not create --out")
        bench = self.run_searchd("benchmark", "1", "0", "1", "vector")
        self.assertEqual(bench.returncode, 2)
        self.assertEqual(len(bench.stderr.splitlines()), 1, bench.stderr)

    def test_work_failure_exits_1_not_2(self) -> None:
        missing = Path(self.scratch.name) / "no-such-snapshot"
        for command in ("query", "evidence"):
            result = self.run_searchd(command, str(missing), "x")
            self.assertEqual(result.returncode, 1, (command, result.stderr))
            self.assertEqual(result.stdout, "")
            self.assertIn("FileNotFound", result.stderr)

    def test_help_prints_to_stdout_and_exits_0(self) -> None:
        for flag in ("--help", "-h"):
            result = self.run_searchd(flag)
            self.assertEqual(result.returncode, 0, flag)
            self.assertIn("Commands:", result.stdout)
            self.assertEqual(result.stderr, "", flag)

    def test_unreadable_file_is_counted_not_a_failure_and_help_says_so(self) -> None:
        folder = Path(self.scratch.name) / "unreadable-docs"
        folder.mkdir(exist_ok=True)
        (folder / "a.md").write_text("hello\n", encoding="utf-8")
        locked = folder / "b.md"
        locked.write_text("secret\n", encoding="utf-8")
        locked.chmod(0)
        try:
            try:
                locked.read_bytes()
                self.skipTest("cannot make a file unreadable here (running as root?)")
            except PermissionError:
                pass
            result = self.run_searchd("index", str(folder), "--out", str(Path(self.scratch.name) / "unreadable-out"))
        finally:
            locked.chmod(0o644)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("unreadable=1", result.stdout)
        # The usage text must say what the binary does, not the opposite.
        text = self.run_searchd("--help").stdout.replace("\n", " ")
        self.assertNotIn("an unreadable file)", text)
        self.assertIn("An unreadable file inside the folder does not fail `index`: it exits 0 and counts the file in `unreadable`", " ".join(text.split()))

    def test_bare_invocation_prints_usage_to_stderr_and_exits_2(self) -> None:
        result = self.run_searchd()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("Commands:", result.stderr)

    def test_invalid_utf8_query_exits_2_with_one_line_and_serve_reports_an_error(self) -> None:
        """S2-T11: a query text that is not UTF-8 is a usage error, on both analyzers."""
        folder = Path(self.scratch.name) / "utf8-docs"
        folder.mkdir(exist_ok=True)
        (folder / "a.md").write_text("hybrid retrieval ranks documents\n", encoding="utf-8")
        for analyzer in ("v1", "v2"):
            snapshot = Path(self.scratch.name) / f"utf8-{analyzer}"
            built = self.run_searchd("index", str(folder), "--out", str(snapshot), "--analyzer", analyzer)
            self.assertEqual(built.returncode, 0, built.stderr)
            for command in ("query", "evidence"):
                for raw in (b"caf\xff", b"\x80", b"hybrid \xfe\xff"):
                    result = subprocess.run(
                        [str(self.binary), command, str(snapshot), raw],
                        capture_output=True, stdin=subprocess.DEVNULL, timeout=20,
                    )
                    self.assertEqual(result.returncode, 2, (analyzer, command, raw, result.stderr))
                    self.assertEqual(result.stdout, b"")
                    self.assertEqual(len(result.stderr.splitlines()), 1, result.stderr)
                    self.assertIn(b"not valid UTF-8", result.stderr)
            # serve: the JSON-RPC line is an error, never a result, and the server stays up.
            requests = (
                b'{"jsonrpc":"2.0","id":1,"method":"search_knowledge","params":{"query":"caf\xff"}}\n'
                b'{"jsonrpc":"2.0","id":2,"method":"search_knowledge","params":{"query":"caf\\udc00"}}\n'
                b'{"jsonrpc":"2.0","id":3,"method":"search_knowledge","params":{"query":"hybrid","retrieval_mode":"lexical"}}\n'
            )
            served = subprocess.run(
                [str(self.binary), "serve", str(snapshot)], input=requests,
                capture_output=True, timeout=20,
            )
            lines = served.stdout.splitlines()
            self.assertEqual(len(lines), 3, served.stdout)
            self.assertIn(b'"error"', lines[0])
            self.assertIn(b'"error"', lines[1])
            self.assertIn(b'"result"', lines[2])

    def test_no_free_generation_names_the_file(self) -> None:
        """S1-T18: a stray section file at u64 max stops a self-numbered publish;
        the one stderr line names the file (not the directory) and its number."""
        base = Path(self.scratch.name) / "no-free-generation"
        folder = base / "docs"
        out = base / "out"
        folder.mkdir(parents=True)
        (folder / "a.md").write_text("alpha beta\n", encoding="utf-8")
        first = self.run_searchd("index", str(folder), "--out", str(out), "--analyzer", "v2")
        self.assertEqual(first.returncode, 0, first.stderr)
        stray = "lexical-18446744073709551615.hyblex"
        (out / stray).write_bytes(b"x")
        # S6-T56 (CAP-28): a file changes first, or the update would change nothing and need no number.
        (folder / "a.md").write_text("alpha beta gamma\n", encoding="utf-8")
        result = self.run_searchd("index", str(folder), "--out", str(out), "--analyzer", "v2", "--update")
        self.assertEqual(result.returncode, 1, result.stderr)
        lines = result.stderr.splitlines()
        self.assertEqual(len(lines), 1, result.stderr)
        self.assertTrue(lines[0].startswith("error: NoFreeGeneration"), lines[0])
        self.assertIn(stray, lines[0])
        self.assertIn("18446744073709551615", lines[0])
        self.assertNotIn(str(out), lines[0])

    def require_symlinks(self, base: Path) -> None:
        probe = base / "symlink-probe"
        try:
            probe.symlink_to("absent")
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"symlinks unavailable: {exc}")
        probe.unlink()

    def test_auto_generation_routes_around_dangling_and_looping_section_links(self) -> None:
        """S1-T23 (PR #11): a dangling link and a link to itself reserve their
        own slot names; a fresh index and an update publish to the exact next
        free generation and leave every link, its absent target and the
        earlier snapshot as they were."""
        base = Path(self.scratch.name) / "linked-generation-names"
        folder = base / "docs"
        folder.mkdir(parents=True)
        (folder / "a.md").write_text("alpha beta\n", encoding="utf-8")
        self.require_symlinks(base)

        # Fresh directory: one link per probed name on generations 1..6,
        # dangling and self-referential in turn, so 7 is the first number
        # whose six names are free (links are not traces: nothing raises it).
        fresh = base / "fresh"
        fresh.mkdir()
        fresh_links = {}
        for number, pattern in enumerate(SLOT_PATTERNS, start=1):
            name = pattern.format(number)
            fresh_links[name] = "absent" if number % 2 else name
        for name, target in fresh_links.items():
            (fresh / name).symlink_to(target)
        result = self.run_searchd("index", str(folder), "--out", str(fresh), "--analyzer", "v2")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(re.findall(r"\bgeneration=(\d+)\b", result.stdout), ["7"], result.stdout)
        for name, target in fresh_links.items():
            self.assertEqual(os.readlink(fresh / name), target)
        self.assertFalse(os.path.lexists(fresh / "absent"))
        fresh_query = self.run_searchd("query", str(fresh), "alpha")
        self.assertEqual(fresh_query.returncode, 0, fresh_query.stderr)
        self.assertIn("a.md", fresh_query.stdout)

        # Existing snapshot at generation 1, then the branch's two links.
        existing = base / "existing"
        first = self.run_searchd("index", str(folder), "--out", str(existing), "--analyzer", "v2")
        self.assertEqual(first.returncode, 0, first.stderr)
        saved = {p.name: p.read_bytes() for p in existing.iterdir() if p.is_file()}
        # Today's generation 1 is four sections; the comparison below is not vacuous.
        for pattern in ("documents-{}.hybseg", "lexical-{}.hyblex", "source-{}.hybsrc", "state-{}.hybstate"):
            self.assertIn(pattern.format(1), saved)
        links = {
            "lexical-2.hyblex": "absent",
            "documents-3.hybseg": "documents-3.hybseg",
        }
        for name, target in links.items():
            (existing / name).symlink_to(target)
        # S6-T56 (CAP-28): a file changes first, or the update would change nothing and need no number.
        (folder / "a.md").write_text("alpha beta gamma\n", encoding="utf-8")
        updated = self.run_searchd("index", str(folder), "--out", str(existing), "--analyzer", "v2", "--update")
        self.assertEqual(updated.returncode, 0, updated.stderr)
        self.assertEqual(json.loads(updated.stdout)["generation"], 4)
        for name, target in links.items():
            self.assertEqual(os.readlink(existing / name), target)
        self.assertFalse(os.path.lexists(existing / "absent"))
        # The CLI's default retention keeps every generation (no
        # --keep-generations), so every earlier file except the two that a
        # publish rewrites is still there, byte for byte.
        for name, content in saved.items():
            if name not in ("MANIFEST", "INDEX-STATE.json"):
                self.assertEqual((existing / name).read_bytes(), content, name)
        self.assertNotEqual((existing / "MANIFEST").read_bytes(), saved["MANIFEST"])
        queried = self.run_searchd("query", str(existing), "alpha")
        self.assertEqual(queried.returncode, 0, queried.stderr)
        self.assertIn("a.md", queried.stdout)

    def test_max_candidate_symlink_fails_without_changing_snapshot(self) -> None:
        """S1-T23 (PR #11): a dangling link at the u64 max candidate is an
        occupied slot: one NoFreeGeneration line naming it, exit 1, nothing on
        stdout, and every entry (files, the link) unchanged."""
        base = Path(self.scratch.name) / "linked-max-generation"
        folder = base / "docs"
        out = base / "out"
        folder.mkdir(parents=True)
        (folder / "a.md").write_text("alpha beta\n", encoding="utf-8")
        self.require_symlinks(base)
        first = self.run_searchd("index", str(folder), "--out", str(out), "--analyzer", "v2")
        self.assertEqual(first.returncode, 0, first.stderr)
        link = out / f"lexical-{MAX_GENERATION}.hyblex"
        link.symlink_to("absent-target")
        # INDEX-STATE.json is a pointer (state_version 3); its generation is
        # the trace that puts the next candidate at u64 max.
        state = out / "INDEX-STATE.json"
        state_data = json.loads(state.read_text(encoding="utf-8"))
        self.assertEqual(state_data.get("state_version"), 3, state_data)
        state_data["generation"] = int(MAX_GENERATION) - 1
        state.write_text(json.dumps(state_data), encoding="utf-8")
        before = entries(out)

        failed = self.run_searchd("index", str(folder), "--out", str(out), "--analyzer", "v2", "--update")
        self.assertEqual(failed.returncode, 1, failed.stderr)
        self.assertEqual(failed.stdout, "")
        self.assertEqual(len(failed.stderr.splitlines()), 1, failed.stderr)
        line = failed.stderr.strip()
        self.assertTrue(line.startswith("error: NoFreeGeneration"), line)
        self.assertIn(f"(traces: {link.name})", line)
        self.assertNotIn(str(out), line)
        self.assertEqual(os.readlink(link), "absent-target")
        self.assertFalse(os.path.lexists(out / "absent-target"))
        self.assertEqual(entries(out), before)

    def test_no_free_generation_lists_all_four_valid_max_traces_without_changing_snapshot(self) -> None:
        """A real max-generation publish supplies all four canonical traces."""
        base = Path(self.scratch.name) / "all-max-traces"
        folder, out = base / "docs", base / "out"
        folder.mkdir(parents=True)
        (folder / "a.md").write_text("alpha beta\n", encoding="utf-8")
        first = self.run_searchd(
            "index", str(folder), "--out", str(out), "--analyzer", "v2",
            "--generation", MAX_GENERATION,
        )
        self.assertEqual(first.returncode, 0, first.stderr)
        for name in MAX_TRACES:
            self.assertTrue((out / name).is_file(), name)
        before = {p.name: p.read_bytes() for p in out.iterdir() if p.is_file()}
        # S6-T56 (CAP-28): a file changes first, or the update would change nothing and need no number.
        (folder / "a.md").write_text("alpha beta gamma\n", encoding="utf-8")

        failed = self.run_searchd("index", str(folder), "--out", str(out), "--analyzer", "v2", "--update")
        self.assertEqual(failed.returncode, 1, failed.stderr)
        self.assertEqual(failed.stdout, "")
        self.assertEqual(len(failed.stderr.splitlines()), 1, failed.stderr)
        line = failed.stderr.strip()
        self.assertTrue(line.startswith("error: NoFreeGeneration"), line)
        self.assertIn(MAX_GENERATION, line)
        for name in MAX_TRACES:
            self.assertIn(name, line)
        positions = [line.index(name) for name in MAX_TRACES]
        self.assertEqual(positions, sorted(positions), line)
        for name in MAX_TRACES:
            self.assertEqual(line.count(name), 1, line)
        self.assertNotIn(str(out), line)
        self.assertIn("fresh", line.lower())
        self.assertIn("director", line.lower())
        self.assertIn("inspect", line.lower())
        self.assertNotIn("delete or rename that file", line.lower())
        self.assertEqual({p.name: p.read_bytes() for p in out.iterdir() if p.is_file()}, before)

        fresh = base / "fresh"
        succeeded = self.run_searchd("index", str(folder), "--out", str(fresh), "--analyzer", "v2")
        self.assertEqual(succeeded.returncode, 0, succeeded.stderr)
        self.assertTrue((fresh / "MANIFEST").is_file())
        self.assertEqual({p.name: p.read_bytes() for p in out.iterdir() if p.is_file()}, before)

    def test_no_free_generation_tied_sections_exclude_lower_aliases_and_directories(self) -> None:
        import json

        base = Path(self.scratch.name) / "section-ties"
        folder, out = base / "docs", base / "out"
        folder.mkdir(parents=True)
        (folder / "a.md").write_text("alpha beta\n", encoding="utf-8")
        first = self.run_searchd("index", str(folder), "--out", str(out), "--analyzer", "v2")
        self.assertEqual(first.returncode, 0, first.stderr)
        both = MAX_TRACES[2:]
        for name in both:
            (out / name).write_bytes(b"orphan")
        excluded = (
            f"documents-0.hybseg",
            f"lexical-{int(MAX_GENERATION) - 1}.hyblex",
            f"documents-0{MAX_GENERATION}.hybseg",
            f"lexical-0{MAX_GENERATION}.hyblex",
            "documents-abc.hy bseg",
        )
        for name in excluded:
            (out / name).write_bytes(name.encode())
        directory = out / f"documents-0{MAX_GENERATION}.hybseg-dir"
        directory.mkdir()
        before = {p.name: p.read_bytes() for p in out.iterdir() if p.is_file()}
        # S6-T56 (CAP-28): a file changes first, or the update would change nothing and need no number.
        (folder / "a.md").write_text("alpha beta gamma\n", encoding="utf-8")
        failed = self.run_searchd("index", str(folder), "--out", str(out), "--analyzer", "v2", "--update")
        self.assertEqual(failed.returncode, 1, failed.stderr)
        self.assertEqual(failed.stdout, "")
        self.assertEqual(len(failed.stderr.splitlines()), 1, failed.stderr)
        line = failed.stderr.strip()
        for name in both:
            self.assertIn(name, line)
        self.assertLess(line.index(both[0]), line.index(both[1]))
        for name in both:
            self.assertEqual(line.count(name), 1, line)
        for name in (*excluded, "MANIFEST", "INDEX-STATE.json", directory.name, str(out)):
            self.assertNotIn(name, line)
        self.assertEqual({p.name: p.read_bytes() for p in out.iterdir() if p.is_file()}, before)

        # A separate tie between persisted state and one section still uses
        # the fixed order and forgets the section removed above.
        (out / both[1]).unlink()
        (out / both[1]).mkdir()  # An exact canonical name must be ignored when it is a directory.
        state_path = out / "INDEX-STATE.json"
        state = json.loads(state_path.read_text(encoding="utf-8"))
        state["generation"] = int(MAX_GENERATION)
        state_path.write_text(json.dumps(state), encoding="utf-8")
        before = {p.name: p.read_bytes() for p in out.iterdir() if p.is_file()}
        # S6-T56 (CAP-28): a file changes first, or the update would change nothing and need no number.
        (folder / "a.md").write_text("alpha beta gamma\n", encoding="utf-8")
        failed = self.run_searchd("index", str(folder), "--out", str(out), "--analyzer", "v2", "--update")
        self.assertEqual(failed.returncode, 1, failed.stderr)
        self.assertEqual(failed.stdout, "")
        line = failed.stderr.strip()
        self.assertEqual(len(failed.stderr.splitlines()), 1, failed.stderr)
        self.assertLess(line.index("INDEX-STATE.json"), line.index(both[0]))
        self.assertEqual(line.count("INDEX-STATE.json"), 1)
        self.assertEqual(line.count(both[0]), 1)
        self.assertNotIn(both[1], line)
        self.assertNotIn("MANIFEST", line)
        self.assertTrue((out / both[1]).is_dir())
        self.assertEqual({p.name: p.read_bytes() for p in out.iterdir() if p.is_file()}, before)

    def test_lost_manifest_numbers_above_what_is_on_disk(self) -> None:
        """S2-T14: only generation 2 on disk and no MANIFEST -> the update
        publishes generation 3 (never 1), recovered=missing_manifest, and
        keep_generations 1 prunes generation 2 after the new MANIFEST."""
        import json

        base = Path(self.scratch.name) / "lost-manifest"
        folder = base / "docs"
        out = base / "out"
        folder.mkdir(parents=True)
        (folder / "a.md").write_text("alpha evidence about recovery\n", encoding="utf-8")

        def index(*extra: str) -> dict:
            result = self.run_searchd("index", str(folder), "--out", str(out), "--analyzer", "v2", *extra)
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout) if extra else {}

        index()
        # S6-T56 (CAP-28): a file changes, or the update would keep generation 1.
        (folder / "a.md").write_text("alpha evidence about recovery, again\n", encoding="utf-8")
        index("--update")
        (out / "MANIFEST").unlink()
        for name in ("documents-1.hybseg", "lexical-1.hyblex"):
            (out / name).unlink()
        report = index("--update")
        self.assertEqual(report["generation"], 3, f"expected 3, found {report['generation']}")
        self.assertEqual(report.get("recovered"), "missing_manifest")
        self.assertTrue((out / "documents-2.hybseg").exists())  # superseded, kept without the option

        (out / "MANIFEST").unlink()
        report = index("--update", "--keep-generations", "1")
        self.assertEqual(report["generation"], 4, f"expected 4, found {report['generation']}")
        self.assertEqual(sorted(p.name for p in out.glob("documents-*")), ["documents-4.hybseg"])

        # import-json: the payload names the generation; above the leftovers it
        # publishes and keep 1 prunes them.
        (out / "MANIFEST").unlink()
        payload = base / "p.json"
        payload.write_text(json.dumps({
            "format_version": 1, "generation": 5, "analyzer_id": "ascii-alnum-v1",
            "embedding_model_id": "none", "documents": [],
        }), encoding="utf-8")
        imported = self.run_searchd("import-json", str(out), str(payload), "--keep-generations", "1")
        self.assertEqual(imported.returncode, 0, imported.stderr)
        self.assertEqual(sorted(p.name for p in out.glob("documents-*")), ["documents-5.hybseg"])


    def test_caller_number_at_or_below_the_floor_is_one_line_and_changes_nothing(self) -> None:
        """S6-T21: `index --generation`, `import-json` and `init-demo` bring their
        own number; one at or below the highest generation on disk is refused
        with one stderr line naming the floor (no error trace), exit 1, empty
        stdout, and the directory unchanged. Above the floor it publishes."""
        base = Path(self.scratch.name) / "s6t21-caller-number"
        folder, out, fresh = base / "docs", base / "out", base / "fresh"
        folder.mkdir(parents=True)
        (folder / "a.md").write_text("alpha evidence about recovery\n", encoding="utf-8")
        first = self.run_searchd("index", str(folder), "--out", str(out), "--generation", "9")
        self.assertEqual(first.returncode, 0, first.stderr)

        def payload(generation: int) -> Path:
            path = base / f"p{generation}.json"
            path.write_text(json.dumps({
                "format_version": 1, "generation": generation, "analyzer_id": "ascii-alnum-v1",
                "embedding_model_id": "none", "documents": [],
            }), encoding="utf-8")
            return path

        refusals = (
            (("index", str(folder), "--out", str(out), "--generation", "5"), 5),
            (("index", str(folder), "--out", str(out), "--generation", "9"), 9),
            (("import-json", str(out), str(payload(5))), 5),
            (("init-demo", str(out)), 1),
        )
        for args, number in refusals:
            with self.subTest(command=args[0], number=number):
                before = entries(out)
                result = self.run_searchd(*args)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertEqual(len(result.stderr.splitlines()), 1, result.stderr)
                line = result.stderr.strip()
                self.assertTrue(line.startswith(
                    f"error: StaleGeneration: generation {number} is not above 9, "
                    "the highest generation in this directory (traces: MANIFEST, INDEX-STATE.json, "
                    "documents-9.hybseg, lexical-9.hyblex, state-9.hybstate)"), line)
                self.assertNotIn(str(out), line)
                self.assertEqual(entries(out), before)

        imported = self.run_searchd("import-json", str(out), str(payload(10)))
        self.assertEqual(imported.returncode, 0, imported.stderr)
        self.assertIn("imported generation 10", imported.stderr)
        demo = self.run_searchd("init-demo", str(fresh))
        self.assertEqual(demo.returncode, 0, demo.stderr)
        again = self.run_searchd("init-demo", str(fresh))
        self.assertEqual(again.returncode, 1, again.stderr)
        self.assertTrue(again.stderr.startswith("error: StaleGeneration: generation 1 is not above 1, "), again.stderr)
        self.assertEqual(len(again.stderr.splitlines()), 1, again.stderr)


if __name__ == "__main__":
    unittest.main()
