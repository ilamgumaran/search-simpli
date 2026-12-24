# Pull request 36 verified: the evidence product design brief (24 Dec 2026)

Verifier: `claude-opus-5-6`. The brief: `docs/vision/reviews/2026-12-24-evidence-product-design-brief.md`, 99 lines, one new file, head `c4aa371a`, merge base `14dc5de9`, one commit behind `origin/main` (`4cfd54a0`). "L" is a line of the brief. Paths are from the repository's root; `V/` stands for `docs/vision/`.

**Counts.** 57 statements about the repository: 40 true, 15 true with a difference, 1 false, 1 not checkable. Relative links: 5 of 5 resolve. Outside pages: 12 of 12 exist, 10 confirm, 2 in part.

**Verdict.** The brief's statements about the repository are nearly all right, and it is careful about what it does not authorize. Its weak side is not falsehood. It asks again for much that is designed or decided, it puts work first that waits on unanswered decisions without naming them, and four of its asks meet a recorded refusal or recommendation without saying so. Two outside links do not carry what the brief hangs on them.

## 1. Statements about the repository, in the brief's order

| # | L | Statement (short) | Verdict | How checked |
| --- | --- | --- | --- | --- |
| 1 | 3, 31, 88 | "The maintainer requested / wants ..." (simple engine; least hardware; papers) | CANNOT BE CHECKED | No page in the repository records these words. The one place to confirm them is the maintainer |
| 2 | 9 | Zig core, a stable C interface | TRUE | README "Interfaces"; VD-07; `zig/include/search_simpli.h` |
| 3 | 9 | Python for reference and evaluation, not a required runtime | TRUE | `V/gap-and-roadmap.md` section 2, row "Python reference" |
| 4 | 11 | S6-T48 = package 0.13.25, merge `c44abb8e` | TRUE | `git log -1 c44abb8e`; ancestor of `origin/main`; `bindings/dart/search_simpli/pubspec.yaml` line 6 |
| 5 | 11 | S9-T9, 519 vectors | TRUE | Counted by script over `V/spec/vectors/*.json`: 18+56+73+135+16+7+60+86+56+12 = 519. PROJECT-STATE: S9-T9 merged as `b531a85b` |
| 6 | 11 | S8-T13, five-year study, merge `145e14b9` | TRUE | `git log -1 145e14b9`; ancestor of `origin/main` |
| 7 | 11 | PR 34, PR 35 and the five-year review are the earlier reviews | TRUE WITH A DIFFERENCE | The files exist. But the brief names neither **answer** (`...-answered.md`, two files) nor either verification (`docs/reviews/2026-12-24-pr-34-...`, `pr-35-...`), where each earlier proposal is mapped and its conflicts are named. PR 33's review is left out too |
| 8 | 11 | D6: semantic cache parked | TRUE | `docs/plans/2026-12-06-local-context-retrieval-plan.md` line 216, "decided 23 Dec 2026: parked"; PROJECT-STATE line 98. **"D6" is also a step of the vision** (steps, synonyms: `V/design/order.md` part D) |
| 9 | 11 | D7: query expansion not now | TRUE | The same plan, line 224. "D7" is also a step (`fuzzy-v2`) |
| 10 | 15 | "following governance" | TRUE WITH A DIFFERENCE | `V/governance.md` exists and says what a proposal carries (section 5, six items). The brief itself lacks the model's name, what it read and ran, what it did not check, rows for the registers, and the principle touched |
| 11 | 17 | Steps A0 to C3, E2, F, H exist | TRUE | `V/design/order.md`, parts A, B, C, E, F, H. (A0 to A3, B1 to B3, C0 to C4) |
| 12 | 17 | A managed cell first, as a start | TRUE WITH A DIFFERENCE | It is only an ask here; L82 says it would change the roadmap. See section 4 |
| 13 | 19 | An "existing S7-T5 and C1-C3 design" | TRUE WITH A DIFFERENCE | C1 to C3 are designed (`V/design/evidence.md`, `V/tasks/C1` to `C3`). S7-T5 is a capability draft still to be written and approved (`docs/journey/03-next.md` line 22); its companion proposal "binds nothing" |
| 14 | 19 | P-1: a list/pack division for a host's reranker | TRUE | `V/reviews/2026-12-24-five-year-durability.md` line 355. Not adopted; a new capability, the maintainer's. The brief does not say "not adopted" |
| 15 | 19 | "One actual MCP integration" is to be shown | TRUE WITH A DIFFERENCE | The MCP server exists: eleven read tools and `apply_changes` (`docs/mcp-server.md`), run by an agent in S5-T10. What is missing is an example, not an integration |
| 16 | 21 | VQ-321 belongs to the lifecycle of evidence | TRUE | `V/open-questions.md` line 138: an entry for each file that is not text, for completeness under a filter |
| 17 | 21 | VQ-326 likewise | TRUE WITH A DIFFERENCE | Line 144: page two of a **set of indexes** after an update; step E2, not the general lifecycle |
| 18 | 21 | VQ-328 likewise | FALSE | Line 146: whether a **copy** may stand for an evidence pick that does not fit the byte budget. It is about packing (step C2). It has nothing on time, revision, deletion or recovery. It belongs under D-B |
| 19 | 21 | VQ-331 likewise (logical export) | TRUE | Line 149: nothing exports a published folder |
| 20 | 21 | An old `ss_import_json` as the writer to fence | TRUE WITH A DIFFERENCE | The hole is real (`V/design/store.md` "The way back"; F-109). But a library already out **cannot** be fenced: "nothing in this design stops them". VD-82 binds only libraries from B1 on. The brief asks for fencing and does not say this |
| 21 | 21 | B1c and C4 write a new one-way format and need a decision first | TRUE WITH A DIFFERENCE | B1c: true, and already has "a yes of its own" (`V/tasks/B1c`). C4: its page wants **no** new one-way flag but kind 12 of B1's table; an older library may still search such an index and not update it. VQ-332 does call the form one-way. VD-58, VD-60 and CAP-21 are the decisions |
| 22 | 23 | D0, D5 are commerce steps to continue | TRUE | `V/design/order.md` part D. D0 is a baseline and no design; D1 to D4 lie between them and are not named |
| 23 | 23 | VQ-113 / VQ-119 | TRUE | Lines 77 and 83: several values of one name; how a record is cut |
| 24 | 23 | VD-55 / VD-57 | TRUE | `V/decisions.md` lines 213, 215: nested caps; a catalogue in an index of its own. Neither taken |
| 25 | 25 | The distributed design identifies poisoned text | TRUE | `V/distributed-search.md` line 412, "Not solved by anyone" |
| 26 | 25 | F-71, F-75 cover trust and disclosure | TRUE | `V/failure-register.md` lines 117, 121: a merger sees what it may not; a helper broken into |
| 27 | 25 | F-82 covers trust or disclosure | TRUE WITH A DIFFERENCE | Line 128: a small question as a lever for load. An abuse of cost, not of trust or disclosure |
| 28 | 25 | F-102 likewise | TRUE | Line 155: a log lets a question be guessed by a plan's hash or a count of one |
| 29 | 27 | An "existing seeing-inside design" | TRUE WITH A DIFFERENCE | `V/design/seeing-inside.md`, Proposed: "Nothing of it exists or ran" |
| 30 | 29 | VQ-329 to VQ-332 are conformance and extension questions | TRUE | Lines 147 to 150: two versions; what a library says of itself; export; a second set of vectors |
| 31 | 29 | VD-10 | TRUE | `V/decisions.md` line 131: 1.0 only after a second implementation in another language passes |
| 32 | 29 | EVO-01 to EVO-06 | TRUE | `V/reviews/2026-12-24-durable-evolution-contract.md` sections 3 to 7 and 9; answered one by one, neither adopted nor refused |
| 33 | 29 | P-3 / P-5 / P-6 / P-13 | TRUE | Five-year review lines 357, 359, 360, 367: named vectors; signature algorithm; Zig rehearsal; the second hand sooner. P-5 is about signatures (before H2); the brief's text never says so |
| 34 | 29 | Before H1 a negotiation for two versions is missing | TRUE | VQ-329 b: nothing says which of two common versions is taken |
| 35 | 29 | Before C4 reserve a representation's identity | TRUE | VQ-332 "Decide before C4's form is fixed"; P-3 |
| 36 | 29 | There is a pinned compiler | TRUE | `docs/process/ROLES.md`: Zig 0.16.0 |
| 37 | 29 | S9-T7's walk is an independent algorithm from the text, not an independent language or author | TRUE | `docs/tasks/S9-T7.md` rulings 1 to 4: Python, plans **without words** only |
| 38 | 40 | "existing store bounds, hardware adaptation, budget rules, B2/B3, F/H" | TRUE | `V/design/store.md` section 6; `V/hardware-adaptation.md`; `V/design/memory-and-handle.md`; `order.md` |
| 39 | 49 | Existing D-LOCAL / J2 suites | TRUE | `V/test-plan/data.md`: 58 cases, 290 questions. J2 "looked at for months, so rules are fitted to it" |
| 40 | 50 | WANDS, 480 questions, "as D0 already asks"; catalogues of 100k and 1M | TRUE | `V/tasks/D0-baseline-of-commerce.md`; the maker is built (`scripts/gen_catalogue.py`, S9-T6) |
| 41 | 52 | An existing held-out keeper | TRUE WITH A DIFFERENCE | The tool exists (`scripts/held_out_keeper.py`, S9-T1; S9-T10 merged at `14dc5de9`). It holds nothing: D-EVID is not written and its place is open (VD-84) |
| 42 | 52 | "No held-out questions, answers ... in the repo" | TRUE WITH A DIFFERENCE | Right for D-EVID to come. The held-out cases of D-LOCAL lie whole in the public repository today (`data.md`, "The keeper") |
| 43 | 60 | "Individually named gates in the existing test plan" | TRUE | `V/test-plan/by-step.md`, VT-... rows |
| 44 | 65 | 519 vectors across roles; not every role runs every one | TRUE | Count as in 5; roles in `V/spec/01-scope-and-conformance.md` section 4, SPEC-SCOPE-08 |
| 45 | 66 | An existing phone-shaped D-PHONE | TRUE WITH A DIFFERENCE | Its maker exists (`scripts/gen_phone_shape.py`, S9-T2). `data.md` still lists D-PHONE under *Missing*, which is out of date |
| 46 | 66 | 24k term-heavy and natural corpora | TRUE | `docs/tasks/S6-T48.md` lines 1579, 1580 |
| 47 | 66 | An accepted 0.13.25 trade | TRUE WITH A DIFFERENCE | Accepted 24 Dec (PROJECT-STATE, S6-T48). The brief never says what it is: first query of a handle 9 to 94 % longer, first `find` 1.35 to 2.2 times |
| 48 | 67 | "B1 write activation" is a gate | TRUE | B1c |
| 49 | 67 | S9-T4 is not full cross-platform format safety | TRUE | Six macOS arm64 libraries, two parts of T-10's three |
| 50 | 71 | H0/H1 gates exist | TRUE WITH A DIFFERENCE | `order.md` H: H0 is a count on paper with **no product code**. Load tests on a "managed cell" are H4, not H0/H1 |
| 51 | 72 | A native freshness stamp exists | TRUE | `native/SOURCE-SHA256`, Dart package README line 276 |
| 52 | 75 | 212.0 to 9.1 MiB term-heavy, 37.3 to 5.9 natural, a Mac's | TRUE | `S6-T48.md` lines 783, 801, 802, 1579, 1580: held **after an open**. After calls of all kinds the highest point is 97.9 and 54 to 84 MiB (same table); the brief leaves that out |
| 53 | 79 | An "owed content benchmark" | TRUE | PROJECT-STATE, S6-T48: "Owed next: the time of `content` against 0.13.24" |
| 54 | 79 | S9 tooling goes on without a ruling | TRUE | `V/tasks/README.md` line 3; `docs/journey/03-next.md` |
| 55 | 82 | Managed cell first would change the roadmap; the plan is circle first | TRUE | `V/gap-and-roadmap.md` phases 6 and 7; `reviews/2026-12-24-research-design-extension-answered.md` section 10 row |
| 56 | 82 | There are "VQ network blockers" | TRUE | VQ-310, VQ-311; F-111, F-112 |
| 57 | 99 | Nothing but the brief changed | TRUE | `git diff --name-status origin/main...HEAD`: one `A` |

## 2. Relative links

Five links, all resolve from `docs/vision/reviews/`: `../../../PROJECT-STATE.md`, `2026-12-24-research-design-extension.md`, `2026-12-24-durable-evolution-contract.md`, `2026-12-24-five-year-durability.md`, `../distributed-search.md`. No link has an anchor. Most identifiers (VQ, VD, F, EVO, P, D-PHONE ...) have no link at all.

## 3. Outside links

Twelve links, opened 24 Dec 2026. All twelve pages exist. Ten confirm what the brief says; two do so in part.

| Link | What it is | Does it bear the brief out? | Read |
| --- | --- | --- | --- |
| Zvec-grep report | Vendor's own run `20260826-095022` | **Confirms, with a gap.** 100 cases; 300 of 300 trials (3 a case); input tokens -37.56 %; tool calls -43.52 %; accuracy 98.67 against 99.00 %; index preparation "measured separately and excluded". See below | Whole (raw text) |
| Zvec-grep protocol | Benchmarks README | Confirms: two agent profiles, everything else fixed, blind judging, repeated trials, no forced use, index apart | Whole (raw text) |
| BrowseComp-Plus | Repository of the benchmark | Confirms "a fixed, curated corpus of ~100K" documents. "Pinned" is the brief's word; the vendor's report pins revisions. The page's converter gives its paper (arXiv 2508.06600) as ACL 2026 Main; the raw README has no such word, so take that as unconfirmed | First 90 lines raw, the rest through a converter |
| arXiv 2505.18543 | "Benchmarking Poisoning Attacks against Retrieval-Augmented Generation" | Confirms. **Preprint**: no comment, no journal entry; one web search found no venue | Abstract |
| arXiv 2104.08976 | "Anytime Ranking on Document-Ordered Indexes" | Confirms. Published: "Accepted to ACM TOIS, 2021" | Abstract |
| arXiv 2211.06030 | "Efficient Immediate-Access Dynamic Indexing" | Confirms, with conversion to a static index. Published: Information Processing and Management, 2023. It is an **in-memory** index on a server; crash safety is not in the abstract, and that is HYP-2's hard part | Abstract |
| arXiv 2410.10813 | LongMemEval | Confirms: temporal reasoning, knowledge updates, abstention. ICLR 2025. About chat histories | Abstract |
| arXiv 2404.13207 | STaRK | Confirms: textual and relational, products among three domains. NeurIPS 2024 Datasets and Benchmarks | Abstract |
| DiskANN | Microsoft Research page | Confirms: a billion points, 64 GB and an SSD. NeurIPS 2019 | Page through a converter |
| SPANN | Microsoft Research page | Confirms: memory and disk, billion scale. NeurIPS 2021 | Page through a converter |
| MCP security guidance | "Security Best Practices", 2025-11-25 | **In part.** Its headings: confused deputy, token passthrough, SSRF, session hijacking, local server compromise, OAuth URLs, stdio in proxies, scope minimization. It bears out "decide on the authenticated scope, not on claimed scopes". It has **nothing** on retrieved text as untrusted data; its one "prompt injection" is by a stolen session. So it does not motivate D-E's main test | Whole |
| OpenTelemetry | Attribute registry, "Gen AI" | **In part; the wrong page.** The link is called "database and GenAI conventions". The page holds GenAI attributes only, and says these "have moved to the OpenTelemetry GenAI semantic conventions repository"; the entries are marked deprecated here. Database attributes are at `.../registry/attributes/db/` (opened; exists) | Text searched, and through a converter |

**The vendor's figures, what the brief leaves out:**

- **About 93 % of the input tokens were cached** (1,551,610 of 1,675,380). Uncached input, by subtraction: 123,769 against 96,659, **22 % less, not 38 %**. The brief itself (L44, L54) forbids mixing cached with fresh tokens, and then quotes the mixed figure.
- "Some cases use more tokens" is **33 of 100**. The median case saves 26 %, not 38 %.
- Index preparation: **9,721 s (2.7 hours)** and **7.9 GB** for 100,195 files, with the embedding model `qwen/qwen3.7-text-embedding` at concurrency 60 (whether hosted is not said). It is outside the token and time figures. For a comparison with a words-only engine this is the main fact.
- The judge is the same model as the agent. Accuracy is at the ceiling, so "comparable" was hard to fail.
- "Its own agent benchmark" is half right: the run is the vendor's, the questions and corpus are a third party's.

## 4. Conflicts, and what is asked for twice

**Conflicts with something in force or recommended.** Principles, rulings D6 and D7, and refusals written in a design page are marked; the design itself is all *Proposed*.

1. **Rust, ripgrep and Tantivy wait for an open decision the brief never names.** D1 of the plan of 6 December asks: "May a Rust toolchain and ripgrep be installed on the build machine?" It is open (`docs/journey/03-next.md`, "Open, the owner's"). L46 makes both comparators the baseline, L79 puts a Rust slice in the first block. The answer to PR 35 pointed at D1 already. `V/governance.md` section 7: another language *in the core* is the maintainer's; a Rust client outside it is not forbidden, only undecided. L29's separate implementer is VQ-17 and P-13, also open.
2. **Managed cell first** (L17, L71) against the circle first (phases 6, 7). L82 admits it as a change; L17 and G8 already build on it. VD-94 is the limit of 1,000. P-14 asks who waits for a phase.
3. **G5's margin "separately for English/Tamil, exact identifiers, updates and multi-source"** meets VD-99 (recommended: reported, no gate by kind) and VD-83 (a margin of ten points overall). By `data.md`, 16 cases a kind give an interval of 22 points; a gate that means something needs about 160 cases **a kind**, 27 to 53 hours of a person's reading each. The brief prices none of this.
4. **G1 "zero unauthorized ... counts, metadata"** cannot be met to the letter by the present specification: SPEC-RIGHTS-04 excepts `sequence` and `data_digest`, which move with hidden documents (VQ-108, open), and VD-37 (how principle 3 is worded) is open. An answer to G1 must name that exception.
5. **D-F's per-request diagnostics** (stage timings, I/O, CPU) against `V/design/seeing-inside.md`: times in doubling buckets, "No single value", no count under three leaves the device, the engine writes no file. A report to the asking host in the answer is another thing than an exported metric; the brief does not part them.
6. **D-H: "a harder query can increase candidate depth"** against VD-12's recommendation (tuning never lowers the effort by itself, only the request may) and `V/design/machine.md` (objectives "choose no scoring, no depth, no k"; refused: "a thread pool inside the core that runs always"; "choosing at each question"). "Per-tenant concurrency" and admission: "The engine adds up nothing over handles" (`memory-and-handle.md`). Principle 2 (same plan, same data, same answer) holds only if the raised depth is in the plan. L31's first half agrees with principle 2 and `hardware-adaptation.md` section 1.
7. **HYP-1 to HYP-3 against choices made for a phone.** Block bounds: "Not built in phase 2 by default ... nobody has measured a need" (`store.md` section 6; the five-year review, choice 26, holds). Delta and compaction: VD-08 "not now", with triggers. Approximate vectors: "Not in this task" in C4; INV-05 keeps the exact scan as the oracle. As research on paper these break nothing; as prototypes they compete with the queue, and INV-09 ("earned by measurement") applies.
8. **A host reranker (P-1)** and `exact`: "A host that sorts results again gives up `exact`" (`V/design/interfaces.md`). The answer needs `order: host`, as P-1 says; the brief does not.
9. **Order of work** (L79 to L82) is a second order beside `V/design/order.md` and `V/tasks/README.md`. It names neither A0 to A2, on which C2 stands, nor C0's 40 to 80 hours of a person's reading, on which G5 stands.
10. **Five-minute install (G6).** No page promises a time, so nothing contradicts it. But no page defines "supported targets" for a clean install either, and a wall-clock pass mark meets the rule of 8 Oct in `ROLES.md` (no single wall-clock threshold **as a test**). It can be a trial by a person, not a gate in the suite.
11. **Papers and an authors' plan** (section 6) are words said in the project's name, and downloads and paid runs are money: both the maintainer's (`governance.md` section 7). The brief says so itself.

Nothing in the brief moves a default, a format or a public interface by itself; it says so three times (L3, L17, L99), and that is true.

**Asked for, and there already:**

| Asked | Where it stands |
| --- | --- |
| D-A budgets, ownership, errors | `V/design/memory-and-handle.md`; `V/design/interfaces.md` ("What must never enter the core"); B3 |
| D-B complete / partial / none, omission fields, effective scope, budget | `V/design/evidence.md` "The call", "What 'complete' means", worked cases; C1 to C3 |
| D-B typed locator | VQ-107, S7-B1 |
| D-C waiting, unreadable, deleted, old generations, synced folder, restores | `evidence.md` table of states; `store.md` 2a, nine rules and the retention model; `moving-an-index.md`; F-105, F-109 |
| D-D one record for each variant; missing values; group counts | PR 34 section 9 with its answer; SPEC-PLAN-17, 19; `V/design/commerce.md` |
| D-E, the marker test in D-F | VT-DOOR-01 ("no word of a question in any log or report"), VT-NET-23, F-38, F-102 |
| D-G old client, refusal, export, rehearsal | VQ-329 to 332, P-6, T-10, VD-82, VD-98 |
| D-H same answer on any machine | Principle 2; `hardware-adaptation.md` section 1; F1's `off` / `static` / `measured` |
| HYP-1 bounds and the hot cache | `store.md` section 6 (blocks of 128, rounded up); S6-T48's cache of 8 MiB, shipped |
| HYP-2 against FTS5 | `docs/engine-comparison-fts5.md` (S7-T4; a quiet rerun is owed); S6-T68's four prototypes |
| G4's crash boundaries | B1b, B1c, T-09, VT-STORE rows |
| L52's method (paired differences, frozen halves) | `V/test-plan/data.md`, "D-EVID in detail" |

**What is new:** a business validity declared by the host, apart from the file's time (D-C); relations between two records, both ends authorized (D-D); the terms of remote embedding (D-E); total cost for each grounded answer, with break-even (L44, L54); a continuation token apart from a page cursor (HYP-4); the extension guide with a trial by an independent reader (D-G, G6); Zvec-grep, LongMemEval and STaRK as comparisons.

## 5. Checks on the head `c4aa371a`

| Check | Result |
| --- | --- |
| `python3 -m unittest tests.test_vision_traceability` | 21 tests, OK |
| `python3 -I scripts/check_no_home_paths.py` | exit 0 |
| `python3 scripts/check_requirements.py` | OK, exit 0 |
| `python3 scripts/check_layers.py` | OK, exit 0 |
| `git diff --check origin/main...HEAD` | clean, exit 0 |
| Trailing spaces, tabs, carriage returns | none |
| Last newline | present |
| Characters outside ASCII | six en dashes (U+2013) in ranges, on five lines. The project's own files in `reviews/` have none; the earlier outside reviews have some |
| Longest line | 1,344 characters; one paragraph a line, as in the earlier outside reviews |
| Commits | four (`38c9c7f0`, `ea483c3b`, `13965130`, `c4aa371a`); **no trailer at all**, so no `Claude-Session:`. The author's model is named nowhere, against `governance.md` section 5 |
| Worktree after the checks | clean |

The checks ran on the head and not on a merge with today's `main`; the one commit between is a record.

## 6. What I would add or strike, most important first

1. **Add the decisions each block waits for.** At least: D1 (Rust, ripgrep), S7-T5's approval, VD-84, VD-83 and VD-99, VD-03/22/50/95/96 (A2, before C2), VD-08 and its group (B1), VD-58/60 and CAP-21 (C4), VD-54. Without them block 1 reads as work that can start.
2. **Cut it to one slice.** Eight parts, four hypotheses, ten gates and a paper track in one design pull request cannot be reviewed. Take D-B with G1, G5 and C1/C2 first; park HYP-1 to HYP-4 and section 6.
3. **Give the answerer the two answer files and two verifications,** and ask only for what they leave open. Strike what the second table of section 4 shows as there.
4. **Mend the vendor's figures:** cached share, 22 % on uncached input, 33 of 100 worse, median 26 %, 2.7 hours and 7.9 GB of index.
5. **Settle G5 with the arithmetic of `data.md`:** either one overall gate with kinds reported, or a count of cases and hours for each kind.
6. **Strike "managed cell" from D-A and G8** until the maintainer has ruled on the order; keep it as one question to him.
7. **Say what fencing cannot do:** released libraries' `ss_import_json` stays open. Name the exception of SPEC-RIGHTS-04 in G1.
8. **Move VQ-328 to D-B,** VQ-326 to E2, F-82 to load; write "decision D6/D7 of the plan of 6 December", since D6 and D7 are also steps.
9. **Replace two links:** OpenTelemetry's (moved, GenAI only; add the database page), and MCP's as ground for untrusted text (keep it for scopes).
10. **Name the author's model, what was read and run, and what was not;** have the maintainer confirm the wishes put in his mouth at L3, L31 and L88.

## What was read, and what not

**Whole:** the brief, twice; `V/decisions.md` lines 1 to 130 (long lines cut at 900 characters); `V/gap-and-roadmap.md`; `V/governance.md`; `V/design/order.md`; `V/design/seeing-inside.md`; `V/test-plan/data.md`; `V/README.md`; `docs/capability-process.md`; the two answer files; `V/tasks/D0`; the MCP page; Zvec-grep's report and protocol.

**In part** (the rows and sections named above, some with long lines cut): the rest of `V/decisions.md`; `V/open-questions.md`; `V/failure-register.md`; `V/design/evidence.md`, `store.md`, `memory-and-handle.md`, `machine.md`, `interfaces.md`; `V/tasks/README.md`, `B1c`, `C4`; the five-year review from line 320; PR 34's review (sections 1, 9, 10); PROJECT-STATE (head and the entries named); the plan of 6 December (D1 to D9); S6-T48, S9-T1, T2, T4, T7, T10; `03-next.md`; `ROLES.md`; `docs/mcp-server.md`; the README. Five papers as abstracts.

**Not checked:** the full text of any paper; the vendor's raw data (its figures are its own word); whether STaRK, SWE-QA, LongMemEval or BrowseComp-Plus may be used here by licence; PR 35's review beyond its headings and first lines; the engine's source; any measurement, none repeated; the whole Python and Zig suites; GitHub's checks on the pull request; what the maintainer said.
