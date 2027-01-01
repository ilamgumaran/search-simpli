const filename_field = @import("filename_field.zig");
const fold = @import("fold.zig");
const fuzzy = @import("fuzzy.zig");
const analyzer_v2 = @import("analyzer_v2.zig");
const hybrid = @import("hybrid.zig");
const lexical_build = @import("lexical_build.zig");
const lexical_segment = @import("lexical_segment.zig");
const manifest = @import("manifest.zig");
const passages = @import("passages.zig");
const postings = @import("postings.zig");
const publication = @import("publication.zig");
const scope = @import("scope.zig");
const scoring = @import("scoring.zig");
const title_field = @import("title_field.zig");
const segment = @import("segment.zig");
const std = @import("std");

pub const Evidence = struct {
    chunk_id: []const u8,
    path: []const u8,
    start_line: u32,
    end_line: u32,
    content: []const u8,
    fused_score: f32,
    lexical_score: f32,
    semantic_score: f32,
    lexical_rank: ?usize,
    semantic_rank: ?usize,
    /// S5-T2: the title part inside `lexical_score`, or null when this
    /// chunk received none (`hybrid.Result.title_score`).
    title_score: ?f32 = null,
    /// S6-T27: with `collapse = exact`, the chunks in scope that hold the
    /// same passage (`Engine.resultCopies`, set by `ops/service.zig`); null
    /// otherwise.
    also_in: ?passages.Copies = null,
};

/// S4-T9: the alignment of the open's one block (`snapshot_open.OpenBlock`):
/// the strictest of the decoded tables it holds.
pub const open_block_alignment: usize = @max(@alignOf(hybrid.Document), @alignOf(postings.TermEntry), @alignOf(postings.Posting), @alignOf(f32), @alignOf(u32));
pub const OpenBlockBytes = []align(open_block_alignment) u8;
/// S6-T35: a section file mapped read-only (`snapshot_open.loadEngine`).
/// Read-only in the type (S6-T35 ruling 23): the mapping has no write access.
pub const MappedBytes = []align(std.heap.page_size_min) const u8;

pub const Engine = struct {
    roots: []const manifest.RootEntry = &.{},
    folder: ?*const scope.Folder = null,
    /// S4-T9: the one block the open allocated exactly from its `blocks`
    /// allocator (`snapshot_open.OpenBlock`): the manifest's bytes, the
    /// documents and lexical sections and the tables decoded from them,
    /// which `documents`, `lexical_index` and the manifest strings point
    /// into. Owned by the opened generation and freed by
    /// `snapshot_open.close`; null for an engine not opened from a directory.
    open_block: ?OpenBlockBytes = null,
    /// S6-T35: the documents and lexical section files, mapped read-only and
    /// private by a scoped open (`snapshot_open.loadEngine`), or empty where
    /// the open read the section into `open_block` instead (the mapping was
    /// refused). The decoded tables and the sections' own bytes the engine
    /// keeps (document text, positions) point into them. Owned by the opened
    /// generation and unmapped by `snapshot_open.close`.
    mapped_sections: [2]MappedBytes = .{ &.{}, &.{} },
    /// The manifest binds the v2.2 filename sections (`index_status`'s
    /// `filename_policy_id`), whether or not they are loaded yet.
    filename_index_enabled: bool = false,
    /// The manifest's filename policy id (`filename-field-v1`), empty
    /// without filename sections.
    filename_policy_id: []const u8 = "",
    /// The decoded filename sections of an eager one-shot open
    /// (`snapshot_open.open`); a scoped open leaves this null and loads them
    /// at the first filename query through `folder` (S4-T2 R4).
    filename_decoded: ?filename_field.Decoded = null,
    generation: u64,
    analyzer_id: []const u8,
    embedding_model_id: []const u8,
    vector_dimensions: usize,
    documents: []const hybrid.Document,
    lexical_index: postings.Index,
    /// S3-T3: whether any record carries a required label (set by `open`;
    /// null = unknown, checked per query). With no label and no root mask a
    /// query's scope hides nothing, so BM25 uses the index's own statistics
    /// without looking at a document.
    labeled_documents: ?bool = null,
    /// S3-T3: per-root and per-label-set statistics (`scope.Statistics`),
    /// when the caller built them for this generation; without them a scoped
    /// query counts its visible documents exactly.
    statistics: ?*const scope.Statistics = null,
    /// S3-T2: where each term's ordinals and each document's offsets begin in
    /// a `HYBLEX02` section (`postings.buildPositionTables`), attached by
    /// `snapshot_open.open`; `find` builds them per call when null.
    position_tables: ?postings.PositionTables = null,

    pub fn open(
        snapshot: publication.LoadedSnapshot,
        document_output: []hybrid.Document,
        vector_output: []f32,
        term_output: []postings.TermEntry,
        posting_output: []postings.Posting,
        document_length_output: []u32,
    ) !Engine {
        return openWith(snapshot, document_output, vector_output, term_output, posting_output, document_length_output, .{});
    }

    pub const OpenOptions = struct {
        /// S4-T1: false defers the walk over the lexical section's positions
        /// and offsets (`lexical_segment.DecodeOptions`); the caller then
        /// validates them before their first use (`scope.Folder`).
        validate_positions: bool = true,
        /// S6-T4: where a `HYBLEX03` dictionary's decoded terms are
        /// allocated (`lexical_segment.DecodeOptions.term_text_allocator`).
        term_text_allocator: ?std.mem.Allocator = null,
        /// S6-T7: where a record v5 section's decoded paths and hex ids are
        /// allocated (`segment.decodeInspectedWith`); a v5 section without
        /// one is `error.DocumentsAllocatorRequired`. v4 records stay slices
        /// of the section.
        documents_allocator: ?std.mem.Allocator = null,
        /// S6-T48: keep a `HYBLEX03`/`HYBLEX04` dictionary encoded
        /// (`lexical_segment.DecodeOptions.encoded`).
        encoded: ?lexical_segment.EncodedTarget = null,
    };

    /// `open`, computing each section's checksum once (S4-T1): the manifest
    /// checks inspect both headers, and the decoders reuse them.
    pub fn openWith(
        snapshot: publication.LoadedSnapshot,
        document_output: []hybrid.Document,
        vector_output: []f32,
        term_output: []postings.TermEntry,
        posting_output: []postings.Posting,
        document_length_output: []u32,
        options: OpenOptions,
    ) !Engine {
        const headers = try manifest.validateSnapshotHeaders(snapshot.metadata, snapshot.documents_encoded, snapshot.lexical_encoded);
        const documents = if (headers.documents.format_version == segment.version_v5)
            try segment.decodeInspectedWith(snapshot.documents_encoded, headers.documents, document_output, vector_output, options.documents_allocator orelse return error.DocumentsAllocatorRequired, snapshot.metadata.hasSource())
        else
            try segment.decodeInspected(snapshot.documents_encoded, headers.documents, document_output, vector_output);
        const lexical_index = try lexical_segment.decodeWith(
            snapshot.lexical_encoded,
            term_output,
            posting_output,
            document_length_output,
            .{ .validate_positions = options.validate_positions, .inspected = headers.lexical, .term_text_allocator = options.term_text_allocator, .encoded = options.encoded },
        );
        errdefer if (lexical_index.dictionary) |dictionary| dictionary.destroy();
        if (documents.len != lexical_index.document_lengths.len) return error.DocumentCountMismatch;
        var labeled = false;
        for (documents) |document| {
            if (document.required_labels.len != 0) {
                labeled = true;
                break;
            }
        }
        return .{
            .labeled_documents = labeled,
            .generation = snapshot.metadata.generation,
            .analyzer_id = snapshot.metadata.analyzer_id,
            .embedding_model_id = snapshot.metadata.embedding_model_id,
            .vector_dimensions = snapshot.metadata.vector_dimensions,
            .documents = documents,
            .lexical_index = lexical_index,
        };
    }

    /// S5-T2: whether a `field` query with `options` ranks with the title
    /// field (`queryFields`): `content` and `both` in a mode with a lexical
    /// channel, given a field or opened with a folder that derives one.
    pub fn titleApplies(engine: Engine, field: filename_field.Field, options: hybrid.SearchOptions) bool {
        if (field == .filename or options.retrieval_mode == .vector) return false;
        return options.title != null or engine.folder != null;
    }

    pub fn queryFields(engine: Engine, allocator: std.mem.Allocator, query_text: []const u8, field: filename_field.Field, options: hybrid.SearchOptions) ![]filename_field.Hit {
        return engine.queryFieldsTraced(allocator, query_text, field, options, null);
    }

    /// `queryFields` that also fills `trace` (S6-T5, for `ss_query`'s
    /// warnings): under `content` as `queryTraced` does; under `both` the
    /// groups it searched and `content`'s unmatched terms less those a
    /// visible file name holds; under `filename` the terms no visible file
    /// name holds (`filename_field.queryDecodedTraced`). With `trace == null` it is
    /// exactly `queryFields`.
    pub fn queryFieldsTraced(engine: Engine, allocator: std.mem.Allocator, query_text: []const u8, field: filename_field.Field, options: hybrid.SearchOptions, trace: ?*hybrid.Trace) ![]filename_field.Hit {
        if (field == .content) {
            var titled_options = options;
            if (titled_options.title == null and options.retrieval_mode != .vector) if (engine.folder) |folder| {
                titled_options.title = try folder.titleField();
            };
            const output = try allocator.alloc(hybrid.Result, @min(options.top_k, engine.documents.len));
            const results = if (options.collapse == .exact)
                try engine.queryCollapsed(allocator, query_text, &.{}, output, titled_options, trace)
            else
                try engine.queryTraced(allocator, query_text, &.{}, output, titled_options, trace);
            const hits = try allocator.alloc(filename_field.Hit, results.len);
            for (results, hits) |r, *h| h.* = .{ .document_index = r.document_index, .body_score = r.lexical_score, .body_rank = r.lexical_rank, .fused_score = r.fused_score, .title_score = r.title_score };
            // S6-T27: what `hitCopies` reads (no query vector reaches here).
            if (options.collapse == .exact) for (results, hits) |r, *h| {
                h.text_matched = passages.takesPart(r, false);
            };
            return hits;
        }
        if (!engine.filename_index_enabled) return error.FilenameIndexUnavailable;
        const decoded = engine.filename_decoded orelse if (engine.folder) |folder| try folder.filenameDecoded() else return error.FilenameIndexUnavailable;
        // S5-T2: `both` merges the title part per file (ruling 3).
        var titled_options = options;
        if (field == .both and titled_options.title == null) if (engine.folder) |folder| {
            titled_options.title = try folder.titleField();
        };
        // S5-T3: one scan per triggering term, shared by the body scoring
        // and the title part; the filename channel is never expanded.
        if (field == .both) {
            // S6-T91: the groups' in-scope answers, kept for this call, so
            // that the unmatched-word check does not read those lists again.
            var answers: postings.ScopeAnswers = .empty;
            defer answers.deinit(allocator);
            const known: ?*postings.ScopeAnswers = if (trace != null and engine.lexical_index.dictionary != null) &answers else null;
            const groups = try engine.groupsKnowing(allocator, query_text, titled_options, trace, known);
            defer if (groups) |g| g.deinit(allocator);
            if (groups) |*g| titled_options.fuzzy_groups = g;
            return filename_field.queryDecodedTraced(allocator, engine.documents, engine.lexical_index, decoded, engine.analyzer_id, query_text, field, titled_options, trace, known);
        }
        return filename_field.queryDecodedTraced(allocator, engine.documents, engine.lexical_index, decoded, engine.analyzer_id, query_text, field, titled_options, trace, null);
    }

    /// S6-T27 (CAP-26): the `also_in` of each of `results`, a ranking
    /// `queryTraced` made with `query_vector` and `options`: the chunks in
    /// scope that hold the same passage (`passages.findCopies`), owned by
    /// `allocator` (an arena: the lists are not freed one by one). Empty
    /// unless `options.collapse` is `exact`. They are held beside the
    /// results, not in them, so a query without `collapse` carries nothing.
    pub fn resultCopies(engine: Engine, allocator: std.mem.Allocator, results: []const hybrid.Result, query_vector: []const f32, options: hybrid.SearchOptions) ![]passages.Copies {
        if (options.collapse != .exact) return &.{};
        const with_vector = options.retrieval_mode != .lexical and query_vector.len != 0;
        const chunks = try allocator.alloc(usize, results.len);
        defer allocator.free(chunks);
        const takes_part = try allocator.alloc(bool, results.len);
        defer allocator.free(takes_part);
        for (results, chunks, takes_part) |r, *chunk, *part| {
            chunk.* = r.document_index;
            part.* = passages.takesPart(r, with_vector);
        }
        return passages.findCopies(allocator, engine.documents, engine.roots, options, chunks, takes_part);
    }

    /// `resultCopies` for `queryFieldsTraced`'s hits. Empty under
    /// `filename`, where `collapse` has no effect (ruling R1).
    pub fn hitCopies(engine: Engine, allocator: std.mem.Allocator, hits: []const filename_field.Hit, field: filename_field.Field, options: hybrid.SearchOptions) ![]passages.Copies {
        if (options.collapse != .exact or field == .filename) return &.{};
        const chunks = try allocator.alloc(usize, hits.len);
        defer allocator.free(chunks);
        const takes_part = try allocator.alloc(bool, hits.len);
        defer allocator.free(takes_part);
        for (hits, chunks, takes_part) |hit, *chunk, *part| {
            chunk.* = hit.document_index;
            part.* = hit.text_matched;
        }
        return passages.findCopies(allocator, engine.documents, engine.roots, options, chunks, takes_part);
    }

    /// S6-T27 (CAP-26): a `content` query with `collapse = exact`, for the
    /// callers that read that field (`queryTraced` does not: it is the
    /// ranking without it, untouched, so a query with `collapse = none`
    /// costs what it did; `per_file` has no effect under `content`). The
    /// ranking is `queryTraced`'s, at a depth that starts at the request's
    /// `candidate_k`; the results are walked in rank order and a result whose
    /// passage equals one already kept is left out (`passages.collapseInto`;
    /// a result found by its title alone takes no part, ruling R1).
    /// When one channel ranks (`lexical` mode, or no query vector), and
    /// fewer than `top_k` are kept and the ranking was cut, the depth
    /// doubles and the query runs again (a deeper depth keeps the order of
    /// the first results: one channel, a bounded top under a strict total
    /// order), until `top_k` are kept or the matched chunks run out; `trace`
    /// is filled by the first run only. With two channels (`hybrid` with a
    /// query vector) a deeper depth would reorder the fusion, so the walk
    /// stays within the request's `candidate_k` per channel and may keep
    /// fewer than `top_k`. The kept results' copies are `resultCopies`.
    pub fn queryCollapsed(
        engine: Engine,
        allocator: std.mem.Allocator,
        query_text: []const u8,
        query_vector: []const f32,
        result_output: []hybrid.Result,
        options: hybrid.SearchOptions,
        trace: ?*hybrid.Trace,
    ) ![]hybrid.Result {
        // `queryTraced`, through a pointer the optimiser does not follow. With
        // Zig 0.16.0, ReleaseFast, the compiler has at least two forms of
        // `queryTraced`'s code, and an edit near it can choose the slower one
        // for a query without `collapse`: a second direct call did (`content`
        // 3.5 to 10 % longer), and so did one unreachable line added to
        // `queryTraced` itself, in a build without this function. The pointer
        // is one edit that chose the faster form in this build, not a cure
        // (docs/tasks/S6-T27.md, the Test of 23 Dec 2026, finding 1). Time the
        // shipped library after any edit here.
        var ranking: *const @TypeOf(Engine.queryTraced) = &Engine.queryTraced;
        std.mem.doNotOptimizeAway(&ranking);
        const count = engine.documents.len;
        const want = @min(options.top_k, result_output.len);
        var inner = options;
        inner.collapse = .none;
        var depth = @min(@max(options.candidate_k, options.top_k), count);
        // One channel ranks (lexical mode, or hybrid with no query vector):
        // a deeper depth keeps the order of the first results.
        const one_channel = options.retrieval_mode == .lexical or query_vector.len == 0;
        // With a query vector a kept result may be the vector's alone; it
        // takes part (`passages.takesPart`).
        const with_vector = !one_channel;
        var round_trace = trace;
        var kept: usize = 0;
        while (true) {
            inner.candidate_k = @max(depth, 1);
            inner.top_k = @max(if (one_channel) depth else @min(2 * depth, count), 1);
            const buffer = try allocator.alloc(hybrid.Result, inner.top_k);
            defer allocator.free(buffer);
            const ranked = try ranking(engine, allocator, query_text, query_vector, buffer, inner, round_trace);
            round_trace = null;
            kept = try passages.collapseInto(allocator, engine.documents, ranked, result_output[0..want], with_vector);
            if (kept >= want or !one_channel or ranked.len < inner.top_k or depth >= count) break;
            depth = @min(2 * depth, count);
        }
        return result_output[0..kept];
    }

    pub fn query(
        engine: Engine,
        query_text: []const u8,
        query_vector: []const f32,
        lexical_score_output: []f32,
        result_output: []hybrid.Result,
        options: hybrid.SearchOptions,
    ) ![]hybrid.Result {
        const lexical_scores = try postings.scoreQuery(engine.lexical_index, query_text, lexical_score_output, options.bm25);
        return hybrid.searchWithLexicalScores(query_vector, engine.documents, lexical_scores, result_output, options);
    }

    /// Like `query`, but dispatches tokenization by `engine.analyzer_id`
    /// instead of assuming `analysis.zig`'s ASCII tokenizer (S1-T1,
    /// `searchd index`/`query`/`evidence`/`serve` on natively-indexed
    /// folders). `analyzer-v1`-labeled snapshots (native ASCII, lowercased
    /// at index time) and legacy `ascii-alnum-v1`/`ascii-v1` snapshots both
    /// still match case-insensitively (the dictionary lookup case-folds),
    /// so only `analyzer-v2` needs a different tokenizer here.
    ///
    /// S2-T3: ranks only the chunks the query matched (and, in hybrid and
    /// vector modes, a bounded semantic top-`candidate_k`) instead of sorting
    /// the corpus. Nothing here is sized by the corpus: `allocator` supplies
    /// the query's resolved terms, its tokens (`analyzer-v2`: NFC + Unicode
    /// tokenization, which allocates) and the rank selection, all released
    /// before returning; callers on a one-shot CLI path or a per-request
    /// arena may pass any allocator. `result_output` only has to hold
    /// `min(top_k, documents)` results. The output is byte-identical to the
    /// dense `query` path (`hybrid.searchWithLexicalScores`), which stays as
    /// the reference.
    pub fn queryTokenized(
        engine: Engine,
        allocator: std.mem.Allocator,
        query_text: []const u8,
        query_vector: []const f32,
        result_output: []hybrid.Result,
        options: hybrid.SearchOptions,
    ) ![]hybrid.Result {
        return engine.queryTraced(allocator, query_text, query_vector, result_output, options, null);
    }

    /// `queryTokenized` that also fills `trace` (S2-T4). With `trace == null`
    /// it is exactly `queryTokenized`: no extra allocation, no clock read.
    /// Query terms are looked up in the dictionary only when the retrieval mode
    /// uses them (not in `vector` mode); `trace.allocator` owns what the trace
    /// records. `options.collapse` is not read here (`queryCollapsed` reads
    /// it), nor `per_file` (no effect under `content`).
    pub fn queryTraced(
        engine: Engine,
        allocator: std.mem.Allocator,
        query_text: []const u8,
        query_vector: []const f32,
        result_output: []hybrid.Result,
        options: hybrid.SearchOptions,
        trace: ?*hybrid.Trace,
    ) ![]hybrid.Result {
        // S2-T11: the last door. Every entry point validates first (so it can
        // say so in its own words); this is the one that cannot be forgotten.
        try Engine.validateQueryText(query_text);
        const lookup = options.retrieval_mode != .vector;
        if (trace) |t| {
            t.scope_documents = engine.documents;
            t.scope_prefix = options.path_prefix;
            t.scope_labels = options.principal_labels;
            t.scope_roots = options.visible_roots;
        }
        const tokenize_start = hybrid.Trace.stamp(trace);
        // S5-T3: the analyzer-v2 tokens stay until the fuzzy-v1 trigger has
        // read them (the other analyzers are not expanded).
        var v2_tokens: ?[][]const u8 = null;
        defer if (v2_tokens) |tokens| {
            for (tokens) |token| allocator.free(token);
            allocator.free(tokens);
        };
        const terms = if (!std.mem.eql(u8, engine.analyzer_id, analyzer_v2.analyzer_id))
            try postings.resolveQueryTraced(allocator, engine.lexical_index, query_text, trace, lookup)
        else terms: {
            v2_tokens = try analyzer_v2.tokenize(allocator, query_text);
            break :terms try lexical_build.resolveTokensTraced(allocator, engine.lexical_index, v2_tokens.?, trace, lookup);
        };
        defer allocator.free(terms);
        if (trace) |t| {
            if (t.profile) t.tokenize_ns = hybrid.Trace.stamp(trace) - tokenize_start;
        }
        const cursors = try allocator.alloc(usize, terms.len);
        defer allocator.free(cursors);
        const rarities = try allocator.alloc(f32, terms.len);
        defer allocator.free(rarities);
        var visible_collection: ?scoring.CollectionStatistics = null;
        var visible_frequencies: ?[]const u32 = null;
        // S3-T3 (implementation section 7): when the scope (roots, labels)
        // hides a document, BM25's count, average length and document
        // frequencies are the visible scope's. A path prefix narrows the
        // candidates but not the statistics: it is a search constraint, not
        // authorization.
        var frequencies: []u32 = &.{};
        defer allocator.free(frequencies);
        var view: ?scope.View = null;
        defer if (view) |*v| v.deinit(allocator);
        if (lookup) {
            if (try scope.visibleCollection(allocator, engine.lexical_index, engine.documents, engine.statistics, engine.labeled_documents, options.visible_roots, options.principal_labels)) |found| {
                view = found;
                frequencies = try allocator.alloc(u32, terms.len);
                for (terms, frequencies) |entry, *frequency| frequency.* = try scope.documentFrequency(allocator, found, engine.lexical_index, engine.documents, entry);
                visible_collection = found.collection;
                visible_frequencies = frequencies;
            }
        }
        var scorer = postings.SparseScorer.init(engine.lexical_index, terms, cursors, rarities, options.bm25, visible_collection, visible_frequencies);
        // S5-T3 (fuzzy-v1): a term no chunk in scope and no visible title
        // holds is also searched as its nearest spellings. With no group the
        // query keeps today's scorer and options.
        var groups: ?fuzzy.Groups = null;
        defer if (groups) |g| g.deinit(allocator);
        var grouped: ?fuzzy.ScorerTerms = null;
        defer if (grouped) |g| g.deinit(allocator);
        var grouped_cursors: []usize = &.{};
        defer allocator.free(grouped_cursors);
        var grouped_rarities: []f32 = &.{};
        defer allocator.free(grouped_rarities);
        var scored_options = options;
        // S5-T4 (fold-groups-v1): first, a term is also searched as the
        // in-scope words that share its key; fuzzy-v1 then runs on the terms
        // without such a group. A grouped term scores as its group alone, so
        // its plain entry leaves the scorer's terms.
        var plain_terms: []postings.TermEntry = &.{};
        defer allocator.free(plain_terms);
        var plain_frequencies: []u32 = &.{};
        defer allocator.free(plain_frequencies);
        if (lookup and (options.fuzzy or options.fold)) if (v2_tokens) |tokens| {
            const computed = try engine.computeGroups(allocator, .{ .allocator = allocator, .index = engine.lexical_index, .documents = engine.documents, .title = options.title, .view = view, .options = options }, tokens, options);
            if (trace) |t| {
                if (computed.folded) |g| try noteGrouped(t, g);
                if (computed.expanded) |g| try noteExpanded(t, g);
            }
            // The fold groups come first in the merged list (`fold.merge`
            // frees the two lists it was given).
            const folded_len = if (computed.folded) |folded| folded.items.len else 0;
            groups = try fold.merge(allocator, computed.folded, computed.expanded);
            if (groups) |*found| {
                const folded = fuzzy.Groups{ .items = found.items[0..folded_len] };
                plain_terms = try allocator.alloc(postings.TermEntry, terms.len);
                plain_frequencies = try allocator.alloc(u32, terms.len);
                var kept: usize = 0;
                for (terms, 0..) |entry, i| {
                    if (folded.of(entry.term) != null) continue;
                    plain_terms[kept] = entry;
                    if (visible_frequencies != null) plain_frequencies[kept] = frequencies[i];
                    kept += 1;
                }
                grouped = try fuzzy.scorerTerms(allocator, plain_terms[0..kept], if (visible_frequencies != null) plain_frequencies[0..kept] else null, found.*);
                grouped_cursors = try allocator.alloc(usize, grouped.?.terms.len);
                grouped_rarities = try allocator.alloc(f32, grouped.?.terms.len);
                scorer = postings.SparseScorer.init(engine.lexical_index, grouped.?.terms, grouped_cursors, grouped_rarities, options.bm25, visible_collection, grouped.?.frequencies);
                scorer.grouping = grouped.?.grouping();
                scored_options.fuzzy_groups = found;
            }
        };
        // S6-T48: an encoded dictionary's lists for the terms the scorer
        // reads (the plain terms, or the groups' members with them), held
        // until the query ends.
        var gathered: ?postings.Gathered = null;
        defer if (gathered) |*g| g.deinit();
        if (engine.lexical_index.dictionary != null) {
            gathered = try postings.Gathered.init(allocator, engine.lexical_index, scorer.terms);
            scorer.lists = gathered.?.lists;
        }
        // S5-T2 (ruling 3): with the opened generation's title field, the
        // title part joins the lexical channel before it is ranked or cut.
        if (lookup) if (options.title) |field| {
            if (try title_field.scoreQuery(allocator, field, engine.documents, query_text, scored_options)) |parts| {
                defer parts.deinit(allocator);
                var titled = try title_field.Titled(postings.SparseScorer).init(allocator, &scorer, field, parts, engine.documents, options);
                defer titled.deinit(allocator);
                const results = try hybrid.searchSparseTraced(title_field.Titled(postings.SparseScorer), allocator, &titled, query_vector, engine.documents, result_output, options, trace);
                for (results) |*result| {
                    result.title_score = titled.titleOf(result.document_index);
                    // S6-T94: whether the body matched, for `passages.takesPart`.
                    // A sum above the title part shows it; the body scorer is
                    // asked only where the sum does not.
                    if (result.title_score) |part| result.body_matched = result.lexical_score > part or scorer.scoreOf(result.document_index) > 0;
                }
                return results;
            }
        };
        return hybrid.searchSparseTraced(postings.SparseScorer, allocator, &scorer, query_vector, engine.documents, result_output, options, trace);
    }

    /// S5-T4: a query's groups before they merge: the fold groups (when
    /// `options.fold`; fold-groups-v2 since S5-T5, the key-mates and R's verb
    /// forms), then fuzzy-v1's on the tokens without one (when
    /// `options.fuzzy`). Both are owned by `allocator`.
    const ComputedGroups = struct { folded: ?fuzzy.Groups = null, expanded: ?fuzzy.Groups = null };

    fn computeGroups(engine: Engine, allocator: std.mem.Allocator, context: fuzzy.Context, tokens: []const []const u8, options: hybrid.SearchOptions) !ComputedGroups {
        var out = ComputedGroups{};
        errdefer if (out.folded) |g| g.deinit(allocator);
        if (options.fold) {
            if (engine.folder) |folder| {
                // The map is the generation's, over every body term and the
                // folder's title field; the scope is applied by
                // `fold.compute`, member by member.
                const field = try folder.titleField();
                const map = try folder.keyMap(engine.lexical_index, field);
                out.folded = try fold.compute(allocator, context, map, tokens);
            } else {
                var map = try fold.KeyMap.deriveIndexed(allocator, allocator, engine.lexical_index, options.title);
                defer map.deinit(allocator);
                out.folded = try fold.compute(allocator, context, &map, tokens);
            }
        }
        if (options.fuzzy) {
            const rest = try fold.ungrouped(allocator, tokens, out.folded);
            defer allocator.free(rest);
            out.expanded = try fuzzy.compute(allocator, context, rest);
        }
        return out;
    }

    /// S5-T4: record each fold group in `trace` (copied into
    /// `trace.allocator`) for its `query_term_grouped` warning, the term
    /// itself left out of the members.
    fn noteGrouped(trace: *hybrid.Trace, groups: fuzzy.Groups) !void {
        for (groups.items) |group| {
            var members = std.ArrayList([]const u8).empty;
            for (group.members) |member| {
                if (std.mem.eql(u8, member.term, group.typed)) continue;
                try members.append(trace.allocator, try trace.allocator.dupe(u8, member.term));
            }
            try trace.grouped.append(trace.allocator, .{ .term = try trace.allocator.dupe(u8, group.typed), .members = try members.toOwnedSlice(trace.allocator) });
        }
    }

    /// S5-T3: record each group in `trace` (copied into `trace.allocator`)
    /// for its `query_term_expanded` warning.
    fn noteExpanded(trace: *hybrid.Trace, groups: fuzzy.Groups) !void {
        for (groups.items) |group| {
            const expansions = try trace.allocator.alloc([]const u8, group.members.len);
            for (group.members, expansions) |member, *slot| slot.* = try trace.allocator.dupe(u8, member.term);
            try trace.expanded.append(trace.allocator, .{ .term = try trace.allocator.dupe(u8, group.typed), .expansions = expansions });
        }
    }

    /// S5-T3: the fuzzy-v1 groups of a `both` query (the body scoring and
    /// the title part share them), or null. Statistics as `queryTraced`
    /// takes them: roots and labels narrow the key df, a prefix does not.
    /// S6-T5: with a `trace`, each fold group and each fuzzy-v1 group is
    /// noted in it before they merge, as `queryTraced` notes them.
    pub fn bothGroups(engine: Engine, allocator: std.mem.Allocator, query_text: []const u8, options: hybrid.SearchOptions, trace: ?*hybrid.Trace) !?fuzzy.Groups {
        return engine.groupsKnowing(allocator, query_text, options, trace, null);
    }

    /// `bothGroups` whose in-scope checks keep their answers in `known`
    /// (S6-T91, `fuzzy.Context.known`).
    fn groupsKnowing(engine: Engine, allocator: std.mem.Allocator, query_text: []const u8, options: hybrid.SearchOptions, trace: ?*hybrid.Trace, known: ?*postings.ScopeAnswers) !?fuzzy.Groups {
        if (!(options.fuzzy or options.fold) or options.retrieval_mode == .vector) return null;
        if (!std.mem.eql(u8, engine.analyzer_id, analyzer_v2.analyzer_id)) return null;
        const tokens = try analyzer_v2.tokenize(allocator, query_text);
        defer {
            for (tokens) |token| allocator.free(token);
            allocator.free(tokens);
        }
        var view = try scope.visibleCollection(allocator, engine.lexical_index, engine.documents, engine.statistics, engine.labeled_documents, options.visible_roots, options.principal_labels);
        defer if (view) |*v| v.deinit(allocator);
        const computed = try engine.computeGroups(allocator, .{ .allocator = allocator, .index = engine.lexical_index, .documents = engine.documents, .title = options.title, .view = view, .options = options, .known = known }, tokens, options);
        if (trace) |t| {
            if (computed.folded) |g| try noteGrouped(t, g);
            if (computed.expanded) |g| try noteExpanded(t, g);
        }
        return fold.merge(allocator, computed.folded, computed.expanded);
    }

    /// S5-T4: whether fold-groups-v1 applies to a `field` query with
    /// `options` (`retrieval.fold_policy_id`): `content` and `both` with a
    /// lexical channel on an analyzer-v2 snapshot.
    pub fn foldApplies(engine: Engine, field: filename_field.Field, options: hybrid.SearchOptions) bool {
        if (field == .filename or options.retrieval_mode == .vector or !options.fold) return false;
        return std.mem.eql(u8, engine.analyzer_id, analyzer_v2.analyzer_id);
    }

    /// S5-T3: whether `fuzzy-v1` applies to a `field` query with `options`
    /// (`retrieval.fuzzy_policy_id`): `content` and `both` with a lexical
    /// channel on an analyzer-v2 snapshot.
    pub fn fuzzyApplies(engine: Engine, field: filename_field.Field, options: hybrid.SearchOptions) bool {
        if (field == .filename or options.retrieval_mode == .vector or !options.fuzzy) return false;
        return std.mem.eql(u8, engine.analyzer_id, analyzer_v2.analyzer_id);
    }

    /// `query_text` must be valid UTF-8, for every analyzer and retrieval mode
    /// (S2-T11). An invalid byte string is an input error, never analysed.
    pub fn validateQueryText(query_text: []const u8) error{InvalidQueryText}!void {
        if (!std.unicode.utf8ValidateSlice(query_text)) return error.InvalidQueryText;
    }

    pub fn evidence(engine: Engine, result: hybrid.Result) Evidence {
        std.debug.assert(result.document_index < engine.documents.len);
        const document = engine.documents[result.document_index];
        std.debug.assert(std.mem.eql(u8, document.id, result.document_id));
        return .{
            .chunk_id = document.id,
            .path = document.path,
            .start_line = document.start_line,
            .end_line = document.end_line,
            .content = document.text,
            .fused_score = result.fused_score,
            .lexical_score = result.lexical_score,
            .semantic_score = result.semantic_score,
            .lexical_rank = result.lexical_rank,
            .semantic_rank = result.semantic_rank,
            .title_score = result.title_score,
        };
    }
};

/// S6-T18: a one-shot lexical query over an opened generation, ranked with
/// its title field (`title-field-v1`): what `searchd query`, `evidence` and
/// `search` answer under `content` (S5-T2 ruling 3). The best `top_k` chunks
/// for `query_text` (`Engine.queryTokenized`, lexical mode, every chunk a
/// candidate), each with its title part.
///
/// The title field: an engine opened with a folder (a scoped open) already
/// holds one, `scope.Folder.titleField`, and the query ranks with it; it is
/// derived and kept by the folder as for any other query, nothing derived
/// here. Otherwise (an eager or detached open, which keeps no title field)
/// it is derived from the engine's documents and roots for this one query.
///
/// Memory: everything is allocated from `allocator`, which should be an
/// arena released by the caller: a result buffer of one slot per chunk, the
/// derived title field's block (not freed here: an arena takes it back), and
/// the query's working memory, which the query releases. The returned slice
/// points into that buffer, and its paths and ids into the engine's
/// documents.
///
/// Errors (the set Zig infers, the same as `Engine.queryTokenized`'s):
/// `OutOfMemory`; `InvalidQueryText` (not valid UTF-8); `InvalidUtf8` and
/// `IndexTooLarge` from the derive (and the ranking); and the ranking's
/// `WorkspaceTooSmall`, `VectorDimensionMismatch` and
/// `LexicalScoreCountMismatch`.
pub fn queryOneShot(engine: Engine, allocator: std.mem.Allocator, query_text: []const u8, top_k: usize) ![]hybrid.Result {
    return queryOneShotTraced(engine, allocator, query_text, top_k, null);
}

/// `queryOneShot` that also fills `trace` (S6-T26: `searchd query` and
/// `evidence` under `content` report the warnings `ss_query` gives for the
/// same lexical request). With `trace == null` it is exactly `queryOneShot`.
pub fn queryOneShotTraced(engine: Engine, allocator: std.mem.Allocator, query_text: []const u8, top_k: usize, trace: ?*hybrid.Trace) ![]hybrid.Result {
    const result_output = try allocator.alloc(hybrid.Result, engine.documents.len);
    var derived: title_field.Derived = undefined;
    const title: *const title_field.Field = if (engine.folder) |folder| try folder.titleField() else title: {
        derived = try title_field.derive(allocator, allocator, engine.documents, engine.roots);
        break :title &derived.field;
    };
    const options = hybrid.SearchOptions{ .top_k = top_k, .candidate_k = @max(top_k, engine.documents.len), .retrieval_mode = .lexical, .title = title };
    return engine.queryTraced(allocator, query_text, &.{}, result_output, options, trace);
}

/// S6-T27: `queryOneShotTraced` with `collapse` (`Engine.queryCollapsed`;
/// every chunk is already a candidate, so the walk runs once). With
/// `collapse = .none` it is exactly `queryOneShotTraced`.
pub fn queryOneShotCollapsed(engine: Engine, allocator: std.mem.Allocator, query_text: []const u8, top_k: usize, collapse: passages.Collapse, trace: ?*hybrid.Trace) ![]hybrid.Result {
    const result_output = try allocator.alloc(hybrid.Result, engine.documents.len);
    var derived: title_field.Derived = undefined;
    const title: *const title_field.Field = if (engine.folder) |folder| try folder.titleField() else title: {
        derived = try title_field.derive(allocator, allocator, engine.documents, engine.roots);
        break :title &derived.field;
    };
    const options = hybrid.SearchOptions{ .top_k = top_k, .candidate_k = @max(top_k, engine.documents.len), .retrieval_mode = .lexical, .title = title, .collapse = collapse };
    if (collapse == .exact) return engine.queryCollapsed(allocator, query_text, &.{}, result_output, options, trace);
    return engine.queryTraced(allocator, query_text, &.{}, result_output, options, trace);
}

test "published snapshot opens and returns cited hybrid evidence" {
    const documents = [_]hybrid.Document{
        .{ .id = "both", .text = "hybrid retrieval combines ranks", .vector = &.{ 0.8, 0.2 }, .path = "guides/hybrid.md", .start_line = 1, .end_line = 6 },
        .{ .id = "lexical", .text = "hybrid hybrid exact", .vector = &.{ 0, 1 }, .path = "guides/lexical.md", .start_line = 10, .end_line = 12 },
        .{ .id = "semantic", .text = "meaning based result", .vector = &.{ 1, 0 }, .path = "guides/semantic.md", .start_line = 20, .end_line = 22 },
    };
    var document_encoded_storage: [1024]u8 = undefined;
    const documents_encoded = try segment.encode(&documents, &document_encoded_storage);
    var source_terms: [24]postings.TermEntry = undefined;
    var source_postings: [32]postings.Posting = undefined;
    var source_lengths: [documents.len]u32 = undefined;
    var fills: [24]usize = undefined;
    const source_index = try postings.build(&documents, &source_terms, &source_postings, &source_lengths, &fills);
    var lexical_encoded_storage: [2048]u8 = undefined;
    const lexical_encoded = try lexical_segment.encode(source_index, &lexical_encoded_storage);
    const metadata = try manifest.create(
        1,
        "ascii-alnum-v1",
        "manual-test-vectors-v1",
        "documents-1.hybseg",
        "lexical-1.hyblex",
        documents_encoded,
        lexical_encoded,
    );
    var manifest_encoded_storage: [512]u8 = undefined;
    const manifest_encoded = try manifest.encode(metadata, &manifest_encoded_storage);

    var tmp = std.testing.tmpDir(.{});
    defer tmp.cleanup();
    const io = std.testing.io;
    try publication.publish(tmp.dir, io, manifest_encoded, documents_encoded, lexical_encoded);
    var manifest_read: [512]u8 = undefined;
    var documents_read: [1024]u8 = undefined;
    var lexical_read: [2048]u8 = undefined;
    const snapshot = try publication.loadCurrent(tmp.dir, io, &manifest_read, &documents_read, &lexical_read);

    var decoded_documents: [documents.len]hybrid.Document = undefined;
    var vectors: [documents.len * 2]f32 = undefined;
    var terms: [24]postings.TermEntry = undefined;
    var posting_storage: [32]postings.Posting = undefined;
    var lengths: [documents.len]u32 = undefined;
    const opened = try Engine.open(snapshot, &decoded_documents, &vectors, &terms, &posting_storage, &lengths);
    var score_storage: [documents.len]f32 = undefined;
    var result_storage: [documents.len]hybrid.Result = undefined;
    const results = try opened.query("hybrid", &.{ 1, 0 }, &score_storage, &result_storage, .{});
    const evidence = opened.evidence(results[0]);

    try std.testing.expectEqual(@as(u64, 1), opened.generation);
    try std.testing.expectEqualStrings("both", evidence.chunk_id);
    try std.testing.expectEqualStrings("guides/hybrid.md", evidence.path);
    try std.testing.expectEqual(@as(u32, 1), evidence.start_line);
    try std.testing.expectEqual(@as(u32, 6), evidence.end_line);
    try std.testing.expectEqualStrings("hybrid retrieval combines ranks", evidence.content);
    try std.testing.expect(evidence.lexical_rank != null);
    try std.testing.expect(evidence.semantic_rank != null);
}

test "engine query exposes caller capacity errors" {
    const empty = Engine{
        .generation = 1,
        .analyzer_id = "ascii-v1",
        .embedding_model_id = "none",
        .vector_dimensions = 0,
        .documents = &.{},
        .lexical_index = .{
            .terms = &.{},
            .postings = &.{},
            .document_lengths = &.{},
            .average_document_length = 0,
        },
    };
    var no_scores: [0]f32 = .{};
    var no_results: [0]hybrid.Result = .{};
    const results = try empty.query("anything", &.{}, &no_scores, &no_results, .{});
    try std.testing.expectEqual(@as(usize, 0), results.len);
}
