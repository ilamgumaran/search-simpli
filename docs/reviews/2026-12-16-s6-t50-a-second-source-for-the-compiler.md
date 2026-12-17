# Review of S6-T50: a second source for the compiler (16 Dec 2026)

**MAY MERGE WITH FOLLOW-UPS.** The script does what rulings 2 to 5 say and fails closed in every failure state I could find. A wrong archive stops it before `tar`. A missing `sha256sum` stops it. pip cannot install any file except the one whose digest is pinned. Only the branch that ran sets the exported folder. Nothing in the script or the workflow needs to change before the merge. **Before the merge (already ruled, ruling 12):** read the probe's result for the step "Install pinned Zig 0.16.0" itself, not the job's overall result, and record it (R6). **May follow:** making the fallback visible without the log (R1), tightening two test assertions that four plants slipped through (R2, R3), checking the wheel's contents against the archive's (R4), and R5, R7 to R9.

**What was reviewed.** Branch `verify/S6-T50-review1` at the task head `67f5f946`, against `origin/main`.
- Read whole: the task file (rulings 1 to 12, the Report, Validation 1); `git diff origin/main...HEAD`; `scripts/ci_install_zig.sh`; `tests/test_ci_install_zig.py`; `tests/test_ci_install_zig_v1.py`; `.github/workflows/checks.yml`.
- Read in part: `.github/workflows/native-package.yml` lines 1 to 31; the probe commit `cf3df4aa` (`git show`, local ref only); section 2.3 and line 159 of `docs/tasks/REVIEW-PR21.md`.
- Written by the reviewer (Opus 5.5). `SCRATCH/` below is my scratch folder outside the repository.
- No network: nothing was downloaded, the real script never ran against the network, and nothing was read from GitHub.

## Item 1: the second source as a supply-chain decision

- **Can pip install anything else? No.** With `--require-hashes` every requirement must be pinned with `==` and carry a hash. pip refuses any downloaded or cached file whose sha256 is not in the list, so with one hash it installs at most that one file.
  - `--only-binary :all:` rules out an sdist, so no build backend is fetched or run.
  - `--no-deps` rules out any other package.
  - The requirements line is a constant in the script, written with `printf '%s\n'` to a quoted path. Nothing outside the script reaches it, so there is no injection.
  - An index address taken from the environment or `pip.conf` could change where pip looks, but not which bytes it accepts.
- **A runner with another platform: fails closed.** pip considers only wheels whose tags match the interpreter.
  - On another architecture, the compatible wheel's digest is not the pinned one, so pip stops with its hash-mismatch error (exit 1).
  - If no compatible wheel exists, `--only-binary` gives "no matching distribution" (exit 1).
  - Either way the script stops under `set -e`. The direct source is x86_64-only as well, and both jobs pin `ubuntu-24.04`.
- **Can whoever controls the direct address force the fallback? Yes, but it gains them little.**
  - Any curl failure sends the script to pip: a refused connection, a 404, a stall, or a TLS failure (exit 60) from someone in the path.
  - Serving altered bytes with exit 0 does not force the fallback. It fails the job, as it did before this task.
  - What forcing does gain: the attacker picks which of two pinned artifacts the job runs. That matters only if the wheel was already bad when its digest was read on 16 Dec. PyPI files cannot be replaced under the same name, so the pin is trust in the file as it was on that first reading.
- **Is it the same compiler? Not shown.** `zig version` tells only the version string apart.
  - A dev build would print `0.16.0-dev…` and be refused.
  - A rebuilt or altered 0.16.0 that prints `0.16.0` would pass. So would a changed `lib/std`: Zig compiles the standard library from the source shipped beside the binary, so the binary's digest alone would not cover it.
  - No step of the two Linux jobs compares compiled output bytes. My `git grep` of `tests/` and `scripts/` found none; the J2 native step compares rankings, and its byte-level differences are information only. The byte comparisons of natives are made on the Mac.
  - A different build would be noticed only if it changed behaviour that the suites test.
  - Indirect evidence: `docs/tasks/REVIEW-PR21.md` 2.3 found macOS and Android natives built with the PyPI `ziglang==0.16.0` on `macos-14` byte-identical to the Mac's. That covers another platform's wheel, not this one.
- **What is at stake.** These jobs ship nothing: released natives are built on the Mac. The two jobs hold a read-only token (`contents: read`) and use no secret. The worst a bad compiler here could do is give false CI verdicts, and run code on a throwaway runner.
- **Verdict.** On availability the jobs are **stronger**: a second, independent host. On integrity they are **slightly weaker**: every byte that runs is still pinned by a sha256 in the repository, but there are now two roots of trust. The second (a repackaging uploaded to the package index) was pinned on first reading and never checked against the first. For a job with a read-only token that ships nothing, I judge this an acceptable trade.
- **What would make it stronger.**
  - After the pip install, check `ziglang/zig` and a manifest of `ziglang/lib` against digests taken once from the verified archive. Today the wheel's contents are believed to be the archive's files unchanged; that is not shown here.
  - The second source would then be only a carrier, with trust rooted in the same digest as the first (R4).

## Findings

**R1. Only the log shows that the fallback was taken, and the orchestrator cannot read the log. A permanent breakage of the first source would stay green and unnoticed.** Seriousness: low (visibility). Follow-up.
- What I read: the script prints `ci_install_zig: source=…` to standard output only (line 28, line 33). The `checks.yml` comment at lines 28 to 31 says annotations are public where the log is not. Ruling 12 had to infer which source ran from step times.
- What it means: if the address moved for good (a 404 every time), both jobs would install from pip on every run and nobody would know. That changes which artifact the jobs trust without a decision being made.
- Asked: in the `else` branch, also print one workflow annotation, `echo "::warning title=Zig second source::curl exit $curl_status; installed from the package index"`. The stdout line of ruling 5 stays.

**R2. The pip assertions check by substring, so a second accepted wheel hash and an extra package index both pass both test files.** Seriousness: low (test gap on the one property that guards the second source). Follow-up.
- What I ran: plants (b) and (b2) below; each passed all 13 tests.
- Why: `assertIn(f"pip-requirements: {REQUIREMENT}", calls)` still matches when a second `--hash=` follows the pinned one. The flag checks (`--require-hashes`, `--only-binary :all:`, `--no-deps`) are `assertIn` on the whole call log, so extra arguments pass.
- Asked: assert that the requirements file equals `REQUIREMENT + "\n"` exactly, and that pip's argument list equals the expected list.

**R3. No test covers a missing `sha256sum`. A plant that falls back to pip when it exits 127, and one that skips the check when it exits 127, both pass both files.** Seriousness: low. GitHub's Ubuntu runner always has coreutils, and the real script fails closed. Follow-up.
- What I ran: plants (a1) and (a2) below. I also ran one reviewer case (the `sha256sum` stand-in exits 127; the script must exit non-zero, call neither `tar` nor `python3`, and export nothing). It passes on the real script and fails on both plants.
- Confirmed by hand with `/bin/bash` 3.2: under `set -euo pipefail`, a pipeline into a command that exits 1, and one into a missing command (exit 127), each stop the script before the next line.
- Asked: add that case.

**R4. The wheel is trusted on its own digest, not on its contents being the archive's.** Seriousness: low to medium (supply chain). The impact is bounded by what is at stake (item 1). Follow-up: see "What would make it stronger".

**R5. Ruling 12 says the first source was used because the step took 51 and 50 seconds. That is not shown.** Seriousness: low (the record). Follow-up: reword it, or let R1's annotation settle it.
- curl gives up after up to about six minutes only on a stall: exit 28.
- A 404 (exit 22, not retried), a refused connection or a failed DNS lookup ends in seconds. pip then fetches a wheel of about 50 MB from a CDN, which can also fit in 50 seconds.
- The conclusion is likely right, but the step's duration cannot tell the two sources apart.

**R6. The probe (`task/S6-T50-probe`, `cf3df4aa`) is a sound proof of the fallback's success path, read the right way.** Seriousness: none, if read as follows. Before merge (already ruled, ruling 12).
- What it is: one commit on `605a6bc9` that changes only `archive_url` to a file that does not exist. The script at the head `67f5f946` is byte-identical to the one at `605a6bc9` (`git diff 605a6bc9 67f5f946 --stat` lists only the task file and the v1 test).
- A green step proves pip ran, without the log. The direct source cannot pass: a 404 makes curl exit 22, and a "soft 404" page served with status 200 would fail the sha256 and turn the step red.
- What a green "Install pinned Zig 0.16.0" step shows on the real `ubuntu-24.04` runner with setup-python's 3.11:
  - pip found a wheel matching the pinned digest, so the digest is right for this platform and the index serves it.
  - The `--target …/ziglang/zig` layout is right.
  - `zig version` prints `0.16.0`.
- What the later steps show, if green: the engine tests, the ABI tests, the release build, the J2 gate and the Python suites pass with the wheel's compiler.
- What it does not show:
  - The stall path (exit 28 after up to about six minutes) and whether the job then still fits in 30 minutes (R7).
  - The index being down too.
  - Byte identity with the archive's compiler.
- Read the Zig step's own result, and its duration for R7's budget. Do not read the run's overall colour.
- For any future probe: built on `67f5f946`, the v1 test `test_curl_flags_and_limits_are_exactly_todays` asserts the address. It would turn the `checks` job and the Python steps of both Linux jobs red for that reason alone. `cf3df4aa` is built on `605a6bc9`, which does not have that file, so this probe is not affected.

**R7. Time: the fallback can start only after curl's worst case of about 364 seconds, and pip has no overall time limit.** Seriousness: low (information; ruling 8 rules out timeout changes). Follow-up: compare the jobs' current durations with the 30-minute limit.
- The worst case is one attempt of 180 s, a 2 s delay, and a second attempt started before `--retry-max-time 240`, which runs to about 362 s. No third attempt starts.
- pip limits each socket read (15 s) and retries five times, but sets no total limit. A trickle like the one seen on 16 Dec (about 55 KB/s for about 50 MB) would take about 15 minutes.
- The step has no `timeout-minutes` of its own, so the job's 30 minutes is the bound. `native-linux` needed 17 to 20 minutes before S6-T40 raised that limit, so a stalled first source plus a slow pip could get the job cancelled at its limit. A cancellation is a clear failure, not a silent one.

**R8. `native-package.yml` line 27 installs `ziglang==0.16.0` with no hash and no `--only-binary`.** Seriousness: low (that job's output is a cross-check only, per REVIEW-PR21). Follow-up: a separate task to pin it the same way.
- `git grep -n "ziglang.org\|zig-x86_64-linux"` (and `ziglang==`) finds no other installer. The other hits are prose: `README.md`, `CONTRIBUTING.md` and `EXPERIMENTS.md`, plus the tests and the task file.
- Leaving `native-package.yml` alone is right by rulings 1 and 8. But it is now the weaker of the repository's two Zig installers.

**R9. Small accuracy points.** Seriousness: info. Follow-up, or none.
- (a) The builder's test docstring says `zig` is among the stand-ins "first on PATH". In fact the `tar` and `python3` stand-ins write it into `RUNNER_TEMP`.
- (b) `test "$("$zig_dir/zig" version)" = "0.16.0"` ignores zig's exit status: a binary that prints `0.16.0` and exits non-zero passes. The old step did the same.
- (c) V5's line counts are already recorded by ruling 11.

**The test files (item 3).**
- `python3 -m unittest tests.test_ci_install_zig tests.test_ci_install_zig_v1 -v`: `Ran 13 tests`, `OK`.
- `python3 -m unittest discover -s tests -p 'test_ci_install_zig*' -v`: `Ran 13 tests`, `OK`. Each test ran once (7 under `InstallZigTests`, 6 under `Cases`).
- Python here is 3.9.6, not 3.11.
- The subclass pattern is sound:
  - `InstallZigV1Tests` has every inherited `test_*` set to `None`. The loader keeps only callable attributes, so it yields an empty suite.
  - The base class is reached only as `base.InstallZigTests`, a module attribute, so the v1 module does not collect it.
  - Under `discover -s tests` the builder's module is imported twice, as `test_ci_install_zig` and as `tests.test_ci_install_zig` (`tests/` has no `__init__.py`). Only the first is collected.
  - The `import tests.…` needs the repository root on `sys.path`. That holds for `python3 -m unittest` started there, as in all three CI steps. From another working folder it would be an ImportError: loud, not silent.
  - Nothing in unittest's discovery differs between 3.9 and 3.11 for this; I did not run 3.11.

**The workflow (item 4).**
- `git diff origin/main...HEAD -- .github/workflows/checks.yml` shows exactly two hunks. Each replaces the 17-line `run: |` block with `run: bash scripts/ci_install_zig.sh`, and the step keeps its name and `shell: bash`.
- The order in both jobs is checkout, Set up Python (3.11, which provides `python3 -m pip` before the script runs), the script, then every step that uses `zig`.
- `native-package.yml` is untouched (`git diff --stat` empty).
- The script is mode 100644 and is called with `bash`, which works. The step's own bash (`-eo pipefail`) fails when the child fails.

**The script (item 2), states checked.**
- `curl … || curl_status=$?` swallows only curl's own exit status. `$?` there is curl's, and `set -e` does not apply to the left side of `||`.
- Any curl failure counts, not only network ones: 2 (a bad option after a future edit), 23 (write error) and 127 (no curl) also go to pip. With the pin that is safe, but a typo in curl's flags would make pip the permanent source unseen (R1).
- A sha256 mismatch exits non-zero under `pipefail` before `tar`.
- Both folders can never be exported: `zig_dir` is set only in the branch that ran, and a fresh runner's `RUNNER_TEMP` holds neither folder.
- A partial archive from a failed curl is never read (v1 covers this).
- If the index is down too, pip exits non-zero after its retries, and the job fails right after the `source=pip (curl exit N)` line.

## Plants

Copies of the script in `SCRATCH/s6t50r/v2/` (new files). Both test files were pointed at each copy by setting `tests.test_ci_install_zig.SCRIPT` in a runner (`SCRATCH/s6t50r/run_plants_v2.py`), so no extra worktree was needed. All 13 tests ran each time. The first try at plant (a) also moved the `source=direct` line after the check, and it was caught only for that reason. I rewrote it (a1) without that side effect.

| Plant | Builder's file + v1 (13 tests) | Reviewer case (sha256sum exits 127) |
| --- | --- | --- |
| original script | 13 pass | pass (fails closed) |
| (a1) fallback to pip when `sha256sum` exits 127 | **ESCAPED** | caught |
| (a2) check skipped when `sha256sum` exits 127 (`… \|\| [ "$?" -eq 127 ]`) | **ESCAPED** | caught |
| (b) a second `--hash=sha256:000…0` on the wheel's line | **ESCAPED** | n/a (passes) |
| (b2) `--extra-index-url https://packages.example.invalid/simple` on pip's line | **ESCAPED** | n/a (passes) |

(b) is the one I judged most likely to slip through: it widens the only pin the second source has.

## Checks (item 6)

- `python3 -I scripts/check_no_home_paths.py`: no output, exit 0.
- `python3 -I scripts/check_requirements.py`: `Requirements register OK: consistent across register, specification, use-cases, contracts, and capability specs.`
- `python3 -I scripts/check_layers.py`: "check_layers: OK (50 files in layers, 3 module roots, 6 allowed interface imports; 87 files hold 786 tests, each run by a step of `zig build test`; the public core API `api`: 116 names in 26 namespaces)".
- `bash -n scripts/ci_install_zig.sh`: exit 0. `shellcheck`: not installed.
- `git diff --check origin/main...HEAD`: no output, exit 0.
- `git log origin/main..HEAD --format=%B`: four commits (`d65fe5bd`, `605a6bc9`, `fae7e81d`, `67f5f946`), each with exactly one `Co-Authored-By:` line, no `Claude-Session`.

## Could not do

- Read the real wheel, its digest or its contents. Compare its `zig` with the archive's.
- Run on Linux, Python 3.11, GNU `sha256sum` or real pip.
- Read any GitHub run, including the probe's.
- Run `shellcheck`.

## Doubts

- That `9fcda73f…342b` is the x86_64 Linux wheel's digest rests only on the orchestrator's reading of the index. A wrong digest fails closed, and the probe settles it.
- That the `ziglang` wheel repackages the archive's files unchanged is general knowledge, not shown here. R4 is how to show it.
- R7's worst-case times are from curl's and pip's documented behaviour, not measured.
