"""One batch named by a host: `ss_apply_changes` through the library, in a process of its own (S9-T27).

    harness_apply_child.py SPEC.json

SPEC: {"lib", "index", "corpus", "files": [[path, [labels]]], "options": {...}}. Prints the engine's report with
`request_bytes` (the bytes of the request this process built) and `host_left_out` (the files it could not read, and
so could not offer), or {"error": ...} and exits 1. A process a batch, so the system's counters for it are the batch's (they include this
interpreter and the request it holds; the Report says so).
"""

from __future__ import annotations

import base64
import ctypes
import json
import sys
from pathlib import Path

ROOT_ID = "ladder"


def request_of(corpus: Path, files: list, host_left_out: list = None) -> dict:
    """The batch's request. A file the host cannot read is left out and named in `host_left_out`."""
    changes = []
    for path, labels in files:
        try:
            data = (corpus / path).read_bytes()
        except OSError:
            if host_left_out is None:
                raise
            host_left_out.append(path)
            continue
        change = {"op": "add", "root_id": ROOT_ID, "path": path,
                  "content_base64": base64.b64encode(data).decode("ascii")}
        if labels:
            change["required_labels"] = labels
        changes.append(change)
    return {"roots": [{"root_id": ROOT_ID, "kind": "host"}], "changes": changes}


def main(argv: list) -> int:
    spec = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    lib = ctypes.CDLL(spec["lib"])
    lib.ss_apply_changes.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p]
    lib.ss_apply_changes.restype = ctypes.c_void_p
    lib.ss_free.argtypes = [ctypes.c_void_p]
    lib.ss_last_error.restype = ctypes.c_char_p
    host_left_out: list = []
    request = json.dumps(request_of(Path(spec["corpus"]), spec["files"], host_left_out),
                         ensure_ascii=False).encode("utf-8")
    pointer = lib.ss_apply_changes(spec["index"].encode("utf-8"), request,
                                   json.dumps(spec["options"]).encode("utf-8"))
    if not pointer:
        print(json.dumps({"error": lib.ss_last_error().decode("utf-8", "replace")}))
        return 1
    text = ctypes.string_at(pointer).decode("utf-8")
    lib.ss_free(pointer)
    report = json.loads(text)
    report.update({"request_bytes": len(request), "host_left_out": host_left_out})
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
