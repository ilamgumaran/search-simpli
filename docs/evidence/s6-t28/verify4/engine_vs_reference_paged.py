#!/usr/bin/env python3
"""S6-T28 verifier, fourth pass: verify/engine_vs_reference.py with `list-files` paged (the first pass's read one
page of 1,000 files, enough for its folders but not for a 10k corpus). The engine's records against the Python reference, byte for byte, and against the verifier's
expectations.

    python3 -I engine_vs_reference.py SEARCHD FOLDER NEW_INDEX [EXPECTED_JSON] [--prefix P ...]

The same `add` changes (the reference's `folder_changes`, root `v`) go to `searchd apply NEW_INDEX` and to
`FolderIndex`. For each listed file the engine's `profile` record (its bytes as `serve` writes them) is compared with
`json.dumps(reference_record, ensure_ascii=False, separators=(",", ":"))`; then `folder_profile` (no prefix and each
--prefix) the same way, from `"files"` on. With EXPECTED_JSON, each partial expectation is checked and every surprise
printed. All content is invented.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]  # the repository
sys.path.insert(0, str(ROOT))
from src.search_platform.folders import FolderIndex, folder_changes  # noqa: E402

args = sys.argv[1:]
prefixes = []
while "--prefix" in args:
    i = args.index("--prefix")
    prefixes.append(args[i + 1])
    del args[i:i + 2]
searchd, folder, index = args[0], Path(args[1]), args[2]
expected = json.loads(Path(args[3]).read_text(encoding="utf-8")) if len(args) > 3 else {}

request = {"roots": [{"root_id": "v", "kind": "host"}], "changes": folder_changes("v", folder)}
changes = Path(index + ".changes.json")
changes.write_text(json.dumps(request))
done = subprocess.run([searchd, "apply", index, "--changes", str(changes), "--json"], capture_output=True, text=True)
print("apply:", done.returncode, done.stdout[:300].replace("\n", " "), done.stderr[:300])
ref = FolderIndex()
ref.apply_changes(request)
# Fourth pass: the reference recomputes the whole scope's N and df (and content hashes) for every `profile` call,
# which makes 10,000 calls take hours. Nothing changes between the calls, so each is computed once per (roots,
# labels) and reused; the values are the reference's own.
_cache = {}
for _name in ("_scope_terms", "_scope_hashes"):
    _orig = getattr(ref, _name)
    def _memo(roots, held, _orig=_orig, _name=_name):
        key = (_name, None if roots is None else tuple(roots), frozenset(held))
        if key not in _cache:
            _cache[key] = _orig(roots, held)
        return _cache[key]
    setattr(ref, _name, _memo)

server = subprocess.Popen([searchd, "serve", index], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
n = 0


def call(method, params):
    global n
    n += 1
    server.stdin.write(json.dumps({"jsonrpc": "2.0", "id": n, "method": method, "params": params}) + "\n")
    server.stdin.flush()
    return server.stdout.readline()


listed, cursor = [], None
while True:
    page = json.loads(subprocess.run([searchd, "list-files", index, "--page-size", "1000", "--json"]
                                     + (["--cursor", cursor] if cursor else []),
                                     capture_output=True, text=True, check=True).stdout)
    listed += page["files"]
    cursor = page.get("next_cursor")
    if not cursor:
        break
mismatch = 0
surprises = []
records = {}
for item in listed:
    line = call("profile", {"root_id": item["root_id"], "path": item["path"]})
    k = line.rfind(',"profile":')
    engine_raw = line[k + len(',"profile":'):].rstrip("\n")[:-2]
    try:
        reference = ref.profile(item["root_id"], item["path"])
    except Exception as exc:  # noqa: BLE001
        reference = f"<{type(exc).__name__}: {exc}>"
    ref_raw = json.dumps(reference, ensure_ascii=False, separators=(",", ":"))
    records[item["path"]] = json.loads(engine_raw)
    if engine_raw != ref_raw:
        mismatch += 1
        e, r = json.loads(engine_raw), reference if isinstance(reference, dict) else {}
        keys = [key for key in (e or {}) if (e or {}).get(key) != r.get(key)] if e else ["<null>"]
        print(f"MISMATCH {item['path']}: fields {keys}")
        for key in keys[:4]:
            print(f"   engine {key} = {json.dumps((e or {}).get(key), ensure_ascii=False)[:300]}")
            print(f"   ref    {key} = {json.dumps(r.get(key), ensure_ascii=False)[:300]}")
    exp = expected.get(item["path"])
    if exp:
        e = json.loads(engine_raw) or {}
        for key, value in exp.items():
            if e.get(key) != value:
                surprises.append((item["path"], key, value, e.get(key)))

for prefix in [None] + prefixes:
    params = {} if prefix is None else {"path_prefix": prefix}
    line = call("folder_profile", params)
    k = line.find(',"files":')
    engine_raw = "{" + line[k + 1:].rstrip("\n")[:-1]
    reference = ref.folder_profile(path_prefix=prefix)
    ref_raw = json.dumps(reference, ensure_ascii=False, separators=(",", ":"))
    if engine_raw != ref_raw:
        mismatch += 1
        print(f"MISMATCH folder_profile {params}:\n   engine {engine_raw[:600]}\n   ref    {ref_raw[:600]}")
server.stdin.close()
server.wait()

print(f"files {len(listed)}, mismatches {mismatch}")
if expected:
    missing = sorted(set(expected) - {i["path"] for i in listed})
    print(f"expected files not listed by the engine: {missing}")
    print(f"surprises against the verifier's expectations: {len(surprises)}")
    for path, key, want, got in surprises:
        print(f"  SURPRISE {path} {key}: expected {json.dumps(want, ensure_ascii=False)[:200]} got "
              f"{json.dumps(got, ensure_ascii=False)[:200]}")
out = Path(index + ".records.json")
out.write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")
