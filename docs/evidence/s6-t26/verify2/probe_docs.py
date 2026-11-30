"""S6-T26 verifier, second pass, finding 1: what the skill's row and the README
section say, held against `serve`'s answers for words a name holds and a text
does not (`walrus`, `orchard`, `studio`), and a word a text holds and no name
does (`harbour`), under each field.

    python3 -I probe_docs.py <rework searchd> <parity work dir>
"""
import json
import subprocess
import sys

H, P = sys.argv[1:3]
reqs = [{"query": q, "top_k": 5, "retrieval_mode": "lexical", "search_field": f}
        for q in ("walrus", "orchard", "studio", "harbour") for f in ("content", "both", "filename")]
inp = "".join(json.dumps({"jsonrpc": "2.0", "id": i, "method": "search_knowledge", "params": p}) + "\n"
              for i, p in enumerate(reqs))
out = subprocess.run([H, "serve", P + "/ixF"], input=inp.encode(), capture_output=True, timeout=600).stdout.decode()
for line, p in zip(out.splitlines(), reqs):
    d = json.loads(line)["result"]
    print(f"== '{p['query']}' {p['search_field']}: warnings {[(w['code'], w.get('term')) for w in d['warnings']]}")
    for r in d["results"]:
        ranking = r.get("ranking") or {}
        print(f"     {r['citation']['path']}  matched_in={r.get('matched_in')}  title part={'title' in ranking}"
              f"  lexical={ranking.get('lexical', {}).get('score')}")
