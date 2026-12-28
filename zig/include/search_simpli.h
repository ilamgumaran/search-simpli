/*
 * Search Simpli — C ABI over the Zig hybrid search engine.
 *
 * ADR 0002 (docs/decisions/0002-standalone-portable-platform.md) and
 * docs/tasks/S1-T0.md. Implementation: zig/src/abi.zig. This header is the
 * only contract a caller needs; it never changes shape without a
 * corresponding bump of contracts/CONTRACTS_VERSION (see ss_version()).
 *
 * ---------------------------------------------------------------------------
 * Design summary
 * ---------------------------------------------------------------------------
 *
 * Handle:  ss_open() opens one published snapshot directory (as written by
 *          `searchd init-demo`, `searchd import-json`, or ss_import_json())
 *          and returns an opaque handle. It maps the documents and lexical
 *          section files read-only and private (a section whose mapping the
 *          system refuses, for any reason, is read into memory instead),
 *          checks them through the mapping, and writes the document records and
 *          a table over the dictionary into freshly allocated memory. The
 *          dictionary and the posting lists stay encoded in the mapping and
 *          are decoded when a call asks (a version 1 or 2 lexical section is
 *          decoded whole at the open). Later calls read that memory and the
 *          mapped pages (the document text and the positions are read from them),
 *          and the source and file-name sections through files the handle
 *          keeps open and reads at their first use. ss_close() unmaps and
 *          frees it. There is no engine-wide global mutable state:
 *          everything a query needs lives either in the handle (the
 *          snapshot and its mappings; its cache of decoded posting lists is
 *          under a lock) or in memory allocated fresh for that one call.
 *
 * Allocation: every JSON string this library returns comes from the C
 *          allocator (malloc/free), so `ss_free()` is exactly `free()`.
 *          The handle's snapshot and the working memory of a write
 *          (ss_apply_changes, ss_index_folder, ss_import_json) do not: they
 *          are pages the library maps itself and returns to the system at
 *          ss_close() and when the call returns, so malloc statistics do
 *          not count them. An open handle maps the documents and lexical
 *          section files read-only instead of reading them (S6-T35) and
 *          does not hold the decoded dictionary or posting lists (S6-T48):
 *          it holds the document records, a table of one record per 64
 *          terms over the mapped dictionary, and a cache of decoded posting
 *          lists in one region of at most 8 MiB, their records included,
 *          taken when the first list is kept and returned by ss_close(); a
 *          term or a list is decoded when a call asks for it. ss_open checks
 *          every entry and posting as before, and a term or a list whose
 *          bytes are changed under the handle answers an error where they
 *          would not be UTF-8 or would lead a read out of bounds (the
 *          offsets section, checked at the first ss_find, is not checked
 *          again).
 *          (A version 1 or 2 lexical section is still opened decoded.)
 *          macOS arm64, physical footprint, a Mac's figures, not a phone's,
 *          24,000 files of invented words, 0.13.24 (decoded) against this:
 *          after ss_open 212.0 against 9.1 MiB on small term-heavy files and
 *          37.3 against 5.9 on natural word frequencies; the highest point
 *          after queries, finds and prefix finds of all kinds 300.6 against
 *          97.9 MiB on the first and 80 to 103 against 54 to 84 MiB on the
 *          second (it depends on the words asked).
 *          Slower than 0.13.24, said plainly. The first query of a handle
 *          walks the dictionary (the folded-key map, and the scope
 *          statistics where a document carries a label; since 0.14.4 only
 *          where the request may not see every document) and is 9 to 94 %
 *          longer, by the kind of text and call: with a label on one file in
 *          ten 13 to 24-25 ms on natural text and 132-141 to 191-195 ms on
 *          term-heavy files; with no labels 7 to 9 ms and 121-136 to 142-148
 *          ms. The first ss_find of a handle also checks the positions and
 *          takes 1.35 to 2.2 times as long (24.7-26.5 to 34.3-36.6 ms on
 *          natural text, 45-50 to 97-101 ms on term-heavy files). On natural text later
 *          queries that take under 0.11 ms are up to 20 % longer the first
 *          time and up to 17 % on repeats (some microseconds), and a two-word
 *          phrase ss_find about half as long again (some thousandths of a
 *          ms). A prefix of one letter is 0.022-0.023 to 0.028-0.033 ms the
 *          first time and 0.006-0.007 to 0.016-0.022 ms repeated on natural
 *          text; on term-heavy files repeats are 23 to 27 % longer (a
 *          two-word phrase 66 %, about a microsecond each) and a prefix of
 *          one to four letters is 1.6 to 2.8 times as long (a mean of up to
 *          0.41 ms).
 *          Never let anything rewrite, truncate, restore or sync an index's files in place while a
 *          handle is open (close it first), and keep the index on storage
 *          that stays: a truncation can end the process with a bus error on
 *          Linux and Android (not measured), a rewrite in place may be read
 *          there unchecked, and a read error of the storage ends the
 *          process (from the mapping's semantics; not measured), also inside
 *          ss_open, where a read at open used to return an error. On macOS a truncation and a same-length rewrite changed
 *          no answer in the one measurement. Under a file protection class
 *          that locks with the screen a handle open at the lock may end the
 *          process at its next read (not measured). See
 *          docs/generation-lifecycle.md. The
 *          mapped pages are counted in the resident size `ps` shows, not in
 *          the physical footprint.
 *          Never call ss_free() on the result of ss_version() (a static
 *          string) or on a NULL pointer combined with any pointer this
 *          library did not return.
 *
 * Errors:  functions that return a pointer (ss_open, ss_status, ss_query,
 *          ss_evidence, ss_index_folder and, since contract 2.0.0, ss_find,
 *          ss_outline, ss_read_span, ss_list_files, ss_roots,
 *          ss_apply_changes) return NULL on failure. ss_import_json, the one
 *          function that returns an integer result, returns a negative
 *          ss_error_code on failure (0 is never returned; success is the
 *          published generation number, always >= 1). Either way,
 *          ss_last_error() returns a thread-local, human-readable
 *          description of the most recent failure on the calling thread —
 *          a per-thread diagnostic, analogous to strerror()/dlerror(), not
 *          part of any handle's state. The 2.0.0 functions (and ss_status,
 *          ss_evidence since 2.0.0) spell their failure
 *          "<function>: SS_ERR_<CODE>: <reason>", so a caller can branch on
 *          the code name without parsing the reason: SS_ERR_INVALID_ARGUMENT
 *          (a malformed or unknown request field, a stale cursor, a stale
 *          expect_generation), SS_ERR_NOT_FOUND (an unknown, hidden or not
 *          retained file: the same message for all three), SS_ERR_CAPACITY
 *          (a span over its limits, a generation without retained source
 *          bytes or without positions, a prefix over 1,000 terms, a batch
 *          over its caps), SS_ERR_IO (WRITER.LOCK held by another writer).
 *          ss_import_json spells its failure "ss_import_json: <Name>"; a
 *          payload generation at or below the directory's highest is
 *          SS_ERR_INVALID_ARGUMENT, "StaleGeneration" (see ss_import_json).
 *
 * Threads: a single ss_handle may be read concurrently from multiple
 *          threads: ss_status/ss_query/ss_evidence and the 2.0.0 read
 *          functions (ss_find, ss_outline, ss_read_span, ss_list_files,
 *          ss_roots) read the handle's
 *          immutable snapshot and its mappings and allocate fresh scratch
 *          memory per call; the one thing they change is its cache of
 *          decoded posting lists, under a lock. ss_close() must not race with any other call on the same
 *          handle. ss_last_error() is thread-local. ss_open()/
 *          ss_import_json() may be called concurrently with unrelated
 *          directories; behavior when two callers import into the *same*
 *          directory concurrently is whatever `WRITER.LOCK` gives the
 *          underlying publication path (see docs/zig-engine-api.md) — one
 *          succeeds, the other observes SS_ERR_IO.
 *
 * JSON shapes: ss_status()'s object has the same fields as JSON-RPC
 *          `index_status`'s `result` (docs/zig-rpc-service.md). ss_query()'s
 *          object is `search_knowledge`'s `result`, produced by the same code
 *          the JSON-RPC service uses, without the folder fields the service
 *          adds since S3-T6 (each item's `root_id`, `section_path`; the
 *          result's `truncated`, `pending_files`) except under
 *          "search_field" "filename" or "both", where it has all four.
 *          ss_evidence()'s
 *          per-chunk object is exactly `read_chunk`'s `result` shape (plus,
 *          since 2.0.0, three fields after it). The 2.0.0 read functions
 *          return exactly what `searchd serve` returns as `result` for the
 *          method of the same name and what the CLI prints with --json
 *          (one implementation, zig/src/ops.zig): the same bytes.
 *
 * Scope (contract 2.0.0): every read takes an optional "roots" (root ids;
 *          null or absent = every root, an unknown id names nothing) and
 *          "principal_labels" (a chunk or file is visible only when the
 *          caller holds every label it and its root require). The caller of
 *          this ABI is the host app and is trusted with both: a model or a
 *          remote client must never choose them (docs/authorization.md).
 *          A hidden file, chunk, term or root is indistinguishable from an
 *          absent one in every payload; BM25 statistics are computed over
 *          the visible scope.
 */

/* Contract 2.2.0 (PR #21, integrated by S4-T2) adds, opt-in and additive:
 * "search_field" ("content" default, "filename", "both"; lexical mode only)
 * in ss_query's options_json, "filename_index" in ss_index_folder's and
 * ss_apply_changes' options (set at a directory's creation; later updates
 * keep it), and "filename_policy_id" in ss_status on an enabled generation.
 * Function signatures are unchanged. Generations written since 2.2.0 are
 * manifest v2.2 (docs/manifest-format-v2.md); older libraries refuse them
 * with UnsupportedFlags, so a directory this library has updated must not be
 * opened by an older one. */

/* Contract 2.3.0 (S5-T2) adds, additive, with no request field and no
 * signature or index format change: the title field (title-field-v1,
 * docs/title-field-v1.md). A file's folder names and file stem add a BM25
 * part to its best chunk whenever the lexical channel runs under "content"
 * (lexical or hybrid) or "both"; ss_query's result gains
 * retrieval.title_policy_id and, per result, ranking.title {score}, and
 * ranking.lexical.score is the body score plus that part. "both" is a
 * score-level merge, one result per file, that candidate_k does not cut.
 * The field is derived from the generation's records at its first such
 * query on a handle, never at ss_open. */

/* Contract 2.4.0 (S5-T3) adds, additive, with no request field and no
 * signature or index format change: misspelling tolerance (fuzzy-v1,
 * docs/fuzzy-v1.md). A query word of 5 or more Latin code points that no
 * chunk in scope and no visible file's name holds is also searched as up
 * to 3 dictionary words within 1 edit (5 code points) or 2 (6 or more)
 * that share its first letter; they score as one word. ss_query's result
 * gains retrieval.fuzzy_policy_id whenever the lexical channel runs under
 * "content" or "both" on an analyzer-v2 generation, and a
 * query_term_expanded warning with "expansions" after the word's
 * query_term_unmatched warning. "filename" is never expanded. */

/* Contract 2.5.0 (S5-T4) adds, additive, with no request field and no
 * signature or index format change: query-side folding and light stemming
 * (fold-groups-v1, docs/fold-groups-v1.md). A query word is also searched
 * as the words that share its fold key (case and compatibility forms
 * folded, Latin accents dropped, an English plural or one of seven Tamil
 * suffixes taken off), each held by a chunk in scope or a visible file's
 * name; they score as one word. fuzzy-v1 runs only on the words with no
 * such group. ss_query's result gains retrieval.fold_policy_id whenever
 * the lexical channel runs under "content" or "both" on an analyzer-v2
 * generation, and a query_term_grouped warning with "members". "filename"
 * is never grouped. */

/* Contract 2.6.0 (S5-T5) adds, additive, with no request field and no
 * signature or index format change: -ing and -ed verb forms in the fold
 * groups (fold-groups-v2, docs/fold-groups-v2.md). A word of 4 to 49
 * letters a-z (after folding) is also searched as its verb forms (paint,
 * paints, painted, painting; hop, hopped, hoping; tidy, tidied) that a
 * chunk in scope or a visible file's name holds: at full weight when no
 * chunk in scope and no visible file's name holds the word itself (fuzzy-v1
 * then does not run on it), at half weight and only when the form is no
 * more common than the word when they do. retrieval.fold_policy_id is
 * "fold-groups-v2"; the forms are listed in the query_term_grouped
 * warning's "members". */

/* Contract 2.7.0 (S5-T8) changes one policy, with no request field, no
 * warning code, no result field and no signature or index format change;
 * an index written before it answers under the new policy with no
 * rebuild. fold-groups-v3 (docs/fold-groups-v3.md) leaves out the verb
 * forms of another word: for a short word that doubles its last letter
 * (hop, car), its -ed, -ing and -es without the doubling (hoped, hoping,
 * hopes are hope's); and for hoping or caring, the word hop or car.
 * retrieval.fold_policy_id is "fold-groups-v3"; retrieval.fuzzy_policy_id
 * stays "fuzzy-v1". */

/* Contract 2.8.0 (S6-T5) fills ss_query()'s "warnings" under
 * search_field "both" and "filename", which were always empty, with no
 * request field, no warning code, no result field and no signature or
 * index format change; search_field "content" answers exactly as before.
 * Under "both" the warnings are the ones "content" gives for the same
 * request, except that a word is query_term_unmatched only when neither a
 * chunk in scope nor a visible file name holds it; its query_term_expanded
 * and query_term_grouped report the groups "both" searched. Under
 * "filename" the only term warning is query_term_unmatched, for a word no
 * visible file name holds: file names are never expanded or grouped. A
 * word only hidden files or names hold is reported as an absent word is.
 * query_empty_after_analysis and vector_ignored follow the same rules as
 * under "content" (docs/requirements/cap-22-field-warnings.md). */

/* Contract 2.9.0 (S6-T23) changes which files a walk reads
 * (ss_index_folder, and searchd index and search): a file is read when its
 * bytes are text, with any extension or none, not when its extension is
 * one of 19 (text-sniff-v1; see ss_index_folder). ss_index_folder's report
 * gains "not_read", the files not read counted by kind, without paths. A
 * generation a walk publishes names the rule in its manifest meta
 * ("readable"); readers ignore the key, and no request field, signature,
 * error code or index format version changes. An index built before 2.9.0
 * opens unchanged and takes the newly readable files at its next update,
 * without a rebuild. ss_apply_changes reads what the host names, as before
 * (docs/requirements/cap-24-which-files-are-text.md). */
/* Contract 2.10.0 (S6-T24) adds ss_scan(): every line holding an exact
 * string or matching a pattern (a regex subset), over the handle's index,
 * read-only (docs/requirements/cap-25-pattern-search.md,
 * docs/decisions/0006-pattern-search.md). Additive: no other function,
 * request field, error code or index format version changes. A folder
 * scan with nothing prepared is on the command line only (searchd scan
 * --folder). */
/* Contract 2.11.0 (S6-T28) adds ss_profile() and ss_folder_profile(): what
 * one file, or the files in scope, hold without reading them (kind, size,
 * lines, scripts, title, headings, terms, dates, numbers, table shape,
 * modified time, content hash, exact copies), read-only
 * (docs/requirements/cap-27-a-profile-per-file.md, docs/decisions/0007-a-
 * profile-per-file.md). Every build and update also writes a profile
 * section, profile-N.hybprf, bound by a "profile" key of the manifest's
 * meta, which older libraries ignore; a walk records each file's
 * modification time in the state. Additive: no other function, request
 * field, error code or index format version changes; ss_list_files still
 * writes "mtime_ms": null. */
/* Contract 2.12.0 (S6-T56, CAP-28): an update that changes nothing writes
 * nothing. When ss_apply_changes, or ss_index_folder with "update", would
 * publish a generation that differs from the current one only in its number
 * and what carries it, it keeps the current generation: no file is written,
 * no file is pruned, the report's "generation" is the one that stays
 * current, and the report ends with "published": false. That field is absent
 * from the report of an update that wrote a generation, so a caller that
 * sends "expect_generation" takes the number from the report, not the last
 * number plus one. A changed modification time counts as a change. No
 * function, request field, error code or index format version changes;
 * every byte an update that publishes writes is as before
 * (docs/requirements/cap-28-an-update-that-changes-nothing-writes-nothing.md). */
/* Contract 2.13.0 (S6-T27) adds two ss_query() options, "per_file" and
 * "collapse", and the result fields they give: "same_file_rank",
 * "also_in" and "also_in_more" (docs/requirements/cap-26-passages.md).
 * Additive: with neither option set, or set to its default, the report
 * is byte for byte what 2.12.0 gave; no function, error code or index
 * format version changes. */
#ifndef SEARCH_SIMPLI_H
#define SEARCH_SIMPLI_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Opaque handle returned by ss_open(). */
typedef struct ss_handle ss_handle;

/*
 * Negative error codes returned by ss_import_json(). Call ss_last_error()
 * for the human-readable reason; these codes are for programmatic branching
 * only (e.g. retry on SS_ERR_IO, never on SS_ERR_CORRUPT_SNAPSHOT).
 */
#define SS_ERR_INVALID_ARGUMENT   (-1) /* malformed interchange JSON or metadata */
#define SS_ERR_IO                 (-2) /* filesystem access, or lock contention */
#define SS_ERR_CORRUPT_SNAPSHOT   (-3) /* on-disk section/manifest failed validation */
#define SS_ERR_CAPACITY           (-4) /* a workspace or limit was too small (2.0.0: span/batch caps, source or positions absent) */
#define SS_ERR_OUT_OF_MEMORY      (-5) /* malloc failure */
#define SS_ERR_NOT_FOUND          (-6) /* 2.0.0: an unknown, hidden or not retained file (ss_outline, ss_read_span) */
#define SS_ERR_INTERNAL           (-7) /* anything not covered above */

/*
 * The engine contract/build version (contracts/CONTRACTS_VERSION), e.g.
 * "2.13.0". The returned pointer is static storage owned by the library:
 * never pass it to ss_free(). Cannot fail.
 */
const char *ss_version(void);

/*
 * A thread-local, null-terminated description of the most recent ss_*
 * failure on the calling thread ("" if there has been none yet, or after a
 * call that succeeded does not update it — check the failing call's own
 * return value first). Valid until this thread's next failing ss_* call.
 * The returned pointer is thread-local static storage: never pass it to
 * ss_free(). Cannot fail.
 */
const char *ss_last_error(void);

/*
 * Open the published snapshot directory at `dir_path` (a null-terminated
 * path, absolute or relative to the process's current directory) and open
 * its current generation: the documents and lexical section files are
 * mapped read-only (read into memory where the system refuses a mapping),
 * checked through the mapping, and the document records and a table over
 * the dictionary written into freshly allocated workspaces (terms and lists
 * are decoded when a call asks). Those files must stay
 * unchanged until ss_close() (docs/generation-lifecycle.md).
 *
 * Returns an opaque handle on success, or NULL on any I/O or validation
 * failure (missing/corrupt MANIFEST, checksum mismatch, cross-section count
 * mismatch, out of memory, ...) — see ss_last_error().
 *
 * Since 2.0.0 the handle also holds the generation's roots, pending files,
 * per-root statistics and, when the generation retains source bytes, the
 * source section (with a path index and a sparse line index). A source
 * section that is missing or does not validate does not fail ss_open:
 * ss_query, ss_find and the listings work, and only ss_read_span and
 * ss_outline answer SS_ERR_CAPACITY "re-index required: source section
 * unavailable (<reason>)".
 *
 * Since 2.1.0 (S4-T1) ss_open is lazy: it validates the manifest and the
 * document and lexical sections and decodes what ss_status needs. The
 * source section (opened, not read, by ss_open), the per-root statistics
 * and the phrase position tables load at their first use (the first
 * ss_read_span, ss_outline or ss_list_files that reads the source; the
 * first scored query, ss_find, ss_profile or ss_folder_profile (the last
 * two since 0.14.7) of a request that may not see every document; the
 * first ss_find), once per handle: a second thread
 * calling during a load waits for it. Since 0.14.8 a scored query or
 * ss_find loads the statistics without reading a list and counts each
 * term's documents from its list when the term is first asked, keeping the
 * count; ss_profile, ss_folder_profile and a status over a narrower scope
 * count the rest once, holding the lock of the handle's loads while they
 * count. A second thread whose own call needs that lock waits until the count
 * ends: one that counts the rest too, or one that makes a load not yet made
 * on this handle (the labels, at its first scored query; the positions; the
 * title field; the fold groups' key map; the source section; the filename
 * sections; the profile records). A question that needs none of these waits
 * only while the groups are made or a term's counts are written. A damaged
 * source section therefore
 * fails that first read, not ss_open (ss_status says "source":
 * "unverified" until then); damaged positions fail the first ss_find with
 * SS_ERR_CORRUPT_SNAPSHOT.
 */
ss_handle *ss_open(const char *dir_path);

/*
 * Free everything ss_open() allocated for `handle`. `handle` may be NULL
 * (no-op). Do not call any other ss_* function with `handle` afterward, and
 * do not call ss_close() twice on the same handle: both are undefined, and
 * since the handle's memory is returned to the system at ss_close() they
 * usually fault (they used to abort in free() or read stale memory).
 */
void ss_close(ss_handle *handle);

/*
 * Snapshot status as a JSON object: `ready` (bool, always true for a
 * successfully opened handle), `generation`, `analyzer_id`,
 * `embedding_model_id`, `vector_dimensions`, `documents`, `terms`,
 * `postings`. Since contract 2.0.0 these are followed (additive; removing
 * them gives the 1.x output) by:
 *   "files"          visible files (indexed, including those without a chunk)
 *   "pending"        visible pending files (announced, bytes not yet given)
 *   "truncated"      a visible file was given but not indexed in full
 *   "roots"          [{"root_id","label","kind","files","documents","pending"}]
 *   "pending_paths"  [{"root_id","path"}]
 *   "has_source"     visible files have retained source bytes (false once
 *                    the section is known to be lost or damaged)
 *   "has_positions"  the lexical section holds positions (phrase works)
 *   "chunkers"       the chunker ids visible documents use
 * and since contract 2.1.0 by:
 *   "source"         "absent" | "unverified" (retained, not read yet) |
 *                    "verified" | "unavailable" (lost or damaged); reading
 *                    the status never loads the source section
 * and since contract 2.2.0, only on a filename-enabled generation, by:
 *   "filename_policy_id"  "filename-field-v1", read from the manifest alone
 *                    (the filename sections are not read)
 * All counts, the v1 ones included, are over the default scope: every
 * root, no principal labels (the scope ss_query uses without options), so
 * a labelled file is not counted; ss_roots() counts over a scope you name.
 *
 * Returns a heap-allocated, null-terminated JSON string on success — the
 * caller must free it with ss_free() — or NULL on failure (out of memory;
 * see ss_last_error()). `handle` must not be NULL.
 */
char *ss_status(ss_handle *handle);

/*
 * Run one query against `handle`'s snapshot.
 *
 *   query_text    Null-terminated UTF-8 query text. It MUST be valid UTF-8
 *                 (checked before any analysis, for every analyzer and
 *                 retrieval mode; since S2-T11): invalid text -- a byte that
 *                 cannot start a sequence such as 0xFF or a lone 0x80, a
 *                 truncated or overlong sequence, a surrogate -- makes
 *                 ss_query return NULL with ss_last_error() "ss_query:
 *                 query_text is not valid UTF-8 (SS_ERR_INVALID_ARGUMENT)".
 *                 An empty or
 *                 punctuation-only query is accepted: it ranks nothing and
 *                 reports query_empty_after_analysis (lexical and hybrid).
 *   query_vector  Array of `dims` 32-bit floats, or NULL when `dims` is 0.
 *                 Ignored entirely for retrieval_mode "lexical" and for
 *                 snapshots with zero vector dimensions (see ss_status()).
 *                 Otherwise `dims` must equal the snapshot's vector
 *                 dimensions and the vector must be valid, or this call
 *                 fails (NULL, ss_last_error()). A valid vector has only
 *                 finite components (no NaN, no +-infinity) and a finite L2
 *                 norm: the sum of squares, accumulated in float, must not
 *                 overflow, which in practice means a norm below about
 *                 1.8e19. An all-zero vector is valid (cosine 0). Lexical
 *                 mode does not read the vector, so it does not validate it
 *                 either; it still reports vector_ignored.
 *   dims          Length of `query_vector`.
 *   top_k         Final result count, 1-100.
 *   options_json  NULL or "" for defaults, or a null-terminated JSON object
 *                 with any of:
 *                   "retrieval_mode"    "lexical" | "vector" | "hybrid"
 *                                       (default "hybrid")
 *                   "candidate_k"       integer, default 100, must be
 *                                       >= top_k and <= 10000
 *                   "path_prefix"       string, restricts results to chunks
 *                                       whose path starts with this prefix
 *                   "principal_labels"  array of strings; a chunk is only
 *                                       returned if the caller holds every
 *                                       one of its required labels (see
 *                                       docs/authorization.md)
 *                   "profile"           boolean, default false (since
 *                                       contract 1.2.0); true adds the
 *                                       `profile` field described below
 *                   "roots"             array of root ids (since 2.0.0):
 *                                       only chunks of these roots are
 *                                       candidates, and BM25 counts over
 *                                       the visible scope; absent = every
 *                                       root, the 1.x behaviour exactly
 *                   "search_field"      "content" (default) | "filename" |
 *                                       "both" (since 2.2.0): filename and
 *                                       both need retrieval_mode "lexical"
 *                                       given explicitly and no profile, and
 *                                       a generation built with
 *                                       filename_index (else NULL,
 *                                       "FilenameIndexUnavailable"). The
 *                                       first such query on a handle loads
 *                                       the filename sections (once; a
 *                                       damaged one fails it, ss_last_error
 *                                       naming the check, while content
 *                                       queries keep working)
 *                   "per_file"          integer 1-5, default 1 (since
 *                                       2.13.0): under "both", up to this
 *                                       many chunks of one file, in score
 *                                       order (a tie in reading order),
 *                                       each at least half the body
 *                                       score of the file's best chunk; they
 *                                       follow the file's first result and
 *                                       carry "same_file_rank". top_k counts
 *                                       results. Accepted with no effect
 *                                       under "content" and "filename".
 *                   "collapse"          "none" (default) | "exact" (since
 *                                       2.13.0): results whose chunk texts
 *                                       are equal after each run of tab, LF,
 *                                       VT, FF, CR and space becomes one
 *                                       space and the ends are trimmed keep
 *                                       only the best-ranked, which lists the
 *                                       others in scope in "also_in". With
 *                                       one ranking channel (lexical, or no
 *                                       query vector) the engine fetches
 *                                       past candidate_k until top_k
 *                                       distinct chunks or the matches run
 *                                       out; with a query vector it stays
 *                                       within candidate_k. Applied before
 *                                       per_file. Only chunks whose text
 *                                       matched the query take part: no
 *                                       effect under "filename"; a result
 *                                       found by its file name or title
 *                                       alone is never collapsed nor listed
 *                                       (its "also_in" is []). Under one
 *                                       ranking channel a copy is always a
 *                                       chunk whose text matched; with a
 *                                       query vector a result the vector
 *                                       channel ranked takes part too, and
 *                                       its copies need not match either
 *                                       channel.
 *                 A JSON null for either is the default.
 *
 * Returns a heap-allocated, null-terminated JSON object on success — the
 * caller must free it with ss_free() — with fields `tool`, `query`, `index`,
 * `retrieval`, `results` (array of chunk_id/citation/content/score/ranking),
 * and `answer_policy`. These are exactly the fields of the `result` value a
 * `search_knowledge` JSON-RPC response carries for the same request
 * (docs/zig-rpc-service.md), in the same order and byte for byte, except
 * that the service (and `searchd mcp`) add, since S3-T6, `root_id` and
 * `section_path` to each item and `truncated` and `pending_files` after
 * `answer_policy`; ss_query()'s output is unchanged. Since S6-T26 the
 * service's and `searchd mcp`'s result also ends with `warnings`, the array
 * described below, the same as ss_query() gives for the same request (not
 * `request` or `profile`).
 *
 * Since contract 1.2.0 the object ends with three more fields (additive;
 * removing them gives the 1.1.0 output exactly):
 *
 *   "warnings"  array, always present, usually empty, of
 *               {"code", "message", "term"?, "expansions"?, "members"?}.
 *               Codes:
 *                 query_term_unmatched       an analysed query word that was
 *                     not found in the searched files. "term" is the
 *                     query's own analysed form (lowercased under
 *                     ascii-alnum-v1, NFC and case-folded under analyzer-v2),
 *                     never the index's spelling. The message is the same
 *                     whether the word occurs in no chunk or only in chunks
 *                     outside path_prefix or the caller's labels, so the
 *                     report does not reveal which hidden files hold a word
 *                     (docs/authorization.md). One warning per distinct term,
 *                     at its first occurrence, in query order (words not in
 *                     the index and words hidden by the scope are
 *                     interleaved as they appear). Lexical and hybrid modes
 *                     only: vector mode does not use the words.
 *                 query_term_expanded        (2.4.0) the unmatched word
 *                     was also searched as "expansions", up to 3
 *                     dictionary words best first, each held by a chunk
 *                     or a file name in scope (never only by hidden
 *                     ones). "term" is the typed word, as above.
 *                 query_term_grouped         (2.5.0) the word was also
 *                     searched as "members", the words that share its
 *                     fold key (fold-groups-v1) or, since 2.6.0, its -ing
 *                     and -ed verb forms (fold-groups-v2; since 2.7.0 not
 *                     those of another word, fold-groups-v3), in the
 *                     group's order, the
 *                     word itself left out, each held by a chunk or a file
 *                     name in scope (never only by hidden ones). "term" is
 *                     the typed word, as above. A word with a group is not
 *                     expanded by fuzzy-v1.
 *                 query_empty_after_analysis the query has no searchable
 *                     terms (empty, punctuation, unknown script for the
 *                     analyzer). Lexical and hybrid modes only.
 *                 vector_ignored             a query vector was passed but
 *                     not used: retrieval_mode is "lexical", or the
 *                     snapshot stores no vectors.
 *                 candidate_depth_cut        a channel produced more
 *                     candidates than candidate_k, and the cut can change
 *                     the returned list: in hybrid mode when both channels
 *                     produced candidates (a hybrid query on a snapshot
 *                     without vectors is one channel and does not warn), in
 *                     lexical or vector mode, or hybrid, when candidate_k <
 *                     top_k (which this function rejects, so it does not
 *                     occur there). "lexical" and/or "vector" in the message.
 *               Order of the array: query_empty_after_analysis, then the
 *               query_term_unmatched entries in query order (each
 *               followed by its query_term_expanded or query_term_grouped
 *               entry, if any), then the query_term_grouped entries of the
 *               words the files hold, in query order, then
 *               vector_ignored, then candidate_depth_cut.
 *   "request"   {"analyzer_id", "retrieval_mode", "top_k", "candidate_k",
 *               "path_prefix"}: what the engine used, defaults filled in
 *               (path_prefix is null when none). Since 2.13.0 it ends with
 *               "per_file" when above 1 and "collapse" when "exact".
 *
 * Since contract 2.13.0 a result may end with (each absent otherwise):
 *
 *   "same_file_rank"  with per_file above 1 under "both": 1 for a file's
 *               first result, 2.. for the chunks that follow it.
 *   "also_in"   with collapse "exact", on every result: the other chunks in
 *               the request's scope (roots, principal_labels, path_prefix)
 *               with the same text, at most 20, as {"root_id", "path",
 *               "start_line", "end_line"}, ordered by root_id, path,
 *               start_line, end_line. A chunk out of scope is neither
 *               read, listed nor counted. Absent under "filename".
 *   "also_in_more"  how many more there were, only when above 0.
 *   "profile"   only when options "profile" is true: {"tokenize_us",
 *               "score_us", "rank_us", "serialize_us", "matched_chunks"}.
 *               Microseconds on a monotonic clock; matched_chunks is the
 *               number of chunks inside path_prefix and the caller's labels
 *               holding at least one query term (so a word that only hidden
 *               chunks hold counts 0, like an absent word; 0 in vector mode). serialize_us covers writing the report up to
 *               the "profile" field itself. With "profile" off no clock is
 *               read.
 *
 * Returns NULL on failure — query_text that is not valid UTF-8, invalid top_k/candidate_k, a wrong-sized or
 * invalid (non-finite or norm-overflowing) query_vector, malformed options_json, an unknown
 * retrieval_mode, or (2.13.0) a per_file outside 1-5 ("ss_query: per_file must be 1..5
 * (InvalidPerFile)") or a collapse other than "none" or "exact" ("ss_query: collapse must be
 * none or exact (InvalidCollapse)") — see ss_last_error(). `handle` must not be NULL.
 */
char *ss_query(
    ss_handle *handle,
    const char *query_text,
    const float *query_vector,
    size_t dims,
    size_t top_k,
    const char *options_json
);

/*
 * Look up stored chunks by id. `ids_json` is a null-terminated JSON object:
 *
 *   {"ids": ["chunk-1", "chunk-2"], "path_prefix": "guides/",
 *    "principal_labels": [], "roots": ["school"]}
 *
 * `path_prefix` (on the citation path), `principal_labels` and, since
 * 2.0.0, `roots` are optional and have the same meaning as `read_chunk`'s
 * parameters of the same name; an unknown field fails the call. At most
 * 1,000 ids.
 *
 * Returns a heap-allocated, null-terminated JSON array on success — the
 * caller must free it with ss_free() — with one entry per id, in the same
 * order as `ids`: a chunk object (`chunk_id`, `citation` {path, start_line,
 * end_line}, `content`, then since 2.0.0 `root_id`, `section_path` (the
 * Markdown heading path, [] for other files) and `neighbours` {"prev",
 * "next"}, each {"chunk_id","start_line","end_line"} of the adjacent chunk
 * of the same file or null) when found and inside the scope, or
 * `{"chunk_id": "...", "found": false}` otherwise (unknown and hidden alike). Ids are never rejected
 * individually; the whole call only fails (returns NULL) if `ids_json`
 * itself is malformed, `ids` is missing, or of out of memory — see
 * ss_last_error(). `handle` must not be NULL.
 */
char *ss_evidence(ss_handle *handle, const char *ids_json);

/*
 * Validate the neutral interchange JSON in bytes[0..bytes_len]
 * (contracts/snapshot-interchange.schema.json) and atomically publish it as
 * a new generation under `dir_path` (created, including parent directories,
 * if it does not already exist) — exactly what `searchd import-json` does.
 *
 * `analyzer_id` selects how the documents' text is tokenized and is
 * recorded in the snapshot; queries on it use the same analyzer:
 *   "ascii-alnum-v1"  ASCII letters/digits only, case-insensitive; text in
 *                     any other script yields no terms. Unchanged since
 *                     contract 1.0.0.
 *   "analyzer-v2"     Unicode (NFC, simple case folding, Unicode letter and
 *                     digit categories), since contract 1.1.0. Builds the
 *                     same index `searchd index` (and ss_index_folder with
 *                     the default analyzer) builds from the same chunks.
 * Any other value fails with SS_ERR_INVALID_ARGUMENT.
 *
 * Returns the published generation number (>= 1) on success, or a negative
 * ss_error_code (SS_ERR_* above) on failure — see ss_last_error() for the
 * specific reason (e.g. unsupported analyzer/format version, inconsistent
 * vector dimensions, a document missing its id/path, a stored vector that is
 * not valid in the sense of ss_query's query_vector -- a non-finite component
 * or an L2 norm that overflows float, SS_ERR_INVALID_ARGUMENT with nothing
 * published -- or an I/O error).
 *
 * The payload may carry one optional extra top-level field,
 * "keep_generations" (integer >= 1, opt-in), with the same meaning as
 * ss_index_folder's option: after the publish succeeds, section files of
 * generations older than the newest N are deleted. Absent: nothing is
 * deleted. 0 returns SS_ERR_INVALID_ARGUMENT.
 *
 * The payload's "generation" is the number published. It must be above the
 * highest generation `dir_path` has any trace of (its MANIFEST, INDEX-STATE.json
 * and the canonical section files; a MANIFEST that cannot be decoded counts as
 * absent), checked under the writer lock just before the publish. A number at
 * or below it returns SS_ERR_INVALID_ARGUMENT and changes nothing on disk (but
 * for one case: in a directory with no WRITER.LOCK yet, such as a copied one,
 * taking the lock creates it, empty, as for every refusal under the lock), and
 * ss_last_error() is "ss_import_json: StaleGeneration: generation N is not
 * above M, the highest generation in this directory (traces: ...); publish a
 * higher number" (since S6-T21; contract 2.8.0 unchanged: before, such a
 * number was published and MANIFEST went back to it).
 */
int64_t ss_import_json(const char *dir_path, const char *bytes, size_t bytes_len);

/*
 * Free a pointer previously returned by ss_status(), ss_query(),
 * ss_evidence(), ss_index_folder() or a 2.0.0 function (ss_find,
 * ss_outline, ss_read_span, ss_list_files, ss_roots, ss_apply_changes,
 * since 2.10.0 ss_scan, and since 2.11.0 ss_profile and ss_folder_profile). `ptr` may be NULL (no-op). Never call this on the result
 * of ss_version() or ss_last_error() (both static storage, not caller-owned).
 */
void ss_free(char *ptr);

/* -------------------------------------------------------------------------
 * S1-T3: incremental folder indexing (docs/tasks/S1-T3.md). Additive; does
 * not change the shape or behavior of anything above.
 * ---------------------------------------------------------------------- */

/*
 * Index the folder at `folder_path` and atomically publish (or
 * re-publish/update) a lexical-only snapshot into `dir_path` (created,
 * including parent directories, if it does not already exist) — the
 * native-engine equivalent of `searchd index` / `searchd index --update`.
 *
 * This call mutates the directory identified by `dir_path` rather than
 * operating on an already-open ss_handle: indexing publishes a *new*
 * generation, and a handle is a snapshot of one already-published
 * generation, so there is nothing for an open handle to do here that
 * closing and reopening afterward (ss_close then ss_open) does not already
 * cover — do that to see the new generation through a handle.
 *
 *   dir_path      Snapshot directory to publish/update (created if
 *                  missing).
 *   folder_path    Folder to index.
 *   opts_json      NULL or "" for defaults, or a null-terminated JSON
 *                  object with any of:
 *                    "analyzer"          "analyzer-v1"/"v1" or
 *                                        "analyzer-v2"/"v2" (default),
 *                                        same spelling as `searchd index
 *                                        --analyzer`
 *                    "max_chars"         chunker max characters per chunk
 *                                        (default 1600)
 *                    "overlap_lines"     chunker overlap lines (default 3)
 *                    "update"            bool, default false. false: full
 *                                        rebuild, always publishing the
 *                                        next free generation in
 *                                        `dir_path` (never fails with
 *                                        PathAlreadyExists on a directory
 *                                        that already holds a snapshot).
 *                                        true: incremental update —
 *                                        per-file content hashes (persisted
 *                                        in `dir_path`/INDEX-STATE.json)
 *                                        skip unchanged files, deleted
 *                                        files are tombstoned. Fails
 *                                        closed (see below) if `dir_path`
 *                                        already holds a snapshot published
 *                                        with a different analyzer.
 *                    "max_file_bytes"    per-file size cap in bytes
 *                                        (default 10 MiB); a larger file is
 *                                        never read and is excluded,
 *                                        counted under the report's
 *                                        "too_large"
 *                    "max_total_bytes"   total bytes read in one call
 *                                        before remaining unprocessed files
 *                                        are left untouched for this
 *                                        generation (default 512 MiB)
 *                    "keep_generations"  integer >= 1, opt-in. After a
 *                                        successful publish, delete the
 *                                        section files of generations older
 *                                        than the newest N (the current
 *                                        generation is always kept; so are
 *                                        MANIFEST, WRITER.LOCK and
 *                                        INDEX-STATE.json). Absent: nothing
 *                                        is deleted. 0 is an error. A failed
 *                                        deletion never fails the call; the
 *                                        report then carries "pruned_files"
 *                                        and "prune_failures" (integers,
 *                                        present only when this option is
 *                                        set). Close handles on a pruned
 *                                        generation first if they matter to
 *                                        you: see docs/generation-lifecycle.md.
 *
 * Returns a heap-allocated, null-terminated JSON report object on success —
 * the caller must free it with ss_free() — with fields "generation"
 * (integer), "analyzer_id" (string), "added", "changed", "removed",
 * "unchanged", "budget_exhausted", "too_large", "unreadable" (all
 * integers), "too_large_paths", "unreadable_paths" (arrays of the relative
 * paths counted under "too_large"/"unreadable" — never just a bare count),
 * "not_read" (since 2.9.0: an object counting the files the walk did not
 * read, by kind, without paths — see "Which files are read" below),
 * "documents", "terms", "postings" (all integers). A non-"update" run
 * always reports "changed"/"removed"/"unchanged" as 0 (a full rebuild never
 * compares against a previous generation); an "update" run additionally
 * reports "changed"/"removed". max_file_bytes/max_total_bytes are enforced
 * on a non-"update" run exactly as on an "update" run (S1-T5), so
 * "too_large"/"too_large_paths"/"budget_exhausted" can be nonzero either
 * way — "added" only counts the files a non-"update" run actually indexed.
 * "unchanged" and "budget_exhausted" are reported separately — "nothing to
 * do" and "left for a later run because max_total_bytes ran out" are never
 * the same number. An empty folder_path, or a folder whose last indexable
 * file was just deleted, publishes an empty generation (0
 * documents/terms/postings) instead of failing.
 *
 * With "update": true, if MANIFEST exists but a section file it names is
 * missing or unreadable, the update does not trust INDEX-STATE.json: it
 * re-indexes every file, publishes a full next generation, and the report
 * carries "recovered": "missing_section" (the field is absent otherwise).
 * With no MANIFEST but an INDEX-STATE.json present, the state is likewise
 * not trusted: the update re-indexes every file and reports
 * "recovered": "missing_manifest".
 *
 * Contract 2.12.0: with "update": true, a call that would publish a
 * generation differing from the current one only in its number and what
 * carries it writes nothing and prunes nothing: the report's "generation"
 * is the one that stays current, "added", "changed", "removed" and
 * "moved" are 0, and so is "roots_removed", and the report ends with
 * "published": false (the field is absent from the report of an update
 * that wrote a generation). A changed modification time is a change.
 *
 * A file larger than max_file_bytes is tombstoned, not silently kept: it is
 * counted (and named) under "too_large"/"too_large_paths", and its
 * previously indexed chunks (if any) are dropped from this generation. A
 * file that is merely unreadable this run (permissions, a transient I/O
 * error, invalid UTF-8) keeps its previously indexed chunks instead — see
 * docs/incremental-indexing.md.
 *
 * Which files are read (contract 2.9.0, text-sniff-v1): every regular file
 * under folder_path whose bytes are text, with any extension or none. A
 * path with a component starting with "." or naming .git, .search,
 * .zig-cache, __pycache__, node_modules or zig-out is not walked and not
 * counted. Every other file not read is counted under "not_read" by kind:
 * "bad_name" (a path no record can hold: a carriage return, line feed or
 * NUL, not UTF-8, or over 4096 bytes), "image", "audio", "video",
 * "archive", "document", "font", "program", "database" (an extension on
 * the skip list, never opened), or "binary" (a name outside the 19
 * extensions read before 2.9.0 whose first 8192 bytes hold a NUL or more
 * than 1 % control bytes). A file of one of those 19 is not sniffed: it is
 * read as before 2.9.0, when its bytes are valid UTF-8, a NUL or control
 * bytes notwithstanding. Only non-zero kinds appear, keys in
 * byte order; {} when none. A file of a UTF-16/32 byte order mark or not
 * UTF-8 is "unreadable", as before. A file of the previous generation that
 * is now not read is "removed". Not-read files are not in the manifest's
 * skipped list and do not make a scope "truncated".
 *
 * What the call does to dir_path, and what the host must and must not do:
 * with "update": true it takes the path of ss_apply_changes, and every duty
 * stated there under "While a write runs" holds for dir_path the same way
 * (read that comment: it is not repeated). In short: it maps the previous
 * generation's section files read-only and writes the new generation's two
 * large sections to files named "ss-tmp-<16 hex digits>.part" in dir_path
 * that it renames into place, so it needs free space for the new generation
 * once; nothing else may write, delete, move, replace or sync a file in
 * dir_path while a write may run; a host never gives a file of its own a name
 * of that shape; a kill can leave such names and the next write that takes
 * the writer lease (this call with "update": true, and ss_apply_changes)
 * removes up to 64 of them; dir_path must not be in iCloud Drive or a folder
 * a tool syncs or backs up. A full rebuild (no "update") makes temporaries of
 * the same name shape too, so the same duties hold for it.
 *
 * Returns NULL on failure — a missing/unreadable folder_path, an
 * unrecognized "analyzer", or (with "update": true) `dir_path` already
 * holding a snapshot published with a different analyzer — see
 * ss_last_error().
 */
char *ss_index_folder(const char *dir_path, const char *folder_path, const char *opts_json);

/* -------------------------------------------------------------------------
 * Contract 2.0.0: folder knowledge (docs/tasks/S3-T4.md, CAP-19 FR-22,
 * docs/folder-knowledge-implementation.md sections 4 to 9). Additive: the
 * ten functions above keep their signatures.
 *
 * Every read below takes a handle and a null-terminated JSON request object
 * (NULL or "" is {} where every field is optional) and returns a
 * heap-allocated JSON object to ss_free(), or NULL with ss_last_error() =
 * "<function>: SS_ERR_<CODE>: <reason>". An unknown request field is
 * SS_ERR_INVALID_ARGUMENT. Every result starts with the same envelope:
 *
 *   "request"   the request echoed with defaults filled in
 *   "generation" the handle's generation
 *   "scope"     {"roots": [visible root ids, in the generation's order],
 *                "labels_applied": true}
 *   "warnings"  [{"code","message"}] (ss_read_span: "end_line_clamped")
 *
 * Paths in requests and results are root-relative ("week.md" in root
 * "school"); a cursor is "<generation>:<offset>" and a cursor from another
 * generation is SS_ERR_INVALID_ARGUMENT "stale cursor".
 * ---------------------------------------------------------------------- */

/*
 * The search box. Request:
 *   "query"        string, required; a query in double quotes is a phrase,
 *                  a trailing * makes the last word a prefix
 *   "mode"         "words" (every word, default) | "phrase" | "prefix"
 *   "roots"        array of root ids (default every root)
 *   "principal_labels" array of strings (default none)
 *   "path_prefix"  root-relative path prefix (default none)
 *   "page_size"    1-100 (default 20); every match is scored regardless
 *   "cursor"       the previous page's next_cursor
 * Result, after the envelope: "hits" [{"chunk_id","root_id","path",
 * "section_path","start_line","end_line","score","snippet" (at most 240
 * codepoints of the chunk),"snippet_start","snippet_offsets","match_offsets"
 * (half-open codepoint ranges into the chunk's content)}], ordered by score
 * then root_id, path, start_line; "files" [{"root_id","path","hits"}] over
 * every page; "exact_match" (phrase mode: whether a hit exists; else
 * null); "empty"; "coverage" {"files","sections"} of this page;
 * "truncated" (a file in scope was not indexed in full); "next_cursor";
 * "pending_files" (files in scope announced but not indexed yet).
 * Refusals: SS_ERR_INVALID_ARGUMENT for an empty query, a * inside the
 * query, page_size out of range, a malformed or stale cursor;
 * SS_ERR_CAPACITY "re-index required: positions absent" (phrase over a
 * generation without positions) and "prefix ... expands to more than 1000
 * terms".
 */
char *ss_find(ss_handle *handle, const char *request_json);

/*
 * Contract 2.10.0: lines holding a literal or matching a pattern, in
 * root_id, path, line order (not ranked, not tokenized). Request:
 *   "pattern"      string, 1-1024 bytes, required; no line break
 *   "mode"         "literal" (default) | "regex" (the subset of
 *                  docs/decisions/0006-pattern-search.md section 2)
 *   "case"         "sensitive" | "insensitive" | "smart" (default:
 *                  insensitive unless the pattern holds a cased letter)
 *   "whole_word"   bool (default false); \w is letters, digits and marks
 *                  of any script, without "_"
 *   "roots", "principal_labels", "path_prefix" as ss_find
 *   "name_glob"    1-255 bytes, no "/", * and ? over the file name
 *   "context_lines" 0-20 (default 0); "max_hits_per_file" 1-1000 (50);
 *   "page_size"    1-100 (20); "cursor"; "time_budget_ms" 1-30000 (2000)
 * Result, after the envelope ("source": "index" follows "request"):
 * "case_applied"; "hits" [{"root_id","path","line","text" (at most 512
 * bytes, no terminator; in regex mode cut where a 17th non-empty match
 * starts),"text_truncated","matches_truncated" (that cut: the line holds
 * more matches than listed),"match_offsets" (half-open codepoint ranges
 * into text, at most 16 in regex mode),"before","after" [{"line","text",
 * "text_truncated"}]}]; "files_matched", "files_scanned", "files_capped",
 * "bytes_scanned" (for the files whose scan ended on this page);
 * "pending_files"; "not_scanned" {"too_large","unreadable",
 * "budget_exhausted","not_retained"}; "not_read" (null); "truncated" (the
 * corpus may be incomplete, as ss_find); "stopped" ("none" | "time", the
 * page ran out of time_budget_ms); "next_cursor"
 * ("<generation>:<request>:<file>:<line>:<listed>", <file> counting the
 * files the caller may see before path_prefix and name_glob). Warning
 * "pattern_matches_empty". Refusals: SS_ERR_INVALID_ARGUMENT for a field
 * out of range, a pattern outside the subset ("pattern not supported at
 * byte N: <reason>"), a stale, foreign or malformed cursor; SS_ERR_CAPACITY
 * when the source is absent or unreadable (as ss_outline) or a single line
 * alone outlasts time_budget_ms ("line N of <root>/<path> outlasts
 * time_budget_ms (B): ...").
 */
char *ss_scan(ss_handle *handle, const char *request_json);

/*
 * One file's structure. Request: "root_id", "path" (both required),
 * "roots", "principal_labels". Result, after the envelope: "front_matter"
 * ({"start_line","end_line","fields"{...}, "raw" when not key: value} or
 * null), "headings" [{"level","text","line","end_line"}] (Markdown only),
 * "lines", "chunker". Refusals: SS_ERR_NOT_FOUND "not indexed or not
 * retained: <root>/<path>" for an unknown, hidden or not retained file;
 * SS_ERR_CAPACITY when the generation retains no source bytes ("re-index
 * required: source absent") or its source section cannot be read.
 */
char *ss_outline(ss_handle *handle, const char *request_json);

/*
 * Contract 2.11.0: one file's profile-v1 record. Request: "root_id",
 * "path" (both required), "roots", "principal_labels". Result, after the
 * envelope: "profile", the record {"root_id","path","kind" (prose |
 * markdown | table | structured | log | source | list | other-text),
 * "bytes","lines","scripts" [{"script","percent"}] (at most 3),"title"
 * (or null),"headings" (at most 12, each at most 120 code points),"terms"
 * (12, tf x idf over the file's chunks, N and df the visible scope's),
 * "dates" {"count","earliest","latest","ambiguous_dates","months" (at most
 * the latest 24 "YYYY-MM"),"months_more"},"numbers" {"plain","amounts"},
 * "table" ({"delimiter","columns","rows","header"} or null),"modified_ms"
 * (or null),"content_hash" (SHA-256 hex, null when the bytes are not
 * kept),"same_as" (other files in scope with that hash)}; or null with the
 * warning "not_profiled" for a pending file, or a file whose bytes are not
 * kept in an index without the profile section. Refusals:
 * SS_ERR_NOT_FOUND "not indexed or not retained: <root>/<path>" for an
 * unknown or hidden file, exactly as ss_outline.
 */
char *ss_profile(ss_handle *handle, const char *request_json);

/*
 * Contract 2.11.0: the counts over the files ss_list_files gives for the
 * same scope. Request: "roots", "path_prefix", "principal_labels". Result,
 * after the envelope: "files" (profiled), "not_profiled" (with the warning
 * "not_profiled" when not 0), "kinds" {each of the eight kinds},
 * "scripts" [{"script","files"}] (by first script, most first),
 * "folders" [{"root_id","folder","files"}] (first path component, "" at a
 * root's top), "dates" {"files","earliest","latest"}, "terms" (20, summed
 * tf x idf; path_prefix narrows the files summed, not N and df), "copies"
 * {"files","groups"}. Refusals: SS_ERR_INVALID_ARGUMENT for an unknown
 * field.
 */
char *ss_folder_profile(ss_handle *handle, const char *request_json);

/*
 * Lines of one file, byte for byte. Request: "root_id", "path",
 * "start_line", "end_line" (1-based, inclusive; all required),
 * "context_lines" (0-20, default 0), "roots", "principal_labels". An
 * end_line past the last line is clamped (warning "end_line_clamped").
 * Result, after the envelope: "start_line", "end_line", "text",
 * "context_before", "context_after" (original bytes, terminators included),
 * "byte_exact": true, "sha256" (hex of "text"). Refusals:
 * SS_ERR_CAPACITY when the lines including context exceed 400 or their
 * bytes 256 KiB (the message gives both counts), or the source is absent or
 * unreadable; SS_ERR_NOT_FOUND as ss_outline; SS_ERR_INVALID_ARGUMENT for a
 * start_line of 0 or past the last line, end_line < start_line,
 * context_lines over 20.
 */
char *ss_read_span(ss_handle *handle, const char *request_json);

/*
 * The visible files. Request (all optional): "root_id", "path_prefix"
 * (root-relative), "status" ("indexed" | "pending"), "page_size" (1-1000,
 * default 100), "cursor", "roots", "principal_labels". Result, after the
 * envelope: "files" [{"root_id","path","size" (retained bytes, a pending
 * file's announced size, or null),"mtime_ms" (null: a generation does not
 * record it),"status","chunks","chunker" (null when the file has no
 * chunk)}] ordered by root then path, "total" (files matching, every page),
 * "next_cursor". Refusals: SS_ERR_INVALID_ARGUMENT for a bad status,
 * page_size or cursor.
 */
char *ss_list_files(ss_handle *handle, const char *request_json);

/*
 * The visible roots and their counts. `options_json` (NULL = {}): "roots",
 * "principal_labels". Result, after the envelope: "roots"
 * [{"root_id","label","kind","files","documents","pending"}].
 */
char *ss_roots(ss_handle *handle, const char *options_json);

/*
 * Publish one new generation in `dir_path` (created if missing) from
 * host-fed changes, exactly as `searchd apply` does
 * (docs/folder-knowledge-implementation.md section 6); since 2.12.0,
 * changes that change nothing publish nothing and the report ends with
 * "published": false. After a call that published, close and reopen any
 * handle on `dir_path` to see it; after one that kept its generation, a
 * handle open on it already answers it. Until a reopen a handle keeps
 * answering the generation it opened, in every build mode, also after this
 * call prunes that generation's files ("keep_generations"): the handle holds
 * its section files from ss_open and its lazy loads read those bytes
 * (S4-T6; zig/tests/abi_test.c).
 *
 * While a write runs it maps the previous generation's section files
 * read-only (S6-T37) and, over an existing index, writes the new
 * generation's lexical and documents sections to files in the index folder
 * and maps those (S6-T38; the merge's three parts are the only files it
 * unlinks as soon as they are open, the two sections keep a name, below).
 * So nothing may rewrite,
 * truncate, restore or sync an index's files in place while a write is
 * running, and a read error of the storage on a mapped file ends the
 * process (from the mapping's semantics; not measured). Free space: such a
 * write needs room in the index folder for the new generation's sections
 * once, as 0.13.6 did (0.13.7 needed them twice: since 0.13.8 each of the two
 * large sections is written once, to a file that is then renamed into
 * place). While it runs the folder holds up to two files named
 * "ss-tmp-<16 hex digits>.part", each up to the size of one of those
 * sections (measured on a Mac, 92 MB together at the twelfth call of 2,000
 * small files of a term-heavy series, 190 MB for the same call of larger
 * files); a kill or a power loss can leave them, and the next write removes
 * up to 64 names of exactly that shape a write (a kill leaves at most two),
 * so a host must never give a file of its own such a name, and must not
 * delete, move, replace or sync one while a write may be running. From
 * 0.13.10, every temporary the publish renames (a section's, the manifest's,
 * the source, state, profile and file-name files', the copy's own) is known
 * by identity: the file is kept open from its sync until the look before the
 * manifest is written (a descriptor that holds a file keeps its inode number
 * from any other file, which some Linux file systems otherwise give to the
 * next file at once), the temporary's name must hold it just before the
 * rename and the final name just after it, and each file renamed into place
 * is looked at once more just before the manifest is written. A file whose
 * size after the write is not the bytes written is another file. A file put
 * at one of those names by anyone else is never published when the write
 * succeeds: the engine publishes its own bytes, written again from memory
 * once, and a second mismatch fails the write cleanly (for a file other than
 * the manifest, the previous generation whole; once a foreign file has taken
 * the manifest's name by its replacing rename, a write that then fails leaves
 * that file at the name, or none, and the index must be rebuilt). The pointer
 * file is always a replacing rename, written after the manifest, so a second
 * mismatch there fails a write whose generation is already published. A
 * second name of the engine's file (a hard link) counts as another file. The
 * identity is checked, not the bytes: a file changed in place, or put at a
 * canonical name or at the manifest after the last look, is found by the
 * checksum the manifest records for it when that file is next read: the
 * documents and lexical sections at the next open (which fails), the file-
 * name sections at the open or the first file-name query, the source section
 * at its first read (read_span and outline answer CAPACITY) and at the next
 * write (which fails), the state section only at the next write (which
 * fails), and the profile section at each use (a damaged one is ignored and
 * the next write writes it anew); the write may have reported success. A host
 * that replaces files is still breaking the rule, which is unchanged for
 * every such name. The index folder must not be in iCloud Drive or any folder
 * a tool syncs or backs up while a write runs. Names of exactly 16
 * hexadecimal digits left by 0.13.7 and earlier are not removed by the
 * engine; a host may delete them while no write runs. On a disk with less
 * room the write can fail with "SS_ERR_INTERNAL: NoSpaceLeft"; nothing is
 * published and the previous generation is whole, and a later write may
 * succeed once space is freed. Durability is as before: fsync of each file
 * before its rename, of the folder after the section renames, MANIFEST
 * last (on Apple platforms fsync does not force the drive's cache).
 *
 *   changes_json  {"expect_generation"?: N, "roots"?: [{"root_id","label"?,
 *                  "kind"?,"required_labels"?,"retain_source"?,"path"?}],
 *                  "changes": [{"op": "add"|"change"|"remove"|"move"|
 *                  "pending"|"remove_root", "root_id", "path", "moved_from"?,
 *                  "size"?, "mtime_ms"?, "sha256"?, "content_base64"? |
 *                  "file"?, "required_labels"?}]}. A field
 *                  "principal_labels" anywhere is refused: the scope comes
 *                  from the trusted caller.
 *   opts_json     NULL or {"allow_file_reads"?: bool (default false; a
 *                  "file" change is refused without it), "max_file_bytes"?,
 *                  "max_total_bytes"?, "analyzer"?, "max_chars"?,
 *                  "overlap_lines"?, "keep_generations"?, "filename_index"?:
 *                  bool (since 2.2.0; true on a new directory builds the
 *                  filename channel; omitted, an existing directory keeps
 *                  its setting; a value that differs from it is refused)}
 *
 * Returns the report ({"generation","analyzer_id","added","changed",
 * "removed","moved","pending","unchanged","too_large","too_large_paths",
 * "unreadable","unreadable_paths","rejected","conflicts","ambiguous_moves",
 * "roots_removed","budget_exhausted","budget_exhausted_paths","bytes_read",
 * "ms","documents","terms","postings", "recovered" when the previous
 * generation could not be read, and, since 2.12.0, "published": false last
 * when the call changed nothing and kept the current generation, whose
 * number "generation" then is: send it as "expect_generation", not the last
 * number plus one) to ss_free(), or NULL: SS_ERR_INVALID_ARGUMENT
 * for a malformed or refused request (nothing is published; "stale:
 * generation is M" when expect_generation differs), SS_ERR_CAPACITY for
 * more than 10,000 changes or content over max_total_bytes, SS_ERR_IO when
 * another writer holds WRITER.LOCK.
 */
char *ss_apply_changes(const char *dir_path, const char *changes_json, const char *opts_json);

#ifdef __cplusplus
}
#endif

#endif /* SEARCH_SIMPLI_H */
