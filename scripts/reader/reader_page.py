"""What the harness takes from the registration page (docs/vision/research-track/hyp-10-the-readers-ceiling.md):
the digests it fixes, the table of accepted answers for the first try, and the judge's thirteen examples.

The page is the one source. The constants below are held against its text by `check_constants` (a test and the run
call it); the two tables are read from the page itself, so nothing of them is typed twice."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
PAGE = ROOT / "docs" / "vision" / "research-track" / "hyp-10-the-readers-ceiling.md"

MODEL_FILE = "Qwen3-4B-Q4_K_M.gguf"
MODEL_REVISION = "bc640142c66e1fdd12af0bd68f40445458f3869b"
MODEL_BYTES = 2497280256
MODEL_SHA256 = "7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5"
ARCHIVE_SHA256 = "2a8e235b089ba4153fda75624be15b431543e180b1824c9f8c4ea7cc7567d578"
ENGINE_COMMIT = "e91b6b09fe8e3de54fd0773cf3e18f4be603c0e0"
PROMPT_PASSAGES_BYTES = 842
PROMPT_PASSAGES_SHA256 = "51d1af90c25e5a752a2748f45834b68e24d3890cd87b54603a5388f2aca9fe77"
PROMPT_ALONE_BYTES = 406
PROMPT_ALONE_SHA256 = "749c31c38de8d5c1598799552ad14ad0785f1f50ddd86320ce258e3ad62b2cb0"

_TICKED = re.compile(r"`([^`]*)`")
_DIGEST = re.compile(r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{64}(?![0-9A-Fa-f])")


def read_page() -> str:
    return PAGE.read_text(encoding="utf-8")


def check_constants(page: str) -> list[str]:
    """The constants above that the page does not hold (empty when all are there). The model's file, revision, byte
    count and digest must stand in the model's row of "The reader", which holds no other digest: the page also keeps
    the row of an earlier model."""
    wanted = [ARCHIVE_SHA256, ENGINE_COMMIT, PROMPT_PASSAGES_SHA256, PROMPT_ALONE_SHA256,
              "%d bytes, of which 50 are passage text" % PROMPT_PASSAGES_BYTES,
              "it has %d bytes" % PROMPT_ALONE_BYTES]
    rows = [line for line in _section(page, "## The reader").splitlines() if line.startswith("| Model |")]
    row = rows[0] if len(rows) == 1 else ""
    in_row = ["`%s`" % MODEL_FILE, "revision `%s`" % MODEL_REVISION, "{:,} bytes".format(MODEL_BYTES)]
    missing = [w for w in in_row if w not in row]
    if _DIGEST.findall(row) != [MODEL_SHA256] or "SHA-256 `%s`" % MODEL_SHA256 not in row:
        missing.append(MODEL_SHA256)
    return missing + [w for w in wanted if w not in page]


def _section(page: str, heading: str) -> str:
    start = page.index("\n" + heading + "\n") + len(heading) + 2
    end = page.find("\n## ", start)
    return page[start:] if end < 0 else page[start:end]


def _rows(section: str) -> list[list[str]]:
    out = []
    for line in section.splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            out.append(cells)
    return out[2:]  # the head and the line under it


def accepted_answers(page: str) -> dict[str, tuple[list[list[str]], list[str]]]:
    """case id -> (facts, each a list of accepted forms; the case's wrong values)."""
    out = {}
    for case_cell, cell in _rows(_section(page, "## Accepted answers for the first try")):
        accepted, _, wrong = cell.partition(" not ")
        facts = [_TICKED.findall(fact) for fact in accepted.split(" + ")]
        if not facts or not all(facts):
            raise ValueError("no accepted form in the row of %s" % case_cell)
        out[case_cell.strip("`")] = (facts, _TICKED.findall(wrong))
    return out


def judge_examples(page: str) -> list[dict]:
    """The rows of "Examples the judge must get right": the reply, whether the case has an answer, the outcome."""
    out = []
    for reply_cell, outcome in _rows(_section(page, "### Examples the judge must get right")):
        reply = _TICKED.findall(reply_cell)[0].replace(" / ", "\n")
        out.append({"reply": reply, "has_answer": "has no answer" not in reply_cell, "outcome": outcome})
    return out
