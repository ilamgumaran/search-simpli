"""S6-T28 Part 2, ruling P9: the engine's records of the judged folder, for `which_files_questions.py --score`.

Usage: python3 -I engine_records.py <searchd> <work-dir> <records.jsonl>

Writes the judged folder (`gen_text_search_corpus.write_corpus`) to <work-dir>/folder, indexes it with
`searchd index` (a walk), asks `profile` of every listed file over one `searchd serve` process and writes one
record per line, in list order, to <records.jsonl>. The scorer reads `path` and the stored fields. Prints the
counts. All content is invented."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts"))

import gen_text_search_corpus  # noqa: E402


def main(argv: list[str]) -> int:
    searchd, work, out = argv[1], Path(argv[2]), Path(argv[3])
    folder, index = work / "folder", work / "index"
    corpus = gen_text_search_corpus.write_corpus(folder)
    subprocess.run([searchd, "index", str(folder), "--out", str(index)], check=True, capture_output=True)
    listed = json.loads(subprocess.run([searchd, "list-files", str(index), "--json", "--page-size", "1000"],
                                       check=True, capture_output=True, text=True).stdout)["files"]
    body = "".join(json.dumps({"jsonrpc": "2.0", "id": k, "method": "profile",
                               "params": {"root_id": f["root_id"], "path": f["path"]}}) + "\n"
                   for k, f in enumerate(listed))
    answers = subprocess.run([searchd, "serve", str(index)], input=body, check=True, capture_output=True,
                             text=True).stdout.splitlines()
    records = [json.loads(line)["result"]["profile"] for line in answers]
    with out.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"{len(corpus)} files written, {len(listed)} listed, {sum(r is not None for r in records)} profiled")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
