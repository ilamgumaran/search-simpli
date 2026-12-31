#!/usr/bin/env python3
"""HYP-2's step 2b: which states a power cut can leave when a publish's writes may change places.

A model for docs/vision/research-track/hyp-2-the-models-run.md (S8-T66). Its choices, B1 to B8, stand in
docs/tasks/S8-T66.md, "Fixed before the run". It opens no file and times nothing.

A publish is a list of single writes, in the order of publication.publishDecoded and the prune after it:
the bytes of each new file, its rename, then the bytes and the rename of MANIFEST, then the removal of
each file that no kept generation names. A power cut leaves any set of those writes, as long as no write
is there without the ones a barrier puts before it. Every such set is tried; none is drawn at random.
A cut in the middle of the publish needs no case of its own: the writes not yet made are just not there.

Two renames onto the same name count as in their order: the later one wins if both are there.

    python3 scripts/research/publish_order_model.py        a few minutes
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass

SECTIONS = ("documents", "lexical", "source", "filenames", "filename-lexical", "state", "profile")


@dataclass(frozen=True)
class Order:
    """Where barriers stand, and what one puts in order."""
    before_manifest: bool = False
    before_prune: bool = False
    every_sync: bool = False        # each fsync is a barrier (B7)
    names_too: bool = True          # False: a barrier orders the bytes of files, not renames or removals (B6)


TODAY = Order()                                 # fsync on an Apple system: it puts nothing in order
BARRIERS = Order(before_manifest=True, before_prune=True)


def generation(number, sections=SECTIONS):
    return frozenset(f"{s}-{number}" for s in sections)


def calls(generations, keep, order, first=1):
    """The writes of the publishes that lead from generations[0] to the last one, beginning with number `first`.

    A write is (what, file or generation), and with it the set of earlier writes that must be there first."""
    writes, needs, before = [], [], frozenset()

    def barrier():
        nonlocal before
        before = before | {i for i, (what, _) in enumerate(writes) if order.names_too or what in ("bytes", "manifest bytes")}

    def write(what, name):
        writes.append((what, name))
        needs.append(before)

    for g in range(first, len(generations)):
        for name in sorted(generations[g] - generations[g - 1]):
            write("bytes", name)
            if order.every_sync:
                barrier()
            write("rename", name)
        if order.every_sync:
            barrier()                                   # the folder's sync
        write("manifest bytes", g)
        if order.before_manifest or order.every_sync:
            barrier()
        write("manifest", g)
        if order.before_prune or order.every_sync:
            barrier()                                   # the folder's second sync stands here too
        if keep:
            stay = frozenset().union(*generations[max(0, g - keep + 1):g + 1])
            ever = frozenset().union(*generations[:g])
            gone = {name for what, name in writes if what == "removal"}
            for name in sorted(ever - stay - gone):
                write("removal", name)
    return writes, needs


def states(needs):
    """Every set of writes, as bits, in which no write stands without those it needs."""
    masks = [sum(1 << i for i in need) for need in needs]
    found = [0]
    for i, mask in enumerate(masks):
        bit = 1 << i
        if mask:
            found += [s | bit for s in found if s & mask == mask]
        else:
            found += [s | bit for s in found]
    return found


@dataclass
class Count:
    states: int = 0
    none_whole: int = 0             # judged: no generation has all its files, whole
    none_opens: int = 0             # B4's second reading: MANIFEST is whole and names a whole generation, or not
    example: tuple = ()


def replay(generations, keep, order, leftover=False):
    """Every state of the publishes, counted.

    With `leftover` generation 1 lies there from an earlier power cut: its names are there, its bytes are lost and
    MANIFEST still names 0. The next publish takes number 2, and the prune, which tells a generation by the names of
    its files (lifecycle.pruneSupersededWithSource), counts it as one to keep. Found by the task's tester."""
    first = 2 if leftover else 1
    writes, needs = calls(generations, keep, order, first)
    at = {w: 1 << i for i, w in enumerate(writes)}
    must, mustnt = [], []
    for files in generations:
        must.append(sum(at[what, f] for f in files for what in ("bytes", "rename") if (what, f) in at))
        mustnt.append(sum(at["removal", f] for f in files if ("removal", f) in at))
    whole = list(zip(must, mustnt))
    can_be_whole = [w for g, w in enumerate(whole) if not (leftover and g == 1)]
    newest_first = [(at["manifest", g], at["manifest bytes", g], *whole[g]) for g in range(len(generations) - 1, first - 1, -1)]
    all_states = states(needs)
    count = Count(len(all_states))
    for s in all_states:
        if not any(s & a == a and not s & b for a, b in can_be_whole):
            count.none_whole += 1
            if not count.example or bin(s).count("1") < bin(count.example[0]).count("1"):
                count.example = (s,)
        for name_bit, bytes_bit, a, b in newest_first:
            if s & name_bit:
                opens = s & bytes_bit and s & a == a and not s & b
                break
        else:
            opens = s & whole[0][0] == whole[0][0] and not s & whole[0][1]
        count.none_opens += not opens
    if count.example:
        count.example = tuple(f"{what} {name}" for i, (what, name) in enumerate(writes) if count.example[0] >> i & 1)
    return count


def mixed(names_used_again, sums_checked, order, sections=1, publishes=3, foreign=()):
    """B8: a base that stays; a small part and the base's list of marks written anew; then a fold.

    (states, opens, mixed): a state opens if MANIFEST is whole and each file it names is there and, where sums
    are checked, is the one it was made with. Mixed: it opens over a file of another publish. Two updates and
    a fold (or the first `publishes` of them), keep_generations 1. With names used again a part's file is renamed over the last one's.

    **With sums checked the count of mixed states is 0 by definition,** and with new names too, since the name holds
    the number: neither can fail. `foreign` names files that lie there under a new name with old contents, which
    is what it takes to see the counter count."""
    parts = [f"section {i}" for i in range(sections)]
    base = {f"base {p}": 0 for p in parts}
    made = [{**base, **{n: g for n in [f"small {p}" for p in parts] + ["marks"]}} for g in range(3)]
    made.append({f"base {p}": 3 for p in parts})

    def file(name, number):
        return name if names_used_again else f"{name} {number}"

    writes, needs, before = [], [], frozenset()

    def barrier():
        nonlocal before
        before = frozenset(range(len(writes)))

    def write(*what):
        writes.append(what)
        needs.append(before)

    for g in range(1, publishes + 1):
        for name, number in made[g].items():
            if number == g:
                write("bytes", file(name, g), g)
                write("rename", file(name, g), g)
        write("manifest bytes", "", g)
        if order.before_manifest:
            barrier()
        write("manifest", "", g)
        if order.before_prune:
            barrier()
        kept = {file(name, number) for name, number in made[g].items()}
        for name in sorted({file(name, number) for name, number in made[g - 1].items()} - kept):
            write("removal", name, g)
    opened = mixtures = 0
    everything = states(needs)
    for s in everything:
        there = {file(name, number): (number, True) for name, number in made[0].items()} | {name: (0, True) for name in foreign}
        bytes_whole, named = set(), 0
        manifest_whole = True
        for i, (what, name, g) in enumerate(writes):
            if not s >> i & 1:
                continue
            if what == "bytes":
                bytes_whole.add((name, g))
            elif what == "rename":
                there[name] = (g, (name, g) in bytes_whole)
            elif what == "removal":
                there.pop(name, None)
            elif what == "manifest bytes":
                bytes_whole.add(("", g))
            else:
                named, manifest_whole = g, ("", g) in bytes_whole
        if not manifest_whole:
            continue
        found = [(there.get(file(name, number)), number) for name, number in made[named].items()]
        if any(f is None for f, _ in found):
            continue
        if sums_checked and any(f != (number, True) for f, number in found):
            continue
        opened += 1
        mixtures += any(f[0] != number for f, number in found)
    return len(everything), opened, mixtures


ORDERS = (("today's calls: `fsync` puts nothing in order", TODAY),
          ("**two barriers, before `MANIFEST` and before the prune**", BARRIERS),
          ("a barrier before `MANIFEST` only", Order(before_manifest=True)),
          ("a barrier before the prune only", Order(before_prune=True)),
          ("two barriers that order the bytes of files only", Order(True, True, names_too=False)),
          ("every sync is a barrier (Linux, by its documents)", Order(every_sync=True)))


def table(title, runs, leftover=False):
    print(f"\n## {title}\n")
    print("| Order | keep_generations | States | No generation whole | No open works |\n| --- | --- | ---: | ---: | ---: |")
    examples = []
    for generations, keep in runs:
        for label, order in ORDERS:
            c = replay(generations, keep, order, leftover)
            print(f"| {label} | {keep or 'none given'} | {c.states:,} | {c.none_whole:,} | {c.none_opens:,} |", flush=True)
            if c.example:
                examples.append(f"- {label}, keep {keep}: " + ", ".join(c.example))
    print("\nThe smallest state with no whole generation (what did reach the drive):\n" + "\n".join(examples))


def main(argv=None):
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args(argv)
    one = [generation(0), generation(1)]
    table("2b, judged with keep_generations 1: one publish, seven sections", [(one, 1), (one, 0)])
    older = [generation(n, SECTIONS[:2]) for n in range(3)]
    table("Beside it: two publishes in a row, two sections", [(older, 1), (older, 2), (older, 0)])
    table("A damaged generation 1 left by an earlier power cut, then one publish, two sections", [(older, 2)], leftover=True)
    print("\n## For 2a: a base, a small part and its marks. Two updates and a fold, one section a part\n")
    print("With sums checked, or with new names, 0 mixed is so by definition: only the last two rows could be anything else.\n")
    print("| Names | Sums | Order | States | Opens | Of them mixed |\n| --- | --- | --- | ---: | ---: | ---: |")
    for again in (False, True):
        for checked in (True, False):
            for label, order in ORDERS[:2]:
                n, opened, mixtures = mixed(again, checked, order)
                print(f"| {'used again' if again else 'new each time'} | {'checked' if checked else 'not checked'} | {label} | {n:,} | {opened:,} | {mixtures:,} |", flush=True)


if __name__ == "__main__":
    main()
