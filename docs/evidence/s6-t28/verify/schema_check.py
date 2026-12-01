#!/usr/bin/env python3
"""S6-T28 verifier: validate what the engine emits for `profile` and `folder_profile` against
contracts/tools/{profile,folder_profile}.result.schema.json (a small validator for the keywords these schemas use),
and check that the keys come in the schema's order.

    python3 -I schema_check.py SEARCHD INDEX...

For each index: every listed file's `profile --json`, and `folder-profile --json` with no prefix, with each top-level
folder as prefix, and with a prefix that matches nothing.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SCHEMAS = {name: json.loads((ROOT / f"contracts/tools/{name}.result.schema.json").read_text())
           for name in ("profile", "folder_profile")}
errors = []


def check(value, schema, root, where):
    if "$ref" in schema:
        ref = schema["$ref"].split("/")[-1]
        return check(value, root["$defs"][ref], root, where)
    types = schema.get("type")
    if types is not None:
        types = types if isinstance(types, list) else [types]
        ok = any((t == "object" and isinstance(value, dict)) or (t == "array" and isinstance(value, list))
                 or (t == "string" and isinstance(value, str)) or (t == "null" and value is None)
                 or (t == "boolean" and isinstance(value, bool))
                 or (t == "integer" and isinstance(value, int) and not isinstance(value, bool))
                 or (t == "number" and isinstance(value, (int, float)) and not isinstance(value, bool)) for t in types)
        if not ok:
            errors.append(f"{where}: type {type(value).__name__} not in {types}")
            return
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{where}: {value!r} not in enum")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{where}: {value} < minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{where}: {value} > maximum {schema['maximum']}")
        if isinstance(value, int) and not -(1 << 63) <= value < (1 << 63):
            errors.append(f"{where}: {value} does not fit a signed 64-bit integer")
    if isinstance(value, str):
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append(f"{where}: {value!r} does not match {schema['pattern']}")
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append(f"{where}: shorter than minLength")
    if isinstance(value, list):
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append(f"{where}: {len(value)} items > maxItems {schema['maxItems']}")
        for i, item in enumerate(value):
            if "items" in schema:
                check(item, schema["items"], root, f"{where}[{i}]")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{where}: missing {key}")
        if schema.get("additionalProperties") is False:
            for key in value:
                if key not in props:
                    errors.append(f"{where}: extra key {key}")
        order = [k for k in props if k in value]
        if list(value) != order and where.endswith(("profile", "dates", "table")):
            errors.append(f"{where}: key order {list(value)} is not the schema's {order}")
        for key, sub in props.items():
            if key in value:
                check(value[key], sub, root, f"{where}.{key}")


searchd = sys.argv[1]
count = 0
for index in sys.argv[2:]:
    files = json.loads(subprocess.run([searchd, "list-files", index, "--page-size", "1000", "--json"],
                                      capture_output=True, text=True, check=True).stdout)["files"]
    for f in files:
        out = subprocess.run([searchd, "profile", index, f["root_id"], f["path"], "--json"], capture_output=True, text=True)
        if out.returncode != 0:
            errors.append(f"{index} {f['path']}: exit {out.returncode} {out.stderr[:100]}")
            continue
        check(json.loads(out.stdout), SCHEMAS["profile"], SCHEMAS["profile"], f"{Path(index).name}:{f['path']}:profile")
        count += 1
    tops = sorted({f["path"].split("/")[0] for f in files if "/" in f["path"]})
    for prefix in [None, "zz-nothing"] + tops:
        args = [searchd, "folder-profile", index, "--json"] + (["--prefix", prefix] if prefix else [])
        out = subprocess.run(args, capture_output=True, text=True, check=True)
        check(json.loads(out.stdout), SCHEMAS["folder_profile"], SCHEMAS["folder_profile"],
              f"{Path(index).name}:folder_profile:{prefix}")
        count += 1
print(f"{count} answers validated; {len(errors)} errors")
for e in errors[:60]:
    print("  ", e)
