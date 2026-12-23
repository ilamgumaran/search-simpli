#!/usr/bin/env python3
"""S6-T29 Part 1, ruling 3 (candidate M): which source files the read path's functions come from.

    python3 -I readpath_files.py READPATH_OUTPUT.txt ZIG_SRC_DIR

READPATH_OUTPUT.txt is scripts/prototypes/s6t28/rework5/readpath.py's output for a build against itself (every
function `same`). A function's file is its name's first namespace: a Zig symbol is named after the file that
declares it (`find.Context.expand` is zig/src/core/find.zig's), and a generic's instances after the generic's file
(`array_list.Aligned(find.Candidate,null).append` is std's array_list.zig). The namespace is looked up among the
engine's files (zig/src/core, zig/src/ops, zig/src/interfaces); a name found in none is the standard library's
(std's own files, and `c` and `posix`). Prints the read path's count per engine file and per std namespace. Not
part of any library.
"""
import collections
import re
import sys
from pathlib import Path


def main(argv):
    rows = [l for l in open(argv[1]).read().splitlines()[2:] if l.strip()]
    src = Path(argv[2])
    engine = {}
    for layer in ("core", "ops", "interfaces"):
        for f in (src / layer).glob("*.zig"):
            engine[f.stem] = f"{layer}/{f.name}"
    per_file, per_std = collections.Counter(), collections.Counter()
    for line in rows:
        m = re.match(r"^(\S+(?: \S+)?)\s+(\S+)\s+/\s+(\S+)\s+(\S+)\s+/\s+(\S+)\s+(.*)$", line)
        if not m:
            raise SystemExit(f"unparsed: {line}")
        name = m.group(6).strip()
        first = re.split(r"[.(]", name, maxsplit=1)[0]
        if first in engine:
            per_file[engine[first]] += 1
        else:
            per_std[first] += 1
    total = sum(per_file.values()) + sum(per_std.values())
    print(f"read path: {total} functions; engine files {sum(per_file.values())} in {len(per_file)} files; "
          f"standard library {sum(per_std.values())}")
    for layer in ("core", "ops", "interfaces"):
        files = sorted((f, n) for f, n in per_file.items() if f.startswith(layer + "/"))
        print(f"{layer} ({len(files)} files, {sum(n for _, n in files)} functions): "
              + ", ".join(f"{f.split('/')[1]} {n}" for f, n in files))
    print("standard library by namespace: " + ", ".join(f"{k} {n}" for k, n in per_std.most_common()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
