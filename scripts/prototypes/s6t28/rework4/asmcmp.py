"""S6-T28 rework 4, experiment b: compare two builds' assembly (the dylib's, from
`library.getEmittedAsm()` in a copy of the tree; the dylib built alongside is byte for
byte the timed one) function by function, for the functions whose names match a pattern.

    python3 -I asmcmp.py MAIN.s OTHER.s PATTERN

Prints, per function in both whose body differs, the change in calls to
OUTLINED_FUNCTION_* (the machine outliner's) and in instructions.
"""
import re,sys,collections
def scan(p):
    cur=None; ins=collections.Counter(); calls=collections.Counter(); body=collections.defaultdict(list)
    for l in open(p,errors="replace"):
        m=re.match(r'^("[^"]+"|[^\s:"]+):\s*(;.*)?$', l)
        if m and not m.group(1).startswith(("L","ltmp","lCPI","\"L","lJTI")):
            cur=m.group(1).strip('"'); continue
        if cur is None or not l.startswith("\t") or l.startswith("\t."): continue
        ins[cur]+=1
        body[cur].append(l.strip())
        if re.match(r'\tbl?\s+_?OUTLINED_FUNCTION', l): calls[cur]+=1
    return ins,calls,body
mi,mc,mb=scan(sys.argv[1]); hi,hc,hb=scan(sys.argv[2])
both=[n for n in hi if n in mi and 'OUTLINED' not in n]
print("functions main",len([n for n in mi if 'OUTLINED' not in n]),"head",len([n for n in hi if 'OUTLINED' not in n]),"both",len(both))
pat=re.compile(sys.argv[3]) if len(sys.argv)>3 else None
rows=[(hc[n]-mc[n],hi[n]-mi[n],n) for n in both if (hc[n]!=mc[n] or hi[n]!=mi[n])]
print("changed in both:",len(rows))
rows.sort(key=lambda r:(-abs(r[0]),-abs(r[1])))
for r in rows:
    if pat is None or pat.search(r[2]): print(f"{r[0]:+5d} outlined calls {r[1]:+6d} insns (main {mi[r[2]]} insns {mc[r[2]]} calls)  {r[2][:110]}")
