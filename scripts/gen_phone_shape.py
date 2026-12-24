#!/usr/bin/env python3
"""Write an index shaped like the phone's, the same bytes every time (S9-T2).

The vision's tool T-08. A phone's index is unlike other test data: few files
are read and very many are known only by name. This script writes the read
files and the requests for `searchd apply`; the engine under test builds the
index. The script runs no engine and builds nothing.

The shape is that of the reports of S6-T58 and S6-T68: 1,700 read files of
up to 3,000 bytes (1,000 to 3,000 before the last word is cut) named
`dNNNN/fNNNNNN.md` in 150 folders, and 80,000 waiting entries at paths of
48 bytes in the mean in 1,500 folders, fed in slices (the read files first,
then the waiting entries 5,000 at a time). Unlike theirs it has four roots,
labels on some entries, and a few names that are hard to carry (Tamil, an
accent in both spellings, 240 bytes, a leading dot). Every root, label and
name is made from the seed out of the ordinary words of `gen_prose_corpus.py`;
nothing comes from a real folder. `--path-mean` makes the waiting paths longer.
S6-T58's long names are `--path-mean 148` (by its own byte counts, not the
"about 155" its text says): there `MANIFEST` is 0.2 % under S6-T58's and the
state section 0.3 % over.

Labels: 20,425 of the 81,700 entries (425 of them read files) carry a required
label, their own or their root's, so a listing or a search that states no
labels sees 61,275. S6-T58 had no labels: bytes written compare with its
figures; counts and times taken without labels do not.

Two limits. The form of the read text (one block, no heading) was chosen to
reach the bytes S6-T58 reports for one small change; the lexical section is
still 0.7 MB larger than S6-T58's, because the words here are ordinary English
and there were made of syllables. Path lengths are narrow (at the default,
nearly all between 40 and 55 bytes) and S6-T58 gives no distribution to
compare with: the shape is S6-T58's, not a phone's read again.

Written under <out_dir>, which must be new or empty:

    files/<root_id>/<path>      the read files
    requests/base-NNNN.json     apply these in order to build the index
    requests/change-<name>.json one change each, to apply to a copy of it
    summary.json                counts, path lengths, label sets, digests

The changes are `file` (the smallest read file gets one line more), `add`,
`remove` and `read` (one waiting entry added, removed, turned into a read
file), `rename` (a read file) and `nothing` (an empty list). `remove` and
`read` take an entry with an ordinary name and are left out when there is none
(no waiting entry, or no more than the ten hard names).

Deterministic: the same arguments write the same bytes.

Usage: python3 scripts/gen_phone_shape.py <out_dir> [--read N] [--waiting N]
           [--seed N] [--read-slice N] [--waiting-slice N] [--path-mean N]
"""
import argparse
import base64
import hashlib
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_prose_corpus import ZipfSampler, build_vocabulary, sentence  # noqa: E402

READ_FILES = 1700
WAITING_ENTRIES = 80000
READ_FOLDERS = 150
WAITING_FOLDERS = 1500
READ_SLICE = 500
WAITING_SLICE = 5000
SEED = 20261224
MAX_CHANGES = 10000  # the engine's cap on one request
LONG_PATH_BYTES = 240
PATH_MEAN = 48
MAX_PATH_MEAN = 200
# Which root a folder belongs to, by its number: half, a fifth, a fifth, a tenth.
ROOT_OF_FOLDER = (0, 1, 0, 2, 0, 1, 0, 2, 0, 3)
EXTENSIONS = (".pdf", ".docx", ".xlsx", ".pptx", ".jpg", ".png", ".mp4")
TAMIL_CONSONANTS = "கசடதபறமயரலவழளனண"
TAMIL_SIGNS = ("", "ா", "ி", "ீ", "ு", "ூ", "ெ", "ே", "ொ", "ோ")


class Shape:
    """Every name and text of one run, drawn from the seed."""

    def __init__(self, seed: int, path_mean: int = PATH_MEAN):
        self.path_mean = path_mean
        self.rng = random.Random(seed)
        vocabulary = build_vocabulary()
        self.sampler = ZipfSampler(vocabulary)
        self.by_length: dict = {}
        for word in vocabulary:
            if word.isalpha() and word.isascii():
                self.by_length.setdefault(len(word), []).append(word)
        words = self.rng.sample(self.by_length[6], 7)
        self.roots = words[:4]
        self.labels = words[4:]

    def word(self, length: int) -> str:
        return self.rng.choice(self.by_length[length])

    def split(self, total: int, parts: int) -> list:
        """`total` letters shared over `parts` words of 4 to 12 letters each
        (`total` is first brought into the range that allows it)."""
        total = min(12 * parts, max(4 * parts, total))
        lengths = []
        for left in range(parts - 1, -1, -1):
            low, high = max(4, total - 12 * left), min(12, total - 4 * left)
            lengths.append(self.rng.randint(low, high))
            total -= lengths[-1]
        return lengths

    def waiting_folder(self, number: int) -> str:
        return f"{self.word(self.rng.randint(4, 7))}-{self.word(self.rng.randint(4, 7))}-{number:04d}"

    def waiting_path(self, folder: str, number: int) -> str:
        """A path whose length is near `path_mean` bytes: the mean of two even
        draws. A longer mean takes more words, one more for each 8 bytes."""
        target = (self.rng.randint(42, 54) + self.rng.randint(42, 54) + self.rng.randint(0, 1)) // 2
        target += self.path_mean - PATH_MEAN
        extension = self.rng.choice(EXTENSIONS)
        fixed = len(folder) + len("/--000000") + len(extension)
        more = (self.path_mean - PATH_MEAN) // 8
        lengths = self.split(target - fixed - more, 2 + more)
        words = "-".join(self.word(length) for length in lengths)
        return f"{folder}/{words}-{number:06d}{extension}"

    def tamil(self) -> str:
        return "".join(self.rng.choice(TAMIL_CONSONANTS) + self.rng.choice(TAMIL_SIGNS)
                       for _ in range(self.rng.randint(3, 5)))

    def hard_paths(self, folder: str) -> list:
        """Ten paths no list of ordinary names has by chance. The two accented
        pairs differ only in how the accent is written (one code point, or a
        letter and a combining mark); they are two entries, not one."""
        paths = [f"{folder}/{self.tamil()}-{self.tamil()}.pdf" for _ in range(2)]
        for _ in range(2):
            stem, other = self.word(6), self.word(5)
            paths.append(f"{folder}/{stem}\u00e9-{other}.docx")
            paths.append(f"{folder}/{stem}e\u0301-{other}.docx")
        for number in range(2):
            name, ending = [], f"-{number}.pdf"
            room = LONG_PATH_BYTES - len(folder) - len("/") - len(ending)
            while room > 0:
                piece = self.word(self.rng.randint(4, 7)) + "-"
                name.append(piece[:room])
                room -= len(piece[:room])
            paths.append(f"{folder}/{''.join(name)}{ending}")
        paths += [f"{folder}/.{self.word(7)}-{number}.png" for number in range(2)]
        return paths

    def text(self) -> str:
        """Invented prose of 1,000 to 3,000 bytes in one block, cut at a word
        boundary: no heading and no paragraphs, so that a file is chunked as
        the read files of S6-T58 were."""
        wanted = self.rng.randint(1000, 3000)
        out = sentence(self.rng, self.sampler)
        while len(out) < wanted:
            out += " " + sentence(self.rng, self.sampler)
        return out[:wanted].rsplit(" ", 1)[0] + "\n"


def labels_of(shape: Shape, number: int) -> list:
    """An entry's own labels: most have none."""
    if number % 50 == 9:
        return [shape.labels[0], shape.labels[1]]
    if number % 20 == 7:
        return [shape.labels[1]]
    if number % 10 == 3:
        return [shape.labels[0]]
    return []


def encoded(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def write_request(path: Path, request: dict) -> None:
    text = json.dumps(request, ensure_ascii=False, separators=(",", ":")) + "\n"
    path.write_bytes(text.encode("utf-8"))


def tree_digest(top: Path) -> str:
    """One SHA-256 over every file below `top`: its relative path, length and
    bytes, in the byte order of the paths."""
    digest = hashlib.sha256()
    found = sorted((p.relative_to(top).as_posix().encode("utf-8"), p) for p in top.rglob("*") if p.is_file())
    for name, path in found:
        data = path.read_bytes()
        digest.update(name + b"\0" + str(len(data)).encode("ascii") + b"\0" + data)
    return digest.hexdigest()


def path_lengths(paths: list) -> dict:
    """The lengths in bytes: the extremes, the middle, and counts in steps."""
    sizes = sorted(len(p.encode("utf-8")) for p in paths)
    if not sizes:
        return {"count": 0}
    steps = {"1-39": 0, "40-44": 0, "45-49": 0, "50-54": 0, "55-59": 0, "60-239": 0, "240-": 0}
    for size in sizes:
        for name in steps:
            high = name.split("-")[1]
            if not high or size <= int(high):
                steps[name] += 1
                break
    at = lambda share: sizes[min(len(sizes) - 1, int(share * len(sizes)))]
    return {"count": len(sizes), "min": sizes[0], "p10": at(0.10), "median": at(0.50),
            "p90": at(0.90), "max": sizes[-1], "mean": round(sum(sizes) / len(sizes), 2),
            "steps": steps}


def generate(out_dir: Path, read: int = READ_FILES, waiting: int = WAITING_ENTRIES, seed: int = SEED,
             read_slice: int = READ_SLICE, waiting_slice: int = WAITING_SLICE,
             path_mean: int = PATH_MEAN) -> dict:
    """Write the files, the requests and `summary.json`; return the summary."""
    if read < 1 or waiting < 0:
        raise ValueError("at least one read file, and no negative count")
    if not (1 <= read_slice <= MAX_CHANGES and 1 <= waiting_slice <= MAX_CHANGES):
        raise ValueError(f"a slice holds 1 to {MAX_CHANGES} changes")
    if not PATH_MEAN <= path_mean <= MAX_PATH_MEAN:
        raise ValueError(f"the mean path length is {PATH_MEAN} to {MAX_PATH_MEAN} bytes")
    if out_dir.exists() and any(out_dir.iterdir()):
        raise FileExistsError(f"{out_dir} is not empty; nothing is written over")
    files, requests = out_dir / "files", out_dir / "requests"
    files.mkdir(parents=True)
    requests.mkdir()
    shape = Shape(seed, path_mean)

    reads = []
    for number in range(read):
        folder = number % min(READ_FOLDERS, read)
        root = shape.roots[ROOT_OF_FOLDER[folder % len(ROOT_OF_FOLDER)]]
        path = f"d{folder:04d}/f{number:06d}.md"
        text = shape.text()
        target = files / root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode("utf-8"))
        change = {"op": "add", "root_id": root, "path": path, "content_base64": encoded(text),
                  "mtime_ms": shape.rng.randint(1_700_000_000_000, 1_760_000_000_000)}
        if labels_of(shape, number):
            change["required_labels"] = labels_of(shape, number)
        reads.append((change, text))

    def pending(root: str, path: str, number: int) -> dict:
        change = {"op": "pending", "root_id": root, "path": path,
                  "size": shape.rng.randint(1024, 900 * 1024),
                  "mtime_ms": shape.rng.randint(1_700_000_000_000, 1_760_000_000_000)}
        if labels_of(shape, number):
            change["required_labels"] = labels_of(shape, number)
        return change

    count = min(WAITING_FOLDERS, waiting)
    folders = [shape.waiting_folder(number) for number in range(count)]
    hard = shape.hard_paths(folders[0])[:waiting] if waiting else []
    waits = []
    for number in range(waiting):
        folder = number % count
        root = shape.roots[ROOT_OF_FOLDER[folder % len(ROOT_OF_FOLDER)]]
        if number < len(hard):
            folder, root, path = 0, shape.roots[0], hard[number]
        else:
            path = shape.waiting_path(folders[folder], number)
        waits.append(pending(root, path, number))

    declared = [{"root_id": root, "label": f"Root {root}", "kind": "host"} for root in shape.roots]
    declared[3]["required_labels"] = [shape.labels[2]]
    slices = [[change for change, _ in reads[at:at + read_slice]] for at in range(0, read, read_slice)]
    slices += [waits[at:at + waiting_slice] for at in range(0, waiting, waiting_slice)]
    for number, changes in enumerate(slices):
        request = {"roots": declared, "changes": changes} if number == 0 else {"changes": changes}
        write_request(requests / f"base-{number:04d}.json", request)

    def entry(change: dict, *keys: str) -> dict:
        return {key: change[key] for key in keys if key in change}

    small, small_text = min(reads, key=lambda pair: (len(pair[1]), pair[0]["path"]))
    changed_text = small_text + "\n" + sentence(shape.rng, shape.sampler) + "\n"
    renamed = reads[len(reads) // 2][0]
    folder_name = renamed["path"].split("/")[0]
    changes = {
        "file": [dict(entry(small, "root_id", "path", "required_labels"), op="change",
                      content_base64=encoded(changed_text))],
        "add": [pending(shape.roots[0], shape.waiting_path(folders[0] if folders else
                                                           shape.waiting_folder(0), waiting), waiting)],
        "rename": [{"op": "move", "root_id": renamed["root_id"],
                    "path": f"{folder_name}/{shape.word(7)}-renamed.md", "moved_from": renamed["path"]}],
        "nothing": [],
    }
    if waiting > len(hard):
        removed = waits[len(hard) + (waiting - len(hard)) // 2]
        arrived = waits[-1]
        changes["remove"] = [dict(entry(removed, "root_id", "path"), op="remove")]
        changes["read"] = [dict(entry(arrived, "root_id", "path", "mtime_ms", "required_labels"),
                                op="add", content_base64=encoded(shape.text()))]
    for name, list_ in changes.items():
        write_request(requests / f"change-{name}.json", {"changes": list_})

    everything = [change for change, _ in reads] + waits
    own = [tuple(change.get("required_labels", [])) for change in everything]
    summary = {
        "seed": seed, "read_files": read, "waiting_entries": waiting,
        "read_bytes": sum(len(text.encode("utf-8")) for _, text in reads),
        "read_folders": min(READ_FOLDERS, read), "waiting_folders": count,
        "roots": len(shape.roots), "roots_with_labels": 1,
        "label_sets": len(set(own)),
        "root_and_label_set_pairs": len({(c["root_id"], o) for c, o in zip(everything, own)}),
        "labelled_entries": sum(1 for o in own if o),
        "hard_paths": len(hard),
        "read_path_bytes": path_lengths([change["path"] for change, _ in reads]),
        "waiting_path_bytes": path_lengths([change["path"] for change in waits]),
        "base_requests": len(slices), "changes": sorted(changes),
        "files_sha256": tree_digest(files), "requests_sha256": tree_digest(requests),
    }
    write_request(out_dir / "summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Write an index shaped like the phone's.")
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("--read", type=int, default=READ_FILES, help="read files")
    parser.add_argument("--waiting", type=int, default=WAITING_ENTRIES, help="waiting entries")
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--read-slice", type=int, default=READ_SLICE, help="read files in one request")
    parser.add_argument("--waiting-slice", type=int, default=WAITING_SLICE,
                        help="waiting entries in one request")
    parser.add_argument("--path-mean", type=int, default=PATH_MEAN,
                        help="mean bytes of a waiting path (S6-T58's long names are 148)")
    args = parser.parse_args()
    try:
        summary = generate(args.out_dir, args.read, args.waiting, args.seed,
                           args.read_slice, args.waiting_slice, args.path_mean)
    except (ValueError, FileExistsError) as refusal:
        print(f"gen_phone_shape: {refusal}", file=sys.stderr)
        return 2
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
