"""A small invented corpus with needles, for the smoke and the tests only (S9-T27).

Not the ladder's generator (that is S9-T26's). Seeded, so the same arguments
give the same bytes. Every name is made of invented syllables. The manifest and
the needles file are written beside the corpus folder, never inside it.
"""

from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path

import harness_corpus as hc

GENERATOR_VERSION = "s9t27-smoke-1"
MAX_BYTES = 100_000_000  # this task builds nothing larger (ruling 11)
ENGINE_FILE_CAP = 10 * 1024 * 1024
SYLLABLES = ("ba be bi bo bu da de di do du fa fe fo ga go ha he ka ke ki ko ku la le li lo lu ma me mi mo mu na ne "
             "ni no nu pa pe po ra re ri ro ru sa se si so su ta te ti to tu va ve vi vo za ze zi zo").split()
ENDINGS = ("n", "r", "l", "s", "", "", "m")


def vocabulary(rng: random.Random, size: int) -> list:
    words, seen = [], set()
    while len(words) < size:
        word = "".join(rng.choice(SYLLABLES) for _ in range(rng.choice((1, 2, 2, 3, 3, 4)))) + rng.choice(ENDINGS)
        if word not in seen:
            seen.add(word)
            words.append(word)
    return words


def paragraph(rng, words, cum, count: int) -> str:
    picked = rng.choices(words, cum_weights=cum, k=count)
    out, i = [], 0
    while i < len(picked):
        length = rng.randint(6, 14)
        line = " ".join(picked[i:i + length])
        out.append(line[:1].upper() + line[1:] + ".")
        i += length
    return "\n".join(out)


def _name(rng, words) -> str:
    return rng.choice(words).capitalize() + " " + rng.choice(words).capitalize()


def generate(out_dir: Path, total_bytes: int, seed: int = 7, commit: str = "unknown", over_cap: bool = True,
             per_kind: int = 8) -> dict:
    """Write `out_dir/corpus/`, `out_dir/manifest.jsonl` and `out_dir/needles.jsonl`; return their paths."""
    if total_bytes > MAX_BYTES:
        raise ValueError("this task builds nothing larger than %d bytes" % MAX_BYTES)
    out_dir = Path(out_dir)
    corpus = out_dir / "corpus"
    corpus.mkdir(parents=True)
    rng = random.Random(seed)
    words = vocabulary(rng, 30000)
    cum, running = [], 0.0
    for rank in range(len(words)):
        running += 1.0 / (rank + 2.0)
        cum.append(running)

    # Planted facts first: (kind, question, asker, [(file, sentence)]) and the files that hold them.
    plants = []
    for i in range(per_kind):
        code = "%s-%05d-%s" % (rng.choice("QXZKV") + rng.choice("QXZKV"), rng.randrange(100000),
                               rng.choice("BDFGJ") + rng.choice("BDFGJ"))
        plants.append(("identifier", code, (), [("id-%02d.md" % i, "The registry code %s belongs to the %s crate."
                                                  % (code, rng.choice(words)))]))
        person = _name(rng, words) + "quist"
        plants.append(("name", person, (), [("name-%02d.md" % i, "%s keeps the %s ledger." % (person, rng.choice(words)))]))
        thing = "%sholm%02d" % (rng.choice(words), i)
        plants.append(("two_files", "%s depth and berth" % thing, (), [
            ("two-a-%02d.md" % i, "The %s depth is %d fathoms." % (thing, rng.randint(2, 40))),
            ("two-b-%02d.md" % i, "The %s berth is number %d." % (thing, rng.randint(2, 40)))]))
        vault = "%smere%02d" % (rng.choice(words), i)
        plants.append(("superseded", "%s opening hour" % vault, (), [
            ("old-%02d.md" % i, "The %s opening hour is %d, as written in the first notice." % (vault, 5 + i % 3)),
            ("new-%02d.md" % i, "The %s opening hour is %d, correcting the earlier notice." % (vault, 9 + i % 3))]))
        missing = "%sfen%02d" % (rng.choice(words), i)
        plants.append(("no_answer", "%s ledger owner of the %s" % (missing, rng.choice(words)), (), [
            ("noans-%02d.md" % i, "The %s ledger has no owner recorded anywhere." % missing)]))
        key = "%sgate%02d" % (rng.choice(words), i)
        plants.append(("filename", "%s key" % key, (), [("%s-key.md" % key, "This note holds a spare part list.")]))
        secret = "%sdrift%02d" % (rng.choice(words), i)
        plants.append(("label", "%s passphrase" % secret, ("keepers",), [
            ("sealed-%02d.md" % i, "The %s passphrase is kept by the keepers only." % secret)]))

    lines, needles, contents = [], [], {}

    def put(rel: str, data: bytes, status: str = hc.ELIGIBLE):
        path = corpus / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "xb") as handle:
            handle.write(data)
        contents[rel] = data
        lines.append({"path": rel, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                      "stage": "smoke", "status": status})

    used = 0
    for kind, question, asker, files in plants:
        places = []
        for number, (file_name, sentence) in enumerate(files):
            rel = "facts/%s/%s" % (kind, file_name)
            head = "# Note\n\n" + paragraph(rng, words, cum, 40) + "\n\n"
            text = head + sentence + "\n\n" + paragraph(rng, words, cum, 40) + "\n"
            data = text.encode("utf-8")
            put(rel, data)
            used += len(data)
            first_byte = len(head.encode("utf-8"))
            line = head.count("\n") + 1
            # The expected place of a superseded fact is the newer file alone.
            if not (kind == "superseded" and number == 0) and kind != "no_answer":
                places.append({"path": rel, "first_line": line, "last_line": line, "first_byte": first_byte,
                               "last_byte": first_byte + len(sentence.encode("utf-8")) - 1})
        needle = {"id": "%s-%d" % (kind, len(needles)), "kind": kind, "question": question, "places": places,
                  "stage": "smoke"}
        if asker:
            needle["asker"] = list(asker)
        needles.append(needle)

    # Negative controls: a file over the engine's per-file cap, and a binary file.
    if over_cap and total_bytes > 2 * ENGINE_FILE_CAP:
        chunk = (paragraph(rng, words, cum, 2000) + "\n").encode("utf-8")
        big = chunk * (ENGINE_FILE_CAP // len(chunk) + 1)
        put("controls/over-cap.txt", big, "over the file cap")
        used += len(big)
    put("controls/blob.bin", bytes(rng.getrandbits(8) for _ in range(4096)), "binary")
    used += 4096

    number = 0
    while used < total_bytes:
        size = rng.choice((1500, 3000, 6000, 12000, 30000, 60000))
        words_wanted = max(20, size // 7)
        body = paragraph(rng, words, cum, words_wanted)
        suffix = rng.choice((".md", ".md", ".txt"))
        head = "# %s\n\n" % rng.choice(words).capitalize() if suffix == ".md" else ""
        data = (head + body + "\n").encode("utf-8")
        if used + len(data) > total_bytes:
            data = data[:max(0, total_bytes - used)].rsplit(b"\n", 1)[0] + b"\n"
            if len(data) < 20:
                break
        put("track/d%02d/e%02d/note-%06d%s" % (number % 17, number % 5, number, suffix), data)
        used += len(data)
        number += 1

    manifest = out_dir / "manifest.jsonl"
    with open(manifest, "x", encoding="utf-8") as handle:
        header = {"generator_version": GENERATOR_VERSION, "seed": seed,
                  "track_shares": {"facts": "planted", "natural": "rest"}, "commit": commit}
        handle.write(json.dumps(header) + "\n")
        handle.write("".join(json.dumps(line) + "\n" for line in lines))
    needles_path = out_dir / "needles.jsonl"
    with open(needles_path, "x", encoding="utf-8") as handle:
        handle.write("".join(json.dumps(n) + "\n" for n in needles))
    return {"corpus": corpus, "manifest": manifest, "needles": needles_path, "bytes": used}
