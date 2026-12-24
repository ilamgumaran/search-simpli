# Part 8. Messages

**Status: Proposed.** Part of the [draft specification](README.md). Nothing here binds a build.

Instances speak by sending each other small texts in JSON, a form people can read and nearly every language can handle. This part says which messages exist, what each must hold, how large it may be, and what to do with one that is late, broken or from a newer version. The guiding thought: **better a clear no than an answer to a question
not fully understood.**

## 1. The messages

**SPEC-MSG-01.** Every message MUST be one JSON object with `type`, `protocol` and `id`, in the form of the schema of its type (assumes VD-19 as recommended).
*Why:* a form a program can check leaves less to argue about.
*Test:* V-MSG-001 to V-MSG-004, V-MSG-006 to V-MSG-011, V-MSG-013, V-MSG-014, V-MSG-027, V-MSG-028, V-MSG-036, V-MSG-080, V-MSG-081, V-MSG-115 to V-MSG-120, `test_a_field_not_known_is_refused_in_every_message_and_allowed_in_extra`.

| Question | Answer | For | Whole example |
| --- | --- | --- | --- |
| [`hello`](schemas/hello.schema.json) | [`instance_card`](schemas/instance_card.schema.json): roles, options, limits | everyone who speaks to others | V-MSG-002, V-MSG-003 |
| [`search`](schemas/search.schema.json) | [`answer`](schemas/answer.schema.json) | leaf, merger | V-MSG-001, V-MSG-006 |
| [`fetch`](schemas/fetch.schema.json) | [`passages`](schemas/passages.schema.json): the text | leaf | V-MSG-007, V-MSG-008 |
| [`words`](schemas/words.schema.json) | [`word_counts`](schemas/word_counts.schema.json): for weights | leaf; may be refused | V-MSG-004, V-MSG-005 |
| [`cancel`](schemas/cancel.schema.json) | none | leaf, merger | V-MSG-009 |
| [`cards`](schemas/cards.schema.json) | [`partition_cards`](schemas/partition_cards.schema.json) | option `router` | V-MSG-011, V-MSG-012 |
| [`changes`](schemas/changes.schema.json) | [`changed`](schemas/changed.schema.json): documents | option `copies` | V-MSG-013, V-MSG-014 |
| [`erase`](schemas/erase.schema.json) | [`erased`](schemas/erased.schema.json) | option `copies` | V-MSG-015, V-MSG-016 |
| any | [`refusal`](schemas/refusal.schema.json) | everyone | V-MSG-010 |

A seventeenth schema, [`collection`](schemas/collection.schema.json), describes a declaration and is no message. The question of section 4 in the outline, in its envelope (V-MSG-001, the plan shortened):

```json
{
  "type": "search",
  "protocol": "0.3",
  "id": "q1",
  "plan_id": "8a5fee45feff45334ab553b301ea02aecd9c33095d285d5433f7a348f9e1e980",
  "plan": {"…": "the plan of part 4"},
  "cover": ["shoes-1", "shoes-2"],
  "fresh": {"kind": "any"},
  "reach": "routed",
  "time_ms": 120,
  "depth_left": 3,
  "beat": null,
  "rights": {
    "plan_id": "8a5fee45feff45334ab553b301ea02aecd9c33095d285d5433f7a348f9e1e980",
    "collection": "boots",
    "allows": ["search", "fetch"],
    "asking": "test:asker",
    "on_behalf": null,
    "labels": ["staff"],
    "for": ["test:leaf"],
    "wide": false,
    "ends": 2000,
    "issuer": "test:realm",
    "signature": "AAAA"
  }
}
```

And an answer with two of three partitions (V-MSG-006, one hit shown):

```json
{
  "type": "answer",
  "protocol": "0.3",
  "id": "q1",
  "plan_id": "ec888d2f7e881adc43343a021ff0a89b18ddc3abc8dd3a742aaaa9df70b7cb0e",
  "from": "test:leaf",
  "lists": [
    {
      "channel": "words",
      "merge": "score",
      "exact": true,
      "why_not_exact": [],
      "hits": [
        {
          "key": "b",
          "hash": "00000000000000000000000000000002",
          "side": null,
          "passage": 0,
          "score": 4.5360822677612305,
          "order_values": [],
          "group": null,
          "also_at": [],
          "lines": [1, 10],
          "evidence": {"counts": [[0, 0, 1], [1, 0, 1]], "lengths": {"body": 10}, "title_counts": [], "title_length": null},
          "p": 0
        }
      ]
    }
  ],
  "partitions": [
    {"partition": "p1", "owner": "test:owner", "served_by": "test:leaf", "term": 1, "sequence": 1, "age_seconds": 0},
    {"partition": "p2", "owner": "test:owner", "served_by": "test:leaf", "term": 1, "sequence": 1, "age_seconds": 0}
  ],
  "facets": [],
  "coverage": {
    "known": 3,
    "answered": 2,
    "skipped": 0,
    "partial": 0,
    "not_asked": 0,
    "too_old": 0,
    "late": 1,
    "unreachable": 0,
    "refused": 0,
    "mismatch": 0,
    "invalid": 0,
    "documents_known": 4,
    "documents_covered": 4,
    "map_complete": true,
    "undisclosed": "none",
    "data_digest": "018d94b5da7004cb5346e3136748647f8451a53d5f48b18ef4e6756a005088e4",
    "oldest": {"partition": "p1", "age_seconds": 0},
    "missing": [{"partition": "p3", "state": "late", "bound": 11.000167846679688, "basis": "plan"}],
    "missing_bound": {"bound": 11.000167846679688, "basis": "plan"}
  }
}
```

**The schemas are not the whole check.** They catch a missing field, a wrong type and a number out of range, and they pass much that this specification refuses. A receiver that stops after them accepts broken messages. Beside them stand:

| What no schema here says | Rule |
| --- | --- |
| A number called binary32 is exactly one; the schemas only carry the word as a title, which a validator passes over | SPEC-MSG-06 |
| A name twice in one object, size, depth, half surrogates, whole numbers beyond 2^53 − 1 in `extra` | SPEC-MSG-02 to 05 |
| `plan_id` fits the plan; no partition twice in a cover | SPEC-PLAN-03, SPEC-MERGE-08 |
| The parts of a plan fit each other: norms for every field, one value or a list by the operator, an order entry's own parts, ranges, `show` | [part 4](04-plan.md) |
| A cursor fits its plan, its cap, its labels and its length | SPEC-PLAN-21, SPEC-MERGE-17 |
| An answer does not contradict itself, and answers the question | SPEC-ANSWER-19, SPEC-ANSWER-20 |
| In `erased` each document has one fate | SPEC-RIGHTS-14 |
| Rights, and what the instance can do | SPEC-RIGHTS-05, SPEC-MSG-11 |
| A `cannot_speak` names a protocol | SPEC-MSG-09 |

The [vectors](vectors/README.md#what-a-schema-alone-lets-through) name every message and plan that a schema passes and this specification refuses.

## 2. JSON, more strictly

**SPEC-MSG-02.** A receiver MUST refuse, as `invalid`, what is not JSON, is not an object, holds a name twice in one object, or holds `NaN`, an infinity or a number too large for binary64.
*Why:* of a name given twice, one reader takes the first and another the last: a gap through which a filter can vanish.
*Test:* V-MSG-017 to V-MSG-021.

**SPEC-MSG-03.** A message MUST NOT be larger than 1,048,576 bytes or nested deeper than 32, and a receiver MUST refuse a larger one before reading it as JSON.
*Why:* work has a limit, also the work of saying no. First values.
*Test:* V-MSG-024, V-MSG-026.

**SPEC-MSG-04.** Text MUST be valid UTF-8, without half surrogate pairs, and MUST be compared byte by byte, without normalising.
*Why:* two spellings that look alike must not be one key here and two there.
*Test:* V-MSG-022, V-MSG-025.

**SPEC-MSG-05.** A number whose value is whole MUST NOT exceed 2^53 − 1 in size, either way and however it is written; and a receiver MUST read it as that whole number, so that `7`, `7.0` and `70e-1` are one; the value of a number is the binary64 number nearest to what is written, ties to even.
*Why:* JavaScript, and much that reads JSON, cannot tell larger ones apart. The outline's 64 bits would break in silence. A limit on the *spelling* would let 2^53 in as `9007199254740992.0`, and a language that keeps `0.0` apart from `0` would fail where it counts. Reading the digits exactly would ask every implementer for a parser of his own; an ordinary one rounds, so `1.00000000000000001` is 1, `1e-400` is 0 and `9007199254740991.4` is 2^53 − 1.
*Test:* V-MSG-023, V-MSG-082 to V-MSG-086, V-CAN-009 to V-CAN-012.

**SPEC-MSG-06.** A number this specification calls binary32 MUST be written so that the binary64 number nearest to it *is* a binary32 number, and a receiver MUST refuse any other.
*Why:* `1.2` is no binary32 number. One reader would round it and another compute on with `1.2`. Written `1.2000000476837158` it means one thing to everyone. A language's usual way of printing a binary32 value widened to binary64 does it.
*Test:* V-MSG-052, V-MSG-057, V-NUM-001 to V-NUM-010, V-PLAN-016.

**SPEC-MSG-07.** The canonical form, for hashes and signatures, MUST have object names sorted by their UTF-8 bytes; no spaces; every number as the 16 hexadecimal digits of its binary64 value, with −0 as 0; and in text only `"`, `\` and the signs below U+0020 written with a backslash, the last as `\u00` and two digits; and it MUST NOT be sent or stored in place of JSON.
*Why:* a hash needs one spelling. Printing decimals alike in every language is hard, and hexadecimal digits are not. It is not JSON: a reader of JSON stops at the first number, so a message, a cursor given to a caller and a file hold ordinary JSON.
*Test:* V-CAN-001 to V-CAN-007, V-MSG-102.

## 3. What is understood, and what is not

**SPEC-MSG-08.** A receiver MUST check in this order, and answer with the first fault: size, JSON, `protocol`, `type`, the schema, `plan_id` and the cover where the message has a plan, rights and with them the labels of a cursor, time where the message has one, whether it can run the plan.
*Why:* then two implementations refuse alike. Rights come before ability, so that a stranger does not learn what is here.
*Test:* V-MSG-030, V-MSG-033, V-MSG-043, V-MSG-067.

**SPEC-MSG-09.** A receiver MUST refuse a message in a protocol it does not speak as `cannot_speak`, naming those it does, and MUST answer in the protocol of the question.
*Why:* the sender can then try again, without guessing.
*Test:* V-MSG-029, V-MSG-030, V-MSG-114.

In a `hello`, a card and a refusal each entry of `protocols` has the form of `protocol`, and a message with another is `invalid` by SPEC-MSG-01 (V-MSG-115, V-MSG-117, V-MSG-118). A refusal `cannot_speak` names at least one, and one that names none is `invalid` by this rule (V-MSG-114); a parent counts such a child as `invalid`, where it counted `mismatch` before, since what was sent is broken.

Not settled is what crosses two versions: a child of another version that refuses in its own protocol is counted `invalid` and not `mismatch`, and nothing says what the list in `hello` is for ([VQ-329](../open-questions.md)).

**SPEC-MSG-10.** A field that the schema does not know MUST be refused as `invalid`, except inside `extra`; what stands in `extra` MUST have no effect on the answer, and a merger MUST pass the plan's `extra` on unchanged.
*Why:* an unknown field is a wish the receiver cannot fulfil. `extra` is for notes and trials, and no one may rely on it.
*Test:* V-MSG-031, `test_a_field_not_known_is_refused_in_every_message_and_allowed_in_extra`; the passing on is tested in a trial network.

**SPEC-MSG-11.** An instance MUST do all that a question asks or refuse it, and MUST NOT answer a part of it (assumes VD-17 as recommended).
*Why:* the asker cannot see what was left out. For partitions it did not finish there is the state `partial`; for *rules* it did not follow there is none.
*Test:* V-MSG-043, V-PLAN-002, V-PLAN-004.

**SPEC-MSG-12.** A refusal MUST carry one of the codes below, and its `reason` MUST NOT name anything the asker may not know.
*Why:* programs act on the code, people read the reason, and neither may leak.
*Test:* V-MSG-010, V-MSG-032; what a reason says is not testable by vector, and is read in review.

**SPEC-MSG-13.** A parent MUST count the partitions of a child that refused in the state given below.
*Why:* the report at the top should say the true cause.
*Test:* V-COVER-008, V-STATE-001 to V-STATE-011, V-CHILD-016, `test_every_refusal_has_a_state`.

| Code | Means | Ask again? | State |
| --- | --- | --- | --- |
| `busy` | Too much work now | after `retry_ms` | `refused` |
| `no_retry_busy` | Too much work everywhere here | no, and no other copy either | `refused` |
| `not_allowed` | No right, or an ended one | with a new right | `refused` |
| `too_expensive` | Beyond this instance's limits | with a smaller question | `refused` |
| `no_depth` | It would have to ask further and may not | no | `refused` |
| `unknown_partition` | Not here, **or not for you** | after a new map | `refused` |
| `invalid` | Broken | no: it is a fault | `refused` |
| `cannot_run_plan` | Scoring, fields, analyser, option | no | `mismatch` |
| `cannot_speak` | Protocol | in a protocol it named | `mismatch` |
| `too_old` | The copy is older than asked | at the owner | `too_old` |
| `no_time` | The time given was over | no | `late` |

`unknown_partition` stands for both "not here" and "not for you", on purpose. The state `invalid` is for a child that *sent* something broken.

## 4. Time, depth and stopping

**SPEC-MSG-14.** `time_ms` in `search`, `fetch` and `words` MUST be the time left as a duration, a merger MUST give each child less than it has left, and a receiver MUST refuse with `no_time` when nothing is left.
*Why:* a duration needs no clocks that agree. Work whose answer nobody waits for is waste. `cards` and `changes` carry no time: they run beside the questions, and `bytes_at_most` or the list of partitions bounds their work.
*Test:* V-MSG-034, V-MSG-063, V-MSG-068 for no time left; that a child gets less is tested in a trial network.

**SPEC-MSG-15.** After `cancel` a receiver SHOULD stop the work named by `id` and MUST NOT answer it any more; the canceller MUST be ready for an answer that was already on its way.
*Why:* a cancel can always cross the answer.
*Test:* V-MSG-009 for the message; the stopping is not testable by vector, and is measured in the implementation.

**SPEC-MSG-16.** A merger MUST lower `depth_left` by one for its children, and MUST refuse with `no_depth` when it is 0 and it does not hold all of the cover itself.
*Why:* an old map can make a circle. This ends it.
*Test:* not testable by vector, since it needs an instance with a map: tried in a trial network with a circle built on purpose.

**SPEC-MSG-17.** `fetch` MUST name the hits by partition, key, hash and passage; the holder MUST check the asker's rights again, and MUST say of each it does not send why: `not_found` (which covers "not for you"), `changed`, `no_room` or `no_text`.
*Why:* time has passed since the search. A text that has changed is not the one that was found. A document hidden now is `not_found` even if it also changed, since `changed` would say that it is there.
*Test:* V-FETCH-001 to V-FETCH-004, V-MSG-007, V-MSG-008; the second look at rights is tested in the implementation, with a right taken away between the two.

**SPEC-MSG-18.** The first message on a connection SHOULD be `hello`, and its answer, the instance's card, MUST state only roles, options, scorings and limits the instance has.
*Why:* it saves a question that would be refused.
*Test:* V-MSG-002, V-MSG-003; whether the card is true shows itself when the suite runs what it claims.

**SPEC-MSG-19.** A receiver that gets two answers with one `id` from one child MUST keep the first and drop the second.
*Why:* a repeated message must not count twice.
*Test:* not testable by vector; `test_any_tree_equals_one_sort` shows that order does not matter, and a trial network repeats messages on purpose.

**SPEC-MSG-20.** Messages between two machines MUST travel over a connection that carries bytes whole and in order, is encrypted, and proves both ends.
*Why:* a question tells much about the person who asks. Which transport does this is left free; HTTP over TLS is the first proposed.
*Test:* not testable by vector; checked in the security review of a transport.

**SPEC-MSG-21.** A receiver MUST refuse as `invalid` whatever it cannot read or check, whatever bytes arrive, and MUST go on working afterwards.
*Why:* a stranger's message that ends an instance is an attack that costs one line. A number of 5,000 digits, a list where a name belongs or nesting without end is a broken message and not an error of the receiver.
*Test:* V-MSG-085, V-PLAN-081, V-CHILD-015, `test_whatever_arrives_the_answer_is_a_message_or_a_refusal`, `test_a_number_no_parser_takes_is_refused_before_it_is_read`.

**The byte limit binds before the others.** An answer with 1,000 hits and much evidence, or a cover of 100,000 long names, may not fit into 1,048,576 bytes. **One question reaches at most 1,000 instances** (SPEC-RIGHTS-19), and a wider one is not designed in this version: [part 9](09-rights-ownership-freshness.md) says what it would need. A sender whose answer does not fit refuses as `too_expensive`; a parent splits the cover. A document whose text alone does not fit cannot be copied by `changed` yet ([VQ-105](../open-questions.md)).

## If a decision is taken otherwise

- **VD-19, another encoding first:** rules 02 to 04 and 06 change their form. The canonical form stays, since it is only hashed.
- **VD-17, ignore the unknown:** rules 10 and 11 fall, and each answer has to list what it ignored.

## What changed from the outline

- A message without a right is refused unless the receiver's card says `anyone_may_ask`. The first text of 0.3 let it pass unless told otherwise.
- Since suite 0.3 a right says which messages it `allows`, names a plan only for `search` and `fetch`, and `fetch` names its collection. Before, `words`, `cards` and `changes` needed a right bound to a plan they do not have, and only `search` was checked.

- `cannot_speak` and `no_depth` are new codes. The outline had no answer for a wrong version or a used-up depth.
- `segments` are gone from the first version. Copies are made by documents; `segments-v1` is a name kept for later.
- `card` became two: that of an instance and that of a partition.
- Numbers (rules 05 to 07) are new. The outline said "written so that the same bits come back" and not how.

**Weakest point, by its author.** Refusing every unknown field is safe and rigid: the smallest addition needs a new protocol version on both sides. A realm whose phones update slowly will feel that. The way out, a leaf that states which additions it knows, is only half there (`options`).
