"""S6-T28 Part 2: the engine's `profile` and `folder_profile` against the Python reference on one folder.

Usage: python3 -I compare_profiles.py <searchd> <folder> <new-index-dir> [--root ROOT] [--out FILE]

The same `add` changes, one per file the walk takes (`folder_changes`, root ROOT, default `home`, kind
host), go to `searchd apply <new-index-dir>` and to the reference's `FolderIndex`. For every file the
engine lists, its `profile` (one `searchd serve` process, JSON-RPC) and the reference's record are
compared key by key (both have
`modified_ms` null: an `add` change carries none); then `folder_profile` with no prefix. Prints one line
per mismatch (the first 50) and a summary line. The reference's scope statistics and content-hash counts
are computed once (the scope does not change between calls). All content is invented."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from src.search_platform.folders import FolderIndex, folder_changes  # noqa: E402


def run(searchd: str, *args: str) -> dict:
    out = subprocess.run([searchd, *args, "--json"], check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def main(argv: list[str]) -> int:
    searchd, folder, index = argv[1], Path(argv[2]), argv[3]
    root = argv[argv.index("--root") + 1] if "--root" in argv else "home"
    out_path = argv[argv.index("--out") + 1] if "--out" in argv else None
    if Path(index).exists():
        raise SystemExit(f"{index} exists: give a new directory")
    request = {"roots": [{"root_id": root, "kind": "host"}], "changes": folder_changes(root, folder)}
    changes = Path(index + ".changes.json")
    changes.write_text(json.dumps(request))
    subprocess.run([searchd, "apply", index, "--changes", str(changes)], check=True, capture_output=True)
    changes.unlink()
    reference = FolderIndex()
    reference.apply_changes(request)
    scope_terms, scope_hashes = reference._scope_terms(None, set()), reference._scope_hashes(None, set())
    reference._scope_terms = lambda roots, held: scope_terms
    reference._scope_hashes = lambda roots, held: scope_hashes
    server = subprocess.Popen([searchd, "serve", index], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True)

    def call(method: str, params: dict) -> dict:
        server.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}) + "\n")
        server.stdin.flush()
        return json.loads(server.stdout.readline())["result"]
    listed = []
    cursor = None
    while True:
        args = ["list-files", index, "--page-size", "1000"] + (["--cursor", cursor] if cursor else [])
        page = run(searchd, *args)
        listed += page["files"]
        cursor = page["next_cursor"]
        if cursor is None:
            break
    mismatches = []
    compared = 0
    for file in listed:
        engine = call("profile", {"root_id": file["root_id"], "path": file["path"]})["profile"]
        ref = reference.profile(file["root_id"], file["path"])
        compared += 1
        if engine is None or ref is None:
            if engine is not ref:
                mismatches.append({"path": file["path"], "key": "profile", "engine": engine, "reference": ref})
            continue
        for key in ref:
            if key == "modified_ms":
                continue
            if engine.get(key) != ref[key]:
                mismatches.append({"path": file["path"], "key": key, "engine": engine.get(key), "reference": ref[key]})
    engine_folder = call("folder_profile", {})
    server.stdin.close()
    server.wait(timeout=60)
    ref_folder = reference.folder_profile()
    folder_keys = [k for k in ref_folder if engine_folder.get(k) != ref_folder[k]]
    summary = {"files": compared, "record_mismatches": len(mismatches),
               "files_with_mismatch": len({m["path"] for m in mismatches}),
               "folder_profile_mismatched_keys": folder_keys}
    for m in mismatches[:50]:
        print(json.dumps(m, ensure_ascii=False))
    for key in folder_keys:
        print(json.dumps({"folder_profile": key, "engine": engine_folder.get(key), "reference": ref_folder[key]}, ensure_ascii=False))
    print(json.dumps(summary))
    if out_path:
        Path(out_path).write_text(json.dumps({"summary": summary, "mismatches": mismatches,
                                              "folder_profile": {"engine": engine_folder, "reference": ref_folder}},
                                             ensure_ascii=False, indent=1) + "\n")
    return 0 if not mismatches and not folder_keys else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
