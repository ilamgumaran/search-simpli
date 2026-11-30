#!/usr/bin/env python3
"""S6-T26 verifier: the Python reference's warnings (`context_envelope`, ruling 5)
against `ss_query`'s over the judged set's corpus: 181 questions, as typed and as
query words, under `content`, `both` and `filename`, lexical, top 10.

  python3 -I probe_python_judged.py <repo root> <library> <judgments.json> <corpus dir> <index dir> <out file>

The index is the one text_search_score.py built from the same corpus with
`searchd index --filename-index`; the reference builds its own from the corpus.
"""
from __future__ import annotations

import ctypes
import json
import sys
from pathlib import Path

REPO, LIB, JUDGMENTS, CORPUS, INDEX, OUT = (Path(a) for a in sys.argv[1:7])
sys.path.insert(0, str(REPO))
from src.search_platform.core import build_index, context_envelope  # noqa: E402

lib = ctypes.CDLL(str(LIB))
lib.ss_open.restype = ctypes.c_void_p
lib.ss_open.argtypes = [ctypes.c_char_p]
lib.ss_query.restype = ctypes.c_void_p
lib.ss_query.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_char_p]
lib.ss_free.argtypes = [ctypes.c_void_p]
handle = lib.ss_open(str(INDEX).encode())
assert handle
index = build_index(CORPUS, filename_index=True)

questions = json.loads(JUDGMENTS.read_text())["questions"]
total = differ = 0
results_differ = 0
samples = []
for q in questions:
    for text in (q["question"], q["query"]):
        for field in ("content", "both", "filename"):
            opts = json.dumps({"retrieval_mode": "lexical", "search_field": field}).encode()
            raw = lib.ss_query(handle, text.encode(), None, 0, 10, opts)
            ss = json.loads(ctypes.string_at(raw).decode())
            lib.ss_free(raw)
            env = context_envelope(index, text, top_k=10, retrieval_mode="lexical", search_field=field)
            total += 1
            if env["warnings"] != ss["warnings"]:
                differ += 1
                if len(samples) < 12:
                    samples.append(f"  {field} {text!r}: reference {json.dumps(env['warnings'], ensure_ascii=False)[:400]}"
                                   f"\n      ss_query {json.dumps(ss['warnings'], ensure_ascii=False)[:400]}")
            if [r["citation"]["path"] for r in env["results"]] != [r["citation"]["path"] for r in ss["results"]]:
                results_differ += 1
lines = [f"{total} requests; warnings differ in {differ}; result paths (in order) differ in {results_differ}"] + samples
OUT.write_text("\n".join(lines) + "\n")
print("\n".join(lines))
