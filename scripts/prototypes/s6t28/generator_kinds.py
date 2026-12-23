#!/usr/bin/env python3
"""S6-T28 Part 1: the kind of every file of the judged folder, as the generator wrote it.

`scripts/gen_text_search_corpus.py` has no field that names a file's kind: it knows the kind by construction (which
function wrote the file, and for the 93 planted files, what the text is). This script writes that knowledge down,
once, before the decision list of `profile_v1.py` is run, so the agreement of ruling 10 is measured against labels
fixed in advance (`docs/decisions/0007-a-profile-per-file.md`, section 3).

* Filler files: the kind of the generator function that wrote them (`FILLERS` below, one pattern per function).
* Planted files: read one by one and labelled by the definitions below (`PLANTED`), each with its reason.

Definitions used for the labels (a person's reading, not the decision list):

  markdown    written in Markdown (a .md file whose text is a Markdown document)
  table       rows of delimited fields (a CSV or TSV, or a Markdown file that is a pipe table under a title)
  structured  data in a format with a grammar: JSON, YAML, TOML, XML
  log         entries that each start with a date, a time or a level, one per line or record
  source      program text: code, a build file, a style sheet, a web page's markup
  list        one item per line, items being words or short phrases rather than sentences
  prose       sentences (a one-line note, a comma list written as one sentence, sentences one per line)
  other-text  none of these

Usage: python3 -I scripts/prototypes/s6t28/generator_kinds.py OUT_JSON
"""

from __future__ import annotations

import fnmatch
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import gen_text_search_corpus as generator  # noqa: E402

# One pattern per filler function of the generator (`build_corpus`), with that function's kind.
FILLERS = [
    ("journal/*.md", "markdown", "journal_files: a dated Markdown heading and sentences"),
    ("home/lists/shopping-2026-w*.txt", "list", "shopping_lists: one item per line"),
    ("toolshare/meetings/2026-*-committee.md", "markdown", "meetings: Markdown headings and bullets"),
    ("toolshare/logs/server-2026-*.log", "log", "server_logs: a timestamp and a level per line"),
    ("toolshare/logs/desk-2026-*.txt", "log", "server_logs (desk): one dated record per line under a title"),
    ("home/recipes/*.md", "markdown", "recipes: Markdown headings, bullets and numbered steps"),
    ("school/spelling/week-*.txt", "list", "spelling: a title, then one word per line"),
    ("inbox/note-*.txt", "prose", "one_liners: one sentence"),
    ("home/garden/garden-diary-2025.txt", "log", "garden_diary: one dated entry a day, its details indented"),
    ("toolshare/data/inventory.yaml", "structured", "inventory: YAML"),
    ("toolshare/data/loans-2026.csv", "table", "inventory: CSV with a header"),
    ("school/reading-log.txt", "log", "reading_log: one dated record per line under a title"),
    ("toolshare/docs/handbook.md", "markdown", "handbook: Markdown sections"),
    ("home/house/smart-plugs.json", "structured", "smart_plugs: JSON"),
    ("toolshare/data/loans-summary.json", "structured", "loans_summary: JSON"),
    ("archive/shopping-2026-w01-copy.txt", "list", "near copy of a shopping list"),
]

# Planted files: every one read; the reason says what decided the label.
PLANTED = {
    "home/TODO": ("list", "three '- ' items, no sentences"),
    "home/car/tyres-receipt.txt": ("prose", "one sentence"),
    "home/contacts.tsv": ("table", "TSV with a header"),
    "home/health/dentist.txt": ("prose", "sentences on one line"),
    "home/house/wifi-router.txt": ("prose", "sentences on one line"),
    "home/lists/bee-supplies.txt": ("prose", "a comma list written as one sentence on one line"),
    "home/lists/camping-packing.txt": ("list", "one item per line"),
    "home/lists/christmas-presents.txt": ("list", "one 'name: item' per line"),
    "home/lists/cornwall-packing.txt": ("prose", "a comma list written as one sentence on one line"),
    "home/lists/garage-clearout.txt": ("prose", "a comma list written as one sentence on one line"),
    "home/lists/pickle-shopping.txt": ("prose", "a comma list written as one sentence on one line"),
    "home/lists/useful-numbers.txt": ("list", "a title, then one name and number per line"),
    "home/money/bank-notes.tsv": ("table", "TSV with a header"),
    "home/money/budget-2026.csv": ("table", "CSV with a header"),
    "home/money/electricity-bill-sept.txt": ("prose", "sentences on one line"),
    "home/money/house-costs-2026.csv": ("table", "CSV with a header"),
    "home/money/orders.md": ("table", "a Markdown title over a pipe table: 6 of its 7 lines are table rows"),
    "home/notes/baking-log.txt": ("prose", "a sentence per line, no dates"),
    "home/trips/directions-to-gull-cottage.txt": ("prose", "sentences, one per line"),
    "inbox/NOTES": ("prose", "sentences, one per line"),
    "inbox/boiler-service-2026-03-14.txt": ("prose", "sentences on one line"),
    "inbox/passport-renewal-checklist.txt": ("prose", "sentences on one line"),
    "paati/தீபாவளி-பட்டியல்.txt":
        ("list", "one Tamil item per line"),
    "school/clubs-autumn.md": ("table", "a Markdown title over a pipe table: 6 of its 7 lines are table rows"),
    "toolshare/Makefile": ("source", "a Makefile"),
    "toolshare/README": ("prose", "a title and two sentences"),
    "toolshare/config/server.yaml": ("structured", "YAML"),
    "toolshare/data/volunteer-rota.csv": ("table", "CSV with a header"),
    "toolshare/pyproject.toml": ("structured", "TOML"),
    "toolshare/scripts/backup.sh": ("source", "a shell script"),
    "toolshare/site/app.js": ("source", "JavaScript"),
    "toolshare/site/index.html": ("source", "a web page's markup"),
    "toolshare/site/join.html": ("source", "a web page's markup"),
    "toolshare/site/sitemap.xml": ("structured", "XML"),
    "toolshare/site/styles.css": ("source", "a style sheet"),
    "toolshare/src/app.py": ("source", "Python"),
    "toolshare/src/models.py": ("source", "Python"),
    "toolshare/src/reminders.py": ("source", "Python"),
}


def labels() -> dict[str, dict[str, str]]:
    corpus = generator.build_corpus()
    out: dict[str, dict[str, str]] = {}
    for path in corpus:
        if path in generator.PLANTED:
            if path in PLANTED:
                kind, reason = PLANTED[path]
            elif path.endswith(".md"):
                kind, reason = "markdown", "a planted Markdown document (read)"
            else:
                raise SystemExit(f"planted file without a label: {path}")
            out[path] = {"kind": kind, "source": "planted", "reason": reason}
            continue
        matches = [(kind, reason) for pattern, kind, reason in FILLERS if fnmatch.fnmatchcase(path, pattern)]
        if len(matches) != 1:
            raise SystemExit(f"filler file matched {len(matches)} patterns: {path}")
        out[path] = {"kind": matches[0][0], "source": "filler", "reason": matches[0][1]}
    for path in PLANTED:
        if path not in corpus:
            raise SystemExit(f"labelled file not in the folder: {path}")
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__.split("Usage:")[1].strip(), file=sys.stderr)
        return 2
    corpus = generator.build_corpus()
    table = labels()
    counts: dict[str, int] = {}
    for item in table.values():
        counts[item["kind"]] = counts.get(item["kind"], 0) + 1
    document = {
        "corpus_sha256": generator.corpus_digest(corpus),
        "files": len(table),
        "counts": dict(sorted(counts.items())),
        "labels": table,
    }
    Path(argv[0]).write_text(json.dumps(document, indent=1, ensure_ascii=False, sort_keys=False) + "\n", encoding="utf-8")
    print(f"{len(table)} files labelled: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
