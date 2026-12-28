const engine_module = @import("core").api.engine;
const find_module = @import("core").api.find;
const scoring = @import("core").api.scoring;
const hybrid = @import("core").api.hybrid;
const postings = @import("core").api.postings;
const scan_module = @import("core").api.scan;
const scope = @import("core").api.scope;
const source_section = @import("core").api.source;
const profile = @import("core").api.profile;
const profile_section = @import("core").api.profile_section;
const std = @import("std");

pub const Chunk = struct {
    chunk_id: []const u8,
    path: []const u8,
    start_line: u32,
    end_line: u32,
    content: []const u8,
};

pub const Source = struct {
    path: []const u8,
    chunks: usize,
};

pub const Status = struct {
    ready: bool,
    generation: u64,
    analyzer_id: []const u8,
    embedding_model_id: []const u8,
    vector_dimensions: usize,
    documents: usize,
    terms: usize,
    postings: usize,
};

pub const ServiceError = error{
    EvidenceCapacityTooSmall,
    SourceCapacityTooSmall,
};

/// S3-T3: `index_status` over a request's visible scope (implementation
/// section 8): counts of visible documents, terms, postings and files only,
/// the visible roots, pending files, chunkers and whether visible files have
/// retained source. A hidden file, term or root is indistinguishable from an
/// absent one.
pub const ScopedStatus = struct {
    ready: bool,
    generation: u64,
    analyzer_id: []const u8,
    embedding_model_id: []const u8,
    vector_dimensions: usize,
    documents: usize,
    terms: usize,
    postings: usize,
    files: usize,
    pending: usize,
    /// A visible file was given but not indexed in full (`meta.skipped`).
    truncated: bool,
    roots: []const RootStatus,
    pending_paths: []const FileRef,
    has_source: bool,
    has_positions: bool,
    chunkers: []const []const u8,
    /// S4-T1 (contract 2.1.0): the source section's state without loading
    /// it: `absent`, `unverified` (bound, not read yet), `verified` or
    /// `unavailable` (lost or damaged).
    source: []const u8 = "absent",
};

pub const RootStatus = struct {
    root_id: []const u8,
    label: []const u8,
    kind: []const u8,
    files: usize,
    documents: usize,
    pending: usize,
};

pub const FileRef = struct { root_id: []const u8, path: []const u8 };

/// S3-T3: one visible file (implementation section 8, `list_files`).
pub const FileListing = struct {
    root_id: []const u8,
    path: []const u8,
    status: []const u8,
    chunks: usize,
    chunker: ?[]const u8,
};

pub const ScopeError = error{ NoFolder, OutOfMemory };

/// S6-T27: each evidence record's `also_in`, from the copies held beside the
/// results (`Engine.resultCopies`).
fn setCopies(engine: engine_module.Engine, allocator: std.mem.Allocator, results: []const hybrid.Result, query_vector: []const f32, options: hybrid.SearchOptions, evidence_output: []engine_module.Evidence) !void {
    for (try engine.resultCopies(allocator, results, query_vector, options), evidence_output) |copies, *evidence| evidence.also_in = copies;
}

pub const Service = struct {
    engine: engine_module.Engine,
    /// S3-T3: the generation's roots, pending files, statistics and source
    /// section (`snapshot_open.openScoped`). The scoped operations need it;
    /// the unscoped ones above (RPC and C ABI until S3-T4) do not.
    folder: ?*const scope.Folder = null,

    pub fn searchKnowledge(
        service: Service,
        allocator: std.mem.Allocator,
        query_text: []const u8,
        query_vector: []const f32,
        options: hybrid.SearchOptions,
        result_output: []hybrid.Result,
        evidence_output: []engine_module.Evidence,
    ) ![]engine_module.Evidence {
        return service.searchKnowledgeTraced(allocator, query_text, query_vector, options, result_output, evidence_output, null);
    }

    /// `searchKnowledge` that also fills `trace` (S2-T4).
    /// S5-T2: whether `searchKnowledge` in `mode` ranks with the title
    /// field: a service with a folder derives it for every mode with a
    /// lexical channel (`retrieval.title_policy_id` in the result).
    pub fn titled(service: Service, mode: hybrid.RetrievalMode) bool {
        return service.folder != null and mode != .vector;
    }

    pub fn searchKnowledgeTraced(
        service: Service,
        allocator: std.mem.Allocator,
        query_text: []const u8,
        query_vector: []const f32,
        options: hybrid.SearchOptions,
        result_output: []hybrid.Result,
        evidence_output: []engine_module.Evidence,
        trace: ?*hybrid.Trace,
    ) ![]engine_module.Evidence {
        // S4-T1: the statistics groups load at the first scored query that
        // can hide a document (a root mask, or labelled records); without
        // them a scoped query would count its scope exactly, with equal
        // scores.
        var engine = service.engine;
        var titled_options = options;
        if (service.folder) |folder| {
            // S6-T78: a request that hides nothing uses no statistics table,
            // so none is built for it.
            if (engine.statistics == null and !engine.lexical_index.laterWalkRefuses() and folder.hidesNothing(options.visible_roots, options.principal_labels)) {
                engine.labeled_documents = false;
            } else if (engine.statistics == null and (options.visible_roots != null or (engine.labeled_documents orelse true))) {
                // S6-T79: nor for a request that sees no passage, which has no
                // statistic to read.
                if (engine.lexical_index.laterWalkRefuses() or !folder.seesNoPassage(options.principal_labels))
                    engine.statistics = try folder.scoredStatistics();
            }
            // S5-T2 (ruling 3): every scoped entry point ranks with the
            // generation's title field, derived at its first lexical query.
            if (titled_options.title == null and options.retrieval_mode != .vector)
                titled_options.title = try folder.titleField();
        }
        // S6-T27: `collapse = exact` is its own walk over the same ranking.
        const results = if (options.collapse == .exact)
            try engine.queryCollapsed(allocator, query_text, query_vector, result_output, titled_options, trace)
        else try engine.queryTraced(
            allocator,
            query_text,
            query_vector,
            result_output,
            titled_options,
            trace,
        );
        if (evidence_output.len < results.len) return error.EvidenceCapacityTooSmall;
        for (results, evidence_output[0..results.len]) |result, *evidence| {
            evidence.* = service.engine.evidence(result);
        }
        // S6-T27: the copies are held beside the results.
        if (options.collapse == .exact) try @call(.never_inline, setCopies, .{ service.engine, allocator, results, query_vector, options, evidence_output[0..results.len] });
        return evidence_output[0..results.len];
    }

    pub fn readChunk(
        service: Service,
        chunk_id: []const u8,
        path_prefix: ?[]const u8,
        principal_labels: []const []const u8,
    ) ?Chunk {
        for (service.engine.documents) |document| {
            if (!std.mem.eql(u8, document.id, chunk_id)) continue;
            if (path_prefix) |prefix| {
                if (!std.mem.startsWith(u8, document.path, prefix)) return null;
            }
            if (!hybrid.isAuthorized(document.required_labels, principal_labels)) return null;
            return .{
                .chunk_id = document.id,
                .path = document.path,
                .start_line = document.start_line,
                .end_line = document.end_line,
                .content = document.text,
            };
        }
        return null;
    }

    pub fn listSources(
        service: Service,
        path_prefix: ?[]const u8,
        principal_labels: []const []const u8,
        source_output: []Source,
    ) ServiceError![]Source {
        var count: usize = 0;
        for (service.engine.documents) |document| {
            if (document.path.len == 0) continue;
            if (path_prefix) |prefix| {
                if (!std.mem.startsWith(u8, document.path, prefix)) continue;
            }
            if (!hybrid.isAuthorized(document.required_labels, principal_labels)) continue;
            var existing: ?usize = null;
            for (source_output[0..count], 0..) |source, index| {
                if (std.mem.eql(u8, source.path, document.path)) {
                    existing = index;
                    break;
                }
            }
            if (existing) |index| {
                source_output[index].chunks += 1;
            } else {
                if (count >= source_output.len) return error.SourceCapacityTooSmall;
                source_output[count] = .{ .path = document.path, .chunks = 1 };
                count += 1;
            }
        }
        sortSources(source_output[0..count]);
        return source_output[0..count];
    }

    pub fn indexStatus(service: Service) Status {
        return .{
            .ready = true,
            .generation = service.engine.generation,
            .analyzer_id = service.engine.analyzer_id,
            .embedding_model_id = service.engine.embedding_model_id,
            .vector_dimensions = service.engine.vector_dimensions,
            .documents = service.engine.documents.len,
            .terms = service.engine.lexical_index.termCount(),
            .postings = service.engine.lexical_index.postingCount(),
        };
    }
};

// ------------------------------------------------------------ S3-T3 scope ---

/// The terms and postings a status counts in a scope.
const TermCounts = struct { terms: usize = 0, postings: usize = 0 };

/// The resolved scope of one request: which roots it may see and the mask
/// that applies them to documents.
pub const Resolved = struct {
    folder: *const scope.Folder,
    allowed: []bool,
    labels: []const []const u8,

    pub fn mask(resolved: Resolved) hybrid.RootMask {
        return resolved.folder.mask(resolved.allowed);
    }

    pub fn documentVisible(resolved: Resolved, documents: []const hybrid.Document, index: usize) bool {
        return resolved.mask().allows(index) and hybrid.isAuthorized(documents[index].required_labels, resolved.labels);
    }

    fn rootVisible(resolved: Resolved, root_id: []const u8) bool {
        return resolved.folder.visibleRoot(resolved.allowed, root_id) != null;
    }

    /// A pending or unchunked file: its root is visible and the caller holds
    /// the file's own labels (the root's are in `allowed`).
    fn listedVisible(resolved: Resolved, entry: anytype) bool {
        return resolved.rootVisible(entry.root_id) and scope.holdsAll(entry.required_labels, resolved.labels);
    }

    pub fn deinit(resolved: Resolved, allocator: std.mem.Allocator) void {
        allocator.free(resolved.allowed);
    }
};

pub fn resolve(service: Service, allocator: std.mem.Allocator, request: scope.Request) ScopeError!Resolved {
    const folder = service.folder orelse return error.NoFolder;
    return .{ .folder = folder, .allowed = try folder.allowedRoots(allocator, request), .labels = request.principal_labels };
}

fn lessThanFileListing(_: void, a: FileListing, b: FileListing) bool {
    const order = std.mem.order(u8, a.root_id, b.root_id);
    if (order != .eq) return order == .lt;
    return std.mem.order(u8, a.path, b.path) == .lt;
}

/// S6-T78: how many times `indexStatus` walked the dictionary (counted in
/// test builds only; always 0 otherwise).
pub var status_list_walks: usize = 0;
/// S6-T78: how many of those walks marked the visible passages in a bit each.
pub var status_bit_walks: usize = 0;

/// S6-T69: whether a posting's document has its bit set.
fn markedDocument(marked: *const std.DynamicBitSetUnmanaged, posting: postings.Posting) bool {
    return marked.isSet(posting.document_index);
}

pub const ScopedService = struct {
    service: Service,

    /// `search_knowledge` over the request's scope: roots and labels filter
    /// before candidates and BM25 uses the visible scope's statistics.
    pub fn searchKnowledge(
        scoped: ScopedService,
        allocator: std.mem.Allocator,
        query_text: []const u8,
        query_vector: []const f32,
        options: hybrid.SearchOptions,
        request: scope.Request,
        result_output: []hybrid.Result,
        evidence_output: []engine_module.Evidence,
        trace: ?*hybrid.Trace,
    ) ![]engine_module.Evidence {
        const resolved = try resolve(scoped.service, allocator, request);
        defer resolved.deinit(allocator);
        var scoped_options = options;
        scoped_options.principal_labels = request.principal_labels;
        scoped_options.visible_roots = resolved.mask();
        return scoped.service.searchKnowledgeTraced(allocator, query_text, query_vector, scoped_options, result_output, evidence_output, trace);
    }

    /// `read_chunk`: a hidden chunk and an unknown chunk are both null.
    pub fn readChunk(scoped: ScopedService, allocator: std.mem.Allocator, chunk_id: []const u8, path_prefix: ?[]const u8, request: scope.Request) !?Chunk {
        const resolved = try resolve(scoped.service, allocator, request);
        defer resolved.deinit(allocator);
        const documents = scoped.service.engine.documents;
        for (documents, 0..) |document, index| {
            if (!std.mem.eql(u8, document.id, chunk_id)) continue;
            if (!resolved.documentVisible(documents, index)) return null;
            if (path_prefix) |prefix| if (!std.mem.startsWith(u8, document.path, prefix)) return null;
            return .{ .chunk_id = document.id, .path = document.path, .start_line = document.start_line, .end_line = document.end_line, .content = document.text };
        }
        return null;
    }

    /// `list_sources` over the visible scope (owned by `allocator`).
    pub fn listSources(scoped: ScopedService, allocator: std.mem.Allocator, path_prefix: ?[]const u8, request: scope.Request) ![]Source {
        const resolved = try resolve(scoped.service, allocator, request);
        defer resolved.deinit(allocator);
        const documents = scoped.service.engine.documents;
        var list = std.ArrayList(Source).empty;
        var by_path = std.StringHashMapUnmanaged(usize).empty;
        defer by_path.deinit(allocator);
        for (documents, 0..) |document, index| {
            if (document.path.len == 0 or !resolved.documentVisible(documents, index)) continue;
            if (path_prefix) |prefix| if (!std.mem.startsWith(u8, document.path, prefix)) continue;
            const gop = try by_path.getOrPut(allocator, document.path);
            if (gop.found_existing) {
                list.items[gop.value_ptr.*].chunks += 1;
            } else {
                gop.value_ptr.* = list.items.len;
                try list.append(allocator, .{ .path = document.path, .chunks = 1 });
            }
        }
        const sources = try list.toOwnedSlice(allocator);
        sortSources(sources);
        return sources;
    }

    /// `list_files`: visible indexed files (with their chunk counts and
    /// chunker) and visible pending files, ordered by root then path.
    pub fn listFiles(scoped: ScopedService, allocator: std.mem.Allocator, request: scope.Request, root_id: ?[]const u8, path_prefix: ?[]const u8) ![]FileListing {
        const resolved = try resolve(scoped.service, allocator, request);
        defer resolved.deinit(allocator);
        const folder = resolved.folder;
        const engine = scoped.service.engine;
        var list = std.ArrayList(FileListing).empty;
        var by_path = std.StringHashMapUnmanaged(usize).empty;
        defer by_path.deinit(allocator);
        for (engine.documents, 0..) |document, index| {
            if (!resolved.documentVisible(engine.documents, index)) continue;
            const root = folder.roots[folder.document_roots[index]];
            const relative = scope.relativePath(root, document.path);
            if (root_id) |wanted| if (!std.mem.eql(u8, wanted, root.root_id)) continue;
            if (path_prefix) |prefix| if (!std.mem.startsWith(u8, relative, prefix)) continue;
            const gop = try by_path.getOrPut(allocator, document.path);
            if (gop.found_existing) {
                list.items[gop.value_ptr.*].chunks += 1;
            } else {
                gop.value_ptr.* = list.items.len;
                const chunker_id: ?[]const u8 = if (document.chunker_index < folder.chunkers.len) folder.chunkers[document.chunker_index].id else if (folder.chunkers.len == 0) "line-window-v1" else null;
                try list.append(allocator, .{ .root_id = root.root_id, .path = relative, .status = "indexed", .chunks = 1, .chunker = chunker_id });
            }
        }
        for (folder.unchunked) |entry| {
            if (!resolved.listedVisible(entry)) continue;
            if (root_id) |wanted| if (!std.mem.eql(u8, wanted, entry.root_id)) continue;
            if (path_prefix) |prefix| if (!std.mem.startsWith(u8, entry.path, prefix)) continue;
            try list.append(allocator, .{ .root_id = entry.root_id, .path = entry.path, .status = "indexed", .chunks = 0, .chunker = null });
        }
        for (folder.pending) |entry| {
            if (!resolved.listedVisible(entry)) continue;
            if (root_id) |wanted| if (!std.mem.eql(u8, wanted, entry.root_id)) continue;
            if (path_prefix) |prefix| if (!std.mem.startsWith(u8, entry.path, prefix)) continue;
            try list.append(allocator, .{ .root_id = entry.root_id, .path = entry.path, .status = "pending", .chunks = 0, .chunker = null });
        }
        const files = try list.toOwnedSlice(allocator);
        std.mem.sort(FileListing, files, {}, lessThanFileListing);
        return files;
    }

    /// `index_status` over the visible scope (`ScopedStatus`).
    pub fn indexStatus(scoped: ScopedService, allocator: std.mem.Allocator, request: scope.Request) !ScopedStatus {
        return scoped.statusOf(allocator, request, true);
    }

    /// S6-T79: the status `roots` answers from, which writes no term and no
    /// posting count: both are 0 here and no list is read for them. On an
    /// index where a later walk refuses they are counted as `indexStatus`
    /// counts them, so the call refuses as it did.
    pub fn rootStatus(scoped: ScopedService, allocator: std.mem.Allocator, request: scope.Request) !ScopedStatus {
        return scoped.statusOf(allocator, request, false);
    }

    fn statusOf(scoped: ScopedService, allocator: std.mem.Allocator, request: scope.Request, count_terms: bool) !ScopedStatus {
        const resolved = try resolve(scoped.service, allocator, request);
        defer resolved.deinit(allocator);
        const folder = resolved.folder;
        const engine = scoped.service.engine;
        const index = engine.lexical_index;

        const roots = try allocator.alloc(RootStatus, folder.roots.len);
        var root_count: usize = 0;
        const root_slot = try allocator.alloc(?usize, folder.roots.len);
        defer allocator.free(root_slot);
        for (folder.roots, resolved.allowed, root_slot) |root, allowed, *slot| {
            slot.* = null;
            if (!allowed) continue;
            slot.* = root_count;
            roots[root_count] = .{ .root_id = root.root_id, .label = root.label, .kind = root.kind, .files = 0, .documents = 0, .pending = 0 };
            root_count += 1;
        }

        var documents: usize = 0;
        // S4-T1: whether visible files have retained bytes, from the
        // records and the roots' retention, without reading the source
        // section; a section known to be lost or damaged retains nothing.
        const source_state = folder.sourceState();
        const source_readable = folder.source_bound and source_state != .unavailable;
        var has_source = false;
        var uses_chunker = [_]bool{ false, false };
        var seen = std.StringHashMapUnmanaged(void).empty;
        defer seen.deinit(allocator);
        for (engine.documents, 0..) |document, i| {
            if (!resolved.documentVisible(engine.documents, i)) continue;
            documents += 1;
            const slot = root_slot[folder.document_roots[i]].?;
            roots[slot].documents += 1;
            if (document.source_doc_index != hybrid.no_source_doc and source_readable) has_source = true;
            const chunker_id = if (document.chunker_index < folder.chunkers.len) folder.chunkers[document.chunker_index].id else "line-window-v1";
            if (std.mem.eql(u8, chunker_id, "md-section-v1")) uses_chunker[1] = true else uses_chunker[0] = true;
            const gop = try seen.getOrPut(allocator, document.path);
            if (!gop.found_existing) roots[slot].files += 1;
        }
        var files = seen.count();
        for (folder.unchunked) |entry| {
            if (!resolved.listedVisible(entry)) continue;
            files += 1;
            const root_index = folder.rootIndex(entry.root_id).?;
            roots[root_slot[root_index].?].files += 1;
            if (source_readable and folder.roots[root_index].retain_source) has_source = true;
        }
        var pending_paths = std.ArrayList(FileRef).empty;
        for (folder.pending) |entry| {
            if (!resolved.listedVisible(entry)) continue;
            roots[root_slot[folder.rootIndex(entry.root_id).?].?].pending += 1;
            try pending_paths.append(allocator, .{ .root_id = entry.root_id, .path = entry.path });
        }

        const counts: TermCounts = if (count_terms or index.laterWalkRefuses()) try scoped.scopeCounts(allocator, request, resolved) else .{};

        var chunkers = std.ArrayList([]const u8).empty;
        if (uses_chunker[0]) try chunkers.append(allocator, "line-window-v1");
        if (uses_chunker[1]) try chunkers.append(allocator, "md-section-v1");
        return .{
            .ready = true,
            .generation = engine.generation,
            .analyzer_id = engine.analyzer_id,
            .embedding_model_id = engine.embedding_model_id,
            .vector_dimensions = engine.vector_dimensions,
            .documents = documents,
            .terms = counts.terms,
            .postings = counts.postings,
            .files = files,
            .pending = pending_paths.items.len,
            .truncated = try anySkippedVisible(resolved),
            .roots = roots[0..root_count],
            .pending_paths = try pending_paths.toOwnedSlice(allocator),
            .has_source = has_source,
            .has_positions = folder.has_positions,
            .chunkers = try chunkers.toOwnedSlice(allocator),
            .source = source_state.label(),
        };
    }

    /// Terms and postings in the request's visible scope.
    fn scopeCounts(scoped: ScopedService, allocator: std.mem.Allocator, request: scope.Request, resolved: Resolved) !TermCounts {
        const folder = resolved.folder;
        const engine = scoped.service.engine;
        const index = engine.lexical_index;
        const mask = resolved.mask();
        var terms: usize = 0;
        var posting_count: usize = 0;
        // S6-T78: the scope of a request that names no root and no label is
        // the same on every call of a handle, so its counts are walked once.
        // Where a later walk would refuse, nothing is kept.
        const keeps = request.roots == null and request.principal_labels.len == 0 and !index.laterWalkRefuses();
        if (if (keeps) folder.defaultCounts() else null) |kept| {
            terms = kept.terms;
            posting_count = kept.postings;
        } else {
            var view = try scope.visibleCollection(allocator, index, engine.documents, engine.statistics orelse folder.loadedStatistics(), engine.labeled_documents, mask, resolved.labels);
            if (view) |*v| count: {
                defer v.deinit(allocator);
                // S6-T78: a scope that sees no passage has no term and no
                // posting, so no list is read.
                if (v.collection.document_count == 0 and !index.laterWalkRefuses()) break :count;
                // S6-T88: a table whose rows are counted as asked does not
                // answer for every term. The default scope, whose counts are
                // kept, walks the lists as before the first question, as does
                // a table that reads them all anyway; any other scope counts
                // the rest of the table once.
                if (v.statistics) |stats| if (!stats.isComplete()) {
                    v.statistics = if (keeps or stats.exact_documents.len != 0) null else try folder.statistics();
                };
                if (@import("builtin").is_test) status_list_walks += 1;
                // S6-T48: every term, in order, from a cursor (an encoded
                // dictionary has no array); a list is read only where the view
                // has no statistics row for the term.
                const text = try index.allocTermBuffer(allocator);
                defer allocator.free(text);
                var cursor = try index.cursorFrom(0, text);
                // S6-T78: a table that left some root's documents to be
                // counted one by one has every list read too, so it is read
                // the same way.
                const by_bits = if (v.statistics) |stats| stats.exact_documents.len != 0 and !index.laterWalkRefuses() else true;
                if (by_bits and index.dictionary != null) {
                    if (@import("builtin").is_test) status_bit_walks += 1;
                    // S6-T69: before the first scored query every list is read.
                    // Which passages the scope sees is asked once of each, one
                    // bit, and each list is counted as it is decoded, none
                    // written out. Nothing outlives the call.
                    const dictionary = index.dictionary.?;
                    var visible = try std.DynamicBitSetUnmanaged.initEmpty(allocator, dictionary.document_count);
                    defer visible.deinit(allocator);
                    for (0..engine.documents.len) |i| {
                        if (resolved.documentVisible(engine.documents, i)) visible.set(i);
                    }
                    while (try cursor.next()) |entry| {
                        const frequency = try dictionary.countPostings(entry, &visible, markedDocument);
                        if (frequency != 0) terms += 1;
                        posting_count += frequency;
                    }
                } else {
                    const list_buffer: []postings.Posting = if (index.dictionary) |d| try allocator.alloc(postings.Posting, d.document_count) else &.{};
                    defer allocator.free(list_buffer);
                    var walk = v.*;
                    walk.list_buffer = list_buffer;
                    while (try cursor.next()) |entry| {
                        const frequency = try scope.documentFrequency(allocator, walk, index, engine.documents, entry);
                        if (frequency != 0) terms += 1;
                        posting_count += frequency;
                    }
                }
            } else {
                terms = index.termCount();
                posting_count = index.postingCount();
            }
            if (keeps) folder.keepDefaultCounts(.{ .terms = terms, .postings = posting_count });
        }
        return .{ .terms = terms, .postings = posting_count };
    }

    /// Whether the root-relative file `path` of root `root_id` is visible to
    /// the request; its record path when it is.
    fn visibleFile(scoped: ScopedService, allocator: std.mem.Allocator, resolved: Resolved, root_id: []const u8, path: []const u8) !?[]const u8 {
        if (!resolved.rootVisible(root_id)) return null;
        const record = try scope.recordPath(allocator, root_id, path);
        const documents = scoped.service.engine.documents;
        for (documents, 0..) |document, index| {
            if (std.mem.eql(u8, document.path, record)) {
                if (resolved.documentVisible(documents, index)) return record;
                return null;
            }
        }
        for (resolved.folder.unchunked) |entry| {
            if (std.mem.eql(u8, entry.root_id, root_id) and std.mem.eql(u8, entry.path, path)) {
                return if (resolved.listedVisible(entry)) record else null;
            }
        }
        return null;
    }

    /// `read_span` gated by the scope: a hidden file answers exactly what an
    /// absent one does (`not_found`, the same message).
    pub fn readSpan(scoped: ScopedService, allocator: std.mem.Allocator, request: scope.Request, root_id: []const u8, path: []const u8, start_line: u32, end_line: u32, context_lines: u32) !source_section.SpanResult {
        const resolved = try resolve(scoped.service, allocator, request);
        defer resolved.deinit(allocator);
        const section = try resolved.folder.sourceSection();
        if (section == null) return .{ .failed = try sourceUnavailable(allocator, resolved.folder.*) };
        const record = (try scoped.visibleFile(allocator, resolved, root_id, path)) orelse {
            const shown = try scope.recordPath(allocator, root_id, path);
            return .{ .failed = .{ .code = .not_found, .message = try std.fmt.allocPrint(allocator, "not indexed or not retained: {s}", .{shown}) } };
        };
        return source_section.readSpan(allocator, section, record, start_line, end_line, context_lines);
    }

    /// `find` (S3-T2) over the request's scope: roots and labels filter
    /// before candidates and bound prefix expansion, BM25 uses the visible
    /// scope's statistics, and the answer's `pending_files` and `truncated`
    /// count the scope's pending files and say whether a visible file was
    /// given but not indexed in full (too large, unreadable, over budget).
    pub fn find(scoped: ScopedService, allocator: std.mem.Allocator, request: find_module.Request, scope_request: scope.Request) !find_module.Outcome {
        const resolved = try resolve(scoped.service, allocator, scope_request);
        defer resolved.deinit(allocator);
        const folder = resolved.folder;
        // S4-T1: the statistics groups and the position tables (with the
        // validation of the positions and offsets) load at the first find.
        var engine = scoped.service.engine;
        // S6-T78: as `searchKnowledge`, no table for a request that hides
        // nothing.
        if (engine.statistics == null and !engine.lexical_index.laterWalkRefuses() and folder.hidesNothing(resolved.mask(), resolved.labels)) {
            engine.labeled_documents = false;
        } else if (engine.statistics == null) {
            // S6-T79: as `searchKnowledge`, none for a request that sees no
            // passage.
            if (engine.lexical_index.laterWalkRefuses() or !folder.seesNoPassage(resolved.labels))
                engine.statistics = try folder.scoredStatistics();
        }
        if (engine.position_tables == null) engine.position_tables = try folder.positionTables();
        var scoped_request = request;
        scoped_request.principal_labels = scope_request.principal_labels;
        scoped_request.visible_roots = resolved.mask();
        // `find.splitRoot` gives unprefixed paths to the first id: the legacy root.
        var ids = std.ArrayList([]const u8).empty;
        for (folder.roots) |root| if (scope.isLegacy(root.root_id)) try ids.append(allocator, root.root_id);
        for (folder.roots) |root| if (!scope.isLegacy(root.root_id)) try ids.append(allocator, root.root_id);
        if (ids.items.len != 0) scoped_request.root_ids = ids.items;
        var view = try scope.visibleCollection(allocator, engine.lexical_index, engine.documents, engine.statistics, engine.labeled_documents, resolved.mask(), resolved.labels);
        defer if (view) |*v| v.deinit(allocator);
        const provider = try allocator.create(FrequencyProvider);
        var counting: ?*const FrequencyProvider = null;
        if (view) |v| {
            counting = provider;
            const memo = try allocator.create(std.AutoHashMapUnmanaged(u32, u32));
            memo.* = .empty;
            provider.* = .{ .view = v, .engine = engine, .allocator = allocator, .memo = memo };
            scoped_request.statistics = .{
                .document_count = v.collection.document_count,
                .average_document_length = v.collection.average_document_length,
                .context = provider,
                .document_frequency_fn = FrequencyProvider.frequency,
            };
        }
        const complete = try completenessOf(resolved);
        scoped_request.pending_files = complete.pending_files;
        scoped_request.truncated = complete.truncated;
        const outcome = find_module.find(allocator, engine, scoped_request);
        // S6-T88: a count that failed is the call's refusal.
        if (counting) |asked| if (asked.failed) |err| return err;
        return outcome;
    }

    /// S6-T28 (CAP-27 FR-47): `profile`, one file's `profile-v1` record over
    /// the request's scope. A file the caller may not see, or that is not
    /// indexed, is `not_found` with `read_span`'s message; a visible pending
    /// file, or an indexed one with no stored record and no source record,
    /// is `.ok = null` (the operation warns `not_profiled`).
    pub fn profileOf(scoped: ScopedService, allocator: std.mem.Allocator, request: scope.Request, root_id: []const u8, path: []const u8) !ProfileOutcome {
        const resolved = try resolve(scoped.service, allocator, request);
        defer resolved.deinit(allocator);
        const files = try scopeFiles(scoped.service.engine, allocator, resolved, null);
        const record = try scope.recordPath(allocator, root_id, path);
        const found = for (files) |file| {
            if (std.mem.eql(u8, file.record, record)) break file;
        } else null;
        const file = found orelse return .{ .failed = .{ .code = .not_found, .message = try std.fmt.allocPrint(allocator, "not indexed or not retained: {s}", .{record}) } };
        const stored = (try storedOf(allocator, resolved.folder.*, file)) orelse return .{ .ok = null };
        const engine = scoped.service.engine;
        const member = try allocator.alloc(bool, engine.documents.len);
        @memset(member, false);
        for (file.documents) |index| member[index] = true;
        const hashes = try hashesOf(allocator, resolved.folder.*, files);
        const position = indexOfFile(files, file);
        const own = hashes[position];
        var same: u64 = 0;
        if (own) |hash| for (hashes, 0..) |other, index| {
            if (index == position) continue;
            if (other) |value| if (std.mem.eql(u8, &value, &hash)) {
                same += 1;
            };
        };
        return .{ .ok = .{
            .fields = stored.fields,
            .extras = .{
                .root_id = file.root_id,
                .path = file.path,
                .terms = try topTerms(allocator, engine, resolved, member, profile.terms_cap),
                .modified_ms = stored.modified_ms,
                .content_hash = if (own) |hash| try allocator.dupe(u8, &std.fmt.bytesToHex(hash, .lower)) else null,
                .same_as = same,
            },
        } };
    }

    /// S6-T28 (CAP-27 FR-48): `folder_profile`, the counts over the files
    /// `list_files` gives for the same scope (roots, labels, `path_prefix`).
    pub fn folderProfile(scoped: ScopedService, allocator: std.mem.Allocator, request: scope.Request, path_prefix: ?[]const u8) !FolderProfile {
        const resolved = try resolve(scoped.service, allocator, request);
        defer resolved.deinit(allocator);
        const engine = scoped.service.engine;
        const files = try scopeFiles(engine, allocator, resolved, path_prefix);
        const hashes = try hashesOf(allocator, resolved.folder.*, files);
        const member = try allocator.alloc(bool, engine.documents.len);
        @memset(member, false);
        var answer = FolderProfile{};
        var scripts = std.ArrayList(NameCount).empty;
        var folders = std.ArrayList(FolderCount).empty;
        var copies = std.AutoHashMapUnmanaged([32]u8, u64).empty;
        for (files, hashes) |file, hash| {
            for (file.documents) |index| member[index] = true;
            const stored = (try storedOf(allocator, resolved.folder.*, file)) orelse {
                answer.not_profiled += 1;
                continue;
            };
            const f = stored.fields;
            answer.files += 1;
            answer.kinds[@intFromEnum(f.kind)] += 1;
            if (f.scripts.len != 0) {
                const name = profile.script_names[f.scripts[0].script];
                for (scripts.items) |*item| {
                    if (std.mem.eql(u8, item.name, name)) {
                        item.files += 1;
                        break;
                    }
                } else try scripts.append(allocator, .{ .name = name, .files = 1 });
            }
            const folder_name = if (std.mem.indexOfScalar(u8, file.path, '/')) |slash| file.path[0..slash] else "";
            for (folders.items) |*item| {
                if (std.mem.eql(u8, item.root_id, file.root_id) and std.mem.eql(u8, item.folder, folder_name)) {
                    item.files += 1;
                    break;
                }
            } else try folders.append(allocator, .{ .root_id = file.root_id, .folder = folder_name, .files = 1 });
            if (f.dates.count > 0) {
                answer.dated += 1;
                if (answer.earliest == null or f.dates.earliest < answer.earliest.?) answer.earliest = f.dates.earliest;
                if (answer.latest == null or f.dates.latest > answer.latest.?) answer.latest = f.dates.latest;
            }
            if (hash) |value| {
                const gop = try copies.getOrPut(allocator, value);
                gop.value_ptr.* = if (gop.found_existing) gop.value_ptr.* + 1 else 1;
            }
        }
        var it = copies.valueIterator();
        while (it.next()) |count| if (count.* > 1) {
            answer.copy_files += count.*;
            answer.copy_groups += 1;
        };
        std.mem.sort(NameCount, scripts.items, {}, NameCount.before);
        std.mem.sort(FolderCount, folders.items, {}, FolderCount.before);
        answer.scripts = scripts.items;
        answer.folders = folders.items;
        answer.terms = try topTerms(allocator, engine, resolved, member, profile.folder_terms_cap);
        return answer;
    }

    /// S3-T6: `find`'s `pending_files` and `truncated` for any operation over
    /// the request's scope (`search_knowledge` carries them since S3-T6).
    pub fn completeness(scoped: ScopedService, allocator: std.mem.Allocator, request: scope.Request) !Completeness {
        const resolved = try resolve(scoped.service, allocator, request);
        defer resolved.deinit(allocator);
        return completenessOf(resolved);
    }

    /// S6-T24: `scan` over the request's scope. The files are those the
    /// caller may see (indexed, with or without chunks), by root then path;
    /// `pending_files` and `not_scanned` count the generation's pending and
    /// skipped files the caller may see in the request's `path_prefix` and
    /// `name_glob`, and files of roots that keep no bytes. A generation
    /// without a readable source section is refused as `read_span` is.
    /// `roots` in the answer is the roots the request could see.
    pub fn scan(scoped: ScopedService, allocator: std.mem.Allocator, request: scan_module.Request, scope_request: scope.Request) !ScanResult {
        const resolved = try resolve(scoped.service, allocator, scope_request);
        defer resolved.deinit(allocator);
        const folder = resolved.folder;
        var roots = std.ArrayList([]const u8).empty;
        for (folder.roots, resolved.allowed) |root, allowed| if (allowed) try roots.append(allocator, root.root_id);
        const section = (try folder.sourceSection()) orelse return .{ .outcome = .{ .failed = try sourceUnavailable(allocator, folder.*) }, .roots = roots.items };
        const engine = scoped.service.engine;
        var candidates = std.ArrayList(scan_module.Candidate).empty;
        var seen = std.StringHashMapUnmanaged(void).empty;
        defer seen.deinit(allocator);
        for (engine.documents, 0..) |document, index| {
            if (document.path.len == 0 or !resolved.documentVisible(engine.documents, index)) continue;
            const gop = try seen.getOrPut(allocator, document.path);
            if (gop.found_existing) continue;
            const root = folder.roots[folder.document_roots[index]];
            try candidates.append(allocator, .{ .root_id = root.root_id, .path = scope.relativePath(root, document.path), .record = document.path, .retained = root.retain_source });
        }
        for (folder.unchunked) |entry| {
            if (!resolved.listedVisible(entry)) continue;
            const root = folder.roots[folder.rootIndex(entry.root_id).?];
            try candidates.append(allocator, .{ .root_id = entry.root_id, .path = entry.path, .record = try scope.recordPath(allocator, entry.root_id, entry.path), .retained = root.retain_source });
        }
        var pending: usize = 0;
        const in_scope = scan_module.Scope.init(request);
        for (folder.pending) |entry| if (resolved.listedVisible(entry) and in_scope.contains(entry.path)) {
            pending += 1;
        };
        var not_scanned = scan_module.NotScanned{};
        for (folder.skipped) |entry| if (resolved.listedVisible(entry) and in_scope.contains(entry.path)) {
            const reason = entry.reason orelse "unreadable";
            if (std.mem.eql(u8, reason, "too_large")) not_scanned.too_large += 1 else if (std.mem.eql(u8, reason, "budget_exhausted")) not_scanned.budget_exhausted += 1 else not_scanned.unreadable += 1;
        };
        var scoped_request = request;
        scoped_request.scope_roots = roots.items;
        scoped_request.scope_labels = scope_request.principal_labels;
        const src = try scan_module.indexSource(allocator, scoped_request, section, engine.generation, candidates.items, pending, not_scanned);
        var clock = scan_module.IoClock{ .io = folder.loads.io };
        return .{ .outcome = try scan_module.run(allocator, scoped_request, src, clock.clock()), .roots = roots.items };
    }

    /// `outline` gated by the scope, like `readSpan`.
    pub fn outline(scoped: ScopedService, allocator: std.mem.Allocator, request: scope.Request, root_id: []const u8, path: []const u8) !source_section.OutlineResult {
        const resolved = try resolve(scoped.service, allocator, request);
        defer resolved.deinit(allocator);
        const section = try resolved.folder.sourceSection();
        if (section == null) return .{ .failed = try sourceUnavailable(allocator, resolved.folder.*) };
        const record = (try scoped.visibleFile(allocator, resolved, root_id, path)) orelse {
            const shown = try scope.recordPath(allocator, root_id, path);
            return .{ .failed = .{ .code = .not_found, .message = try std.fmt.allocPrint(allocator, "not indexed or not retained: {s}", .{shown}) } };
        };
        return source_section.outline(allocator, section, record);
    }
};

/// `ScopedService.scan`'s answer and the roots the request could see.
pub const ScanResult = struct { outcome: scan_module.Outcome, roots: []const []const u8 };

// ------------------------------------------------------------- profile ---

/// S6-T28: one file's record: its stored fields and what the request adds.
pub const ProfileRecord = struct { fields: profile.Fields, extras: profile.RecordExtras };

/// `profile`'s answer: the record, null for a visible file that has none
/// (`not_profiled`), or a refusal.
pub const ProfileOutcome = union(enum) { ok: ?ProfileRecord, failed: source_section.Failure };

pub const NameCount = struct {
    name: []const u8,
    files: u64,

    fn before(_: void, a: NameCount, b: NameCount) bool {
        if (a.files != b.files) return a.files > b.files;
        return std.mem.order(u8, a.name, b.name) == .lt;
    }
};

pub const FolderCount = struct {
    root_id: []const u8,
    folder: []const u8,
    files: u64,

    fn before(_: void, a: FolderCount, b: FolderCount) bool {
        const order = std.mem.order(u8, a.root_id, b.root_id);
        if (order != .eq) return order == .lt;
        return std.mem.order(u8, a.folder, b.folder) == .lt;
    }
};

/// `folder_profile`'s answer (CAP-27 FR-48); `kinds` in
/// `profile.kinds_in_order`'s order, dates as YYYYMMDD.
pub const FolderProfile = struct {
    files: u64 = 0,
    not_profiled: u64 = 0,
    kinds: [profile.kinds_in_order.len]u64 = @splat(0),
    scripts: []const NameCount = &.{},
    folders: []const FolderCount = &.{},
    dated: u64 = 0,
    earliest: ?u32 = null,
    latest: ?u32 = null,
    terms: []const []const u8 = &.{},
    copy_files: u64 = 0,
    copy_groups: u64 = 0,
};

/// A file of the request's scope as `list_files` gives it, with its
/// record path and its chunks' document indices.
const ScopeFile = struct {
    root_id: []const u8,
    path: []const u8,
    record: []const u8,
    pending: bool,
    documents: []const usize,
};

fn lessThanScopeFile(_: void, a: ScopeFile, b: ScopeFile) bool {
    const order = std.mem.order(u8, a.root_id, b.root_id);
    if (order != .eq) return order == .lt;
    return std.mem.order(u8, a.path, b.path) == .lt;
}

fn indexOfFile(files: []const ScopeFile, file: ScopeFile) usize {
    for (files, 0..) |other, index| {
        if (std.mem.eql(u8, other.record, file.record) and other.pending == file.pending) return index;
    }
    unreachable;
}

/// The visible files (`list_files`' set: chunked, unchunked, pending), by
/// root then path, under `path_prefix` (root-relative) when given.
fn scopeFiles(engine: engine_module.Engine, allocator: std.mem.Allocator, resolved: Resolved, path_prefix: ?[]const u8) ![]ScopeFile {
    const folder = resolved.folder;
    var list = std.ArrayList(ScopeFile).empty;
    var chunks = std.ArrayList(std.ArrayList(usize)).empty;
    var by_path = std.StringHashMapUnmanaged(usize).empty;
    defer by_path.deinit(allocator);
    for (engine.documents, 0..) |document, index| {
        if (!resolved.documentVisible(engine.documents, index)) continue;
        const root = folder.roots[folder.document_roots[index]];
        const relative = scope.relativePath(root, document.path);
        if (path_prefix) |prefix| if (!std.mem.startsWith(u8, relative, prefix)) continue;
        const gop = try by_path.getOrPut(allocator, document.path);
        if (!gop.found_existing) {
            gop.value_ptr.* = list.items.len;
            try list.append(allocator, .{ .root_id = root.root_id, .path = relative, .record = document.path, .pending = false, .documents = &.{} });
            try chunks.append(allocator, .empty);
        }
        try chunks.items[gop.value_ptr.*].append(allocator, index);
    }
    for (list.items, chunks.items) |*file, *indices| file.documents = indices.items;
    for (folder.unchunked) |entry| {
        if (!resolved.listedVisible(entry)) continue;
        if (path_prefix) |prefix| if (!std.mem.startsWith(u8, entry.path, prefix)) continue;
        try list.append(allocator, .{ .root_id = entry.root_id, .path = entry.path, .record = try scope.recordPath(allocator, entry.root_id, entry.path), .pending = false, .documents = &.{} });
    }
    for (folder.pending) |entry| {
        if (!resolved.listedVisible(entry)) continue;
        if (path_prefix) |prefix| if (!std.mem.startsWith(u8, entry.path, prefix)) continue;
        try list.append(allocator, .{ .root_id = entry.root_id, .path = entry.path, .record = try scope.recordPath(allocator, entry.root_id, entry.path), .pending = true, .documents = &.{} });
    }
    std.mem.sort(ScopeFile, list.items, {}, lessThanScopeFile);
    return list.items;
}

const Stored = struct { fields: profile.Fields, modified_ms: ?i64 };

/// An indexed file's stored fields: from the profile section when it holds
/// the file, else computed from the source section's bytes (`modified_ms`
/// null; CAP-27 FR-49), else null (`not_profiled`).
fn storedOf(allocator: std.mem.Allocator, folder: scope.Folder, file: ScopeFile) !?Stored {
    if (file.pending) return null;
    if (try folder.profileSection()) |section| if (section.find(file.record)) |entry| {
        const fields = profile_section.decodeFields(allocator, entry.fields) catch |err| switch (err) {
            error.OutOfMemory => return error.OutOfMemory,
            else => return null,
        };
        return .{ .fields = fields, .modified_ms = entry.modified_ms };
    };
    const section = (try folder.sourceSection()) orelse return null;
    const entry = section.find(file.record) orelse return null;
    const data = switch (try section.fileBytes(allocator, entry)) {
        .ok => |bytes| bytes,
        .failed => return null,
    };
    const fields = profile.fields(allocator, file.path, data) catch |err| switch (err) {
        error.OutOfMemory => return error.OutOfMemory,
        error.InvalidUtf8 => return null,
    };
    return .{ .fields = fields, .modified_ms = null };
}

/// Each file's source-section SHA-256, null without a source record.
fn hashesOf(allocator: std.mem.Allocator, folder: scope.Folder, files: []const ScopeFile) ![]?[32]u8 {
    const hashes = try allocator.alloc(?[32]u8, files.len);
    @memset(hashes, null);
    const section = (try folder.sourceSection()) orelse return hashes;
    for (files, hashes) |file, *hash| {
        if (file.pending) continue;
        if (section.find(file.record)) |entry| hash.* = entry.sha256;
    }
    return hashes;
}

/// The `limit` kept terms of highest tf x idf over the chunks marked in
/// `member`; N and df are the visible scope's (roots and labels; ruling
/// P4), ties by the term's bytes.
///
/// No statistics table is built for a request that hides nothing, by the
/// question's and `find`'s test (S6-T86): N is then every document and df the
/// dictionary's own count. Where a later walk would refuse, the table is built
/// as before.
fn topTerms(allocator: std.mem.Allocator, engine_value: engine_module.Engine, resolved: Resolved, member: []const bool, limit: usize) ![]const []const u8 {
    var engine = engine_value;
    const index = engine.lexical_index;
    if (engine.statistics == null and !index.laterWalkRefuses() and resolved.folder.hidesNothing(resolved.mask(), resolved.labels)) {
        engine.labeled_documents = false;
    } else if (engine.statistics == null) engine.statistics = try resolved.folder.statistics();
    var view = try scope.visibleCollection(allocator, index, engine.documents, engine.statistics, engine.labeled_documents, resolved.mask(), resolved.labels);
    defer if (view) |*v| v.deinit(allocator);
    const count: u64 = if (view) |v| v.collection.document_count else engine.documents.len;
    var scored = std.ArrayList(profile.Scored).empty;
    defer scored.deinit(allocator);
    // S6-T48: every term, in order, from a cursor; an encoded term's text
    // and list are transient, so the kept text is copied.
    const text = try index.allocTermBuffer(allocator);
    defer allocator.free(text);
    const decode_buffer: []postings.Posting = if (index.dictionary) |d| try allocator.alloc(postings.Posting, d.document_count) else &.{};
    defer allocator.free(decode_buffer);
    var cursor = try index.cursorFrom(0, text);
    while (try cursor.next()) |entry| {
        var tf: u64 = 0;
        const list = if (index.dictionary) |d|
            try d.listInto(entry, decode_buffer)
        else
            index.postings[entry.postings_start .. entry.postings_start + entry.postings_length];
        for (list) |posting| {
            if (member[posting.document_index]) tf += posting.term_frequency;
        }
        if (tf == 0 or !profile.termKept(entry.term)) continue;
        // `list` above is read out: the frequency may take the buffer.
        const df: u64 = if (view) |v| frequency: {
            var walk = v;
            walk.list_buffer = decode_buffer;
            break :frequency try scope.documentFrequency(allocator, walk, index, engine.documents, entry);
        } else entry.document_frequency;
        const kept_term = if (index.dictionary != null) try allocator.dupe(u8, entry.term) else entry.term;
        try scored.append(allocator, .{ .term = kept_term, .score = @as(f64, @floatFromInt(tf)) * profile.idf(count, df) });
    }
    std.mem.sort(profile.Scored, scored.items, {}, profile.scoredBefore);
    const kept = @min(limit, scored.items.len);
    const terms = try allocator.alloc([]const u8, kept);
    for (terms, scored.items[0..kept]) |*term, item| term.* = item.term;
    return terms;
}

/// What a count of a term's frequency can fail with.
const CountError = @typeInfo(@typeInfo(@TypeOf(scope.documentFrequency)).@"fn".return_type.?).error_union.error_set;

const FrequencyProvider = struct {
    view: scope.View,
    engine: engine_module.Engine,
    /// S6-T48: an encoded dictionary has no array to index by term, and the
    /// scorer asks once per posting: the answers are kept per request (the
    /// request's allocator, never freed singly). The callback has no way to
    /// say an error: S6-T88, the first count that fails is held in `failed`
    /// and `find` refuses with it after the walk, whose answer is dropped.
    allocator: std.mem.Allocator,
    memo: *std.AutoHashMapUnmanaged(u32, u32),
    failed: ?CountError = null,

    fn frequency(context: ?*const anyopaque, term_index: usize, global: u32) u32 {
        const self: *FrequencyProvider = @ptrCast(@alignCast(@constCast(context.?)));
        return self.count(term_index) catch |err| {
            if (self.failed == null) self.failed = err;
            return global;
        };
    }

    fn count(self: *FrequencyProvider, term_index: usize) CountError!u32 {
        const index = self.engine.lexical_index;
        if (index.dictionary == null) {
            return scope.documentFrequency(self.allocator, self.view, index, self.engine.documents, index.terms[term_index]);
        }
        if (self.memo.get(@intCast(term_index))) |known| return known;
        const text = try index.allocTermBuffer(self.allocator);
        defer self.allocator.free(text);
        const entry = try index.entryAt(term_index, text);
        const answer = try scope.documentFrequency(self.allocator, self.view, index, self.engine.documents, entry);
        // A memo that cannot grow costs a count again, no answer.
        self.memo.put(self.allocator, @intCast(term_index), answer) catch {};
        return answer;
    }
};

/// S3-T4: why `read_span`/`outline` cannot answer from this generation:
/// it retains no source bytes, or (S3-T1 finding 2) it binds a source
/// section that could not be opened. Both are `CAPACITY`; a hidden or
/// unknown file in such a generation gets the same answer, so it reveals
/// nothing.
pub fn sourceUnavailable(allocator: std.mem.Allocator, folder: scope.Folder) !source_section.Failure {
    if (folder.sourceError()) |name| return .{ .code = .capacity, .message = try std.fmt.allocPrint(allocator, "re-index required: source section unavailable ({s})", .{name}) };
    return .{ .code = .capacity, .message = source_section.source_absent_message };
}

/// How complete the visible scope is: its pending files, and whether a
/// visible file was given but not indexed in full (section 7).
pub const Completeness = struct { pending_files: usize, truncated: bool };

fn completenessOf(resolved: Resolved) !Completeness {
    var pending: usize = 0;
    for (resolved.folder.pending) |entry| if (resolved.listedVisible(entry)) {
        pending += 1;
    };
    return .{ .pending_files = pending, .truncated = try anySkippedVisible(resolved) };
}

fn anySkippedVisible(resolved: Resolved) !bool {
    for (resolved.folder.skipped) |entry| if (resolved.listedVisible(entry)) return true;
    return false;
}

/// The section 8 `index_status` additions as JSON.
pub fn writeScopedStatusJson(json: *std.json.Stringify, status: ScopedStatus) !void {
    try json.beginObject();
    inline for (.{ "ready", "generation", "analyzer_id", "embedding_model_id", "vector_dimensions", "documents", "terms", "postings", "files", "pending", "truncated" }) |name| {
        try json.objectField(name);
        try json.write(@field(status, name));
    }
    try json.objectField("roots");
    try json.beginArray();
    for (status.roots) |root| try json.write(root);
    try json.endArray();
    try json.objectField("pending_paths");
    try json.beginArray();
    for (status.pending_paths) |ref| try json.write(ref);
    try json.endArray();
    try json.objectField("has_source");
    try json.write(status.has_source);
    try json.objectField("has_positions");
    try json.write(status.has_positions);
    try json.objectField("chunkers");
    try json.write(status.chunkers);
    try json.objectField("source");
    try json.write(status.source);
    try json.endObject();
}

/// `list_files` as JSON (`{"files":[…],"next_cursor":null}`; paging is S3-T4's).
pub fn writeFilesJson(json: *std.json.Stringify, files: []const FileListing) !void {
    try json.beginObject();
    try json.objectField("files");
    try json.beginArray();
    for (files) |file| try json.write(file);
    try json.endArray();
    try json.objectField("next_cursor");
    try json.write(null);
    try json.endObject();
}

fn sortSources(sources: []Source) void {
    var index: usize = 1;
    while (index < sources.len) : (index += 1) {
        const value = sources[index];
        var insertion = index;
        while (insertion > 0 and std.mem.order(u8, value.path, sources[insertion - 1].path) == .lt) : (insertion -= 1) {
            sources[insertion] = sources[insertion - 1];
        }
        sources[insertion] = value;
    }
}

test "service exposes scoped search read list and status operations" {
    const documents = [_]hybrid.Document{
        .{ .id = "public-lexical", .text = "exact search phrase", .vector = &.{ 0, 1 }, .path = "public/a.md", .start_line = 1, .end_line = 2 },
        .{ .id = "public-vector", .text = "different wording", .vector = &.{ 1, 0 }, .path = "public/b.md", .start_line = 3, .end_line = 4 },
        .{ .id = "private", .text = "exact search phrase private", .vector = &.{ 1, 0 }, .path = "private/secret.md", .start_line = 1, .end_line = 1 },
    };
    var terms: [16]@import("core").api.postings.TermEntry = undefined;
    var posting_storage: [24]@import("core").api.postings.Posting = undefined;
    var lengths: [documents.len]u32 = undefined;
    var fills: [16]usize = undefined;
    const lexical_index = try @import("core").api.postings.build(&documents, &terms, &posting_storage, &lengths, &fills);
    const service = Service{ .engine = .{
        .generation = 3,
        .analyzer_id = "ascii-alnum-v1",
        .embedding_model_id = "manual-v1",
        .vector_dimensions = 2,
        .documents = &documents,
        .lexical_index = lexical_index,
    } };

    var result_storage: [documents.len]hybrid.Result = undefined;
    var evidence_storage: [documents.len]engine_module.Evidence = undefined;
    const lexical = try service.searchKnowledge(std.testing.allocator, "exact search", &.{ 1, 0 }, .{
        .path_prefix = "public/",
        .retrieval_mode = .lexical,
    }, &result_storage, &evidence_storage);
    try std.testing.expectEqualStrings("public-lexical", lexical[0].chunk_id);
    for (lexical) |evidence| try std.testing.expect(std.mem.startsWith(u8, evidence.path, "public/"));

    const vector = try service.searchKnowledge(std.testing.allocator, "exact search", &.{ 1, 0 }, .{
        .path_prefix = "public/",
        .retrieval_mode = .vector,
    }, &result_storage, &evidence_storage);
    try std.testing.expectEqualStrings("public-vector", vector[0].chunk_id);

    try std.testing.expect(service.readChunk("private", "public/", &.{}) == null);
    const read = service.readChunk("public-lexical", "public/", &.{}).?;
    try std.testing.expectEqualStrings("public/a.md", read.path);

    var source_storage: [3]Source = undefined;
    const sources = try service.listSources("public/", &.{}, &source_storage);
    try std.testing.expectEqual(@as(usize, 2), sources.len);
    try std.testing.expectEqualStrings("public/a.md", sources[0].path);
    try std.testing.expectEqualStrings("public/b.md", sources[1].path);

    const status = service.indexStatus();
    try std.testing.expect(status.ready);
    try std.testing.expectEqual(@as(u64, 3), status.generation);
    try std.testing.expectEqual(@as(usize, 3), status.documents);
    try std.testing.expectEqual(@as(usize, 2), status.vector_dimensions);
}

test "service reports evidence and source capacity errors" {
    const document = [_]hybrid.Document{.{ .id = "one", .text = "search", .path = "one.md", .start_line = 1, .end_line = 1 }};
    var terms: [2]@import("core").api.postings.TermEntry = undefined;
    var posting_storage: [2]@import("core").api.postings.Posting = undefined;
    var lengths: [1]u32 = undefined;
    var fills: [2]usize = undefined;
    const index = try @import("core").api.postings.build(&document, &terms, &posting_storage, &lengths, &fills);
    const service = Service{ .engine = .{
        .generation = 1,
        .analyzer_id = "ascii-v1",
        .embedding_model_id = "none",
        .vector_dimensions = 0,
        .documents = &document,
        .lexical_index = index,
    } };
    var results: [1]hybrid.Result = undefined;
    var no_evidence: [0]engine_module.Evidence = .{};
    try std.testing.expectError(error.EvidenceCapacityTooSmall, service.searchKnowledge(std.testing.allocator, "search", &.{}, .{}, &results, &no_evidence));
    var no_sources: [0]Source = .{};
    try std.testing.expectError(error.SourceCapacityTooSmall, service.listSources(null, &.{}, &no_sources));
}

test "service applies required labels to search read and source listing" {
    const documents = [_]hybrid.Document{
        .{ .id = "public", .text = "launch guide", .path = "public.md", .start_line = 1, .end_line = 1 },
        .{ .id = "private", .text = "confidential launch", .path = "private.md", .start_line = 1, .end_line = 1, .required_labels = "tenant:acme" },
    };
    var terms: [8]@import("core").api.postings.TermEntry = undefined;
    var posting_storage: [8]@import("core").api.postings.Posting = undefined;
    var lengths: [documents.len]u32 = undefined;
    var fills: [8]usize = undefined;
    const index = try @import("core").api.postings.build(&documents, &terms, &posting_storage, &lengths, &fills);
    const service = Service{ .engine = .{
        .generation = 1,
        .analyzer_id = "ascii-v1",
        .embedding_model_id = "none",
        .vector_dimensions = 0,
        .documents = &documents,
        .lexical_index = index,
    } };
    var results: [documents.len]hybrid.Result = undefined;
    var evidence: [documents.len]engine_module.Evidence = undefined;
    const anonymous = try service.searchKnowledge(std.testing.allocator, "confidential launch", &.{}, .{}, &results, &evidence);
    try std.testing.expectEqual(@as(usize, 1), anonymous.len);
    try std.testing.expectEqualStrings("public", anonymous[0].chunk_id);
    const tenant = try service.searchKnowledge(std.testing.allocator, "confidential launch", &.{}, .{
        .principal_labels = &.{"tenant:acme"},
    }, &results, &evidence);
    try std.testing.expectEqualStrings("private", tenant[0].chunk_id);
    try std.testing.expect(service.readChunk("private", null, &.{}) == null);
    try std.testing.expect(service.readChunk("private", null, &.{"tenant:acme"}) != null);
    var sources_storage: [documents.len]Source = undefined;
    const anonymous_sources = try service.listSources(null, &.{}, &sources_storage);
    try std.testing.expectEqual(@as(usize, 1), anonymous_sources.len);
    const tenant_sources = try service.listSources(null, &.{"tenant:acme"}, &sources_storage);
    try std.testing.expectEqual(@as(usize, 2), tenant_sources.len);
}
