# Decisions the design asks for

**Status: Proposed. None is taken.** Part of the [design](README.md). They stand beside [VD-01 to VD-24](../decisions.md), which this design assumes as recommended. The choice of the waiting-list form is S6-T68's own question and is not repeated here.

Each has the design's recommendation and what the other answer costs.

| Id | Question | Recommended | The other answer, and its cost | Needed before |
| --- | --- | --- | --- | --- |
| **VD-50** | Under `both` with a path prefix, today's body statistics count only the prefix; under `content` they count all the caller may see. One plan needs one rule. Which? | The rule of `content`: a prefix chooses, it does not weigh. It is what the documents say of body and title | Keep both rules: the plan needs a second set of counts under a prefix, for ever. Changing scores for `both` with a prefix is avoided | Step A2 |
| **VD-51** | Should the first library that writes the waiting list once also *read* the form with a file of changes (d3), though nothing writes it yet? | Yes, if ds is chosen: about 300 to 400 lines *(guess)*, and d3 can come later with no second one-way step | No: fewer lines now; d3 later is one-way again for every phone | Step B1 |
| **VD-52** | Is the table of sections, with its three classes, the way all later data is added, and is it taken in the same release as the waiting list? | Yes to both: one one-way step instead of one for each addition | Waiting list alone, by a flag: smaller now (S6-T68's 250 to 500 lines), and values then cost phones a second step | Step B1 |
| **VD-53** | May the status answer give the *number* of waiting files without their names? | Yes, as an option of the request. Today every open that is followed by a status reads the whole list | No: the open gets faster, the first listing after it does not (5.9 ms today, 7.3 with ds, at 60,000; S6-T68) | Step B2 |
| **VD-54** | A new operation for evidence in a byte budget, with several passages of a file and copies joined **by default**, and nothing changed in the present operations? | Yes. New behaviour under a new name | Options on `search_knowledge`: one name less, and each default stays off to protect old callers, so few would find it | Step C2 |
| **VD-55** | May the tree apply several caps when they are **nested** (variant within product within shop)? | Yes. It is exact by proof. Caps that cross stay with the asker (VD-24) | One cap only: simpler to explain; a shop with "two per seller, one per variant" pays a longer list | Step D5 |
| **VD-56** | Are prices and stock a small file written anew with each change, instead of numbers changed in place? | Yes: safe against a crash, no half price seen | In place: less writing at a million items (4 to 8 MB a change), but new locking and new crash cases | Step D4 |
| **VD-57** | Do records of a catalogue live in an index of their own, never mixed with files in one? | Yes, own folder, same format. One question can still ask both (part f) | Mixed: one folder fewer; the average length of a product text and of a chapter then share one number, which harms both | Step D1 |
| **VD-58** | May the way 32-bit vectors are compared change once (eight running sums in place of one), before host vectors ship? | Yes. Only imported indexes have vectors now | Later: every phone with vectors sees its scores move. Or 8-bit whole numbers from the start, as the draft specification's model has it: a quarter of the size and equal everywhere by nature; loss of quality not measured | Step C4 |
| **VD-59** | Is the network logic (routing, roles) in the phone's library from the start of phase 6? | No: a build option; joined in when it is approved and its size is measured. The merge core is always in | Always in: one library to test; every phone carries what it may never use | Phase 6 |
| **VD-60** | Words and meaning are joined by rank until a judged set shows better? | Yes, as today (`rrf_k` 60) | Weighted scores now: needs a tuning set nobody has ([VQ-13](../open-questions.md)) | Step C4 |
| **VD-61** | May a host ask an open index to give memory back (caches and tables that can be made again)? | Yes: `ss_trim` | No: the host closes and opens again, and pays the open | Step B3 |
| **VD-62** | Plain ds leaves 15.1 MB for one small change on the phone shape; the roadmap asks for under 15. A shorter record for waiting files gives about 11.9 *(arithmetic)*. Take it into the same step? | Yes: the 40 bytes hold nothing, and a later removal would be one-way again | Plain ds, and a measure of "under 16": nothing new to build beyond what S6-T68 tried. Or d3, about 5 MB, 900 to 1,500 lines | Step B1 |

## Weakest point, by its author

VD-52 is presented as saving phones from steps. It does, if the list of kinds in [the store](store.md) is right about what is `kept` and what is `derived`. If the first real addition turns out to be `required`, the saving is gone.
