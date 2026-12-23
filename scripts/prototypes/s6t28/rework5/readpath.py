#!/usr/bin/env python3
"""S6-T28 rework 5, ruling Y2: compare the read path of two builds' emitted assembly, function by function.

    python3 -I readpath.py MAIN.s OTHER.s [ROOT ...]

The read path is every function reachable by `bl`/`b` (also through the outliner's functions, which can hold
calls; not through indirect `blr` calls) from the roots (default: ss_open, ss_close, ss_query, ss_find,
ss_free, ss_status, ss_last_error, the calls scripts/prototypes/s6t9/bench.py makes) in each build. A function's
instructions are compared after normalising what is only an address or a number the compiler gave: local labels
(LBB, Ltmp, lCPI, lJTI), `__anon_N` and `__struct_N` suffixes, and the names of the outliner's functions; a call to an
OUTLINED_FUNCTION_* is written as the outlined body itself, so an outlined sequence and the same sequence inline
differ, and two outlined calls to equal bodies are the same. Names are matched after the `__anon_N` normalisation
and without the `l_` or `_` a build gives local and global symbols (several functions with one normalised name are
paired: equal bodies first, then equal but for constants, then equal length, then in order). Labels and data names inside a body are normalised the same way.

Prints, per function on the read path of either build: same; "constants" (the same instructions but for
immediate operands: error codes the compiler numbers across the whole library, struct field offsets, table
offsets); "code" (the instructions differ: an outlined call, register choice, order, length); or only in one;
with the outlined calls and instructions in each.
"""
import collections
import re
import sys

SKIP = ("L", "ltmp", "lCPI", "lJTI", "\"L")


def norm_name(n: str) -> str:
    return re.sub(r"__(anon|struct)_\d+", r"__\1", re.sub(r"^l?_", "", n))


def parse(path: str):
    funcs = collections.OrderedDict()
    cur = None
    alias = {}
    for line in open(path, errors="replace"):
        m = re.match(r'^("[^"]+"|[^\s:"]+):', line)
        if m and not m.group(1).startswith(SKIP):
            cur = m.group(1).strip('"')
            funcs[cur] = []
            continue
        m = re.match(r'^(_\S+) = (\S+)$', line.strip())
        if m:
            alias[m.group(1)] = m.group(2)
        if cur and line.startswith("\t") and not line.startswith("\t.") and not line.startswith("\t;"):
            funcs[cur].append(line.strip().split(";")[0].strip())
    return funcs, alias


def normalise(funcs):
    out = {}

    def ins(i: str) -> str:
        i = re.sub(r"(LBB|LJTI|lJTI|lCPI|Ltmp|ltmp)\d+(_\d+)?", r"\1", i)
        i = re.sub(r"__(anon|struct)_\d+", r"__\1", i)
        i = re.sub(r"(?<![\w.])l?_(?=[A-Za-z])", "", i)
        return i

    def expand(name):
        body = []
        for i in funcs[name]:
            m = re.match(r"(bl|b)\s+(_?OUTLINED_FUNCTION_\d+)$", i)
            if m and m.group(2) in funcs:
                body.append(m.group(1) + " OUT{" + " ; ".join(ins(x) for x in funcs[m.group(2)]) + "}")
            else:
                body.append(ins(i))
        return body

    for n in funcs:
        out[n] = expand(n)
    return out


def callees(funcs, alias, name, inside=None):
    seen = set()
    inside = set() if inside is None else inside
    for i in funcs.get(name, []):
        m = re.match(r'(bl|b)\s+("[^"]+"|\S+)$', i)
        if m:
            t = m.group(2).strip('"')
            t = alias.get(t, t)
            if t in funcs and "OUTLINED_FUNCTION" in t:
                if t not in inside:
                    inside.add(t)
                    seen |= callees(funcs, alias, t, inside)
            elif t in funcs:
                seen.add(t)
    return seen


def reach(funcs, alias, roots):
    todo = [alias.get(r, r) for r in roots if alias.get(r, r) in funcs]
    seen = set(todo)
    while todo:
        for c in callees(funcs, alias, todo.pop()):
            if c not in seen:
                seen.add(c)
                todo.append(c)
    return seen


def imm(i: str) -> str:
    return re.sub(r"#-?(0x)?[0-9a-fA-F]+", "#N", i)


def outlined_calls(body):
    return sum(1 for i in body if "OUT{" in i)


def main(argv):
    roots = argv[3:] or ["_ss_open", "_ss_close", "_ss_query", "_ss_find", "_ss_free", "_ss_status", "_ss_last_error"]
    fa, aa = parse(argv[1])
    fb, ab = parse(argv[2])
    na, nb = normalise(fa), normalise(fb)
    ra, rb = reach(fa, aa, roots), reach(fb, ab, roots)
    group_a, group_b = collections.defaultdict(list), collections.defaultdict(list)
    for n in fa:
        if n in ra:
            group_a[norm_name(n)].append(n)
    for n in fb:
        if n in rb:
            group_b[norm_name(n)].append(n)
    rows = []
    for key in sorted(set(group_a) | set(group_b)):
        la, lb = list(group_a.get(key, [])), list(group_b.get(key, []))
        pairs = []
        for test in (lambda x, y: na[x] == nb[y], lambda x, y: [imm(i) for i in na[x]] == [imm(i) for i in nb[y]],
                     lambda x, y: len(fa[x]) == len(fb[y]), lambda x, y: True):
            for x in list(la):
                y = next((y for y in lb if test(x, y)), None)
                if y is not None:
                    pairs.append((x, y))
                    la.remove(x)
                    lb.remove(y)
        pairs += [(x, None) for x in la] + [(None, y) for y in lb]
        for a, b in pairs:
            if a and b:
                state = "same" if na[a] == nb[b] else (
                    "constants" if [imm(x) for x in na[a]] == [imm(x) for x in nb[b]] else "code")
            else:
                state = "only main" if a else "only other"
            rows.append((state, key, outlined_calls(na[a]) if a else None, len(fa[a]) if a else None,
                         outlined_calls(nb[b]) if b else None, len(fb[b]) if b else None))
    count = collections.Counter(r[0] for r in rows)
    print(f"read path: main {len(ra)} functions, other {len(rb)}; " +
          ", ".join(f"{k} {count[k]}" for k in ["same", "constants", "code", "only main", "only other"]))
    print("state       outlined calls main/other  instructions main/other  function")
    for r in sorted(rows, key=lambda r: ({"code": 0, "only main": 1, "only other": 2, "constants": 3, "same": 4}[r[0]], r[1])):
        print(f"{r[0]:11} {str(r[2]):>6} / {str(r[4]):<6}        {str(r[3]):>6} / {str(r[5]):<6}       {r[1][:110]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
