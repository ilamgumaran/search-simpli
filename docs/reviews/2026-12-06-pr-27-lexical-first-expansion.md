# Review of pull request #27: lexical-first query expansion and a compact local rewrite lookup (6 Dec 2026)

**What was reviewed.** Commit `dad88b70` (branch `review/lexical-first-expansion`), one commit on
`main` at `5e3a84c2`: `zig/src/core/query_expansion.zig` (new, 174 lines), `zig/src/core/core.zig`
(+33), `zig/src/interfaces/cli.zig` (+220), `zig/src/interfaces/main.zig` (+1),
`scripts/check_layers.py` (+1), `docs/layers.md`, `tests/test_query_expansion.py` (new, 167),
[docs/proposals/lexical-first-expansion.md](https://github.com/ilamgumaran/search-simpli/blob/dad88b7081c2273f48e5ed733d757d123332a50f/docs/proposals/lexical-first-expansion.md) (new). `main` was
`cd4ff29d` when the review started and is `edd722e2` now (S7-T1: fixtures, scripts, tests and
documents; no engine code). Reviewed on macOS arm64 with Zig 0.16.0 and Python 3.9, in a worktree of
the head, with `SEARCH_SIMPLI_LIBRARY_PATH` unset. Written by an independent reviewer agent (Opus 5.5)
at the maintainer's request. The author is another agent; nothing here was fixed in the pull request.

## Result: do not merge (as it stands)

The code is careful: every caller-supplied size is bounded, the vector arithmetic cannot overflow, the
default search path is unchanged (the 181-question score is identical to `main`'s), and the three
natives rebuild **byte-identical**, so the native gate is only a re-stamp. It still cannot merge:

1. **The suite is red in four tests, not one.** Three tests of `tests/test_check_layers.py` pin the
   public core API at 116 names in 26 namespaces; the pull request makes it 130 in 27 and did not
   update them or `docs/core-api.md` (Q1). GitHub's `checks` failed in all three Python steps.
2. **It is a new capability built before the process allows code** (Q2): a new command and 14 new
   public core names, with no capability document, register entry or maintainer approval. The
   repository's precedents for a new command (CAP-20 `search`, CAP-25 `scan`) went through it.
3. **Nothing shows it makes search better, and the one measurement this review could make shows the
   opposite on this repository's own set** (Q3): on the 181 questions `expand` with nothing to expand
   loses 24 / 34 file@1 and 32 / 27 complete answers against `evidence`, and its strict first pass fills
   all ten slots on 154 of 181 typed questions, so the expansion is never consulted; for the `synonym`
   kind, the case expansion exists for, it is never consulted on 10 of 10 typed and 9 of 10 query forms.

The prototype is worth keeping as a proposal (it is a sound shape for a host-supplied rewrite seam), and
the list at the end says what would make it mergeable.

## What was run

| Command (from the worktree root unless named) | Outcome on macOS arm64 |
| --- | --- |
| `cd zig && zig build` | exit 0 (the usual "SS_ANDROID_NDK is not set" line) |
| `cd zig && zig build -Doptimize=ReleaseFast --prefix <scratch>/release` | exit 0, `searchd` 2,422,648 B |
| `python3 -I scripts/check_test_counts.py --run` | OK: 6 steps, 682 tests; core 319 (319 pass), operations 9, interfaces 25, tests 319 (310 pass, 9 skip), fastmem 6, profile 4 |
| `python3 -I scripts/check_test_counts.py --run -- -Doptimize=ReleaseFast` | OK: the same counts, every step |
| `python3 -I scripts/check_layers.py` | OK: 50 files in layers, 84 files hold 682 tests; the public core API `api`: **130 names in 27 namespaces** (`main`: 116 in 26) |
| `python3 -I scripts/check_layers.py --list-tests`, against `main`'s | core 317 → 319; one new row, `core/query_expansion.zig` 2 tests, step core: the two new tests are listed and run |
| `python3 -I scripts/check_requirements.py` | OK, exit 0 |
| `python3 -I scripts/check_no_home_paths.py` | exit 0, no output |
| `git grep -nP ' +$' -- '*.md' '*.py'` | no match |
| `zig test src/core/query_expansion.zig` (in `zig/`) | `All 2 tests passed.` |
| `SEARCHD_BINARY=<ReleaseFast searchd> python3 -m unittest discover -s tests -p test_query_expansion.py -v` | 10 tests, OK |
| The release job's suite: `SEARCHD_BINARY=<ReleaseFast searchd> python3 scripts/ci_unittest.py -- python3 -m unittest discover -s tests -v` | **729 tests, FAILED (failures=4)**, listed below |
| The same three `test_check_layers` tests on `main` (`python3 -m unittest tests.test_check_layers`) | 136 tests, OK |

The four failures:

- `test_check_layers.CoreApiTests.test_the_repository_s_api`: `(27, 130) != (26, 116)` (`tests/test_check_layers.py:1153`);
- `test_check_layers.OneShotQueryTests.test_main_prints_the_api_s_size`: expects "116 names in 26 namespaces" (`:1193`);
- `test_check_layers.OneShotQueryTests.test_main_prints_the_size_of_an_api_with_one_name_more`: expects 117 in 26 (`:1209`);
- `test_native_freshness.NativeFreshnessTest.test_prebuilt_libraries_match_zig_source`: stamp `4c0476ce…` against source `e1a06fba…` (the one the description predicts).

**GitHub's checks on the head** (unauthenticated API, six requests). Workflow `checks`, run
47712766119 (`pull_request`, head `dad88b70`): completed, **failure**. Jobs: `checks` failure (step
"Python behavioral tests (dependency-free base)"), `native-linux` failure ("Python behavioral tests with
native CLI"), `native-linux-release` failure ("Python behavioral tests against the ReleaseFast
searchd"), `unicode-13-goldens` success. The `checks` job's annotations name exactly the four tests
above. Workflow `native-package`, run 47712766209: completed, **cancelled**, job `package` with no step
run. The Zig engine steps of both Linux jobs did not fail.

## Plants (each undone with `git checkout -- <the planted file>`; `git status --short` empty after each)

Each plant was checked by `zig test src/core/query_expansion.zig`, a Debug `searchd` build, and the ten
Python tests against it (`<scratch>/plant_check.sh`).

| # | Fault planted | File | Zig tests (2) | Python tests (10) |
| --- | --- | --- | --- | --- |
| 3b | exact and token rules ignore the intent (`matchesIntent` always true) | `cli.zig` | pass | **NONE** |
| 3c | the CLI packs rows of every intent (masked by `nearest`'s own filter) | `cli.zig` | pass | **NONE** (expected: defence in depth) |
| 5b | protected passages visible on the original-token pass only | `query_expansion.zig` | pass | **NONE** |
| 6 | the budget charged wrongly: five alternatives | `query_expansion.zig` | pass | **NONE** |
| 7b | a stale string as the content of original hits | `cli.zig` | pass | **NONE** |
| 8 | an unbounded rule count (the 2,048-row check removed) | `cli.zig` | pass | **NONE** |
| 9 | the word-form pass removed | `query_expansion.zig` | pass | **NONE** |
| 10 | the first pass not strict (fold and fuzzy left on) | `query_expansion.zig` | pass | **NONE** |
| 1 | alternates searched before the original | `query_expansion.zig` | pass | 1 fails: `test_original_first_…` |
| 2 | token rewrites not de-duplicated before the four-slot budget | `cli.zig` | pass | 1 fails: `test_duplicate_token_rules_…` |
| 2c | chunks not de-duplicated across passes | `query_expansion.zig` | pass | 1 fails: `test_original_first_…` |
| 3a | `nearest` ignores the intent partition | `query_expansion.zig` | 1 fails (intent test) | pass |
| 4 | `quantize` accepts a vector of the wrong length | `query_expansion.zig` | 1 fails (bounds test) | 1 fails: `test_invalid_vector_…` (`[1]`) |
| 5 | protected passages visible on every pass (label granted) | `cli.zig` | pass | 1 fails: `test_label_protected_…` |
| 7 | a stale string as the content of non-original hits | `cli.zig` | pass | 1 fails: `test_original_first_…` |
| 11 | near-ties no longer abstain (margin ignored) | `query_expansion.zig` | 1 fails (intent test) | pass |

Eight of sixteen plants fail no test (seven of them real gaps; 3c is masked by design). Every plant
that is caught is caught by one test only.

## The natives

`python3 -I bindings/dart/search_simpli/tool/source_digest.py` gives
`e1a06fba7425ba110e79146a415c15d739a4801f01c516442044b8f4417a2194`; `native/SOURCE-SHA256` holds
`4c0476ce098abb03be9e5ee08485e290ec4b0c708133748f316ae05126421a61` (also `main`'s source digest): the
stamp no longer matches. `SS_ANDROID_NDK=<NDK 28.2.13676358> tool/build_native.sh` (exit 0) rebuilt
all three from the head, and each is `cmp`-identical to the committed file:

| Platform | Rebuilt | Committed |
| --- | --- | --- |
| macOS arm64 `libsearch_simpli.dylib` (2,012,824 B) | identical | identical |
| Android arm64 `libsearch_simpli.so` (2,042,152 B) and the example's `jniLibs` copy | identical | identical |
| iOS arm64 `search_simpli.framework/search_simpli` (1,989,984 B) and `Info.plist` | identical | identical |

After the build `git status --short` showed only `native/SOURCE-SHA256` modified; it was restored with
`git checkout -- bindings/dart/search_simpli/native bindings/dart/search_simpli/example` and the tree
was clean. The new core file is reached only from `cli.zig` (`runExpand`); `core.zig` names it inside
`api` (aliases, no code) and in its `comptime` block under `builtin.is_test`; nothing in `abi.zig`,
`rpc.zig`, `mcp.zig` or `ops/` references it, so the library compiles none of it. **The gate reduces to
a re-stamp** (precedent: S6-T25, whose `cli.zig` change rebuilt `cmp`-identical natives): write
`e1a06fba…` to `native/SOURCE-SHA256` from the merged source, last. No timing gate for the library,
no Dart version or CHANGELOG change (S6-T29's requirements apply when the bytes change; they do not).

## Findings

**Q1 (High), before a merge: the suite fails three tests the description does not mention, and the
public API's document is not updated.** The description predicts one failure (native freshness). The
release-mode suite fails four (above); GitHub's `checks` failed in all three Python steps, including the
dependency-free `checks` job, which no native rebuild can turn green. `docs/core-api.md:73` still says
"116 names in 26 namespaces" and its table has no `query_expansion` row; the document's own rule,
"Adding a name", step 4 (`docs/core-api.md:215` onward), says to add the name to the table and run the
checker and tests. **Change:** add `query_expansion` (with the names actually used, see Q4) to
`docs/core-api.md`'s table and count, update the three expectations in `tests/test_check_layers.py`
(lines 1153, 1193, 1209) to the new size, and correct the description to the failures it really has.

**Q2 (High), before a merge: a new capability built before the capability process allows code.**
`CONTRIBUTING.md`, "How to propose a change": "**A new capability** (a new contract field, index format
or C ABI function) starts as an issue or a capability document, not as code"; "When a change needs a
capability document": "A change that adds a capability or changes a promise to callers needs its
capability document **before** code: … a new interface." `docs/capability-process.md`, step 7: "Only
after the maintainer approval gate (6b)", and "When to short-circuit": "if it introduces new observable
behavior, a new requirement, or a new contract, run the process." `searchd expand` is new observable
behaviour with a new output shape, and adds 14 names to the public core API. The two earlier new
commands each have one: CAP-20 / FR-26 (`search`) and CAP-25 / FR-37 (`scan`)
(`docs/requirements/README.md`). There is no CAP, FR, use case, conflict check or approval for
`expand`; `check_requirements.py` passes only because nothing was registered. The current plan says the
same of its own work: "Everything from S7-T5 on does [add observable behaviour], and is not built before
the maintainer has approved its gate" (plan of 6 Dec, after the S7 table). The proposal says of itself
"This proposal is not approval to ship" (line 3), which is right, and is why the code cannot merge to
`main` as a "prototype": `main` is what ships. **Change:** keep the branch (or move the code to a
`hold/` branch) and bring the proposal through steps 1 to 6b: a use case with a negative question, a
CAP with FRs, a conflict check against INV (citations, pre-rank authorization, earned complexity),
CAP-21 (semantics), D6 (the parked semantic cache: a vector-keyed rewrite table is a relative) and
S7-T5 (which owns "navigation labelled apart from evidence", a choice `expand` makes on its own), a
decidable gate (Q3), and the maintainer's approval.

**Q3 (Medium), before a merge: nothing measures `expand`; the floor it returns is worse than
`evidence` on the 181 questions, and its first pass leaves no room for expansion on most of them.**
The plan's rule is "Benchmark before building", "better" being no loss on the 181 and, once frozen, a
gain on the 58 (S7-T1, now merged). The proposal claims no gain and says honestly that the comparison is
to be done "before shipping" (its last section). This review ran it once:

- Default path unchanged: `scripts/text_search_score.py` on the head's ReleaseFast `searchd` and on
  `main`'s gives JSON identical in every key but `searchd_sha256`, and the totals equal the last
  committed ones (`docs/text-search-score.md`, after H2): `both` file@1 97 / 130, file@10 138 / 155,
  complete 109 / 127; `content` file@1 97 / 130, file@10 138 / 154, complete 120 / 137, complete within
  4,096 bytes 94 / 102 (typed / query).
- `expand` itself, with no alternates, rules or vectors (the index surface's `evidence … --search-field
  content --top-k 10` answered by `expand … --top-k 10` through a scratch shim, `--fields content`):
  file@1 97 / 130 → **73 / 96**, file@10 138 / 154 → **111 / 128**, complete 120 / 137 → **88 / 110**,
  complete within 4,096 bytes 94 / 102 → **42 / 76**. The losses are concentrated where the title
  channel or word forms answered: `filename` file@10 10 / 12 → 1 / 1, `where-is-it` 4 / 8 → 1 / 2,
  `word-form` file@1 12 / 11 → 7 / 10.
- The strict original pass alone fills all ten slots on **154 of 181** typed questions and 79 of 181
  query forms; for `synonym`, 10 of 10 typed and 9 of 10 query forms. On those, rules, vectors and the
  caller's alternates are never consulted. The proposal names this ("does not expand if original
  lexical hits fill top-k, including broad partial-token matches"); the numbers show it is the common
  case, not an edge.

**Change:** before any merge, the smallest honest measurement is (a) the run above, recorded, with the
decision whether `expand`'s first pass may differ from `evidence` at all (dropping the title channel is
S7-T5's question); (b) the same on the 58 S7-T1 cases; (c) a run with alternates from a source fixed
before scoring and not tuned on either set (for example a rule table written from the corpus' own
vocabulary by someone who has not seen the questions), reported per kind with every question that got
worse. No loss on the 181 and a gain on the held-out part, by thresholds set in the capability's gate.

**Q4 (Medium), before a merge: the work sits in an interface, outside operations, and the API carries
a name nothing uses.** `docs/core-api.md`, "Adding a name", step 1: "An interface that needs a core
name for a request's work usually needs an operation instead." `runExpand` (`cli.zig:2128`) runs the
passes, reads and validates the rule table and does the vector lookup in `cli.zig`; so `expand` is
reachable from the command line only, not from `serve`, `mcp`, RPC, the C ABI or Dart, and a later
surface would have to copy it. `api.query_expansion.Fallback` is used by no file of `ops/` or
`interfaces/` (the CLI passes an anonymous struct), against the rule "the API publishes what was used".
**Change:** if the capability is approved, put the pass logic and the table handling behind one
operation (`ops/`), publish only the names it needs, and drop `Fallback` from `api` (or use it by name).

**Q5 (Medium), before a merge: an explicitly named rules file is validated lazily, contrary to the
proposal, and its failure does not name the path.** The proposal (line 46): "The experimental CLI
refuses malformed explicitly selected local configuration rather than silently skipping it." By run:
`--rules <missing file> --top-k 1` on a query whose first pass fills the slot exits 0 with evidence; so
does an ambiguous table (two exact rules for the query) when the first pass fills; and a malformed file
(`{not json`) with `--alternate heron` exits 0 (alternates override rules, `query_expansion.zig:60`). The
tests assert the lazy behaviour (`tests/test_query_expansion.py:75`, `:88`). Since the first pass fills
the slots on 154 of 181 typed questions (Q3), a typo in `--rules` is usually invisible. When the file is
read and fails, the message is `searchd: expand: rewrite configuration refused (FileNotFound)`
(`cli.zig:2147`): no path and no plain-words cause, unlike S6-T25 ruling 1 ("Every `searchd` command that
takes a folder, an index directory or a file prints, on a failure to open, read, walk or write it: the
path as the caller typed it and a one-line cause in plain words"), which `failedAt` already supports.
**Change:** read and validate `--rules` (and refuse `--rules` with `--alternate`, or say it is ignored)
before the first pass; print the failure through the existing path-failure line; change the proposal's
sentence or the behaviour so they agree.

**Q6 (Medium), before a merge: seven plants fail no test.** The ten Python tests are real end-to-end
checks and each catches one fault, but the plants table shows untested rules: intent scoping of exact
and token rules (3b), label exclusion on the original and word-form passes (5b; this review's probe
shows both hold today: a labelled file holding "ornament"/"vault" is not returned by the original or
word-form pass, and the word-form pass returns the public file for "ornaments"), the four-alternative
cap in the core (6), the content of original hits (7b), the row cap (8), the word-form pass (9) and
strictness of the first pass (10). No test reads a cited line back from the snapshot for every hit.
**Change:** one test per plant above; a citation check over every returned hit (content equals the
snapshot's chunk for `chunk_id`, as `read_chunk` returns it).

**Q7 (Low), can follow (before shipping): a new output shape named as a versioned schema that does not
exist.** `expand` writes `"schema": "search-simpli.expansion.v1"` (`cli.zig:2153`), but `contracts/` has
no such schema, and the item differs from `searchd evidence`'s (no `fused_score`, adds `origin`,
`matched_query`; top-level `generation`, no `analyzer_id`). `lexical_score` is per pass and not
comparable across origins (the proposal says so). **Change:** either drop the `schema` field until a
contract exists, or add `contracts/tools/…expansion.result.schema.json` with `CONTRACTS_VERSION`
through the capability (Q2); a `docs/` page for the command like `docs/scan.md`.

**Q8 (Low), can follow: scope options.** `expand` has `--path-prefix` (honoured by every pass, shown by
run) but no label, root or `--search-field` option: `principal_labels` is always empty, so a labelled
file is never visible to it. That is safe, but a host that holds labels cannot use the command. `--top-k`
may be repeated; `--rules` and `--mini-vector` may not. **Change:** decide in the capability which
scope options it takes, the same as `search_knowledge`'s.

**Q9 (Low), can follow: rows outside the intent partition are not validated, and all rows are
allocated.** A row in another intent with a vector of the wrong length is accepted silently (run C2);
inside the partition it is refused (`InvalidVectorDimension`, run C3). `cli.zig:2091` allocates
`rows.len * dimensions` bytes for every row although only partition rows are packed (bounded:
2,048 × 384 = 786,432 B). **Change:** validate every row's length against `dimensions` once, and size
the packed block to the partition, or say in the proposal that only the partition is validated.

**Q10 (Info): token rules match whitespace-delimited bytes.** `std.mem.tokenizeAny(u8, text, " \t\r\n")`
and `std.mem.eql`: a token followed by punctuation (`hunter,`) or in another case never matches, while
the engine's analyzers fold case and split on punctuation. A rule table has to be written in the
caller's raw spelling.

**Q11 (Info): each alternate pass asks for `top_k` results and keeps only unseen chunks,** so an
alternate whose first results are already in the list contributes fewer than the slots left (no
over-fetch). Harmless; worth a sentence.

**Q12 (Low), can follow: commit hygiene.** The commit's author is the maintainer's account, and its
message is one line with **no trailer** (no `Co-Authored-By`, no `Claude-Session`); the repository's
rule for agent commits is one `Co-Authored-By` line (`docs/tasks/REVIEW-PR21.md:225`; the PR 26 review
reported the same). Fixtures use invented names (kestrel, falcon, heron); no private data;
`check_no_home_paths.py` passes. **Change:** at integration, a commit with one `Co-Authored-By` line.

**Q13 (Info): the checker change is the minimum and the document agrees.** See answer 2.

**Q14 (Info): external sources.** The three links resolve and are on topic (fetched 6 Dec 2026): Google
Cloud Vector Search "Filtering" (restricts, numeric filters, namespaces), the Amazon OpenSearch Service
k-NN page (its filtering example is a `post_filter`, which can return fewer than `k`), and Azure AI
Search "Vector query filters" (pre-filter, post-filter, strict post-filter). The proposal's "apply
provider-side prefiltering where supported" matches them.

## The ten answers in brief

1. **Builds and tests.** Debug and ReleaseFast build; the Zig suite passes in both modes, 682 tests in 6
   steps, counts equal to the listing, the two new tests listed and run by step core (317 → 319). Layer,
   requirements, home-path and whitespace checks pass. The ten new Python tests pass against a
   ReleaseFast `searchd`. The whole suite: 729 tests, 4 failures (three `test_check_layers` API-size
   tests and native freshness), not the one predicted. GitHub: `checks` failure (three Python steps
   red, `unicode-13-goldens` green), `native-package` cancelled.
2. **The checker.** See "Answers 2, 6 and 9 in full" below.
3. **Core code.** Rules are correct as written: original pass strict (lexical, no fold, no fuzzy, no
   title), alternatives after it, chunk de-duplication across passes, alternatives equal to the original
   or to an earlier one skipped, the word-form pass last; `nearest` filters by intent and length before
   any distance, exact cosine on `i64` sums of `i8` products (at most 384 × 127² per sum: no overflow),
   zero vectors skipped, ties and near-ties abstain by margin, out-of-range `minimum`/`margin` give no
   neighbour. `quantize` refuses empty, over-long, mismatched, non-finite and zero vectors; its output is
   within ±127, so `@intFromFloat` cannot trap or wrap in ReleaseFast. Every caller size is bounded:
   query and alternates 512 B, four alternates, top-k 1 to 100, rules file 4 MiB, 2,048 rows, 384
   dimensions, vector argument 16,384 B; no `@intCast` on caller data; everything is in one arena freed
   on every path. It adds 14 names to `api` (one unused, Q4) and nothing the library compiles. It runs
   only under `expand`: the score's JSON is identical to `main`'s.
4. **Command line.** Usage errors exit 2 with the usual line (missing `<dir>`/`<query>`, empty query,
   top-k 0 or 101, a fifth `--alternate`, repeated `--rules`, `--mini-vector` without `--rules`,
   unknown flags); an unopenable index exits 1 with the same line `evidence` prints; a refused rules
   table exits 1 with `rewrite configuration refused (<error name>)`, without the path (Q5); malformed
   tables are refused only when read (Q5). The output is a new shape with no contract (Q7). Content and
   lines come from the opened snapshot, as for `evidence`. Labelled files are invisible on every pass
   (by reading: one `SearchOptions` with empty labels for every pass; by run: original, word-form,
   alternate and vector-chosen alternate all exclude them). `--path-prefix` is honoured; no labels,
   roots or field options (Q8). Command line only: not in `serve`, `mcp`, RPC, the C ABI or Dart.
5. **Tests.** Each of the ten Python tests asserts a real behaviour end to end and can fail (four of
   them caught a plant: `test_original_first_…`, `test_duplicate_token_rules_…`,
   `test_invalid_vector_…`, `test_label_protected_…`); the two Zig tests cover `quantize`'s refusals and `nearest`'s partition and
   tie rules. Eight of sixteen plants fail nothing (table; Q6).
6. **Better?** See below.
7. **Natives.** Stamp mismatched; all three rebuilt `cmp`-identical; a re-stamp is all the gate needs.
8. **Proposal.** Its claims about this repository hold (formats, ABI, MCP and default commands
   unchanged; caps as stated; the memory arithmetic, 1,000 × 384 = 384,000 B, is right), except "refuses
   malformed explicitly selected local configuration" (Q5) and "Only rows in the supplied intent
   partition are packed" (the allocation is for every row, Q9). It labels itself experimental and does
   not claim a gain; its acceptance commands run as written. External links: checked, on topic (Q14).
9. **Process and fit.** See below.
10. **Also needed.** The description's failure list corrected (Q1), and the `Co-Authored-By` line (Q12).

## Answers 2, 6 and 9 in full

**2. The change to the checker.** `scripts/check_layers.py` gains one entry in `FILES`:
`"core/query_expansion.zig": ("core", "lexical-first query expansion and compact local rewrite
vectors")`. Without it the checker refuses the new file ("neither assigned, a module root nor exempt").
It allows exactly that: one new file in the core layer, held to the core's rule (it imports only
`engine.zig` and `hybrid.zig`, both core). It adds no module, no `ALLOWED` interface pair, no exemption,
and no API name: the checker reads `api` from `core.zig` and has no list of names, so the 14 new names
pass without any change to it. That is the minimum. `docs/layers.md` agrees: its generated block
(core 40 → 41 files, one table row) matches the checker, which fails otherwise, and passes. The entry is
placed between `generation_alloc` and `hybrid` rather than in order (cosmetic; the document's table
is sorted). What the checker cannot catch is what Q1 is about: the API's size is pinned by
`tests/test_check_layers.py` and documented in `docs/core-api.md`, and neither was updated.

**6. Does it make search better, by this repository's own measure?** Not shown, and on the one
measure that exists the answer for what `expand` returns by itself is no. The proposal claims no gain
and defers the comparison to "before shipping". The default path is unchanged: the 181-question score
on the head equals `main`'s in every key but the binary's digest, and its totals equal the last
committed ones. Nothing in the pull request measures `expand` against the 181 or the 58. This review
measured `expand` with nothing to expand through the scorer's index surface (`content`, top 10):
file@1 97 / 130 → 73 / 96, complete 120 / 137 → 88 / 110, complete within 4,096 bytes 94 / 102 → 42 / 76
(typed / query), against `evidence`. Its strict first pass fills all ten slots on 154 of 181 typed
questions (79 of 181 query forms) and on 10 of 10 typed `synonym` questions (9 of 10 query forms), so
on this set the expansion would almost never run. The smallest honest measurement: this run recorded,
the same on the 58 S7-T1 cases, and a run with alternates from a source fixed before scoring, per kind,
no loss on the 181, the gain on the held-out part judged by a threshold set in the capability's gate.

**9. Process and fit.** No: under this repository's rules an opt-in command with new core code may not
merge as a "prototype" without its capability document, register entries and the maintainer's approval.
The rules: `CONTRIBUTING.md`, "A change that adds a capability or changes a promise to callers needs
its capability document **before** code: … a new interface"; `docs/capability-process.md`, step 7,
"Only after the maintainer approval gate (6b)", and "if it introduces new observable behavior, a new
requirement, or a new contract, run the process"; the plan of 6 Dec, "Everything from S7-T5 on does,
and is not built before the maintainer has approved its gate". A contract for the output and a
documentation page follow from the same process (Q7). **Fit with the plan:** query expansion is not in
the plan. Series S7 is scope, filters, coverage and large files first (S7-T1 to S7-T4 measure, S7-T5
drafts the capability); "benchmark before building" holds for it; "approximate vector search and model
re-ranking are deferred until a measured target is missed", and "Semantics stay under CAP-21". `expand`
does not conflict with S7-T1 to S7-T4, but it pre-empts S7-T5 on one point (navigation kept apart
from evidence: `expand` drops the title channel on its own authority), and its vector-keyed rewrite
table is a close relative of the semantic evidence cache that D6 recommends parking. It depends on
nothing unbuilt. **Hygiene:** author the maintainer's account, one-line message, no trailer (the rule
is one `Co-Authored-By` line, Q12); names in fixtures invented; no private data; no home paths.

## What would make it mergeable

1. The maintainer decides whether query expansion belongs in the work now (it is not in the S7 plan);
   if it does, the proposal goes through the capability process to an approved gate (Q2), with the
   title-channel question settled with S7-T5.
2. The measurement of Q3 recorded: `expand` against `evidence` on the 181 and the 58, with and
   without alternates from a source fixed in advance; no loss on the control.
3. The suite green but for native freshness: `docs/core-api.md` and the three `test_check_layers`
   expectations updated, `Fallback` used or dropped, the pass logic behind an operation (Q1, Q4).
4. `--rules` validated eagerly, its failure naming the path, and the proposal's sentence matching (Q5).
5. Tests for the seven uncaught plants and a citation check on every hit (Q6).
6. The output's contract or no `schema` field; a command page (Q7).
7. Integrated as a commit with one `Co-Authored-By` line; `native/SOURCE-SHA256` re-stamped from the
   merged source, last (natives `cmp`-identical, so no timing gate or Dart release).

## Not checked

- The Python suite in Debug (the release-mode run only), and `zig build test-abi` in either mode.
- `tool/check_native.sh` on the rebuilt natives (they are byte-identical to the committed, checked ones).
- The J2 native run and gate on the head (`scripts/ci_j2_native.py`); the 181-question score was run
  instead.
- The 58 S7-T1 cases (merged after this review began).
- Timing of any kind (none is required: the natives are identical, the default path's answers are too).
- Behaviour on Linux; the failing GitHub steps' logs (only their annotations, which need no sign-in).
- Very large inputs by run (a 4 MiB rules file, 2,048 × 384 vectors): bounded by reading only.
- The pull request's description beyond the summary in the brief.
