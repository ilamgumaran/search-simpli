# Independent peer review of S8-T6: design, specification and proof

**Commit read (git rev-parse HEAD): `9e3f2e558339097a9e08cafdeb17c84c663455b8`** — branch `task/S8-T6`. 23 December 2026 (Eastern). The task's Report heading was empty at this commit. The PR is based on main, not the reviewed task branch.

**Reader:** OpenAI ChatGPT (independent of the authors). Exact serving model identifier and revision are not exposed to this review session; I cannot truthfully name a version or claim the colleague audits used different models. Four independent audit passes assisted with the specification/probes, test traceability, source claims, and storage/scale. The author named in the draft is Claude Opus 5.6. No decision has been approved.

**Verdict: not fit** to cut build tasks or approve as an interoperable specification until the High findings are resolved. Some isolated preparatory work can proceed. The green suite is not proof of the stated invariants.

**Read:** vision README, governance (§6 especially), decisions, numbered specification and schemas/model/vectors, design and order, test plan and registers, both earlier reviews, S8-T6 rulings, and the current source, public contract schemas, format docs and tasks cited below. The audits together covered these areas; vector manifests were counted and run rather than manually re-deriving every vector. The previous findings were used as a baseline; a repeated topic below identifies a remaining or wrongly mended problem, not simply the older objection.

**Ran:** Python 3.12.16. `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_vision_spec_vectors tests.test_vision_traceability` — 41 tests passed, 24.935 s on my run; independently 41 passed, 30.622 s. 364 public spec vectors, 20 kinds, 133 distinct rule IDs named; 176 rules counted by numbered-rule headings. Separate invented Python probes against the frozen model and schemas (results and reproducible inputs below); arithmetic on reorder/rounding and wire cover size. No Zig build or engine performance run. No real device or network run. No judged held-out question, expected answer or outcome reproduced. External primary sources inspected for the proposed alternatives and governance §6 source sample (table below). Abstracts or relevant extracts, not all full papers.

Every item is a proposed correction, not a ruling. The test tables name proposed tests, not tests that already run. File references below are repository-relative, with spec schema/model names relative to `docs/vision/spec/` and design/test-plan names relative to `docs/vision/`.

## Findings, by weight

### High

#### H01. A2's four-unit ranking bound is not true in general

`design/plan-and-scoring.md`, "The kernel", "What changes once", proof 2; `order.md` A2; VT-PLAN-04. The earlier review tried a single moved word at up to 32 words. The actual change moves *all* folded groups from the end to their original positions. Here is a different test: one million passages, both A and B of length 100 and mean length 100, one rare word with df=2 and tf=1 in both, 24 grouped words with df=999999 and tf=(2,1) in (A,B), and 10 groups with df=1000000 and tf=(1,2). Fill the remaining lengths with non-query terms. The 34 grouped words precede the rare word in the typed question. Old sum begins with the rare word; new sum ends with it. The group weights used here are the typed member's 1.0. The model's binary32 operations give:

| Passage | Old score bits | New score bits |
|---|---|---|
| A | 414e6365 | 414e6370 |
| B | 414e636f | 414e6363 |

Old B wins by 10 ULP; new A wins by 13 ULP. This is an arithmetic counterexample, not a measured engine query or held-out result. It does not require changing the logarithm or title rule. Reproduce in the reference model (`import model as m` from `docs/vision/spec/reference`):

```python
import math
N = 1_000_000
def idf(df):
    x = m.add(1, m.div(m.add(m.sub(m.f32(N), m.f32(df)), .5),
                       m.add(m.f32(df), .5)))
    return m.f32(math.log(x))
def c(df, tf):
    return m.contribution(idf(df), tf, 100, 100, m.f32(.75), m.f32(1.2))
def sum32(xs):
    s = 0.
    for x in xs:
        s = m.add(s, x)
    return m.bits(s)
big = c(2, 1)
a = [c(N-1, 2)]*24 + [c(N, 1)]*10
b = [c(N-1, 1)]*24 + [c(N, 2)]*10
for xs in (a,b):
    print(sum32([big]+xs), sum32(xs+[big]))
```

**Mend:** withdraw the universal near-tie claim. Decide whether to preserve historical addition order locally until a scored migration is approved or set an explicit numerical-error/quality envelope plus a report of *all* changed ranks by class. Expand VT-PLAN-03 beyond eight groups and add skewed contributions and adversarial rank pairs. Do not loosen the acceptance test just to pass a new implementation (principles 2, 10).

#### H02. C1 cannot compute scoped completeness from the proposed metadata

`design/evidence.md`, "Filter", "What the index stores of files it did not search"; VT-EVID-01/02/03. `not_read` stores only a per-root count by kind, never path, labels per file or modification time. Construct two roots with one ignored image each, under `alpha/` in one index and `beta/` in the other. The root counts and searchable files can be identical. A filter `path_prefix=alpha/` must return different unsearched count/completeness; no function of the stored count can decide which. The same holds for an exact path list and a time window. If a root is visible but a file has stricter labels, this aggregation can disclose a hidden file. Counting prior text for an unreadable changed file also conflates searching stale and current text without freshness at the passage. **Mend:** store an authorization-scoped, filterable manifest of unsearched states (explicit storage and update cost) or mark coverage unknown for any filter not representable by the aggregate and make `require_complete` fail closed. Include last-read generation on stale passages. Add paired folders with identical aggregates and opposite scope/label/time membership, and a change-to-unreadable case.

#### H03. B3's lease pseudocode loses a live borrow

`design/memory-and-handle.md`, "Safe while questions run". `Kept.take` uses the existing pointer only if `not dropped`; otherwise it creates a value and sets `pins=1`. Thread A holds old P with pins=1, `ss_trim` marks dropped, B arrives, makes Q and overwrites pin count. A returns against Q; either it frees Q under B or loses P, depending on implementation. The prose below says B instead reuses P and clears dropped. Both cannot be implemented literally. Distinct table locks also do not serialize reservations against the *one* kept-byte ceiling; two simultaneous constructors may each believe the same space remains. No API signature says which allocator owns an over-budget, per-question-only table. **Mend:** write checked state transitions (reuse and cancel-drop or distinct versioned leases), give returned leases identity and ownership, reserve bytes before construction against a common handle allocator, and release reservations on failure. Add a barrier-driven A/trim/B/release test, concurrent two-table reservation at an exact cap, and trim/prepare/close races. Random 60-second tests alone are not a substitute.

#### H04. E2 cursor encoding and identity cannot both work as promised

`design/several-indexes.md`, "Pages", "The calls"; SPEC-MSG-07, SPEC-PLAN-03/21. The cursor is "canonical JSON" under SPEC-MSG-07, which is a non-JSON hash preimage, not a transport encoding. The actual reference `model.canonical({"place":[1.25],"groups":[["x",1]]})` emits `{"groups":[["x",3ff0000000000000]],"place":[3ff4000000000000]}`; Python `json.loads` raises JSONDecodeError. A wire decoder would have to invent a parser. E2 also allows changing `top_k` across pages, but the plan digest includes `k` (model.full_plan/plan_id), so SPEC-PLAN-21 rejects the old cursor under the changed plan. A local cursor hashes the plan and local fields but does not bind the rights directly; same data, different labels could make old group counts hide newly visible results. **Mend:** specify an actual UTF-8 JSON cursor codec, strict canonicalization only for hashing, identity fields including permitted scope, set names, rights, versions and snapshot; choose fixed k or define a separate pagination identity explicitly. Test round trip, rights change, k change, empty/no-more page, altered cursor, same paths in different indexes. No new network obligation for a local-only cursor.

#### H05. C2 is not yet a complete packing algorithm

`design/evidence.md`, "The call", "The steps" 3–8. `max_passages` is a public limit (1–200) but the loop selects 200 per channel, takes turns and never says when the output reaches max_passages. Example: max_passages=1, two good disjoint pieces fit in bytes: step 7 admits both. A bridge touching two prior pieces must merge all three, but the prose tests the next pick against one piece; final cost and ordering can disagree. First pick too big: even its best line may be longer than max_bytes, so "lines around the best line" cannot obey the byte limit with a whole line and some evidence. The design does not specify byte accounting for line separators, UTF-8 boundary, tie-breaks across questions/channels, reset of 16 failed-fit tries, or what counts as one passage before versus after joining. Also a copy normalized for whitespace can have different line offsets in another file; `also_in` lists paths only, not root, version and locators. **Mend:** define deterministic state machine for pick admission, transitive union and cost, counting before/after cap, failure/skip on one overlong line or explicitly typed subline byte locators; bind each origin to actual retrievable source+revision and scope. Add small exact cases for each and independent byte/citation oracle. Keep filename matches navigational only.

#### H06. A malformed cursor can crash a conforming receiver or bypass its cap

`spec/04-plan.md` SPEC-PLAN-21; `spec/07-merging.md` MERGE-09,17; `schemas/search.schema.json` after.groups; `reference/model.py` check_plan/first_k. Earlier finding 11 was fixed for null place score and duplicate groups, not for group entries. Clone public vector V-PLAN-045's plan and replace `after.groups` separately with `[["v1","bad"]]`, `[["v1",-1]]`, `[["v1",true]]` and `[["x",101]]`. All four are accepted; `[[["list"],1]]` raises an unhandled TypeError (unhashable list). The cap is one in the original plan; 101 cannot have been legitimately shown, and negative counts defeat it. The schema constrains arrays to two elements but not their types; first_k compares the counter to the cap. Wrong-plan cursor and duplicate group names correctly refuse in controls. **Mend:** require canonical string group, integral non-boolean count 1..most, distinct names, and no group counts when cap absent. Refuse malformed inputs with invalid, validate actual page remaining count, test exact limits and malformed types in another implementation.

#### H07. Equal whole values are treated as two groups and two facet buckets

SPEC-DATA-07, SPEC-MSG-07, SPEC-PLAN-17, SPEC-MERGE-06,15; `reference/model.py` group_of and _leaf_facet. The protocol canonical hash treats 1 and 1.0 as one numeric value (both are integral). The model uses json.dumps to create group keys instead. In an invented partition p with two documents a and b, declared whole points values 1 and 1.0, shelf plan k=2, group_cap {by:points,most:1}, the word list contains both a/'1' and b/'1.0'. A facet on points returns [['1',1,1],['1.0',1,1]] rather than one bucket with 2. Both break commerce variant caps/facets and can differ by language serializer. **Mend:** use a typed canonical representation for group/facet value identity, specify its treatment of integral floats and nulls, no collision with tag strings, test identical numbers with different JSON spellings, large/negative values and facet merge across partitions.

#### H08. Coverage validation permits misleading bounds, invalid counts and duplicate channels

SPEC-ANSWER-02/10/14/15 and MERGE-08,16; `reference/model.py` check_answer, could_missing_change. Mutated public reply V-MSG-006: append duplicate words list; set documents_known=0/documents_covered=100; duplicate its missing row and adjust late and known sums; set missing_bound.bound=0 despite its positive named bound; reverse the list; list the primary partition in also_at. Each passes check_message. The bad bound fed to could_missing_change with a last score of 1.0 returns 'no'. Wrong/unknown field correctly refuses, so this is missing semantic validation rather than a non-running parser. For list rank and requested channel validation the receiver needs the plan; the generic schema lacks that context. **Mend:** bind response validation to expected child, sent cover and plan; validate exactly one list per requested channel, no duplicates or primary in also_at, non-increasing ranking order under plan comparator and proof/citation shape; require distinct missing identities and compatible state counts, covered<=known, and bound>=every named bound. Compute conservatively when unreported bounds cannot be checked. Add vectors driving each malformed child into invalid coverage while retaining valid siblings.

#### H09. Equality of lists in ANSWER-13 is still too broad

SPEC-ANSWER-13/15 and SPEC-MERGE-13. The earlier fix bound the promise to labels. A caller uses the same shelf plan (k=1) and one partition with one unlabelled document. `search_partition(plan,p)` gives one hit with score 0; `search_partition(plan,p,beat=1.0)` gives zero hits. Both have the same plan_id, data_digest, rights, no partial, and why_not_exact=[], because beat is explicitly permitted by MERGE-13 and is outside the plan. One cannot compare leaf lists on these fields alone. **Mend:** restrict equality promise to final exact lists with identical effective scope, coverage, retrieval parameters, list/cap semantics and without envelope pruning, or bind all relevant envelope state in a second digest; tests for beat with equal score, no matching lists, short list and different rights. Do not turn the intended optimization into a false equivalence test.

#### H10. The test tools arrive after their first consumers

`test-plan/to-build.md` TB-01, 05, 06, 08; `by-step.md` A0, A1, A2; `data.md` D-PHONE; `design/order.md`. A0 VT-CUT-02 requires a three-way cutter comparison but TB-01 starts at A1 with numbers/scoring (cutters are not listed in its growth plan). A1 VT-KERN-01 requires all builds of VT-BITS-01, which includes two phone targets; TB-05/06 are first needed by A2, and A1 explicitly says no phone. A2 requires VT-PHONE-01 on D-PHONE before B1, but TB-08 has B1 as its first consumer. The optional parallel order can leave A2 with no reproducible corpus. A1 can stop and be absorbed into A2, but A2 says A1 is a prerequisite without defining completion-by-refusal. **Mend:** explicitly move cutter test harness and independent implementation ahead of A0 or separate it; establish TB-05/06 and D-PHONE before any promised comparison; specify whether A1 is tested only on hosts or is gated by phone runs; name the A1 no-gain dependency outcome. Resolve the declared tools/steps mechanically.

#### H11. The evidence tests do not test all the evidence promises

`test-plan/by-step.md` VT-EVID-04, 06, VT-QUAL-05, 06, 07; `by-failure.md` F-91; `data.md` D-EVID; `design/evidence.md`. VT-EVID-04's stated checker checks veracity, bytes, no repeat and prefix, but nothing about the right of the caller to read those lines; F-91's judgement claims a scoped-authorization assertion absent from the actual test. A file containing allowed text next to a hidden line, or an allowed root plus a hidden nested file, can yield a valid verbatim pack that wrongly discloses the latter. Separately, D-EVID explicitly assigns 10% cases with no answer but VT-QUAL-05 asks that "every answer" be on named lines; VT-QUAL-07 asks whether a passage is "passed off as an answer" without an observable rule that would distinguish appropriate navigation/context from unsupported evidence. The quality check gates completeness, not precision (`test-plan/README.md`, quality), so irrelevant but verbatim material can crowd out a reply's important qualifiers. **Mend:** add a rights-and-filter oracle independent of retrieval that checks every returned byte and citation, including adjacent windows and duplicates across scopes. Define a negative case as having no supporting fact; specify explicit negative assertions on evidence support, coverage, navigation and abstention. Record precision and gate qualifier/identifier losses separately; do not count filename-only matches as evidence. A model's actual conclusion is a separate pinned-model evaluation.

#### H12. B1's table/prune instructions still disagree with each other

Places: design/store.md §§1, 2a, 3; design/moving-an-index.md, "The first update after B1"; F-86; VT-STORE-11, VT-STORE-13. This is narrower than second reading finding 2: the ruling introduced per-generation archived manifests and pre-table completeness, but its pseudocode did not finish the transition.

Evidence: The pre-table generation is "complete" if both documents-N and lexical-N exist, yet the pseudocode builds stay from files named by the current table and those each kept generation names, plus its table file. A pre-table generation has no such archived table. With old G=17, first B1 G=18 and keep=2, new G=18's files may all be new. The formula literally has no way to put source-17, profile-17, filename-17, state-17, documents-17 and lexical-17 into stay. An open that read G17's manifest but not its files loses its retained snapshot. This contradicts the explicit statement in moving-an-index.md that the old generation stays as the second one. The proposed test says its expected set is made from the tables, so it risks the same blind spot. Specify canonical files of all retained pre-table generations (including optional sections), not just the pair used for completeness, and independently build the expected file set from the old publication's known bindings. Test first write with keep=2 and no shared sections, then prune; pause an old reader between reading MANIFEST and opening each optional section, then resume, with keep=1 and 2.

Second ambiguity: kinds 8 and 9 (waiting-base and waiting-delta) are class required, §1 says required kinds and each file's length/header are checked at open, but §3 says a missing d3 file must refuse listing and "not the open". Decide separately whether an unsupported kind, missing required file, and corrupt-but-unneeded state prevent ordinary search or only maintenance/listing. Draw the result table for all three kinds, both ds and d3, old/new readers, and every operation. Test missing, corrupt, unsupported individually. Do not accidentally force opening the entire waiting list on each query.

#### H13. The section-header check cannot establish what is claimed

Places: design/store.md §1 and "What guards against F-87"; failure-register.md F-87; docs/manifest-format-v2.md; zig/src/core/source.zig:624–645. A remaining form of second review finding 17: S8-T6 removed the false claim from F-P04, but the store still says the entry's generation and checksum are compared with the file's own header, while promising the seven existing formats stay unchanged except the state.

Evidence: source.zig's header contains kind/flags, sizes, count and checksum, not generation; documents and lexical sections likewise have generation in the external manifest/name, not the bytes (second reading #17; current manifest-format-v2.md, header). F-87's reader cannot distinguish a correct older derived file from a same-size stale one whose entry was also copied. Header checksums cover bytes, not their dependency graph. The design also proposes length/checksum equality to decide files can stay; equality by 64-bit checksum is not proof of equal bytes. Use an explicit immutable identity of the dependency set (e.g. hash of bound document/lexical generations and checksums, with a versioned derived header) for new derived kinds, validate it against the current manifest, and either compare exact bytes or expressly accept a fingerprint collision risk for keeping existing sections. Existing kinds must validate their own actual fields and the manifest binding; no fictional generation header. Add planted stale derived content AND matching stale entry to VT-STORE-06; currently F-87 admits the reader cannot detect a wrongly kept file.

#### H14. The erasable copy still stores and can serve erased bytes in old generations

Places: SPEC-RIGHTS-14/15, design/instance-among-others.md "Copies and their age", design/store.md §2a, writes-at-scale.md §7, F-37, VT-NET-13.
Concrete scenario: A helper holds G1 with a document, and a query handle open at G1. The owner asks to erase. The helper applies a removal, merges the segment, publishes G2 and answers erased (design §Copies). If keep_generations=2, G1 remains on disk; if keep=1, the old handle remains mapped and open by explicit design, answers from G1 even after unlink. Both defeat the statement "remove ... from what it can find and from what it stores" (RULE 14). Current design supplies no erasure barrier, old-handle invalidation or history policy at that step. Normal retention is not the same as erase. This is a concrete addition to F-37, whose general mark/end dates policy does not address local readers and retained generations. Test with a pinned old G1 handle and concurrent fetch/copy, archived tables, backup/retained files and an in-flight response. Stop admission to erased generations, cancel or fence old searches, remove all engine-reachable older files containing the data or honestly report kept/pending with a reason, acknowledge only after this barrier. Explicitly separate ordinary deletion, engine-level removal, and physical flash/backup erasure (not promised by unlinks). Cost: draining readers can delay acknowledgement or cancel long queries; test and label it.

#### H15. The unchanged rights token cannot authorize a wide question or dynamic routing

Places: SPEC-RIGHTS-05 and 07; search.schema.json rights.for maxItems=1000 and cover maxItems=100000; SPEC-MSG-03; design/instance-among-others.md steps 2–3; distributed-search.md §2; VT-NET-07/08.
Evidence: every receiver must be individually named in the signed right; every merger must pass that very right unchanged. Dynamic rendezvous routing chooses children after the asker makes that right. A query using 1001 receivers cannot carry their names, even with no text or results. A million partition cover cannot fit schema's 100,000 and 1,048,576-byte cap. In Python on invented ASCII ids, len(json.dumps(['p'+str(i) for i in range(n)],separators=(',',':')).encode()) gave 6,891 bytes at n=1,000; 888,891 at 100,000; 9,888,891 at 1,000,000. SPEC-MSG-03 already says split covers when too large; it does not say how the root presents the full cover in a bounded wire form, how batches and common plan/rights state bind them, or allow more receivers in one unchanged token. The explicit one-million-leaf test cannot exercise the described wire protocol as one question. Use hierarchical signed cover commitments and audience scopes whose delegation can only narrow, or multiple independently authorized bounded batches with a single final merge and coverage accounting. First use a trusted centrally known static fleet with preallocated ranges. Require an authorized 1001-receiver run, unknown/widened receiver refusal, and actual serialization of every message in the million-leaf simulator (do not allocate by k alone). The costs of establishing audience and routing membership need to appear in the per-question budget.

#### H16. Exact coverage of the assigned partition set is not verifiable from the reply

Places: SPEC-MERGE-08, ANSWER-04, ANSWER-10, ANSWER-14, model.py:960–970; VT-NET-05/11/17; F-77.
Evidence: parent sees only aggregate counts, partition table for retained hits, first 32 missing IDs, and an aggregate digest. A malicious or broken child can answer for an unassigned partition with no hits and claim one skipped. No identifier for skipped partitions is sent. Even honest counts could include a partition twice across levels with no named rows; additive digest cannot validate unknown term/sequence membership. An independent invented probe, Python without bytecode writes:

    import sys
    sys.path.insert(0, 'docs/vision/spec/reference')
    import model as m
    part = lambda p: {'coverage': m.missing_part(p, 'skipped', 0)}
    for parts,covers in [([part('wrong')],[['want']]),
                         ([part('a'),part('a')],[['a']]),
                         ([part('a')],[['a'],['b']])]:
        print(len(parts),len(covers),m.known(m.merge({},parts,covers)['coverage']))

Observed output 1 1 1, 2 1 2, 1 2 1; no Refused. The model's zip(parts,covers) misses length mismatches as well as the identity check for unreported states. Correct length checking first. For exact coverage verification of honest but malfunctioning mergers, add an exact state roster (bounded bitmap/ranges over assigned sorted partition IDs) and prove disjointness, or define aggregate-only replies as attestation and no verification. Signed state roster helps identify who attests; it cannot prove a liar actually searched. Budget roster bytes in admission, test 33 missing, zero hits, duplicated/wrong IDs and mismatched arrays. Current F-77's mitigation detects the duplicate only when a partition is named.

#### H17. Splitting an index changes `find` even when all data answered

T §The rule, `find` row and VT-SET-12 (also test-plan/by-step.md E1/E2). Claim 26. Suppose there are two indexes and each has a matching hit; put the lower-scoring index first. Concatenation returns the lower score first. The existing comparator orders score before path. Even a k-way merge of existing `find` scores fails if computed from different corpus statistics. `find` also globally deduplicates overlapping passages and returns all-file counts from one ranking, so independent copies across indexes change totals. The text's proposed cursor only stores (index, local cursor); current cursor only binds generation, not query or root/label filter (find.zig:317–323). A caller can reuse one on a different query and silently skip its first matches. **Mend:** explicitly call the multi-index host's enumeration local concatenation (different semantics, labeled as such); remove equality gate for rankings and define counts/cursor/duplicates. If users need exact combined `find`, build common statistics and merge with query+scope+generations-bound cursor first. Provide an invented two-index high/low score test, changing query/scope cursor tests, and overlap/copy cases. This matters to language-model evidence navigation.

### Medium

#### M01. The local Plan and its limits have incompatible concrete shapes

`design/plan-and-scoring.md`, "The plan, in memory", `spec/04-plan.md` PLAN-02/08/22 and PLAN address table; `design/several-indexes.md`, "Pages". "In memory none beyond u32 counts" contradicts `asked u16`, `Group.count u16` and `Member.text_length u16`, so a 65536-byte term or 65536 groups cannot be represented however today's entry point handles them. The single b in Plan is not the per-field norms of the specification. The leaf pseudocode checks a must group's absence from the whole dictionary/title only, then offers passage by summed scores, with no per-passage must-group check. SPEC-PLAN-08 requires each hit meet all must groups, potentially via title; only today's all-should case avoids this flaw. The local design excludes roots/both from the message cursor while specification §6 now explicitly encodes both and roots. **Mend:** distinguish local compatibility plan from wire Plan and spell out field maps, bounded conversions and error cases. Include membership and title-only must checks at each candidate. State what A2 builds now and how later wire conversion is total or refuses; exercise maximum and one beyond for each real field before allocation.

#### M02. A2's platform-independent logarithm is a wish, not an algorithm

`plan-and-scoring.md`, "The logarithm"; VT-BITS-02. "A fixed series of additions, multiplications and divisions in f64" gives neither the series nor coefficients, reduction range, error bound, handling of 1/large/subnormal input nor rounding rule for intermediate operations. The promised nearest or exceptions "counted and equal" could pass an inaccurate but equally wrong implementation. Two strangers cannot derive the same bits from this. **Mend:** version an exact formula with bit-exact constants, finite iteration count and input range; define the acceptable error from a high-precision independent oracle, not merely matching platform mistakes. First benchmark prepared kernel alone with old logarithm against A1's gain bar; consider retaining independently authored planner semantics (SPEC-SCORE-14) without claiming identical planner bits.

#### M03. E1 cannot generally claim equivalence to one index when copies and visibility affect counts

`several-indexes.md`, "One plan", "Where a file's hash comes from", proof 2. Counts sum physical copies before merging true doubles. Suppose one shard has document x, another same x and document y. A document appears twice in N and df for x's terms but only once after dedup. A single logical index of x,y counts two, not three. Different frequencies/averages can change scoring of non-copy hits. The proposed lazy hash comparison is only on surviving hits with equal path/lines, so it cannot dedup corpus statistics. Also E1's `Item.group` uses a short hash, `Extra.hash[16]` differs from 32-byte source/spec hashes, and no rule chooses the shared analyser/collection when the first of a set is missing/incompatible. **Mend:** state exactly whether counts include copies as physical documents or are deduped by known ownership; compare against a union with the same identity/weight semantics, separately test replicas/overlap and scope. Specify compatibility choice and partition/table identity, use full digest for equality, or explicitly resolve full hashes on collisions.

#### M04. A1 stop conditions and phase dependencies conflict

`design/order.md` A1/A2, "What I would do first"; `plan-and-scoring.md` proof 1; `test-plan/by-step.md` A1. Order says stop on no gain or different byte. Part a says stop on differing byte or under 5% gain **and** another class slower. By-step requires at least 5% and no other cell fails. A1 may be dropped and absorbed into A2 but A2 names A1 as prerequisite. Otherwise a builder can declare the same measured result both pass and stop. **Mend:** one accepted/no-gain/failed state machine; only A1 acceptance with both thresholds or explicit recorded decision to skip it can unlock A2. Define baseline/control noise, test input and independent measurement once.

#### M05. B3's default resource ceiling is not a bound on the application

`memory-and-handle.md`, "Three kinds of memory"; `several-indexes.md`, "One memory budget for all handles". VD-85 proposes four times the largest measured query at 100k files, but N indexes plus multiple requests can each allocate a full question budget. The base is unbounded relative to phone memory, tables might be rebuilt into concurrent question allocators, and E2 gives static shares without specifying the transition when re-sharing a handle in two sets that already has more pinned than its new share. Default "8 MiB + tables" is not a number. User's requirement is a phone survives resource pressure, not merely that bytes per allocation are counted. **Mend:** specify host/process admission, aggregate live + pinned + scratch limits, what refuses and whether default is opt-in or mandatory, share recalculation and a reservation-release protocol. Compare process footprint under concurrency as well as logical allocated bytes; base too large returns a named limit. Allow enterprise profiles explicitly larger rather than making a local default infinite.

#### M06. C0/C2 quality still does not establish an LLM-ready packet or protect minority classes

`test-plan/data.md` D-EVID; `design/evidence.md` "How it is proven"; VD-83. Cases are stratified across task types, not language, source kind or high-risk conditions. A 10-point aggregate allowance at two budgets and one improvement at 6k could hide a large regression on exact IDs, contradictory revisions, cross-source multi-fact or Tamil cases. The best baseline is only ten passages cut to bytes; measure stronger baseline e.g. lexical top-k + adjacent windows + exact-first caller alternates within same byte and CPU budget. Do not claim model answer gain from retrieval alone. **Mend:** gate exact identifier/number/negation and scoped citation validity first; report paired metrics by sufficiently large strata, distinct evidence recall and evidence precision/citation completeness. Include source trust/recency, duplicates and impossible question classes; measure prompt token overhead and a separately approved pinned-model replay with abstention, no change to held-out data or default based on small groups.

#### M07. Numeric syntax changes acceptance and a valid JSON input can escape refusal

SPEC-MSG-02/05/06; `reference/model.py` read_json, _check_values, _is, serve_fetch. The limit 9007199254740991 is accepted; 9007199254740992 is refused. The same over-limit number as 9007199254740992.0 or 9.007199254740992e15 in JSON is accepted and canonicalizes to the same bits. A positive 5,000-digit integer well below 1 MiB throws uncaught ValueError on Python 3.12.16. Separately V-MSG-007 with hits[0].passage=0.0 passes message check; using the same integral-float passage in serve_fetch raises TypeError for list indexing. **Mend:** define value versus lexical number policy, check integer limits by semantic type including exponent/decimal spellings, distinguish binary32 score range from integer fields, normalize all accepted integral fields before indexing; use bounded parser with numeric parse exceptions mapped to invalid. Test one below/at/above limits, all spellings, long tokens, zero and negative zero.

#### M08. The JSON Schemas alone accept forbidden binary32 weights

SPEC-MSG-06/08; search.schema.json and model.problems. Clone V-MSG-001, set plan.k1=1.2, recompute plan_id and right.plan_id. The repository's ordinary `src.search_platform.schema_check.validate(message, model.schema("search"))` returns []; model.problems returns ['$.plan.k1: not exactly a binary32 number']. The extra restriction is carried by the annotation title:'binary32', which generic JSON Schema validators do not enforce. **Mend:** define the schema dialect and custom validation semantics explicitly, distinguish syntactic schema from cross-field/number validator, publish mandatory semantic negatives in a machine-readable suite and implement them independently. A schema pass cannot be advertised as complete protocol validation.

#### M09. Empty pages and explicit score order are not implementable consistently

SPEC-PLAN-15/21, MERGE-02/09/17; model.next_plan and _entries. `next_plan` with page.used=0 and empty hits raises IndexError rather than end-of-list. Plan order [{by:'score',direction:'ascending'}] and descending both accepted; _entries for ascending adds a second implicit {by:'score'}. SPEC-MERGE-02 order puts score descending, so a stranger can either reject direction on score or interpret ascending (and return a different list) while the model accepts but ignores it. **Mend:** explicit cursor null/no-more and used-count bounds, conditional allowed properties by order kind, normalize exactly one score entry, refuse unsupported direction and test exhausted and empty pages.

#### M10. Private document keys change the cutter

SPEC-PASS-02 (13-passages.md) chooses Markdown by the suffix of the document's key; SPEC-DATA-05 recommends keyed hash for private path keys (the path is a value available under rights). Hash keys have no .md suffix. Exactly the same Markdown bytes become a plain line-window document rather than section-cut, changing passages, counts, scoring and locators. **Mend:** choose source kind or original suffix during ingestion before hiding the key; carry a cutter discriminator in typed source metadata without revealing private path. Vectors: same bytes with plain versus private key must give same cutter/locators if kind is Markdown.

#### M11. C0 freeze criteria disagree with their method and parties

`by-step.md` C0 and VT-QUAL-05, `data.md` D-EVID steps 2–3. The stop is agreement under 85% while the pass is 95% on 40: 34–37 agreed cases pass neither; by-step says the builder writes folder and cases; data requires two different writers who do not build C1 or C2. Only 40 of 240 are checked by both readers; shared wrong judgement could survive for the other 200. **Mend:** define explicit 85–95% remediation and re-audit or one threshold; assign distinct parties before writing and all fact labels an adjudication path; report agreement statistic, denominator and disagreement kinds. The 10-point noninferiority margin in VD-83 is a separately disclosed decision, not new evidence of acceptability.

#### M12. Phone stop rule permits regression, and coverage of releases is inconsistent

`test-plan/README.md` Phones, `by-principle.md` principle 1, `design/order.md` rules for every step. The proposed phone pass compares the *new median* to the *old maximum* of ten; an invented exact counterexample old [10,10,10,10,10,10,10,10,10,100], new [99]*10 passes despite a 9.9-fold median regression. This is not a measured phone result. Also order.md requires four figures for every step; phone table exempts A0,A1,A3,C0,C1,C3,D2,D4–D7,E1 and many more (library bytes only); E2 says both phones per header but E2's data and VT-PHONE-05 use "one phone." D3 gives a 1.33× library bar; it is an explicit resource budget proposal rather than evidence that a third larger would not harm phones. **Mend:** paired alternating same-device measurements with baseline/control noise, a pre-committed noninferiority tolerance and p95/max headroom; specify phone regressions for steps altering search/open/write/memory, and a genuinely offline test of indexing/search; distinguish proposed budgets and measured user tolerances.

#### M13. Traceability is a name checker, not even a check of which step defines the named test

`tests/test_vision_traceability.py`: `test_every_test_id_is_defined_once_and_every_used_one_is_defined` only checks ID sets and unique definitions, not the step/layer claimed; `test_every_relative_link_arrives_at_a_file` discards anchors. Concrete inconsistencies at this commit: VT-LIST-02 says nonclaimed kinds "needs D2 or C4" in one cell, "needs D2 or E1" in the pass cell. VT-PLAN-01 says 123 vectors but its listed kinds have 72+6+15+7+3+12+8 = 123 (correct); a way to keep this correct exists mechanically. `not-testable-yet.md` still says 15 of 170 while the actual count in by-rule is 176. SPEC-PLAN-07's named test tests k boundaries but not a runtime resource refusal to return k; see audit rows. **Mend:** parse the step and layer of every test definition, check against each mapped cell, validate explicit vector IDs/kinds and coverage level, section anchors, and prerequisite graph; preserve manual mutation review of test meaning.

#### M14. Some "not testable" claims are testable negative behavior at the host boundary

`by-rule.md` SPEC-SCOPE-05 says “A freedom, no duty”; actual rule is MUST be able to refuse any question with code only. SPEC-MSG-20's mandatory authenticated encrypted connection is assigned review only; host integration can plant a plaintext downgrade, forged peer certificate, or truncated/reordered stream and assert rejection/no query bytes sent. SPEC-RIGHTS-16's “no instance MUST ever act on what [passages] say” and F-24 cannot prove universal model safety, but a host can check its own separation of quoted content from control input with invented injection strings, and a tool mock that records zero resulting actions. F-64 cannot detect all sync paths, but reorder copying a retained MANIFEST, table and section, remove or replace sections mid-read, and assert either old complete answer or explicit missing/error, never a fabricated “complete” one. Tests can fail these concrete cases without claiming universal security. Add deterministic tests and retain the outside review.

#### M15. Gate for bounded work is absent where it matters locally

`by-rule.md` PLAN-22 and SCOPE-07; `by-step.md` VT-NET-04 only fuzzes bytes under a vague 'work bounded' mark at H1, years of steps after A2 starts parsing plans. VT-MEM-03 uses a budget one byte below need, with 1,000-file fixture; no at-limit, one-over, worst valid plan across 100,000 files, checked cancellation or aggregate simultaneous query allocation. VT-SET-11 checks held bytes against `kept_bytes`, not total per-question transient allocations; E2 implements sets before H1. **Mend:** exercise accepted/rejected plan limits with counters before A2 opens a list, each exact boundary plus one and lower-memory error path. Add a multi-handle concurrent query budget and cancellation accounting test (including one expensive leaf, retry, close/trim while active). State maximum total and observable error; raw bytes fuzz alone is insufficient.

#### M16. A clock reset can turn an old copy into a fresh one

Places: SPEC-RIGHTS-11/12, design/instance-among-others.md "Copies and their age"; F-50/F-70, VT-NET-13/22.
Scenario: copy last confirms sequence 5 on Monday, powers off, then restarts Thursday without contacting owner; monotonic counter starts anew. The rule "time since the serving copy last knew itself to be current ... its own stopwatch" has no durable anchor across reboot or devices whose monotonic counter excludes sleep. It may claim age zero and pass max_age=60. F-50 covers comparing clocks and certificates, F-70 identity restores, not loss of the observer's age anchor. Fail closed on unknown freshness until an authenticated currentness receipt; use suspend-inclusive clock within boot plus persisted boot identity, do not trust wall-clock deltas without a policy. Check boundary 59/60/61 seconds and restart/suspend with wall clock rolled back. Cost: stale-but-usable offline results labeled unknown rather than passing a freshness filter.

#### M17. Scope proof for synced folders is still advisory at the point that does damage

Places: moving-an-index.md "An index folder that is synced or backed up", F-64, generation-lifecycle.md temporary/host rule; F-103 and VT-PHONE-02.
Evidence: host-supplied paths only warn in ss_status; a host can update before asking status, or an alias/symlink can place the index below the synced root under a different path. A mixed-version peer opens B1, old host rebuilds by discarding folder, sync propagates deletions. This is not a new generic F-64, but an unclosed B1 failure even for a host that supplies the synced path if it never performs status. Make a preflight host integration gate: canonical private non-backup directory, resolve aliases, reject open-for-write under declared synced paths before migration, explain no absolute detection of all sync products. Test a pair of invented roots and a declared alias, with a mock sync replicating rename/delete in opposite order. Cost: some users must relocate an index; it stays rebuildable from source data only if the source is actually available. Keep source and index separate.

#### M18. Current vector-only behavior is described wrongly, including an earlier finding's premise

C Scope 07 and S §1 unknown kinds paragraph (claim 1). Second reading finding 16 and S8-T6 ruling 13 treat old vector requests as searching words. Explicit vector-only on zero dimensions returns no results because both channels are disabled; hybrid falls back. `zig/src/tests/query_report_test.zig:199–205` says every mode in its comment but tests only hybrid there. **Mend:** split explicit vector mode and hybrid behavior in the present-engine table and the migration rule; test no vector, zero dimensions and nonempty supplied vector separately in both modes, with a matching lexical term, before introducing new vector storage. A B1 library must refuse explicit vector mode when it cannot interpret the relevant section, including when no vector was supplied, instead of returning silent emptiness.

#### M19. Dart cross-isolate ownership is a proposed new behavior, not today's

T §The Dart package, "A set and isolates" (claim 29). C pointer validity in the same process does not make the package's objects transferable; `SearchSimpli` owns a private pointer and bindings and expressly requires each isolate to open its own. **Mend:** leave calls in the owning worker, send typed requests/responses, and make owner responsible for close/trim; if a shared native handle registry is required, specify/refcount its lifetime, adoption, stale addresses, and disposal and test close versus in-flight reads. Existing C API forbids racing close with any call (`zig/include/search_simpli.h:86–95`).

### Low

#### L01. A0 and phase summary are internally misleading

`design/README.md`, "The engine at the end of each phase" still calls phase 4 "a one-way step, the only one planned", although idea 3 and VD-80 acknowledge subsequent changed forms and optional segments need another migration; this was explicitly a ruling in S8-T6 item 1. `order.md` A0 says four small files in ops; `interfaces.md` lists four future operation additions separately from four moved debt files. Make the scope and migration labels precise. A0's pure move is reasonably cuttable, provided the actual checker and wrappers give the expected equality and the unrelated three-way cutter prerequisite is decoupled.

#### L02. The coverage flag is not an answer-text cut

C Answer 09 (claim 15). **Mend:** define `truncated` as incomplete *ingestion*; evidence text budget is an independent status. Test a fully ingested corpus with answer bytes cut separately from an incomplete corpus with answer text uncut.

#### L03. The vector arithmetic summary omits the legacy fallback path

C Scoring 13/16 (claim 13). **Mend:** represent existing cosine as three running sums, sqrt/divide and f64 overflow fallback; when switching to normalized dot product, test both ordinary and old on-disk vectors, zero length and zero norm, and define whether those older values are retained or refused.

#### L04. An 80-bit locator is not an exact identity proof

T `read_chunk` row (claim 30). **Mend:** use (index/generation, chunk id) for fetching and verify the full content digest/canonical identity for deduplication; do not equate equal chunk ids across independently named indexes. Forced same-id distinct bytes is a useful negative test. No collision was searched for; this is a missing collision-handling contract, not a report of an observed collision.

#### L05. The claimed distinction in carrying spelling variants is overstated

`research.md` §6, "Taken". The earlier review corrected the novelty claim about shared weights but the revised draft says it goes further by carrying variants. [Vespa's significance documentation, Alternative forms](https://docs.vespa.ai/en/ranking/significance.html#alternative-forms) explicitly allows alternate spellings with member weights and group document frequency; the query can supply a significance or frequency directly. Their default takes the largest member frequency, and a union frequency is an option. The complete plan, exact evaluation order, coverage and rights design may still differ; variants plus a weight are not enough to distinguish it. **Mend:** narrow the statement, and compare max versus union counts for exact-first alternatives on a tuning set, measuring extra count work and evidence quality. Do not change the scoring rule without maintainer approval.

## Can the first steps be cut?

This is the design-depth judgement, not a permission to build. In addition to the named gaps, no step may skip its existing approval process.

| Step | Build-ready from the draft? | What the builder would still have to invent or settle |
|---|---|---|
| A0 | Conditional yes | Four debt files and checker rule are concrete; separate unrelated cutter work and define payload parity. |
| A1 | Conditional yes | Existing Bm25Term seed and comparisons are concrete; reconcile stop criteria and test tool prerequisites. |
| A2 | No | Logarithm algorithm/rounding, plan conversions, must semantics, numerical migration gate, per-field norms and limits. |
| A3 | No for general join; yes for a one-list extraction | Resolve duplicate numeric identities, malformed list validation, one-list comparator and exactness envelope before promising a common join. |
| B1 | No | Explicit retained pre-table reachability, header identity/dependencies, known/unknown/damaged section behavior, rollback/readers/crash and sync preflight. Decide waiting list separately by measured device/cost. |
| B2 | No until B1 | State-only writer reuse rule, dependency checks, count vs filter semantics, retained generations and missing-list reannouncement. The byte target is an estimate, not observed on a phone. |
| B3 | No | Lease state machine, global reservation and admission, default bound/resource profile, ABI signatures and allocator/error ownership. |
| C0 | No for freeze; yes for open tuning fixture | Distinct writers and judges, unresolved agreement range, negative ground truth and keeper approval. |
| C1 | No | Per-scope counts cannot be reconstructed from root aggregates; choose file-level accounting or explicit unknown. Define stale evidence and scope tests. |
| C2 | No | Deterministic pack state machine, bounded admission and exact citations, corpus/rights oracles, quality tradeoff and baseline. |
| C3 | No until C2 | Multi-question ordering and negative-case scoring, error/coverage parity, no navigation presented as support. |
| E1 | No | Physical versus logical corpus statistics, incompatible/missing first partition, full-hash identity, independent exact merge/coverage oracle. |
| E2 | No | Actual cursor encoding/identity, budget shares between handles, concurrency/ownership and find semantics; distinguish normalized equal list from partition-dependent metadata. |

## Test-plan audit: sample of 38 rules: whether the named test detects the stated violation

References: SPEC numbered parts and `test-plan/by-rule.md`, named tests in `by-step.md`. "Yes" means a concrete stated check would catch the indicated violation if implemented, not that any engine test ran. "Partial" calls out a missing assertion, input or missing prerequisite.

| Rule | Named test | Audit |
|---|---|---|
| SCOPE-01 | VT-PHONE-01 | Partial: by-rule promises flight mode/index/search/show, but test definition is four figures; add clean independent offline index, no network requests, all operations. |
| SCOPE-05 | none | No: MUST have code-only refusal; send each message, refuse and assert no optional private reason. |
| SCOPE-07 | VT-PLAN-01 | Partial: vector/model options not due until later; add refusal for every unclaimed option and truthful card, not only two plan cases. |
| DATA-01 | VT-VALUE-02 | Partial: value boundaries not declaration schema unknown/missing fields; submit malformed collection declarations. |
| DATA-02 | VT-VALUE-02 | Partial: tests changed declaration, does not test same version reused across restarts. |
| DATA-03 | VT-SEG-02 | Partial: all passages in one segment is different from one partition belonging to exactly one collection. |
| DATA-04 | VT-SET-03 | Partial: join random trees does not prove keys stay stable through moves/updates or duplicate key refusal within a partition as by-rule claims. |
| DATA-07 | VT-VALUE-02 | Yes: crafted decimal fraction rejected, scaled integer accepted. |
| DATA-10 | VT-CUT-02 | Yes conditional on independent cutter and harness existing; compare actual passages, not counts. |
| DATA-12 | VT-VALUE-07 | Partial: no mixed answers proves snapshot consistency, not excludes side from hash/group/cap; test stable hash, increasing per-value sequence. |
| DATA-17 | VT-SET-03 | Partial: random unlike side values show separate results; assert correct canonical digest and null on no side separately. |
| DATA-18 | VT-PLAN-08 | Partial: candidate ranks/channels compared with today; must inspect once-only field on first passage and document—not passage—mean/count. |
| TEXT-02 | VT-PLAN-01 | Yes: another analyser name refused. |
| TEXT-06 | VT-WORDS-01 | Yes for selected folded spellings; mutation of simple vs full folding test. |
| TEXT-07 | VT-PLAN-03 | Partial: lists equal does not explicitly check lengths for unmatched/repeated words; expose counts. |
| PLAN-02 | VT-PLAN-01 | Yes: same ID for omitted/explicit defaults and same result. |
| PLAN-04 | VT-PLAN-01 | Yes for concrete unknown field cases; add nested unknown fields and `extra` with no effect. |
| PLAN-07 | VT-PLAN-01 | Partial: boundaries k 0,1,1000,1001 test validity only; valid k but insufficient work capacity should yield too_expensive, not short silent list. |
| PLAN-08 | VT-PLAN-03 | Yes if forced title-only must-group examples, random trees compare full list. |
| PLAN-13 | VT-VEC-01 | Yes: use mismatched form or model. |
| PLAN-18 | VT-VALUE-08 | Partial: cap property does not define proof of leaf ignoring at_asker or rejecting show>k; paired leaf calls. |
| PLAN-20 | VT-SET-08 | Yes for concurrent state change relative to query, if included counts_version explicitly. |
| PLAN-21 | VT-SET-07 | Partial: property on valid pages and update-between does not contain malformed cursor/order; VT-SET-10 covers other plan but must add duplicate groups, null score, vector cursor. |
| PLAN-22 | VT-NET-04 | Partial: arbitrary mutation won't ensure every boundary hit before work or instrument posting-list opens; too late H1. |
| SCORE-02 | VT-KERN-02 | Yes for forced edges and independent rounding oracle, finite samples cannot prove every permitted input. |
| SCORE-12 | VT-PLAN-01 | Partial: bound arithmetic vectors check computation, not unsafe actual skipped candidates below bound; VT-LIST-03 covers beat, needs rounded-bound forced pruning. |
| SCORE-15 | VT-BITS-01 | Yes if digest over each bit and planted mutation at rare lengths actually changes it. |
| ANSWER-03 | VT-NET-05 | Partial: faults include delay/loss/disorder not explicitly wrong plan ID; inject it and require no result. |
| ANSWER-08 | VT-SET-03 | Partial: random small indexes need >8 true copies individually forced to catch truncate-before-order; by-rule says ten but definition lacks this. |
| ANSWER-12 | VT-NET-17 | Partial: stale known-map simulation doesn't justify complete flag when sender cannot rule out unknown membership; assert UI never displays share. |
| ANSWER-16 | VT-EVID-03 | Partial: equality with/without hidden does not establish correct flag in both; constant none can pass unless specific declared/no-declared and full rights assertions added. |
| ANSWER-17 | VT-EVID-06 | Yes for explicit sentence cases with full and incomplete empty lists; host integration also needed. |
| MERGE-07 | VT-VALUE-08 | Yes: compare with long sort and cap_ran_out if insufficient; test both less-than-k and enough survivors. |
| MERGE-08 | VT-SET-06 | Yes for path vectors duplicated partition and not requested, later hostile nodes are distinct. |
| MSG-14 | VT-NET-05 | Partial: deadline and cancellation scenarios stated but no monotonic child duration assertion in named test; inject 0ms and parent ticks across dispatch. |
| MSG-20 | none | No behavioral test of transport; negative integration possible. |
| RIGHTS-18 | VT-EVID-03 | Partial: response equality w/declared labels cannot catch unauthorized publish outside declared set; add write rejection before exposure and test declarations are independent of actual documents. |
| HW-01 | VT-BITS-01 | Partial: scores/weights digest not answer including tie order, fields and metadata; VT-MACH-01 later checks switches, add digests of canonical whole answers. |

#### Sample of 12 failure rows

| Failure | Named test | Audit |
|---|---|---|
| F-03 fewer than k per level | VT-SET-03 | Yes if tree generator forces more than k in order and a planted half-k leaf fails. All lists shorter than k cannot detect. |
| F-07 ignored unknown filters | VT-PLAN-01 | Yes on invalid operator/unknown cases. |
| F-09 stale counts | VT-NET-05 | Partial: checking merge consistency of one stale ruler doesn't catch ranking-quality losses; already disclosed VQ-07. |
| F-13 unanswered network hidden | VT-NET-05 | Yes on known silent nodes; unknown-map case separate. |
| F-19 page repeats/loss | VT-SET-07 | Yes one long list with stable state, moved on update; ensure more than one page. |
| F-28 stolen key | none | Partial: theft unknowable but revoked/expired key replay can be tested in proposed VT-NET-08; assign concrete negative case. |
| F-32 hidden leak | VT-RIGHTS-02 | Partial: byte equality except generation must reconcile explicit sequence/digest exceptions and no timing bar. |
| F-42 simultaneous replies | VT-NET-16 | Partial: measures work/count only; add burst enqueue, loss and queue/in-flight byte limits under correlated arrival. |
| F-64 sync folder | none | No: simulate non-atomic sync of files, require explicit refusal or whole valid state. |
| F-86 pruned kept file | VT-STORE-11 | Yes on reachable tables, keep 1/2/20/none and readable retained generations. Add already-open handle held across prune and failed sync to distinguish. |
| F-91 unauthorized joined neighbour | VT-EVID-04 | No: stated test lacks rights oracle; see finding above. |
| F-99 too many threads | VT-MACH-07 | Yes if per-question and aggregate bytes actually counted, later F3. |

#### All steps A0 through E2 (22 steps)

| Step | Named test(s) | Does it catch the promised failure? / method issue |
|---|---|---|
| A0 | VT-DOOR-01/02, CUT-02 | Byte-diff and layer checks sound for covered doors; require canonical payload/envelope distinction (CLI vs MCP); cutters tool order blocks test. |
| A1 | VT-KERN-01–03, TIME-01 | Differential and fractions can catch a score bit; 5% speed target is a proposed payoff, not measured support; BITS/phone prerequisite inconsistent. |
| A2 | VT-PLAN-01–08, BITS-01/02, RIGHTS-02/03, QUAL-04, TIME-02, PHONE-01 | Full before/after and exact bits where feasible; protocol-size/refusal boundary not covered until H1; D-PHONE maker late. 4 ULP order rule permits near-tie rearrangement; gate relevant cited passage separately beyond score. |
| A3 | VT-LIST-01–03 | Simple sort is an independent oracle; contradictory not-claimed step labels and no explicit forced equal beat/high multiplicity in generator. |
| B1 | VT-STORE-04–11, 20–22, PHONE-02 | Strong enumerated crash and compatibility matrix; tests after next open/update don't cover already-open readers held across prune; require reader/writer interleavings including close and crash of both. Tests can still only prove process kill, specify whether machine power-loss/dir durability simulated, never call the two equal. 15 MB is a proposed stop metric supported by arithmetic not a field result. |
| B2 | VT-STORE-12–14 | Waiting-only 7.5 MB is arithmetic target with explicit 6.7 MB estimate; repeat all B1 failures with writer sharing. Count status test should force labels, expired/unknown states, and host reannouncement on missing waiting state. |
| B3 | VT-MEM-01–04, PHONE-03 | 60s trim stress and 8h soak are useful; steady last-hour max within 1 MiB may fail benign cache growth or miss transient spikes; bound concurrent aggregate and plot peak/steady separately. 1 MiB tolerance proposed; not justified by measurement. Phone device endings "less often" explicitly ungrounded. |
| C0 | VT-QUAL-05 | Contradictory thresholds/roles and negative cases, see findings. |
| C1 | VT-EVID-01–03 | Plain walk state count/filter oracle appropriate; rights equality can miss constant wrong flag. Test inaccessible inventory inside path/kind/time filter and old meta after host changes (unknown vs zero). |
| C2 | VT-EVID-04–06, QUAL-06 | Prefix/byte/verbatim checks don't prove rights; quality bar and noninferiority conditional on VD-83. Five thousand samples are proposed, not independent evidence of field risk. |
| C3 | VT-DOOR-03, EVID-07, QUAL-07 | Parity of payload and explicit incomplete test work; negative silence scoring undef and no guarantee host won't present navigation as evidence. |
| C4 | VT-VEC-01–04, QUAL-08 | Independent rounding and model mismatch useful; D-PARA only 75 held-out if half of 150, no power check vs expected paired win rate; exact fallback baseline and separately report name/number slices. |
| D0 | VT-QUAL-09, DATA-01 | Baseline has no stop by definition; generator digest checks determinism, not realistic distributions. |
| D1 | VT-VALUE-01–03, QUAL-10 | Fuzz and fresh/update tests catch storage changes; no held-out WANDS split for D1—the same 480 scored for baseline and gain. Keep a blind slice or clearly report exploratory gains separately. |
| D2 | VT-VALUE-04/05, TIME-03 | Independent filter sort catches many errors; D1 unresolved multi-values changes oracle, cannot finalize until settled. |
| D3 | VT-VALUE-06, TIME-04, PHONE-04 | Plain count is right oracle; compare shard facets missing/duplicate data too, not just catalogue. 50 ms and 1.33 library size are proposed limits without a shop/UAT target; timing set synthetic. |
| D4 | VT-VALUE-07 | Good mixed-price concurrency test, but bytes explicitly exclude state (order.md concedes several MB); measure total publish and actual write frequency against real workload. |
| D5 | VT-VALUE-08/09 | 10,000 generated trees vs one sort is a useful falsifier; nested cap tests conditional on owner decision; add forced high-overlap groups and duplicate source IDs. |
| D6 | VT-VALUE-10, QUAL-11 | Worded examples, no ranking gain or unacceptable loss mark as stated; keep exploratory, not release acceptance. |
| D7 | VT-QUAL-12 | Design/header says 100 true rare and 100 misspelling cases, data says half held out. Clarify denominators (held-out 50 each) and preregister sign test on held-out paired discordant cases only. |
| E1 | VT-SET-01–04 | Exact comparison of hit scores/order is useful but header needs answer byte equality while partition-lists/origins and data_digest differ by partitioning by definition; explicitly compare normalized hit identities and evidence vs separate expected partition metadata. |
| E2 | VT-SET-05–12, TIME-05, PHONE-05 | 21 faults cover only one of seven parts at a time; add simultaneous partial/failure and update between plan/run, cursor plan mismatch and all memory (kept + transient) across sets. 1.30 latency multiplier is a proposed target, no measured app benefit floor; test tail latency and aggregate under multiple users. |

No claim here of a real phone or network test. The key missing kind is an independently implemented protocol consumer at the *host boundary*: actual error, permission and incomplete-response behavior (not just agreement of reference/model with implementation). Run a small cross-language leaf/merger/asker plus negative TLS/authorization host harness before making large-scale conformance claims; independent developer must record ambiguities rather than consult implementation.

## Today's engine: claims checked

Read-only inspection on `9e3f2e558339097a9e08cafdeb17c84c663455b8`. References below are paths within the repository and line numbers at that commit. No Zig compilation or execution for these source checks. C = `docs/vision/spec/conformance-of-today.md`; T = `docs/vision/design/today-and-later.md`; S = `docs/vision/design/store.md`. Zig core paths below are relative to `zig/src/core/`; ops and interfaces are under `zig/src/`; Dart paths are under `bindings/dart/search_simpli/lib/src/`. Rechecking correct claims from earlier reviews is evidence, not a repeated finding.

| # | Claim and place | Result | Source and what it establishes |
| ---: | --- | --- | --- |
| 1 | C Scope 07; S §1: a vector search without vectors searches words | **Wrong** | `ops/ops.zig:1136–1170` and `interfaces/abi.zig:312–352` drop the vector but retain the requested mode; `engine.zig:260`, `hybrid.zig:474–499` disable lexical and semantic in explicit vector mode. Hybrid alone falls back to words. |
| 2 | C Scope 07 and Messages 10: unknown tool request fields refused | Right | `ops/ops.zig:99–106,1136–1155`: explicit allow-list and failure, not the schema doing runtime validation. Limited to tool parameters (the RPC wrapper is a different object). |
| 3 | C Data 05: record path is exposed in ranked results | Right | `contracts/tools/search_knowledge.result.schema.json:137–161`: required citation path and line range. |
| 4 | C Data 06/08/09: file SHA-256 for integrity and spotting change | Right | `source_v2.zig:229–252,378` computes and checks stored text bytes; `apply.zig:681–684,1309–1323` validates claimed hash and compares previous hash to decide carry. It is supplied text bytes, not a guarantee about every original external document format. |
| 5 | C Data 15: ranked origin includes path, lines, section and generation | Right | Result schema lines 16–41,137–161,281–291; `ops/ops.zig:1238–1243,1327` emits generation and section path. |
| 6 | C Plan all: `top_k` 1–100, `search_field` content/filename/both | Right | `ops/ops.zig:1136–1155`, positive integer plus upper bound, parsed enum, roots/labels/prefix and vector parameters. |
| 7 | Design memory-and-handle.md limits: candidate depth at most 10,000 | Right | `ops/ops.zig:1146–1147` additionally enforces candidate depth >= top K. |
| 8 | C Plan 25: path-prefix byte comparison | Right | `hybrid.zig:604–607` calls byte startsWith (not component comparison). |
| 9 | Design plan-and-scoring.md: path prefix narrows content candidates not corpus statistics | Right | `engine.zig:288–305` computes visible collection with roots and labels, no path prefix. `hybrid.zig:93–97` filters candidates. |
| 10 | C Scoring 01: rarity uses logarithm in BM25 contribution | Right | `scoring.zig:19–34`: count and frequency f32, @log at line 30. |
| 11 | C Scoring 07/08: body appends groups after plain terms | Right | `fuzzy.zig:397–426`, plain entries fill first, group members appended. |
| 12 | C Scoring 09/11: title adds in byte order and today's tie goes to smaller chunk id | Right | `title_field.zig:553–572,826–836` sorts distinct words, compares ties bytewise by id. |
| 13 | C Scoring 13/16: cosine of binary32 vectors, one running sum | **Wrong** | `scoring.zig:100–136`: dot plus two norm accumulators in f32, square roots and division; overflow on old snapshots invokes three f64 accumulators. This matters for legacy vector ordering and bit equivalence. |
| 14 | C Scoring 14: spelling expansion gives weight 1.0 at distance 1, 0.5 at distance 2 | Right | `fuzzy.zig:34–37`, applied to group members at 315 and 331. |
| 15 | C Answer 09: `truncated` says text was cut | **Wrong as stated** | Result schema 523–526 and `ops/service.zig:919–928`: true when a visible file was given but not fully indexed, not when result/pack text is cut. Different coverage problem. |
| 16 | C Answer 10–15: pending files are counted over scope | Right | `ops/service.zig:923–928` counts only listedVisible pending entries. |
| 17 | C Answer 17: answer policy directs model to say insufficient | Right | Result schema 451–477 requires ground_in_results, cite_path_and_lines and say_when_evidence_is_insufficient true. |
| 18 | C Merging 02: lexical candidate tie is document index | Right | `hybrid.zig:264–267` score descending, tie lower document_index. This is not a portable id. |
| 19 | C Merging 09/10: find cursor bound to generation and refuses stale generation | Right | `find.zig:176–189,267,317–323`; ranked request parser in ops/ops.zig:1136–1155 has no cursor. Scope/query binding is absent in the current find cursor. |
| 20 | C Merging 14: hybrid reciprocal-rank fusion k=60 | Right | `hybrid.zig:32–37,554–565`, `scoring.zig:139–143`. |
| 21 | C Messages 03: 8 MiB RPC line cap | Right | `interfaces/rpc.zig:441`, test at 1790–1793. |
| 22 | C Messages 17: fetching text again checks scope | Right | `ops/ops.zig:908–938` resolves scope and tests visibility for each id; `ops/service.zig:475–504` tests visibleFile before returning span. |
| 23 | C Rights 01/02: require all labels before ranking | Right | `hybrid.zig:93–97,609–623,486–499` both top lists offered only in scope. |
| 24 | C Rights 09/10: one local writer with rising generations | Right | `lifecycle.zig:451–475` acquires writer lock; `generation_alloc.zig:114–134,155–163` enforces floor and current generation. |
| 25 | C Versions 01: explicit named analyzer, title and fuzzy policies | Right | `indexer.zig:24–33` analyzer-v2; `title_field.zig:36` title-field-v1; `fuzzy.zig:29` fuzzy-v1. |
| 26 | T opening rule, find row and VT-SET-12: all operations except search order by path or name one file; concatenation loses nothing | **Wrong** | `find.zig:233–268,782–824` scores then ranks by score descending before path, deduplicates overlapping chunks, pages that whole order, reports file counts and total. A local find in each index need not give the same ranking or deduplication as one index. |
| 27 | T Dart: package checks library contract version and needed symbols | Right | `search_simpli_base.dart:34–60,120–137`, compares contract version before opening. It is the contract version, not the native package release version. |
| 28 | T Dart: unknown warning code kept, unknown FileStatus or ScanStopped throws | Right | `contracts.dart:527–551` unknown fallback; `folder_contracts.dart:28–36,488–496` throw FormatException. |
| 29 | T Dart: handles are addresses and can be sent to a helper isolate “as today” | **Wrong** | `search_simpli_base.dart:79–93,120–137` explicitly prohibits crossing isolates, requires each isolate's own instance and DynamicLibrary, pointer private; no attach/address API. |
| 30 | T read_chunk row: equal ids imply equal path, lines and text | **Wrong as unconditional** | `chunker.zig:367–384` hashes path, start, end and text, encodes first ten bytes (80-bit id). Equal id does not prove equality; it is a locator scoped to its index, not a globally collision-free evidence identity. |
| 31 | S §2a: old generation completeness is document AND lexical name; no eight-generation maximum today | Right | `lifecycle.zig:159–169,265–283,314–328`: both names, keeps min(keep-1,complete), accepts any positive keep. |
| 32 | S one-way section: legacy importer can overwrite unsupported manifest | Right | `generation_alloc.zig:114–134`: any decode error becomes zero for the import floor (still checks other generation names), contrasted with `currentGeneration` 155–163 propagating decode errors; `interfaces/abi.zig:574` exposes import. |
| 33 | Design memory-and-handle.md §what exists today: S6-T48 reduces phone-like read memory, exact device behaviour | Could not check | The document calls this a branch and Mac measurement, not a verified phone outcome. Source branch and physical devices not tested; no phone or target performance claim follows from reading current Zig. |

**Count: 33 distinct claims, 26 right, 6 wrong, 1 could not check.** "Right" here is limited to the wording checked above, not a finding that the entire set of conforming rules or scope isolation is proved. No private/held-out retrieval question, expected answer or outcome was inspected or reproduced in these checks.
## Better alternatives and what would decide

These are options, not instructions to replace Zig/Rust or add production dependencies. The following primary documentation was opened during this review.

- [SQLite FTS5](https://sqlite.org/fts5.html), sections 6.1, 6.8 and 9.2: incremental bounded merging of segment B-trees and tombstones rather than rewriting the entire search structure on each edit. [SQLite WAL](https://www.sqlite.org/wal.html), section 2.2: pinned read snapshot/end mark and checkpoint coordination. Reference design or benchmark, not a required backend: cost is read amplification, tombstones, checkpoint stalls with long readers, and on-disk complexity. Compare the current Zig writer, short state-only format and small delta/segmented prototype under the same 60k/80k waiting and fully read 100k corpora: bytes actually fsynced, p50/p95 read and edit time, peak steady/write/open memory, disk exhaustion, rescan after change, and true generation-retention checks. No network filesystem promise for WAL.
- [Lucene SnapshotDeletionPolicy](https://lucene.apache.org/core/10_5_2/core/org/apache/lucene/index/SnapshotDeletionPolicy.html), snapshot/release: explicit commit pinning prevents retirement while a snapshot lives. An analogous lease is better defined than relying on names remaining while a reader opens files. It costs retained disk and release/expiry policy; persistence must be chosen. Build an independent expected-reachability oracle and pause each reader at every publication/retirement boundary; compare peak free disk, recovery and stale-reader behavior.
- [Elasticsearch consistent scoring](https://www.elastic.co/docs/solutions/search/full-text/search-relevance/consistent-scoring): distributed frequency search first fetches global stats, then searches under them. Start with a local and fixed trusted fleet implementation of the two-phase concept, rather than dynamic distributed fuzzy vocabulary routing: one extra round trip, stats cache invalidation and scope-aware counts versus correct comparable weights. Compare skewed partitions under local stats, exact shared stats, and explicitly labelled rank fusion with paired evidence quality/tail latency, including rare/long fuzzy questions and stale stats. Keep network optional on a phone.
- For evidence, the simpler exact-first retrieval plus bounded caller alternatives and deterministic cited windows is a useful strong comparator. This trades some semantic recall versus model/vector cost and state size. Benchmark the same held-out cases and byte/resource ceilings, including negative and conflicting source cases. Only enable a vector/rewrite cache if fresh, scoped citations and an end-to-end cost benefit survive misses; never reuse an answer from similarity alone.


1. Split the local storage improvement from distributed protocol approval. As in today's keep_generations, existing immutable files and manifest are a good starting point. Make table reachability from all retained roots explicit (mark/sweep with an independent oracle); avoid a second reader for d3 unless the chosen format and tests really pass the phone lifecycle and memory gates. Retaining a rollback-readable old separate index instead of promising an in-place rollback costs disk and catches stale results only if declared read-only with visible "as of" time; measure worst free disk peak, real downtime and source availability on a synthetic synced-folder/offline fixture before choosing. A typed, bounded, optional state format is preferable to making ordinary queries depend on state.
2. Prefer a static sorted partition roster for the first fleet implementation, with words-only bounded batch questions, before dynamic self-chosen trees. Simple array/bitmap states per assigned partition yield verifiable coverage; aggregate-only telemetry does not. A question with no hits remains auditable, and an explicit signed audience or trusted realm-scope authority allows bounded fan-out. Cost: roster state O(n), and updates must be versioned. Decide using measured serialization bytes, per-node CPU, late replies, and recovery under 1,000 and 1,001 actual receiver identities plus synthetic larger bounded batches.
3. Distinguish knowledge coverage from retrieval quality. For LLM/commerce, completeness of the searched set cannot show the right evidence survived top-k/fusion or that price/stock is current. The document already promises a separate stock confirmation and held-out scoring; make "no exact" and "freshness unknown" first-class in API and integration examples, not inferred from non-empty lists. Test a small invented multi-source answer whose required second citation sits below k, and a same-key stock update during pagination, including stale copy, scope and partial/abstention. No need to add an LLM dependency to phone baseline.


## External claims checked (governance §6)

These checks were made against primary sources or an author's paper copy. The result is bounded by the cited section/abstract, not a new evaluation of each system.

| Source named by the draft or checked for this review | Result and limit |
|---|---|
| [Vespa significance](https://docs.vespa.ai/en/ranking/significance.html) | Query-supplied weights and global significance supported; weighted alternatives are also supported (L05). |
| [Solr distributed requests](https://solr.apache.org/guide/solr/latest/deployment-guide/solrcloud-distributed-requests.html) | Exact/global stats with shared and LRU caches documented; this does not specify a universally safe scope-aware cache identity. |
| [Shokouhi and Si survey](https://www.khoury.northeastern.edu/%68ome/vip/teach/IRcourse/IR_surveys/FnTIR_2011.pdf) | Abstract and contents confirm collection representation, selection and merging as separate problems; specific §4.8 comparisons were not independently rederived. |
| [Dremel](https://research.google/pubs/dremel-interactive-analysis-of-web-scale-datasets/) | Author abstract confirms multilevel execution tree for nested read-only aggregation; not proof of the proposed search/rights protocol. Original link in draft could not be opened; use this publisher-accessible page. |
| [Dean and Barroso, The Tail at Scale](https://www.barroso.org/publications/TheTailAtScale.pdf) | Opening discussion explains large-fan-out tail latency, not a guarantee that this engine's budget suffices. |
| [Li et al., P2P Web indexing/search](https://www.eecg.utoronto.ca/~ashvin/courses/ece1746/2003/reading/li-iptps03.pdf) | Author paper's abstract/intro confirm optimistic compromises and within an order of magnitude under assumptions; not an estimate for current phones. Original draft URL failed; alternate copy opened. |
| [Apple TN2277](https://developer.apple.com/library/archive/technotes/tn2277/_index.html) | Archived note confirms suspension disrupts networking; original draft prerelease link failed. It is not a modern OS availability guarantee. |
| [Android Doze/App Standby](https://developer.android.com/training/monitoring-device-state/doze-standby) | Defers background CPU/network on battery; about daily network access for long-idle apps and release from standby on power documented; does not guarantee each app a live responder. |
| [PoisonedRAG](https://www.usenix.org/conference/usenixsecurity25/presentation/zou-poisonedrag) | Paper abstract reports knowledge-base corruption as an attack surface; citation correctness alone does not guarantee truth. |
| [Douceur, Sybil attack](https://www.microsoft.com/en-us/research/publication/the-sybil-attack/) | Abstract supports the difficulty of redundant trust without an identity authority. Does not settle issuance of this protocol's rights. |
| [Zig 0.16.0 release notes](https://ziglang.org/download/0.16.0/release-notes.html) | I/O and synchronization changes, target support and disabled automatic loop vectorization documented. No runtime/compiler test attempted. |
| [WANDS](https://github.com/wayfair/WANDS) | 42,994 products, 480 queries, 233,448 judgments match the handoff; listed fields do not establish a real-time price/stock workload. |
| [BEIR](https://arxiv.org/abs/2104.08663) | Abstract confirms BM25 as strong baseline across 18 datasets and additional model cost; not evidence for A2's ranking bound. |
| [Bruch et al. fusion](https://arxiv.org/abs/2210.11934) | Abstract reports tuned convex score fusion outperforming RRF in the measured settings and parameter sensitivity; compare against both, not an unconditional superiority claim. |
| [Vespa graceful degradation](https://docs.vespa.ai/en/performance/graceful-degradation.html) | Coverage, soft timeout and adaptive timeout are documented, including nodes that pass health checks but miss query deadline. |
| [Elastic terms buckets](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-terms-aggregation) | Documents per-bucket error bound and shard cutoff under stated order; a missing whole partition is a different uncertainty. |
| [Quickwit querying](https://quickwit.io/docs/overview/concepts/querying) | Timestamp/tag pruning; tag metadata only for cardinality below 1,000. A pruning analogy, not proof of safe semantic routing. |
| [Google SRE, cascading failures](https://sre.google/sre-book/addressing-cascading-failures/) | Three retries at each of three layers yield 64 attempts, as claimed; motivates globally bounded retries. |
| [Lost in the Middle](https://arxiv.org/abs/2307.03172) | Abstract supports context-position sensitivity; not evidence that a particular byte-size pack is optimal. |
| [ALCE](https://arxiv.org/abs/2305.14627) | Abstract uses correctness and citation quality separately; relevant to M06. |
| [Anthropic contextual retrieval](https://www.anthropic.com/research/contextual-retrieval) | Reports reduced retrieval failures with contextual indexing and reranking in its experiment; additional inference latency/cost stated. Do not extrapolate to local hardware. |

The four additional alternatives' sources above (FTS5, WAL, Lucene and Elastic DFS) were also opened. No market/vendor benchmark was treated as a measurement of Search Simpli.

## What I could not check

- Actual Zig engine behavior at the proposed interfaces, Zig compilation, power-loss durability or physical-device peaks and app terminations. Source checks are static, and Mac measurements in task documents remain quoted evidence only, not phone results.
- Independent runtime implementation by a stranger in another language. The supplied suite and arithmetic probes use its Python reference, not a separate independent full engine. I did not reconstruct the entire Unicode table or run every cutter combination independently.
- A real hundred/thousand-node fleet or wide network, trusted authority/key system, hostile or sleeping physical nodes, real commerce catalogues with inventory updates, true cross-tenant isolation, or model-grounded answer quality. The scale examples are failures of the stated contract or invented counterexamples, not incident reports.
- Every external research link: I opened the design's named core sources (using an accessible alternate when links failed) and sampled the remaining sources in the table, but did not check all claims of each full paper or each linked page. No mark in research.md has been changed.
- The exact serving model checkpoint label; tool metadata did not supply it. I would not assert a specific version by guessing. The held-out questions and outcomes were not examined or printed in this review.

## What I would ask the maintainer first

1. Is the one-way B1 migration worth taking now? Decide short state-only vs delta after a real in-place lifecycle/rollback and recovery comparison, including inventory reannouncement. Require an agreed failure and retention matrix before format approval (VD-51/52/62/80–82).
2. Must today’s score order remain stable outside an empirically justified envelope? Clarify allowable changes and prefix/title policy, whether separate local compatibility and interoperable scoring versions are acceptable (VD-03/22/50).
3. What does "complete" mean under an unknown, filtered or stale inventory, and will equality/digest leakage of hidden state be accepted? Decide explicit unknown versus storing enough scope metadata and what privacy leak is permissible (VD-04/37, VQ-108).
4. What quality floor and local RAM/CPU/storage budget must be protected, including small hardware? Choose a measured default cap and acceptable evidence noninferiority for each major class (VD-83/85). Let enterprise profiles increase concurrency/resources explicitly. Ask for no new default feature charge without paired lifecycle results.
5. Is the first network a trusted, statically authorized fleet with bounded batches, or dynamic routing across independent authorities? The latter needs an audience/delegation and verifiable-cover protocol, freshness and erase semantics before implementation.
6. Who keeps and adjudicates blind evidence cases (VD-84), and is the first evidence interface's goal passage recall and validated citation or grounded model answers as an additional later acceptance gate?

## The five changes that would improve this design most

1. **Make the protocol safe and implementable from the text.** Add semantic validators for every message and field, complete assigned-cover accounting and exactness identity, correct cursors, numeric canonicalization and rights/freshness. Require a second implementation to pass hostile inputs and independent expected results before claiming interoperability.
2. **Protect phone indexes and existing readers before format migration.** Finish B1's crash/retention/preflight matrix, per-generation reachability and explicit erase policy. Measure realistic waiting-state changes on device; postpone speculative formats whose benefit is unproved.
3. **Make A2 a controlled scoring migration, not a theorem.** Freeze one explicit algorithm, define numeric tolerance and a real corpus/quality gate, keep old APIs and scoped ranking stable unless the maintainer approves new behavior. Start with the smaller reversible prepared-kernel experiment.
4. **Make evidence trustworthy inside a limit.** Authorization-filtered coverage with honest unknown states, deterministic window/pack/citation rules, exact-first recall, meaningful negative cases, blind precision and complete-evidence gates, and separate actual LLM replay. Keep the lightweight mode independent of vectors/network.
5. **Specify resource accounting and an attainable scaling path.** Use safe leases, aggregate budget admission and bounded static multi-index batches first; only introduce dynamic network trees or segments after latency, memory, workload and correctness evidence warrants them. Fix tool prerequisites and test both local/offline and larger profiles.

All five are recommendations for the maintainer. The numbered findings above are the implementation agent's full correction list; the five priorities do not replace it.
