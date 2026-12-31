"""The report's fixed form (S9-T27 ruling 10): the check of the JSON against its schema, the Markdown page, and the
removal of every machine path (rule L7). Writing to `benchmarks/ladder/` is a later task's."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

import harness_check as hk

SCHEMA = Path(__file__).resolve().parent / "harness_report.schema.json"
# A report of the older form (no words for witnesses and facts, one set of counts to ten) is still read.
OLD_FORM = "ladder-report-v1"
OLD_SCHEMA = SCHEMA.with_name("harness_report.v1.schema.json")
REPO = Path(__file__).resolve().parent.parent.parent
HOME_PATH = re.compile(r"/(?:Users|home|private|var|tmp)/[A-Za-z0-9_.\-]+")
TYPES = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float), "null": type(None),
         "boolean": bool}


def validate(value, schema=None, where="report") -> list:
    """The ways `value` does not meet `schema` (the subset of JSON Schema the report's file uses)."""
    if schema is None:
        old = isinstance(value, dict) and value.get("form") == OLD_FORM
        schema = json.loads((OLD_SCHEMA if old else SCHEMA).read_text(encoding="utf-8"))
    errors = []
    kinds = schema.get("type")
    if kinds:
        kinds = [kinds] if isinstance(kinds, str) else kinds
        ok = any(isinstance(value, TYPES[k]) and not (k in ("integer", "number") and isinstance(value, bool))
                 for k in kinds)
        if not ok:
            return ["%s is not %s" % (where, " or ".join(kinds))]
    if "enum" in schema and value not in schema["enum"]:
        errors.append("%s is %r, not one of %s" % (where, value, schema["enum"]))
    if isinstance(value, dict):
        for name in schema.get("required", ()):
            if name not in value:
                errors.append("%s lacks the required field %r" % (where, name))
        properties = schema.get("properties", {})
        for name, item in value.items():
            if name in properties:
                errors.extend(validate(item, properties[name], "%s.%s" % (where, name)))
            elif schema.get("additionalProperties") is False:
                errors.append("%s has the unknown field %r" % (where, name))
    if isinstance(value, list) and "items" in schema:
        for number, item in enumerate(value):
            errors.extend(validate(item, schema["items"], "%s[%d]" % (where, number)))
    return errors


def scrub_text(text: str, root: Path = None) -> str:
    pairs = []
    if root is not None:
        pairs.append((str(root), "LADDER_ROOT"))
    pairs.append((str(REPO), "REPO"))
    pairs.append((os.path.expanduser("~"), "HOME"))
    for path, name in pairs:
        if path and path != "/":
            text = text.replace(path, name)
    return HOME_PATH.sub("PATH", text)


def scrub(value, root: Path = None):
    if isinstance(value, str):
        return scrub_text(value, root)
    if isinstance(value, dict):
        return {scrub_text(k, root): scrub(v, root) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [scrub(v, root) for v in value]
    return value


def _cell(value, scale=1.0, digits=1) -> str:
    if value is None:
        return "not measured"
    if isinstance(value, float) or scale != 1.0:
        return "%.*f" % (digits, value / scale)
    return str(value)


def _table(headers: list, rows: list) -> list:
    out = ["| " + " | ".join(headers) + " |", "|" + " --- |" * len(headers)]
    out += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return out + [""]


def _sort_line(sorts: dict) -> str:
    return ("Kinds of one fact said in two places (either place answers, so the words are witnesses): %s. Kinds of two "
            "different facts (both are needed, so the words are facts): %s." % (
                ", ".join(sorts["witnesses"]) or "none", ", ".join(sorts["facts"]) or "none in this corpus"))


def _deep_line(figures: dict, way: str, deep: dict) -> str:
    """What the reading of one way's deep answers found, and of which questions they are."""
    head = "%s: the 50-deep answers, " % way.capitalize()
    if not deep["read_back"]:
        return head + deep["note"] + "."
    asked = figures.get("exact_plan", {}).get("%s: serve against the command line" % way)  # every unguarded question
    tabled = sum(row["questions"] for row in figures["two_places"].get(way, {}).values())
    of = " of the %d questions no label guards (%d of them in the tables below)" % (asked["compared"], tabled) \
        if asked else ""
    return head + ("read back, %d results%s: not readable (file or lines) %d, out of scope %d, text not the cited "
                   "lines' %d (figures, not gates). A result that does not read back keeps its rank and gets no credit "
                   "for a place." % (deep["results"], of, deep["not_readable"], deep["out_of_scope"],
                                     deep["text_not_the_cited_lines"]))


def _two_places(figures: dict) -> list:
    """The counts over the results kept by `check`, a table for the outcomes and one for the lower-ranked place."""
    out = ["## Questions of two places, over the results kept", "", _sort_line(figures["kinds_by_sort"]), "",
           "Counted over the 50 results that `check` keeps for each question no label guards (on way a, asked by one "
           "who sees every file).", ""]
    for way, deep in sorted(figures["deep_answers"].items()):
        out += [_deep_line(figures, way, deep), ""]
    for title, name in (("Places found", "at"), ("Rank of the lower-ranked place", "lower_place")):
        rows = []
        for way, kinds in sorted(figures["two_places"].items()):
            for kind, row in sorted(kinds.items()):
                if name not in row:
                    continue
                cuts = sorted(row[name], key=int)
                order = (hk.LOWER_WORDS if name == "lower_place" else
                         hk.PRESENT_WORDS if kind == hk.MISSING_KIND else hk.WORDS[row["sort"]])
                rows += [[way, kind, row["questions"], word] + [row[name][k][word] for k in cuts] for word in order]
        out += ["### " + title, ""]
        out += _table(["way", "kind", "questions", "outcome"] + ["first %d" % k for k in hk.CUTOFFS], rows)
    return out


def markdown(report: dict) -> str:
    old = report["form"] == OLD_FORM
    machine, corpus, counts = report["machine"], report["corpus"], report["counts"]
    out = ["# Ladder report: %s (%s)" % (report["stage"], report["mark"]), "",
           "Every figure here is measured at this size on this machine under the load shown, unless it is called a "
           "forecast. Nothing is extrapolated.", "",
           "Commit %s. searchd SHA-256 %s. Library SHA-256 %s." % (report["commit"],
                                                                 report["binaries"]["searchd_sha256"],
                                                                 report["binaries"]["library_sha256"]),
           "Machine: %s, %.0f GiB, OS %s, compiler %s. Load average at start %s, at end %s." % (
               machine["chip_class"], machine["memory_bytes"] / 2 ** 30, machine["os_version"], machine["compiler"],
               machine["load_average_start"], machine["load_average_end"]),
           "Corpus: generator %s, seed %d, manifest SHA-256 %s, needles SHA-256 %s." % (
               corpus["generator_version"], corpus["seed"], corpus["manifest_sha256"], corpus["needles_sha256"]), "",
           "## Commands", ""] + ["    " + c for c in report["commands"]] + ["", "## Files and bytes", ""]
    out += _table(["", "files", "bytes"], [
        ["offered", counts["files_offered"], counts["bytes_offered"]],
        ["indexed (way %s)" % (report["builds"][0]["way"] if report["builds"] else "none"), counts["files_indexed"], counts["bytes_indexed"]],
        ["waiting", counts["files_waiting"], counts["bytes_waiting"]],
        ["left out", counts["files_left_out"], ""]])
    out += ["Left out, by reason: %s." % (", ".join("%s %d" % (k, v) for k, v in
                                                  sorted(counts["left_out_by_reason"].items())) or "none"), "",
            "## Builds", ""]
    for build in report["builds"]:
        out += ["### Way %s: %s" % (build["way"], build["name"]), "",
                "Status: **%s**%s. Written in all: %d bytes." % (
                    build["status"], " (%s)" % build.get("reason") if build.get("reason") else "",
                    build["written_total_bytes"])]
        if build["forecast"]:
            out.append("Forecast (%s): peak %d, written %d." % (build["forecast"]["rule"],
                                                              build["forecast"]["peak_disk_bytes"],
                                                              build["forecast"]["written_bytes"]))
        out.append("")
        out.append("Batches: %d. Seconds in all: %.1f. Highest folder size: %.1f MB. Highest footprint: %s MiB; under "
                   "16 GiB: %s." % (len(build["rows"]), sum(r["seconds"] or 0 for r in build["rows"]),
                                    build["peak_folder_bytes"] / 1e6,
                                    _cell(build["highest_footprint_bytes"], 2 ** 20),
                                    {True: "yes", False: "no", None: "not measured"}[build["under_16_gib"]]))
        if build.get("stopped"):
            out.append("**Stopped at the memory line** at batch %(batch)d: %(indexed_bytes)d bytes indexed before, "
                       "highest footprint %(highest_footprint_bytes)s bytes, line %(memory_line_bytes)d bytes."
                       % build["stopped"])
        call = build.get("reasons_call")
        if call:
            out.append("Reasons call (the folder command again with --update, for the reasons of the files left out): "
                       "%.2f s, %d bytes written, footprint %s MiB, published a generation: %s." % (
                           call["seconds"], call["written_counted_bytes"],
                           _cell(call["peak_footprint_bytes"], 2 ** 20), call.get("published", "not known")))
        out.append("")
        if build["way"] == "a":
            out += ["The footprint is of the whole process, which holds the host's request (its bytes beside) and the "
                    "engine; the engine's own part cannot be told apart from inside one process.", ""]
        out += _table(["batch", "offered MB", "new MB", "files", "passages", "generation MB", "scratch peak MB",
                       "written by system (logical) MB", "written by listing MB", "pruned MB", "peak MiB",
                       "request MB", "s"],
                      [[r["batch"], _cell(r["offered_bytes"], 1e6), _cell(r["new_indexed_bytes"], 1e6), r["files"],
                        _cell(r["passages"]), _cell(r["generation_bytes"], 1e6),
                        _cell(r["scratch_peak_bytes"], 1e6), _cell(r["written_system_logical_bytes"], 1e6),
                        _cell(r["written_listing_bytes"], 1e6), _cell(r["pruned_bytes"], 1e6),
                        _cell(r["peak_footprint_bytes"], 2 ** 20),
                        _cell(r["request_bytes"], 1e6) if r["request_bytes"] is not None else "-",
                        _cell(r["seconds"], 1.0, 2)]
                       for r in build["rows"]])
    out += ["## Load", "",
            "Latencies count from the time a question was due. The door `searchd serve --http` answers one "
            "connection at a time.", ""]
    names = ["whole", "part", "wrong", "unjudged", "refused", "error", "too_late", "never_sent"]
    headed = [{"unjudged": "no answer expected"}.get(n, n) for n in names]
    in_time = "whole and in time / offered"
    share = "share_whole_by_deadline"
    if not old:
        names = [hk.LOAD_NAMES.get(n, n) for n in names]
        headed = [{"all_places": "all places found", "some_places": "some places found",
                   "no_place": "no place found", "unjudged": "no answer expected"}.get(n, n) for n in names]
        in_time = "all places found and in time / offered"
        share = "share_all_places_by_deadline"
    out += _table(["arm", "rate /s", "s", "clients", "offered", "offered with an answer in the corpus"] + headed
                  + ["answered in time, right or not / offered", in_time, "p50 ms", "p95 ms",
                     "p99 ms", "sent after due p95 ms"],
                  [[r["arm"], r["rate_per_second"], r["seconds"], r["clients"], r["offered"],
                    _cell(r["offered_with_an_answer"])] +
                   [r["outcomes"][n] for n in names] +
                   [_cell(r["share_in_time_by_due"], 0.01, 2) + " %",
                    _cell(r[share], 0.01, 2) + " %",
                    _cell(r["latency_s"]["p50"], 0.001), _cell(r["latency_s"]["p95"], 0.001),
                    _cell(r["latency_s"]["p99"], 0.001),
                    _cell((r.get("queue_wait_s") or {}).get("p95"), 0.001)] for r in report["load"]])
    if not old and report["figures"]["kinds_by_sort"]["facts"]:
        out += ['With kinds of both sorts in a load, "some places found" adds an answer that found a witness of a fact '
                'said twice to one that found one of two facts needed, and "all places found" holds the kind with a fact '
                'in no file when only its present fact was found.', ""]
    out += ["## Gates at zero", ""]
    out += _table(["gate", "failures", "over", "verdict"],
                  [[k, v["count"], v["over"], v["verdict"]] for k, v in report["gates_at_zero"].items()])
    ways = report["gates_at_zero"]["label_leak"].get("ways") or []
    both = report["figures"]["both_places_in_first_ten"]
    if old:
        two_places_line = ("Both places of the two-place questions were in the first ten in %d of %d answers."
                           % (both["both"], both["answers"]))
    else:
        two_places_line = ("Both witnesses of the questions of one fact said twice were found in the first ten in %d of "
                           "%d answers. The kinds of two different facts are reported and are not in this gate."
                           % (both["both"], both["answers"]))
    out += ["The gate on rights (label_leak) was taken over %s." % (
                "way " + " and way ".join(ways) if ways else "no way"),
            "citation_unreadable counts passages that are not **equal in the engine's form** to the cited lines of an "
            "eligible file of the manifest (lines joined by LF, white space off both ends, the byte order mark "
            "dropped in Markdown). It does not say equal to the byte.",
            "A gate not run says why in the list of what was not measured; it makes correctness \"not judged\".",
            "expected_place_missing counts a question of one place whose place is not in the first ten, and a question "
            "of two places with neither there. " + two_places_line,
            "Of the MCP door this says only that a reply came: what the reply holds is not read.",
            "The exact plan compares path, lines, score and text. A place counts as found only when the results "
            "together hold every line of it; for a fact that is only in a file's name the figure is \"file found\".",
            ""]
    if not old:
        out += ["In the figures by kind a count is of questions with every expected place found: for a kind of one "
                "fact said twice, both witnesses; for a kind with a fact in no file, the present fact.", ""]
        out += _two_places(report["figures"])
    out += ["## Figures (not gates)", "", "```json", json.dumps(report["figures"], indent=1, sort_keys=True), "```",
            "", "## Controls", "", "```json", json.dumps(report["controls"], indent=1, sort_keys=True), "```", "",
            "## Not measured", ""] + ["- " + u for u in report["unmeasured"]] + ["", "## The plan's gates", ""]
    out += _table(["gate", "verdict", "why"], [[g["gate"], g["verdict"], g["why"]] for g in report["plan_gates"]])
    return "\n".join(out)


def write(report: dict, folder: Path, root: Path) -> tuple:
    """Scrub, check and write the two files (new names only). Raises ValueError when the form is not met."""
    report = scrub(report, root)
    errors = validate(report)
    if errors:
        raise ValueError("the report does not meet its form: %s" % "; ".join(errors[:5]))
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    data, page = folder / "report.json", folder / "report.md"
    with open(data, "x", encoding="utf-8") as handle:
        handle.write(json.dumps(report, indent=1, sort_keys=True) + "\n")
    with open(page, "x", encoding="utf-8") as handle:
        handle.write(scrub_text(markdown(report), root) + "\n")
    return data, page
