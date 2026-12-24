"""S9-T12: two nested caps at every level of a tree, run against one sort (the trial of VQ-102).

A shop cap (at most so many hits per shop) and inside it a variant cap (at most so
many per variant), each variant lying in one shop. The trees, collections and the
order are those of `test_vision_spec_vectors.py`; the reference model is used as it
is. It cuts with one cap, so the cut with two is written here, beside a single sort
over all documents.

Two controls show that the trial can fail: caps that cross (a variant found in two
shops), and levels below the root that send fewer than k. The root of the second
control cuts at k: cut shorter there too, its list would differ by its length alone.

A run on a model is evidence about VD-55, not its decision: the specification has
one cap."""

import random
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_vision_spec_vectors as vectors  # noqa: E402

m = vectors.m

TREES = 500
SEED = 20261224
MOST_SHOP, MOST_VARIANT, K = (1, 2, 3, 5), (1, 2, 3), (2, 3, 5, 8, 12)


# ----------------------------------------------------------- one collection --

def draw(rng):
    """A collection and a tree as the vectors' suite makes them, and two ways to say
    where each document lies: key -> (shop, variant). In `nested` a variant has one
    shop; in `crossing` the variants are the same and each document draws its shop."""
    plan, partitions = vectors.invent(rng, rng.randint(2, 9))
    plan.update(k=rng.choice(K), group_cap=None)
    labels = rng.choice(((), ("staff",)))
    shops = [f"s{n}" for n in range(rng.randint(2, 4))]
    shop_of = {f"{shop}-v{n}": shop for shop in shops for n in range(rng.randint(1, 3))}
    nested, crossing = {}, {}
    for key in sorted({d["key"] for p in partitions for d in p["documents"]}):
        variant = rng.choice(sorted(shop_of))
        nested[key] = (shop_of[variant], variant)
        crossing[key] = (rng.choice(shops), variant)
    tree = vectors.grow(rng, [p["partition"] for p in partitions])
    caps = (rng.choice(MOST_SHOP), rng.choice(MOST_VARIANT))
    return {"plan": plan, "partitions": partitions, "labels": labels, "tree": tree, "caps": caps,
            "nested": nested, "crossing": crossing}


# ------------------------------------------------------------- the two ways --

def everything(case):
    """All that answers the plan, in one index: scored, sorted once, doubles joined, no cap
    and no cut. Rows are (key, passage, partition, score, also)."""
    rows = vectors.one_sort({**case["plan"], "k": 100_000}, case["partitions"], case["labels"])
    return [(*row[:4], sorted(row[4])[:m.ALSO_AT_LIMIT]) for row in rows]


def one_sort_two_caps(rows, where, caps, k):
    """The truth: walk the one sorted list and keep what both caps still allow."""
    kept = []
    for row in rows:
        shop, variant = where[row[0]]
        if (len(kept) < k and sum(where[r[0]][0] == shop for r in kept) < caps[0]
                and sum(where[r[0]][1] == variant for r in kept) < caps[1]):
            kept.append(row)
    return kept


def cut_two_caps(plan, hits, where, caps, k):
    """What one level sends: the model sorts and joins doubles, then both caps, then k."""
    ordered = m.first_k({**m.full_plan(plan), "k": 100_000}, "words", hits)
    used_shop, used_variant, kept = Counter(), Counter(), []
    for hit in ordered:
        shop, variant = where[hit["key"]]
        if len(kept) < k and used_shop[shop] < caps[0] and used_variant[variant] < caps[1]:
            used_shop[shop] += 1
            used_variant[variant] += 1
            kept.append(hit)
    return kept


def run_tree(case, where, below):
    """Both caps at every level. The root cuts at the plan's k, every level under it at `below`."""
    plan, caps = case["plan"], case["caps"]
    by_name = {p["partition"]: p for p in case["partitions"]}

    def level(node, k):
        if isinstance(node, str):
            leaf = m.search_partition({**plan, "k": 100_000}, by_name[node], case["labels"])
            hits = leaf["lists"][0]["hits"]
        else:
            hits = [h for child in node for h in level(child, below)]
        return cut_two_caps(plan, hits, where, caps, k)

    return [(h["key"], h["passage"], h["partition"], h["score"], h["also_at"]) for h in level(case["tree"], plan["k"])]


def results(rows):
    """The results alone, in their order: key, passage and score, without the partitions."""
    return [(row[0], row[1], row[3]) for row in rows]


def depth(tree):
    return 0 if isinstance(tree, str) else 1 + max(map(depth, tree))


def size(case):
    """For naming the smallest differing tree: copies of documents, partitions, k."""
    return sum(len(p["documents"]) for p in case["partitions"]), len(case["partitions"]), case["plan"]["k"]


# ---------------------------------------------------------------- the trial --

def trial(trees=TREES, seed=SEED):
    rng = random.Random(seed)
    for number in range(trees):
        case = draw(rng)
        rows, plan, caps = everything(case), case["plan"], case["caps"]
        out = {"number": number, "case": case, "rows": rows}
        for name, where, below in (("nested", case["nested"], plan["k"]),
                                   ("crossing", case["crossing"], plan["k"]),
                                   ("short", case["nested"], plan["k"] - 1)):
            truth = one_sort_two_caps(rows, where, caps, plan["k"])
            out[name] = (truth, run_tree(case, where, below))
        yield out


class NestedCapsTrial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trees = list(trial())

    def differing(self, name):
        return [t for t in self.trees if t[name][0] != t[name][1]]

    def test_nested_caps_at_every_level_equal_one_sort(self):
        """(a): the whole list, in order, with score, partition and `also_at`."""
        self.assertGreaterEqual(len(self.trees), 400)
        for t in self.trees:
            truth, got = t["nested"]
            self.assertEqual(got, truth, f"tree {t['number']}")

    def test_crossing_caps_at_every_level_differ_somewhere(self):
        """(b): the control. The results differ, not only the partitions named."""
        self.assertTrue(any(results(a) != results(b) for a, b in map(lambda t: t["crossing"], self.trees)))

    def test_levels_that_send_fewer_than_k_differ_somewhere(self):
        """(c): the control."""
        self.assertTrue(any(results(a) != results(b) for a, b in map(lambda t: t["short"], self.trees)))

    def test_the_trees_reach_what_they_should(self):
        """A trial in which no cap drops a hit would pass whatever the cut does."""
        seen = Counter()
        for t in self.trees:
            case, rows = t["case"], t["rows"]
            (most_shop, most_variant), k, where = case["caps"], case["plan"]["k"], case["nested"]
            no_cap = len(rows) + 1
            truth = t["nested"][0]
            seen["shop cap drops"] += truth != one_sort_two_caps(rows, where, (no_cap, most_variant), k)
            seen["variant cap drops"] += truth != one_sort_two_caps(rows, where, (most_shop, no_cap), k)
            seen["ties in score"] += len({r[3] for r in rows}) < len(rows)
            seen["three levels or more"] += depth(case["tree"]) >= 3
            seen["k below a cap"] += k < max(case["caps"])
            seen["one inside one"] += case["caps"] == (1, 1)
            holding = {}
            for p in case["partitions"]:
                for d in p["documents"]:
                    holding.setdefault(where[d["key"]][0], set()).add(p["partition"])
            seen["a shop whole in one partition"] += any(len(names) == 1 for names in holding.values())
            seen["a shop over all partitions"] += any(len(names) == len(case["partitions"]) for names in holding.values())
            shops = {}
            for shop, variant in case["crossing"].values():
                shops.setdefault(variant, set()).add(shop)
            seen["a variant in two shops"] += any(len(s) > 1 for s in shops.values())
        for what in ("shop cap drops", "variant cap drops", "ties in score", "three levels or more", "k below a cap",
                     "one inside one", "a shop whole in one partition", "a shop over all partitions",
                     "a variant in two shops"):
            self.assertGreater(seen[what], 10, what)


if __name__ == "__main__":
    unittest.main()
