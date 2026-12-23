# Where the engine stands, and what is next (review of 22 Nov 2026)

**Purpose.** Work is paused so reviewers can read where things stand and object
to the next steps before they are built. This page is the state; the
[implementation specification](../plans/2026-11-22-text-search-implementation-spec.md)
is what is proposed. `main` is at `8ffc41c` plus the commit that adds these two
documents. Written by the orchestrator session; every number is measured and
linked to the task that measured it.

## Update, 6 Dec 2026

**S6-T29 Part 2 is merged** (`617a89f`): the library ships ReleaseFast, the
maintainer's choice of 4 Dec ([ADR 0008](../decisions/0008-how-the-library-is-built.md),
Accepted). Each native is about 2.0 MB, from about 1.2 MB; no API, format or
answer changed; Dart 0.13.1. The fast build's own same-build timing run failed
0 of 166 cells in each of three arrangements. One latency guard was re-set by
measurement. For a reviewer: the "Light" row of the objective plan now carries
the new sizes and still reads "Met"; whether it should is the maintainer's.

**GitHub's `checks` workflow was red on `main` from 23 Nov to 6 Dec**,
unnoticed through seven merges, because the merge pattern read only the build
machine's runs. [S6-T30](../tasks/S6-T30.md) is merged (`5bdacd2`) and the workflow
passes again. The causes were trailing whitespace in two documents and two
tests that asserted what macOS does (an error name, and which of two truthful
time-out messages a slow build gives); no engine fault was among them. A
failing Python suite step now prints one public annotation per failing test,
so a reader without a sign-in can see which test failed, and the merge pattern
reads the workflow's result before every merge. One question is left for the
maintainer: whether Linux and macOS should print one error name for a path
that runs through a regular file (today each prints its own, and the test
expects each).

## Update, 3 Dec 2026

**S6-T28 is merged** (`9f3bb63`): a profile per file, plan step H4's first half
(the note's 2a): a small record of what each file holds, stored in a section of
its own, and `profile` and `folder_profile` on every interface; contracts
2.11.0, the Dart binding 0.13.0, CAP-27. Four verifier passes and six reworks.

**It was merged with a timing shortfall the maintainer accepted.** The first
timing run failed 43 of 166 read cells. The cause is the compiler, not the
feature's logic: in the ReleaseSmall library LLVM's machine outliner rewrote
read-path functions once the new code shared the build. Rework 4 took the
profile's analysis out of its reach and 6 cells still fail: five by 2.7 to
3.4 %, one 114.6 µs find by 26.2 µs; every answer is the same. The rest could
not be removed (117 of the read path's 627 functions still differ from the
build before). The writer's side is inside its bar (a full build +0.4 to
+3.6 %). Reviewers are asked about the acceptance, and about the task that
follows it: how the library should be built so that a feature's code does not
move the read path, and what the timing rule should judge
([03-next](../journey/03-next.md)).

**S6-T29 Part 1 is merged** (`740af67`), the task that followed: measurements
and a decision note, nothing that ships.
[ADR 0008](../decisions/0008-how-the-library-is-built.md) is Proposed and the
choice is the maintainer's. Four ways of building the same sources were built
for three trees and timed (eight gated sets, none refused):
- **As today (ReleaseSmall):** 117 to 142 of the read path's functions change
  when S6-T28's code is added.
- **The outliner off (O), by a two-stage build through Zig's clang:** today's
  size, 15 functions change, 66 cells faster and none slower. But the rule
  still fails 13 cells on S6-T28's code, never-run code alone still moves up
  to 21 cells by placement, full writer builds are 3.1 to 4.5 % slower, and
  the build leans on behaviour Zig 0.16 does not promise.
- **The whole library ReleaseFast (F):** no cell slower, 96 faster, the rule
  fails 0 and 1, never-run code moves 1 to 3 cells; about 0.75 to 0.82 MB
  more per native.
- **The read path ReleaseFast (M):** as F, and the layer rule refuses it.

The note also measured the rule's own noise (identical builds fail 1, 2 and 0
cells of 166 as built today, no cell twice) and proposes, without adopting
it, that a cell count only if it fails in two independent sets. Reviewers are
asked which build they would choose and why, and whether that proposal is
enough evidence (two independent pairs) to change the rule.

## Update, 29 Nov 2026

**S6-T24 is merged** (`f5c6715`): pattern search, `scan`, on every interface;
contracts 2.10.0, the Dart binding 0.12.0, CAP-25. The verifier passed it on the
third pass, after two reworks on the time and memory bounds; the timing runs
passed 166 of 166 judged cells. The orchestrator's decisions are listed in the
merge message and in the task file, for the maintainer's and reviewers' reading.

The maintainer said on 29 Nov to start the next pending task. By the order below
that is the small faults S1, S2 and S4 (S5 waits on his answer about the header
text; S3 changes answers and needs a capability note first). A reviewer's
objection to any step still changes it.

**30 Nov 2026, S6-T26:** a query's warnings on every interface is merged
(`a3365a2`): `search_knowledge` over `serve`, HTTP and MCP, the command line
and the Python reference now give the warnings `ss_query` gives, as additions
only. Natives byte-identical, nothing timed; no contract version moved.
Reviewers are asked about two choices: warnings on standard error without
`--json` (most successful queries now write there), and no version step for
an added response field.

**Later the same day, S6-T25:** S1 and S2 are merged (`432d2d2`): `searchd`'s
path failures print one line naming the path, and the README says what `query`
prints. The natives are byte-identical to S6-T24's, so nothing was timed. S4
(refusing a generation number above 9223372036854775807) is built and verified
but **held** on `hold/S6-T25-S4`: its timing runs failed 1 of 166 judged cells,
then 5 of 166 in the one retake the maintainer chose, no cell in both, and he
split the task. The source changes no query or `find` path, so the likely cause
is where the compiler placed the code, which the two size controls did not
cover; that is not proven. A reviewer who can say why the controls miss it, or
how to judge such a change, is asked to.

## Update, 23 Nov 2026

**S6-T23 is merged.** The verifier's Verdict was PASS with findings; rework 1
kept `main`'s rule for the 19 extensions read before 2.9.0, so no indexed file
is dropped; the timing runs passed 166 of 166 judged cells. `main` now carries
contracts 2.9.0, the Dart binding 0.11.0 and CAP-24. The "In progress" section
below describes it as it stood before the merge.

The maintainer said go for one step of the specification: **H3, pattern search**
([S6-T24](../tasks/S6-T24.md)), after S6-T23 merges. The orchestrator settled
H3's open questions in the task file so the build can start; each is reversible,
and a reviewer's objection still changes it. The task writes its design note
first and stops for a reading before any code. Everything else below still
waits for the review.

## The direction

The six objectives of the [objective plan](../plans/2026-11-16-objective-plan.md)
stand. On 22 Nov 2026 the maintainer put one outcome first
([the priority](../plans/2026-11-16-objective-plan.md#the-priority-set-by-the-maintainer-on-22-nov-2026)):
search the files on a device and in synced folders for text, find the files
relevant to a question, and answer from the relevant parts, **very well, before
other formats**. Simple token and pattern matching is the base; semantic
matching and a language model refine it. An index and prepared per-file metadata
are allowed where they serve the outcome.

## What was done since 16 Nov 2026 (series S6)

| Plan item | Tasks | Outcome |
| --- | --- | --- |
| A, B1: a front door and a checked layer boundary | [S6-T1](../tasks/S6-T1.md) | `CONTRIBUTING.md`, the layer checker in CI. |
| C: search a folder with nothing prepared | [S6-T2](../tasks/S6-T2.md) | `searchd search <folder> "<query>"` ([direct search](../direct-search.md)). |
| D: a smaller index | [S6-T3](../tasks/S6-T3.md), [T4](../tasks/S6-T4.md), [T7](../tasks/S6-T7.md), [T8](../tasks/S6-T8.md), [T9](../tasks/S6-T9.md) | Lexical section v3, text stored once, one-byte highlight offsets, state and catalog without repeats ([index size](../index-size.md)). |
| B2, B3: core, operations, interfaces as a structure | [S6-T14](../tasks/S6-T14.md), [T15](../tasks/S6-T15.md), [T16](../tasks/S6-T16.md), [T18](../tasks/S6-T18.md), [T19](../tasks/S6-T19.md) | Sources moved into `core/`, `ops/`, `interfaces/`; a public core API of 86 names in 22 namespaces ([core API](../core-api.md)). |
| Writers | [S6-T13](../tasks/S6-T13.md), [T17](../tasks/S6-T17.md), [T20](../tasks/S6-T20.md), [T21](../tasks/S6-T21.md) | A full rebuild numbers its generation under the writer lock; a caller's stale number is refused ([lifecycle](../generation-lifecycle.md), decisions [0003](../decisions/0003-full-rebuild-numbers-under-writer-lock.md), [0004](../decisions/0004-callers-generation-number.md)). |
| G: LLM follow-ups | [S6-T5](../tasks/S6-T5.md), [T10](../tasks/S6-T10.md) | Warnings under `both` and `filename` (CAP-22). |
| E: semantic, draft only | [S6-T6](../tasks/S6-T6.md) | [CAP-21](../requirements/cap-21-host-supplied-vectors.md), proposed, not approved. |
| H1: a judged set | [S6-T22](../tasks/S6-T22.md) | 181 questions scored for the right file and the right passage ([text-search-score](../text-search-score.md)). |
| Usage testing | [scenarios](../testing/scenarios-engine-2026-11-22.md) | 113 everyday scenarios: 81 pass, 25 surprise, 7 fail. |

On `main`: contracts 2.8.0, the Dart binding 0.10.0, 606 Zig tests (597 pass,
9 skip), the Python suite 616.

## In progress, not on `main`

**[S6-T23](../tasks/S6-T23.md), all the text (H2).** Built on `task/S6-T23`;
a separate verifier is running; the timing runs have not been taken (they need
an awake, quiet machine). It does not merge before both.

What it does: the walk reads every file whose bytes are text, with any extension
or none ([decision 0005](../decisions/0005-which-files-are-text.md) and CAP-24
on the branch); files not read are counted by kind in `not_read`; contract
2.9.0, additive. Measured by the builder on the judged set, complete answers of
169:

| Field | As typed | Query words |
| --- | --- | --- |
| Names and content | 100 → 109 | 109 → 127 |
| Content only | 110 → 120 | 118 → 137 |

**It is not a pure gain.** 30 questions get worse in some configuration,
because newly read files (twelve near-identical logs, one short README) now
compete in the ranking and fill the ten results. Each is listed with its cause
in the task's Report and is owned by step H5 of the specification. Two
behaviours a reviewer should weigh, both reported by the builder: a short file
with one stray control byte is now treated as binary, and a file with a known
text extension that holds a NUL byte is no longer indexed.

## What the measurements say is wrong today

From the judged set's baseline and the scenarios. Each row names the step that
owns it.

| Fault | Measured | Owner |
| --- | --- | --- |
| Text kinds that are never read | 24 of 270 files; 31 questions name an unread file | H2 (in progress) |
| An exact string cannot be searched | `142.50` becomes `142` and `50`; quotes are ignored outside `find` | H3 |
| Nothing says what a file holds | no kind, script, dates or modification time per file | H4 |
| One result per file with names and content | two-passages 0 of 11 | H5.1 |
| Copies and near copies fill the first ten | scenarios; worse after H2 | H5.3 |
| A stale copy ranks first | 10 (typed), 5 (query words) of 22 | H5.4 |
| Answers do not fit a small budget | complete within 4,096 bytes: 9 and 36 of 169 with names and content | H5.5 |
| No signal that evidence is weak | a no-answer question returns results in 11 and 8 of 12 | H5.6 |
| Question words steer ranking; `where` becomes `were` | as typed below query words in every column | H5.7 |
| Warnings reach only one interface | RPC, MCP and CLI carry none | H5.6 |
| Errors do not name the path; a README sentence is wrong; an accent in a file name is not folded | scenarios X01, X02, Q02, finding 5 | small faults S1 to S3 |
| No semantic matches for a `searchd`-built index | CAP-21 not approved | H6 |

## Pending, in order

1. **S6-T23:** the verifier's Verdict; the timing runs; merge. (In progress.)
2. **Review of the specification.** Nothing in it starts until reviewers have
   had their say and the maintainer says go.
3. Then, as the specification orders them: the small faults; warnings on every
   interface; H3 `scan`; H5 collapse and passages per file; H4 profile; the rest
   of H5; the defaults decision; H6.

### Waiting on the maintainer

| Item | What is asked |
| --- | --- |
| CAP-21 (semantic matches, host-supplied vectors) | Read and approve, change or decline; H6's semantic track waits on it. |
| CAP-13 (MCP adapter) to Validated | His reading of the S5-T10 evidence. |
| R09, R10 (11 Nov review) | Each needs a contract decision. |
| CAP-23 (keep two generations from the command line) | Approve or decline. |
| CAP-24 (which files are text) | Recorded as accepted under his direction of 22 Nov, for his review; say if logs or data files should be excluded by default. |
| `init-demo` refusing over an existing index | Acceptable, and should it have its own message? |
| An error code on a Dart import refusal | A contract change; wanted or not. |
| Two C header comments naming old paths | May the header text be corrected. |
| S6-T21's second timing cell | Whether the verifier's pooled view changes his decision to accept it as noise. |
| New defaults after H5 | His decision when the measurements exist. |

### Open follow-ups not in the specification

They stay rows in [03-next](../journey/03-next.md); none blocks the priority:
the remaining D2 items (lazy lexical reader, keeping two generations), delta
sections for `apply`, headroom past 10,000 files, the cold first file-name
query, the `busing`/`bus` miss, the J2 negatives bar, E-02 negative evaluation,
the web build (F), and the consuming application's pin bumps.

## How the work is done (for a new reviewer)

Each task is a file under [`docs/tasks/`](../tasks/) with the rulings, the
builder's Report, a separate verifier's Verdict, and the merge note. A builder
never merges its own work. Changes to the natives are timed under the rule of
2026-11-17 in [ROLES](../process/ROLES.md). A new contract field, format or
interface gets a capability document first ([process](../capability-process.md)).
The layer, requirements, home-path and test-count checks under `scripts/` run before every merge.

## Where to object

- To a **design**: the question lists in the
  [specification](../plans/2026-11-22-text-search-implementation-spec.md).
- To the **order**: its "Proposed order and size" table.
- To the **measure**: [text-search-score](../text-search-score.md) says what the
  judged set scores and what it cannot.
- To **S6-T23** before it merges: its task file and decision 0005 on the branch
  `task/S6-T23`.
