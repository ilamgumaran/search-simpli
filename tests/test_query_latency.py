"""S2-T3 criteria 3-5: lexical queries rank only the chunks that matched.

Before S2-T3 every `ss_query` sorted the whole corpus three times, so p50 at
10,000 chunks was 8-12 ms and grew 11-32x for 10x the chunks. This test drives
the shipped library (the one the Dart package bundles, ReleaseFast from Dart
0.13.1 and ReleaseSmall before, or SEARCH_SIMPLI_LIBRARY_PATH) through the research doc's ctypes harness
(scripts/qbench.py) on generated 1,000- and 10,000-chunk corpora.

Robust to machine load: each figure is the best of five runs (each run is the
p50 of 40 calls), so a noisy moment cannot fail it; the primary assertion is
growth (10k time / 1k time), which load scales out of both sides; the absolute
2 ms bound is secondary. On the pre-change code both fail (growth 11-32x, 10k
p50 8-12 ms).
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
MAX_GROWTH = 12.0  # ten times the chunks; the unfixed code measured 11x-32x
# S4-T1 (ruling 4) raised this from 8.0: its fuse fix took a fixed ~15 us off
# every lexical query, so for "the and of to in" (matched postings grow 10x
# with the corpus) both figures fell (1k 0.159 -> 0.143 ms, 10k 1.196 -> 1.167
# ms) while their ratio rose from 7.5 to 8.2. The guard still fails the
# whole-corpus sorts it was written for (11x-32x, 8-12 ms at 10k).
# S6-T29 Part 2 (ruling 6) raised it from 9.0 when the library moved to
# ReleaseFast. Two sets of twelve runs of this test per library, interleaved,
# on a Mac whose 5-minute load was 3.12 to 3.53, a system daemon holding about
# one core (docs/evidence/s6-t29/part2/guard/): for "the and of to in" the
# ReleaseFast library is faster at both sizes than the ReleaseSmall one (first
# set, medians: 1k 0.0951 -> 0.0582 ms, 10k 0.7236 -> 0.5586 ms) and faster
# still at 1k, so the ratio rose from 7.25-7.79 to 8.94-10.76 (Part 1: 9.35-
# 10.41 in four runs). With postings that grow 10x and almost no fixed cost
# left, about 10 is that query's growth. 12.0 is 1.24 (11.5 %) above the
# largest ratio seen, as 9.0 was 0.81 (9.9 %) above S4-T1's 8.19. Under
# deliberate load the margin is thinner: twelve runs beside 12 busy loops and a
# concurrent build on 18 cores (6 Dec 2026, guard/load2/) gave that query
# 7.63-11.29, 0.71 (5.9 %) under 12.0; on 4 Dec, 18 loops and a build on a Mac
# in dark wake that slept inside the set (guard/load1/) gave up to 11.83.
# At 12.0 the ratio alone no longer separates every unfixed query from a fixed
# one. The unfixed code (7c65cc6, built ReleaseFast), in the same 24 runs:
# growth 33.4-34.1 for "benico" and 12.8-13.0 for "the and of to in", over 12.0
# in every run; 11.9-13.4 for the nine-word query, under 12.0 in one run of 24;
# and 11.0-11.6 for "hybrid retrieval", under 12.0 in all 24. The absolute
# bound below catches those: the unfixed 10k p50 was 5.2-7.8 ms, over 2 ms on
# all four queries in every run. Every one of the 24 runs still failed the
# growth check on two or three queries, so none failed on the 2 ms bound alone.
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
        rows = []
        for query in QUERIES:
            small = best_p50(self.lib, self.handles[1000], query)
            large = best_p50(self.lib, self.handles[10000], query)
            rows.append((query, small, large, large / small))
        print("\n" + json.dumps([{"query": q, "ms_1k": round(s, 4), "ms_10k": round(l, 4), "growth": round(g, 2)} for q, s, l, g in rows]))
        for query, small, large, growth in rows:
            with self.subTest(query=query):
                self.assertLessEqual(growth, MAX_GROWTH, f"10k/1k growth for {query!r}")
                self.assertLessEqual(large, MAX_P50_MS_AT_10K, f"10k p50 (ms) for {query!r}")


if __name__ == "__main__":
    unittest.main()
