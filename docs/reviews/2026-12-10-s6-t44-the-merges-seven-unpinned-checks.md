**Result: MAY MERGE WITH FOLLOW-UPS.** Before the merge: R1 (a write-level test for row 2, described below; a few lines in the same file). After it, or in the same commit if cheap: R2, R3.

# Review of S6-T44: a write-level test for each of the seven unpinned checks of the merge

Reviewer: Opus 5.5, 10 Dec 2026, branch `verify/S6-T44-review1` from `origin/task/S6-T44` at `27252bc2` (base `main` `7cec7d9a`). I did not build or validate the task. Read: the task file whole; S6-T38's "Ruling 35" section; `git diff 7cec7d9a HEAD -- zig` and the helpers it uses (`apply_test.zig` 1528-1719, 1847-1899); `lexical_segment.zig` (the v3/v4 header, `decodeV3`, `Stream`, 1126-1437); `postings.readVarint` (`postings.zig` 357-372); the merge's use of the stream (`apply.zig` 2214-2266, 2967-3189, the refusals' order at 2846-2856); `docs/lexical-segment-format-v4.md` (the varint rule, lines 15-21); `docs/process/ROLES.md`; the builder's read-only scratch (`plant.py`, `probeV.zig`, the probe outputs and the filtered run's log).

Run by me: `check_layers.py` (751 tests in 87 files); the source digest recomputed with the binding's `source_digest` (equals the committed stamp). Nothing else was run: every other statement below is **by reading**, or quotes the builder's measured logs, and says so. No plant was run by me and no unplanted probe: I had no concrete suspicion of a defect that a run would settle (question 4).

## Question 1: the four tests

Helpers: `syntheticEntries` (`apply_test.zig` 1919), `withDictionary` (1946), `craftGapRow` (1990), `gapRowBody` (2028); tests at 2063 (row 4), 2068 (row 9), 2073 (row 7), 2078 (row 15). Every term is renamed `c000`, `c001`, ... (the fixture has 14 terms, so the names stay ascending) with its document frequency and coded length kept, so the lists, sections 4 and 5 and the document lengths are the fixture's own; the header's dictionary length and term-text length follow; `installLexical` re-seals the section and the manifest (`lexical_bytes`, `lexical_checksum`; for row 15 also `posting_count`).

- **Row 4** (`InvalidTerm`, `lexical_segment.zig` 1373). Term 0 is 300 bytes of `a`, term 1 shares 256 with suffix `b`. Row 3 passes (256 <= 300), row 5 passes, row 6 passes, the header passes `inspectV3` (term-text bound 1169 holds). Only `shared > max_shared_v3` fires. With it removed, row 8's branch (1385) is skipped (256 is not below 255) and row 9's (1387) too (256 is not 255), so nothing later refuses: the builder's plant measured the write accepted by both updates. The error is the row's own and the only fault. Correct.
- **Row 9** (`UnsortedTerms`, 1388). Term 1 shares exactly 255 bytes and adds `A`, so it sorts before term 0; term 2 shares nothing (`c002`, above `a`). Every earlier check passes; this is the only fault. Correct.
- **Row 7** (`InvalidSectionLength`, 1378). The header's term-text length is set to the term count (the least `inspectV3` takes, 1164); each term is 4 bytes, so term `floor(n/4)` overruns, which is before the last term for any n >= 4 (asserted `entries.len >= 4`). The section has **two** faults by design: the last term's document frequency is 0 (row 12, `DocumentFrequencyMismatch`). That sentinel is what makes the row testable: with only the overrun, removing row 7 leaves `finish` (row 18, 1407) refusing with the same name. So the test pins the check's *position* (made per term, before a later term) rather than its existence. That is the right reading of ruling 3's "pin it by position", done with a sentinel instead of a reported offset. The comment at `GapRow.text_over_header` says so; the task's "breaks only that row's check" is not literally met, and the Merge lines below record it.
- **Row 15** (`InvalidPostingRange`, 1395). The same design: posting count (header and manifest) set to the term count (the least, 1165), the overrun asserted to fall before the last term (`at < entries.len - 1`), and the same sentinel. Rows 14 and 16 pass (the lengths are the fixture's). Correct, with the same caveat.

**"Stays whole"** (`expectRefusedAs`, 1707; `gapRowBody`, 2044-2060): the SHA-256 of every file of the index folder (the `MANIFEST` included; the write's scratch files are made in that folder as `ss-tmp-*.part`, `write_scratch.zig` 42, so a scratch file left behind would show) is unchanged across each refused write, by both updates and on both paths. The manifest still names the same generation and lexical file. With the section put back, the same update publishes generation + 1. A reader's open of the previous generation is not asserted while it is damaged, but it cannot be, since it is damaged on purpose. Strong enough.

**The two kinds of update.** For rows 4, 7 and 15 both kinds reach the same statement of `Stream.next`: the update that carries documents (`changeB`) through `mergeStreamedMode` (`apply.zig` 3073/3173; spilled with the scratch, in memory with `test_refuse_scratch`), and the one that carries none (`changeAllThree`) through `buildPositionalMerged`'s `verify` (2241-2245). Neither crafted section reaches `verifiedFirst` (2258): before the refusing term, the merge's fixed buffers stay within their bounds (`dictionary_bound`/`coded_bound`, 3044-3045, use the header's term text and posting count, and the writing stays below them up to the refusal). Neither reaches `streamFirst` (1597): the counts match the manifest. No path is left uncovered within this task's scope (the `decodeV3` copy of the same checks, 1226-1253, is a different reader's path; see "Not checked").

**Row 9: is the stream's check redundant on the carry path?** No. The merge's own ordering check (3143-3147) compares only the terms it *writes*, and the stream's check sees every term it *reads*. They differ on these inputs:
1. **A disordered pair at the cap where one of the two terms has no posting in a carried document.** Then `merged.items.len == 0` (3138), the term is not written, and the merge never compares it. Only the stream refuses.
2. **A term equal to its predecessor at the cap.** For example, the previous term is 255 bytes of `a` followed by `b`, and the next term shares 255 bytes and adds `b`. The stream says `UnsortedTerms` (`order != .lt`). With the stream's check removed, the merge notes `DuplicateTerm` in `refusals.dictionary`, which is raised before `refusals.positions` (`UnsortedTerms`, 3331; order at 2853). So the write's error would change, which breaks S6-T38's contract that a write gives the error of the old open.
3. **The update that carries none.** The merge does not run, which is what the test uses.

The merge's check catches nothing in the *input* that the stream misses: the stream's three branches (1385-1389) decide the order for every shared length. What it does check is the writer's own interleaving with the fresh terms. So the two checks overlap only for a disordered pair whose two terms are both written.

## Question 2: rows 1 and 10, "not separable"

`readVarint` (`postings.zig` 357-372) works on a local `at` and writes `offset.*` only on success. Every failure leaves the offset unmoved: running past the end (362), a sixth byte (`shift > 28`, 362), and a value of 2^32 or more (369). In `Stream.next`:
- Row 1's read (1371) is followed *immediately* by row 2's read (1372) of the same slice at the same offset, and `shared` is not used in between.
- Row 10's read (1391) is followed immediately by row 11's (1392), and `document_frequency` is not used in between.

`readVarint` is a pure function of `(bytes, offset)`, so the second read fails exactly as the first did, for **every** input: truncated at the end, overlong, too large, at the first, a middle or the last term. The case "the failed read consumed something" cannot occur. So for any removal that gives the failed read a value (`orelse c`, for any constant c, the largest included), the value is never used: the next statement returns `InvalidTerm`. That mutant is **equivalent**: no input at any level, and no reported position, can tell it from the engine. The builder's 30-write probe agrees (outputs identical to the unplanted engine).

Two other removals are not equivalent:
- **`orelse unreachable` / `.?`.** This is a plausible edit by someone who believes the section is verified, and the test helper itself uses `.?`. It panics in Debug and is undefined in ReleaseFast. A write-level test that reaches the read would fail it in Debug.
- **"Skip the term"** is a rewrite of the loop, not a removal; I do not count it.

**The principle I apply.** A check is pinned when no edit that looks behaviour-preserving can drop it unseen. An *equivalent* mutant (a provably identical program) is not a removal a test can or need see.
- Under that principle, rows 1 and 10 are covered **as pairs**: row 1 with row 2, row 10 with row 11. The guard read is what must be pinned.
- **Pair 10 + 11 is pinned today** by the write-level test "S6-T38 ruling 12: bytes added to or cut from the dictionary or the lists are refused with the verify's error, by an update that carries documents and by one that carries none, with the scratch and in memory" (`apply_test.zig` 1896, inventory "C"), and by "S6-T34 ruling 12(ii): any one byte of a previous section changed and re-sealed ..." (R). Both fail when row 11 is removed (inventory), and row 10 is inert on those inputs, so dropping both is seen.
- **Pair 1 + 2 is not pinned at the write level**: row 2 is held only by the stream's own test L (`lexical_segment.zig` 1831). So of the "three gaps", row 10 is covered as a pair now, row 1 is covered as a pair once row 2 has its test (R1), and row 2 is the one real gap.
- The `orelse unreachable` form of rows 1 and 10 remains unseen by any committed write-level test (by reading: F, R and C almost never make the shared-prefix or document-frequency read itself fail; not run). That is R2.

## Question 3: row 2

**Ruling: the check is "a failed read is refused, never given a value", and a test should exist.**
- `orelse 0` is an equivalent mutant: `suffix_length == 0` is in the very next statement (1373), with the same error, reached for every input. So it removes nothing observable, and a test cannot kill it.
- `orelse c` for any c >= 1 is **not** equivalent. On an overlong or too-large varint that is not at the dictionary's end, c bytes of the varint are taken as the suffix and the next reads start inside the junk. The builder measured `DocumentFrequencyMismatch` for c = 1 at entries 0, 1, 7 and 13, by both updates. (Truncated at the end, row 6 refuses with `InvalidTerm`, the same name.)
- `orelse unreachable` panics in Debug.

Ruling 3 was meant to forbid a test that *cannot* tell (no input distinguishes). It was not meant to forbid one whose only survivor is an equivalent mutant. I reverse it to that extent (rulings are reversible by a reviewer): such a test is admissible when the Report names the equivalent mutant.

**The test to add** (R1), with the builder's helpers:
- **Name.** "S6-T44 row 2 (ruling 35): a previous section whose second term's suffix length is an unreadable varint is refused with InvalidTerm, and nothing is published, with the scratch and in memory".
- **Crafted input.** Take `syntheticEntries` of the fixture's section. Write the dictionary as `withDictionary` does, except that at entry 1 (a middle term, not the first: the order check then runs) the six bytes `ff ff ff ff ff 0f` stand **in place of** the suffix-length varint. That entry's suffix, document frequency and coded length follow as before, and every other entry is unchanged.
- **Header and seal.** The header's dictionary length follows the new dictionary; the term-text length is the entries' sum, as `withDictionary` computes; the section and manifest are re-sealed by `installLexical`. This is `probeDictionary(original, field = 1, at_entry = 1, truncated = false)` of the builder's scratch `probeV.zig` with `withDictionary`'s term-text line added. It can be a fifth `GapRow` value run by `gapRowBody(..., error.InvalidTerm, ...)` on both paths.
- **Expected.** `oldOpenOrder` and both updates give `InvalidTerm`, the folder is unchanged, and with the section put back the update publishes.
- **Fails under.** `orelse 1`: term 1 becomes `c00` plus `0xff` (4 bytes, within the term-text length), it passes the order check (`0xff > '0'`), and the next read, `ff ff ff ff 0f`, gives 2^32 - 1 > document count, so `DocumentFrequencyMismatch`. That is measured by the builder on the probe's equivalent case at entry 1. It also fails under `orelse unreachable` (Debug panic; by reading).
- **Passes under.** `orelse 0`, the equivalent mutant (row 5). Write that in the Report's plant table.
- **Plant to run.** `plant.py`'s `row2one` against the filtered run, NONE first.

## Question 4: did the work show a defect?

No.
- On the unplanted engine every crafted section is refused with the row's own error, by both updates, on both paths, with the folder unchanged. The builder's probe (15 sections, 30 writes) gave `InvalidTerm` everywhere, the expected name. In the builder's logs: unplanted 18/18 in the filtered run and 751 in the count check.
- By reading, within these seven rows there is no index out of bounds: `previous[0..shared]` is guarded by row 3, `suffix[0]` by row 5, `out[0..df]` by row 13, and `posting_count - posting_start` and `coded.len - coded_start` cannot underflow while rows 15 and 16 hold.
- There is no allocation sized by an unchecked value: the merge's bounds use header fields that `inspectV3` ties to the section's byte lengths (1162-1169).
- There is no loop on input: each `next` advances `term_index`, bounded by `term_count`.
- An overlong varint within five bytes (`80 00`) is accepted, and the format says so (`lexical-segment-format-v4.md` 17-21). Not a defect.
- I ran no probe: I had no concrete suspicion.

## Question 5: hygiene

- 751 tests: `check_layers.py`, run by me, says "87 files hold 751 tests"; the builder's `check_test_counts --run` in Debug and ReleaseFast measured 751, with the `tests` step at 333.
- Changed files: `zig/src/tests/apply_test.zig` and the task file only; no product file.
- Source digest: recomputed, equal to `native/SOURCE-SHA256`.
- Run time: the builder's filtered Debug run shows `run test tests 7 pass ... 541ms`, so the four new tests add at most about 0.5 s to the `tests` step (the whole step: "2m" in the Debug count log). The Report does not state this figure (R3).
- Names and comments are true: "with the scratch and in memory" (both `refuse_scratch` values), "least it may be" (`inspectV3` 1164/1165), "the overrun is before the last term" (asserted for row 15; it holds by arithmetic for row 7).
- `expectRefusedAs`'s failure message still says "S6-T38" (pre-existing; cosmetic).

## The seven rows

| Row | Check | After this task |
| --- | --- | --- |
| 1 | shared-prefix varint readable | **covered as a pair with row 2** (value substitution is an equivalent mutant: row 2's read fails alike for every input); pinned at the write level once R1's test exists; `orelse unreachable` form: R2 |
| 2 | suffix-length varint readable | **a test to add** (R1): fails under `orelse c`, c >= 1, and `orelse unreachable`; `orelse 0` is equivalent (row 5) |
| 4 | shared prefix not over 255 | **pinned** by "S6-T44 row 4 (ruling 35) ..." (`apply_test.zig` 2063) |
| 7 | term text within the header's term-text bytes | **pinned (by position)** by "S6-T44 row 7 (ruling 35) ..." (2073); a sentinel fault at the last term separates it from row 18 |
| 9 | ascending at the cap | **pinned** by "S6-T44 row 9 (ruling 35) ..." (2068), through the update that carries none |
| 10 | document-frequency varint readable | **covered as a pair with row 11** by "S6-T38 ruling 12: bytes added to or cut from ..." (1896) and R; value substitution equivalent; `orelse unreachable` form: R2 |
| 15 | postings within the header's posting count | **pinned (by position)** by "S6-T44 row 15 (ruling 35) ..." (2078); sentinel as row 7, separating it from row 19 |

None of the seven rows is "truly not separable" in the sense of a non-equivalent removal that no input can see.

## Findings

- **R1 (Medium), before the merge.** Row 2 has a non-equivalent removal (`orelse 1`, measured to change the error) that no write-level test sees. **Closes:** the test described under question 3, with the plant `row2one` failing it and `row2` (`orelse 0`) named in the Report as the equivalent mutant.
- **R2 (Low), follow-up.** The `orelse unreachable` / `.?` form of rows 1 and 10 (and 2) is seen by no committed write-level test: it is a panic in Debug and undefined in ReleaseFast on a damaged section. **Closes:** the R1 test run over three fields (the shared prefix, the suffix length and the document frequency at entry 1, each `InvalidTerm`), plus one plant replacing the three `orelse return error.InvalidTerm` with `orelse unreachable` that fails it in Debug. Cheap, since the builder's probe already crafts all three.
- **R3 (Low).** The Report does not state the added run time or that rows 7 and 15 use a second (sentinel) fault. **Closes:** a sentence each in the Report or the Merge lines below.

## Lines for the Merge section (question 6)

Paste under `## Merge` of `docs/tasks/S6-T44.md`; the S6-T38 table is history and stays as it was.

```
Ruling 35's seven gaps, after S6-T44 (review: docs/reviews/2026-12-10-s6-t44-the-merges-seven-unpinned-checks.md):
| 1 | the shared-prefix length is a readable varint (`InvalidTerm`) | covered as a pair with row 2: `readVarint` leaves the offset on failure, so row 2's read fails alike for every input and a value given to the failed read is never used (an equivalent mutant); held at the write level by "S6-T44 row 2 ..." |
| 2 | the suffix length is a readable varint (`InvalidTerm`) | "S6-T44 row 2 (ruling 35) ..." (fails with the read given 1 or `unreachable`; given 0 is equivalent: row 5) |
| 4 | shared prefix not over the format's maximum (`InvalidTerm`) | "S6-T44 row 4 (ruling 35) ..." (removed: the section is accepted) |
| 7 | the term text fits the header's term-text bytes (`InvalidSectionLength`) | "S6-T44 row 7 (ruling 35) ..." by position: a sentinel fault at the last term (removed: `DocumentFrequencyMismatch`) |
| 9 | terms ascending, shared prefix at the maximum (`UnsortedTerms`) | "S6-T44 row 9 (ruling 35) ..." through the update that carries none (removed: accepted); with documents carried the merge's own order check also refuses, except where a term of the pair is dropped or the two are equal (then `DuplicateTerm`) |
| 10 | the document frequency is a readable varint (`InvalidTerm`) | covered as a pair with row 11 (row 11's read fails alike; equivalent mutant), pinned by "S6-T38 ruling 12: bytes added to or cut from ..." and R |
| 15 | the term's postings fit the header's posting count (`InvalidPostingRange`) | "S6-T44 row 15 (ruling 35) ..." by position: a sentinel fault at the last term (removed: `DocumentFrequencyMismatch`) |
```

(If R1 is not done before the merge, row 1 and row 2 read "covered as a pair, held at the stream level only by L; write-level test owed (R1)".)

## Not checked

- No plant and no whole-step run by me: the four tests' failure under their plants, and 751 under `check_test_counts --run`, are the builder's measurements (the validator runs its own).
- Whether any committed test already reaches a failing shared-prefix or document-frequency read (which would already catch the `orelse unreachable` form of rows 1 and 10): by reading, unlikely; not run.
- The duplicate-at-the-cap case (row 9, input 2) is by reading only.
- The copies of the same checks in `decodeV3` (`lexical_segment.zig` 1226-1253, the reader's path) are not covered by these tests and were not in scope.
- ReleaseFast behaviour of the `orelse unreachable` mutant (undefined) was not explored.
- `ROLES.md` was read for the reviewer's remit only.
