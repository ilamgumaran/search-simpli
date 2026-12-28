#!/usr/bin/env python3
"""What a stage of the ladder would need, and whether it may start (S9-T26).

    python3 scripts/ladder/preflight.py --root LADDER_ROOT --stage 1GB

Builds, writes and changes nothing. Ends 0 when rule L4 lets the run start and
1 when it does not. Standard library only.
"""
import argparse
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import common  # noqa: E402
import harness_forecast as hfc  # noqa: E402

INDEX_RATIO = hfc.INDEX_RATIO
BATCH = 512 * 1024 * 1024
CORPUS_EXTRA = 0.02  # the manifest, the needles and the file system's blocks
CONTROLS = 12 * common.MB
LOGS = 100 * common.MB


def forecast(stage: str, ratio: float = INDEX_RATIO, way: str = "a") -> dict:
    """Bytes a stage needs on disk at its peak and bytes written, for one way, by the driver's own rule
    (`harness_forecast.forecast`), the corpus and logs added. A forecast, not a measurement."""
    text = common.stage_bytes(stage)
    corpus = int(text * (1 + CORPUS_EXTRA)) + CONTROLS
    # No files to count yet, so way a's batches are taken from both caps at the corpus's mean file.
    ends = hfc.estimated_batch_ends(text, BATCH)
    build = hfc.forecast(text, way, BATCH, ratio, batch_ends=ends if way == "a" else None)
    return {"text": text, "corpus": corpus, "index_peak": build["peak_disk_bytes"], "logs": LOGS,
            "disk": corpus + build["peak_disk_bytes"] + LOGS, "rule": build["rule"],
            "batches": len(ends), "written": corpus + build["written_bytes"] + LOGS}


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
    free = shutil.disk_usage(root).free
    under = common.bytes_under(root)
    written = common.ledger_total(root)
    gb = common.GB
    out(f"preflight of stage {stage} ({common.stage_bytes(stage) / gb:g} GB of text); root: LADDER_ROOT")
    out(f"  free now                    {free / gb:10.1f} GB")
    out(f"  under the root now          {under / gb:10.3f} GB")
    out(f"  written so far (ledger)     {written / gb:10.3f} GB")
    out(f"forecast, not measured, by the driver's rule; the index ratio {ratio:g} "
        f"({'given' if ratio_given else 'the larger of the forecast measured ratios'})")
    refused = False
    for way in "abc":
        plan = forecast(stage, ratio, way)
        out(f"way {way}: {plan['rule']}")
        for key, label in (("corpus", "corpus"), ("index_peak", "index at the peak"), ("disk", "disk at the peak"),
                           ("written", "bytes written")):
            out(f"  {label:27} {plan[key] / gb:10.1f} GB    with a fifth added "
                f"{plan[key] * common.FIFTH / gb:8.1f} GB")
        reasons = common.refusals(free, under, written, plan["disk"], plan["written"])
        refused = refused or bool(reasons)
        for reason in reasons:
            out(f"  way {way} REFUSED: {reason}")
        if not reasons:
            out(f"  way {way}: the run may start")
    out(f"limits (rule L4): keep {common.FREE_RESERVE // gb} GB free, at most {common.ROOT_LIMIT // gb} GB "
        f"under the root, at most {common.WRITE_LIMIT // gb} GB written in all")
    out("tools:")
    for name, state in tools():
        out(f"  {name:28} {state}")
    return 1 if refused else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="What a stage would need.")
    parser.add_argument("--root", help="the scratch root (or LADDER_ROOT)")
    parser.add_argument("--stage", required=True, choices=[name for name, _ in common.STAGES])
    parser.add_argument("--index-ratio", type=float, help="index bytes for each byte of text, as measured")
    parser.add_argument("--init-root", action="store_true", help="first mark a new or empty folder as the root")
    args = parser.parse_args(argv)
    try:
        ratio = args.index_ratio or INDEX_RATIO
        root = common.resolve_root(args.root)
        if args.init_root:
            common.init_root(root)
        return run(root, args.stage, ratio, bool(args.index_ratio))
    except common.Refused as refusal:
        print(f"preflight: {refusal}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
