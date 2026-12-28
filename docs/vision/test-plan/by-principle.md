# Tests by principle, invariant and decision

**Status: Proposed.** The eleven principles of the [vision](../README.md), the invariants of the project's register, and for each open decision the measurement that would make us look at it again. Test ids are defined in [by step](by-step.md).

## The eleven principles

| Principle | Tests | What they show, or what stands in their place |
| --- | --- | --- |
| 1. A lone instance is complete | VT-PHONE-01, VT-TIME-02, VT-VALUE-01 | No figure of a lone phone worse after any step; the network part is not in its library |
| 2. Same plan, same data, same answer | VT-BITS-01, VT-SET-01, VT-SET-03, VT-MACH-01, VT-MACH-06 | Machines, trees, settings, threads |
| 3. Nothing is missing in silence | VT-EVID-01, VT-EVID-06, VT-SET-05, VT-NET-05 | Files on one device, parts in a set, partitions in a network. How the principle is worded beside the rule of no trace: VD-37 |
| 4. Every result keeps its origin | VT-EVID-04, VT-SET-02, VT-NET-13 | Back to the lines of the file; owner, term and age of a copy |
| 5. Rights come before ranking | VT-RIGHTS-02, VT-EVID-03, VT-SET-09, VT-NET-08 | Hidden and absent look the same. Time is only reported (VT-RIGHTS-03) |
| 6. The owner decides | VT-NET-13, VT-NET-12 | No copy without leave; a stranger gets nothing. That the default is *nothing* is read in review of the host |
| 7. One owner writes | VT-NET-22 | Old owners, equal terms, a split network |
| 8. Work has a limit | VT-MEM-03, VT-NET-04, VT-NET-20, VT-NET-14 | Memory, a dear plan, overload, battery. `question_bytes` has no limit by default until VT-MEM-03 has measured the need: a gap against this principle, open and named (VD-85) |
| 9. Finding and answering stay apart | — | Review: no step brings a model or a prompt into `core/`; `check_layers.py` names what may be imported |
| 10. Built by proof | — | Review: every step in [by step](by-step.md) has a number, a set, a method and a reason to stop; the orchestrator stops it, not the builder |
| 11. The rules are open | VT-DOC-01, VT-CUT-02 | The vectors run without our engine. That a stranger can build from the text alone: nobody has tried |

## The invariants INV-01 to INV-11

| Invariant | Tests | What they show, or what stands in their place |
| --- | --- | --- |
| INV-01 | — | Review: evidence calls return passages and no written answer; the sentence of a pack is made by rule (VT-EVID-06) |
| INV-02 | VT-EVID-04, VT-STORE-04 | Passage ids and lines survive an update that does not touch them |
| INV-03 | VT-RIGHTS-02 | Both channels, and reading and listing too |
| INV-04 | VT-VEC-01, VT-STORE-06 | Another model or cutter is refused, not mixed |
| INV-05 | VT-VEC-02 | The exact scan is the measure and stays |
| INV-06 | VT-DOOR-02 | No import from outside; the native library links nothing new (`test_native_freshness` and the build) |
| INV-07 | VT-STORE-05, VT-STORE-08 | Versions, bounds, checksums, older folders |
| INV-08 | VT-SET-03, VT-LIST-03 | Ties, in one index and over several |
| INV-09 | — | Review: before and after are in each step's Report; the way back is tried where a step is one-way (VT-PHONE-02) |
| INV-10 | VT-DOC-02 | `check_test_counts.py` shows that tests ran; this plan marks what runs today and what is planned |
| INV-11 | VT-QUAL-05, VT-QUAL-04 | No learned change is planned. The held-out rule is kept for hand-made ones |

## Decisions: what would make us look again

The [decisions](../decisions.md) are the maintainer's and are not taken here. Until he takes them, the texts work with an assumption. This table names for each the finding that would speak against that assumption. *An event* means: no measurement would show it; something in the world has to happen.

| Decision | Look again when |
| --- | --- |
| VD-01 | Phases 1 to 3 bring nothing a user names as better: VT-QUAL-06, VT-QUAL-10, and one real app with several libraries |
| VD-02 | A step is built and its measure is missed twice in a row, in two phases |
| VD-03 | VT-PLAN-04 shows changes of order that no rule explains, or VT-QUAL-04 loses answers |
| VD-04 | People or models take partial answers as whole: VQ-214's trial with a model |
| VD-05 | Two people must write one document at once: a real case, not a measure |
| VD-06 | Two independent parties ask to join. An event |
| VD-07 | A second program in another language passes the suite in less work: nobody is writing one |
| VD-08 | VT-STORE-09 misses 15 MB, or a real library writes over 50 MB for one small change |
| VD-09 | VT-QUAL-06 fails twice: ranking comes before evidence |
| VD-10 | A second builder reports rules he could not read: count of questions he had to ask |
| VD-11 | VT-MACH-05: under 10 % on every real device, then `off` may as well be the default |
| VD-12 | p95 on a weak phone beyond what its user bears, with every fast path on. No number set |
| VD-13 | VT-NET-19: leaves asked grow with the data for questions with required words |
| VD-14 | VT-NET-16: the second channel costs more than half of the bytes |
| VD-15 | VT-NET-16: bytes at a merger over its link's budget at width 32 and k 100 |
| VD-16 | VT-NET-14: a day of answering costs less than the limit the maintainer sets |
| VD-17 | VT-NET-21: refusals so frequent in a mixed realm that answers are useless; count them |
| VD-18 | A method with a proof and a cost under twice the plain one. Reading, not a test |
| VD-19 | VT-NET-16: reading and writing JSON over 10 % of an asker's time |
| VD-20 | A bank asks. An event |
| VD-21 | VT-NET-11: a lie nothing else holds, and that a score would |
| VD-22 | VT-QUAL-04 or VT-SET-01 fails by the title part and by nothing else |
| VD-23 | VT-NET-16: work on each device over twice the arithmetic |
| VD-24 | VT-VALUE-08: `cap_ran_out` in more than one answer in twenty on a real catalogue *(a proposal)* |
| VD-30 | A language in which VT-DOC-01's numbers cannot be written: a few lines in each (VQ-111) |
| VD-31 | A real value over 2^53 − 1. An event |
| VD-32 | VT-NET-21: the same field refused in two moves of a realm in a row |
| VD-33 | A claim of conformance nobody can place. An event |
| VD-34 | VT-NET-09: what the digest tells of hidden changes, written down and judged ([VQ-108](../open-questions.md)) |
| VD-35 | VQ-103's count: the share of partial answers that say `yes` where nothing would have changed; over nine in ten makes it noise *(a proposal)* |
| VD-36 | How often two ages of one document stand on one page, in VT-NET-12 |
| VD-37 | None: wording of a principle |
| VD-38 | As VD-24 |
| VD-39 | VT-CUT-02 with a second builder; or a new Unicode version that changes words in D-J2 |
| VD-40 | VQ-116's count: any question of the project's sets refused by a limit |
| VD-50 | VT-PLAN-07's list for `both` and `filename` with a prefix, and more judged cases of that kind than the six there are |
| VD-51 | The true lines of the d3 reader in B1, against 300 to 400 guessed |
| VD-52 | The first real addition turns out `required`: seen at C4 or D1 |
| VD-53 | VT-STORE-14, and whether the app uses it: a counter in its log |
| VD-54 | VT-QUAL-06 |
| VD-55 | VT-VALUE-09: one differing case refutes it |
| VD-56 | VT-VALUE-07's bytes, at the rate of change of a real shop. No shop has been asked |
| VD-57 | VT-QUAL-10 on one index with files and records mixed, against two |
| VD-58 | VT-VEC-04 |
| VD-59 | VT-PHONE-01 with and without `net/`: library bytes |
| VD-60 | VT-QUAL-08, with a tuning half for the weights |
| VD-61 | VT-PHONE-03 |
| VD-62 | VT-STORE-09, with and without the short record |
| VD-80 | VT-STORE-20, and how many phones still have the release before when an old form ends: only the app can count that |
| VD-81 | VT-STORE-21. A host that asks with a vector and wants words instead. An event |
| VD-82 | VT-STORE-21. A host whose import over a newer index was meant. An event |
| VD-83 | VT-QUAL-06 on the tuning half: over three tenths of the cases differ, and even 10 points cannot be shown |
| VD-84 | Since its answer no log stands beside the set. What shows it: the order of commits, a builder's work fixed before he could have read a case |
| VD-85 | VT-MEM-03: a class of question that needs more than the default |
| VD-86 | VT-DOC-03 and VT-STORE-11: any sequence that loses a file a kept generation names |
| VD-95 | VT-PLAN-04's lists: a pair no cause explains, a judged question worse, or a pair a person can tell apart |
| VD-99 | VT-QUAL-06 by kind: a kind, or the Tamil cases, that loses more than it wins |
| VD-98 | VT-STORE-25; and whether anyone ever goes back one version. An event |
| VD-90 | VT-SET-07 or a real list: a cursor meets the size before 1,000 groups; or hosts report lists that ended because a right was renewed with other labels |
| VD-91 | VT-NET-13 on real devices: how often an age is `null`; if nearly always, demands for an age are worthless |
| VD-92 | VT-NET-13 and the first circle: a key that stays `pending` for days |
| VD-93 | VT-NET-13: a copy whose cuts differ from its owner's though `cut_as` was right |
| VD-94 | A user with more than 1,000 awake instances. An event |
| VD-97 | VT-STORE-24; and a damaged index reported from a folder that the host had named. An event |
| VD-96 | VT-PHONE-01, the old build against itself: its two medians lie further apart than the share, or so near that a smaller share would hold |

## Weakest point, by its author

Principles 6, 9 and 10 are kept by people who read, not by tests, and principle 11 rests on a promise nobody outside has tried. In the last table a third of the rows wait for an event or for a machine we lack. For those the honest sentence is: we would not notice soon that the assumption is wrong.
