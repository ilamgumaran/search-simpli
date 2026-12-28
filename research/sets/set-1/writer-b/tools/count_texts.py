"""Counts the texts: files, folders, words, and lines that are too long. Reads only.

Use: python3 -I count_texts.py <folder writer-b> [longest line allowed]
"""
import sys
from pathlib import Path

root = Path(sys.argv[1]) / "files"
limit = int(sys.argv[2]) if len(sys.argv) > 2 else 100
files = sorted(p for p in root.rglob("*") if p.is_file())
folders = {p.parent for p in files}
# A word is a run of signs with a letter or a digit in it, so the bars of a table do not count.
words = {p: sum(any(c.isalnum() for c in w) for w in p.read_text(encoding="utf-8").split())
         for p in files}
print("files", len(files), "folders with files", len(folders))
print("words", sum(words.values()))
print("under 100:", [(str(p.relative_to(root)), w) for p, w in words.items() if w < 100])
print("100 to 600:", sum(100 <= w <= 600 for w in words.values()))
print("over 1500:", sorted((w, str(p.relative_to(root))) for p, w in words.items() if w > 1500))
print("601 to 1500:", [(str(p.relative_to(root)), w) for p, w in words.items() if 600 < w <= 1500])
print("bad endings:", [str(p) for p in files if p.suffix not in (".md", ".txt")])
over = 0
worst = 0
for p in files:
    long_here = 0
    for line in p.read_text(encoding="utf-8").splitlines():
        worst = max(worst, len(line))
        if len(line) > limit:
            long_here += 1
    if long_here:
        over += long_here
        print(f"  {long_here:3d} lines over {limit}: {p.relative_to(root)}")
print("lines over", limit, ":", over, "longest:", worst)
