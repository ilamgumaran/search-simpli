**Result: merge with follow-ups.** Merge it as a record, as #29 was: its numbers match their sources apart from small points, and it changes no code, contract or fixture. Before the merge, fix five text points (below): it takes a side on two of the maintainer's open questions without saying so, and it asks again for work that already exists.

# Review of pull request #32: one evidence API for local and enterprise LLM apps (16 Dec 2026)

**What was reviewed.** Commit `1be064d9` (branch `review/llm-app-adoption-profiles`), one commit on `main` at
`030dfa61` (0.13.10). It adds one new file,
[docs/proposals/llm-app-adoption-profiles.md](../proposals/llm-app-adoption-profiles.md) (116 lines, Markdown only).
The new file was read against the S7 plan, `ROLES.md`, the capability process, the decision records, the earlier
proposal of #29 and its review, the documents it cites, `03-next.md`, the workflows and the task file of S6-T48 on
its branch. The review was written by an independent reviewer agent (Opus 5.5) at the orchestrator's request.
Nothing in the pull request was changed, and nothing the proposal asks for was carried out.

"Doc :N" below is a line of the new file. "Plan" is
[`docs/plans/2026-12-06-local-context-retrieval-plan.md`](../plans/2026-12-06-local-context-retrieval-plan.md).
"LCS" is [`docs/local-context-score.md`](../local-context-score.md). "EPR" is
[`docs/evidence-pack-replay.md`](../evidence-pack-replay.md). "FTS5" is
[`docs/engine-comparison-fts5.md`](../engine-comparison-fts5.md). "MB" here is
[`docs/measured-baseline.md`](../measured-baseline.md). "#29 proposal" is
[`docs/proposals/s7-t5-evidence-and-answer-replay.md`](../proposals/s7-t5-evidence-and-answer-replay.md).
"T48" is `docs/tasks/S6-T48.md` on branch `task/S6-T48` at `d7c702ff`, read with `git show`.

**Why merge with follow-ups and not do not merge.** Its header frames it correctly (doc :3-8): a recommendation,
not a capability, not approved runtime work, not a second queue, with step 6b kept. That is the framing the #29
review asked for. Its claims about the repository are true, with the small exceptions in the table. What it gets
wrong is how strongly it states things, not its facts. Before the merge, as text only:

1. **Doc :74.** Pin the S6-T48 link to a commit (`d7c702ff`), or name the task without a link, as `03-next.md`
   :14-15 does for task files that are not on `main` yet (F4).
2. **Doc :74-79.** Say that accepting S6-T48's cost is the maintainer's decision. Say that a bounded fuzzy fallback
   changes answers, so it needs the capability process: it is not part of S6-T48 (F1).
3. **Doc :99-111.** Name the alternate lane and the rewrite-plan cache as D7 and D6, with the plan's
   recommendations against them ("not now", "park"). Name a "managed" vector adapter as something the #28 review
   said not to act on (F2).
4. **Doc :12-14, :28-31.** Say that `searchd mcp --baseline` already offers a short tool list. Say that the stdio
   client test and the parity test with `serve` already exist and run in CI (F3).
5. **Doc :3.** Add a date ("Proposed, 16 Dec 2026"; the commit is dated 16 Dec 2026, 08:59 -0500).

## What was run

| Command (from the worktree root) | Outcome |
| --- | --- |
| `git diff --stat origin/main...HEAD` | one file, `docs/proposals/llm-app-adoption-profiles.md`, +116 |
| `git diff --check origin/main...HEAD` | no output, exit 0 |
| `python3 -I scripts/check_no_home_paths.py` | exit 0, no output |
| `python3 -I scripts/check_requirements.py` | `Requirements register OK: consistent across register, specification, use-cases, contracts, and capability specs.` exit 0 |
| `python3 -I scripts/check_layers.py` | `check_layers: OK (50 files in layers, 3 module roots, 6 allowed interface imports; 87 files hold 785 tests, each run by a step of zig build test; the public core API api: 116 names in 26 namespaces)` exit 0 |
| each relative link tested with `test -f` and `git ls-files --error-unmatch` from `docs/proposals/` | 6 links, 6 distinct targets, all exist and are tracked |
| non-ASCII in the new file | one en dash, :77 |
| `git show origin/task/S6-T48:docs/tasks/S6-T48.md` | read whole (400 lines) |
| `git log -1 --format=%B` | one line, `Propose local and enterprise profiles for LLM app adoption`; no trailer |

No build and no suite was run, because only a document changed. GitHub's checks were not read (see "Not
checked").

**Do any checker or CI job read `docs/proposals/`?** Only these, and none of them checks content:

- `check_no_home_paths.py` reads every tracked file through `git ls-files` (:22).
- `tests/test_privacy.py` reads every tracked file too (:36).
- The `checks` job's step "No trailing whitespace in docs/scripts" reads every tracked `*.md`
  (`.github/workflows/checks.yml` :61-66).
- `check_requirements.py` reads only the register, `specification.md`, the use-case catalog and
  `docs/requirements/cap-*.md` (:57-59, :227).

No checker resolves a document's links, and none reads requirement ids outside those files. A broken or moving
link in a proposal is invisible to CI.

## The claims table

| # | Doc | Claim | Source | Verdict |
| --- | --- | --- | --- | --- |
| 1 | :3 | reviewed against `030dfa61` (0.13.10) | `git rev-parse origin/main`; `PROJECT-STATE.md` :3, :22 | true |
| 2 | :5-7 | S7-T5 and step 6b; the earlier proposal owns the contract | plan :125; capability process :123-137; #29 proposal :1-17 | true |
| 3 | :13 | `search_knowledge` is the existing entry point | `zig/src/interfaces/mcp.zig` :99; `docs/mcp-server.md` :106-111 | true |
| 4 | :14 | `find`, `scan`, `outline`, `read_span` exist as tools | `mcp.zig` :103-107; `zig/build.zig` :141; `contracts/tools/*.request.schema.json` | true (the default list has eleven read tools, `mcp-server.md` :106-111) |
| 5 | :17-18 | the host sets roots and labels; restrictions only narrow | `mcp-server.md` :138-143, :176 (FR-13) | true today for roots and labels; kind and time filters do not exist yet (plan E3 :48) |
| 6 | :19 | unknown mtime is not a match | plan E3 :48: neither inside nor outside, counted as `not_filterable` | **not exact**: the plan also counts such files in the answer, and "not a match" leaves that count out |
| 7 | :32-35 | MCP already emits text and structured copies | `mcp-server.md` :120-124; `mcp.zig` :28, :496 | true |
| 8 | :29-31 | test MCP initialization, discovery, `tools/call` over stdio; compare with CLI and JSON-RPC | `tests/mcp_client.py`, `tests/test_mcp.py` (`mcp-server.md` :190-197: 100 % parity with `serve`); CI `checks.yml` :177, :309; LCS :250-252 | **already done** for MCP against JSON-RPC. CLI against tools is the LCS scorer and S7-T5's gate (plan :125) |
| 9 | :49-51 | complete evidence as asked: 17/38 direct, 23/38 indexed | LCS :469, :471 ("answered", every part held: :301) | true. "Indexed" is `searchd serve`'s tools, not `searchd mcp` (LCS :250-252). The whole gap of 6 is the not-expressible count, 12 against 6 |
| 10 | :51 | the 181-question regression control | plan E1 :46; LCS :656 | true |
| 11 | :50 | expressibility tracked apart from recall | LCS :269 (own column) | already done in the scorer |
| 12 | :52 | fresh blind cases before a held-out gain | plan D8 :236-246 | the maintainer's open D8. The plan recommends (b) for exactly this case, so it agrees with the recommendation; it is stated as settled |
| 13 | :53-54 | paired replay: no required part lost, 4,096 against 6,000, "70 tuning requests" | EPR :122-124, :133-136 | **not exact**: 70 is the paired answers on two surfaces (32 direct + 38 tool, EPR :76) drawn from 44 tuning cases. "No part lost" is true (21 and 27 parts at both budgets) |
| 14 | :54-55 | not a reason to change the runtime default | EPR :90-91; MB :563-564 | true in spirit; there is no runtime byte budget to change (`top_k` is the only size control) |
| 15 | :59-61 | offline, CPU-only lexical by default, with no background index | `mcp-server.md` :169-178; plan :137-139 | true today |
| 16 | :61 | "make optional ranking paths default-off" | T48 :226 (fold, fuzzy and title field run by default) | **ambiguous** (F5) |
| 17 | :65-73 | reference benchmark | MB :47-75, :640-650; plan E10 :55 | mostly exists as S7-T3 and S7-T4; the hardware does not exist here (F6) |
| 18 | :74-77 | S6-T48: about 8 MiB after queries against about 212 MiB at open, term-heavy 24k-file Mac test | T48 :272-275 (8.2 after the 200 queries, 211.5 at open, one run each), :396 ("first-part figures, load 5 to 18, not counted"), :226 (macOS physical footprint) | true as the task's trade paragraph puts it. Two notes: it compares "after queries" with "at open" (the decoded handle holds 213.5 after queries), and the figure comes from the first part's scratch build, not the second part's code |
| 19 | :77 | 22-48 % "in query groups that triggered fuzzy scans" | T48 :3, :388, :396 | true; exact scope in F1 |
| 20 | :80 | D9 is no-op publication and D10 is retention | plan :247-271 | true |
| 21 | :81-83 | about 167 MB written by a 100k-file no-op; one changed file about 167 MB against about 0.3 MB for FTS5 | FTS5 :219-220 (166.9 MB and 0.3 MB storage written; the engine's index directory 166,922,903 and 166,922,971 bytes) | true "in that benchmark". It was taken on engine `5815da0b` (FTS5 :10), before S6-T37 to S6-T39, and not taken again (MB :149). The machine was loaded (FTS5 :3-7), which changes times, not bytes |
| 22 | :84-87 | a delta only if simple changes miss the targets | plan :137-138, :294-296 | true to the plan; no write target exists yet |
| 23 | :91 | release checksum-verified CLI binaries | `.github/workflows/` | **not present**: there is no release workflow (F10) |
| 24 | :94 | mobile artifact and freshness gates | `native-package.yml` :48-55 (`tests.test_native_freshness`) | exists; "do not change" is consistent |
| 25 | :95-98 | S7-B1 first, then PDF/DOCX; Rust helper as a desktop producer | plan :128-129, E7 :52, D1 :200-202, D3 :207-209 | true to the plan; D1 and D3 are still open |
| 26 | :100-102 | host-enforced identity; opt-in local or managed vector adapter | FR-13 (`docs/requirements/README.md` :156); CAP-21 Proposed (:109); #28 review :360-361 | identity exists; vectors are CAP-21's open question; "managed" is against the #28 review (:360-361) (F2) |
| 27 | :104 | "Do not merge PR #27 as-is" | #27 review :13 ("do not merge (as it stands)"); plan D7 :224-235 | true |
| 28 | :105-111 | an opt-in shadow test of a rewrite-plan cache | plan D6 :216-223; #28 review :362-364; plan :282-289 | restates D6, which the plan recommends parking (F2) |
| 29 | :113 | "review the S7-T5 draft and the MCP acceptance matrix" | `03-next.md` :19-21; `git grep 'acceptance matrix'` | **not found**: S7-T5 is not filed, and no document defines an "MCP acceptance matrix" |
| 30 | PR body | one document; no engine, fixture, default, native or runtime test changed | `git diff --stat` | true |
| 31 | PR body | repository-relative references verified | section above | true (6 of 6); the one absolute link is unpinned (F4) |

31 statements:

- 18 true, some with a note.
- 2 already done (8, 11).
- 3 not exact (6, 13, 18's mismatched pair).
- 1 ambiguous (16).
- 3 that restate an open question or go against a review (12, 26, 28).
- 2 not found or not present (23, 29).

No number is wrong in a way that would mislead a reader.

## Findings

**F1 (Medium): S6-T48 is endorsed, and a change of answers is attached to it** (doc :74-79). It says the encoded
handle "is worth pursuing".

- `03-next.md` :15-17 records the trade as the maintainer's: "whether to accept that is the maintainer's". The task
  stopped at its own ruling 11 (T48 :3, :392-396).
- The 22-48 % applies to the following, exactly (T48 :388, :396). It is the median per query kind, in ms, of the
  second part's candidate (steps (a) and (b)) against `main`, on the term-heavy corpus of 24,000 files
  (3,607,693 terms), measured quietly (load 2.6 to 2.7). It holds for three of the five generated query kinds,
  those whose typed word is absent from the dictionary and so start the fuzzy scan:
  - two absent words: +27 %;
  - an existing word and an absent one: +22 %;
  - an existing word with a vocabulary word: +48 %.
- In absolute terms that is about 1 to 2.3 ms on 2 to 8 ms by those medians. 106 of 200 cells fail the timing
  rule, and the sum over 200 cells is +28.7 %. A query of an existing word costs the same. Natural text was not
  measured quietly in the second part.
- "Benchmark a bounded fuzzy fallback with an explicit indication when it exhausts its budget" (:78-79) is not part
  of S6-T48. S6-T48's ruling 1 is "no change of format, no change of contract, no change of any answer" (T48
  :29-34). Its trade lists only three ways out: accept the cost, the 24-byte entry, or a structure outside 4 MiB
  (T48 :396).
- A bound that can be exhausted changes answers for mistyped words, and the indication is a new contract field. That
  is a capability with its own gate at 6b, scored on the 181 and the 58. By the maintainer's aim ("without affecting
  quality") it is the one item here that trades quality for speed.

**F2 (Medium): section 3 restates D6 and D7 and a dropped idea without naming them** (doc :99-111).

- "Exact-first caller alternates with a reserved budget" is #27's alternate lane: D7, "not now" until S7-T5 is
  approved (plan :224-235).
- "An opt-in shadow test of rewrite-plan reuse" is D6 (plan :216-223, "park"). The #28 review lists "a shadow run of
  the semantic cache" under "Do not act on" (:362-364), because the measured baseline found nothing for a cache to
  save (plan :282-289). A cache of rewrite plans also presupposes D7: there are no rewrite plans without #27.
- "A local or managed vector adapter" (:101): the #28 review dropped managed adapters as outside a light local engine
  (:360-361). Vectors are CAP-21's open question (`docs/requirements/README.md` :109).
- The #29 proposal already made these three points (:121-140), and the plan recorded "its section 3 restates D6 and
  D7, whose recommendations here are unchanged" (plan :377-381).
- The doc's conditions ("if repeated retrieval justifies", "opt-in", "no provider is required") are sound. What is
  missing is that each condition is a maintainer's open decision, with a recommendation against acting now.

**F3 (Medium): it asks for work that exists, and leaves out the mode that already does most of section 1's first
point** (doc :12-15, :28-35).

- `searchd mcp --baseline` lists exactly `search_knowledge`, `read_chunk`, `list_sources` and `index_status`.
  `mcp-server.md` :182-184 describes it as "the mode to give an agent that only needs ranked, cited passages"
  (:67, :180-186).
- Making one tool the *default* changes the documented `tools/list` of eleven read tools (:106-111) and the tests
  that pin it. That is a contract change the doc does not size.
- "Test MCP initialization, tool discovery, and actual `tools/call` over stdio in a client" is `tests/mcp_client.py`.
  Parity with `searchd serve` for every fixture judgment and for one request per tool is `tests/test_mcp.py`
  (`mcp-server.md` :190-197). Both run in CI against the Debug and the ReleaseFast `searchd` (`checks.yml` :177,
  :309).
- Comparing the CLI with the tools, and keeping requests that cannot be expressed out of the answered count, is the
  LCS scorer (:250-252, :269). It is S7-T5's gate (plan :125).
- What is new in section 1 against the #29 proposal is the following, and it is worth a line in S7-T5's task file
  when it is filed:
  - a default that a host can rely on, which could equally be "recommend `--baseline`";
  - "trimming to the byte budget is not an ingestion failure";
  - "do not feed both copies to the model". This is a host's choice; the engine emits both, as `mcp-server.md`
    :120-124 documents.

**F4 (Low): an absolute link to a moving branch** (doc :74). The link targets `blob/task/S6-T48/...`, a branch name
and not a commit.

- On `main` it points at whatever the branch holds later. The figures the doc quotes can change under it (the task
  is mid-way: its natives, version and documents' figures are not done, T48 :3).
- If the branch is deleted it returns 404. Nothing in this repository promises to keep task branches, though
  70 `task/` branches are kept today.
- When S6-T48 merges, `docs/tasks/S6-T48.md` will be on `main` and a relative link will work. Until then, the
  repository's way is to name it and not link it (`03-next.md` :14-15), or to pin to a commit (the #27 review :7
  pins `dad88b70`).
- No checker would notice (section above).

**F5 (Low): "make optional ranking paths default-off" names none** (doc :61). Today the fold groups, the fuzzy
groups and the title field run under the default options (T48 :226). If they are meant, turning them off changes
answers and the 58's and 181's scores. If vector, hybrid or `both` are meant, they are already off by default.
Name them.

**F6 (Low): the reference benchmark repeats S7-T3 and S7-T4 and needs hardware the project does not have** (doc
:65-73).

- MB already gives, per cell, p50/p95, CPU time and peak memory (`wait4`), bytes written and bytes read from storage,
  and index size by section. It covers 1k, 10k and 100k files and a heavy-tailed folder, with build, one edit,
  nothing changed, 1 % churn, delete and rename (MB :47-75, :76-100).
- The term-heavy and natural corpora are `tests/test_library_memory.py`'s (T48 :226).
- Its rerun on a quiet machine is owed and is one command (MB :16-18, :647; `03-next.md` :28-29). The doc does not
  mention it.
- New are:
  - a 4-core, 8 GiB machine. Timing is taken on one Mac, and Linux is GitHub's shared runner only (plan E10 :55);
  - reads during writes, which needs a concurrent harness (#28 review :369-370);
  - time until an edit is searchable;
  - counts of fuzzy fallbacks.

**F7 (Low): the FTS5 write figures are older than three write changes** (doc :81-83). They are true in that
benchmark (FTS5 :219-220). They were taken on `5815da0b` before S6-T37, S6-T38 and S6-T39, which changed what a
write over an existing index writes. MB :149 says the 166.9 MB "is from before these changes and was not taken
again". The point the doc draws from it is still right: a no-op rewrites the whole index, so measure and reduce
writes, and decide D9 and D10 first.

**F8 (Low): "70 tuning requests" and "the runtime default"** (doc :53-55). There are 70 paired answers on two
surfaces from 44 tuning cases (EPR :76, :133-136). The engine has no byte budget at run time (MB :563-564), so no
default would be changed. EPR's own sentence (:90-91) has the same imprecision.

**F9 (Low): a draft and a matrix that do not exist, D8 stated as settled, and no date** (doc :3, :52, :113). S7-T5
is not filed (`03-next.md` :19-21). "MCP acceptance matrix" appears in no other document. "Use fresh blind cases
before claiming a held-out gain" is D8(b). It matches the plan's recommendation (plan :244-246), but D8 is open.
The header has no date.

**F10 (Low): release binaries are new and do nothing for the aim** (doc :91-94).

- ADR 0002 decided "one static binary per platform" (`docs/decisions/0002-standalone-portable-platform.md` :26-27).
  The doc agrees with it.
- What exists:
  - `native-linux-release` builds a ReleaseFast `searchd` into the runner's temporary folder to run tests
    (`checks.yml` :188, :234), and uploads only J2 reports on failure (:286);
  - `native-package.yml` builds the libraries (not the CLI) on pull requests that touch `zig/` and some other
    paths, and keeps them 7 days (:3-9, :90-94);
  - the only checksums are the pinned Zig archive's (`checks.yml` :122-129) and `native/SOURCE-SHA256` for the
    libraries.
- A published release with checksums is a new workflow and the maintainer's decision. No D-number covers it.

**F11 (Low): commit metadata.** One line, no body, no `Co-Authored-By`, authored by the maintainer's account, as
on #27 to #29 (#29 review :270-272). No `Claude-Session:` trailer (`ROLES.md` :23).

**Against the process, in sum.** The doc binds nothing (:3-8), and no decision record (`docs/decisions/0001`
to `0008`) contradicts it. It keeps the one queue (plan; `03-next.md` :5-6) by sending accepted points to S7-T5.
It respects step 6b. It duplicates the #29 proposal in section 1's bullets (#29 proposal :36-55) and in section 2's
D9 and D10 (#29 proposal :141-147). The doc says so for the contract (:6-8) but not for the rest. Its new content
is the following:

- the single default tool;
- the first acceptance slice. It is largely covered by S7-T1's families: `literal`, `multi-source`, `incomplete`,
  `negative` and `path-prefix` (LCS :680-708). The out-of-scope decoy in disclosure counts adds a point LCS :703-706
  shows is open today (the `large-file` family);
- the benchmark's hardware profile;
- the S6-T48 endorsement;
- release binaries;
- the enterprise profile.

## What it would become, by the maintainer's aim ("efficient and fast without affecting quality")

| # | Item (doc line) | Gain by the aim | Needs first | Size | Already queued or done as |
| --- | --- | --- | --- | --- | --- |
| 1 | S6-T48, the encoded handle (:74-79) | memory: 211.5 to 8.2 MiB held at 24k term-heavy files (T48 :272-275); answers identical (907 compared, 0 differing, T48 :375); +22 to +48 % on queries that start the fuzzy scan | the maintainer's trade (`03-next.md` :15-17; no D-number) | L to XL left (T48 :345) | **queued: S6-T48**, branch `task/S6-T48`, stopped at ruling 11 |
| 2 | No-op update publishes nothing (:80, D9) | bytes written: 166.9 MB to about 0 for each no-op rescan at 100k files (FTS5 :219); quality held | D9, then a capability at 6b; define "changes nothing" (plan :257-259) | S to M | **open as D9** (plan :247-261); not filed |
| 3 | Retention for `apply` and `apply_changes` (:80, D10) | disk: 17.8 to 196 MB over ten one-file updates (plan :264) | D10; CAP-23 widened and approved | S to M | **CAP-23 Proposed** (`docs/requirements/README.md` :111); not filed |
| 4 | Quiet rerun of MB and FTS5 (prerequisite of :65-73) | none by itself; makes speed claims and targets possible | a restarted, quiet Mac (the maintainer) | S (one command, MB :16-18) | **owed** (MB :647; `03-next.md` :28-29) |
| 5 | Benchmark extensions (:65-73): 4-core 8 GiB Linux, reads during writes, time until searchable, fuzzy counts | measurement only | item 4; the maintainer's word on hardware (plan E10 :55); a concurrent harness (#28 review :369-370) | L | **mostly done** as S7-T3 and S7-T4 (MB; FTS5). The fresh build's peak is **queued as S6-T49** (branch `task/S6-T49`, filed 16 Dec) |
| 6 | Bounded fuzzy fallback with an indication (:78-79) | speed on mistyped words; **risks quality** (answers change at the bound) | a capability at 6b (contract: a new indication); item 1's decision; scored on the 181 and the 58 | M | not queued; outside S6-T48's ruling 1 |
| 7 | Reduce a one-edit write; delta only if targets are missed (:84-87) | bytes written per edit (166.9 MB against 0.3 for FTS5) | a write target (S7-T5's gate, plan :294-296); items 2, 3, 4 | L to XL | **deferred** (plan :137-138; #28 review :365-367) |
| 8 | Evidence contract: scope, kind, time, navigation apart, three coverage statuses, byte budget (:17-27) | quality (17/38 and 23/38 as asked, LCS :469-471); bytes to the model | D5 (6b); D4 for passage parts; D8 for held-out claims | draft M, build L | **queued: S7-T5, S7-T6 onward** (plan :125-126); not filed |
| 9 | One default MCP evidence tool (:12-15) | fewer tool descriptors in a model's context; engine speed unchanged | S7-T5 at 6b; a contract minor version | S | **partly done**: `searchd mcp --baseline` (`mcp-server.md` :67, :180-186) |
| 10 | MCP stdio client tests; parity of CLI, JSON-RPC and MCP (:28-32) | quality held | nothing | none | **done**: `tests/mcp_client.py`, `tests/test_mcp.py`, CI `checks.yml` :177, :309; CLI against tools is S7-T5's gate |
| 11 | Bytes of MCP's two copies, measured apart (:32-35) | bytes into the model (host side) | nothing | S | not queued (`scripts/mcp_overhead.py` measures time only) |
| 12 | First acceptance slice of invented fixtures (:37-47) | holds quality | S7-T5's draft; an author and a freeze (plan E1 :46) | M | **largely covered** by S7-T1's 58 cases (LCS :680-708) |
| 13 | Fresh blind held-out cases (:52) | lets a held-out quality claim be made | D8 | M | **open as D8(b)** (plan :236-246) |
| 14 | Checksum-verified CLI releases, clean-machine install (:91-94) | none on the aim | the maintainer's release decision (no D-number) | M | not queued; ADR 0002 :26-27; CI builds but publishes nothing (F10) |
| 15 | S7-B1 text units, then PDF/DOCX (:95-98) | none on the aim | D5; D1 and D3 for S7-B2 | L | **queued: S7-B1, S7-B2** (plan :128-129) |
| 16 | Enterprise: work bounds, bounded concurrency, opt-in vectors (:99-102) | none measured | CAP-21's decision; "managed" is against the #28 review | L | **CAP-21 Proposed**; identity from the host exists (FR-13) |
| 17 | Exact-first alternates benchmark (:102-104) | quality, perhaps | D7 | M | **open as D7** (#27), "not now" (plan :224-235) |
| 18 | Shadow rewrite-plan cache (:105-111) | speed, but nothing measured to save (plan :282-289) | D6, D7, a count of repeated requests (plan C6 :189) | M | **open as D6**, "park" (plan :216-223) |

For the stated aim the order the evidence supports is:

1. Item 1 (the maintainer's yes or no on S6-T48's trade).
2. Items 2 and 3 (D9 and D10, the largest byte and disk effects these tables show, with quality held by
   construction).
3. Item 4 (the owed quiet rerun, so that speed can be claimed at all).

Item 6 is the only one that could lower quality. Items 9 to 18 are about adopting the engine or adding scope, not
about speed.

## Not checked

- GitHub's four checks on `1be064d9`: not read (taken from the brief; no outside service was used).
- Whether the second part's code of S6-T48 holds the first part's 8.2 MiB. The task marks the footprint figures as
  first-part and not counted (T48 :396), and the second part's footprint was not re-measured there.
- The MCP specification's advice on emitting structured content together with a text copy (doc :32-35). That point
  is from the reviewer's knowledge, not checked against the specification.
- The CPU and memory of GitHub's hosted Linux runner, relevant to doc :66's 4-core 8 GiB profile.
- Whether the commit was written by an agent (it is authored by the maintainer's account).
- No build, suite, timing or phone measurement: none is needed for a one-document change.
