#!/usr/bin/env python3
"""S6-T26 verifier: do the head's `search_knowledge` results still validate
against the closed schemas (the MCP tool's `outputSchema`,
`contracts/tools/search_knowledge.result.schema.json`, `additionalProperties:
false`; and CON-01, `contracts/search-tool.schema.json`)? `main`'s results are
validated the same way, so a failure that is old is told from a new one.

  python3 -I probe_schema.py <head searchd> <main searchd> <repo root> <parity work dir> <parity.json> <out file>

Uses the repository's own validator (`src/search_platform/schema_check.py`).
Requests: every successful `serve` request of probe_parity.py's table, without
scope flags.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HEAD, MAIN, REPO, WORK, PARITY, OUT = (Path(a) for a in sys.argv[1:7])
sys.path.insert(0, str(REPO))
from src.search_platform.schema_check import load_tool_schema, validate  # noqa: E402

tool_result = load_tool_schema("search_knowledge", "result")
con01 = json.loads((REPO / "contracts" / "search-tool.schema.json").read_text())

rows = json.loads(PARITY.read_text())["rows"]
by_ix = {}
for r in rows:
    if r["flags"] or r.get("serve") == "refused":
        continue
    by_ix.setdefault(r["ix"], []).append(r["params"])

ix_dir = {"F": WORK / "ixF", "B": WORK / "ixB", "D": WORK / "demo"}
lines = []
totals = {}
for key, reqs in sorted(by_ix.items()):
    for name, binary in (("head", HEAD), ("main", MAIN)):
        body = "\n".join(json.dumps({"jsonrpc": "2.0", "id": i, "method": "search_knowledge", "params": p})
                         for i, p in enumerate(reqs)) + "\n"
        done = subprocess.run([str(binary), "serve", str(ix_dir[key])], input=body, capture_output=True, text=True, timeout=600)
        results = [json.loads(line)["result"] for line in done.stdout.splitlines()]
        for schema_name, schema in (("tool result schema", tool_result), ("CON-01 search-tool.schema.json", con01)):
            bad = 0
            samples = []
            for p, result in zip(reqs, results):
                errors = validate(result, schema)
                if errors:
                    bad += 1
                    if len(samples) < 3:
                        samples.append(f"    {p.get('search_field', 'content')} {p.get('query')!r}: {errors[:3]}")
            totals[(key, name, schema_name)] = (len(results), bad)
            lines.append(f"index {key} {name}: {schema_name}: {len(results)} results, {bad} fail")
            lines.extend(samples)
(OUT).write_text("\n".join(lines).replace(str(WORK), "<scratch>") + "\n")
print("\n".join(lines))
