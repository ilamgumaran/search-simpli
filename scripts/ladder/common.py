"""What the ladder's tools share: the stages, the scratch root and the ledger.

Sizes are decimal bytes of eligible UTF-8 text. The scratch root lies outside
the repository; it is given by `--root` or by `LADDER_ROOT`, and the tools write
only under a root that holds the marker file. This is the one module for the
root, its marker, the ledger of bytes written and the refusal of rule L4: the
corpus tools and the harness both use it. Nothing here deletes anything.
Standard library only.
"""
import contextlib
import json
import os
import shutil
from pathlib import Path

GB = 1000 ** 3
MB = 1000 ** 2

# The ladder stops at 10 GB (the maintainer's word of 27 December 2026).
STAGES = (("100MB", 100 * MB), ("1GB", 1 * GB), ("10GB", 10 * GB))

# The engine's default per-file limit, in bytes.
MAX_FILE_BYTES = 10 * 1024 * 1024

MARKER = ".ladder-root"
LEDGER = "ledger.jsonl"
LOCK = ".ladder-lock"
# The lock's file descriptor while this process holds it; every child is given it, so that an engine process left
# behind by a killed driver keeps the root locked for as long as it lives.
held_lock = []

# Rule L4 of docs/tasks/S9-T26.md.
FREE_RESERVE = 80 * GB
ROOT_LIMIT = 100 * GB
WRITE_LIMIT = 1000 * GB
FIFTH = 1.2


class Ended(BaseException):
    """The driver was sent a signal that ends it. Not an `Exception`: nothing on the way may swallow it."""


class Refused(Exception):
    """A run the rules do not allow."""


def stage_bytes(name: str, scale: int = 1) -> int:
    for stage, size in STAGES:
        if stage == name:
            return size // scale
    raise Refused(f"unknown stage {name!r}; the stages are {', '.join(s for s, _ in STAGES)}")


def stage_of(end: int, scale: int = 1) -> str:
    """The smallest stage that holds text ending at byte `end` of the corpus."""
    for stage, size in STAGES:
        if end <= size // scale:
            return stage
    raise Refused(f"byte {end} lies past the last stage")


def require_outside_repository(root: Path) -> None:
    """Held by what the file system says a folder is, so that another spelling of the repository's name (another
    letter case, a link) is the repository too."""
    repository = Path(__file__).resolve().parents[2]
    root = Path(root).resolve()
    for folder in (root, *root.parents):
        if folder.exists() and os.path.samefile(folder, repository):
            raise Refused("the scratch root must lie outside the repository")


def resolve_root(argument) -> Path:
    value = argument or os.environ.get("LADDER_ROOT")
    if not value:
        raise Refused("no scratch root: give --root or set LADDER_ROOT")
    root = Path(value).expanduser().resolve()
    require_outside_repository(root)
    return root


def require_marker(root: Path) -> None:
    if not (root / MARKER).is_file():
        raise Refused(f"the root holds no {MARKER} file; make a new root with --init-root")
    if (root / "runs").is_symlink():
        raise Refused("runs under the root is a link: a linked folder under the root is refused")


def init_root(root: Path) -> None:
    """Mark a root and start its ledger. Only a folder that is new or empty can be marked."""
    require_outside_repository(root)
    if (root / MARKER).is_file():
        return
    if root.exists() and any(root.iterdir()):
        raise Refused("only a new or empty folder can become a ladder root")
    root.mkdir(parents=True, exist_ok=True)
    (root / MARKER).write_text("A scratch root of the ladder (docs/ladder/README.md).\n", encoding="utf-8")
    (root / LEDGER).write_text("", encoding="utf-8")


@contextlib.contextmanager
def lock(root: Path):
    """One run at a time under a root. The lock is the system's own (`flock`): it is gone when the last process that
    holds it has ended, so there is never a stale one to remove, and nothing is deleted."""
    import fcntl
    require_marker(root)
    handle = open(root / LOCK, "a+", encoding="utf-8")
    try:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.seek(0)
            raise Refused("another run holds the lock of this root (process %s). The lock is held only while a "
                          "process lives, so there is no stale one to remove: if that process is gone, an engine "
                          "process it started is still running" % (handle.read().strip() or "unknown"))
        handle.truncate(0)
        handle.write("%d\n" % os.getpid())
        handle.flush()
        held_lock.append(handle.fileno())
        try:
            yield
        finally:
            held_lock.remove(handle.fileno())
    finally:
        handle.close()


def ledger_total(root: Path) -> int:
    """Bytes written by every run so far. A ledger that is not there, and a line that cannot be read or counts
    less than nothing, are errors, not noughts."""
    path = root / LEDGER
    if not path.is_file():
        raise Refused("the root has its marker and no ledger: what has been written under it is not known")
    total = 0
    with open(path, "r", encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)["bytes_written"]
                if type(value) is not int or value < 0:
                    raise ValueError("bytes_written is not a count")
            except (ValueError, KeyError, TypeError) as error:
                raise Refused(f"line {number} of the ledger cannot be read: {error}")
            total += value
    return total


def ledger_add(root: Path, what: str, bytes_written: int) -> None:
    require_marker(root)
    with open(root / LEDGER, "a", encoding="utf-8") as handle:
        handle.write(json.dumps({"what": what, "bytes_written": bytes_written}) + "\n")


def bytes_under(root: Path) -> int:
    """The bytes on disk under `root` (allocated blocks); links are not followed."""
    total = 0
    pending = [str(root)]
    while pending:
        folder = pending.pop()
        try:
            entries = list(os.scandir(folder))
        except (FileNotFoundError, PermissionError):
            continue
        for entry in entries:
            if entry.is_symlink() and entry.is_dir():
                raise Refused(f"{entry.name} under the root is a link to a folder: what lies there is not counted")
            if entry.is_dir(follow_symlinks=False):
                pending.append(entry.path)
            else:
                status = entry.stat(follow_symlinks=False)
                total += getattr(status, "st_blocks", 0) * 512 or status.st_size
    return total


def refusals(free: int, under_root: int, written: int, disk_need: int, write_need: int) -> list:
    """The reasons rule L4 refuses a run; an empty list lets it start. A fifth is
    added to what the run is forecast to need."""
    reasons = []
    disk = int(disk_need * FIFTH)
    if free - disk < FREE_RESERVE:
        reasons.append(f"free space would fall to {(free - disk) / GB:.1f} GB, under {FREE_RESERVE // GB} GB")
    if under_root + disk > ROOT_LIMIT:
        reasons.append(f"the root would hold {(under_root + disk) / GB:.1f} GB, over {ROOT_LIMIT // GB} GB")
    if written + write_need * FIFTH > WRITE_LIMIT:
        reasons.append(f"all bytes written would reach {(written + write_need * FIFTH) / GB:.1f} GB, "
                       f"over {WRITE_LIMIT // GB} GB")
    return reasons


def check_start(root: Path, peak_disk: int, written: int, free: int = None, under: int = None,
                ledger: int = None) -> dict:
    """Refuse (Refused, the figures in the message) a run whose forecast passes a
    limit of rule L4. `free`, `under` and `ledger` are measured unless given (a
    test gives them). Returns the figures."""
    require_marker(root)
    free = shutil.disk_usage(root).free if free is None else free
    under = bytes_under(root) if under is None else under
    ledger = ledger_total(root) if ledger is None else ledger
    reasons = refusals(free, under, ledger, peak_disk, written)
    if reasons:
        raise Refused(f"run refused: {'; '.join(reasons)} (forecast peak {int(peak_disk)} and written "
                      f"{int(written)} bytes, before the fifth)")
    return {"forecast_peak_disk_bytes": int(peak_disk), "forecast_written_bytes": int(written),
            "free_bytes": free, "under_root_bytes": under, "written_so_far_bytes": ledger}
