# G4. ONE WAY for those who use it: a month of small changes

- **Step:** G4 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for G3
- **Depends on:** G3
- **Needs from the maintainer:** a yes to release it: libraries without segments cannot open such an index
- **Size:** M, mostly measuring: part of about 3,000 lines for G1 to G4 (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews, merges and takes the phone figures
- **What moves:** the switch that lets a host choose segments; contracts, the package number. Each is the maintainer's
- **Phone:** yes, before release

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

Whether segments were worth it is seen only after many changes: does the writing stay small, does the search stay fast, and is a phone no worse off than after B2? This step answers that and then lets hosts choose it, or stops.

## What

D-MONTH in one run at 100,000 files, and on D-PHONE. The choice for a host, the way back (`ss_merge` to one segment), the documents. **If the writing is not ten times less, or the phone's shape is worse than after B2, it stays an option for servers.**

## Tests named in the plan

VT-SEG-04: one change under 1 MB and found within 100 ms (95th percentile); bytes written for each byte changed under 10 over the month; search at most 15 % slower; D-PHONE not worse than after B2. VT-PHONE-01. Tool: TB-17.

## What must be designed before this is cut in detail

- What a month is: how many changes of which kind. VQ-210's counters from the app would tell; nobody has them.
- Whether going back to one segment really gives an index that B1's libraries open and update.

## Least sure of

All four numbers. They were set as wishes and none has been tried.
