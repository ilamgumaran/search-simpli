#!/usr/bin/env python3
"""How many postings can an exact first-k search leave unscored, and with what stored?

An invented collection: passage lengths lognormal, seven shares of passages that
hold a word (0.3 % to 40 %), two words of each share, a count per passage from a
Poisson draw with a gamma burst. "local" adds a second burst shared by folders of
200 passages; "flat" does not. Forty questions of 1, 2, 3 and 5 words are
answered by block-max MaxScore, k = 10 and 100, blocks of 128 postings, with four
bounds:

- term:     W x (k1 + 1), known from the plan, nothing stored;
- listbest: the true best part of the whole list;
- corner:   per block, the part of (largest count, smallest length);
- frontier: per block, the best part of all pairs (the true best of the block).

Every answer is compared with the exhaustive one; a difference stops the run.
Printed: the share of the questions' postings scored and of their blocks touched.

What it leaves out: titles, word groups, filters, caps, real text (words are drawn
independently), compression, decoding and time. Arithmetic is binary64 with bounds
raised by 1 + 2^-20 (sums by 1 + 2^-40), not the specification's binary32. The
figures are counts on invented data, not measurements of the engine.

The program is the first researcher's skip_count.py of S8-T14 made readable. The
order of the random draws is theirs.
"""

from __future__ import annotations

import argparse
import bisect
import heapq
import math
import random
import time

K1, B, BLOCK = 1.2, 0.75, 128
RAISE = 1 + 2.0**-20
SUM_RAISE = 1 + 2.0**-40
FOLDER = 200
SHARES = (.4, .2, .1, .05, .02, .01, .003)
MODES = ("term", "listbest", "corner", "frontier")
QUESTIONS = 40
WORDS_OF = {"one": 1, "two": 2, "three": 3, "five": 5}
DEPTHS = (10, 100)


def poisson(r, mean):
    if mean > 30:
        return max(0, int(r.gauss(mean, math.sqrt(mean)) + .5))
    floor = math.exp(-mean)
    n = 0
    p = r.random()
    while p > floor:
        p *= r.random()
        n += 1
    return n


class Collection:
    """The passage lengths and the lists of the fourteen words."""

    def __init__(self, passages, seed, local):
        self.passages, self.local = passages, local
        self._r = random.Random(seed)
        self.lengths = [max(8, min(2000, int(self._r.lognormvariate(5.0, 0.7)))) for _ in range(passages)]
        self.average = sum(self.lengths) / passages
        self.lists = {(share, which): PostingList(self, self._postings(share))
                      for share in SHARES for which in (0, 1)}

    def part(self, weight, count, length):
        return weight * (count * (K1 + 1)) / (count + K1 * (1 - B + B * length / self.average))

    def _postings(self, share):
        """(passage, count) for one word held by about `share` of the passages."""
        r, passages, lengths = self._r, self.passages, self.lengths
        burst = [r.gammavariate(.35, 1 / .35) for _ in range(passages)]
        if self.local:
            folders = [r.gammavariate(.25, 4) for _ in range(passages // FOLDER + 1)]
            burst = [x * folders[i // FOLDER] for i, x in enumerate(burst)]
        low, high = 1e-8, .5
        sample = range(0, passages, 7)
        for _ in range(18):                  # the rate that gives the share asked
            rate = math.sqrt(low * high)
            held = sum(1 - math.exp(-rate * lengths[i] * burst[i]) for i in sample) / len(sample)
            if held < share:
                low = rate
            else:
                high = rate
        out = []
        for i in range(passages):
            n = min(lengths[i], poisson(r, rate * lengths[i] * burst[i]))
            if n:
                out.append((i, n))
        return out


class PostingList:
    """One word's passages and parts, and the bounds that could be stored for them."""

    def __init__(self, collection, postings):
        lengths = collection.lengths
        self.docs = [d for d, _ in postings]
        counts = [n for _, n in postings]
        held = len(postings)
        self.weight = math.log(1 + (collection.passages - held + .5) / (held + .5))
        self.parts = [collection.part(self.weight, n, lengths[d]) for d, n in postings]
        self.block_end, self.corner, self.best, self.frontier_size = [], [], [], []
        for start in range(0, held, BLOCK):
            docs = self.docs[start:start + BLOCK]
            block_counts = counts[start:start + BLOCK]
            self.block_end.append(docs[-1])
            self.corner.append(collection.part(self.weight, max(block_counts), min(lengths[d] for d in docs)) * RAISE)
            self.best.append(max(self.parts[start:start + BLOCK]) * RAISE)
            # the pairs no other pair beats in both count and length
            size, shortest = 0, 10**9
            for _, length in sorted(((n, lengths[d]) for n, d in zip(block_counts, docs)), key=lambda x: (-x[0], x[1])):
                if length < shortest:
                    size += 1
                    shortest = length
            self.frontier_size.append(size)
        self.term_bound = self.weight * (K1 + 1) * RAISE
        self.list_corner = collection.part(self.weight, max(counts), min(lengths[d] for d in self.docs)) * RAISE
        self.list_best = max(self.parts) * RAISE


def exhaustive(question, k):
    """The first k of every passage scored: (negated score, passage), best first."""
    total = {}
    for words in question:
        for d, x in zip(words.docs, words.parts):
            total[d] = total.get(d, 0.0) + x
    return heapq.nsmallest(k, ((-x, d) for d, x in total.items()))


def search(collection, question, k, mode):
    """Block-max MaxScore in windows between block ends; with a bound of the whole
    list there is one window. Returns (answer, postings scored, blocks touched)."""
    heap = []                                # (score, negated passage), worst first
    position = [0] * len(question)
    scored = 0
    touched = set()
    start = 0
    if mode in ("corner", "frontier"):
        cuts = sorted({end for words in question for end in words.block_end})
    else:
        cuts = [collection.passages]
    for end in cuts:
        bounds = []
        for words in question:
            if mode == "term":
                bound = words.term_bound
            elif mode == "listbest":
                bound = words.list_best
            else:
                block = bisect.bisect_left(words.block_end, start)
                bound = 0.0
                if block < len(words.block_end):
                    bound = (words.corner if mode == "corner" else words.best)[block]
                    if bound and words.docs[block * BLOCK] > end:
                        bound = 0.0
            bounds.append(bound)
        order = sorted(range(len(question)), key=lambda i: bounds[i])
        prefix = []
        running = 0.0
        for i in order:
            running += bounds[i]
            prefix.append(running)
        threshold = heap[0][0] if len(heap) == k else -1.0
        skipped = 0                          # the first `skipped` words of `order` bring no candidate
        while skipped < len(order) and prefix[skipped] * SUM_RAISE <= threshold:
            skipped += 1
        if skipped == len(order):
            start = end + 1
            continue
        for i in order[skipped:]:
            position[i] = bisect.bisect_left(question[i].docs, start)
        while skipped < len(order):
            passage = collection.passages + 1
            for i in order[skipped:]:
                docs = question[i].docs
                if position[i] < len(docs) and docs[position[i]] < passage:
                    passage = docs[position[i]]
            if passage > end:
                break
            got = {}
            total = 0.0
            for i in order[skipped:]:
                words, at = question[i], position[i]
                if at < len(words.docs) and words.docs[at] == passage:
                    got[i] = words.parts[at]
                    scored += 1
                    touched.add((i, at // BLOCK))
                    position[i] = at + 1
                    total += words.parts[at]
            alive = True
            for j in range(skipped - 1, -1, -1):
                if (total + prefix[j]) * SUM_RAISE <= threshold:
                    alive = False
                    break
                i = order[j]
                words = question[i]
                at = bisect.bisect_left(words.docs, passage)
                if at < len(words.docs) and bounds[i] > 0:
                    touched.add((i, at // BLOCK))
                if at < len(words.docs) and words.docs[at] == passage:
                    got[i] = words.parts[at]
                    scored += 1
                    total += words.parts[at]
            if alive:
                score = 0.0
                for i in range(len(question)):
                    if i in got:
                        score += got[i]
                if len(heap) < k:
                    heapq.heappush(heap, (score, -passage))
                elif score > heap[0][0]:
                    heapq.heapreplace(heap, (score, -passage))
                if len(heap) == k and heap[0][0] > threshold:
                    threshold = heap[0][0]
                    while skipped < len(order) and prefix[skipped] * SUM_RAISE <= threshold:
                        skipped += 1
        start = end + 1
    return sorted((-score, -d) for score, d in heap), scored, len(touched)


def questions(collection, size):
    """Forty questions of `size` words, the same words for every collection."""
    r = random.Random(99)
    out = []
    for _ in range(QUESTIONS):
        out.append([collection.lists[(share, r.randint(0, 1))] for share in r.sample(SHARES, size)])
    return out


def measure(collection, size, k):
    """For each mode (postings scored, blocks touched), with the totals of the
    questions. Fails if an answer differs from the exhaustive one."""
    asked = questions(collection, size)
    postings = sum(len(words.docs) for q in asked for words in q)
    blocks = sum(len(words.block_end) for q in asked for words in q)
    wanted = [exhaustive(q, k) for q in asked]
    modes = {}
    for mode in MODES:
        scored = touched = 0
        for q, want in zip(asked, wanted):
            answer, s, t = search(collection, q, k, mode)
            if answer != want:
                raise AssertionError(f"not the exhaustive answer: {size} words, k={k}, {mode}")
            scored += s
            touched += t
        modes[mode] = (scored, touched)
    return {"postings": postings, "blocks": blocks, "modes": modes}


def describe(collection):
    """Sizes of the lists, the frontiers and how loose the corner is."""
    lists = list(collection.lists.values())
    long_lists = [words for words in lists if len(words.docs) >= BLOCK]
    frontier = [x for words in long_lists for x in words.frontier_size]
    loose = sorted(c / b for words in long_lists for c, b in zip(words.corner, words.best))
    return {"average": collection.average, "lists": len(lists),
            "postings": sum(len(words.docs) for words in lists),
            "blocks": sum(len(words.block_end) for words in lists),
            "frontier_mean": sum(frontier) / len(frontier), "frontier_largest": max(frontier),
            "loose_median": loose[len(loose) // 2], "loose_p95": loose[int(.95 * len(loose))]}


def run(passages, seed, local):
    began = time.time()
    collection = Collection(passages, seed, local)
    d = describe(collection)
    print(f"passages {passages}, {'folders of 200 share words' if local else 'no locality'}, "
          f"average length {d['average']:.0f}; lists {d['lists']}, postings {d['postings']}, blocks {d['blocks']}")
    print(f"frontier pairs per block: mean {d['frontier_mean']:.2f}, largest {d['frontier_largest']}; "
          f"corner over true best: median {d['loose_median']:.3f}, p95 {d['loose_p95']:.3f}")
    for name, size in WORDS_OF.items():
        for k in DEPTHS:
            row = measure(collection, size, k)
            cells = [f"{mode}: scored {100 * s / row['postings']:.0f} %, blocks {100 * t / row['blocks']:.0f} %"
                     for mode, (s, t) in row["modes"].items()]
            print(f"{name:5} words, k={k:3}, {row['postings'] // QUESTIONS} postings a question | " + " | ".join(cells),
                  flush=True)
    print(f"all answers equal to the exhaustive ones; {time.time() - began:.0f} s")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("passages", type=int, help="number of passages (at least 1000)")
    parser.add_argument("seed", type=int, help="seed of the collection")
    parser.add_argument("locality", choices=("local", "flat"), help="do folders of 200 passages share words")
    args = parser.parse_args(argv)
    if args.passages < 1000:
        parser.error("passages is 1000 or more, so that every list holds something")
    run(args.passages, args.seed, args.locality == "local")


if __name__ == "__main__":
    main()
