"""S6-T26 verifier, second pass: with stdout and stderr on one pipe (2>&1) the
bytes and their order are 7dc1621's, for the text forms and the queries whose
warning lines are long or many (one writer for the warnings in `search` now).

    python3 -I probe_merged.py <rework searchd> <7dc1621 searchd> <parity work dir> <folder with a binary file>

The last argument is probe_stderr2.py's G (F and a binary file).
"""
import itertools
import subprocess
import sys

R, F, P, G = sys.argv[1:5]
MANY = " ".join("zz" + "".join(t) for t in itertools.islice(itertools.product("bcdfghjklmnp", repeat=3), 1500))
QUERIES = {"one+": "tomato qqzzxx", "several": "tomato qqzzxx dinosuar kkwwvv", "term 5,000": "q" * 5000 + " tomato",
           "term 70,000": "q" * 70000 + " tomato", "1,500 warnings": MANY}
n = bad = 0
for form, where in ((("query",), P + "/ixF"), (("evidence",), P + "/ixF"), (("search",), P + "/F"),
                    (("search", "--evidence"), P + "/F"), (("search",), G), (("search", "--evidence"), G)):
    for field in ("content", "both", "filename"):
        for qn, q in QUERIES.items():
            argv = [form[0], where, q, *form[1:], "--search-field", field, "--top-k", "5"]
            a = subprocess.run([R, *argv], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
            b = subprocess.run([F, *argv], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
            n += 1
            if (a.returncode, a.stdout) != (b.returncode, b.stdout):
                bad += 1
                print("DIFFERS:", " ".join(form), where.rsplit("/", 1)[-1], field, qn)
print(f"stdout and stderr on one pipe (2>&1), rework vs 7dc1621: {n} runs, {bad} differ")
