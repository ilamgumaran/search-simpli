//! Roots, request scope and visible-scope statistics (S3-T3, CAP-19 FR-19,
//! `docs/folder-knowledge-implementation.md` sections 5 and 7,
//! `docs/authorization.md`).
//!
//! **Roots and record paths.** A generation names its roots in the manifest's
//! `meta.roots`. A document record's `path` is root-qualified,
//! `root_id + "/" + relative`, for every root except the legacy folder root
//! `r-legacy`, whose records keep the bare relative path they had before S3
//! (so every index written by `index_folder`, its chunk ids and every
//! citation a consumer already stores stay byte-for-byte the same). A
//! record's root is the root whose `root_id/` prefixes its path, else the
//! legacy root when the generation has one. `apply.zig` refuses any batch
//! that would make a legacy path's first component equal another root's id,
//! so the rule is never ambiguous.
//!
//! **Scope.** A request's scope is the roots it names (default all) that the
//! caller's trusted `principal_labels` satisfy (a root's `required_labels`),
//! intersected with each document's own required labels (records carry the
//! union of the root's and the file's labels). It is applied before any chunk
//! becomes a candidate (`hybrid.inScope`) and gates every read, list and
//! status operation (`service.zig`).
//!
//! **Statistics.** BM25's document count, average length and document
//! frequencies are computed over the visible scope. `Statistics.build`
//! precomputes, once per opened generation, one group per (root, distinct
//! label set) with its document count, total length and per-term document
//! frequency; a root with more than 64 distinct label sets has no groups and
//! its documents are counted exactly at query time. When every document is
//! visible the index's own values are used, so an unscoped query scores
//! exactly as before.
//!
//! S6-T88: a scored query or a `find` that needs the table gets its groups
//! with no list read; a term's frequencies are counted from that term's list
//! the first time it is asked and held in the table's own row (`Kept`). A call
//! that needs every term counts the rest of the same table.
const std = @import("std");
const fold = @import("fold.zig");
const title_field = @import("title_field.zig");
const hybrid = @import("hybrid.zig");
const manifest = @import("manifest.zig");
const postings = @import("postings.zig");
const scoring = @import("scoring.zig");
const source = @import("source.zig");
const lexical_segment = @import("lexical_segment.zig");
const filename_field = @import("filename_field.zig");
const profile_section = @import("profile_section.zig");

pub const legacy_root_id = "r-legacy";
/// The root ordinal of a document whose path matches no root.
pub const no_root: u16 = std.math.maxInt(u16);
/// Distinct label sets per root that get precomputed statistics (section 7).
pub const max_label_sets_per_root: usize = 64;

/// The roots of a generation without `meta` (a v1 manifest, or an
/// `import-json` generation): one legacy folder root.
pub const legacy_roots = [_]manifest.RootEntry{.{ .root_id = legacy_root_id, .label = "folder", .kind = "local", .retain_source = true, .origin = "folder" }};

pub fn isLegacy(root_id: []const u8) bool {
    return std.mem.eql(u8, root_id, legacy_root_id);
}

/// The record path of `relative` in root `root_id` (owned by `allocator`).
pub fn recordPath(allocator: std.mem.Allocator, root_id: []const u8, relative: []const u8) ![]const u8 {
    if (isLegacy(root_id)) return allocator.dupe(u8, relative);
    return std.mem.concat(allocator, u8, &.{ root_id, "/", relative });
}

/// The ordinal in `roots` of the root a record path belongs to, or null.
pub fn rootOfPath(roots: []const manifest.RootEntry, path: []const u8) ?u16 {
    var legacy: ?u16 = null;
    for (roots, 0..) |root, index| {
        if (isLegacy(root.root_id)) {
            legacy = @intCast(index);
            continue;
        }
        if (path.len > root.root_id.len and std.mem.startsWith(u8, path, root.root_id) and path[root.root_id.len] == '/')
            return @intCast(index);
    }
    return legacy;
}

/// The root-relative part of a record path of `root`.
pub fn relativePath(root: manifest.RootEntry, path: []const u8) []const u8 {
    if (isLegacy(root.root_id)) return path;
    return path[root.root_id.len + 1 ..];
}

/// The canonical newline-separated label field of `a ∪ b` (sorted, no
/// duplicates), owned by `allocator`.
pub fn packLabels(allocator: std.mem.Allocator, a: []const []const u8, b: []const []const u8) ![]const u8 {
    if (a.len + b.len == 0) return "";
    const all = try allocator.alloc([]const u8, a.len + b.len);
    defer allocator.free(all);
    @memcpy(all[0..a.len], a);
    @memcpy(all[a.len..], b);
    std.mem.sort([]const u8, all, {}, lessThanBytes);
    var out = std.ArrayList(u8).empty;
    errdefer out.deinit(allocator);
    for (all, 0..) |label, index| {
        if (index > 0 and std.mem.eql(u8, all[index - 1], label)) continue;
        if (out.items.len > 0) try out.append(allocator, '\n');
        try out.appendSlice(allocator, label);
    }
    return out.toOwnedSlice(allocator);
}

fn lessThanBytes(_: void, a: []const u8, b: []const u8) bool {
    return std.mem.order(u8, a, b) == .lt;
}

/// The labels of `packed` (a canonical field) that `root_labels` does not
/// already require: a file's own labels, recovered from its records.
pub fn fileLabels(allocator: std.mem.Allocator, packed_labels: []const u8, root_labels: []const []const u8) ![]const []const u8 {
    if (packed_labels.len == 0) return &.{};
    var out = std.ArrayList([]const u8).empty;
    var it = std.mem.splitScalar(u8, packed_labels, '\n');
    outer: while (it.next()) |label| {
        for (root_labels) |root_label| if (std.mem.eql(u8, root_label, label)) continue :outer;
        try out.append(allocator, label);
    }
    return out.toOwnedSlice(allocator);
}

/// Whether `principal_labels` holds every label in `required`.
pub fn holdsAll(required: []const []const u8, principal_labels: []const []const u8) bool {
    outer: for (required) |label| {
        for (principal_labels) |held| if (std.mem.eql(u8, held, label)) continue :outer;
        return false;
    }
    return true;
}

/// A request's scope as the trusted caller states it (never from a model or
/// a request body: CAP-13, `docs/authorization.md`).
pub const Request = struct {
    /// Root ids to search; null = every root. An unknown id names nothing,
    /// exactly like a root the caller may not see.
    roots: ?[]const []const u8 = null,
    principal_labels: []const []const u8 = &.{},
};

/// Per-generation statistics groups (section 7).
pub const Statistics = struct {
    pub const exact: u32 = std.math.maxInt(u32);

    /// No frequency: a group holds fewer documents than this.
    pub const uncounted: u32 = std.math.maxInt(u32);

    pub const Group = struct {
        root: u16,
        /// The documents' canonical label field (a slice of a record).
        labels: []const u8,
        documents: u32 = 0,
        total_length: u64 = 0,
    };

    /// Group of each document, or `exact` (its root has more than 64 label
    /// sets, or it belongs to no root).
    document_groups: []const u32,
    groups: []const Group,
    term_count: usize,
    /// `groups.len * term_count` document frequencies, group-major.
    frequencies: []const u32,
    /// S6-T88: set on a table whose rows are counted as they are asked: a
    /// term's row is written when its entry in the first group is not
    /// `uncounted`.
    kept: ?*Kept = null,
    /// Documents counted exactly at query time (group `exact`), ascending.
    exact_documents: []const u32,
    /// Roots that fell back to exact counting.
    exact_roots: []const bool,

    pub fn build(
        allocator: std.mem.Allocator,
        documents: []const hybrid.Document,
        document_roots: []const u16,
        root_count: usize,
        index: postings.Index,
    ) !Statistics {
        const made = try grouped(allocator, documents, document_roots, root_count, index);
        const statistics = made.statistics;
        errdefer statistics.free(allocator);
        const frequencies = made.frequencies;
        const document_groups = statistics.document_groups;
        const term_count = statistics.term_count;
        @memset(frequencies, 0);
        if (index.dictionary) |dictionary| {
            // S6-T48: one walk over the encoded dictionary, each list
            // decoded into one buffer and dropped.
            const text = try allocator.alloc(u8, dictionary.max_term);
            defer allocator.free(text);
            const out = try allocator.alloc(postings.Posting, dictionary.document_count);
            defer allocator.free(out);
            var cursor = try dictionary.cursor(0, text);
            while (try cursor.next()) |entry| {
                for (try dictionary.listInto(entry, out)) |posting| {
                    const group = document_groups[posting.document_index];
                    if (group != exact) frequencies[@as(usize, group) * term_count + entry.ordinal] += 1;
                }
            }
        } else for (index.terms, 0..) |entry, term_index| {
            for (index.postings[entry.postings_start .. entry.postings_start + entry.postings_length]) |posting| {
                const group = document_groups[posting.document_index];
                if (group != exact) frequencies[@as(usize, group) * term_count + term_index] += 1;
            }
        }
        return statistics;
    }

    /// S6-T88: the same table with no list read: `kept` counts a term's row
    /// the first time it is asked. The arrays are those of the whole table.
    pub fn buildKept(
        allocator: std.mem.Allocator,
        documents: []const hybrid.Document,
        document_roots: []const u16,
        root_count: usize,
        index: postings.Index,
        io: std.Io,
        kept: *Kept,
    ) !Statistics {
        const made = try grouped(allocator, documents, document_roots, root_count, index);
        var statistics = made.statistics;
        const has_rows = made.frequencies.len != 0;
        if (has_rows) @memset(made.frequencies[0..statistics.term_count], uncounted);
        // With no group there is no row to count.
        kept.* = .{ .io = io, .frequencies = made.frequencies, .complete = .init(!has_rows) };
        statistics.kept = kept;
        return statistics;
    }

    /// The groups and each document's group, from the records alone, and the
    /// frequencies allocated and not yet written.
    fn grouped(
        allocator: std.mem.Allocator,
        documents: []const hybrid.Document,
        document_roots: []const u16,
        root_count: usize,
        index: postings.Index,
    ) !struct { statistics: Statistics, frequencies: []u32 } {
        std.debug.assert(document_roots.len == documents.len);
        const per_root = try allocator.alloc(std.StringHashMapUnmanaged(u32), root_count);
        defer {
            for (per_root) |*map| map.deinit(allocator);
            allocator.free(per_root);
        }
        for (per_root) |*map| map.* = .empty;
        for (documents, document_roots) |document, root| {
            if (root >= root_count) continue;
            if (per_root[root].count() > max_label_sets_per_root) continue;
            _ = try per_root[root].getOrPut(allocator, document.required_labels);
        }
        const exact_roots = try allocator.alloc(bool, root_count);
        errdefer allocator.free(exact_roots);
        for (per_root, exact_roots) |map, *flag| flag.* = map.count() > max_label_sets_per_root;

        var groups = std.ArrayList(Group).empty;
        errdefer groups.deinit(allocator);
        for (per_root, 0..) |*map, root| {
            if (exact_roots[root]) continue;
            var it = map.iterator();
            while (it.next()) |entry| entry.value_ptr.* = exact; // assigned in document order below
        }
        const document_groups = try allocator.alloc(u32, documents.len);
        errdefer allocator.free(document_groups);
        var exact_documents = std.ArrayList(u32).empty;
        errdefer exact_documents.deinit(allocator);
        for (documents, document_roots, 0..) |document, root, document_index| {
            if (root >= root_count or exact_roots[root]) {
                document_groups[document_index] = exact;
                try exact_documents.append(allocator, @intCast(document_index));
                continue;
            }
            const slot = per_root[root].getPtr(document.required_labels).?;
            if (slot.* == exact) {
                slot.* = @intCast(groups.items.len);
                try groups.append(allocator, .{ .root = root, .labels = document.required_labels });
            }
            const group = &groups.items[slot.*];
            group.documents += 1;
            group.total_length += index.document_lengths[document_index];
            document_groups[document_index] = slot.*;
        }
        const term_count = index.termCount();
        const frequencies = try allocator.alloc(u32, groups.items.len * term_count);
        errdefer allocator.free(frequencies);
        const owned_groups = try groups.toOwnedSlice(allocator);
        errdefer allocator.free(owned_groups);
        return .{ .frequencies = frequencies, .statistics = .{
            .document_groups = document_groups,
            .groups = owned_groups,
            .term_count = term_count,
            .frequencies = frequencies,
            .exact_documents = try exact_documents.toOwnedSlice(allocator),
            .exact_roots = exact_roots,
        } };
    }

    fn free(statistics: Statistics, allocator: std.mem.Allocator) void {
        allocator.free(statistics.exact_roots);
        allocator.free(statistics.exact_documents);
        allocator.free(statistics.frequencies);
        allocator.free(statistics.groups);
        allocator.free(statistics.document_groups);
    }

    /// Whether every term's row is written.
    pub fn isComplete(statistics: Statistics) bool {
        const kept = statistics.kept orelse return true;
        return kept.complete.load(.acquire);
    }

    /// Whether `term_index`'s row is written.
    pub fn counted(statistics: Statistics, term_index: usize) bool {
        const kept = statistics.kept orelse return true;
        return kept.complete.load(.acquire) or @atomicLoad(u32, &kept.frequencies[term_index], .acquire) != uncounted;
    }

    /// `entry`'s documents in each group, added to `row` (zeroed): its list
    /// decoded once and none of it kept, refused as `listInto` refuses it.
    fn countRow(statistics: Statistics, index: postings.Index, entry: postings.TermEntry, row: []u32) postings.DictionaryError!void {
        const Counter = struct {
            document_groups: []const u32,
            row: []u32,

            fn take(counter: @This(), posting: postings.Posting) bool {
                const group = counter.document_groups[posting.document_index];
                if (group != exact) counter.row[group] += 1;
                return false;
            }
        };
        const counter: Counter = .{ .document_groups = statistics.document_groups, .row = row };
        if (index.dictionary) |dictionary| {
            _ = try dictionary.countPostings(entry, counter, Counter.take);
        } else for (index.postings[entry.postings_start .. entry.postings_start + entry.postings_length]) |posting| {
            _ = counter.take(posting);
        }
    }

    /// S6-T88: `term_index`'s row, counted when it is not yet written. A
    /// failure leaves it unwritten (a later call counts it again).
    fn ensure(statistics: Statistics, allocator: std.mem.Allocator, index: postings.Index, entry: postings.TermEntry, term_index: usize) postings.ListLookupError!void {
        if (statistics.counted(term_index)) return;
        const row = try allocator.alloc(u32, statistics.groups.len);
        defer allocator.free(row);
        @memset(row, 0);
        try statistics.countRow(index, entry, row);
        statistics.kept.?.publish(statistics.term_count, term_index, row);
    }

    /// S6-T88: the whole table from one whose rows are counted as asked.
    /// Every list is read, those already counted too, so that what refuses a
    /// whole build refuses this; a failure leaves the written rows written.
    fn complete(statistics: Statistics, allocator: std.mem.Allocator, index: postings.Index) !void {
        const row = try allocator.alloc(u32, statistics.groups.len);
        defer allocator.free(row);
        if (index.dictionary) |dictionary| {
            const text = try allocator.alloc(u8, dictionary.max_term);
            defer allocator.free(text);
            var cursor = try dictionary.cursor(0, text);
            while (try cursor.next()) |entry| {
                @memset(row, 0);
                try statistics.countRow(index, entry, row);
                statistics.kept.?.publish(statistics.term_count, entry.ordinal, row);
            }
        } else for (index.terms, 0..) |entry, term_index| {
            @memset(row, 0);
            try statistics.countRow(index, entry, row);
            statistics.kept.?.publish(statistics.term_count, term_index, row);
        }
        statistics.kept.?.complete.store(true, .release);
    }

    fn groupVisible(statistics: Statistics, group: usize, mask: ?hybrid.RootMask, labels: []const []const u8) bool {
        const value = statistics.groups[group];
        if (mask) |m| if (value.root >= m.allowed.len or !m.allowed[value.root]) return false;
        return hybrid.isAuthorized(value.labels, labels);
    }
};

/// S6-T88: what a table whose rows are counted as asked needs beside its
/// arrays. A row is counted outside any lock and written under `mutex`, which
/// nothing else takes, its first group's entry last (release); a reader reads
/// that entry (acquire) before the row. A written row is not written again.
pub const Kept = struct {
    io: std.Io,
    mutex: std.Io.Mutex = .init,
    /// The table's own `frequencies`.
    frequencies: []u32,
    /// Every row is written.
    complete: std.atomic.Value(bool),

    fn publish(kept: *Kept, term_count: usize, term_index: usize, row: []const u32) void {
        kept.mutex.lockUncancelable(kept.io);
        defer kept.mutex.unlock(kept.io);
        if (kept.frequencies[term_index] != Statistics.uncounted) return;
        for (row[1..], 1..) |value, group| kept.frequencies[group * term_count + term_index] = value;
        @atomicStore(u32, &kept.frequencies[term_index], row[0], .release);
    }
};

/// What BM25 divides by for one request, when its scope hides at least one
/// document; `visibleCollection` returns null when nothing is hidden.
pub const View = struct {
    collection: scoring.CollectionStatistics,
    statistics: ?*const Statistics,
    mask: ?hybrid.RootMask,
    labels: []const []const u8,
    /// Group visibility, when `statistics` is set (owned by the allocator
    /// passed to `visibleCollection`; free with `deinit`).
    visible_groups: []bool = &.{},
    /// S6-T48 ruling 29: set by a walk over every term (at least the
    /// dictionary's `document_count` long): an encoded dictionary's list is
    /// then decoded into it and nothing enters the handle's cache.
    list_buffer: []postings.Posting = &.{},

    pub fn deinit(view: *View, allocator: std.mem.Allocator) void {
        allocator.free(view.visible_groups);
        view.visible_groups = &.{};
    }
};

fn documentVisible(documents: []const hybrid.Document, document_index: usize, mask: ?hybrid.RootMask, labels: []const []const u8) bool {
    if (mask) |m| if (!m.allows(document_index)) return false;
    return hybrid.isAuthorized(documents[document_index].required_labels, labels);
}

/// S6-T78: what a walk of the dictionary counts in one scope.
pub const ScopeCounts = struct { terms: usize = 0, postings: usize = 0 };

/// S5-T12: how many times `visibleCollection` walked the documents or the
/// statistics groups (counted in test builds only, for the regression tests
/// of `both_view_test.zig`; always 0 otherwise).
pub var visible_walks: usize = 0;

/// The visible scope's collection statistics, or null when every document is
/// visible (the caller then uses the index's own values, bit for bit).
/// `labeled_documents == false` (no record carries a label) with no root
/// mask is known to hide nothing without looking at any document. S5-T12:
/// so is `labeled_documents == false` with a mask that allows every root of
/// every document (`RootMask.allowsEvery`): each document is then allowed by
/// the mask and authorized (it requires no label), so the walk below would
/// count every document and return null. In every other case the walk runs
/// as before (and may still return null). S6-T78: `searchKnowledge` and
/// `find` also pass false once `Folder.hidesNothing` has found that the
/// request may see every record.
pub fn visibleCollection(
    allocator: std.mem.Allocator,
    index: postings.Index,
    documents: []const hybrid.Document,
    statistics: ?*const Statistics,
    labeled_documents: ?bool,
    mask: ?hybrid.RootMask,
    labels: []const []const u8,
) !?View {
    if (labeled_documents != null and !labeled_documents.?) {
        if (mask == null) return null;
        if (mask.?.allowsEvery(documents.len)) return null;
    }
    if (@import("builtin").is_test) visible_walks += 1;
    var count: u64 = 0;
    var total: u64 = 0;
    var visible_groups: []bool = &.{};
    errdefer allocator.free(visible_groups);
    if (statistics) |stats| {
        visible_groups = try allocator.alloc(bool, stats.groups.len);
        for (stats.groups, visible_groups, 0..) |group, *flag, group_index| {
            flag.* = stats.groupVisible(group_index, mask, labels);
            if (flag.*) {
                count += group.documents;
                total += group.total_length;
            }
        }
        for (stats.exact_documents) |document_index| {
            if (documentVisible(documents, document_index, mask, labels)) {
                count += 1;
                total += index.document_lengths[document_index];
            }
        }
    } else {
        for (documents, 0..) |_, document_index| {
            if (documentVisible(documents, document_index, mask, labels)) {
                count += 1;
                total += index.document_lengths[document_index];
            }
        }
    }
    if (count == documents.len) {
        allocator.free(visible_groups);
        return null;
    }
    const average: f32 = if (count == 0) 0 else @as(f32, @floatFromInt(total)) / @as(f32, @floatFromInt(count));
    return .{
        .collection = .{ .document_count = @intCast(count), .average_document_length = average },
        .statistics = statistics,
        .mask = mask,
        .labels = labels,
        .visible_groups = visible_groups,
    };
}

/// The position of `entry` in the dictionary (postings are laid out in term
/// order, so `postings_start` is strictly increasing), or null.
pub fn termIndex(index: postings.Index, entry: postings.TermEntry) ?usize {
    return index.ordinalOf(entry);
}

/// `entry`'s document frequency within the view's scope. `allocator` holds
/// the list of an encoded dictionary's entry for the call, unless the view
/// carries a `list_buffer`.
pub fn documentFrequency(allocator: std.mem.Allocator, view: View, index: postings.Index, documents: []const hybrid.Document, entry: postings.TermEntry) postings.ListLookupError!u32 {
    var frequency: u32 = 0;
    var exact_only = false;
    if (view.statistics) |stats| {
        if (termIndex(index, entry)) |term_index| {
            try stats.ensure(allocator, index, entry, term_index);
            for (view.visible_groups, 0..) |visible, group| {
                if (visible) frequency += stats.frequencies[group * stats.term_count + term_index];
            }
            if (stats.exact_documents.len == 0) return frequency;
            exact_only = true;
        }
    }
    var lease: postings.ListLease = .{ .items = &.{} };
    defer lease.release();
    if (view.list_buffer.len != 0 and index.dictionary != null)
        lease.items = try index.dictionary.?.listInto(entry, view.list_buffer)
    else
        lease = try index.listOf(entry, allocator);
    for (lease.items) |posting| {
        if (exact_only and view.statistics.?.document_groups[posting.document_index] != Statistics.exact) continue;
        if (documentVisible(documents, posting.document_index, view.mask, view.labels)) frequency += 1;
    }
    return frequency;
}

/// S4-T1: what a scoped open defers to first use, once per opened
/// generation (`docs/tasks/S4-T1.md` ruling 1, `ss_open` in
/// `zig/include/search_simpli.h`): the
/// source section (read, checked against the manifest and indexed at the
/// first operation that reads it), the per-root statistics groups (at the
/// first scored query) and the position tables (with the walk over the
/// lexical section's positions and offsets that validates them, at the
/// first `find`). Each load runs under `mutex`: a second caller during a
/// load waits for it and never loads twice; afterwards a load is one atomic
/// read. Everything a load allocates comes from `allocator` (the opened
/// generation's; touched only under `mutex` after the open), except the
/// source section's resident bytes (S4-T10: its header, files table and line
/// maps; the text is read per call) and the filename sections with their
/// tables:
/// each of those is one exact block from `blocks` (S4-T9), allocated by the
/// first load, under `mutex`, and freed by `Folder.releaseBlocks`.
pub const Loads = struct {
    io: std.Io,
    allocator: std.mem.Allocator,
    /// S4-T9: the allocator of the opened generation's exact blocks
    /// (`snapshot_open.Allocators.blocks`), which `snapshot_open.close`
    /// frees them through.
    blocks: std.mem.Allocator,
    mutex: std.Io.Mutex = .init,
    documents: []const hybrid.Document,
    index: postings.Index,
    document_roots: []const u16 = &.{},
    root_count: usize = 0,

    /// The bound source section's file, opened (not read) at open time so
    /// a later load reads the generation's own bytes even after a writer
    /// pruned the file; null when none is bound or it could not be opened.
    source_file: ?std.Io.File = null,
    /// The manifest's length and checksum of the source section.
    source_bytes: usize = 0,
    /// S4-T9: the source section's resident bytes, one exact block from
    /// `blocks` allocated by the first load (none is reserved at open); kept
    /// while `source` points into it, freed by `Folder.releaseBlocks`.
    /// S4-T10: the header, the files table and the line maps only; the text
    /// is streamed once at that load and then read per call from
    /// `source_file`.
    source_block: ?[]u8 = null,
    source_checksum: u64 = 0,
    /// The manifest's `xxh3_sections` flag (v2.1, S4-T1).
    xxh3_sections: bool = false,
    source_done: std.atomic.Value(bool) = .init(false),
    // `source` (the section's view) is the struct's last field (S4-T10).
    /// The bound source section could not be read or did not validate (a
    /// lost file, a wrong size, a bad checksum): the error's name.
    source_error: ?[]const u8 = null,

    statistics_done: std.atomic.Value(bool) = .init(false),
    statistics: Statistics = undefined,

    positions_done: std.atomic.Value(bool) = .init(false),
    position_tables: ?postings.PositionTables = null,
    positions_error: ?anyerror = null,

    /// S4-T2 R4: the v2.2 filename sections, opened (not read) at open time
    /// like the source section's file, and read, checked and decoded by the
    /// first filename or both query (`filename_field.load`). `filename_manifest`
    /// is the manifest that binds them (null: none bound).
    filename_manifest: ?manifest.Manifest = null,
    /// S4-T9: the filename sections and their decoded tables, one exact
    /// block from `blocks` of `filename_field.loadReservation`'s size,
    /// allocated by the first filename query (none is reserved at open);
    /// freed by `Folder.releaseBlocks`.
    filename_block: ?[]u8 = null,
    filename_catalog_file: ?std.Io.File = null,
    filename_lexical_file: ?std.Io.File = null,
    filename_done: std.atomic.Value(bool) = .init(false),
    filename_decoded: ?filename_field.Decoded = null,
    /// Why the bound filename sections could not be loaded (a lost file, a
    /// wrong size, a bad checksum or structure): every filename or both
    /// query of this opened generation fails with it; content queries are
    /// unaffected.
    filename_error: ?anyerror = null,

    /// S5-T2: the title field (`title_field.zig`), derived from `documents`
    /// and the roots by the first content or both query
    /// (`Folder.titleField`), into one exact block from `blocks` (freed by
    /// `Folder.releaseBlocks`); never at open.
    title_done: std.atomic.Value(bool) = .init(false),
    title_field: title_field.Field = undefined,
    title_block: ?[]align(8) u8 = null,
    title_loads: u32 = 0,

    /// How many times each load ran (each at most once; tests read them).
    source_loads: u32 = 0,
    statistics_loads: u32 = 0,
    positions_loads: u32 = 0,
    filename_loads: u32 = 0,

    /// The source section's view, once loaded and validated (S4-T10: last,
    /// after every field the query paths read, so that the view's two new
    /// fields leave those fields where they were: with them 48 bytes later,
    /// a `both` query after a `find` measured 0.4 ms slower at 10k, and the
    /// same 48 bytes of padding on `main` did the same).
    source: ?source.Section = null,

    /// S5-T4: fold-groups-v1's key map (`fold.KeyMap.deriveIndexed`) over the
    /// whole body dictionary and the title field, derived by the first
    /// content or both query that groups (`Folder.keyMap`) from `blocks`
    /// (freed by `Folder.releaseBlocks`); the scope is applied at use. Last,
    /// after the fields the query paths read (the S4-T10 note above).
    key_map_done: std.atomic.Value(bool) = .init(false),
    key_map: fold.KeyMap = undefined,
    key_map_loads: u32 = 0,

    /// S6-T2 (`searchd search`, a generation built in memory and never
    /// published): the source section's and the filename sections' bytes in
    /// place of their files. The first use checks and decodes them as it
    /// would the files' bytes. Last, after the fields the query paths read
    /// (the S4-T10 note above).
    source_memory: ?[]const u8 = null,
    filename_catalog_memory: ?[]const u8 = null,
    filename_lexical_memory: ?[]const u8 = null,
    /// S6-T7: the documents section's bytes, which a `HYBSRC02` source
    /// section is bound to (its file table walked again at the source's
    /// first use, `source.Bound`). Last (the S4-T10 note above).
    documents_encoded: []const u8 = &.{},

    /// S6-T28 (CAP-27): the profile section the meta binds, its file opened
    /// (not read) at open time like the source section's, read, checked and
    /// indexed by the first `profile` or `folder_profile`; never at open.
    /// Last (the S4-T10 note above).
    profile_binding: ?manifest.ProfileBinding = null,
    profile_file: ?std.Io.File = null,
    profile_done: std.atomic.Value(bool) = .init(false),
    profile: ?profile_section.Section = null,
    /// Why a bound profile section could not be used (its records are then
    /// computed from the source section, as for an index without one).
    profile_error: ?[]const u8 = null,
    profile_loads: u32 = 0,

    /// S6-T78: the terms and postings of the scope of a request that names
    /// no root and no label, kept by the first `ss_status` or `ss_roots` that
    /// walked them; written once, under `mutex`. They are those of the
    /// generation this handle opened. Last (the S4-T10 note above).
    default_counts_done: std.atomic.Value(bool) = .init(false),
    default_counts: ScopeCounts = .{},

    /// S6-T78: the label sets the records require, each once, found by the
    /// first content query or `find` (`Folder.hidesNothing`); written once,
    /// under `mutex`. `label_sets_over`: there are more than the array holds.
    labels_done: std.atomic.Value(bool) = .init(false),
    label_sets: [max_label_sets_per_root][]const u8 = undefined,
    label_set_count: usize = 0,
    label_sets_over: bool = false,
    /// S6-T79: some record requires no label. Gathered with the sets.
    unlabelled: bool = false,

    /// S6-T88: of `statistics`, where its rows are counted as asked; written
    /// with it, under `mutex`.
    kept: Kept = undefined,

    fn bound(loads: *const Loads) source.Bound {
        return .{ .documents_encoded = loads.documents_encoded, .documents = loads.documents };
    }

    fn lock(loads: *Loads) void {
        loads.mutex.lockUncancelable(loads.io);
    }

    fn unlock(loads: *Loads) void {
        loads.mutex.unlock(loads.io);
    }

    /// Out of memory leaves the section unloaded (a later call retries);
    /// every other outcome is final for this opened generation.
    fn loadSource(loads: *Loads) error{OutOfMemory}!void {
        loads.source_loads += 1;
        loads.source_error = try loads.readSource();
        loads.source_done.store(true, .release);
    }

    fn readSource(loads: *Loads) error{OutOfMemory}!?[]const u8 {
        if (loads.source_error) |name| return name; // the open could not open the file
        if (loads.source_memory) |bytes| return loads.readSourceMemory(bytes);
        const file = loads.source_file orelse return null;
        const stat = file.stat(loads.io) catch |err| return @errorName(err);
        if (stat.size != loads.source_bytes) return "SourceSectionSizeMismatch";
        // S4-T10: the header, the files table and the line maps in one exact
        // block from `blocks` (kept only when the section validates); the
        // text streamed once for the checksum and the line maps, then read
        // per call (`source.Section.fileBytes`). The checksum is computed
        // once, by the stream, and must equal the manifest's
        // (`manifest.validateSource`'s rule).
        const streamed = source.openStreamedBound(loads.allocator, loads.blocks, loads.io, file, loads.source_bytes, loads.bound()) catch |err| switch (err) {
            error.OutOfMemory => return error.OutOfMemory,
            error.ShortRead => return "SourceSectionSizeMismatch",
            else => return @errorName(err),
        };
        var kept = false;
        defer if (!kept) loads.blocks.free(streamed.block);
        const section = streamed.section;
        if (section.checksum != loads.source_checksum) return "SourceSectionChecksumMismatch";
        if (!loads.xxh3_sections and section.checksum_kind != .fnv1a64) return "InvalidSourceSection";
        loads.source = section;
        loads.source_block = streamed.block;
        kept = true;
        return null;
    }

    /// S6-T2: `readSource`'s checks over the section's bytes in memory (a
    /// resident section, as `snapshot_open.openSource` opens one).
    fn readSourceMemory(loads: *Loads, bytes: []const u8) error{OutOfMemory}!?[]const u8 {
        if (bytes.len != loads.source_bytes) return "SourceSectionSizeMismatch";
        const section = source.openIndexedBound(loads.allocator, bytes, loads.bound()) catch |err| switch (err) {
            error.OutOfMemory => return error.OutOfMemory,
            else => return @errorName(err),
        };
        if (section.checksum != loads.source_checksum) return "SourceSectionChecksumMismatch";
        if (!loads.xxh3_sections and section.checksum_kind != .fnv1a64) return "InvalidSourceSection";
        loads.source = section;
        return null;
    }

    /// S6-T28: read, check and index the bound profile section
    /// (`Folder.profileSection` judges it whole). Out of memory leaves it
    /// unloaded (a later call retries).
    fn readProfile(loads: *Loads) error{OutOfMemory}!?[]const u8 {
        if (loads.profile_error) |name| return name;
        const binding = loads.profile_binding orelse return null;
        const file = loads.profile_file orelse return "FileNotFound";
        const stat = file.stat(loads.io) catch |err| return @errorName(err);
        if (stat.size != binding.bytes) return "ProfileSectionSizeMismatch";
        const size = std.math.cast(usize, binding.bytes) orelse return "ProfileSectionSizeMismatch";
        const bytes = try loads.allocator.alloc(u8, size);
        var reader = file.reader(loads.io, &.{});
        reader.interface.readSliceAll(bytes) catch return "ProfileSectionSizeMismatch";
        if (profile_section.sectionChecksum(bytes) != binding.checksum) return "ProfileSectionChecksumMismatch";
        loads.profile = profile_section.open(loads.allocator, bytes) catch |err| switch (err) {
            error.OutOfMemory => return error.OutOfMemory,
            else => return @errorName(err),
        };
        return null;
    }

    /// The filename sections, from their files or (S6-T2) their bytes.
    fn loadFilename(loads: *Loads, allocator: std.mem.Allocator, metadata: manifest.Manifest) !filename_field.Decoded {
        if (loads.filename_catalog_memory) |catalog| return filename_field.loadBytes(allocator, catalog, loads.filename_lexical_memory.?, metadata, loads.documents, loads.index);
        return filename_field.load(allocator, loads.io, loads.filename_catalog_file.?, loads.filename_lexical_file.?, metadata, loads.documents, loads.index);
    }
};

/// What `index_status` says about the source section (contract 2.1.0,
/// field `source`), without loading it.
pub const SourceState = enum {
    /// The generation binds no source section.
    absent,
    /// Bound, not yet read: nothing has checked its bytes.
    unverified,
    /// Read and validated.
    verified,
    /// Bound but lost or damaged: `read_span`/`outline` answer `CAPACITY`.
    unavailable,

    pub fn label(state: SourceState) []const u8 {
        return @tagName(state);
    }
};

/// A generation's roots, pending and unchunked files, chunkers, source
/// section and statistics: everything a scoped operation needs beside the
/// engine. Built once per opened generation (`snapshot_open.openScoped`);
/// the source section, the statistics and the position tables load at
/// first use (`Loads`, S4-T1).
pub const Folder = struct {
    roots: []const manifest.RootEntry,
    pending: []const manifest.PendingEntry = &.{},
    unchunked: []const manifest.PendingEntry = &.{},
    skipped: []const manifest.PendingEntry = &.{},
    chunkers: []const manifest.ChunkerEntry = &.{},
    document_roots: []const u16,
    /// S5-T12: every document's path is in one of `roots` (no entry of
    /// `document_roots` is `no_root`), as `build` found; false when not known.
    every_document_rooted: bool = false,
    has_positions: bool = false,
    /// The manifest binds a source section.
    source_bound: bool = false,
    loads: *Loads,

    /// `meta == null`: a generation without meta (one legacy root).
    /// `loads` holds the engine's documents and index and, when the
    /// manifest binds one, the source section's file, length and checksum.
    pub fn build(
        allocator: std.mem.Allocator,
        meta: ?manifest.Meta,
        loads: *Loads,
    ) !Folder {
        const roots: []const manifest.RootEntry = if (meta) |m| m.roots else &legacy_roots;
        const documents = loads.documents;
        const document_roots = try allocator.alloc(u16, documents.len);
        var every_document_rooted = true;
        for (documents, document_roots) |document, *root| {
            root.* = rootOfPath(roots, document.path) orelse no_root;
            if (root.* == no_root) every_document_rooted = false;
        }
        loads.document_roots = document_roots;
        loads.root_count = roots.len;
        return .{
            .roots = roots,
            .pending = if (meta) |m| m.pending else &.{},
            .unchunked = if (meta) |m| m.unchunked else &.{},
            .skipped = if (meta) |m| m.skipped else &.{},
            .chunkers = if (meta) |m| m.chunkers else &.{},
            .document_roots = document_roots,
            .every_document_rooted = every_document_rooted,
            .loads = loads,
        };
    }

    /// Release what the open kept (the source section's file handle).
    pub fn close(folder: Folder) void {
        const loads = folder.loads;
        loads.lock();
        defer loads.unlock();
        if (loads.source_file) |file| file.close(loads.io);
        loads.source_file = null;
        if (loads.filename_catalog_file) |file| file.close(loads.io);
        loads.filename_catalog_file = null;
        if (loads.filename_lexical_file) |file| file.close(loads.io);
        loads.filename_lexical_file = null;
        if (loads.profile_file) |file| file.close(loads.io);
        loads.profile_file = null;
    }

    /// S4-T9: free the exact blocks the first uses allocated (the source
    /// section's, the filename sections'), through `Loads.blocks`. Called by
    /// `snapshot_open.close` after `close`; nothing loaded may be used
    /// afterwards.
    pub fn releaseBlocks(folder: Folder) void {
        const loads = folder.loads;
        loads.lock();
        defer loads.unlock();
        if (loads.source_block) |block| loads.blocks.free(block);
        loads.source_block = null;
        loads.source = null;
        if (loads.filename_block) |block| loads.blocks.free(block);
        loads.filename_block = null;
        loads.filename_decoded = null;
        if (loads.title_block) |block| loads.blocks.free(block);
        loads.title_block = null;
        if (loads.key_map_done.load(.monotonic)) {
            loads.key_map.deinit(loads.blocks);
            loads.key_map_done.store(false, .release);
        }
    }

    /// S5-T4 (ruling 10): fold-groups-v1's key map, derived at the first call
    /// (once per opened generation, under the loads' lock) over the body
    /// dictionary and `field`'s terms (the title field, which the caller has
    /// derived). Out of memory leaves it underived (a later call retries).
    pub fn keyMap(folder: Folder, index: postings.Index, field: ?*const title_field.Field) !*const fold.KeyMap {
        const loads = folder.loads;
        if (!loads.key_map_done.load(.acquire)) {
            loads.lock();
            defer loads.unlock();
            if (!loads.key_map_done.load(.monotonic)) {
                loads.key_map_loads += 1;
                loads.key_map = try fold.KeyMap.deriveIndexed(loads.blocks, loads.blocks, index, field);
                loads.key_map_done.store(true, .release);
            }
        }
        return &folder.loads.key_map;
    }

    /// S5-T2 (ruling 3): the title field, derived at the first call (once
    /// per opened generation, under the loads' lock, as `filenameDecoded`):
    /// its tables in one exact block from `Loads.blocks`, its working arrays
    /// from the same allocator and freed before this returns. Out of memory
    /// leaves it underived (a later call retries).
    pub fn titleField(folder: Folder) !*const title_field.Field {
        const loads = folder.loads;
        if (!loads.title_done.load(.acquire)) {
            loads.lock();
            defer loads.unlock();
            if (!loads.title_done.load(.monotonic)) {
                loads.title_loads += 1;
                const derived = try title_field.derive(loads.blocks, loads.blocks, loads.documents, folder.roots);
                var field = derived.field;
                var highest: u16 = 0;
                for (loads.document_roots) |root| {
                    if (root == no_root) break;
                    highest = @max(highest, root);
                } else field.max_document_root = highest;
                loads.title_field = field;
                loads.title_block = derived.block;
                loads.title_done.store(true, .release);
            }
        }
        return &folder.loads.title_field;
    }

    /// Whether a query has derived the title field (tests).
    pub fn titleDerived(folder: Folder) bool {
        return folder.loads.title_done.load(.acquire);
    }

    /// S4-T2 R4: the decoded filename sections, loaded at the first call
    /// (once per opened generation, under the same lock as the other
    /// loads). `error.FilenameIndexUnavailable` when the generation binds
    /// none; a lost or damaged section fails this and every later call with
    /// the same error. Out of memory leaves them unloaded (a later call
    /// retries).
    pub fn filenameDecoded(folder: Folder) !filename_field.Decoded {
        const loads = folder.loads;
        if (!loads.filename_done.load(.acquire)) {
            loads.lock();
            defer loads.unlock();
            if (!loads.filename_done.load(.monotonic)) {
                loads.filename_loads += 1;
                const metadata = loads.filename_manifest orelse return error.FilenameIndexUnavailable;
                if (loads.filename_error == null) {
                    // S4-T9: one exact block of the size the manifest gives
                    // (`filename_field.loadReservation`), allocated now (the
                    // open reserves none) and kept only when the load succeeds.
                    const block = try loads.blocks.alloc(u8, filename_field.loadReservation(metadata));
                    var kept = false;
                    defer if (!kept) loads.blocks.free(block);
                    var fixed = std.heap.FixedBufferAllocator.init(block);
                    const from_block = loads.loadFilename(fixed.allocator(), metadata);
                    const result = if (from_block) |decoded| decoded else |err| switch (err) {
                        // Never expected (the size is computed from the same
                        // manifest); the handle's arena then.
                        error.OutOfMemory => loads.loadFilename(loads.allocator, metadata),
                        else => from_block,
                    };
                    if (from_block) |_| {
                        loads.filename_block = block;
                        kept = true;
                    } else |_| {}
                    if (result) |decoded| {
                        var loaded = decoded;
                        var highest: u16 = 0;
                        for (loads.document_roots) |root| {
                            if (root == no_root) break;
                            highest = @max(highest, root);
                        } else loaded.max_document_root = highest;
                        loads.filename_decoded = loaded;
                    } else |err| switch (err) {
                        error.OutOfMemory => return error.OutOfMemory,
                        else => loads.filename_error = err,
                    }
                }
                loads.filename_done.store(true, .release);
            }
        }
        if (loads.filename_error) |err| return err;
        return loads.filename_decoded orelse error.FilenameIndexUnavailable;
    }

    /// Whether the first filename query has loaded the sections (tests).
    pub fn filenameLoaded(folder: Folder) bool {
        return folder.loads.filename_done.load(.acquire);
    }

    /// The source section's state, without loading it.
    pub fn sourceState(folder: Folder) SourceState {
        if (!folder.source_bound) return .absent;
        const loads = folder.loads;
        if (!loads.source_done.load(.acquire)) return .unverified;
        return if (loads.source != null) .verified else .unavailable;
    }

    /// The source section, loaded and validated at the first call; null
    /// when none is bound or it is lost or damaged (`sourceError` names why).
    pub fn sourceSection(folder: Folder) error{OutOfMemory}!?source.Section {
        const loads = folder.loads;
        if (!loads.source_done.load(.acquire)) {
            loads.lock();
            defer loads.unlock();
            if (!loads.source_done.load(.monotonic)) try loads.loadSource();
        }
        return loads.source;
    }

    /// S6-T28: the profile section, read and checked at the first call;
    /// null when the generation binds none or it could not be used
    /// (`profileError`).
    ///
    /// Rework 3, rulings V2 and V3: the section is judged whole, once, here:
    /// besides its own checks (`profile_section.open`), it must hold a record
    /// for every indexed file whose bytes the source section holds (the
    /// writer makes one for each), whoever the caller is; one missing record
    /// makes the whole section unusable (`MissingRecord`). No record is
    /// judged on its own at a request.
    pub fn profileSection(folder: Folder) error{OutOfMemory}!?profile_section.Section {
        const loads = folder.loads;
        if (!loads.profile_done.load(.acquire)) {
            loads.lock();
            defer loads.unlock();
            if (!loads.profile_done.load(.monotonic)) {
                loads.profile_loads += 1;
                loads.profile_error = try loads.readProfile();
                if (loads.profile_error == null) if (loads.profile) |section| {
                    if (try folder.missesARecord(section)) {
                        loads.profile = null;
                        loads.profile_error = "MissingRecord";
                    }
                };
                loads.profile_done.store(true, .release);
            }
        }
        return loads.profile;
    }

    /// An indexed file (chunked or unchunked) whose bytes the source section
    /// holds and which `section` has no record for. Called with the loads
    /// locked; loads the source section when it is not yet (both profile
    /// operations read it at every request anyway, for `content_hash`).
    fn missesARecord(folder: Folder, section: profile_section.Section) error{OutOfMemory}!bool {
        const loads = folder.loads;
        if (!loads.source_done.load(.monotonic)) try loads.loadSource();
        const held = loads.source orelse return false;
        var previous: []const u8 = "";
        for (loads.documents) |document| {
            if (std.mem.eql(u8, document.path, previous)) continue;
            previous = document.path;
            if (held.find(document.path) != null and section.find(document.path) == null) return true;
        }
        var buffer: [profile_section.max_record_path_bytes]u8 = undefined;
        for (folder.unchunked) |entry| {
            const record = if (isLegacy(entry.root_id)) entry.path else std.fmt.bufPrint(&buffer, "{s}/{s}", .{ entry.root_id, entry.path }) catch return true;
            if (held.find(record) != null and section.find(record) == null) return true;
        }
        return false;
    }

    /// Why a bound profile section could not be used, once a load has tried.
    pub fn profileError(folder: Folder) ?[]const u8 {
        const loads = folder.loads;
        if (!loads.profile_done.load(.acquire)) return null;
        return loads.profile_error;
    }

    /// Why a bound source section is unavailable, once a load has tried.
    pub fn sourceError(folder: Folder) ?[]const u8 {
        const loads = folder.loads;
        if (!loads.source_done.load(.acquire)) return null;
        return loads.source_error;
    }

    /// The statistics table the handle holds, else null. S6-T88: its rows may
    /// be written as they are asked (`Statistics.isComplete`).
    pub fn loadedStatistics(folder: Folder) ?*const Statistics {
        const loads = folder.loads;
        return if (loads.statistics_done.load(.acquire)) &loads.statistics else null;
    }

    /// S6-T78: the kept counts of the default scope, when a call has walked
    /// them.
    pub fn defaultCounts(folder: Folder) ?ScopeCounts {
        const loads = folder.loads;
        return if (loads.default_counts_done.load(.acquire)) loads.default_counts else null;
    }

    /// S6-T78: keeps the counts a walk of the default scope made; the first
    /// to arrive writes them. It never waits (ruling 23): where the handle is
    /// busy with another thread's load, nothing is kept and a later call
    /// tries again.
    pub fn keepDefaultCounts(folder: Folder, counts: ScopeCounts) void {
        const loads = folder.loads;
        if (!loads.mutex.tryLock()) return;
        defer loads.unlock();
        if (loads.default_counts_done.load(.monotonic)) return;
        loads.default_counts = counts;
        loads.default_counts_done.store(true, .release);
    }

    /// S6-T78: whether the request sees every document: its roots are all
    /// allowed and its labels hold every label set a record requires. False
    /// where there are more sets than are kept, though the request may then
    /// hold them all. No list is read; a root's required labels are in each
    /// of its records' labels.
    pub fn hidesNothing(folder: Folder, roots_mask: ?hybrid.RootMask, labels: []const []const u8) bool {
        const loads = folder.loads;
        if (roots_mask) |mask_of_roots| if (!mask_of_roots.allowsEvery(loads.documents.len)) return false;
        if (!loads.labels_done.load(.acquire)) {
            loads.lock();
            defer loads.unlock();
            if (!loads.labels_done.load(.monotonic)) {
                for (loads.documents) |document| {
                    if (document.required_labels.len == 0) {
                        loads.unlabelled = true;
                        continue;
                    }
                    for (loads.label_sets[0..loads.label_set_count]) |set| {
                        if (std.mem.eql(u8, set, document.required_labels)) break;
                    } else {
                        if (loads.label_set_count == loads.label_sets.len) {
                            loads.label_sets_over = true;
                            break;
                        }
                        loads.label_sets[loads.label_set_count] = document.required_labels;
                        loads.label_set_count += 1;
                    }
                }
                loads.labels_done.store(true, .release);
            }
        }
        if (loads.label_sets_over) return false;
        for (loads.label_sets[0..loads.label_set_count]) |set| {
            if (!hybrid.isAuthorized(set, labels)) return false;
        }
        return true;
    }

    /// S6-T79: whether a request of `labels` can go without the statistics
    /// table because it sees no passage: no table is loaded, every record
    /// requires a label, and `labels` hold none of the sets the records
    /// require. Decided from the sets `hidesNothing` gathered: false where
    /// they are not gathered or there are more than are kept, though the
    /// request may then see nothing. Roots are not asked. No list is read and
    /// no lock is taken.
    pub fn seesNoPassage(folder: Folder, labels: []const []const u8) bool {
        const loads = folder.loads;
        if (loads.statistics_done.load(.acquire)) return false;
        if (!loads.labels_done.load(.acquire) or loads.label_sets_over or loads.unlabelled) return false;
        for (loads.label_sets[0..loads.label_set_count]) |set| {
            if (hybrid.isAuthorized(set, labels)) return false;
        }
        return true;
    }

    /// The whole statistics table: built at the first call, or (S6-T88) the
    /// rows not yet written added to the one held. A failure of that leaves
    /// the handle holding what it held; a later call tries again.
    pub fn statistics(folder: Folder) postings.ListLookupError!*const Statistics {
        const loads = folder.loads;
        if (loads.statistics_done.load(.acquire) and loads.statistics.isComplete()) return &loads.statistics;
        loads.lock();
        defer loads.unlock();
        if (!loads.statistics_done.load(.monotonic)) {
            loads.statistics_loads += 1;
            loads.statistics = try Statistics.build(loads.allocator, loads.documents, loads.document_roots, loads.root_count, loads.index);
            loads.statistics_done.store(true, .release);
        } else if (!loads.statistics.isComplete()) {
            try loads.statistics.complete(loads.allocator, loads.index);
        }
        return &loads.statistics;
    }

    /// S6-T88: the table for a scored query or a `find`, which ask the
    /// frequencies of their own terms: the one held, else the groups with no
    /// list read, under the lock a whole build holds. Once held it is returned
    /// with no lock taken. Where a later walk would refuse, the whole table.
    pub fn scoredStatistics(folder: Folder) postings.ListLookupError!*const Statistics {
        const loads = folder.loads;
        if (loads.statistics_done.load(.acquire)) return &loads.statistics;
        if (loads.index.laterWalkRefuses()) return folder.statistics();
        loads.lock();
        defer loads.unlock();
        if (!loads.statistics_done.load(.monotonic)) {
            loads.statistics_loads += 1;
            loads.statistics = try Statistics.buildKept(loads.allocator, loads.documents, loads.document_roots, loads.root_count, loads.index, loads.io, &loads.kept);
            loads.statistics_done.store(true, .release);
        }
        return &loads.statistics;
    }

    /// The position tables of a `HYBLEX02` generation (null without
    /// positions), built at the first call after validating the lexical
    /// section's positions and offsets; a damaged section fails this and
    /// every later call with the same error.
    pub fn positionTables(folder: Folder) !?postings.PositionTables {
        const loads = folder.loads;
        if (loads.index.positions == null) return null;
        if (!loads.positions_done.load(.acquire)) {
            loads.lock();
            defer loads.unlock();
            if (!loads.positions_done.load(.monotonic)) {
                loads.positions_loads += 1;
                if (lexical_segment.validateAndBuildPositionTables(loads.allocator, loads.index)) |tables| {
                    loads.position_tables = tables;
                } else |err| switch (err) {
                    // Not the section's fault: nothing is recorded and a
                    // later call tries again.
                    error.OutOfMemory => return error.OutOfMemory,
                    else => |damage| loads.positions_error = damage,
                }
                loads.positions_done.store(true, .release);
            }
        }
        if (loads.positions_error) |err| return err;
        return loads.position_tables;
    }

    pub fn rootIndex(folder: Folder, root_id: []const u8) ?u16 {
        for (folder.roots, 0..) |root, index| if (std.mem.eql(u8, root.root_id, root_id)) return @intCast(index);
        return null;
    }

    /// Which roots `request` may see: named (or all) and their
    /// `required_labels` held. Owned by `allocator`.
    pub fn allowedRoots(folder: Folder, allocator: std.mem.Allocator, request: Request) ![]bool {
        const allowed = try allocator.alloc(bool, folder.roots.len);
        for (folder.roots, allowed) |root, *flag| {
            var named = request.roots == null;
            if (request.roots) |ids| {
                for (ids) |id| if (std.mem.eql(u8, id, root.root_id)) {
                    named = true;
                };
            }
            flag.* = named and holdsAll(root.required_labels, request.principal_labels);
        }
        return allowed;
    }

    /// The root mask for `request` (`allowed` from `allowedRoots`).
    pub fn mask(folder: Folder, allowed: []const bool) hybrid.RootMask {
        return .{ .document_roots = folder.document_roots, .allowed = allowed, .rooted = folder.every_document_rooted and allowed.len == folder.roots.len };
    }

    /// The ordinal of the root `root_id` when `request` may see it.
    pub fn visibleRoot(folder: Folder, allowed: []const bool, root_id: []const u8) ?u16 {
        const index = folder.rootIndex(root_id) orelse return null;
        return if (allowed[index]) index else null;
    }
};

test "record paths, root lookup and the legacy root" {
    const roots = [_]manifest.RootEntry{
        .{ .root_id = "school", .label = "School", .kind = "icloud", .retain_source = true },
        .{ .root_id = legacy_root_id, .label = "folder", .kind = "local", .retain_source = true },
        .{ .root_id = "home", .label = "Home", .kind = "host", .retain_source = true },
    };
    try std.testing.expectEqual(@as(?u16, 0), rootOfPath(&roots, "school/week.md"));
    try std.testing.expectEqual(@as(?u16, 2), rootOfPath(&roots, "home/a/b.md"));
    try std.testing.expectEqual(@as(?u16, 1), rootOfPath(&roots, "schoolwork/x.md"));
    try std.testing.expectEqual(@as(?u16, 1), rootOfPath(&roots, "notes.md"));
    try std.testing.expectEqual(@as(?u16, null), rootOfPath(roots[0..1], "notes.md"));
    try std.testing.expectEqualStrings("week.md", relativePath(roots[0], "school/week.md"));
    try std.testing.expectEqualStrings("notes.md", relativePath(roots[1], "notes.md"));
    const arena_state = std.testing.allocator;
    const qualified = try recordPath(arena_state, "home", "a.md");
    defer arena_state.free(qualified);
    try std.testing.expectEqualStrings("home/a.md", qualified);
    const bare = try recordPath(arena_state, legacy_root_id, "a.md");
    defer arena_state.free(bare);
    try std.testing.expectEqualStrings("a.md", bare);
}

test "labels pack as a sorted union and split back against the root" {
    const allocator = std.testing.allocator;
    const packed_labels = try packLabels(allocator, &.{ "family", "cloud-ok" }, &.{ "cloud-ok", "adults" });
    defer allocator.free(packed_labels);
    try std.testing.expectEqualStrings("adults\ncloud-ok\nfamily", packed_labels);
    const own = try fileLabels(allocator, packed_labels, &.{"cloud-ok"});
    defer allocator.free(own);
    try std.testing.expectEqual(@as(usize, 2), own.len);
    try std.testing.expectEqualStrings("adults", own[0]);
    try std.testing.expect(holdsAll(&.{ "a", "b" }, &.{ "b", "c", "a" }));
    try std.testing.expect(!holdsAll(&.{ "a", "d" }, &.{ "b", "c", "a" }));
}

test "S6-T48 ruling 44: a term's document frequency counts each document once where one root has more than 64 label sets" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    // Root 0 has one label set more than the groups hold, so its documents
    // are counted at query time; root 1's two documents keep a group.
    const in_exact_root = max_label_sets_per_root + 1;
    const count = in_exact_root + 2;
    const documents = try arena.alloc(hybrid.Document, count);
    const document_roots = try arena.alloc(u16, count);
    const lengths = try arena.alloc(u32, count);
    const values = try arena.alloc(postings.Posting, count);
    for (documents, document_roots, lengths, values, 0..) |*document, *root, *length, *value, i| {
        document.* = .{ .id = "d", .text = "t", .required_labels = if (i < in_exact_root) try std.fmt.allocPrint(arena, "l{d:0>2}", .{i}) else "" };
        root.* = if (i < in_exact_root) 0 else 1;
        length.* = 1;
        value.* = .{ .document_index = @intCast(i), .term_frequency = 1 };
    }
    var terms = [_]postings.TermEntry{.{ .term = "t", .document_frequency = @intCast(count), .postings_start = 0, .postings_length = @intCast(count) }};
    const index = postings.Index{ .terms = &terms, .postings = values, .document_lengths = lengths, .average_document_length = 1, .sorted_terms = true };
    const statistics = try Statistics.build(arena, documents, document_roots, 2, index);
    try std.testing.expectEqual(@as(usize, in_exact_root), statistics.exact_documents.len);
    const view = (try visibleCollection(arena, index, documents, &statistics, true, null, &.{"l00"})).?;
    try std.testing.expectEqual(@as(u32, 3), try documentFrequency(arena, view, index, documents, terms[0]));
}

test "S6-T48: out of memory while the position tables are built is not kept as the section's damage" {
    var arena_state = std.heap.ArenaAllocator.init(std.testing.allocator);
    defer arena_state.deinit();
    const arena = arena_state.allocator();
    var failing = std.testing.FailingAllocator.init(arena, .{ .fail_index = 0 });
    var values = [_]postings.Posting{.{ .document_index = 0, .term_frequency = 1 }};
    var terms = [_]postings.TermEntry{.{ .term = "t", .document_frequency = 1, .postings_start = 0, .postings_length = 1 }};
    var lengths = [_]u32{1};
    const index = postings.Index{ .terms = &terms, .postings = &values, .document_lengths = &lengths, .average_document_length = 1, .sorted_terms = true, .positions = .{ .positions = &.{0}, .offsets = &.{ 1, 0, 0, 0, 0, 1 } } };
    var loads = Loads{ .io = std.testing.io, .allocator = failing.allocator(), .blocks = arena, .documents = &.{}, .index = index };
    const folder = try Folder.build(arena, null, &loads);
    try std.testing.expectError(error.OutOfMemory, folder.positionTables());
    failing.fail_index = std.math.maxInt(usize);
    try std.testing.expect((try folder.positionTables()) != null);
}
