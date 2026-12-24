# Not testable yet

**Status: Proposed.** What no test of this project can show today, what stands in its place, and what would be needed. Until then no text may claim it.

## For lack of a machine

| Claim | Why not | What stands in its place | What would be needed |
| --- | --- | --- | --- |
| Equal bits on **x86-64 phones and tablets** | Nobody here has one | The Linux checks on x86-64: the same instruction family, another compiler target | One such device, or an owner who runs the test app and sends the digest |
| Equal bits on **weak or old arm64 phones**, 32-bit devices, other makers' chips | Two phones are at hand | The written order of operations, which no chip may change | A rented farm of devices for a day, with the test app and invented data only |
| **Latency across machines**, of any kind | No machines | None. The simulator's delays are invented | Twenty rented servers for a week; then devices on real networks |
| **A fleet**: a thousand instances, recovery, 1 % killed | As above | The simulator, for counting right, not for time | As above, a realm service, and someone who runs it at night |
| **One question to more than 1,000 instances** | It cannot be said: a right names at most 1,000, and nothing wider is designed (VD-94, VQ-311) | The refusal is tested (VT-NET-03) | A design with a written threat model; then machines |
| **Millions of instances** | No one has them | Arithmetic; one simulated question to a million invented leaves | A product with that many users. It is not a test |
| Behaviour of **a radio, a battery, a sleeping phone** in a circle | No host app carries messages yet | A list on paper (VT-NET-02) | H3's app, and two phones for a week |
| Gain of **kernels no machine here has** (AVX-512, SVE) | No such machine | They are not planned | A server for an hour |

## For lack of people

| Claim | Why not | What stands in its place | What would be needed |
| --- | --- | --- | --- |
| **The text is enough to build from** | Only its author's model has been built from it | Vectors; second readings by the same family of models; a third cutter for part 13 | One stranger who builds a leaf from the text alone, in another language, and writes down each question he had to ask |
| **Answers are good for real people** | All judged sets are invented | Held-out sets, written by others than the builder | Ten households or teams who use the app for a month and mark misses, with their leave, on their own devices |
| **A model answers more carefully** when the pack says what is missing | Never tried | The sentence is made by rule | VQ-214's trial: the same questions with and without the sentence, answers judged by people |
| **Somebody needs a network of instances** (F-65) | No one was asked | A named user before phase 6 | That user |
| **Security** of rights, keys, membership | The project has no such person | Hostile cases in the simulator; what we ourselves thought of | A review from outside, before H3 leaves the project's own devices |
| **A shop's wishes**: synonyms, placed results, what a place is worth | No shop | Invented cases, WANDS | One shop's catalogue and a week of its questions, under a contract about data |

## By its nature

| Claim | Why no test | What stands in its place |
| --- | --- | --- |
| Text that gives orders to a model does no harm (F-24) | Endless forms, and the model is not ours | Text in a field of its own; origins shown; the host's rules |
| Nobody learns anything from **times** (F-32) | A test shows a leak it finds, never that there is none | VT-RIGHTS-03 reports the difference it can measure |
| That a child searched **each** part it says it searched (F-112) | The number is its own word, with or without a state for each part | The same parts asked by another way, now and then |
| Whoever may see a text **deletes** it afterwards | It has left the engine | The words of the promise: "erased here" |
| A merger does not **read** what it joins (F-71) | It must | Who may merge is a rule of the realm |
| Work stays **fairly shared** over months (F-27) | People decide | Work counted and shown to each member |
| The specification is **free of patents and claims** | A question of law | Nothing yet; a lawyer before anyone calls it a standard |

## Rules without a test

13 of the 181 rules have no test ([by rule](by-rule.md) says for each what is done instead):

| Why | Rules |
| --- | --- |
| A freedom, a limit of the text, or a duty of whoever claims to conform | SPEC-SCOPE-06, SPEC-SCOPE-08, SPEC-FREE-01, SPEC-FREE-03 |
| A duty of the host or of whoever feeds the engine | SPEC-DATA-05, SPEC-RIGHTS-16 |
| About versions to come and how they are published | SPEC-VERS-02, SPEC-VERS-04, SPEC-VERS-05, SPEC-VERS-06, SPEC-PASS-01 |
| Waits for something not chosen or not planned: a signature, an approximate method | SPEC-RIGHTS-17, SPEC-HW-05 |

The two that would hurt most if they were broken: **SPEC-RIGHTS-16** (text from elsewhere is quoted, never obeyed) and **SPEC-RIGHTS-17** (signatures, not chosen). Close behind stands SPEC-MSG-20, the protected connection: VT-NET-25 shows that a host sends nothing over an open one, not that its protection is good.

## Weakest point, by its author

The first row under *people* matters most, and it is the easiest to put off: every other proof here compares texts and programs that one family of models made from each other. A stranger with a week and the thirteen parts would tell us more than the whole of this plan, and nobody has been asked.
