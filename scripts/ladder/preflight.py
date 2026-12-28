#!/usr/bin/env python3
"""What a stage of the ladder would need, and whether it may start (S9-T26).

    python3 scripts/ladder/preflight.py --root LADDER_ROOT --stage 1GB

Builds, writes and changes nothing. Ends 0 when rule L4 lets the run start and
1 when it does not. Standard library only.
"""
import argparse
import math
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import common  # noqa: E402

# The index's bytes for each byte of text: the larger of the two ratios the
# forecast took from measurements (natural 1.76 to 1.82, many rare words 2.59).
INDEX_RATIO = 2.59
# An update writes the word lists twice, in parts and then joined: all bytes
# written come to 1.42 times the generation (docs/generation-lifecycle.md).
WRITTEN_PER_GENERATION = 1.42
BATCH = 512 * 1024 * 1024
CORPUS_EXTRA = 0.02  # the manifest, the needles and the file system's blocks
CONTROLS = 12 * common.MB
LOGS = 100 * common.MB
GENERATIONS = 2


def forecast(stage: str, ratio: float = INDEX_RATIO) -> dict:
    """Bytes a stage needs on disk at its peak, and bytes written, by
    straight lines. A forecast, not a measurement."""
    text = common.stage_bytes(stage)
    corpus = int(text * (1 + CORPUS_EXTRA)) + CONTROLS
    generation = int(ratio * text)
    scratch = int((WRITTEN_PER_GENERATION - 1) * generation)
    batches = math.ceil(text / BATCH)
    index_written = int(WRITTEN_PER_GENERATION * ratio * sum(min(k * BATCH, text) for k in range(1, batches + 1)))
    return {"text": text, "corpus": corpus, "generations": GENERATIONS * generation, "scratch": scratch,
            "logs": LOGS, "disk": corpus + GENERATIONS * generation + scratch + LOGS,
            "batches": batches, "written": corpus + index_written + LOGS}


def compiler() -> str:
    zig = shutil.which("zig")
    if not zig:
        return "not installed"
    try:
        return "zig " + subprocess.run([zig, "version"], capture_output=True, text=True, timeout=30,
                                       check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "found, does not run"


def fts5() -> str:
    try:
        connection = sqlite3.connect(":memory:")
        connection.execute("CREATE VIRTUAL TABLE t USING fts5(body)")
        connection.close()
        return f"present (SQLite {sqlite3.sqlite_version})"
    except sqlite3.OperationalError:
        return "not in this SQLite"


def tools() -> list:
    found = [("compiler", compiler()), ("Python's SQLite with FTS5", fts5())]
    # Only a program on PATH counts; a shell function is not one.
    for name in ("rg", "ollama", "llama-server", "llama-cli", "mlx_lm.generate"):
        found.append((name, "present" if shutil.which(name) else "not installed"))
    return found


def run(root: Path, stage: str, ratio: float, ratio_given: bool, out=print) -> int:
    common.require_marker(root)
    plan = forecast(stage, ratio)
    free = shutil.disk_usage(root).free
    under = common.bytes_under(root)
    written = common.ledger_total(root)
    gb = common.GB
    out(f"preflight of stage {stage} ({plan['text'] / gb:g} GB of text); root: LADDER_ROOT")
    out(f"  free now                    {free / gb:10.1f} GB")
    out(f"  under the root now          {under / gb:10.3f} GB")
    out(f"  written so far (ledger)     {written / gb:10.3f} GB")
    out("forecast, not measured. Rules: index = ratio x text, the ratio "
        f"{ratio:g} ({'given' if ratio_given else 'the larger of the forecast measured ratios'});")
    out(f"  two generations; scratch = {WRITTEN_PER_GENERATION - 1:.2f} x one generation; corpus = text + "
        f"{CORPUS_EXTRA:.0%} + controls; written = corpus + {plan['batches']} batch(es) of 512 MiB, each "
        f"writing {WRITTEN_PER_GENERATION} x the index so far")
    for key, label in (("corpus", "corpus"), ("generations", "two generations"), ("scratch", "scratch"),
                       ("logs", "logs"), ("disk", "disk at the peak"), ("written", "bytes written")):
        out(f"  {label:27} {plan[key] / gb:10.1f} GB    with a fifth added {plan[key] * common.FIFTH / gb:8.1f} GB")
    reasons = common.refusals(free, under, written, plan["disk"], plan["written"])
    out(f"limits (rule L4): keep {common.FREE_RESERVE // gb} GB free, at most {common.ROOT_LIMIT // gb} GB "
        f"under the root, at most {common.WRITE_LIMIT // gb} GB written in all")
    if reasons:
        for reason in reasons:
            out(f"  REFUSED: {reason}")
    else:
        out("  the run may start")
    out("tools:")
    for name, state in tools():
        out(f"  {name:28} {state}")
    return 1 if reasons else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="What a stage would need.")
    parser.add_argument("--root", help="the scratch root (or LADDER_ROOT)")
    parser.add_argument("--stage", required=True, choices=[name for name, _ in common.STAGES])
    parser.add_argument("--index-ratio", type=float, help="index bytes for each byte of text, as measured")
    args = parser.parse_args(argv)
    try:
        ratio = args.index_ratio or INDEX_RATIO
        return run(common.resolve_root(args.root), args.stage, ratio, bool(args.index_ratio))
    except common.Refused as refusal:
        print(f"preflight: {refusal}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
