# F2. The first two faster kernels

- **Step:** F2 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for F1, and VD-58 for the vector kernel
- **Depends on:** F1
- **Needs from the maintainer:** [VD-58](../decisions.md): the form of a stored vector; it chooses `dot_f32` or `dot_i8`
- **Size:** M: about 400 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews, merges, and measures on the phones
- **What moves:** the natives, the package number. Each is the maintainer's. No answer, not by one bit
- **Phone:** yes: the measurement is the step

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

One kernel finds a byte in a text (for `scan`), one multiplies two vectors. A check on one Mac gave 2.1 times for 8-bit vectors; for the form stored today nobody has measured anything. The step ends either with a gain on a real device or with the finding that there is none.

## What

By [kernels](../design/machine.md#kernels): `find_byte`, then the vector kernel VD-58 chooses, each at the levels F1 builds. `scripts/adapt_gain.py` runs `off` and `static` in turns. **Without 10 % on one named class on one real phone or server, the switch and the report stay and the rest goes.** A row in the table of levels needs a run on a real device.

## Tests named in the plan

VT-MACH-04 (a million random inputs a kernel and level, bits equal to the plain one), VT-MACH-05 (at least 10 % on one class on one real device). VT-MACH-01 runs again.

## What must be designed before this is cut in detail

- Which class of question is named, *before* the measurement? `scan` over 24,000 files is the likely one without vectors.
- Without C4 there are no vectors in anybody's index. Is `find_byte` alone worth the step?
- Which server? The project has none (E1's x86-64 runs are GitHub's machines, whose times mean little).

## Least sure of

The gain, on every device.
