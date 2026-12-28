"""The forecast of a build's disk and writes, and whether it was too small (S9-T27).

The scratch root, the ledger and the refusal of rule L4 are in `common.py`. A
forecast is a forecast: it names its rule, and after the run it is held against
what was measured.
"""

from __future__ import annotations

import common

INDEX_RATIO = 2.6  # the larger ratio of index bytes to text bytes observed (S6-T66, many rare words)
SCRATCH_FACTOR = 1.42  # bytes written for one generation, with scratch (the generation lifecycle page)
FIXED_PER_GENERATION = 2 * 1024 * 1024  # what a generation costs beyond its text, so that a tiny run is forecast


# The ladder's corpus: 7,287 eligible files in 100,000,000 bytes (measured, S9-T26). Used where no files are there
# to count, as before a stage's corpus is made.
MEAN_FILE_BYTES = 13723
CHANGES_CAP = 10_000  # the engine's, for one request


def estimated_batch_ends(text_bytes: int, batch_bytes: int) -> list:
    """The eligible bytes indexed by the end of each batch of way a, from the two caps and the mean file."""
    step = min(batch_bytes, CHANGES_CAP * MEAN_FILE_BYTES)
    return [min(i * step, text_bytes) for i in range(1, max(1, -(-text_bytes // step)) + 1)]


def forecast(text_bytes: int, way: str, batch_bytes: int, ratio: float = INDEX_RATIO, runs: int = 3,
             batch_ends: list = None, measured_at: str = None) -> dict:
    """A forecast, named as one. `way` is a, b or c. `batch_ends` are the eligible bytes indexed by the end of each
    batch of way a, when the files are known (a batch is bounded in changes as well as in bytes, so there may be many
    more than the bytes say). `measured_at` says where `ratio` was measured, when it is a measured one."""
    if way == "b":
        written = ratio * text_bytes * SCRATCH_FACTOR + FIXED_PER_GENERATION
        peak = ratio * text_bytes * SCRATCH_FACTOR + FIXED_PER_GENERATION
    else:
        if way == "a" and batch_ends:
            ends = batch_ends
        else:
            batches = runs if way == "c" else max(1, -(-text_bytes // batch_bytes))
            ends = [i * batch_bytes for i in range(1, batches + 1)]
        written = sum(ratio * min(end, text_bytes) * SCRATCH_FACTOR + FIXED_PER_GENERATION for end in ends)
        peak = 3 * (ratio * text_bytes + FIXED_PER_GENERATION)  # two kept generations and the one being written
    batches_note = "" if way != "a" else "; %d batch(es) counted from the files" % len(batch_ends) if batch_ends \
        else "; batches counted as bytes only"
    ratio_note = ("measured at %s" % measured_at) if measured_at else "the larger of the forecast's ratios"
    return {"rule": "index = %.3f x text (%s); a generation is written %.2f times with scratch and costs %d bytes "
                    "beyond its text; way %s; peak is %s%s" % (
                        ratio, ratio_note, SCRATCH_FACTOR, FIXED_PER_GENERATION, way,
                        "one generation with scratch" if way == "b" else "three generations", batches_note),
            "peak_disk_bytes": int(peak), "written_bytes": int(written)}


def check_forecast(forecast_figures: dict, measured_peak: int, measured_written: int) -> list:
    """After a run: the reasons the forecast was too small (empty when it held, a fifth added)."""
    reasons = []
    for key, measured in (("peak_disk_bytes", measured_peak), ("written_bytes", measured_written)):
        limit = forecast_figures[key] * common.FIFTH
        if measured > limit:
            reasons.append("forecast too small: %s forecast %d (with a fifth %d), measured %d"
                           % (key, forecast_figures[key], int(limit), measured))
    return reasons
