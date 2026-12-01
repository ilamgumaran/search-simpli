#!/usr/bin/env python3
"""S6-T28 verifier, second pass (point 6): my own doubling run, end to end through `searchd`.

    python3 -I doubling.py MAIN_SEARCHD R2_SEARCHD WORK [ROUNDS]

For each shape, one file at 10 MiB / 8, / 4, / 2 and 10 MiB (cut at a whole unit, under the limit), alone in its
folder:
  build    `searchd index` by adf5b27 less the same by 1046936 (which makes no profile), best of ROUNDS each;
  request  `searchd profile` by adf5b27 on 1046936's index (no section, so the record is made from the source on
           request), less adf5b27's `list-files` on the same index (the open), best of ROUNDS.
Both are given as ns per byte of the file; a shape is flat when its ns/B does not rise with the size. All content
is invented. Shapes marked (new) are not in the builder's doubling_shapes.py.
"""
import subprocess
import sys
import time
from pathlib import Path

main, r2, work = sys.argv[1], sys.argv[2], Path(sys.argv[3])
rounds = int(sys.argv[4]) if len(sys.argv) > 4 else 3
work.mkdir()
LIMIT = 10 * 1024 * 1024 - 4096
SIZES = [LIMIT // 8, LIMIT // 4, LIMIT // 2, LIMIT]
PROSE_LINES = (
    "The harbour lantern was lit before the tide turned and the ferry waited by the old stone steps.\n",
    "Fern counted the crates twice, wrote the numbers in her ledger and walked home along the orchard wall.\n",
    "Rain came in from the west, the gulls went quiet, and the boats were drawn up above the line of weed.\n",
    "By morning the lane was dry again, the gate stood open, the bread was cooling, and nobody was in a hurry.\n",
    "A letter arrived from the mill on the far side of the valley.\n",
)
SHAPES = {
    "prose": (".txt", "", lambda i: PROSE_LINES[i % 5]),
    "amb-slash": (".txt", "", lambda i: "%02d/%02d/2026\n" % (1 + i % 12, 1 + i % 28)),
    "dates-words": (".txt", "", lambda i: "%d March 2026, April %d, 2026; Sept 9, 2025\n" % (1 + i % 28, 1 + i % 28)),
    # (new) a semicolon table of two-digit-year dotted dates, amounts with a comma decimal, and a quoted note.
    "semicolon-dates (new)": (".csv", "datum;betrag;notiz\n",
                              lambda i: '%02d.%02d.%02d;%d,%02d EUR;"Lieferung %d"\n' % (1 + i % 28, 1 + i % 12, i % 100, i % 900, i % 100, i)),
    # (new) a CSV whose every record has a quoted field over two lines, and an amount.
    "csv-quoted-newline (new)": (".csv", "when,what,amount\n",
                                 lambda i: '2026-%02d-%02d,"line one of item %d\nline two, with a comma",£%d.50\n' % (1 + i % 12, 1 + i % 28, i, i % 500)),
    # (new) a pipe table whose separator rows alternate with data rows, so the body pass meets both.
    "pipe-alternating (new)": (".md", "|a|b|\n|---|---|\n", lambda i: "|%d|x %d|\n|---|---|\n" % (i, i % 7)),
    # (new) month-and-year phrases with no day ("March 2026") and bare years, many per line.
    "month-years (new)": (".txt", "", lambda i: "March 2026 and Sept 2025, then 1999 or 2031; Dec 2026.\n"),
}


def write(path, pre, unit, size):
    parts, n, i = [pre], len(pre.encode()), 0
    while True:
        u = unit(i)
        b = len(u.encode())
        if n + b > size:
            break
        parts.append(u)
        n += b
        i += 1
    path.write_text("".join(parts), encoding="utf-8")
    return n


def best(args):
    t = []
    for _ in range(rounds):
        s = time.perf_counter()
        subprocess.run(args, check=True, capture_output=True)
        t.append(time.perf_counter() - s)
    return min(t)


print(f"rounds {rounds}, sizes {SIZES}")
print(f"{'shape':28} {'bytes':>9} {'main ms':>8} {'r2 ms':>8} {'build ns/B':>10} {'request ns/B':>12}")
for name, (ext, pre, unit) in SHAPES.items():
    slug = name.split()[0]
    for k, size in enumerate(SIZES):
        folder = work / f"{slug}-{k}"
        folder.mkdir()
        n = write(folder / f"f{ext}", pre, unit, size)
        tm = best([main, "index", str(folder), "--out", str(work / f"{slug}-{k}.main")])
        tr = best([r2, "index", str(folder), "--out", str(work / f"{slug}-{k}.r2")])
        ix = work / f"{slug}-{k}.main"
        listing = subprocess.run([r2, "list-files", str(ix), "--json"], capture_output=True, text=True, check=True).stdout
        root = listing.split('"root_id":"', 1)[1].split('"', 1)[0]
        tp = best([r2, "profile", str(ix), root, f"f{ext}", "--json"])
        to = best([r2, "list-files", str(ix), "--json"])
        print(f"{name:28} {n:9d} {tm * 1e3:8.0f} {tr * 1e3:8.0f} {(tr - tm) * 1e9 / n:10.2f} {(tp - to) * 1e9 / n:12.2f}",
              flush=True)
