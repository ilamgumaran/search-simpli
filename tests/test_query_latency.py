"""S2-T3 criteria 3-5: lexical queries rank only the chunks that matched.

Before S2-T3 every `ss_query` sorted the whole corpus three times. This test
drives the shipped library (the one the Dart package bundles: ReleaseFast from
Dart 0.13.1, ReleaseSmall before; or SEARCH_SIMPLI_LIBRARY_PATH) through the
research doc's ctypes harness (scripts/qbench.py) on generated 1,000- and
10,000-chunk corpora.

Each figure is the best of five runs (each run the p50 of 40 calls), so a noisy
moment cannot fail it. Per query, two assertions, in this order (a query that
fails the first never reaches the second):
- growth, 10k time over 1k time, at most the query's own bound in
  GROWTH_BOUNDS, else MAX_GROWTH (load scales out of both sides);
- the 10k p50 at most 2 ms.

Growth alone does not separate the fixed code from the unfixed code (7c65cc6,
before S2-T3) for every query; the 2 ms bound alone did, in every run taken.
Measured with both built ReleaseFast (S6-T29 Part 2,
docs/evidence/s6-t29/part2/guard/ and verify/): 96 runs of the shipped
library and 60 of the unfixed code.
- growth separates `benico` and `hybrid retrieval` by a wide factor under their
  own bounds, and "the and of to in" narrowly under MAX_GROWTH; the unfixed
  nine-word query passed MAX_GROWTH in two runs of 60 (11.89 and 11.96);
- the 2 ms bound separates all four: the unfixed 10k p50 was 5.2-8.2 ms, the
  shipped library's at most 0.58 ms unloaded and 1.39 ms under deliberate load.
The "8-12 ms at 10k, growth 11-32x" of S2-T3's time is the unfixed code in the
ReleaseSmall-era build, not this measurement.
"""

import ctypes
import json
import os
import platform
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import qbench  # noqa: E402

SHIPPED = ROOT / "bindings" / "dart" / "search_simpli" / "native" / "macos-arm64" / "libsearch_simpli.dylib"
QUERIES = qbench.RESEARCH_QUERIES
RUNS = 5
CALLS = 40
MAX_GROWTH = 12.0  # the default bound on 10k/1k growth (ten times the chunks)
# History: 8.0 (S2-T3); 9.0 (S4-T1: its fuse fix took a fixed ~15 us off every
# lexical query, so "the and of to in" rose from 7.5 to 8.2 while both figures
# fell); 12.0 (S6-T29 Part 2, the library ReleaseFast: that query's fixed cost
# is nearly gone, about 0.003 ms against ReleaseSmall's 0.025 ms by a fit of
# a + b*n, so with postings that grow 10x its ratio sits near 10).
# Shipped library, "the and of to in": 8.94-10.89 unloaded (48 runs; Part 1
# 9.35-10.41 in four), up to 11.65 beside 12 busy loops and a build on an awake
# Mac (24 runs) and 11.83 beside 18 and a build in dark wake. Unfixed code:
# 12.18-13.24 on that query, 11.89-13.37 on the nine-word one (60 runs). The
# margin is thin on both sides; there the 2 ms bound does the separating. A guard that counts work
# instead of timing it is filed in docs/journey/03-next.md.
GROWTH_BOUNDS = {
    # Queries whose fixed and unfixed growth lie far apart in every run taken
    # (S6-T29 Part 2 and its rework 1: 84 runs of the shipped library, 48
    # unloaded and 36 under deliberate load, and 48 of the unfixed code, both
    # built ReleaseFast).
    "benico": 3.0,  # shipped 1.03-1.43; unfixed 31.86-35.85
    "hybrid retrieval": 7.0,  # shipped 3.22-4.54 (the largest under load); unfixed 10.71-11.79
}
MAX_P50_MS_AT_10K = 2.0


def library_path():
    override = os.environ.get("SEARCH_SIMPLI_LIBRARY_PATH")
    if override:
        return override
    if platform.system() == "Darwin" and platform.machine() == "arm64" and SHIPPED.exists():
        return str(SHIPPED)
    return None


def best_p50(lib, handle, query):
    return min(qbench.measure(lib, handle, query, CALLS)["p50"] for _ in range(RUNS))


@unittest.skipUnless(library_path(), "needs the shipped macOS arm64 library")
class QueryLatencyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.lib = qbench.load(library_path())
        index = cls.lib
        index.ss_index_folder.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p]
        index.ss_index_folder.restype = ctypes.c_void_p
        cls.handles = {}
        for count in (1000, 10000):
            corpus = Path(cls.tmp.name) / f"c{count}"
            subprocess.run(
                [sys.executable, "-I", str(ROOT / "scripts" / "gen_timing_corpus.py"), str(corpus), str(count)],
                check=True,
                stdout=subprocess.DEVNULL,
            )
            snapshot = Path(cls.tmp.name) / f"s{count}"
            report = index.ss_index_folder(str(snapshot).encode(), str(corpus).encode(), b"")
            assert report, index.ss_last_error()
            index.ss_free(report)
            handle = index.ss_open(str(snapshot).encode())
            assert handle, index.ss_last_error()
            cls.handles[count] = handle

    @classmethod
    def tearDownClass(cls):
        for handle in cls.handles.values():
            cls.lib.ss_close(handle)
        cls.tmp.cleanup()

    def test_ten_times_the_chunks_costs_far_less_than_ten_times_more_and_under_2ms(self):
        self.assertLessEqual(set(GROWTH_BOUNDS), set(QUERIES), "a growth bound for a query the test does not run")
        rows = []
        for query in QUERIES:
            small = best_p50(self.lib, self.handles[1000], query)
            large = best_p50(self.lib, self.handles[10000], query)
            rows.append((query, small, large, large / small))
        print("\n" + json.dumps([{"query": q, "ms_1k": round(s, 4), "ms_10k": round(l, 4), "growth": round(g, 2)} for q, s, l, g in rows]))
        for query, small, large, growth in rows:
            with self.subTest(query=query):
                self.assertLessEqual(growth, GROWTH_BOUNDS.get(query, MAX_GROWTH), f"10k/1k growth for {query!r}")
                self.assertLessEqual(large, MAX_P50_MS_AT_10K, f"10k p50 (ms) for {query!r}")


if __name__ == "__main__":
    unittest.main()
