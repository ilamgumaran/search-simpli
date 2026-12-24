# Part 10. Hardware

**Status: Proposed.** Part of the [draft specification](README.md). Nothing here binds a build.

A new processor can do in one step what an old one does in sixteen, and a good engine makes use of that. There is one condition, and this part is not much more than that condition: **a faster way may change when an answer comes, never what it says.** So a phone, a server and a test machine can check each other, and a fault seen on one can be repeated on another.

**SPEC-HW-01.** The same plan over the same data MUST give the same answer to the last bit on every machine, with any adaptation to the hardware on, fixed or off.
*Why:* it is the second principle. Without it no two instances could share one list.
*Test:* every vector, run under each setting the implementation has; for the model here `test_every_vector` is one setting only.

**SPEC-HW-02.** An implementation that adapts MUST be able to run with `off` (one plain way for each piece of work, nothing detected), and with every way it could choose forced by hand (assumes VD-11 as recommended for the names `off`, `static` and `measured`).
*Why:* what cannot be switched off cannot be compared.
*Test:* not testable by vector: by the implementation's report, which names the settings the suite ran under.

**SPEC-HW-03.** A claim of conformance by an implementation that adapts MUST come from runs of the whole suite under `off`, under its default, and once for each way forced, with equal output of all.
*Why:* a faulty fast path shows itself only on machines that choose it.
*Test:* not testable by vector: the runs are the proof. A comparison of the output files byte for byte is enough.

**SPEC-HW-04.** An instance that is weak, busy, hot or low on power MUST NOT lower the effort of a question by itself: it answers fully, answers later, refuses, or sends the part it did with the state `partial` (assumes VD-12 as recommended).
*Why:* a quietly worse answer cannot be told from a good one.
*Test:* V-MSG-010 for the refusal (the state `partial` is tried under SPEC-ANSWER-10); that nothing was lowered shows in the scores and the length of the list.

**SPEC-HW-05.** A list made by a method that may miss results, such as a graph over vectors, MUST carry the reason `approximate`, on every machine alike.
*Why:* it is the plan or the collection that allows it, not the processor.
*Test:* not testable by vector: the implementation compares the method with a full search and shows the label.

**SPEC-HW-06.** The answer MUST NOT depend on the number of threads or on which of them ends first.
*Why:* parts of one machine are joined as instances are, by one total order.
*Test:* `test_any_tree_equals_one_sort` for the joining; for threads, the suite run with one and with many.

How the ways are found and chosen is free, and the vision's [chapter on it](../hardware-adaptation.md) is advice and not a rule.

## If VD-11 or VD-12 is decided otherwise

*VD-11* only changes a default. *VD-12*, letting a device lower the effort, would break rule 04 and rule 01 with it; the answer would then need a field that says how much was lowered.

## What changed from the outline

The outline had no such part. Most of the work is done by the scoring rules, which leave no operation to choice.

**Weakest point, by its author.** Nothing here was run on two kinds of processor. That today's engine gives equal score bits on ARM and x86-64 is itself an open question ([VQ-04](../open-questions.md)).
