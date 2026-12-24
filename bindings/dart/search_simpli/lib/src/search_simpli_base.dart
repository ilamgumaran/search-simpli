/// `SearchSimpli`: the Dart-facing wrapper over the generated FFI bindings
/// (`bindings_generated.dart`) in `lib/src/bindings_generated.dart`.
/// docs/tasks/S1-T2.md criterion 1.
library;

import 'dart:convert';
import 'dart:ffi';

import 'package:ffi/ffi.dart';

import 'bindings_generated.dart';
import 'contracts.dart';
import 'contracts_version.dart';
import 'folder_contracts.dart';
import 'library_loader.dart';

/// Thrown when an `ss_*` call fails. [message] is `ss_last_error()` at the
/// time of failure (see `zig/include/search_simpli.h`'s error convention).
class SearchSimpliException implements Exception {
  final String message;
  const SearchSimpliException(this.message);

  /// The `SS_ERR_*` name the message carries (contract 2.0.0 spells every
  /// new function's failure `"<function>: SS_ERR_<CODE>: <reason>"`), e.g.
  /// `"SS_ERR_CAPACITY"`; null when the message names none.
  String? get code => RegExp(r'SS_ERR_[A-Z_]+').firstMatch(message)?.group(0);

  @override
  String toString() => 'SearchSimpliException: $message';
}

/// The contract 2.0.0 symbols a library must export for this package,
/// `ss_scan` (2.10.0), and `ss_profile` and `ss_folder_profile` (2.11.0).
const List<String> requiredNewSymbols = [
  'ss_find',
  'ss_outline',
  'ss_read_span',
  'ss_list_files',
  'ss_roots',
  'ss_apply_changes',
  'ss_scan',
  'ss_profile',
  'ss_folder_profile',
];

/// Asserts the library's `ss_version()` is [expectedContractsVersion] and
/// that it exports every contract 2.0.0 symbol; throws
/// [ContractsVersionMismatchException] otherwise, before any other call.
void checkContracts(DynamicLibrary dylib, SearchSimpliBindings bindings) {
  if (!dylib.providesSymbol('ss_version')) {
    throw const ContractsVersionMismatchException(expectedContractsVersion, '(no ss_version)');
  }
  final actualVersion = bindings.ss_version().cast<Utf8>().toDartString();
  if (actualVersion != expectedContractsVersion) {
    throw ContractsVersionMismatchException(expectedContractsVersion, actualVersion);
  }
  final missing = requiredNewSymbols.where((name) => !dylib.providesSymbol(name)).toList();
  if (missing.isNotEmpty) {
    throw ContractsVersionMismatchException(expectedContractsVersion, '$actualVersion without ${missing.join(', ')}');
  }
}

/// Thrown by [SearchSimpli.open] when the native library's
/// `ss_version()` does not match [expectedContractsVersion] — the binding
/// and the engine it was generated from have drifted apart.
class ContractsVersionMismatchException implements Exception {
  final String expected;
  final String actual;
  const ContractsVersionMismatchException(this.expected, this.actual);

  @override
  String toString() =>
      'ContractsVersionMismatchException: '
      'this search_simpli package expects contracts version "$expected" '
      'but the native library reports "$actual" — rebuild the library '
      '(tool/build_native.sh) or update this package.';
}

/// A handle on one published Search Simpli snapshot directory
/// (`ss_open`/`ss_close`), and the query/evidence/status operations over it
/// (`ss_query`/`ss_evidence`/`ss_status`).
///
/// Not thread-safe to close concurrently with any other call on the same
/// instance (matches `search_simpli.h`'s `ss_close` contract); concurrent
/// reads (`query`/`evidence`/`status`) from multiple isolates are fine as
/// long as each isolate has its own `SearchSimpli` instance opened on its
/// own `DynamicLibrary` (FFI handles cannot cross an isolate boundary).
class SearchSimpli {
  final SearchSimpliBindings _bindings;
  final Pointer<ss_handle> _handle;
  bool _closed = false;

  SearchSimpli._(this._bindings, this._handle);

  /// The `contracts/CONTRACTS_VERSION` this package was generated against.
  static const String contractsVersion = expectedContractsVersion;

  /// Opens the published snapshot directory at [snapshotDir] (as written by
  /// `searchd index`/`searchd import-json`/`ss_import_json`).
  ///
  /// Loads the native library via [library] if given, otherwise via
  /// [openSearchSimpliLibrary] (see that function's doc comment for the
  /// resolution order on each platform). Asserts the opened library's
  /// `ss_version()` equals [contractsVersion] (docs/tasks/S1-T2.md
  /// criterion 4) before doing anything else — throws
  /// [ContractsVersionMismatchException] on a mismatch, without touching
  /// [snapshotDir] at all.
  ///
  /// The handle maps the generation's two large section files instead of
  /// reading them and keeps the dictionary and posting lists encoded,
  /// decoding a term or a list when a call asks: after the open 9.1 MiB at
  /// 24,000 small text files of invented words with a number (almost every
  /// term new) and 5.9 MiB at 24,000 files of Zipf-weighted words as in text
  /// (macOS arm64, physical footprint, measured). Calls make it hold more: a
  /// cache of at most 8 MiB, the folded-key map, the scope statistics and the
  /// position tables, 63.6 and 18.7 MiB held after 20,000 one-word queries,
  /// and at the highest point after calls of all kinds 98 MiB on the first and
  /// 54 to 84 MiB on the second, the cache included. It gives them back at
  /// [close]. The index files must stay readable and unchanged while the
  /// handle is open.
  ///
  /// Throws [SearchSimpliException] if `ss_open` fails (missing/corrupt
  /// snapshot, I/O error, out of memory — see `ss_last_error()`).
  factory SearchSimpli.open(String snapshotDir, {DynamicLibrary? library}) {
    final dylib = library ?? openSearchSimpliLibrary();
    final bindings = SearchSimpliBindings(dylib);
    // Contract 2.0.0: a library without the new symbols (an older build) is
    // refused here, with the same exception as a version mismatch.
    checkContracts(dylib, bindings);

    final pathPtr = snapshotDir.toNativeUtf8();
    try {
      final handle = bindings.ss_open(pathPtr.cast());
      if (handle == nullptr) {
        throw SearchSimpliException(bindings.ss_last_error().cast<Utf8>().toDartString());
      }
      return SearchSimpli._(bindings, handle);
    } finally {
      malloc.free(pathPtr);
    }
  }

  static String _lastError(SearchSimpliBindings bindings) =>
      bindings.ss_last_error().cast<Utf8>().toDartString();

  void _checkOpen() {
    if (_closed) {
      throw StateError('search_simpli: this SearchSimpli was already closed');
    }
  }

  /// `ss_status()`: metadata about the opened snapshot.
  SnapshotStatus status() {
    _checkOpen();
    final resultPtr = _bindings.ss_status(_handle);
    if (resultPtr == nullptr) {
      throw SearchSimpliException(_lastError(_bindings));
    }
    try {
      final json = jsonDecode(resultPtr.cast<Utf8>().toDartString());
      return SnapshotStatus.fromJson(json as Map<String, Object?>);
    } finally {
      _bindings.ss_free(resultPtr);
    }
  }

  /// `ss_query()`: runs one query against the opened snapshot and returns
  /// the typed `search_knowledge` result envelope.
  ///
  ///   [queryText]        Must not be empty and must be valid UTF-8 (S2-T11).
  ///                       A Dart [String] is encoded as UTF-8 here, so it
  ///                       always is; if the native side ever reports
  ///                       otherwise (`ss_query` returns NULL with "query_text
  ///                       is not valid UTF-8"), the call throws.
  ///   [queryVector]       Ignored for `RetrievalMode.lexical` and for
  ///                       snapshots with zero vector dimensions; otherwise
  ///                       its length must equal the snapshot's vector
  ///                       dimensions (see [status]). It must be a valid
  ///                       vector: every component finite (no NaN or
  ///                       infinity, including a double too large for a
  ///                       32-bit float) and an L2 norm that fits a 32-bit
  ///                       float (about 1.8e19 at most; all zeros is valid).
  ///                       Otherwise the native call fails and this throws.
  ///                       Lexical mode does not read or check the vector.
  ///   [topK]              Final result count, 1-100.
  ///   [mode]              Default `RetrievalMode.hybrid`.
  ///   [candidateK]        Default 100 on the native side; must be >= topK
  ///                       and <= 10000 when given.
  ///   [pathPrefix]        Restricts results to chunks whose path starts
  ///                       with this prefix.
  ///   [principalLabels]   A chunk is only returned if the caller holds
  ///                       every one of its required labels.
  ///   [roots]             Contract 2.0.0: only chunks of these roots are
  ///                       candidates (BM25 counts over the visible scope);
  ///                       null = every root, the 1.x behaviour.
  ///   [profile]           Contract 1.2.0: `true` adds per-phase timings
  ///                       ([SearchKnowledgeResult.profile]); `false` (the
  ///                       default) sends no option and reads no clock.
  ///   [searchField]       Defaults to content. Filename or both requires an
  ///                       explicit lexical [mode]; profiling those modes is
  ///                       currently unsupported by the native contract.
  ///   [perFile]           Contract 2.13.0: 1-5, default 1 (null sends
  ///                       nothing). Under both, up to this many passages
  ///                       of one file, each at least half the body score
  ///                       of the file's best, following the file's first
  ///                       result with [SearchResultItem.sameFileRank];
  ///                       [topK] counts results. No effect under content
  ///                       and filename. Outside 1-5 the native call
  ///                       refuses it and this throws.
  ///   [collapse]          Contract 2.13.0: [Collapse.exact] keeps the
  ///                       best-ranked of results whose passages are equal
  ///                       after the whitespace rule; it lists the copies in
  ///                       scope in [SearchResultItem.alsoIn]. Null sends
  ///                       nothing (none). Applied before [perFile]. No
  ///                       effect under filename; a result found by its
  ///                       name or title alone takes no part. With a query
  ///                       vector a result the vector channel ranked takes
  ///                       part too, and its copies need not match either
  ///                       channel.
  ///
  /// The result's `warnings` and `request` (contract 1.2.0) are always set.
  SearchKnowledgeResult query(
    String queryText, {
    List<double>? queryVector,
    int topK = 10,
    RetrievalMode? mode,
    int? candidateK,
    String? pathPrefix,
    List<String>? principalLabels,
    bool profile = false,
    SearchField? searchField,
    List<String>? roots,
    int? perFile,
    Collapse? collapse,
  }) {
    _checkOpen();

    if (searchField != null && searchField != SearchField.content && mode != RetrievalMode.lexical) {
      throw ArgumentError('filename search requires an explicit lexical mode');
    }
    if (searchField != null && searchField != SearchField.content && profile) {
      throw ArgumentError('profile is not supported for filename search');
    }

    final options = <String, Object?>{
      if (mode != null) 'retrieval_mode': mode.toJson(),
      if (candidateK != null) 'candidate_k': candidateK,
      if (pathPrefix != null) 'path_prefix': pathPrefix,
      if (principalLabels != null) 'principal_labels': principalLabels,
      if (profile) 'profile': true,
      if (searchField != null) 'search_field': searchField.toJson(),
      if (roots != null) 'roots': roots,
      if (perFile != null) 'per_file': perFile,
      if (collapse != null) 'collapse': collapse.toJson(),
    };
    final optionsJson = options.isEmpty ? null : jsonEncode(options);

    final queryTextPtr = queryText.toNativeUtf8();
    final optionsPtr = optionsJson?.toNativeUtf8();
    Pointer<Float> vectorPtr = nullptr;
    if (queryVector != null && queryVector.isNotEmpty) {
      vectorPtr = malloc<Float>(queryVector.length);
      for (var i = 0; i < queryVector.length; i++) {
        vectorPtr[i] = queryVector[i];
      }
    }

    try {
      final resultPtr = _bindings.ss_query(
        _handle,
        queryTextPtr.cast(),
        vectorPtr,
        queryVector?.length ?? 0,
        topK,
        optionsPtr?.cast() ?? nullptr,
      );
      if (resultPtr == nullptr) {
        throw SearchSimpliException(_lastError(_bindings));
      }
      try {
        final json = jsonDecode(resultPtr.cast<Utf8>().toDartString());
        return SearchKnowledgeResult.fromJson(json as Map<String, Object?>);
      } finally {
        _bindings.ss_free(resultPtr);
      }
    } finally {
      malloc.free(queryTextPtr);
      if (optionsPtr != null) malloc.free(optionsPtr);
      if (vectorPtr != nullptr) malloc.free(vectorPtr);
    }
  }

  /// `ss_evidence()`: looks up stored chunks by id, in the same order as
  /// [ids]. An unknown or unauthorized id comes back with `found: false`
  /// rather than failing the whole call. Since contract 2.0.0 the lookup
  /// goes through the scope ([roots], [principalLabels]) and a found chunk
  /// carries `rootId`, `sectionPath` and `neighbours`.
  List<EvidenceChunk> evidence(
    List<String> ids, {
    String? pathPrefix,
    List<String>? principalLabels,
    List<String>? roots,
  }) {
    _checkOpen();

    final idsJson = jsonEncode({
      'ids': ids,
      if (pathPrefix != null) 'path_prefix': pathPrefix,
      if (principalLabels != null) 'principal_labels': principalLabels,
      if (roots != null) 'roots': roots,
    });

    final idsPtr = idsJson.toNativeUtf8();
    try {
      final resultPtr = _bindings.ss_evidence(_handle, idsPtr.cast());
      if (resultPtr == nullptr) {
        throw SearchSimpliException(_lastError(_bindings));
      }
      try {
        final json = jsonDecode(resultPtr.cast<Utf8>().toDartString());
        return (json as List<Object?>)
            .map((e) => EvidenceChunk.fromJson(e! as Map<String, Object?>))
            .toList(growable: false);
      } finally {
        _bindings.ss_free(resultPtr);
      }
    } finally {
      malloc.free(idsPtr);
    }
  }

  // ------------------------------------------------ contract 2.0.0 reads --

  /// Runs one `request -> JSON object` call (the 2.0.0 functions all share
  /// this shape) and decodes the result.
  Map<String, Object?> _call(
    Pointer<Char> Function(Pointer<ss_handle>, Pointer<Char>) function,
    Map<String, Object?> request,
  ) {
    _checkOpen();
    final requestPtr = jsonEncode(request).toNativeUtf8();
    try {
      final resultPtr = function(_handle, requestPtr.cast());
      if (resultPtr == nullptr) {
        throw SearchSimpliException(_lastError(_bindings));
      }
      try {
        return jsonDecode(resultPtr.cast<Utf8>().toDartString()) as Map<String, Object?>;
      } finally {
        _bindings.ss_free(resultPtr);
      }
    } finally {
      malloc.free(requestPtr);
    }
  }

  /// `ss_find()`: the search box over the visible scope. A [query] in double
  /// quotes is a phrase and a trailing `*` makes a prefix query, whatever
  /// [mode] says. [pageSize] is 1-100 (default 20); pass the previous
  /// result's `nextCursor` as [cursor] for the next page (a cursor from
  /// another generation fails with `SS_ERR_INVALID_ARGUMENT` "stale
  /// cursor"). [pathPrefix] is root-relative. Throws
  /// [SearchSimpliException] (with its `code`) on a refusal: an empty
  /// query, a misplaced `*`, a page size out of range, a bad cursor
  /// (`SS_ERR_INVALID_ARGUMENT`), or a phrase over a generation without
  /// positions / a prefix over 1,000 terms (`SS_ERR_CAPACITY`).
  FindResult find(
    String query, {
    FindMode? mode,
    List<String>? roots,
    List<String>? principalLabels,
    String? pathPrefix,
    int? pageSize,
    String? cursor,
  }) =>
      FindResult.fromJson(_call(_bindings.ss_find, {
        'query': query,
        if (mode != null) 'mode': mode.wire,
        if (roots != null) 'roots': roots,
        if (principalLabels != null) 'principal_labels': principalLabels,
        if (pathPrefix != null) 'path_prefix': pathPrefix,
        if (pageSize != null) 'page_size': pageSize,
        if (cursor != null) 'cursor': cursor,
      }));

  /// `ss_scan()` (contract 2.10.0): every line of the visible files that
  /// holds [pattern] ([ScanMode.literal], the default) or matches it
  /// ([ScanMode.regex], the subset of `docs/scan.md`), in root, path and
  /// line order. Read-only. [caseMode] defaults to [ScanCase.smart];
  /// [wholeWord] needs a non-word code point (or the line's edge) on each
  /// side of a match, and `_` is not a word code point. [nameGlob] matches
  /// the file name (`*`, `?`); [pathPrefix] is root-relative. [contextLines]
  /// 0-20 (default 0), [maxHitsPerFile] 1-1000 (default 50), [pageSize]
  /// 1-100 lines (default 20), [timeBudgetMs] 1-30000 (default 2000): a page
  /// that runs out of time ends with `stopped` [ScanStopped.time] and a
  /// `nextCursor` to pass back as [cursor].
  ///
  /// Throws [SearchSimpliException] on a refusal: a pattern outside the
  /// subset ("pattern not supported at byte N: ...") or a field out of range
  /// (`SS_ERR_INVALID_ARGUMENT`), a cursor from another generation ("stale
  /// cursor") or request, a generation without source bytes, or one line
  /// longer to search than [timeBudgetMs] (`SS_ERR_CAPACITY`).
  ScanResult scan(
    String pattern, {
    ScanMode? mode,
    ScanCase? caseMode,
    bool? wholeWord,
    List<String>? roots,
    List<String>? principalLabels,
    String? pathPrefix,
    String? nameGlob,
    int? contextLines,
    int? maxHitsPerFile,
    int? pageSize,
    String? cursor,
    int? timeBudgetMs,
  }) =>
      ScanResult.fromJson(_call(_bindings.ss_scan, {
        'pattern': pattern,
        if (mode != null) 'mode': mode.wire,
        if (caseMode != null) 'case': caseMode.wire,
        if (wholeWord != null) 'whole_word': wholeWord,
        if (roots != null) 'roots': roots,
        if (principalLabels != null) 'principal_labels': principalLabels,
        if (pathPrefix != null) 'path_prefix': pathPrefix,
        if (nameGlob != null) 'name_glob': nameGlob,
        if (contextLines != null) 'context_lines': contextLines,
        if (maxHitsPerFile != null) 'max_hits_per_file': maxHitsPerFile,
        if (pageSize != null) 'page_size': pageSize,
        if (cursor != null) 'cursor': cursor,
        if (timeBudgetMs != null) 'time_budget_ms': timeBudgetMs,
      }));

  /// `ss_profile()` (contract 2.11.0): what one file holds without reading
  /// it: kind, size, lines, scripts, title, headings, terms, dates, numbers,
  /// table shape, modified time, content hash and exact copies in scope.
  /// Read-only. [ProfileResult.profile] is null, with a `not_profiled`
  /// warning, for a pending file or one whose bytes an index without the
  /// profile section does not keep. Throws [SearchSimpliException] with
  /// `SS_ERR_NOT_FOUND` for an unknown or hidden file (as [outline]).
  ProfileResult profile(String rootId, String path, {List<String>? roots, List<String>? principalLabels}) =>
      ProfileResult.fromJson(_call(_bindings.ss_profile, {
        'root_id': rootId,
        'path': path,
        if (roots != null) 'roots': roots,
        if (principalLabels != null) 'principal_labels': principalLabels,
      }));

  /// `ss_folder_profile()` (contract 2.11.0): counts over the files
  /// [listFiles] gives for the same scope: by kind, first script and top
  /// folder, the date range, the scope's 20 terms and exact copies.
  /// [pathPrefix] narrows the files counted, never the terms' N and df.
  FolderProfileResult folderProfile({List<String>? roots, String? pathPrefix, List<String>? principalLabels}) =>
      FolderProfileResult.fromJson(_call(_bindings.ss_folder_profile, {
        if (roots != null) 'roots': roots,
        if (pathPrefix != null) 'path_prefix': pathPrefix,
        if (principalLabels != null) 'principal_labels': principalLabels,
      }));

  /// `ss_outline()`: a file's headings and front matter. Throws
  /// [SearchSimpliException] with `SS_ERR_NOT_FOUND` for an unknown, hidden
  /// or not retained file and `SS_ERR_CAPACITY` when the generation keeps no
  /// source bytes.
  OutlineResult outline(String rootId, String path, {List<String>? roots, List<String>? principalLabels}) =>
      OutlineResult.fromJson(_call(_bindings.ss_outline, {
        'root_id': rootId,
        'path': path,
        if (roots != null) 'roots': roots,
        if (principalLabels != null) 'principal_labels': principalLabels,
      }));

  /// `ss_read_span()`: lines [startLine]..[endLine] (1-based, inclusive) of
  /// one file, byte for byte, with up to 20 [contextLines] on each side; at
  /// most 400 lines and 256 KiB in all (else `SS_ERR_CAPACITY`).
  SpanResult readSpan(
    String rootId,
    String path,
    int startLine,
    int endLine, {
    int contextLines = 0,
    List<String>? roots,
    List<String>? principalLabels,
  }) =>
      SpanResult.fromJson(_call(_bindings.ss_read_span, {
        'root_id': rootId,
        'path': path,
        'start_line': startLine,
        'end_line': endLine,
        'context_lines': contextLines,
        if (roots != null) 'roots': roots,
        if (principalLabels != null) 'principal_labels': principalLabels,
      }));

  /// `ss_list_files()`: the visible indexed and pending files, by root then
  /// path, [pageSize] 1-1000 (default 100) per call.
  FileListResult listFiles({
    String? rootId,
    String? pathPrefix,
    FileStatus? status,
    int? pageSize,
    String? cursor,
    List<String>? roots,
    List<String>? principalLabels,
  }) =>
      FileListResult.fromJson(_call(_bindings.ss_list_files, {
        if (rootId != null) 'root_id': rootId,
        if (pathPrefix != null) 'path_prefix': pathPrefix,
        if (status != null) 'status': status.wire,
        if (pageSize != null) 'page_size': pageSize,
        if (cursor != null) 'cursor': cursor,
        if (roots != null) 'roots': roots,
        if (principalLabels != null) 'principal_labels': principalLabels,
      }));

  /// `ss_roots()`: the visible roots and their file, document and pending
  /// counts; [roots] narrows them as in every other call.
  RootsResult roots({List<String>? roots, List<String>? principalLabels}) => RootsResult.fromJson(_call(_bindings.ss_roots, {
        if (roots != null) 'roots': roots,
        if (principalLabels != null) 'principal_labels': principalLabels,
      }));

  /// `ss_apply_changes()`: publishes one new generation in [dirPath]
  /// (created if missing) from host-fed [changes] (implementation section
  /// 6: `{"expect_generation"?, "roots"?, "changes": [...]}`), unless the
  /// call changes nothing: then nothing is written, the report's
  /// [ApplyChangesReport.published] is false and its generation is the one
  /// that stays current (contract 2.12.0), the number to send as
  /// `expect_generation` next. Static, like
  /// [indexFolder]: it writes a directory, not an open handle; close and
  /// reopen a [SearchSimpli] on [dirPath] to read the new generation.
  ///
  /// The write maps the previous generation's four section files read-only
  /// for as long as it runs and unmaps them before it publishes. So, as
  /// while a handle is open, nothing may rewrite, truncate, restore or sync
  /// those files in place **while a write is running**; a host that closes
  /// its handle around every write and leaves the folder alone meets this
  /// already (`docs/generation-lifecycle.md`, "The rule for a host"). The
  /// scratch files of a write over an existing index (below) are mapped the
  /// same way, and a read error of the storage on any mapped file ends the
  /// process.
  ///
  /// A write over an existing index writes the new generation's lexical and
  /// documents sections once, each to a file in [dirPath] that it then renames
  /// into place, so it needs free space in that folder for the new generation
  /// once, as package 0.13.6 did (0.13.7 needed it twice). While it runs the
  /// folder holds up to two files named `ss-tmp-<16 hex digits>.part`, each up
  /// to the size of one section (92 MB together at the twelfth call of 2,000
  /// small files of a term-heavy series, 190 MB for larger files, on a Mac);
  /// a kill or a power loss can leave them and the next write removes up to
  /// 64 names of exactly that shape a write (a kill leaves at most two), so
  /// never give a file of your own such a name, and never delete, move,
  /// replace or sync one while a write may be running. From 0.13.10, every
  /// temporary the publish renames (a section's, the manifest's, the source,
  /// state, profile and file-name files', the copy's own) is known by
  /// identity: the file is kept open from its sync until the look before the
  /// manifest is written (a descriptor that holds a file keeps its inode
  /// number from any other file, which some Linux file systems otherwise
  /// give to the next file at once), the temporary's name must hold it just
  /// before the rename and the final name just after it, and each file
  /// renamed into place is looked at once more just before the manifest is
  /// written. A file whose size after the write is not the bytes written is
  /// another file. A file put at one of those names by anyone else is never
  /// published when the write succeeds: the engine publishes its own bytes,
  /// written again from memory once, and a second mismatch fails the write
  /// cleanly (for a file other than the manifest, the previous generation
  /// whole; once a foreign file has taken the manifest's name by its
  /// replacing rename, a write that then fails leaves that file at the name,
  /// or none, and the index must be rebuilt). The pointer file is always a
  /// replacing rename, written after the manifest, so a second mismatch
  /// there fails a write whose generation is already published. A second
  /// name of the engine's file (a hard link) counts as another file. The
  /// identity is checked, not the bytes: a file changed in place, or put at
  /// a canonical name or at the manifest after the last look, is found by
  /// the checksum the manifest records for it when that file is next read:
  /// the documents and lexical sections at the next open (which fails), the
  /// file-name sections at the open or the first file-name query, the source
  /// section at its first read (read_span and outline answer CAPACITY) and
  /// at the next write (which fails), the state section only at the next
  /// write (which fails), and the profile section at each use (a damaged one
  /// is ignored and the next write writes it anew); the write may have
  /// reported success. A host that replaces files is still breaking the
  /// rule, which is unchanged for every such name.
  /// Keep [dirPath] out of iCloud Drive and out of any folder a tool syncs or
  /// backs up while a write runs. Names of exactly 16 hexadecimal digits left
  /// by 0.13.7 and earlier are not removed by the engine; delete them while
  /// no write runs. On a disk with less free space the write can fail with a
  /// [SearchSimpliException] whose message names `NoSpaceLeft`; nothing is
  /// published, the previous generation is whole, and a later write may
  /// succeed once space is freed.
  ///
  /// Throws [ContractsVersionMismatchException] for a library without the
  /// 2.0.0 symbols, and [SearchSimpliException] for a refused request
  /// (`SS_ERR_INVALID_ARGUMENT`, nothing published: e.g. "stale: generation
  /// is M"), a batch over its caps (`SS_ERR_CAPACITY`) or another writer
  /// holding the lock (`SS_ERR_IO`).
  static ApplyChangesReport applyChanges(
    String dirPath,
    Map<String, Object?> changes, {
    ApplyChangesOptions options = const ApplyChangesOptions(),
    DynamicLibrary? library,
  }) {
    final dylib = library ?? openSearchSimpliLibrary();
    final bindings = SearchSimpliBindings(dylib);
    checkContracts(dylib, bindings);
    final dirPtr = dirPath.toNativeUtf8();
    final changesPtr = jsonEncode(changes).toNativeUtf8();
    final optsPtr = jsonEncode(options.toJson()).toNativeUtf8();
    try {
      final resultPtr = bindings.ss_apply_changes(dirPtr.cast(), changesPtr.cast(), optsPtr.cast());
      if (resultPtr == nullptr) {
        throw SearchSimpliException(_lastError(bindings));
      }
      try {
        return ApplyChangesReport.fromJson(jsonDecode(resultPtr.cast<Utf8>().toDartString()) as Map<String, Object?>);
      } finally {
        bindings.ss_free(resultPtr);
      }
    } finally {
      malloc.free(dirPtr);
      malloc.free(changesPtr);
      malloc.free(optsPtr);
    }
  }

  /// Frees the native handle (`ss_close`). Safe to call at most once; a
  /// second call throws [StateError] rather than double-freeing.
  void close() {
    _checkOpen();
    _bindings.ss_close(_handle);
    _closed = true;
  }

  /// `ss_index_folder()`: indexes the folder at [folderPath] and atomically
  /// publishes (or updates; an update that changes nothing publishes nothing
  /// and its [IndexFolderReport.published] is false) a lexical-only snapshot into
  /// [dirPath] (created, including parent directories, if missing) —
  /// exactly what `searchd index` does. Returns the typed
  /// [IndexFolderReport] (docs/tasks/S1-T4.md criterion 1).
  ///
  /// A static method rather than an instance method, deliberately: it takes
  /// a directory path, not an open [SearchSimpli] handle, the same shape as
  /// [importSnapshotJson] and `ss_index_folder` itself — an already-open
  /// handle is a read-only view of one immutable generation and has nothing
  /// to contribute to publishing a new one (see the S1-T3 tester's verdict,
  /// `docs/tasks/S1-T3.md` criterion 1, and `ss_index_folder`'s doc comment
  /// in `zig/include/search_simpli.h`).
  ///
  /// **What the call does to [dirPath], and what the host must do.** With
  /// `update: true` it takes the path of [applyChanges], and every duty
  /// stated on that method's comment holds for [dirPath] the same way (read
  /// it: it is not repeated). In short: the call maps the previous
  /// generation's section files read-only and writes the new generation's two
  /// large sections to files named `ss-tmp-<16 hex digits>.part` in
  /// [dirPath] that it renames into place, so it needs free space for the new
  /// generation once; nothing else may write, delete, move, replace or sync a
  /// file in [dirPath] while a write may run; never give a file of your own
  /// a name of that shape; a kill can leave such names and the next write that
  /// takes the writer lease (this call with `update: true`, and
  /// [applyChanges]) removes up to 64 of them; keep [dirPath] out of iCloud
  /// Drive and any folder a tool syncs or backs up. A full rebuild makes
  /// temporaries of the same name shape too, so the same duties hold.
  ///
  /// [options.update] (default `false`) selects a full rebuild (always
  /// publishing the next free generation) or an incremental update
  /// (content-hash reuse, tombstoned deletions) — see
  /// docs/incremental-indexing.md. Throws [SearchSimpliException] if
  /// `ss_index_folder` fails (missing/unreadable [folderPath], an
  /// unrecognized `options.analyzer`, or — with `options.update: true` —
  /// [dirPath] already holding a snapshot published with a different
  /// analyzer — see `ss_last_error()`).
  static IndexFolderReport indexFolder(
    String dirPath,
    String folderPath, {
    IndexFolderOptions options = const IndexFolderOptions(),
    DynamicLibrary? library,
  }) => indexFolderWithAllocator(
    dirPath,
    folderPath,
    options: options,
    library: library,
  );
}

/// Publishes [bytesJson] (neutral interchange JSON,
/// `contracts/snapshot-interchange.schema.json`; build it with
/// `SnapshotInterchangeV1`) as a new generation under [dirPath] —
/// `ss_import_json`, exactly what `searchd import-json` does. Its
/// `analyzer_id` is `"ascii-alnum-v1"` or, since contract 1.1.0,
/// `"analyzer-v2"` (Unicode: see `InterchangeAnalyzer`). Returns the
/// published generation number (>= 1).
///
/// The payload's `generation` is the number published and must be above the
/// highest generation [dirPath] has any trace of (since 0.10.0). At or below
/// it, this throws [SearchSimpliException] with the message
/// `ss_import_json: StaleGeneration: generation N is not above M, ...` (the
/// floor `M` and its traces named; `code` is null, as for every import
/// failure) and nothing on disk changes, but for one case: in a directory
/// with no `WRITER.LOCK` yet (a copied one, say), taking the lock creates it,
/// empty, as for every refusal under the lock. Renumber above `M` and retry.
///
/// A free function, not a [SearchSimpli] method, because it takes a
/// directory path rather than an open handle (mirrors
/// `search_simpli.h`'s own free-standing `ss_import_json`).
int importSnapshotJson(
  String dirPath,
  String bytesJson, {
  DynamicLibrary? library,
}) {
  final dylib = library ?? openSearchSimpliLibrary();
  final bindings = SearchSimpliBindings(dylib);

  final dirPtr = dirPath.toNativeUtf8();
  final bytesUnit8 = utf8.encode(bytesJson);
  final bytesPtr = malloc<Uint8>(bytesUnit8.length);
  bytesPtr.asTypedList(bytesUnit8.length).setAll(0, bytesUnit8);

  try {
    final generation = bindings.ss_import_json(
      dirPtr.cast(),
      bytesPtr.cast(),
      bytesUnit8.length,
    );
    if (generation < 0) {
      throw SearchSimpliException(
        bindings.ss_last_error().cast<Utf8>().toDartString(),
      );
    }
    return generation;
  } finally {
    malloc.free(dirPtr);
    malloc.free(bytesPtr);
  }
}

/// Package-private seam behind [SearchSimpli.indexFolder] (S1-T18): not
/// exported from `search_simpli.dart`. Tests import it from `src/` to count
/// native allocations with their own [Allocator].
IndexFolderReport indexFolderWithAllocator(
  String dirPath,
  String folderPath, {
  IndexFolderOptions options = const IndexFolderOptions(),
  DynamicLibrary? library,
  Allocator allocator = malloc,
}) {
  final dylib = library ?? openSearchSimpliLibrary();
  final bindings = SearchSimpliBindings(dylib);

  // S2-T14: encode the options first. An invalid `keepGenerations` throws
  // ArgumentError here, before any native string exists to leak.
  final optionsJson = jsonEncode(options.toJson());
  final dirPtr = dirPath.toNativeUtf8(allocator: allocator);
  final folderPtr = folderPath.toNativeUtf8(allocator: allocator);
  final optsPtr = optionsJson.toNativeUtf8(allocator: allocator);
  try {
    final resultPtr = bindings.ss_index_folder(
      dirPtr.cast(),
      folderPtr.cast(),
      optsPtr.cast(),
    );
    if (resultPtr == nullptr) {
      throw SearchSimpliException(
        bindings.ss_last_error().cast<Utf8>().toDartString(),
      );
    }
    try {
      final json = jsonDecode(resultPtr.cast<Utf8>().toDartString());
      return IndexFolderReport.fromJson(json as Map<String, Object?>);
    } finally {
      bindings.ss_free(resultPtr);
    }
  } finally {
    allocator.free(dirPtr);
    allocator.free(folderPtr);
    allocator.free(optsPtr);
  }
}
