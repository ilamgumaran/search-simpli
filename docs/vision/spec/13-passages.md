# Part 13. How documents are cut into passages

**Status: Proposed.** Part of the [draft specification](README.md). Nothing here binds a build.

A long document is not one thing to find. It is cut into **passages** of about a page, and it is passages that are counted, scored and shown. So two programs that cut one file differently count other words, give other scores and point at other lines, though both read the same text. This part writes down the two ways of cutting this project uses today, so that someone else can do the same.

It says what the engine and its Python reference **do**, read from `zig/src/core/chunker.zig`, `zig/src/core/chunker_md.zig` and `src/search_platform/core.py` on 23 December 2026. It proposes nothing better. It rests on [VD-39](../decisions.md): that the cutter belongs to a collection's identity.

## 1. What a collection declares

| `cutter` | Cuts | For |
| --- | --- | --- |
| `line-window-v1` | Windows of whole lines, at most 1,600 characters, 3 lines shared | Plain text |
| `md-section-v1` | The same inside each section of a Markdown text | Notes, documents |
| `folder-v1` | Each document by what its owner declares, or else by the ending of its name | A folder of files |
| `record-v1` | **Not fixed.** The vectors use the name; no text says what it means ([VQ-119](../open-questions.md)) | Records of a catalogue |

**SPEC-PASS-01.** The name of a cutter MUST stand for all its rules and all its numbers, and a change of any of them MUST have a new name.
*Why:* a plan carries the name and nothing else (SPEC-PLAN-06). Whoever changes 1,600 to 1,200 under the old name is not found out.
*Test:* not testable by vector: by review of a change; the numbers stand in the goldens' heads.

**SPEC-PASS-02.** Under the cutter `folder-v1` a document MUST be cut by the cutter its owner declares for it, or else by `md-section-v1` if the last part of its name ends in `.md` or `.markdown`, in upper or lower case and with something before the point, and by `line-window-v1` otherwise; the name is what the document is called at its source, before a key is made from it; and a copy MUST cut as the owner's `cut_as` says and MUST NOT look at the key.
*Why:* a folder holds both kinds, and a collection names one cutter. A key may be a keyed hash of the path (SPEC-DATA-05), and a hash has no ending: by the key, one text would be cut in two ways, and give other passages, counts and places. The name `folder-v1` is a **working assumption** of this part; the engine has the rule and no name for it.
*Test:* V-CUT-001 to V-CUT-003, V-CUT-018, V-CUT-019, V-CUT-055 to V-CUT-057, V-CUT-060; beside them, `kindForPath` in `chunker.zig` and `chunker_for_path` in `core.py` do it, each with a test of its own.

Where the key is the path, as in today's engine, name and key are one and nothing changes. In `changed` each document carries `cut_as`: under `folder-v1` the name of the cutter used, under every other cutter `null`. It is no part of the document's hash, so an owner that changes it sends the document again. **The field is a working assumption** (VD-93).

## 2. Lines

**SPEC-PASS-03.** Lines MUST end at each of the ten characters U+000A, U+000B, U+000C, U+000D, U+001C, U+001D, U+001E, U+0085, U+2028 and U+2029, where U+000D followed by U+000A is one end, a text's last line needs no end, an end at the very end of the text opens no further line, and lines are counted from 1.
*Why:* a line number is the reader's way back to the source. These ten are what Python's `splitlines` takes; an editor that counts only U+000A will show another number in rare files.
*Test:* V-CUT-004, V-CUT-020 to V-CUT-023, V-CUT-050, V-CUT-051; beside them, [`chunk-golden.json`](../../../fixtures/chunk-golden.json) holds the Python reference and the engine to it.

**SPEC-PASS-04.** The size of a line MUST be its number of Unicode code points plus 1, the end of the line not counted by itself.
*Why:* bytes would cut Tamil text three times as fine as English; UTF-16 units would differ between languages of programming.
*Test:* V-CUT-005, V-CUT-024, V-CUT-048, V-CUT-054; beside them, [`chunk-golden.json`](../../../fixtures/chunk-golden.json) holds the Python reference and the engine to it.

## 3. Windows of lines: `line-window-v1`

**SPEC-PASS-05.** A window of `line-window-v1` MUST take its first line whatever its size, and then each following line as long as the sum of sizes is at most 1,600.
*Why:* no line is ever cut, so that a passage is always whole lines. The price: a file that is one long line is one long passage ([VQ-121](../open-questions.md)).
*Test:* V-CUT-005 to V-CUT-007, V-CUT-024 to V-CUT-027, V-CUT-047; beside them, [`chunk-golden.json`](../../../fixtures/chunk-golden.json) holds the Python reference and the engine to it.

**SPEC-PASS-06.** The first window MUST begin at the first line, each further one 3 lines before the line after the last window's end but at least one line after that window's beginning, and the window that takes the last line is the last.
*Why:* a sentence that falls on a cut stands whole in one of the two. The words of the shared lines count in both passages.
*Test:* V-CUT-008, V-CUT-009, V-CUT-025 to V-CUT-027, V-CUT-047, V-CUT-053; beside them, [`chunk-golden.json`](../../../fixtures/chunk-golden.json) holds the Python reference and the engine to it.

**SPEC-PASS-07.** The text of a passage MUST be its lines joined by one U+000A each, without the white space at both ends, and a window that is then empty gives no passage and takes no number.
*Why:* the same text on two systems with other ends of lines is the same passage.
*Test:* V-CUT-010, V-CUT-011, V-CUT-028, V-CUT-029, V-CUT-048; beside them, [`chunk-golden.json`](../../../fixtures/chunk-golden.json) holds the Python reference and the engine to it.

**SPEC-PASS-08.** The lines named with a passage MUST be the first and last line of its window, also where these are blank, and passages are numbered from 0 in the order in which they were cut.
*Why:* both numbers are sent and compared (SPEC-ANSWER-05, SPEC-MERGE-02). Trimmed line numbers would be as good a rule; it is not the one in use.
*Test:* V-CUT-011, V-CUT-028; beside them, [`chunk-golden.json`](../../../fixtures/chunk-golden.json) holds the Python reference and the engine to it, for the lines; the number is their order in the file.

## 4. Sections: `md-section-v1`

**SPEC-PASS-09.** `md-section-v1` MUST first drop a U+FEFF at the very beginning, and then leave out the front matter: a first line that is exactly `---`, up to the next line that is exactly `---` among the first 100 lines.
*Why:* front matter is about the note and not its text. `line-window-v1` keeps the U+FEFF as a character of line 1.
*Test:* V-CUT-012, V-CUT-013, V-CUT-030 to V-CUT-033; beside them, [`chunk-golden-md.json`](../../../fixtures/chunk-golden-md.json) holds the Python reference and the engine to it.

**SPEC-PASS-10.** A fence MUST open at a line that begins with three or more of the same character, backtick or tilde, and close at the next line that begins with at least as many of that character and has only white space after them, or else at the end of the text; nothing inside it is a heading.
*Why:* a `#` in a program is a remark, not a chapter.
*Test:* V-CUT-014, V-CUT-034 to V-CUT-037, V-CUT-052; beside them, [`chunk-golden-md.json`](../../../fixtures/chunk-golden-md.json) holds the Python reference and the engine to it.

**SPEC-PASS-11.** A heading MUST be either a line of one to six `#` followed by a space or a tab, or a line that is not blank, is not itself the underline of the heading above it, does not begin with `-`, `*`, `+`, `#` or a backtick, and stands directly above a line of only `=` or only `-` with nothing but spaces or tabs after them.
*Why:* these are the two forms of headings in Markdown, without its rarer cases, such as headings indented by a space. An underline serves one heading: of `a`, `==`, `==` only `a` is one.
*Test:* V-CUT-015, V-CUT-022, V-CUT-031, V-CUT-038 to V-CUT-041, V-CUT-049, V-CUT-054, V-CUT-058, V-CUT-059; beside them, [`chunk-golden-md.json`](../../../fixtures/chunk-golden-md.json) holds the Python reference and the engine to it.

**SPEC-PASS-12.** Each heading MUST begin a section that ends before the next heading of any level, the lines before the first heading are a section of their own, and each section is cut by rules 05 to 08 by itself, except that a fence of a size of at most 1,600 is taken whole or not at all, and a window that would begin inside such a fence begins at the fence instead, or after it if the last window began there or later.
*Why:* a passage that begins in one chapter and ends in the next answers neither. A program cut in half helps nobody, unless it is longer than a passage may be.
*Test:* V-CUT-001, V-CUT-016, V-CUT-017, V-CUT-042 to V-CUT-046, V-CUT-049 to V-CUT-054; beside them, [`chunk-golden-md.json`](../../../fixtures/chunk-golden-md.json) holds the Python reference and the engine to it.

**White space** here is the set of 29 characters that Python 3.9 calls so (Unicode 13.0.0): U+0009 to U+000D, U+001C to U+0020, U+0085, U+00A0, U+1680, U+2000 to U+200A, U+2028, U+2029, U+202F, U+205F and U+3000. It is part of both cutters' names.

**Example** *(invented)*. A note of eleven lines:

```text
 1  ---            4  intro          8  beta
 2  title: T       5  # One          9  (three backticks)
 3  ---            6  alpha         10  # not
                   7  ## Two        11  (three backticks)
```

It gives three passages: 0 is line 4; 1 is lines 5 and 6; 2 is lines 7 to 11. Line 10 is no heading, for it stands in a fence. Lines 1 to 3 are in no passage.

## 5. What the engine keeps and no message carries

For each passage of a Markdown text the engine also keeps the headings above it, from the top down, and the line of its own heading. It keeps the front matter's pairs of `key: value` for its outline. Neither takes part in a score, and [part 6](06-answer.md) has no field for them. Each passage also has an id of its own inside the engine (the first 20 hexadecimal digits of the SHA-256 of path, lines and text); in a message a passage is named by the document's key and hash and its number.

## 6. What this part does not say

- **How a file becomes a text**, and which fields and title it has: [VQ-120](../open-questions.md).
- **How records are cut:** [VQ-119](../open-questions.md).
- **What to do with a line longer than a message:** [VQ-121](../open-questions.md).
- **Whether these rules are complete:** [VQ-106](../open-questions.md). The two goldens hold 117 lists of passages from invented files, made by the Python reference. They hold the engine to the reference. A small third cutter, written in scratch from the twelve rules, gave the same passages as the reference on all 117 and on 20,000 random texts of awkward lines; but its writer had read the code.
- **A few cases of each rule are vectors** since suite 0.3 (V-CUT-001 to V-CUT-060), written by hand from the rules but for V-CUT-047 to V-CUT-054, which are taken from the goldens. The Python reference gives the same lines. The goldens are more.
- **One place where reference and engine differed**, found while writing this and mended since: for the ending of a name the reference folded letters by Unicode and the engine only A to Z, so a file whose ending is written with the Kelvin sign (U+212A) in place of the k of `.markdown` was Markdown for one and plain text for the other. Rule 02 means the engine's reading. No real file is likely to show it. The reference folds A to Z only since S9-T5, and the model, which had the same fault, since S9-T8; V-CUT-060 holds it ([VQ-300](../open-questions.md)).

## If a decision is taken otherwise

- **VD-39 no** (the cutter is not part of the identity): this part becomes a description, and equal scores between two programs that index files are no longer promised.

**Weakest point, by its author.** The rules were read out of the code by someone who had the code before him. Whether the words alone are enough for someone who has not, nobody knows; rule 12 is long, and long rules are where a second reader goes wrong. Nor is it said anywhere why 1,600 and 3: they are what the project began with.
