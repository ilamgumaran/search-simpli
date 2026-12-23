#!/usr/bin/env python3
"""S6-T28 verifier, fourth pass (V4): per-function outlined calls from emitted assembly, written apart from the
builder's asmcmp.py, fnbody.py and readpath.py.

    python3 -I outlined_calls.py NAME=FILE.s ... -- PATTERN...

A function is a global or local symbol label (Zig names its functions `l_<name>`; assembler-local `L`, `ltmp`, `lCPI`, `lJTI` labels are not functions). In each function it counts
instructions (tab-indented lines that are not directives) and calls (`bl`, or tail `b`) to an `OUTLINED_FUNCTION_*`.
Its body is then normalised: each outlined call replaced by the outlined body's instructions, assembler-local labels
and `__anon_N`/`__struct_N` numbers blanked. For every function whose name contains a PATTERN, prints per build the
instruction count, the outlined-call count, and whether the normalised body equals the first build's (`same`), equals
it but for immediates (`imm`), or differs (`code`). Also prints, per build, the total of OUTLINED_FUNCTION_ bodies, and
the callers (by `bl`/`b`) of every matched function.
"""
import re
import sys
from collections import defaultdict

LABEL = re.compile(r'^("(?:[^"\\]|\\.)+"|[A-Za-z_.$][\w.$]*):')
LOCAL = ("L", "ltmp", "lCPI", "lJTI", "l_.str", "\"L")  # Zig's own functions are `l_<name>`
CALL = re.compile(r'^\s*(bl|b)\s+("(?:[^"\\]|\\.)+"|\S+)')


def scan(path):
    funcs, cur = defaultdict(list), None
    for line in open(path, errors="replace"):
        m = LABEL.match(line)
        if m:
            name = m.group(1).strip('"')
            if not name.startswith(LOCAL):
                cur = name
            continue
        if cur is None or not line.startswith("\t") or line.startswith("\t."):
            continue
        ins = line.strip().split(";")[0].split("//")[0].strip()
        if ins:
            funcs[cur].append(ins)
    return funcs


def norm(ins):
    ins = re.sub(r'\b[Ll](BB|tmp|CPI|JTI|_\.str)[\w.]*', 'L', ins)
    ins = re.sub(r'__(anon|struct)_\d+', '__\\1_N', ins)
    return ins


def target(ins):
    m = CALL.match(ins)
    return m.group(2).strip('"') if m else None


def expanded(funcs, name):
    out, calls = [], 0
    for ins in funcs[name]:
        t = target(ins)
        if t and "OUTLINED_FUNCTION_" in t:
            calls += 1
            out += [norm(x) for x in funcs.get(t, funcs.get(t.lstrip("_"), []))]
        else:
            out.append(norm(ins))
    return out, calls


def strip_imm(body):
    return [re.sub(r'#-?(0x[0-9a-f]+|\d+)', '#I', x) for x in body]


args = sys.argv[1:]
cut = args.index("--")
builds = [a.split("=", 1) for a in args[:cut]]
patterns = args[cut + 1:]
scanned = {n: scan(p) for n, p in builds}
for n, f in scanned.items():
    print(f"{n}: {sum(1 for k in f if 'OUTLINED_FUNCTION_' in k)} OUTLINED_FUNCTION_ bodies, "
          f"{sum(1 for k in f if 'OUTLINED_FUNCTION_' not in k)} other functions")
first = builds[0][0]
names = sorted({k for f in scanned.values() for k in f if 'OUTLINED' not in k and any(p in k for p in patterns)})
for name in names:
    print(f"\n{name[:140]}")
    ref = expanded(scanned[first], name)[0] if name in scanned[first] else None
    for n, f in scanned.items():
        if name not in f:
            print(f"  {n:8} absent")
            continue
        body, calls = expanded(f, name)
        same = "same" if body == ref else ("imm" if ref is not None and strip_imm(body) == strip_imm(ref) else "code")
        print(f"  {n:8} {len(f[name]):6} instructions, {calls:4} outlined calls, expanded {len(body):6}: {same}")
    callers = defaultdict(set)
    for n, f in scanned.items():
        for k, body in f.items():
            if any(target(x) == name for x in body):
                callers[k].add(n)
    print("  callers: " + ("; ".join(f"{k[:90]} [{','.join(sorted(v))}]" for k, v in sorted(callers.items())) or "none by bl/b"))

# Over the whole library: every function of the first build that each other build also has (by name), and of those,
# how many have the same outlined-call count and the same expanded body.
print(f"\nwhole library, against {first} (functions present in both, OUTLINED bodies excluded):")
ref_funcs = scanned[first]
for n, f in list(scanned.items())[1:]:
    common = [k for k in ref_funcs if 'OUTLINED' not in k and k in f]
    tally = defaultdict(int)
    calls_changed = 0
    for k in common:
        a, ca = expanded(ref_funcs, k)
        b, cb = expanded(f, k)
        calls_changed += ca != cb
        tally["same" if a == b else ("imm" if strip_imm(a) == strip_imm(b) else "code")] += 1
    print(f"  {n:8} common {len(common)}: same {tally['same']}, imm {tally['imm']}, code {tally['code']}; "
          f"outlined-call count changed in {calls_changed}")
