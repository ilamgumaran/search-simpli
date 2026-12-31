# The reader harness

A research harness outside the engine for [HYP-10, the reader's ceiling](vision/research-track/hyp-10-the-readers-ceiling.md). That page is the specification: the arms, the prompts, the reader, the judge's rules and what may be concluded stand there and are not repeated here. The harness builds the **first try** only, on the cases of [D-LOCAL](local-context-score.md) marked `tuning`. **Its figures are a try of the harness and never a result.** The judge follows the registration's rules as mended by its section [Six mends, 27 December 2026](vision/research-track/hyp-10-the-readers-ceiling.md#six-mends-27-december-2026).

The code is in [`scripts/reader/`](../scripts/reader/), Python's standard library only. Its tests are `tests/test_reader_*.py`: no model and no engine; a stub server, and for the whole command a stub runtime and a stub `searchd`.

## Running the try from nothing

1. **The model and the runtime.** The files and digests that the registration's table of the reader names. The harness downloads nothing. **Unpack the runtime's archive** into a folder outside the checkout: `READER_SERVER` is the `llama-server` inside it.
2. **The engine,** built with **Zig 0.16.0** from the commit the registration names, in a folder of its own beside the checkout. Start in the checkout:

   ```sh
   REPO=$PWD
   mkdir ../reader-build && cd ../reader-build
   git -C "$REPO" archive -o "$PWD/engine.tar" e91b6b09fe8e3de54fd0773cf3e18f4be603c0e0
   mkdir engine && tar -xf engine.tar -C engine
   (cd engine/zig && zig build -Doptimize=ReleaseFast --cache-dir ../cache --global-cache-dir ../global-cache)
   ```

3. **The environment** (below), then in the same shell, still in `reader-build`:

   ```sh
   unset SEARCH_SIMPLI_LIBRARY_PATH
   python3 -B "$REPO/scripts/reader/reader_try.py" --searchd "$PWD/engine/zig/zig-out/bin/searchd" \
       --engine-commit e91b6b09fe8e3de54fd0773cf3e18f4be603c0e0
   ```

These leave nothing in the checkout.

**What it takes.** On an Apple M5 Pro with 48 GiB (macOS 26.6.2, shared with other work) a try with the model first registered took about two and a half minutes, the engine's build not counted, and left about 49 MB under `READER_ROOT`. Another machine will differ.

`--port` picks another loopback port than 18471. The harness starts the runtime and stops it after each pass. It stops it also when a run fails, and on `SIGINT`, `SIGTERM` and `SIGHUP`. **`SIGQUIT` and `SIGKILL` end the harness at once and leave the runtime running:** end it by hand. It refuses a port on which something already listens.

| Name | Means |
| --- | --- |
| `READER_MODEL` | The model file |
| `READER_SERVER` | The runtime's `llama-server` |
| `READER_SERVER_ARCHIVE` | The runtime's archive as downloaded. Optional; without it the archive's digest is not checked |
| `READER_ROOT` | A folder outside every repository. Everything the run writes goes into a new folder `try-<UTC time>` in it. The harness deletes nothing |

## What a run leaves

| In the run's folder | Holds |
| --- | --- |
| `ledger.jsonl` | One line for each call (pass, case, arm, digest and bytes of the prompt, tokens, seconds, why it stopped, the reply, the outcome), and lines for the try, the runtime's reported settings and the thrown-away question of each pass |
| `summary.md` | The tables, also printed |
| `checks.json` | The checks before anything counts, each with what failed; and, if something else stopped the run, the one line that says what. Written once the run's folder is made, unless the harness is interrupted by a signal |
| `folder`, `index`, `scorer` | The generated folder, its index, and the 58-case scorer's run on the tuning cases |
| `server-pass1.log`, `server-pass2.log` | The runtime's own output |

The ledger holds replies and local paths. It does not go into the repository.

## The checks before anything counts

A failed check ends the run with exit status 1, and no counted call is made after it. The numbers are those of the registration's list. Without `READER_SERVER_ARCHIVE` the line of check 1 reads `model: yes; archive: not checked`.

The run also ends with exit status 1, prints no figure and writes no summary if after a failed call the runtime no longer runs or no longer answers `/health`. Something that is missing or does not start (a file, the runtime) ends it with one line that begins `reader try stopped:`.

| Check | In the try |
| --- | --- |
| 1 | Digests of model and archive; the commit given is the page's. The page's commit and `searchd`'s digest are written down. C0's freeze does not exist |
| 2 | One slot, the context, the runtime's own chat form gives the page's tokens; the temperature as the runtime reports it with the thrown-away call of each pass |
| 3 | The two printed prompts and the thirteen examples |
| 4 | The marked lines read back, and the text that *right* hands over is theirs; the same cases complete at 6,000 bytes as the 58-case scorer finds on the same `searchd` |
| 5 | A made reply on the marked places is correct and supported |
| 6 | No prompt too long; no forbidden mark |
| 7 | The text that *today* hands over is that of the cited lines; no passage from a file the asker may not see |

## What each figure is

| Figure | Is |
| --- | --- |
| Outcomes | The registration's seven, for each arm and each of three groups of cases: the answer in a file the engine reads, only in one it cannot read, or nowhere |
| Correct and supported | What the registration's sentence counts. *No idle citation* is the strict reading |
| Answer without support | A correct, wrong or unclear answer, in a case with an answer, that cites no passage holding each fact |
| Idle citations | Cited numbers that hold no marked place or were not handed over |
| Passage bytes, prompt bytes | UTF-8 bytes of the passages' text, and of the whole prompt |
| Tokens, seconds | Tokens as the runtime reports them; seconds of the call as the harness times it. Seconds hang on the machine and on what else it runs |
| Replies that differ | Pairs of one case and arm whose reply is not the same bytes in the two passes |
| Forecast | The registration's calls of the counted run for each arm, times the mean seconds of a call in the try. A forecast |

## What the judge does not do

Named, and left as they are:

- `6 May` is not held in `4-6 May` or in `Sat,6 May`: a day directly after a hyphen or a comma is not read as the start of a date.
- `twenty` is held in `twenty-first`, and `sixty` in `sixty million`.
- `one hundred` is held in `one hundred and sixty`.

## What the harness cannot judge or see

- **The answers the rules call unclear.** A person reads those; the harness only counts them. In the try no person reads.
- **Whether a right answer is in other words** than the accepted forms. The rules call it wrong.
- **Whether a passage nobody marked also states the fact.** Such a citation counts as not supporting.
- **That the `llama-server` that runs is the archive's.** The archive's digest is checked, the unpacked files are not.
- **That `searchd` was built from the commit given.** The commit is what the caller says; the binary's digest is written down.
- **The counted run.** It needs the held-out set C0, the interval, the person's sheet and the verdict's order. None of these is built.
