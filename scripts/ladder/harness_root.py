"""The scratch root, the ledger of bytes written and the refusal of rule L4 (S9-T27).

The root lies outside the repository, holds its own marker file, and nothing
here ever removes anything under it.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
MARKER = "LADDER-ROOT.marker"
MARKER_TEXT = "search-simpli ladder scratch root v1\n"
LEDGER = "ledger.jsonl"
FIFTH = 1.2
FREE_FLOOR = 80 * 10 ** 9
ROOT_CEILING = 100 * 10 ** 9
WRITE_CEILING = 10 ** 12


class Refused(RuntimeError):
    pass


def resolve(argument=None) -> Path:
    value = argument or os.environ.get("LADDER_ROOT")
    if not value:
        raise Refused("no scratch root: give --root or set LADDER_ROOT")
    return Path(value).expanduser().resolve()


def _outside_repo(path: Path) -> None:
    if path == REPO or REPO in path.parents:
        raise Refused("the scratch root must lie outside the repository")


def init(path: Path) -> Path:
    """Make a root at `path`, which must not exist or be empty; an existing root is kept."""
    path = Path(path).resolve()
    _outside_repo(path)
    if (path / MARKER).is_file():
        return open_root(path)
    if path.exists() and any(path.iterdir()):
        raise Refused("that folder is not empty and holds no marker of a ladder root")
    path.mkdir(parents=True, exist_ok=True)
    with open(path / MARKER, "x", encoding="utf-8") as handle:
        handle.write(MARKER_TEXT)
    return path


def open_root(path: Path) -> Path:
    path = Path(path).resolve()
    _outside_repo(path)
    marker = path / MARKER
    if not marker.is_file() or marker.read_text(encoding="utf-8") != MARKER_TEXT:
        raise Refused("that folder holds no marker of a ladder root")
    return path


def tree_bytes(path: Path) -> int:
    total = 0
    for directory, _dirs, names in os.walk(str(path)):
        for name in names:
            try:
                total += os.lstat(os.path.join(directory, name)).st_size
            except OSError:
                pass
    return total


def free_bytes(path: Path) -> int:
    stat = os.statvfs(str(path))
    return stat.f_bavail * stat.f_frsize


def written_total(root: Path) -> int:
    ledger = Path(root) / LEDGER
    if not ledger.is_file():
        return 0
    return sum(int(json.loads(line)["bytes_written"]) for line in ledger.read_text(encoding="utf-8").splitlines()
               if line.strip())


def record(root: Path, run: str, what: str, bytes_written: int) -> None:
    with open(Path(open_root(root)) / LEDGER, "a", encoding="utf-8") as handle:
        handle.write(json.dumps({"run": run, "what": what, "bytes_written": int(bytes_written)}) + "\n")


def check_start(root: Path, peak_disk: int, written: int, free: int = None, under: int = None,
                ledger: int = None) -> dict:
    """Refuse (Refused, figures in the message) a run whose forecast, with a fifth added, passes a limit of L4.
    `free`, `under` and `ledger` are measured unless given (a test gives them)."""
    root = open_root(root)
    free = free_bytes(root) if free is None else free
    under = tree_bytes(root) if under is None else under
    ledger = written_total(root) if ledger is None else ledger
    peak, writes = int(peak_disk * FIFTH), int(written * FIFTH)
    figures = {"forecast_peak_disk_bytes": int(peak_disk), "forecast_written_bytes": int(written),
               "free_bytes": free, "under_root_bytes": under, "written_so_far_bytes": ledger}
    reasons = []
    if free - peak < FREE_FLOOR:
        reasons.append("free %d less forecast with a fifth %d leaves less than %d" % (free, peak, FREE_FLOOR))
    if under + peak > ROOT_CEILING:
        reasons.append("under the root %d plus forecast with a fifth %d passes %d" % (under, peak, ROOT_CEILING))
    if ledger + writes > WRITE_CEILING:
        reasons.append("written so far %d plus forecast with a fifth %d passes %d" % (ledger, writes, WRITE_CEILING))
    if reasons:
        raise Refused("run refused: " + "; ".join(reasons))
    return figures


INDEX_RATIO = 2.6  # the larger ratio of index bytes to text bytes observed (S6-T66, many rare words)
SCRATCH_FACTOR = 1.42  # bytes written for one generation, with scratch (the generation lifecycle page)


FIXED_PER_GENERATION = 2 * 1024 * 1024  # what a generation costs beyond its text, so that a tiny run is forecast


def forecast(text_bytes: int, way: str, batch_bytes: int, ratio: float = INDEX_RATIO, runs: int = 3) -> dict:
    """A forecast, named as one. `way` is a, b or c."""
    if way == "b":
        written = ratio * text_bytes * SCRATCH_FACTOR + FIXED_PER_GENERATION
        peak = ratio * text_bytes * SCRATCH_FACTOR + FIXED_PER_GENERATION
    else:
        batches = runs if way == "c" else max(1, -(-text_bytes // batch_bytes))
        written = sum(ratio * min(i * batch_bytes, text_bytes) * SCRATCH_FACTOR + FIXED_PER_GENERATION
                      for i in range(1, batches + 1))
        peak = 3 * (ratio * text_bytes + FIXED_PER_GENERATION)  # two kept generations and the one being written
    return {"rule": "index = %.2f x text; a generation is written %.2f times with scratch and costs %d bytes "
                    "beyond its text; way %s; peak is %s" % (
                        ratio, SCRATCH_FACTOR, FIXED_PER_GENERATION, way,
                        "one generation with scratch" if way == "b" else "three generations"),
            "peak_disk_bytes": int(peak), "written_bytes": int(written)}


def check_forecast(forecast_figures: dict, measured_peak: int, measured_written: int) -> list:
    """After a run: the reasons the forecast was too small (empty when it held, a fifth added)."""
    reasons = []
    for key, measured in (("peak_disk_bytes", measured_peak), ("written_bytes", measured_written)):
        limit = forecast_figures[key] * FIFTH
        if measured > limit:
            reasons.append("forecast too small: %s forecast %d (with a fifth %d), measured %d"
                           % (key, forecast_figures[key], int(limit), measured))
    return reasons
