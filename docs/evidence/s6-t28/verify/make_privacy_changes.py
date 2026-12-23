#!/usr/bin/env python3
"""S6-T28 verifier: write two `apply` change files for the privacy probe (ruling 3, P4).

    python3 -I make_privacy_changes.py OUT_DIR

OUT_DIR/with.json holds every file; OUT_DIR/without.json the same minus everything a principal without the label
`adults` may not see (the whole root `fam`, and the files of `pub` and `work` that carry `required_labels`). The hidden
files are chosen to move every field a leak could move: an exact copy of a visible file (same_as, copies), a Tamil text
(scripts), dates in 1999 and 2031 (the date range), visible words repeated (N and df, so `terms`), a top-level folder of
its own (folders), an empty file (unchunked), a pending file, and a hidden file whose path is a prefix of a visible
one's. All content is invented.
"""
import base64
import json
import sys
from pathlib import Path

COPY = "The brass kettle lives in the garden shed beside the green watering can.\n"

VISIBLE = {
    ("pub", "notes/garden.md"): "# Garden plan\n\n## Beds\n\n- tomato seedlings on 2026-03-04\n- basil by the kettle\n\nThe "
    "tomato bed gets compost. The basil bed gets shade.\n",
    ("pub", "notes/kettle.txt"): COPY,
    ("pub", "notes/budget.csv"): "date,item,amount\n2026-04-01,compost,£12.50\n2026-04-09,seeds,£3.20\n2026-05-02,hose,£18.00\n",
    ("pub", "notes/plan"): "Sow the tomato seeds in March.\nWater the basil daily.\nTurn the compost weekly.\n",
    ("pub", "logs/app.log"): "2026-06-01 10:00:01 INFO started\n2026-06-01 10:00:02 WARN kettle cold\n2026-06-01 10:00:03 ERROR"
    " shed locked\n",
    ("pub", "readme.txt"): "This folder keeps the garden notes for the allotment on Fennick Row. Nothing here is "
    "private, and nothing here is urgent.\n",
    ("work", "plan.txt"): "The tool share opens at nine. Bring the brass kettle and the tomato stakes for the stall.\n",
    ("work", "copy.txt"): COPY,
    ("work", "notes/minutes.md"): "# Minutes 2026-07-12\n\nAgreed: the kettle stays. The basil sale moves to August.\n",
}

HIDDEN_LABEL = ["adults"]
HIDDEN_FILES = {
    ("pub", "notes/kettle-copy.txt"): COPY,
    ("pub", "notes/tamil.txt"): "தோட்டத்தில் தக்காளி செடிகள் வளர்கின்றன. துளசி நிழலில் இருக்கிறது.\n" * 4,
    ("pub", "secret/diary.md"): "# Diary\n\nOn 1999-01-02 we planted tomato tomato tomato basil basil kettle kettle.\n"
    "On 2031-12-30 the garden shed will be rebuilt. tomato basil kettle compost compost compost.\n",
    ("pub", "notes/empty-hidden.txt"): "",
    ("pub", "notes/pla"): "zanzibar quokka zanzibar quokka\n",
    ("work", "notes/minutes-private.md"): "# Private minutes\n\nThe kettle fund holds GBP 400 since 2025-11-02.\n",
}
FAM_FILES = {
    ("fam", "letters/kettle.txt"): COPY,
    ("fam", "letters/garden.md"): "# Letter\n\nDear all, the tomato and the basil did well on 14 March 2030. kettle\n",
    ("fam", "notes/garden.md"): "# Same path as a pub file, in a hidden root\n\ntomato tomato\n",
}


def b64(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def request(hidden: bool) -> dict:
    roots = [{"root_id": "pub", "label": "Public", "kind": "host"},
             {"root_id": "work", "label": "Work", "kind": "host"}]
    changes = []
    for (root, path), text in VISIBLE.items():
        changes.append({"op": "add", "root_id": root, "path": path, "content_base64": b64(text), "mtime_ms": 1764500000000})
    if hidden:
        roots.append({"root_id": "fam", "label": "Family", "kind": "host", "required_labels": HIDDEN_LABEL})
        for (root, path), text in HIDDEN_FILES.items():
            changes.append({"op": "add", "root_id": root, "path": path, "content_base64": b64(text),
                            "required_labels": HIDDEN_LABEL, "mtime_ms": 1764500000000})
        for (root, path), text in FAM_FILES.items():
            changes.append({"op": "add", "root_id": root, "path": path, "content_base64": b64(text), "mtime_ms": 1764500000000})
        changes.append({"op": "pending", "root_id": "fam", "path": "letters/later.txt"})
        changes.append({"op": "pending", "root_id": "pub", "path": "notes/pending-hidden.txt", "required_labels": HIDDEN_LABEL})
    return {"roots": roots, "changes": changes}


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    (out / "with.json").write_text(json.dumps(request(True)), encoding="utf-8")
    (out / "without.json").write_text(json.dumps(request(False)), encoding="utf-8")


if __name__ == "__main__":
    main()
