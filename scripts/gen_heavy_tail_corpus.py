#!/usr/bin/env python3
"""Generate the heavy-tailed folder of S7-T3 (ruling 2). The folder is not committed; this generator is.

    python3 scripts/gen_heavy_tail_corpus.py <out_dir> [file_count]        (default 10000)
    python3 scripts/gen_heavy_tail_corpus.py --plan [file_count]           (prints the plan's summary, writes nothing)

The same arguments give the same bytes, every time (every random draw comes from a generator seeded by SEED and,
for a file's text, by the file's index). Invented text only.

What the folder holds:

- Sizes. A file's size is drawn from a log-normal distribution: median 3 KiB, sigma 1.0 (a quarter of the files are
  under about 1.5 KiB, a quarter over about 6 KiB), clamped to 120 bytes .. 400 KiB. Most files are a few kilobytes.
- The tail, always present whatever the count: four files of 2, 3, 5 and 8 MiB ("several megabytes"), two files just
  under the engine's 10 MiB per-file limit (10,485,760 - 1,024 and - 17 bytes: the engine reads them) and two just
  over it (10,485,760 + 1 and + 4,096 bytes: the engine reports them as too large and does not read them).
- Directories: a tree of about count / 12 directories, grown by preferential attachment (a new directory is made
  under a parent chosen in proportion to its children plus one), to depth 1 .. 8, so some directories hold a
  hundred children or files and most hold few; files are assigned to directories with a skewed draw.
- Kinds: 45 % Markdown (with headings, so the section chunker has sections to cut), 25 % plain text, 30 % source
  files (.py, .zig, .c, .js), by extension.
- Text: words from a pseudo-word vocabulary (`gen_timing_corpus.build_vocabulary`), drawn with a skew so a few
  words are common and most are rare, plus common English function words. Large files repeat a block of lines with
  a running number in every line, so no two lines are the same and generating several megabytes is cheap.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import gen_timing_corpus as timing  # noqa: E402

SEED = 20261206
DEFAULT_COUNT = 10_000
CAP = 10 * 1024 * 1024  # the engine's default per-file limit, bytes
MEDIAN = 3 * 1024
SIGMA = 1.0
MIN_SIZE, MAX_SMALL = 120, 400 * 1024
VOCABULARY = 20_000
MIB = 1024 * 1024
TAIL = (
    ("several-1", 2 * MIB), ("several-2", 3 * MIB), ("several-3", 5 * MIB), ("several-4", 8 * MIB),
    ("under-cap-1", CAP - 1024), ("under-cap-2", CAP - 17),
    ("over-cap-1", CAP + 1), ("over-cap-2", CAP + 4096),
)
KINDS = (("md", 0.45), ("txt", 0.25), ("code", 0.30))
CODE_EXTENSIONS = ("py", "zig", "c", "js")
DIR_WORDS = ("notes", "src", "docs", "archive", "drafts", "reports", "lib", "misc", "data", "projects", "tmp",
             "old", "shared", "meetings", "logs", "ideas")


def build_tree(file_count: int, rng: random.Random) -> list:
    """Directory paths (relative, '' is the root), grown by preferential attachment, depth at most 8."""
    count = max(2, file_count // 12)
    dirs = [""]
    depth = {"": 0}
    pool = [""]  # a directory appears once, plus once per child it has: the draw is proportional
    while len(dirs) < count:
        parent = rng.choice(pool)
        if depth[parent] >= 8:
            continue
        name = "%s-%02d" % (rng.choice(DIR_WORDS), len(dirs) % 100)
        path = (parent + "/" + name) if parent else name
        if path in depth:
            path += "x%d" % len(dirs)
        dirs.append(path)
        depth[path] = depth[parent] + 1
        pool.append(parent)
        pool.append(path)
    return dirs


def build_plan(file_count: int = DEFAULT_COUNT, seed: int = SEED) -> list:
    """The folder's files: a list of (relative path, size in bytes, kind, index), in a fixed order."""
    if file_count < len(TAIL) + 1:
        raise ValueError("file_count must be at least %d" % (len(TAIL) + 1))
    rng = random.Random(seed)
    dirs = build_tree(file_count, rng)
    plan = []
    small_count = file_count - len(TAIL)
    for index in range(small_count):
        size = int(min(MAX_SMALL, max(MIN_SIZE, MEDIAN * math.exp(rng.gauss(0.0, SIGMA)))))
        draw = rng.random()
        kind = "md" if draw < 0.45 else ("txt" if draw < 0.70 else "code")
        directory = dirs[min(len(dirs) - 1, int(len(dirs) * rng.random() ** 3))]  # skewed to the early directories
        extension = kind if kind != "code" else CODE_EXTENSIONS[rng.randrange(len(CODE_EXTENSIONS))]
        name = "f%05d.%s" % (index, extension)
        plan.append(((directory + "/" + name) if directory else name, size, kind, index))
    for offset, (label, size) in enumerate(TAIL):
        index = small_count + offset
        directory = dirs[rng.randrange(len(dirs))]
        kind = ("md", "txt", "code")[offset % 3]
        extension = kind if kind != "code" else "py"
        name = "%s.%s" % (label, extension)
        plan.append(((directory + "/" + name) if directory else name, size, kind, index))
    return plan


class Writer:
    def __init__(self, seed: int = SEED):
        self.seed = seed
        self.vocabulary = timing.build_vocabulary(VOCABULARY)

    def words(self, rng: random.Random, count: int) -> list:
        vocabulary, common = self.vocabulary, timing.COMMON_WORDS
        out = []
        for _ in range(count):
            if rng.random() < 0.3:
                out.append(common[rng.randrange(len(common))])
            else:
                out.append(vocabulary[int(len(vocabulary) * rng.random() ** 2.5)])
        return out

    def line(self, rng: random.Random, kind: str, number: int) -> str:
        words = self.words(rng, rng.randint(6, 14))
        text = " ".join(words)
        if kind == "md":
            if number % 12 == 0:
                return "## " + " ".join(words[:4]).title() + " %d" % number
            return text.capitalize() + "."
        if kind == "txt":
            return text.capitalize() + "."
        if number % 9 == 0:
            return "def %s_%d(%s):" % (words[0], number, words[1])
        return "    # %s" % text

    def content(self, path: str, size: int, kind: str, index: int) -> bytes:
        rng = random.Random(self.seed * 1_000_003 + index)
        head = ("# %s\n\n" % path) if kind == "md" else ("%s\n" % path if kind == "txt" else "# %s\n" % path)
        if size > MAX_SMALL:
            block = [self.line(rng, kind, n) for n in range(256)]
            parts, total, round_ = [head.encode()], len(head), 0
            while total < size:
                for n, text in enumerate(block):
                    piece = ("%s [%d.%d]\n" % (text, round_, n)).encode()
                    parts.append(piece)
                    total += len(piece)
                round_ += 1
            return b"".join(parts)[:size]
        parts, total, number = [head.encode()], len(head), 0
        while total < size:
            piece = (self.line(rng, kind, number) + "\n").encode()
            parts.append(piece)
            total += len(piece)
            number += 1
        return b"".join(parts)[:size]


def write_corpus(out_dir: Path, file_count: int = DEFAULT_COUNT, seed: int = SEED) -> list:
    out_dir = Path(out_dir)
    if out_dir.exists() and any(out_dir.iterdir()):
        raise SystemExit("refusing to write into a folder that is not empty: %s" % out_dir)
    plan = build_plan(file_count, seed)
    writer = Writer(seed)
    for path, size, kind, index in plan:
        target = out_dir / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(writer.content(path, size, kind, index))
    return plan


def summary(plan: list) -> dict:
    sizes = sorted(size for _, size, _, _ in plan)
    depths = [path.count("/") for path, _, _, _ in plan]
    return {"files": len(plan), "bytes": sum(sizes), "largest": sizes[-1], "median": sizes[len(sizes) // 2],
            "over_cap": sum(1 for s in sizes if s > CAP), "max_depth": max(depths),
            "directories": len({p.rsplit("/", 1)[0] if "/" in p else "" for p, _, _, _ in plan})}


def main(argv: list) -> int:
    if argv and argv[0] == "--plan":
        print(summary(build_plan(int(argv[1]) if len(argv) > 1 else DEFAULT_COUNT)))
        return 0
    if not argv or len(argv) > 2 or argv[0].startswith("-"):
        print(__doc__.split("    python3")[1], file=sys.stderr)
        return 2
    plan = write_corpus(Path(argv[0]), int(argv[1]) if len(argv) > 1 else DEFAULT_COUNT)
    print("wrote %s" % summary(plan))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
