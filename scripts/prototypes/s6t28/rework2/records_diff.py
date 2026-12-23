#!/usr/bin/env python3
"""S6-T28 rework 2, ruling T10: every profile record of one index against another's, as a caller gets them.

    python3 -I scripts/prototypes/s6t28/rework2/records_diff.py OLD_SEARCHD OLD_INDEX NEW_SEARCHD NEW_INDEX OUT.json

Each index is served by its own `searchd serve` (one process, one request per line). The files are the new index's
`list_files` (every page); the old index must list the same. For each file, `profile` from both; the records are
compared key by key, and `folder_profile` once. Prints a summary and writes every differing record (file, the keys
that differ, both values) to OUT.json. All content compared is the corpora's (invented)."""

import json
import subprocess
import sys


class Rpc:
    def __init__(self, binary, index):
        self.process = subprocess.Popen([binary, "serve", index], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, text=True)
        self.next_id = 0

    def call(self, method, params):
        self.next_id += 1
        self.process.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.next_id, "method": method, "params": params}) + "\n")
        self.process.stdin.flush()
        return json.loads(self.process.stdout.readline())

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=120)
        self.process.stdout.close()


def listed(binary, index):
    files, cursor = [], None
    while True:
        args = [binary, "list-files", index, "--page-size", "1000", "--json"] + (["--cursor", cursor] if cursor else [])
        page = json.loads(subprocess.run(args, capture_output=True, text=True, check=True).stdout)
        files += [(f["root_id"], f["path"]) for f in page["files"] if f["status"] == "indexed"]
        cursor = page.get("next_cursor")
        if not cursor:
            return files


def main():
    old_bin, old_index, new_bin, new_index, out = sys.argv[1:6]
    files = listed(new_bin, new_index)
    assert files == listed(old_bin, old_index), "the two indexes list different files"
    old, new = Rpc(old_bin, old_index), Rpc(new_bin, new_index)
    changed = []
    by_key = {}
    try:
        for root_id, path in files:
            params = {"root_id": root_id, "path": path}
            a, b = old.call("profile", params), new.call("profile", params)
            ra, rb = a.get("result", {}).get("profile"), b.get("result", {}).get("profile")
            if a != b and (ra is None or rb is None):
                changed.append({"file": f"{root_id}/{path}", "old": a, "new": b})
                by_key["(whole answer)"] = by_key.get("(whole answer)", 0) + 1
                continue
            keys = [k for k in (ra or {}) if ra[k] != rb[k]]
            if keys or a != b:
                changed.append({"file": f"{root_id}/{path}", "keys": keys,
                                "old": {k: ra[k] for k in keys}, "new": {k: rb[k] for k in keys}})
                for k in keys or ["(warnings)"]:
                    by_key[k] = by_key.get(k, 0) + 1
        folder_same = old.call("folder_profile", {}) == new.call("folder_profile", {})
    finally:
        old.close()
        new.close()
    with open(out, "w", encoding="utf-8") as handle:
        json.dump({"files": len(files), "changed": changed, "folder_profile_same": folder_same}, handle, indent=1,
                  ensure_ascii=False)
    print(json.dumps({"files": len(files), "records_changed": len(changed), "by_key": by_key,
                      "folder_profile_same": folder_same}))


if __name__ == "__main__":
    main()
