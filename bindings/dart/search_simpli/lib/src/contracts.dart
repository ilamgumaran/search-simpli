/// Typed Dart mirrors of the JSON shapes `search_simpli.h`'s `ss_status`,
/// `ss_query`, and `ss_evidence` return.
///
/// These are a contracts mirror in the same sense as
/// `simpli-helper/packages/vizhi_core/lib/src/search/contracts/
/// search_knowledge_result.dart`: field names and JSON keys line up field
/// for field with `contracts/search-tool.schema.json` (snake_case on the
/// wire, camelCase in Dart), because `ss_query`'s JSON is byte-for-byte the
/// same `search_knowledge` `result` object the JSON-RPC service returns
/// (`zig/include/search_simpli.h`'s "JSON shapes" section). A future app
/// consumer (simpli-helper M12-T0) can convert one of these to the other
/// with a field-for-field copy; this package does not depend on
/// `vizhi_core` itself.
library;

import 'folder_contracts.dart';

/// `ss_status()`'s JSON object. Since contract 2.0.0 every count is over
/// the default scope (every root, no principal labels) and the object also
/// carries [files] through [chunkers]; they are null only when parsing a
/// 1.x object. Contract 2.1.0 adds [source].
class SnapshotStatus {
  final bool ready;
  final int generation;
  final String analyzerId;
  final String embeddingModelId;
  final int vectorDimensions;
  final int documents;
  final int terms;
  final int postings;
  final String? filenamePolicyId;
  final int? files;
  final int? pending;
  final bool? truncated;
  final List<RootInfo>? roots;
  final List<FileRef>? pendingPaths;
  final bool? hasSource;
  final bool? hasPositions;
  final List<String>? chunkers;

  /// Contract 2.1.0 (S4-T1, the lazy open): the source section's state,
  /// read without loading it: `absent` (none bound), `unverified` (bound,
  /// not read yet: `open` no longer reads it), `verified` (read and
  /// checked by a `readSpan`, `outline` or `listFiles` that needed it) or
  /// `unavailable` (lost or damaged: those calls answer `SS_ERR_CAPACITY`).
  /// Null when parsing an older object.
  final String? source;

  const SnapshotStatus({
    required this.ready,
    required this.generation,
    required this.analyzerId,
    required this.embeddingModelId,
    required this.vectorDimensions,
    required this.documents,
    required this.terms,
    required this.postings,
    this.filenamePolicyId,
    this.files,
    this.pending,
    this.truncated,
    this.roots,
    this.pendingPaths,
    this.hasSource,
    this.hasPositions,
    this.chunkers,
    this.source,
  });

  factory SnapshotStatus.fromJson(Map<String, Object?> json) => SnapshotStatus(
        ready: json['ready']! as bool,
        generation: json['generation']! as int,
        analyzerId: json['analyzer_id']! as String,
        embeddingModelId: json['embedding_model_id']! as String,
        vectorDimensions: json['vector_dimensions']! as int,
        documents: json['documents']! as int,
        terms: json['terms']! as int,
        postings: json['postings']! as int,
        filenamePolicyId: json['filename_policy_id'] as String?,
        files: json['files'] as int?,
        pending: json['pending'] as int?,
        truncated: json['truncated'] as bool?,
        roots: (json['roots'] as List<Object?>?)?.map((e) => RootInfo.fromJson(e! as Map<String, Object?>)).toList(growable: false),
        pendingPaths: (json['pending_paths'] as List<Object?>?)?.map((e) => FileRef.fromJson(e! as Map<String, Object?>)).toList(growable: false),
        hasSource: json['has_source'] as bool?,
        hasPositions: json['has_positions'] as bool?,
        chunkers: (json['chunkers'] as List<Object?>?)?.map((e) => e! as String).toList(growable: false),
        source: json['source'] as String?,
      );

  Map<String, Object?> toJson() => {
        'ready': ready,
        'generation': generation,
        'analyzer_id': analyzerId,
        'embedding_model_id': embeddingModelId,
        'vector_dimensions': vectorDimensions,
        'documents': documents,
        'terms': terms,
        'postings': postings,
        if (filenamePolicyId != null) 'filename_policy_id': filenamePolicyId,
        if (files != null) 'files': files,
        if (pending != null) 'pending': pending,
        if (truncated != null) 'truncated': truncated,
        if (roots != null) 'roots': roots!.map((r) => r.toJson()).toList(),
        if (pendingPaths != null) 'pending_paths': pendingPaths!.map((r) => r.toJson()).toList(),
        if (hasSource != null) 'has_source': hasSource,
        if (hasPositions != null) 'has_positions': hasPositions,
        if (chunkers != null) 'chunkers': chunkers,
        if (source != null) 'source': source,
      };

  @override
  String toString() =>
      'SnapshotStatus(generation: $generation, documents: $documents)';
}

/// How `ss_query` retrieved its `results`.
enum RetrievalMode {
  lexical,
  vector,
  hybrid;

  String toJson() => name;

  static RetrievalMode fromJson(String value) =>
      RetrievalMode.values.byName(value);
}

/// Searchable field selection (contract 1.3.0). `content` preserves the
/// legacy query behavior and is the default.
enum SearchField {
  content,
  filename,
  both;

  String toJson() => name;

  static SearchField fromJson(String value) => SearchField.values.byName(value);
}

/// `collapse` (contract 2.13.0, CAP-26 FR-44): `none` keeps every result;
/// `exact` keeps the best-ranked of results whose passages are equal after
/// the whitespace rule (each run of tab, line feed, vertical tab, form feed,
/// carriage return and space is one space; the ends are trimmed). Only
/// passages whose text matched the query take part: no effect under
/// `filename`, and a result found by its file name or title alone is never
/// collapsed nor listed in another's `alsoIn`. Under one ranking channel a
/// copy is always a passage whose text matched the query; with a query vector
/// a result the vector channel ranked takes part too, and its copies need not
/// match either channel.
enum Collapse {
  none,
  exact;

  String toJson() => name;

  static Collapse fromJson(String value) => Collapse.values.byName(value);
}

/// One entry of [SearchResultItem.alsoIn] (contract 2.13.0): another passage
/// in the request's scope that is a copy of the result's.
class AlsoInEntry {
  final String rootId;
  final String path;
  final int startLine;
  final int endLine;

  const AlsoInEntry({
    required this.rootId,
    required this.path,
    required this.startLine,
    required this.endLine,
  });

  factory AlsoInEntry.fromJson(Map<String, Object?> json) => AlsoInEntry(
    rootId: json['root_id']! as String,
    path: json['path']! as String,
    startLine: json['start_line']! as int,
    endLine: json['end_line']! as int,
  );

  Map<String, Object?> toJson() => {
    'root_id': rootId,
    'path': path,
    'start_line': startLine,
    'end_line': endLine,
  };

  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      (other is AlsoInEntry &&
          other.rootId == rootId &&
          other.path == path &&
          other.startLine == startLine &&
          other.endLine == endLine);

  @override
  int get hashCode => Object.hash(rootId, path, startLine, endLine);

  @override
  String toString() => 'AlsoInEntry($rootId:$path:$startLine-$endLine)';
}

/// `search_knowledge`'s `authorization` object.
class SearchAuthorization {
  final String semantics;
  final int principalLabelCount;

  const SearchAuthorization({
    required this.semantics,
    required this.principalLabelCount,
  });

  factory SearchAuthorization.fromJson(Map<String, Object?> json) =>
      SearchAuthorization(
        semantics: json['semantics']! as String,
        principalLabelCount: json['principal_label_count']! as int,
      );

  Map<String, Object?> toJson() => {
    'semantics': semantics,
    'principal_label_count': principalLabelCount,
  };
}

/// `search_knowledge`'s `index` object.
class SearchIndexInfo {
  final int version;
  final int generation;
  final String analyzerId;
  final String embeddingModelId;

  /// `index.root` in `contracts/search-tool.schema.json` — the indexed
  /// folder's root path. Schema-optional: the engine does not emit it
  /// today (docs/tasks/S1-T4.md criterion 4), so this is `null` for every
  /// snapshot `ss_query` currently produces; the field exists so a future
  /// engine that does emit it round-trips through `fromJson`/`toJson`
  /// without silently dropping it.
  final String? root;

  const SearchIndexInfo({
    required this.version,
    required this.generation,
    required this.analyzerId,
    required this.embeddingModelId,
    this.root,
  });

  factory SearchIndexInfo.fromJson(Map<String, Object?> json) =>
      SearchIndexInfo(
        version: json['version']! as int,
        generation: json['generation']! as int,
        analyzerId: json['analyzer_id']! as String,
        embeddingModelId: json['embedding_model_id']! as String,
        root: json['root'] as String?,
      );

  Map<String, Object?> toJson() => {
    'version': version,
    'generation': generation,
    'analyzer_id': analyzerId,
    'embedding_model_id': embeddingModelId,
    if (root != null) 'root': root,
  };
}

/// `search_knowledge`'s `retrieval` object.
class SearchRetrieval {
  final RetrievalMode mode;
  final int vectorDimensions;
  final SearchAuthorization authorization;

  /// `retrieval.vector_mode` — the vector projection/model family in use
  /// (e.g. `"neural"`, `"cooccurrence"`). Schema-optional and not emitted by
  /// the engine today (docs/tasks/S1-T4.md criterion 4); see [SearchIndexInfo.root].
  final String? vectorMode;

  /// `retrieval.candidate_k` — the candidate pool size actually used for
  /// this query. Schema-optional and not emitted by the engine today.
  final int? candidateK;

  /// `retrieval.embedding` — an open object describing the query embedding
  /// (or explicit JSON `null`). Schema-optional and not emitted by the
  /// engine today; kept as a raw map, like [SearchResultItem.ranking].
  final Map<String, Object?>? embedding;
  final SearchField? searchField;
  final String? filenamePolicyId;

  /// `retrieval.title_policy_id` (contract 2.3.0, `"title-field-v1"`):
  /// present whenever the lexical channel ran under `content` or `both`, so
  /// a file's folder names and file stem took part in the ranking
  /// (`docs/title-field-v1.md`). Null on a 2.2.0 result, in `vector` mode
  /// and under `filename`.
  final String? titlePolicyId;

  /// `retrieval.fuzzy_policy_id` (contract 2.4.0, `"fuzzy-v1"`): present
  /// whenever the lexical channel ran under `content` or `both` on an
  /// `analyzer-v2` index, so a query word no file holds was also searched as
  /// its nearest spellings (`docs/fuzzy-v1.md`). Null on a 2.3.0 result, in
  /// `vector` mode and under `filename`.
  final String? fuzzyPolicyId;

  /// `retrieval.fold_policy_id` (contract 2.5.0; `"fold-groups-v2"` since
  /// 2.6.0, `"fold-groups-v3"` since 2.7.0): present whenever the lexical
  /// channel ran under `content` or `both` on an `analyzer-v2` index, so a query word was also searched as
  /// the words that share its fold key: accents, case and compatibility
  /// forms, an English plural, seven Tamil suffixes (`docs/fold-groups-v1.md`);
  /// and, since 2.6.0, as its `-ing` and `-ed` verb forms the files hold
  /// (`docs/fold-groups-v2.md`), since 2.7.0 not those of another word
  /// (`hoping` is not `hop`'s; `docs/fold-groups-v3.md`). Null on a 2.4.0
  /// result, in `vector` mode and under `filename`.
  final String? foldPolicyId;

  const SearchRetrieval({
    required this.mode,
    required this.vectorDimensions,
    required this.authorization,
    this.vectorMode,
    this.candidateK,
    this.embedding,
    this.searchField,
    this.filenamePolicyId,
    this.titlePolicyId,
    this.fuzzyPolicyId,
    this.foldPolicyId,
  });

  factory SearchRetrieval.fromJson(Map<String, Object?> json) =>
      SearchRetrieval(
        mode: RetrievalMode.fromJson(json['mode']! as String),
        vectorDimensions: json['vector_dimensions']! as int,
        authorization: SearchAuthorization.fromJson(
          json['authorization']! as Map<String, Object?>,
        ),
        vectorMode: json['vector_mode'] as String?,
        candidateK: json['candidate_k'] as int?,
        embedding: json['embedding'] as Map<String, Object?>?,
        searchField: json['search_field'] == null
            ? null
            : SearchField.fromJson(json['search_field']! as String),
        filenamePolicyId: json['filename_policy_id'] as String?,
        titlePolicyId: json['title_policy_id'] as String?,
        fuzzyPolicyId: json['fuzzy_policy_id'] as String?,
        foldPolicyId: json['fold_policy_id'] as String?,
      );

  Map<String, Object?> toJson() => {
    'mode': mode.toJson(),
    'vector_dimensions': vectorDimensions,
    'authorization': authorization.toJson(),
    if (vectorMode != null) 'vector_mode': vectorMode,
    if (candidateK != null) 'candidate_k': candidateK,
    if (embedding != null) 'embedding': embedding,
    if (searchField != null) 'search_field': searchField!.toJson(),
    if (filenamePolicyId != null) 'filename_policy_id': filenamePolicyId,
    if (titlePolicyId != null) 'title_policy_id': titlePolicyId,
    if (fuzzyPolicyId != null) 'fuzzy_policy_id': fuzzyPolicyId,
    if (foldPolicyId != null) 'fold_policy_id': foldPolicyId,
  };
}

/// `search_knowledge`/`read_chunk`'s `citation` object.
class SearchCitation {
  final String path;
  final int startLine;
  final int endLine;

  const SearchCitation({
    required this.path,
    required this.startLine,
    required this.endLine,
  });

  factory SearchCitation.fromJson(Map<String, Object?> json) => SearchCitation(
    path: json['path']! as String,
    startLine: json['start_line']! as int,
    endLine: json['end_line']! as int,
  );

  Map<String, Object?> toJson() => {
    'path': path,
    'start_line': startLine,
    'end_line': endLine,
  };

  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      (other is SearchCitation &&
          other.path == path &&
          other.startLine == startLine &&
          other.endLine == endLine);

  @override
  int get hashCode => Object.hash(path, startLine, endLine);

  @override
  String toString() => 'SearchCitation($path:$startLine-$endLine)';
}

/// Citation for one actual query match within a result, as distinct from the
/// result's retrieval citation. Filename citations have no line numbers;
/// content citations carry the matched passage's line range.
class MatchSectionCitation {
  final String path;
  final String field;
  final int? startLine;
  final int? endLine;

  const MatchSectionCitation({
    required this.path,
    required this.field,
    this.startLine,
    this.endLine,
  });

  factory MatchSectionCitation.fromJson(Map<String, Object?> json) =>
      MatchSectionCitation(
        path: json['path']! as String,
        field: json['field']! as String,
        startLine: json['start_line'] as int?,
        endLine: json['end_line'] as int?,
      );

  Map<String, Object?> toJson() => {
    'path': path,
    'field': field,
    if (startLine != null) 'start_line': startLine,
    if (endLine != null) 'end_line': endLine,
  };
}

/// One field's actual query-match explanation for a ranked result.
class MatchSection {
  final String label;
  final bool matched;
  final List<String> matchedTerms;
  final String text;
  final MatchSectionCitation citation;

  const MatchSection({
    required this.label,
    required this.matched,
    required this.matchedTerms,
    required this.text,
    required this.citation,
  });

  factory MatchSection.fromJson(Map<String, Object?> json) => MatchSection(
    label: json['label']! as String,
    matched: json['matched']! as bool,
    matchedTerms: (json['matched_terms']! as List<Object?>).cast<String>(),
    text: json['text']! as String,
    citation: MatchSectionCitation.fromJson(
      json['citation']! as Map<String, Object?>,
    ),
  );

  Map<String, Object?> toJson() => {
    'label': label,
    'matched': matched,
    'matched_terms': matchedTerms,
    'text': text,
    'citation': citation.toJson(),
  };
}

/// Actual query matches by source field. The map keys are `filename` and
/// `content`; each section is present in the response when requested.
class MatchSections {
  final MatchSection filename;
  final MatchSection content;

  const MatchSections({required this.filename, required this.content});

  factory MatchSections.fromJson(Map<String, Object?> json) => MatchSections(
    filename: MatchSection.fromJson(json['filename']! as Map<String, Object?>),
    content: MatchSection.fromJson(json['content']! as Map<String, Object?>),
  );

  Map<String, Object?> toJson() => {
    'filename': filename.toJson(),
    'content': content.toJson(),
  };
}

/// One ranked result in `ss_query`'s `results` array.
class SearchResultItem {
  final String chunkId;
  final SearchCitation citation;
  final String content;
  final double score;

  /// Component ranking details (lexical/vector rank+score); an open object,
  /// kept as-is, same as `vizhi_core`'s `SearchResultItem.ranking`.
  final Map<String, Object?> ranking;
  final List<String>? matchedIn;
  final String? basename;
  final MatchSections? matchSections;

  /// Contract 2.13.0: with `perFile` above 1 under `both`, this passage's
  /// place among its file's results (1 for the file's first). Null otherwise.
  final int? sameFileRank;

  /// Contract 2.13.0: with `collapse: Collapse.exact`, the copies of this
  /// passage in the request's scope, at most 20, ordered by root id, path,
  /// first line, last line. Null when collapse was not asked for.
  final List<AlsoInEntry>? alsoIn;

  /// Contract 2.13.0: how many copies [alsoIn] left out; null when none.
  final int? alsoInMore;

  const SearchResultItem({
    required this.chunkId,
    required this.citation,
    required this.content,
    required this.score,
    required this.ranking,
    this.matchedIn,
    this.basename,
    this.matchSections,
    this.sameFileRank,
    this.alsoIn,
    this.alsoInMore,
  });

  factory SearchResultItem.fromJson(Map<String, Object?> json) =>
      SearchResultItem(
        chunkId: json['chunk_id']! as String,
        citation: SearchCitation.fromJson(
          json['citation']! as Map<String, Object?>,
        ),
        content: json['content']! as String,
        score: (json['score']! as num).toDouble(),
        ranking: json['ranking']! as Map<String, Object?>,
        matchedIn: (json['matched_in'] as List<Object?>?)?.cast<String>(),
        basename: json['basename'] as String?,
        matchSections: json['match_sections'] == null
            ? null
            : MatchSections.fromJson(
                json['match_sections']! as Map<String, Object?>,
              ),
        sameFileRank: json['same_file_rank'] as int?,
        alsoIn: (json['also_in'] as List<Object?>?)
            ?.map((e) => AlsoInEntry.fromJson(e! as Map<String, Object?>))
            .toList(),
        alsoInMore: json['also_in_more'] as int?,
      );

  Map<String, Object?> toJson() => {
    'chunk_id': chunkId,
    'citation': citation.toJson(),
    'content': content,
    'score': score,
    'ranking': ranking,
    if (matchedIn != null) 'matched_in': matchedIn,
    if (basename != null) 'basename': basename,
    if (matchSections != null) 'match_sections': matchSections!.toJson(),
    if (sameFileRank != null) 'same_file_rank': sameFileRank,
    if (alsoIn != null) 'also_in': alsoIn!.map((e) => e.toJson()).toList(),
    if (alsoInMore != null) 'also_in_more': alsoInMore,
  };

  /// `ranking.title.score` (contract 2.3.0): the weighted title part inside
  /// this result's lexical score. Under `content` only the one chunk per
  /// file that received its file's part carries `ranking.title`; under
  /// `both` every result does, with a null score when the file's title took
  /// no part. Null when absent.
  double? get titleScore {
    final title = ranking['title'];
    if (title is! Map) return null;
    final score = title['score'];
    return score is num ? score.toDouble() : null;
  }

  @override
  String toString() => 'SearchResultItem($chunkId, ${citation.path})';
}

/// `search_knowledge`'s fixed `answer_policy` object.
class AnswerPolicy {
  final bool groundInResults;
  final bool citePathAndLines;
  final bool sayWhenEvidenceIsInsufficient;
  final bool? filenameMatchesAreNavigation;

  const AnswerPolicy({
    this.groundInResults = true,
    this.citePathAndLines = true,
    this.sayWhenEvidenceIsInsufficient = true,
    this.filenameMatchesAreNavigation,
  });

  factory AnswerPolicy.fromJson(Map<String, Object?> json) => AnswerPolicy(
    groundInResults: json['ground_in_results']! as bool,
    citePathAndLines: json['cite_path_and_lines']! as bool,
    sayWhenEvidenceIsInsufficient:
        json['say_when_evidence_is_insufficient']! as bool,
    filenameMatchesAreNavigation:
        json['filename_matches_are_navigation'] as bool?,
  );

  Map<String, Object?> toJson() => {
    'ground_in_results': groundInResults,
    'cite_path_and_lines': citePathAndLines,
    'say_when_evidence_is_insufficient': sayWhenEvidenceIsInsufficient,
    if (filenameMatchesAreNavigation != null)
      'filename_matches_are_navigation': filenameMatchesAreNavigation,
  };
}

/// The codes of [SearchWarning] (contract 1.2.0). A code this mirror does not
/// know (a later minor version) is kept as [unknown] with the raw string in
/// [SearchWarning.codeName].
enum SearchWarningCode {
  queryTermUnmatched('query_term_unmatched'),

  /// Contract 2.4.0: an unmatched word was also searched as
  /// [SearchWarning.expansions].
  queryTermExpanded('query_term_expanded'),

  /// Contract 2.5.0: a word was also searched as the words that share its
  /// fold key (since 2.6.0, also its verb forms), [SearchWarning.members].
  queryTermGrouped('query_term_grouped'),
  queryEmptyAfterAnalysis('query_empty_after_analysis'),
  vectorIgnored('vector_ignored'),
  candidateDepthCut('candidate_depth_cut'),
  unknown('');

  final String wire;
  const SearchWarningCode(this.wire);

  static SearchWarningCode fromWire(String value) {
    for (final code in SearchWarningCode.values) {
      if (code != unknown && code.wire == value) return code;
    }
    return unknown;
  }
}

/// One entry of `ss_query`'s `warnings` array (contract 1.2.0): why a result
/// list is empty or poor.
class SearchWarning {
  /// The wire value of `code`, exactly as sent.
  final String codeName;
  final String message;

  /// The analysed query word (`query_term_unmatched`,
  /// `query_term_expanded` and `query_term_grouped`).
  final String? term;

  /// `query_term_expanded` only (contract 2.4.0): the dictionary words also
  /// searched for [term], best first, at most 3. Null otherwise.
  final List<String>? expansions;

  /// `query_term_grouped` only (contract 2.5.0): the words also searched for
  /// [term] because they share its fold key or (since 2.6.0) are among its
  /// `-ing` and `-ed` verb forms, in the group's order, [term] itself left
  /// out. Null otherwise.
  final List<String>? members;

  const SearchWarning({
    required this.codeName,
    required this.message,
    this.term,
    this.expansions,
    this.members,
  });

  SearchWarningCode get code => SearchWarningCode.fromWire(codeName);

  factory SearchWarning.fromJson(Map<String, Object?> json) => SearchWarning(
    codeName: json['code']! as String,
    message: json['message']! as String,
    term: json['term'] as String?,
    expansions: (json['expansions'] as List<Object?>?)?.cast<String>().toList(
      growable: false,
    ),
    members: (json['members'] as List<Object?>?)?.cast<String>().toList(
      growable: false,
    ),
  );

  Map<String, Object?> toJson() => {
    'code': codeName,
    'message': message,
    if (term != null) 'term': term,
    if (expansions != null) 'expansions': expansions,
    if (members != null) 'members': members,
  };

  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      (other is SearchWarning &&
          other.codeName == codeName &&
          other.message == message &&
          other.term == term &&
          _sameStrings(other.expansions, expansions) &&
          _sameStrings(other.members, members));

  @override
  int get hashCode => Object.hash(
    codeName,
    message,
    term,
    expansions == null ? null : Object.hashAll(expansions!),
    members == null ? null : Object.hashAll(members!),
  );

  static bool _sameStrings(List<String>? a, List<String>? b) {
    if (a == null || b == null) return a == b;
    if (a.length != b.length) return false;
    for (var i = 0; i < a.length; i++) {
      if (a[i] != b[i]) return false;
    }
    return true;
  }

  @override
  String toString() =>
      'SearchWarning($codeName${term == null ? '' : ': $term'})';
}

/// `ss_query`'s `request` object (contract 1.2.0): the request as the engine
/// used it, defaults filled in.
class SearchRequestEcho {
  final String analyzerId;
  final RetrievalMode retrievalMode;
  final int topK;
  final int candidateK;
  final String? pathPrefix;
  final SearchField? searchField;

  /// Contract 2.13.0: `per_file`, present only when the request set it
  /// above 1.
  final int? perFile;

  /// Contract 2.13.0: `collapse`, present only when the request set it to
  /// `exact`.
  final Collapse? collapse;

  const SearchRequestEcho({
    required this.analyzerId,
    required this.retrievalMode,
    required this.topK,
    required this.candidateK,
    this.pathPrefix,
    this.searchField,
    this.perFile,
    this.collapse,
  });

  factory SearchRequestEcho.fromJson(Map<String, Object?> json) =>
      SearchRequestEcho(
        analyzerId: json['analyzer_id']! as String,
        retrievalMode: RetrievalMode.fromJson(
          json['retrieval_mode']! as String,
        ),
        topK: json['top_k']! as int,
        candidateK: json['candidate_k']! as int,
        pathPrefix: json['path_prefix'] as String?,
        searchField: json['search_field'] == null
            ? null
            : SearchField.fromJson(json['search_field']! as String),
        perFile: json['per_file'] as int?,
        collapse: json['collapse'] == null
            ? null
            : Collapse.fromJson(json['collapse']! as String),
      );

  Map<String, Object?> toJson() => {
    'analyzer_id': analyzerId,
    'retrieval_mode': retrievalMode.toJson(),
    'top_k': topK,
    'candidate_k': candidateK,
    'path_prefix': pathPrefix,
    if (searchField != null) 'search_field': searchField!.toJson(),
    if (perFile != null) 'per_file': perFile,
    if (collapse != null) 'collapse': collapse!.toJson(),
  };
}

/// `ss_query`'s `profile` object (contract 1.2.0), present only for a query
/// made with `profile: true`. Microseconds on a monotonic clock.
class SearchProfile {
  final int tokenizeUs;
  final int scoreUs;
  final int rankUs;

  /// Time to write the report up to the `profile` field itself.
  final int serializeUs;

  /// In-scope chunks (inside the path prefix and the caller's labels) holding
  /// at least one query term; hidden chunks are not counted (0 in vector mode).
  final int matchedChunks;

  const SearchProfile({
    required this.tokenizeUs,
    required this.scoreUs,
    required this.rankUs,
    required this.serializeUs,
    required this.matchedChunks,
  });

  factory SearchProfile.fromJson(Map<String, Object?> json) => SearchProfile(
    tokenizeUs: json['tokenize_us']! as int,
    scoreUs: json['score_us']! as int,
    rankUs: json['rank_us']! as int,
    serializeUs: json['serialize_us']! as int,
    matchedChunks: json['matched_chunks']! as int,
  );

  Map<String, Object?> toJson() => {
    'tokenize_us': tokenizeUs,
    'score_us': scoreUs,
    'rank_us': rankUs,
    'serialize_us': serializeUs,
    'matched_chunks': matchedChunks,
  };
}

/// `ss_query()`'s JSON object — the `search_knowledge` JSON-RPC `result`
/// value (`zig/include/search_simpli.h`) plus, since contract 1.2.0, the
/// `ss_query`-only [warnings], [request] and (opt-in) [profile].
class SearchKnowledgeResult {
  final String tool;
  final String query;
  final SearchIndexInfo index;
  final SearchRetrieval retrieval;
  final List<SearchResultItem> results;
  final AnswerPolicy answerPolicy;

  /// Why the list is empty or poor (contract 1.2.0). `null` for a result
  /// that did not come from `ss_query` (a JSON-RPC `search_knowledge`
  /// result carries none); an empty list from `ss_query` means nothing to say.
  final List<SearchWarning>? warnings;

  /// The request as used (contract 1.2.0); `null` outside `ss_query`.
  final SearchRequestEcho? request;

  /// Per-phase timings; `null` unless the query asked for `profile: true`.
  final SearchProfile? profile;

  const SearchKnowledgeResult({
    required this.tool,
    required this.query,
    required this.index,
    required this.retrieval,
    required this.results,
    required this.answerPolicy,
    this.warnings,
    this.request,
    this.profile,
  });

  factory SearchKnowledgeResult.fromJson(Map<String, Object?> json) =>
      SearchKnowledgeResult(
        tool: json['tool']! as String,
        query: json['query']! as String,
        index: SearchIndexInfo.fromJson(json['index']! as Map<String, Object?>),
        retrieval: SearchRetrieval.fromJson(
          json['retrieval']! as Map<String, Object?>,
        ),
        results: (json['results']! as List<Object?>)
            .map((e) => SearchResultItem.fromJson(e! as Map<String, Object?>))
            .toList(growable: false),
        answerPolicy: AnswerPolicy.fromJson(
          json['answer_policy']! as Map<String, Object?>,
        ),
        warnings: (json['warnings'] as List<Object?>?)
            ?.map((e) => SearchWarning.fromJson(e! as Map<String, Object?>))
            .toList(growable: false),
        request: json['request'] == null
            ? null
            : SearchRequestEcho.fromJson(
                json['request']! as Map<String, Object?>,
              ),
        profile: json['profile'] == null
            ? null
            : SearchProfile.fromJson(json['profile']! as Map<String, Object?>),
      );

  Map<String, Object?> toJson() => {
    'tool': tool,
    'query': query,
    'index': index.toJson(),
    'retrieval': retrieval.toJson(),
    'results': results.map((r) => r.toJson()).toList(growable: false),
    'answer_policy': answerPolicy.toJson(),
    if (warnings != null)
      'warnings': warnings!.map((w) => w.toJson()).toList(growable: false),
    if (request != null) 'request': request!.toJson(),
    if (profile != null) 'profile': profile!.toJson(),
  };

  @override
  String toString() =>
      'SearchKnowledgeResult($query, ${results.length} results)';
}

/// One entry in `ss_evidence()`'s JSON array: a found chunk, or
/// `{"chunk_id": ..., "found": false}`.
class EvidenceChunk {
  final String chunkId;
  final bool found;
  final SearchCitation? citation;
  final String? content;

  /// Contract 2.0.0 (null when parsing a 1.x object): the chunk's root, its
  /// Markdown heading path ([] for other files) and the adjacent chunks of
  /// the same file.
  final String? rootId;
  final List<String>? sectionPath;
  final EvidenceNeighbours? neighbours;

  const EvidenceChunk({
    required this.chunkId,
    required this.found,
    this.citation,
    this.content,
    this.rootId,
    this.sectionPath,
    this.neighbours,
  });

  factory EvidenceChunk.fromJson(Map<String, Object?> json) {
    final found = json['found'] as bool?;
    if (found == false) {
      return EvidenceChunk(chunkId: json['chunk_id']! as String, found: false);
    }
    return EvidenceChunk(
      chunkId: json['chunk_id']! as String,
      found: true,
      citation: SearchCitation.fromJson(json['citation']! as Map<String, Object?>),
      content: json['content']! as String,
      rootId: json['root_id'] as String?,
      sectionPath: (json['section_path'] as List<Object?>?)?.map((e) => e! as String).toList(growable: false),
      neighbours: json['neighbours'] == null ? null : EvidenceNeighbours.fromJson(json['neighbours']! as Map<String, Object?>),
    );
  }

  Map<String, Object?> toJson() => found
      ? {
          'chunk_id': chunkId,
          'citation': citation!.toJson(),
          'content': content,
          if (rootId != null) 'root_id': rootId,
          if (sectionPath != null) 'section_path': sectionPath,
          if (neighbours != null) 'neighbours': neighbours!.toJson(),
        }
      : {'chunk_id': chunkId, 'found': false};

  @override
  String toString() => 'EvidenceChunk($chunkId, found: $found)';
}

/// Options for [SearchSimpli.indexFolder] — mirrors
/// `zig/src/interfaces/abi.zig`'s `IndexFolderOptions` and `ss_index_folder`'s
/// `opts_json` (`zig/include/search_simpli.h`), same field meanings as the
/// `searchd index` flags of the same names.
class IndexFolderOptions {
  /// `"analyzer-v1"`/`"v1"` (ASCII) or `"analyzer-v2"`/`"v2"` (Unicode,
  /// default).
  final String analyzer;
  final int? maxChars;
  final int? overlapLines;

  /// `false` (default): full rebuild, always publishing the next free
  /// generation. `true`: incremental update (content hashes, unchanged
  /// files skipped, deleted files tombstoned) — see
  /// docs/incremental-indexing.md.
  final bool update;

  /// Per-file size cap in bytes (native default 10 MiB). A file over this
  /// cap is never read, and is reported (and tombstoned) under `tooLarge`/
  /// `tooLargePaths`.
  final int? maxFileBytes;

  /// Total bytes read across all files in one call before the rest are left
  /// for a later run (native default 512 MiB); left-over files are reported
  /// under `budgetExhausted`.
  final int? maxTotalBytes;

  /// Opt-in pruning (S2-T5 / S2-T12): after a successful publish, section
  /// files older than the newest N complete generations are deleted. Must
  /// be at least 1; `null` (default) deletes nothing. When set, the report
  /// carries [IndexFolderReport.prunedFiles]/[IndexFolderReport.pruneFailures].
  /// The check happens at use, not in the `const` constructor: [toJson]
  /// (and so [SearchSimpli.indexFolder], before any native call) throws
  /// [ArgumentError] for a value below 1.
  final int? keepGenerations;

  /// CAP-16's filename channel: `true` asks for it on a new or empty output
  /// directory, `false` asks for none, `null` (the default) keeps the
  /// directory's current setting (none for a new directory). A value that
  /// differs from an existing directory's setting is refused; the switch
  /// is a fresh directory rebuilt from every file.
  final bool? filenameIndex;

  const IndexFolderOptions({
    this.analyzer = 'analyzer-v2',
    this.maxChars,
    this.overlapLines,
    this.update = false,
    this.maxFileBytes,
    this.maxTotalBytes,
    this.keepGenerations,
    this.filenameIndex,
  });

  /// Throws [ArgumentError] when [keepGenerations] is below 1. (Checked
  /// here, not in the constructor, so the constructor stays `const`;
  /// [SearchSimpli.indexFolder] calls this before touching the native
  /// library.)
  Map<String, Object?> toJson() {
    final keep = keepGenerations;
    if (keep != null && keep < 1) {
      throw ArgumentError.value(keep, 'keepGenerations', 'must be at least 1');
    }
    return _toJson();
  }

  Map<String, Object?> _toJson() => {
    'analyzer': analyzer,
    if (maxChars != null) 'max_chars': maxChars,
    if (overlapLines != null) 'overlap_lines': overlapLines,
    'update': update,
    if (maxFileBytes != null) 'max_file_bytes': maxFileBytes,
    if (maxTotalBytes != null) 'max_total_bytes': maxTotalBytes,
    if (keepGenerations != null) 'keep_generations': keepGenerations,
    if (filenameIndex != null) 'filename_index': filenameIndex,
  };
}

/// Why an update discarded `INDEX-STATE.json` and re-indexed every file
/// (`"recovered"` in the report; docs/incremental-indexing.md).
enum IndexRecovery {
  /// `MANIFEST` named a section that was missing or unreadable.
  missingSection('missing_section'),

  /// No `MANIFEST`, but `INDEX-STATE.json` was present.
  missingManifest('missing_manifest'),

  /// A value this package does not know; see [IndexFolderReport.recoveredRaw].
  unknown('');

  final String wire;
  const IndexRecovery(this.wire);

  static IndexRecovery parse(String raw) {
    for (final value in values) {
      if (value != unknown && value.wire == raw) return value;
    }
    return unknown;
  }
}

/// `ss_index_folder()`'s JSON report object — mirrors `zig/src/core/indexer.zig`'s
/// `IncrementalReport` as unified by `zig/src/interfaces/abi.zig` (docs/tasks/S1-T4.md
/// criterion 1). A non-`update` run always reports
/// `changed`/`removed`/`unchanged` as 0 (a full rebuild never compares
/// against a previous generation); an `update` run additionally reports
/// `changed`/`removed`. `maxFileBytes`/`maxTotalBytes` (`IndexFolderOptions`)
/// are enforced on a non-`update` run exactly as on an `update` run
/// (docs/tasks/S1-T5.md), so `tooLarge`/`tooLargePaths`/`budgetExhausted`
/// can be nonzero either way — see docs/incremental-indexing.md.
class IndexFolderReport {
  final int generation;
  final String analyzerId;
  final int added;
  final int changed;
  final int removed;

  /// Unchanged since the previous generation (content hash matched) —
  /// nothing to do. Distinct from [budgetExhausted]: docs/tasks/S1-T4.md
  /// criterion 3.
  final int unchanged;

  /// Left untouched this run because `maxTotalBytes` was exhausted first;
  /// eligible again on the next run.
  final int budgetExhausted;

  final int tooLarge;
  final int unreadable;

  /// Relative paths of every file counted under [tooLarge]. A file this
  /// large is tombstoned (its previous chunks, if any, are dropped), never
  /// silently kept.
  final List<String> tooLargePaths;

  /// Relative paths of every file counted under [unreadable]. Unlike
  /// [tooLargePaths], an unreadable file's previous chunks (if any) are
  /// carried forward.
  final List<String> unreadablePaths;

  /// Contract 2.9.0 (S6-T23, `docs/requirements/cap-24-which-files-are-text.md`):
  /// the files the walk did not read, counted by kind, without paths:
  /// `bad_name` (a name no record can hold, such as one with a carriage
  /// return), a skip-listed kind (`image`, `audio`, `video`, `archive`,
  /// `document`, `font`, `program`, `database`), or `binary` (a name outside
  /// the 19 extensions read before 2.9.0 whose first 8,192 bytes hold a NUL
  /// or more than 1 % control bytes; a file of those 19 is read as before,
  /// by valid UTF-8 alone). Only kinds with
  /// a non-zero count; empty when none, and when the library is older than
  /// 2.9.0 (no `not_read` field). Dot-files and ignored folders are not
  /// walked and not counted.
  final Map<String, int> notRead;

  /// The sum of [notRead]'s counts.
  int get notReadTotal => notRead.values.fold(0, (sum, n) => sum + n);

  final int documents;
  final int terms;
  final int postings;

  /// Non-null when this run recovered (discarded the state file and
  /// re-indexed everything); `null` for an ordinary run. [recoveredRaw]
  /// carries the exact string, also for [IndexRecovery.unknown].
  final IndexRecovery? recovered;
  final String? recoveredRaw;

  /// Superseded section files deleted by `keepGenerations`, and deletions
  /// that failed. `null` when the option was not set.
  final int? prunedFiles;
  final int? pruneFailures;

  /// `false` when the update changed nothing and kept its generation
  /// (contract 2.12.0, CAP-28): nothing was written, [generation] is the one
  /// that stays current, and no file was pruned. `true` for a generation
  /// written, and for a report with no such field (an engine before 2.12.0).
  final bool published;

  const IndexFolderReport({
    required this.generation,
    required this.analyzerId,
    required this.added,
    required this.changed,
    required this.removed,
    required this.unchanged,
    required this.budgetExhausted,
    required this.tooLarge,
    required this.unreadable,
    required this.tooLargePaths,
    required this.unreadablePaths,
    this.notRead = const {},
    required this.documents,
    required this.terms,
    required this.postings,
    this.recovered,
    this.recoveredRaw,
    this.prunedFiles,
    this.pruneFailures,
    this.published = true,
  });

  factory IndexFolderReport.fromJson(Map<String, Object?> json) =>
      IndexFolderReport(
        generation: json['generation']! as int,
        analyzerId: json['analyzer_id']! as String,
        added: json['added']! as int,
        changed: json['changed']! as int,
        removed: json['removed']! as int,
        unchanged: json['unchanged']! as int,
        budgetExhausted: json['budget_exhausted']! as int,
        tooLarge: json['too_large']! as int,
        unreadable: json['unreadable']! as int,
        tooLargePaths: (json['too_large_paths']! as List<Object?>)
            .map((e) => e! as String)
            .toList(growable: false),
        unreadablePaths: (json['unreadable_paths']! as List<Object?>)
            .map((e) => e! as String)
            .toList(growable: false),
        notRead: json['not_read'] == null
            ? const {}
            : Map<String, int>.unmodifiable(
                (json['not_read']! as Map<String, Object?>)
                    .map((kind, n) => MapEntry(kind, n! as int)),
              ),
        documents: json['documents']! as int,
        terms: json['terms']! as int,
        postings: json['postings']! as int,
        recovered: json['recovered'] == null
            ? null
            : IndexRecovery.parse(json['recovered']! as String),
        recoveredRaw: json['recovered'] as String?,
        prunedFiles: json['pruned_files'] as int?,
        pruneFailures: json['prune_failures'] as int?,
        published: json['published'] as bool? ?? true,
      );

  Map<String, Object?> toJson() => {
    'generation': generation,
    'analyzer_id': analyzerId,
    'added': added,
    'changed': changed,
    'removed': removed,
    'unchanged': unchanged,
    'budget_exhausted': budgetExhausted,
    'too_large': tooLarge,
    'unreadable': unreadable,
    'too_large_paths': tooLargePaths,
    'unreadable_paths': unreadablePaths,
    'not_read': notRead,
    'documents': documents,
    'terms': terms,
    'postings': postings,
    if (recoveredRaw != null) 'recovered': recoveredRaw,
    if (prunedFiles != null) 'pruned_files': prunedFiles,
    if (pruneFailures != null) 'prune_failures': pruneFailures,
    if (!published) 'published': false,
  };

  @override
  String toString() =>
      'IndexFolderReport(generation: $generation, documents: $documents, '
      'added: $added, changed: $changed, removed: $removed)';
}

/// A neighbouring chunk named by [EvidenceNeighbours].
class ChunkRef {
  final String chunkId;
  final int startLine;
  final int endLine;
  const ChunkRef({required this.chunkId, required this.startLine, required this.endLine});

  factory ChunkRef.fromJson(Map<String, Object?> json) =>
      ChunkRef(chunkId: json['chunk_id']! as String, startLine: json['start_line']! as int, endLine: json['end_line']! as int);

  Map<String, Object?> toJson() => {'chunk_id': chunkId, 'start_line': startLine, 'end_line': endLine};
}

/// `neighbours` of an evidence item (contract 2.0.0): the chunks of the same
/// file just before and after it, by start line.
class EvidenceNeighbours {
  final ChunkRef? prev;
  final ChunkRef? next;
  const EvidenceNeighbours({this.prev, this.next});

  factory EvidenceNeighbours.fromJson(Map<String, Object?> json) => EvidenceNeighbours(
        prev: json['prev'] == null ? null : ChunkRef.fromJson(json['prev']! as Map<String, Object?>),
        next: json['next'] == null ? null : ChunkRef.fromJson(json['next']! as Map<String, Object?>),
      );

  Map<String, Object?> toJson() => {'prev': prev?.toJson(), 'next': next?.toJson()};
}
