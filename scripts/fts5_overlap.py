#!/usr/bin/env python3
"""What each engine returns for the same requests (S7-T4 ruling 25): the overlap of `searchd`'s and the comparator's chunk ids.

    fts5_overlap.py --searchd PATH --scratch DIR --out-json FILE --out-md FILE [--tokenizers unicode61,tamil-marks]

On the two judged folders, at their full size: the 181 text questions (`query` form, as the harness asks them) and the 51
`search` cases of the local-context set (the case's query, as the harness asks `searchd`: its "nearest today" request,
with the scope keys `searchd` can say; the comparator is asked the query alone, so the folder-scope differences are in
the numbers). Each is asked of `searchd serve` (`search_knowledge`, top_k 10) and of the comparator's index, and for k in
1, 3 and 10 the chunk ids both return within their first k are counted. Counts and shares only; no text, no path of a
held-out case. Per band: the text questions by the judgments' `kind`, the local cases by `family`.
Overlap at k, per request: |ids of the first k of one answer and of the other|; the share is the sum over requests of that
count divided by the sum over requests of min(k, the number of passages `searchd` returned).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import fts5_comparator as fc  # noqa: E402
import measured_baseline as mb  # noqa: E402

KS = (1, 3, 10)


def engine_answers(adapter, index: Path, name: str, requests: list) -> dict:
    session = adapter.open_session(index, 600)
    out = {}
    try:
        method, params = adapter.session_call(name, "search_knowledge", requests[0])
        session.call(method, params)
        for request in requests:
            method, params = adapter.session_call(name, "search_knowledge", request)
            _elapsed, response = session.call(method, params)
            document = json.loads(response)
            if "result" not in document:
                raise SystemExit("searchd answered an error to %s: %s" % (request["id"], response[:200]))
            out[request["id"]] = [r["chunk_id"] for r in document["result"]["results"]]
    finally:
        session.close()
    return out


def comparator_answers(index: Path, requests: list) -> dict:
    conn = fc.open_index(index)
    try:
        return {r["id"]: [x["chunk_id"] for x in fc.search(conn, r["text"], mb.SERVE_TOP_K)["results"]] for r in requests}
    finally:
        fc.close_index(conn, index)


def tally(ids: list, mine: dict, theirs: dict) -> dict:
    out = {"requests": len(ids), "searchd_returned_nothing": sum(1 for i in ids if not mine[i]),
           "comparator_returned_nothing": sum(1 for i in ids if not theirs[i]),
           "both_returned_nothing": sum(1 for i in ids if not mine[i] and not theirs[i])}
    for k in KS:
        overlap = sum(len(set(mine[i][:k]) & set(theirs[i][:k])) for i in ids)
        possible = sum(min(k, len(mine[i])) for i in ids)
        out["at_%d" % k] = {"overlap": overlap, "of": possible, "share": round(overlap / possible, 4) if possible else None,
                            "requests_with_any_overlap": sum(1 for i in ids if set(mine[i][:k]) & set(theirs[i][:k])),
                            "requests_identical_first_k": sum(1 for i in ids if mine[i][:k] == theirs[i][:k])}
    return out


def run(searchd: Path, scratch: Path, tokenizers: list) -> dict:
    ws = mb.Workspace(scratch, False)
    ws.prepare()
    adapter = mb.SearchdAdapter(searchd)
    text_bands = {q["id"]: q["kind"] for q in json.loads((mb.ROOT / "fixtures" / "text-search" / "judgments.json").read_text())["questions"]}
    result = {"schema": "fts5-overlap-v1", "top_k": mb.SERVE_TOP_K, "folders": {}}
    for name in mb.JUDGED_FOLDERS:
        mb.make_folder(ws, name)
        folder, engine_index = ws.folder(name), ws.index(name)
        if not (engine_index / "MANIFEST").exists():
            ws.remove(engine_index)
            done = adapter.build(folder, engine_index, ws.tmp)
            if done["returncode"] != 0:
                raise SystemExit("searchd index failed for %s" % name)
        requests = [r for r in (mb.judged_text_questions(False) if name == "judged-text" else mb.judged_local_requests(False))
                    if r["kind"] != "scan"]
        bands = ({r["id"]: text_bands[r["id"]] for r in requests} if name == "judged-text"
                 else {r["id"]: r["case"]["family"] for r in requests})
        mine = engine_answers(adapter, engine_index, name, requests)
        folder_result = {"requests": len(requests), "engine_passages_returned": sum(len(v) for v in mine.values()),
                         "configurations": {}}
        for tokenizer in tokenizers:
            index = ws.indexes / ("overlap-%s-%s" % (tokenizer, name))
            ws.remove(index)
            report = fc.build(folder, index, tokenizer=tokenizer)
            theirs = comparator_answers(index, requests)
            ids = [r["id"] for r in requests]
            per_band = {}
            for band in sorted(set(bands.values())):
                per_band[band] = tally([i for i in ids if bands[i] == band], mine, theirs)
            folder_result["configurations"][tokenizer] = {"comparator_passages": report["passages"], "all": tally(ids, mine, theirs),
                                                          "per_band": per_band}
            ws.remove(index)
        result["folders"][name] = folder_result
    return result


def markdown(result: dict) -> str:
    lines = ["# Overlap of the engine's and the comparator's passages (chunk ids)", "",
             "Each request is asked of `searchd serve` (`search_knowledge`, top_k %d, as the harness asks) and of the comparator's "
             "index; the cell is the number of chunk ids in both first-k lists, over the number `searchd` returned in its first k "
             "(counts; shares are counts divided)." % result["top_k"], ""]
    for name, folder in result["folders"].items():
        for tokenizer, conf in folder["configurations"].items():
            note = {"unicode61": "default `unicode61`: it cuts Tamil words at their marks, so on Tamil requests it matches fragments",
                    "tamil-marks": "variant: the Tamil marks are token characters (words whole; composed and decomposed forms differ)"}[tokenizer]
            lines += ["## %s, %s" % (name, tokenizer), "", note + ("; requests of the folder include Tamil ones" if name == "judged-local" else ""), "",
                      "| band | requests | searchd empty | comparator empty | overlap at 1 | at 3 | at 10 |", "| --- | ---: | ---: | ---: | --- | --- | --- |"]
            rows = [("all", conf["all"])] + sorted(conf["per_band"].items())
            for band, t in rows:
                def cell(k):
                    o = t["at_%d" % k]
                    return "%d of %d (%s)" % (o["overlap"], o["of"], "-" if o["share"] is None else "%.1f %%" % (100 * o["share"]))
                lines.append("| %s | %d | %d | %d | %s | %s | %s |" % (band, t["requests"], t["searchd_returned_nothing"],
                                                                      t["comparator_returned_nothing"], cell(1), cell(3), cell(10)))
            lines.append("")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--searchd", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--out-json", type=Path, required=True)
    parser.add_argument("--out-md", type=Path, required=True)
    parser.add_argument("--tokenizers", default="unicode61,tamil-marks")
    args = parser.parse_args(argv)
    result = run(args.searchd.resolve(), args.scratch, [t for t in args.tokenizers.split(",") if t])
    args.out_json.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    args.out_md.write_text(markdown(result) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
