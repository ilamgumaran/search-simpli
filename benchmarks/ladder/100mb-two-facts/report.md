# Ladder report: 100MB (100 MB, the ladder's first step)

Every figure here is measured at this size on this machine under the load shown, unless it is called a forecast. Nothing is extrapolated.

Commit ab9df37997c4e5e14998df268b14c890519ff19f. searchd SHA-256 d3e680c832072fdbafbddddcc5caf3711e62d4371952b14a20d45b6e7f321082. Library SHA-256 00a425d5a53a67e16c2c702e13bf87f5273e916a2ba8c61b054cf68fb0f81155.
Machine: Apple M5 Pro, 48 GiB, OS macOS 26.6.2, compiler zig 0.16.0. Load average at start [2.39, 2.89, 2.69], at end [2.78, 3.34, 2.8].
Corpus: generator ladder-corpus-1-two-facts, seed 20261227, manifest SHA-256 e205f73899290265eabf17cf0f3d93693f060b9646355a3629ac86d24a42426b, needles SHA-256 965e7b8571a1742b2ee58962b943e5355c346f851e66a885e0b33e493043fc82.

## Commands

    python3 scripts/ladder/harness_stage.py corpus --root LADDER_ROOT --run RUN --stage 100MB --way WAY --searchd SEARCHD --lib LIBRARY --two-facts
    python3 scripts/ladder/harness_stage.py validate --root LADDER_ROOT --run RUN
    python3 scripts/ladder/harness_stage.py build --root LADDER_ROOT --run RUN
    python3 scripts/ladder/harness_stage.py check --root LADDER_ROOT --run RUN
    python3 scripts/ladder/harness_stage.py load --root LADDER_ROOT --run RUN
    python3 scripts/ladder/harness_stage.py control --root LADDER_ROOT --run RUN
    python3 scripts/ladder/harness_stage.py report --root LADDER_ROOT --run a-mends --with b-mends
    way b: searchd index CORPUS --out INDEX --max-total-bytes 117065688 --keep-generations 2 --filename-index

## Files and bytes

|  | files | bytes |
| --- | --- | --- |
| offered | 7336 | 110492488 |
| indexed (way a) | 7331 | 100000000 |
| waiting | 0 | 0 |
| left out | 5 |  |

Left out, by reason: invalid_utf8 3, left_out_by_host 1, too_large 1.

## Builds

### Way a: batches named by a host (ss_apply_changes, keep_generations 2)

Status: **done**. Written in all: 190054400 bytes.
Forecast (index = 2.600 x text (the larger of the forecast's ratios); a generation is written 1.42 times with scratch and costs 2097152 bytes beyond its text; way a; peak is three generations; 1 batch(es) counted from the files): peak 786291456, written 371297152.

Batches: 1. Seconds in all: 3.3. Highest folder size: 189.9 MB. Highest footprint: 946.6 MiB; under 16 GiB: yes.

The footprint is of the whole process, which holds the host's request (its bytes beside) and the engine; the engine's own part cannot be told apart from inside one process.

| batch | offered MB | new MB | files | passages | generation MB | scratch peak MB | written by system (logical) MB | written by listing MB | pruned MB | peak MiB | request MB | s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 110.5 | 100.0 | 7331 | 100775 | 189.9 | 0.0 | 190.1 | 189.9 | 0.0 | 946.6 | 148.2 | 3.33 |

### Way b: one bulk build (searchd index, --max-total-bytes raised)

Status: **done**. Written in all: 190083072 bytes.
Forecast (index = 2.600 x text (the larger of the forecast's ratios); a generation is written 1.42 times with scratch and costs 2097152 bytes beyond its text; way b; peak is one generation with scratch): peak 371297152, written 371297152.

Batches: 1. Seconds in all: 2.5. Highest folder size: 189.9 MB. Highest footprint: 598.2 MiB; under 16 GiB: yes.
Reasons call (the folder command again with --update, for the reasons of the files left out): 0.26 s, 16384 bytes written, footprint 39.2 MiB, published a generation: False.

| batch | offered MB | new MB | files | passages | generation MB | scratch peak MB | written by system (logical) MB | written by listing MB | pruned MB | peak MiB | request MB | s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 110.5 | 100.0 | 7331 | 100775 | 189.9 | 0.0 | 190.1 | 189.9 | 0.0 | 598.2 | - | 2.52 |

## Load

Latencies count from the time a question was due. The door `searchd serve --http` answers one connection at a time.

| arm | rate /s | s | clients | offered | offered with an answer in the corpus | all places found | some places found | no place found | no answer expected | refused | error | too_late | never_sent | answered in time, right or not / offered | all places found and in time / offered | p50 ms | p95 ms | p99 ms | sent after due p95 ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

With kinds of both sorts in a load, "some places found" adds an answer that found a witness of a fact said twice to one that found one of two facts needed, and "all places found" holds the kind with a fact in no file when only its present fact was found.

## Gates at zero

| gate | failures | over | verdict |
| --- | --- | --- | --- |
| citation_unreadable | 0 | 4200 | pass |
| difference_from_exact_plan | 0 | 570 | pass |
| expected_place_missing | 0 | 240 | pass |
| label_leak | 0 | 2200 | pass |
| silently_missing_files | 0 | 14660 | pass |

The gate on rights (label_leak) was taken over way a.
citation_unreadable counts passages that are not **equal in the engine's form** to the cited lines of an eligible file of the manifest (lines joined by LF, white space off both ends, the byte order mark dropped in Markdown). It does not say equal to the byte.
A gate not run says why in the list of what was not measured; it makes correctness "not judged".
expected_place_missing counts a question of one place whose place is not in the first ten, and a question of two places with neither there. Both witnesses of the questions of one fact said twice were found in the first ten in 22 of 40 answers. The kinds of two different facts are reported and are not in this gate.
Of the MCP door this says only that a reply came: what the reply holds is not read.
The exact plan compares path, lines, score and text. A place counts as found only when the results together hold every line of it; for a fact that is only in a file's name the figure is "file found".

In the figures by kind a count is of questions with every expected place found: for a kind of one fact said twice, both witnesses; for a kind with a fact in no file, the present fact.

## Questions of two places, over the results kept

Kinds of one fact said in two places (either place answers, so the words are witnesses): two_files. Kinds of two different facts (both are needed, so the words are facts): two_facts_one_missing, two_facts_one_name, two_facts_two_names.

Counted over the 50 results that `check` keeps for each question no label guards (on way a, asked by one who sees every file).

Way a: the 50-deep answers, read back, 9000 results of the 180 questions no label guards (80 of them in the tables below): not readable (file or lines) 0, out of scope 0, text not the cited lines' 0 (figures, not gates). A result that does not read back keeps its rank and gets no credit for a place.

Way b: the 50-deep answers, read back, 9000 results of the 180 questions no label guards (80 of them in the tables below): not readable (file or lines) 0, out of scope 0, text not the cited lines' 0 (figures, not gates). A result that does not read back keeps its rank and gets no credit for a place.

### Places found

| way | kind | questions | outcome | first 1 | first 3 | first 10 | first 20 | first 30 | first 50 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| way a | two_facts_one_missing | 20 | present fact found | 4 | 5 | 15 | 20 | 20 | 20 |
| way a | two_facts_one_missing | 20 | present fact not found | 16 | 15 | 5 | 0 | 0 | 0 |
| way a | two_facts_one_name | 20 | all facts found | 0 | 3 | 20 | 20 | 20 | 20 |
| way a | two_facts_one_name | 20 | some facts found | 10 | 14 | 0 | 0 | 0 | 0 |
| way a | two_facts_one_name | 20 | no fact found | 10 | 3 | 0 | 0 | 0 | 0 |
| way a | two_facts_two_names | 20 | all facts found | 0 | 20 | 20 | 20 | 20 | 20 |
| way a | two_facts_two_names | 20 | some facts found | 20 | 0 | 0 | 0 | 0 | 0 |
| way a | two_facts_two_names | 20 | no fact found | 0 | 0 | 0 | 0 | 0 | 0 |
| way a | two_files | 20 | both witnesses found | 0 | 7 | 11 | 20 | 20 | 20 |
| way a | two_files | 20 | a witness found | 5 | 13 | 9 | 0 | 0 | 0 |
| way a | two_files | 20 | no witness found | 15 | 0 | 0 | 0 | 0 | 0 |
| way b | two_facts_one_missing | 20 | present fact found | 4 | 5 | 15 | 20 | 20 | 20 |
| way b | two_facts_one_missing | 20 | present fact not found | 16 | 15 | 5 | 0 | 0 | 0 |
| way b | two_facts_one_name | 20 | all facts found | 0 | 3 | 20 | 20 | 20 | 20 |
| way b | two_facts_one_name | 20 | some facts found | 10 | 14 | 0 | 0 | 0 | 0 |
| way b | two_facts_one_name | 20 | no fact found | 10 | 3 | 0 | 0 | 0 | 0 |
| way b | two_facts_two_names | 20 | all facts found | 0 | 20 | 20 | 20 | 20 | 20 |
| way b | two_facts_two_names | 20 | some facts found | 20 | 0 | 0 | 0 | 0 | 0 |
| way b | two_facts_two_names | 20 | no fact found | 0 | 0 | 0 | 0 | 0 | 0 |
| way b | two_files | 20 | both witnesses found | 0 | 7 | 11 | 20 | 20 | 20 |
| way b | two_files | 20 | a witness found | 5 | 13 | 9 | 0 | 0 | 0 |
| way b | two_files | 20 | no witness found | 15 | 0 | 0 | 0 | 0 | 0 |

### Rank of the lower-ranked place

| way | kind | questions | outcome | first 1 | first 3 | first 10 | first 20 | first 30 | first 50 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| way a | two_facts_one_name | 20 | found | 0 | 3 | 20 | 20 | 20 | 20 |
| way a | two_facts_one_name | 20 | another passage of the file only | 0 | 0 | 0 | 0 | 0 | 0 |
| way a | two_facts_one_name | 20 | not among them | 20 | 17 | 0 | 0 | 0 | 0 |
| way a | two_facts_two_names | 20 | found | 0 | 20 | 20 | 20 | 20 | 20 |
| way a | two_facts_two_names | 20 | another passage of the file only | 0 | 0 | 0 | 0 | 0 | 0 |
| way a | two_facts_two_names | 20 | not among them | 20 | 0 | 0 | 0 | 0 | 0 |
| way a | two_files | 20 | found | 0 | 7 | 11 | 20 | 20 | 20 |
| way a | two_files | 20 | another passage of the file only | 0 | 0 | 0 | 0 | 0 | 0 |
| way a | two_files | 20 | not among them | 20 | 13 | 9 | 0 | 0 | 0 |
| way b | two_facts_one_name | 20 | found | 0 | 3 | 20 | 20 | 20 | 20 |
| way b | two_facts_one_name | 20 | another passage of the file only | 0 | 0 | 0 | 0 | 0 | 0 |
| way b | two_facts_one_name | 20 | not among them | 20 | 17 | 0 | 0 | 0 | 0 |
| way b | two_facts_two_names | 20 | found | 0 | 20 | 20 | 20 | 20 | 20 |
| way b | two_facts_two_names | 20 | another passage of the file only | 0 | 0 | 0 | 0 | 0 | 0 |
| way b | two_facts_two_names | 20 | not among them | 20 | 0 | 0 | 0 | 0 | 0 |
| way b | two_files | 20 | found | 0 | 7 | 11 | 20 | 20 | 20 |
| way b | two_files | 20 | another passage of the file only | 0 | 0 | 0 | 0 | 0 | 0 |
| way b | two_files | 20 | not among them | 20 | 13 | 9 | 0 | 0 | 0 |

## Figures (not gates)

```json
{
 "both_places_in_first_ten": {
  "answers": 40,
  "both": 22
 },
 "deep_answers": {
  "way a": {
   "not_readable": 0,
   "out_of_scope": 0,
   "read_back": true,
   "results": 9000,
   "text_not_the_cited_lines": 0
  },
  "way b": {
   "not_readable": 0,
   "out_of_scope": 0,
   "read_back": true,
   "results": 9000,
   "text_not_the_cited_lines": 0
  }
 },
 "exact_plan": {
  "way a against way b, every question no label guards": {
   "compared": 180,
   "differ": 0,
   "differ_by_kind": {},
   "fields": "path, lines, score, text",
   "first_of_each_kind": {},
   "not_in_both": 0,
   "order_by_kind": {},
   "order_of_equal_scores": 0,
   "other_passage_by_kind": {},
   "other_passage_same_file_same_score": 0,
   "same": 180
  },
  "way a: serve against the command line": {
   "compared": 180,
   "differ": 0,
   "differ_by_kind": {},
   "fields": "path, lines, score, text",
   "first_of_each_kind": {},
   "order_by_kind": {},
   "order_of_equal_scores": 0,
   "other_passage_by_kind": {},
   "other_passage_same_file_same_score": 0,
   "same": 180
  },
  "way b against the search without an index": {
   "compared": 30,
   "differ": 0,
   "differ_by_kind": {},
   "fields": "path, lines, score, text",
   "first_of_each_kind": {},
   "order_by_kind": {},
   "order_of_equal_scores": 0,
   "other_passage_by_kind": {},
   "other_passage_same_file_same_score": 0,
   "per_kind": 3,
   "same": 30,
   "seconds": [
    2.0273962920000024,
    2.023713791999999,
    2.0146252920000016,
    2.039002916000001,
    2.001329582999997,
    2.0256367080000004,
    2.022397834000003,
    2.0321068750000038,
    2.040910916999998,
    2.035973249999998,
    2.012255040999996,
    2.035926332999999,
    2.028116582999999,
    2.0112952499999963,
    2.014781916000004,
    2.025773459,
    2.0064135840000006,
    2.0104899999999972,
    2.001146917,
    1.9960972499999983,
    1.952978542000011,
    1.9823358330000076,
    1.9594769999999926,
    1.983841874999996,
    1.9810280840000019,
    2.0057935420000064,
    1.9841509580000007,
    2.0148859589999972,
    1.9783697499999988,
    1.9506409170000012
   ]
  },
  "way b: serve against the command line": {
   "compared": 180,
   "differ": 0,
   "differ_by_kind": {},
   "fields": "path, lines, score, text",
   "first_of_each_kind": {},
   "order_by_kind": {},
   "order_of_equal_scores": 0,
   "other_passage_by_kind": {},
   "other_passage_same_file_same_score": 0,
   "same": 180
  }
 },
 "found_by_kind_serve": {
  "way a": {
   "changed": {
    "first_1": 17,
    "first_10": 20,
    "first_3": 20,
    "needles": 20
   },
   "filename_only (file found)": {
    "first_1": 20,
    "first_10": 20,
    "first_3": 20,
    "needles": 20
   },
   "identifier": {
    "first_1": 18,
    "first_10": 20,
    "first_3": 20,
    "needles": 20
   },
   "labelled": {
    "first_1": 8,
    "first_10": 20,
    "first_3": 19,
    "needles": 20
   },
   "name": {
    "first_1": 13,
    "first_10": 20,
    "first_3": 20,
    "needles": 20
   },
   "two_facts_one_missing": {
    "first_1": 4,
    "first_10": 15,
    "first_3": 5,
    "needles": 20
   },
   "two_facts_one_name": {
    "first_1": 0,
    "first_10": 20,
    "first_3": 3,
    "needles": 20
   },
   "two_facts_two_names": {
    "first_1": 0,
    "first_10": 20,
    "first_3": 20,
    "needles": 20
   },
   "two_files": {
    "first_1": 0,
    "first_10": 11,
    "first_3": 7,
    "needles": 20
   }
  },
  "way b": {
   "changed": {
    "first_1": 17,
    "first_10": 20,
    "first_3": 20,
    "needles": 20
   },
   "filename_only (file found)": {
    "first_1": 20,
    "first_10": 20,
    "first_3": 20,
    "needles": 20
   },
   "identifier": {
    "first_1": 18,
    "first_10": 20,
    "first_3": 20,
    "needles": 20
   },
   "labelled": {
    "first_1": 8,
    "first_10": 20,
    "first_3": 19,
    "needles": 20
   },
   "name": {
    "first_1": 13,
    "first_10": 20,
    "first_3": 20,
    "needles": 20
   },
   "two_facts_one_missing": {
    "first_1": 4,
    "first_10": 15,
    "first_3": 5,
    "needles": 20
   },
   "two_facts_one_name": {
    "first_1": 0,
    "first_10": 20,
    "first_3": 3,
    "needles": 20
   },
   "two_facts_two_names": {
    "first_1": 0,
    "first_10": 20,
    "first_3": 20,
    "needles": 20
   },
   "two_files": {
    "first_1": 0,
    "first_10": 11,
    "first_3": 7,
    "needles": 20
   }
  }
 },
 "index_bytes_per_text_byte": {
  "way a": 1.89893306,
  "way b": 1.89883722
 },
 "kinds_by_sort": {
  "facts": [
   "two_facts_one_missing",
   "two_facts_one_name",
   "two_facts_two_names"
  ],
  "witnesses": [
   "two_files"
  ]
 },
 "memory": {
  "way a": {
   "highest_footprint_bytes": 992626056,
   "under_16_gib": "yes"
  },
  "way b": {
   "highest_footprint_bytes": 627246064,
   "under_16_gib": "yes"
  }
 },
 "serve": {},
 "two_places": {
  "way a": {
   "two_facts_one_missing": {
    "at": {
     "1": {
      "present fact found": 4,
      "present fact not found": 16
     },
     "10": {
      "present fact found": 15,
      "present fact not found": 5
     },
     "20": {
      "present fact found": 20,
      "present fact not found": 0
     },
     "3": {
      "present fact found": 5,
      "present fact not found": 15
     },
     "30": {
      "present fact found": 20,
      "present fact not found": 0
     },
     "50": {
      "present fact found": 20,
      "present fact not found": 0
     }
    },
    "questions": 20,
    "sort": "facts"
   },
   "two_facts_one_name": {
    "at": {
     "1": {
      "all facts found": 0,
      "no fact found": 10,
      "some facts found": 10
     },
     "10": {
      "all facts found": 20,
      "no fact found": 0,
      "some facts found": 0
     },
     "20": {
      "all facts found": 20,
      "no fact found": 0,
      "some facts found": 0
     },
     "3": {
      "all facts found": 3,
      "no fact found": 3,
      "some facts found": 14
     },
     "30": {
      "all facts found": 20,
      "no fact found": 0,
      "some facts found": 0
     },
     "50": {
      "all facts found": 20,
      "no fact found": 0,
      "some facts found": 0
     }
    },
    "lower_place": {
     "1": {
      "another passage of the file only": 0,
      "found": 0,
      "not among them": 20
     },
     "10": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     },
     "20": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     },
     "3": {
      "another passage of the file only": 0,
      "found": 3,
      "not among them": 17
     },
     "30": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     },
     "50": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     }
    },
    "questions": 20,
    "sort": "facts"
   },
   "two_facts_two_names": {
    "at": {
     "1": {
      "all facts found": 0,
      "no fact found": 0,
      "some facts found": 20
     },
     "10": {
      "all facts found": 20,
      "no fact found": 0,
      "some facts found": 0
     },
     "20": {
      "all facts found": 20,
      "no fact found": 0,
      "some facts found": 0
     },
     "3": {
      "all facts found": 20,
      "no fact found": 0,
      "some facts found": 0
     },
     "30": {
      "all facts found": 20,
      "no fact found": 0,
      "some facts found": 0
     },
     "50": {
      "all facts found": 20,
      "no fact found": 0,
      "some facts found": 0
     }
    },
    "lower_place": {
     "1": {
      "another passage of the file only": 0,
      "found": 0,
      "not among them": 20
     },
     "10": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     },
     "20": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     },
     "3": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     },
     "30": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     },
     "50": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     }
    },
    "questions": 20,
    "sort": "facts"
   },
   "two_files": {
    "at": {
     "1": {
      "a witness found": 5,
      "both witnesses found": 0,
      "no witness found": 15
     },
     "10": {
      "a witness found": 9,
      "both witnesses found": 11,
      "no witness found": 0
     },
     "20": {
      "a witness found": 0,
      "both witnesses found": 20,
      "no witness found": 0
     },
     "3": {
      "a witness found": 13,
      "both witnesses found": 7,
      "no witness found": 0
     },
     "30": {
      "a witness found": 0,
      "both witnesses found": 20,
      "no witness found": 0
     },
     "50": {
      "a witness found": 0,
      "both witnesses found": 20,
      "no witness found": 0
     }
    },
    "lower_place": {
     "1": {
      "another passage of the file only": 0,
      "found": 0,
      "not among them": 20
     },
     "10": {
      "another passage of the file only": 0,
      "found": 11,
      "not among them": 9
     },
     "20": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     },
     "3": {
      "another passage of the file only": 0,
      "found": 7,
      "not among them": 13
     },
     "30": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     },
     "50": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     }
    },
    "questions": 20,
    "sort": "witnesses"
   }
  },
  "way b": {
   "two_facts_one_missing": {
    "at": {
     "1": {
      "present fact found": 4,
      "present fact not found": 16
     },
     "10": {
      "present fact found": 15,
      "present fact not found": 5
     },
     "20": {
      "present fact found": 20,
      "present fact not found": 0
     },
     "3": {
      "present fact found": 5,
      "present fact not found": 15
     },
     "30": {
      "present fact found": 20,
      "present fact not found": 0
     },
     "50": {
      "present fact found": 20,
      "present fact not found": 0
     }
    },
    "questions": 20,
    "sort": "facts"
   },
   "two_facts_one_name": {
    "at": {
     "1": {
      "all facts found": 0,
      "no fact found": 10,
      "some facts found": 10
     },
     "10": {
      "all facts found": 20,
      "no fact found": 0,
      "some facts found": 0
     },
     "20": {
      "all facts found": 20,
      "no fact found": 0,
      "some facts found": 0
     },
     "3": {
      "all facts found": 3,
      "no fact found": 3,
      "some facts found": 14
     },
     "30": {
      "all facts found": 20,
      "no fact found": 0,
      "some facts found": 0
     },
     "50": {
      "all facts found": 20,
      "no fact found": 0,
      "some facts found": 0
     }
    },
    "lower_place": {
     "1": {
      "another passage of the file only": 0,
      "found": 0,
      "not among them": 20
     },
     "10": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     },
     "20": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     },
     "3": {
      "another passage of the file only": 0,
      "found": 3,
      "not among them": 17
     },
     "30": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     },
     "50": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     }
    },
    "questions": 20,
    "sort": "facts"
   },
   "two_facts_two_names": {
    "at": {
     "1": {
      "all facts found": 0,
      "no fact found": 0,
      "some facts found": 20
     },
     "10": {
      "all facts found": 20,
      "no fact found": 0,
      "some facts found": 0
     },
     "20": {
      "all facts found": 20,
      "no fact found": 0,
      "some facts found": 0
     },
     "3": {
      "all facts found": 20,
      "no fact found": 0,
      "some facts found": 0
     },
     "30": {
      "all facts found": 20,
      "no fact found": 0,
      "some facts found": 0
     },
     "50": {
      "all facts found": 20,
      "no fact found": 0,
      "some facts found": 0
     }
    },
    "lower_place": {
     "1": {
      "another passage of the file only": 0,
      "found": 0,
      "not among them": 20
     },
     "10": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     },
     "20": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     },
     "3": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     },
     "30": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     },
     "50": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     }
    },
    "questions": 20,
    "sort": "facts"
   },
   "two_files": {
    "at": {
     "1": {
      "a witness found": 5,
      "both witnesses found": 0,
      "no witness found": 15
     },
     "10": {
      "a witness found": 9,
      "both witnesses found": 11,
      "no witness found": 0
     },
     "20": {
      "a witness found": 0,
      "both witnesses found": 20,
      "no witness found": 0
     },
     "3": {
      "a witness found": 13,
      "both witnesses found": 7,
      "no witness found": 0
     },
     "30": {
      "a witness found": 0,
      "both witnesses found": 20,
      "no witness found": 0
     },
     "50": {
      "a witness found": 0,
      "both witnesses found": 20,
      "no witness found": 0
     }
    },
    "lower_place": {
     "1": {
      "another passage of the file only": 0,
      "found": 0,
      "not among them": 20
     },
     "10": {
      "another passage of the file only": 0,
      "found": 11,
      "not among them": 9
     },
     "20": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     },
     "3": {
      "another passage of the file only": 0,
      "found": 7,
      "not among them": 13
     },
     "30": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     },
     "50": {
      "another passage of the file only": 0,
      "found": 20,
      "not among them": 0
     }
    },
    "questions": 20,
    "sort": "witnesses"
   }
  }
 },
 "unanswerable_questions_that_got_results": 40
}
```

## Controls

```json
{
 "corpus_controls_by_way": {
  "way a": {
   "controls": [
    {
     "agrees": true,
     "engine": "too_large",
     "manifest": "over_limit",
     "path": "controls/over-the-limit.txt"
    },
    {
     "agrees": true,
     "engine": "invalid_utf8",
     "manifest": "not_utf8",
     "path": "controls/not-utf8.txt"
    },
    {
     "agrees": false,
     "engine": "invalid_utf8",
     "manifest": "unsupported_pdf",
     "path": "controls/made-up.pdf"
    },
    {
     "agrees": false,
     "engine": "invalid_utf8",
     "manifest": "binary_image",
     "path": "controls/scan-0001"
    },
    {
     "agrees": false,
     "engine": "indexed, 0 passage(s)",
     "manifest": "empty",
     "path": "controls/empty.txt"
    },
    {
     "agrees": true,
     "engine": "left_out_by_host",
     "manifest": "unreadable",
     "path": "controls/cannot-be-read.txt"
    }
   ],
   "counted": 3
  },
  "way b": {
   "controls": [
    {
     "agrees": true,
     "engine": "too_large",
     "manifest": "over_limit",
     "path": "controls/over-the-limit.txt"
    },
    {
     "agrees": true,
     "engine": "unreadable",
     "manifest": "not_utf8",
     "path": "controls/not-utf8.txt"
    },
    {
     "agrees": true,
     "engine": "not read (the engine counts 1 document)",
     "manifest": "unsupported_pdf",
     "path": "controls/made-up.pdf"
    },
    {
     "agrees": true,
     "engine": "not read (the engine counts 1 binary)",
     "manifest": "binary_image",
     "path": "controls/scan-0001"
    },
    {
     "agrees": false,
     "engine": "indexed, 0 passage(s)",
     "manifest": "empty",
     "path": "controls/empty.txt"
    },
    {
     "agrees": true,
     "engine": "unreadable",
     "manifest": "unreadable",
     "path": "controls/cannot-be-read.txt"
    }
   ],
   "counted": 1
  }
 },
 "direct_search_no_index": {
  "differ": 0,
  "questions": 30,
  "seconds_max": 2.040910916999998,
  "seconds_p50": 2.0112952499999963
 },
 "mcp_one_call": {
  "exit_status": 0,
  "initialized": true,
  "seconds": 0.111,
  "tool_call_answered": true
 },
 "rg": "not run: not installed"
}
```

## Not measured

- scratch files the engine unlinks at once: the folder walk cannot see them; only the system's write count does
- a child that starts and ends between two samples
- bytes read that the file cache served (the system counts bytes from the device)
- memory pressure, temperature and unified memory used by a graphics processor
- swap growth
- power mode
- energy
- the free space before and after readers close (no reader was held open across a batch)
- the engine's own part of way a's footprint: one process holds the host's request and the engine, and they cannot be told apart inside it
- load: no named run has a load step
- way c: not run: this run asks for ways a and b

## The plan's gates

| gate | verdict | why |
| --- | --- | --- |
| complete ingest | pass | way a: every eligible file indexed or named |
| correctness | pass | all five counts are zero |
| stable updates | not run | no update arm |
| resource safety | reported (no gate yet) | peaks, the 16 GiB answer and forecasts by build |
| build | reported (no gate yet) | seconds per batch are in the builds |
| search | not run | the load table |
| relevance | reported (no gate yet) | FTS5 beside it; no margin is fixed |
| llm utility | not run | no model before the report on 1 GB |
| efficiency | not run | no cost per grounded answer without a model |
| durability | not run | the engine's conformance suites are not run by the harness |

