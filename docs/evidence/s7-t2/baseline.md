# Local-context score

`searchd` sha256 `15d437328525f0f2a57100492c46b7d0967127ee3fde7d7cb00e5634f8faf629` (main 6f75862b, ReleaseFast, searchd sha256 15d437328525f0f2a57100492c46b7d0967127ee3fde7d7cb00e5634f8faf629).
Cases `fixtures/local-context/cases.json` sha256 `7d246b0df6674c20772ee07d34f47bee232180287f55e59ddc283f2d0ec4fefc`: 58 cases, 44 tuning (including 7 cases the cases file marks held out, scored as tuning, see the document) and 14 held out (counts only).
Folder sha256 `cf8f7c05d0c5367c33e4a59b06f5bde87bfe5c0776e2ff978edd2219d57015ca`, 198 files; the `index` surface was fed 197 files by `apply` (5 with no time; `club/photos/slipway.bin` not sent).
Top 10 results, budgets 6,000 and 4,096 bytes, paths compared after NFC. Headline setting: the engine's own default (no `search_field`, no `retrieval_mode` sent). Second complete set: `search_field` both.
Citation validity: 0 invalid of 1404 cited passages or hits.
A cell is `withheld` where the held-out part has fewer than 3 cases of that kind (ruling 29).

# Headline: the engine's own default setting

## `direct`, as asked

| Family (tuning cases) | n | not expressible | errors | answered 6,000 | answered 4,096 | truthfully incomplete by path 6,000 | truthfully incomplete by count 6,000 | must-not-cite 6,000 | navigation met | false support | files named: all / some / none | counts too_large eq/fewer/more | counts unreadable eq/fewer/more | false alarm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one-file | 6 | 6 | 0 | 0/6 | 0/6 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| path-prefix | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/1 |
| kind | 3 | 3 | 0 | 0/3 | 0/3 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| time-range | 3 | 3 | 0 | 0/3 | 0/3 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| name-vs-body | 5 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 3 | 0/3 | 0/0 | 0 / 0 / 2 (of 2) | 2/0/0 | 2/0/0 | 0/3 |
| literal | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/0 |
| multi-source | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 4/0/0 | 4/0/0 | 0/0 |
| incomplete | 5 | 0 | 0 | 0/5 | 0/5 | 0 | 5 | 0 | 0/0 | 0/0 | 0 / 0 / 5 (of 5) | 5/0/0 | 5/0/0 | 0/0 |
| negative | 3 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 1 | 0/0 | 1/3 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/2 |
| large-file | 4 | 0 | 0 | 1/4 | 1/4 | 0 | 3 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 1/1 |
| two-scripts | 4 | 0 | 0 | 3/4 | 3/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 4/0/0 | 4/0/0 | 0/0 |
| **total, tuning** | 44 | 12 | 0 | 17/38 | 17/38 | 0 | 8 | 6 | 0/3 | 1/3 | 0 / 0 / 25 (of 25) | 25/0/0 | 25/0/0 | 1/7 |
| total, tuning, without `two-scripts` | 40 | 12 | 0 | 14/34 | 14/34 | 0 | 8 | 6 | 0/3 | 1/3 | 0 / 0 / 21 (of 21) | 21/0/0 | 21/0/0 | 1/7 |
| `one-file/heading` (one case) | 1 | 1 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| `path-prefix/boundary` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/1 |
| `time-range/without` (one case) | 1 | 1 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| `incomplete/not_text` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 1 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/0 |
| `negative/unscoped` (one case) | 1 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 0 | 0/0 | 0/1 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/0 |
| `large-file/under-cap` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `two-scripts/latin-query` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/0 |
| `literal` sent as `scan`, tuning (control for exactness) | 2 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 2 (of 2) | 2/0/0 | 2/0/0 | 0/0 |
| **held out (14): published numbers only** | 14 | 4 | tuning only | 8/8 | 8/8 | tuning only | tuning only | 3/6 | tuning only | tuning only | tuning only | tuning only | tuning only | tuning only |

## `direct`, nearest today

| Family (tuning cases) | n | not expressible | errors | answered 6,000 | answered 4,096 | truthfully incomplete by path 6,000 | truthfully incomplete by count 6,000 | must-not-cite 6,000 | navigation met | false support | files named: all / some / none | counts too_large eq/fewer/more | counts unreadable eq/fewer/more | false alarm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one-file | 6 | 0 | 0 | 6/6 | 6/6 | 0 | 0 | 6 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/6 |
| path-prefix | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/1 |
| kind | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 3 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/0 |
| time-range | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 3 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 3/3 |
| name-vs-body | 5 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 3 | 0/3 | 0/0 | 0 / 0 / 2 (of 2) | 2/0/0 | 2/0/0 | 0/3 |
| literal | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/0 |
| multi-source | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 4/0/0 | 4/0/0 | 0/0 |
| incomplete | 5 | 0 | 0 | 0/5 | 0/5 | 0 | 5 | 0 | 0/0 | 0/0 | 0 / 0 / 5 (of 5) | 5/0/0 | 5/0/0 | 0/0 |
| negative | 3 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 1 | 0/0 | 1/3 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/2 |
| large-file | 4 | 0 | 0 | 1/4 | 1/4 | 0 | 3 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 1/1 |
| two-scripts | 4 | 0 | 0 | 3/4 | 3/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 4/0/0 | 4/0/0 | 0/0 |
| **total, tuning** | 44 | 0 | 0 | 29/38 | 29/38 | 0 | 8 | 18 | 0/3 | 1/3 | 0 / 0 / 28 (of 28) | 28/0/0 | 28/0/0 | 4/16 |
| total, tuning, without `two-scripts` | 40 | 0 | 0 | 26/34 | 26/34 | 0 | 8 | 18 | 0/3 | 1/3 | 0 / 0 / 24 (of 24) | 24/0/0 | 24/0/0 | 4/16 |
| `one-file/heading` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/1 |
| `path-prefix/boundary` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/1 |
| `time-range/without` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `incomplete/not_text` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 1 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/0 |
| `negative/unscoped` (one case) | 1 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 0 | 0/0 | 0/1 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/0 |
| `large-file/under-cap` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `two-scripts/latin-query` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/0 |
| `literal` sent as `scan`, tuning (control for exactness) | 2 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 2 (of 2) | 2/0/0 | 2/0/0 | 0/0 |
| **held out (14): published numbers only** | 14 | 0 | tuning only | 12/12 | 12/12 | tuning only | tuning only | 7/10 | tuning only | tuning only | tuning only | tuning only | tuning only | tuning only |

## `index`, as asked

| Family (tuning cases) | n | not expressible | errors | answered 6,000 | answered 4,096 | truthfully incomplete by path 6,000 | truthfully incomplete by count 6,000 | must-not-cite 6,000 | navigation met | false support | files named: all / some / none | counts too_large eq/fewer/more | counts unreadable eq/fewer/more | false alarm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one-file | 6 | 0 | 0 | 6/6 | 6/6 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 6/6 |
| path-prefix | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 2/1/0 | 0/3/0 | 1/1 |
| kind | 3 | 3 | 0 | 0/3 | 0/3 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| time-range | 3 | 3 | 0 | 0/3 | 0/3 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| name-vs-body | 5 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 3 | 0/3 | 0/0 | 0 / 0 / 2 (of 2) | 0/2/0 | 0/2/0 | 3/3 |
| literal | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 2/1/0 | 2/1/0 | 0/0 |
| multi-source | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 0/4/0 | 0/4/0 | 0/0 |
| incomplete | 5 | 0 | 0 | 0/5 | 0/5 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 5 (of 5) | 0/5/0 | 0/5/0 | 0/0 |
| negative | 3 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 1 | 0/0 | 1/3 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 2/2 |
| large-file | 4 | 0 | 0 | 1/4 | 1/4 | 0 | 3 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/1 |
| two-scripts | 4 | 0 | 0 | 3/4 | 3/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 0/4/0 | 0/4/0 | 0/0 |
| **total, tuning** | 44 | 6 | 0 | 23/38 | 23/38 | 0 | 3 | 6 | 0/3 | 1/3 | 0 / 0 / 25 (of 25) | 7/18/0 | 5/20/0 | 12/13 |
| total, tuning, without `two-scripts` | 40 | 6 | 0 | 20/34 | 20/34 | 0 | 3 | 6 | 0/3 | 1/3 | 0 / 0 / 21 (of 21) | 7/14/0 | 5/16/0 | 12/13 |
| `one-file/heading` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `path-prefix/boundary` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `time-range/without` (one case) | 1 | 1 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| `incomplete/not_text` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 0/0 |
| `negative/unscoped` (one case) | 1 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 0 | 0/0 | 0/1 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 0/0 |
| `large-file/under-cap` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/1 |
| `two-scripts/latin-query` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 0/0 |
| `literal` sent as `scan`, tuning (control for exactness) | 2 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 2 (of 2) | 2/0/0 | 2/0/0 | 0/0 |
| **held out (14): published numbers only** | 14 | 4 | tuning only | 8/8 | 8/8 | tuning only | tuning only | 3/6 | tuning only | tuning only | tuning only | tuning only | tuning only | tuning only |

## `index`, nearest today

| Family (tuning cases) | n | not expressible | errors | answered 6,000 | answered 4,096 | truthfully incomplete by path 6,000 | truthfully incomplete by count 6,000 | must-not-cite 6,000 | navigation met | false support | files named: all / some / none | counts too_large eq/fewer/more | counts unreadable eq/fewer/more | false alarm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one-file | 6 | 0 | 0 | 6/6 | 6/6 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 6/6 |
| path-prefix | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 2/1/0 | 0/3/0 | 1/1 |
| kind | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 3 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 0/3/0 | 0/3/0 | 0/0 |
| time-range | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 3 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 3/3 |
| name-vs-body | 5 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 3 | 0/3 | 0/0 | 0 / 0 / 2 (of 2) | 0/2/0 | 0/2/0 | 3/3 |
| literal | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 2/1/0 | 2/1/0 | 0/0 |
| multi-source | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 0/4/0 | 0/4/0 | 0/0 |
| incomplete | 5 | 0 | 0 | 0/5 | 0/5 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 5 (of 5) | 0/5/0 | 0/5/0 | 0/0 |
| negative | 3 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 1 | 0/0 | 1/3 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 2/2 |
| large-file | 4 | 0 | 0 | 1/4 | 1/4 | 0 | 3 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/1 |
| two-scripts | 4 | 0 | 0 | 3/4 | 3/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 0/4/0 | 0/4/0 | 0/0 |
| **total, tuning** | 44 | 0 | 0 | 29/38 | 29/38 | 0 | 3 | 12 | 0/3 | 1/3 | 0 / 0 / 28 (of 28) | 7/21/0 | 5/23/0 | 15/16 |
| total, tuning, without `two-scripts` | 40 | 0 | 0 | 26/34 | 26/34 | 0 | 3 | 12 | 0/3 | 1/3 | 0 / 0 / 24 (of 24) | 7/17/0 | 5/19/0 | 15/16 |
| `one-file/heading` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `path-prefix/boundary` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `time-range/without` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `incomplete/not_text` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 0/0 |
| `negative/unscoped` (one case) | 1 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 0 | 0/0 | 0/1 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 0/0 |
| `large-file/under-cap` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/1 |
| `two-scripts/latin-query` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 0/0 |
| `literal` sent as `scan`, tuning (control for exactness) | 2 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 2 (of 2) | 2/0/0 | 2/0/0 | 0/0 |
| **held out (14): published numbers only** | 14 | 0 | tuning only | 12/12 | 12/12 | tuning only | tuning only | 7/10 | tuning only | tuning only | tuning only | tuning only | tuning only | tuning only |

## `walk` (an index made by `searchd index`), as asked: totals only

| Totals | n | not expressible | errors | answered 6,000 | answered 4,096 | truthfully incomplete by path 6,000 | truthfully incomplete by count 6,000 | must-not-cite 6,000 | navigation met | false support | files named: all / some / none | counts too_large eq/fewer/more | counts unreadable eq/fewer/more | false alarm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **total, tuning** | 44 | 6 | 0 | 23/38 | 23/38 | 0 | 3 | 6 | 0/3 | 1/3 | 0 / 0 / 25 (of 25) | 7/18/0 | 5/20/0 | 12/13 |
| **held out (14): published numbers only** | 14 | 4 | tuning only | 8/8 | 8/8 | tuning only | tuning only | 3/6 | tuning only | tuning only | tuning only | tuning only | tuning only | tuning only |

## `walk` (an index made by `searchd index`), nearest today: totals only

| Totals | n | not expressible | errors | answered 6,000 | answered 4,096 | truthfully incomplete by path 6,000 | truthfully incomplete by count 6,000 | must-not-cite 6,000 | navigation met | false support | files named: all / some / none | counts too_large eq/fewer/more | counts unreadable eq/fewer/more | false alarm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **total, tuning** | 44 | 0 | 0 | 29/38 | 29/38 | 0 | 3 | 12 | 0/3 | 1/3 | 0 / 0 / 28 (of 28) | 7/21/0 | 5/23/0 | 15/16 |
| **held out (14): published numbers only** | 14 | 0 | tuning only | 12/12 | 12/12 | tuning only | tuning only | 7/10 | tuning only | tuning only | tuning only | tuning only | tuning only | tuning only |

# The `both` setting (second complete set)

## `direct`, as asked, `both`

| Family (tuning cases) | n | not expressible | errors | answered 6,000 | answered 4,096 | truthfully incomplete by path 6,000 | truthfully incomplete by count 6,000 | must-not-cite 6,000 | navigation met | false support | files named: all / some / none | counts too_large eq/fewer/more | counts unreadable eq/fewer/more | false alarm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one-file | 6 | 6 | 0 | 0/6 | 0/6 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| path-prefix | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/1 |
| kind | 3 | 3 | 0 | 0/3 | 0/3 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| time-range | 3 | 3 | 0 | 0/3 | 0/3 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| name-vs-body | 5 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 3 | 0/3 | 0/0 | 0 / 0 / 2 (of 2) | 2/0/0 | 2/0/0 | 0/3 |
| literal | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/0 |
| multi-source | 4 | 0 | 0 | 2/4 | 2/4 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 4/0/0 | 4/0/0 | 0/0 |
| incomplete | 5 | 0 | 0 | 0/5 | 0/5 | 0 | 5 | 0 | 0/0 | 0/0 | 0 / 0 / 5 (of 5) | 5/0/0 | 5/0/0 | 0/0 |
| negative | 3 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 1 | 0/0 | 1/3 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/2 |
| large-file | 4 | 0 | 0 | 1/4 | 1/4 | 0 | 3 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 1/1 |
| two-scripts | 4 | 0 | 0 | 3/4 | 3/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 4/0/0 | 4/0/0 | 0/0 |
| **total, tuning** | 44 | 12 | 0 | 15/38 | 15/38 | 0 | 8 | 6 | 0/3 | 1/3 | 0 / 0 / 25 (of 25) | 25/0/0 | 25/0/0 | 1/7 |
| total, tuning, without `two-scripts` | 40 | 12 | 0 | 12/34 | 12/34 | 0 | 8 | 6 | 0/3 | 1/3 | 0 / 0 / 21 (of 21) | 21/0/0 | 21/0/0 | 1/7 |
| `one-file/heading` (one case) | 1 | 1 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| `path-prefix/boundary` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/1 |
| `time-range/without` (one case) | 1 | 1 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| `incomplete/not_text` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 1 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/0 |
| `negative/unscoped` (one case) | 1 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 0 | 0/0 | 0/1 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/0 |
| `large-file/under-cap` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `two-scripts/latin-query` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/0 |
| `literal` sent as `scan`, tuning (control for exactness) | 2 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 2 (of 2) | 2/0/0 | 2/0/0 | 0/0 |
| **held out (14): published numbers only** | 14 | 4 | tuning only | 7/8 | 7/8 | tuning only | tuning only | 3/6 | tuning only | tuning only | tuning only | tuning only | tuning only | tuning only |

## `direct`, nearest today, `both`

| Family (tuning cases) | n | not expressible | errors | answered 6,000 | answered 4,096 | truthfully incomplete by path 6,000 | truthfully incomplete by count 6,000 | must-not-cite 6,000 | navigation met | false support | files named: all / some / none | counts too_large eq/fewer/more | counts unreadable eq/fewer/more | false alarm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one-file | 6 | 0 | 0 | 5/6 | 5/6 | 0 | 0 | 6 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/6 |
| path-prefix | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/1 |
| kind | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 3 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/0 |
| time-range | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 3 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 3/3 |
| name-vs-body | 5 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 3 | 0/3 | 0/0 | 0 / 0 / 2 (of 2) | 2/0/0 | 2/0/0 | 0/3 |
| literal | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/0 |
| multi-source | 4 | 0 | 0 | 2/4 | 2/4 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 4/0/0 | 4/0/0 | 0/0 |
| incomplete | 5 | 0 | 0 | 0/5 | 0/5 | 0 | 5 | 0 | 0/0 | 0/0 | 0 / 0 / 5 (of 5) | 5/0/0 | 5/0/0 | 0/0 |
| negative | 3 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 1 | 0/0 | 1/3 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/2 |
| large-file | 4 | 0 | 0 | 1/4 | 1/4 | 0 | 3 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 1/1 |
| two-scripts | 4 | 0 | 0 | 3/4 | 3/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 4/0/0 | 4/0/0 | 0/0 |
| **total, tuning** | 44 | 0 | 0 | 26/38 | 26/38 | 0 | 8 | 18 | 0/3 | 1/3 | 0 / 0 / 28 (of 28) | 28/0/0 | 28/0/0 | 4/16 |
| total, tuning, without `two-scripts` | 40 | 0 | 0 | 23/34 | 23/34 | 0 | 8 | 18 | 0/3 | 1/3 | 0 / 0 / 24 (of 24) | 24/0/0 | 24/0/0 | 4/16 |
| `one-file/heading` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/1 |
| `path-prefix/boundary` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/1 |
| `time-range/without` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `incomplete/not_text` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 1 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/0 |
| `negative/unscoped` (one case) | 1 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 0 | 0/0 | 0/1 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/0 |
| `large-file/under-cap` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `two-scripts/latin-query` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/0 |
| `literal` sent as `scan`, tuning (control for exactness) | 2 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 2 (of 2) | 2/0/0 | 2/0/0 | 0/0 |
| **held out (14): published numbers only** | 14 | 0 | tuning only | 11/12 | 11/12 | tuning only | tuning only | 7/10 | tuning only | tuning only | tuning only | tuning only | tuning only | tuning only |

## `index`, as asked, `both`

| Family (tuning cases) | n | not expressible | errors | answered 6,000 | answered 4,096 | truthfully incomplete by path 6,000 | truthfully incomplete by count 6,000 | must-not-cite 6,000 | navigation met | false support | files named: all / some / none | counts too_large eq/fewer/more | counts unreadable eq/fewer/more | false alarm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one-file | 6 | 0 | 0 | 5/6 | 5/6 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 6/6 |
| path-prefix | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 2/1/0 | 0/3/0 | 1/1 |
| kind | 3 | 3 | 0 | 0/3 | 0/3 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| time-range | 3 | 3 | 0 | 0/3 | 0/3 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| name-vs-body | 5 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 3 | 0/3 | 0/0 | 0 / 0 / 2 (of 2) | 0/2/0 | 0/2/0 | 3/3 |
| literal | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 2/1/0 | 2/1/0 | 0/0 |
| multi-source | 4 | 0 | 0 | 2/4 | 2/4 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 0/4/0 | 0/4/0 | 0/0 |
| incomplete | 5 | 0 | 0 | 0/5 | 0/5 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 5 (of 5) | 0/5/0 | 0/5/0 | 0/0 |
| negative | 3 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 1 | 0/0 | 1/3 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 2/2 |
| large-file | 4 | 0 | 0 | 1/4 | 1/4 | 0 | 3 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/1 |
| two-scripts | 4 | 0 | 0 | 3/4 | 3/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 0/4/0 | 0/4/0 | 0/0 |
| **total, tuning** | 44 | 6 | 0 | 20/38 | 20/38 | 0 | 3 | 6 | 0/3 | 1/3 | 0 / 0 / 25 (of 25) | 7/18/0 | 5/20/0 | 12/13 |
| total, tuning, without `two-scripts` | 40 | 6 | 0 | 17/34 | 17/34 | 0 | 3 | 6 | 0/3 | 1/3 | 0 / 0 / 21 (of 21) | 7/14/0 | 5/16/0 | 12/13 |
| `one-file/heading` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `path-prefix/boundary` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `time-range/without` (one case) | 1 | 1 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| `incomplete/not_text` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 0/0 |
| `negative/unscoped` (one case) | 1 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 0 | 0/0 | 0/1 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 0/0 |
| `large-file/under-cap` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/1 |
| `two-scripts/latin-query` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 0/0 |
| `literal` sent as `scan`, tuning (control for exactness) | 2 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 2 (of 2) | 2/0/0 | 2/0/0 | 0/0 |
| **held out (14): published numbers only** | 14 | 4 | tuning only | 7/8 | 7/8 | tuning only | tuning only | 3/6 | tuning only | tuning only | tuning only | tuning only | tuning only | tuning only |

## `index`, nearest today, `both`

| Family (tuning cases) | n | not expressible | errors | answered 6,000 | answered 4,096 | truthfully incomplete by path 6,000 | truthfully incomplete by count 6,000 | must-not-cite 6,000 | navigation met | false support | files named: all / some / none | counts too_large eq/fewer/more | counts unreadable eq/fewer/more | false alarm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one-file | 6 | 0 | 0 | 5/6 | 5/6 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 6/6 |
| path-prefix | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 2/1/0 | 0/3/0 | 1/1 |
| kind | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 3 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 0/3/0 | 0/3/0 | 0/0 |
| time-range | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 3 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 3/3 |
| name-vs-body | 5 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 3 | 0/3 | 0/0 | 0 / 0 / 2 (of 2) | 0/2/0 | 0/2/0 | 3/3 |
| literal | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 2/1/0 | 2/1/0 | 0/0 |
| multi-source | 4 | 0 | 0 | 2/4 | 2/4 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 0/4/0 | 0/4/0 | 0/0 |
| incomplete | 5 | 0 | 0 | 0/5 | 0/5 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 5 (of 5) | 0/5/0 | 0/5/0 | 0/0 |
| negative | 3 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 1 | 0/0 | 1/3 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 2/2 |
| large-file | 4 | 0 | 0 | 1/4 | 1/4 | 0 | 3 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/1 |
| two-scripts | 4 | 0 | 0 | 3/4 | 3/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 0/4/0 | 0/4/0 | 0/0 |
| **total, tuning** | 44 | 0 | 0 | 26/38 | 26/38 | 0 | 3 | 12 | 0/3 | 1/3 | 0 / 0 / 28 (of 28) | 7/21/0 | 5/23/0 | 15/16 |
| total, tuning, without `two-scripts` | 40 | 0 | 0 | 23/34 | 23/34 | 0 | 3 | 12 | 0/3 | 1/3 | 0 / 0 / 24 (of 24) | 7/17/0 | 5/19/0 | 15/16 |
| `one-file/heading` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `path-prefix/boundary` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `time-range/without` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `incomplete/not_text` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 0/0 |
| `negative/unscoped` (one case) | 1 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 0 | 0/0 | 0/1 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 0/0 |
| `large-file/under-cap` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/1 |
| `two-scripts/latin-query` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 0/0 |
| `literal` sent as `scan`, tuning (control for exactness) | 2 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 2 (of 2) | 2/0/0 | 2/0/0 | 0/0 |
| **held out (14): published numbers only** | 14 | 0 | tuning only | 11/12 | 11/12 | tuning only | tuning only | 7/10 | tuning only | tuning only | tuning only | tuning only | tuning only | tuning only |

