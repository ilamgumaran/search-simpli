"""S6-T28 rework 4, experiment b: print one function's body from an emitted assembly
file, each call to an OUTLINED_FUNCTION_* written with the outlined body inline.

    python3 -I fnbody.py FILE.s FUNCTION_LABEL
"""
import re,sys
p,fn=sys.argv[1],sys.argv[2]
on=False
outl={}
lines=open(p,errors="replace").read().split("\n")
# collect outlined function bodies
cur=None
for l in lines:
    m=re.match(r'^(_?OUTLINED_FUNCTION_\d+):',l) or re.match(r'^(l_OUTLINED_FUNCTION_\d+):',l)
    if m: cur=m.group(1); outl[cur]=[]; continue
    if cur and l.startswith("\t") and not l.startswith("\t."): outl[cur].append(l.strip())
    elif cur and re.match(r'^\S+:',l) and not l.startswith("L"): cur=None
for l in lines:
    if l.startswith(fn+":"): on=True; continue
    if on and re.match(r'^[^\sL;][^\s]*:',l) and not l.startswith(("Ltmp","LBB","lCPI")): break
    if on:
        m=re.search(r'\tbl?\s+(_?l?_?OUTLINED_FUNCTION_\d+)',l)
        if m:
            name=m.group(1)
            body=outl.get(name) or outl.get(name.lstrip("_")) or []
            print("\t"+l.split("\t")[1]+"\tOUTLINED{ "+" ; ".join(body)+" }")
        else:
            print(re.sub(r'LBB\d+_\d+','LBB',l))
