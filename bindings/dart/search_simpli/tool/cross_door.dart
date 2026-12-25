/// S9-T20 (the vision's tool T-03): the Dart door of `scripts/cross_door.py`.
/// Reads a job file, asks each request through the package's public classes as
/// they are, and writes one JSON line `{"id", "ok", "text"}` for each.
///
/// Usage: `dart tool/cross_door.dart <library> <jobs.json>`
library;

import 'dart:convert';
import 'dart:ffi';
import 'dart:io';

import 'package:search_simpli/search_simpli.dart';

typedef Args = Map<String, Object?>;

List<String>? _list(Object? value) => value == null ? null : (value as List<Object?>).cast<String>();

SearchSimpli _open(Map<String, SearchSimpli> handles, DynamicLibrary library, String dir) =>
    handles[dir] ??= SearchSimpli.open(dir, library: library);

Object? _ask(String op, Args a, SearchSimpli engine) {
  final roots = _list(a['roots']);
  final labels = _list(a['principal_labels']);
  switch (op) {
    case 'search_knowledge':
      final mode = a['retrieval_mode'] as String?;
      final field = a['search_field'] as String?;
      final collapse = a['collapse'] as String?;
      return engine
          .query(
            a['query']! as String,
            queryVector: (a['query_vector'] as List<Object?>?)?.map((e) => (e! as num).toDouble()).toList(),
            topK: a['top_k'] as int? ?? _defaultTopK,
            mode: mode == null ? null : RetrievalMode.fromJson(mode),
            candidateK: a['candidate_k'] as int?,
            pathPrefix: a['path_prefix'] as String?,
            principalLabels: labels,
            searchField: field == null ? null : SearchField.fromJson(field),
            roots: roots,
            perFile: a['per_file'] as int?,
            collapse: collapse == null ? null : Collapse.fromJson(collapse),
          )
          .toJson();
    case 'read_chunk':
      return engine
          .evidence([a['chunk_id']! as String], pathPrefix: a['path_prefix'] as String?, principalLabels: labels, roots: roots)
          .map((e) => e.toJson())
          .toList();
    case 'index_status':
      return engine.status().toJson();
    case 'find':
      final mode = a['mode'] as String?;
      return engine
          .find(a['query']! as String,
              mode: mode == null ? null : FindMode.parse(mode),
              roots: roots,
              principalLabels: labels,
              pathPrefix: a['path_prefix'] as String?,
              pageSize: a['page_size'] as int?,
              cursor: a['cursor'] as String?)
          .json;
    case 'scan':
      final mode = a['mode'] as String?;
      final caseMode = a['case'] as String?;
      return engine
          .scan(a['pattern']! as String,
              mode: mode == null ? null : ScanMode.parse(mode),
              caseMode: caseMode == null ? null : ScanCase.parse(caseMode),
              wholeWord: a['whole_word'] as bool?,
              roots: roots,
              principalLabels: labels,
              pathPrefix: a['path_prefix'] as String?,
              nameGlob: a['name_glob'] as String?,
              contextLines: a['context_lines'] as int?,
              maxHitsPerFile: a['max_hits_per_file'] as int?,
              pageSize: a['page_size'] as int?,
              cursor: a['cursor'] as String?,
              timeBudgetMs: a['time_budget_ms'] as int?)
          .json;
    case 'outline':
      return engine.outline(a['root_id']! as String, a['path']! as String, roots: roots, principalLabels: labels).json;
    case 'profile':
      return engine.profile(a['root_id']! as String, a['path']! as String, roots: roots, principalLabels: labels).json;
    case 'read_span':
      return engine
          .readSpan(a['root_id']! as String, a['path']! as String, a['start_line']! as int, a['end_line']! as int,
              contextLines: a['context_lines'] as int? ?? 0, roots: roots, principalLabels: labels)
          .json;
    case 'list_files':
      final status = a['status'] as String?;
      return engine
          .listFiles(
              rootId: a['root_id'] as String?,
              pathPrefix: a['path_prefix'] as String?,
              status: status == null ? null : FileStatus.parse(status),
              pageSize: a['page_size'] as int?,
              cursor: a['cursor'] as String?,
              roots: roots,
              principalLabels: labels)
          .json;
    case 'roots':
      return engine.roots(roots: roots, principalLabels: labels).json;
    case 'folder_profile':
      return engine.folderProfile(roots: roots, pathPrefix: a['path_prefix'] as String?, principalLabels: labels).json;
    default:
      throw StateError('no such operation: $op');
  }
}

/// `SearchSimpli.query`'s own default of `topK`, used when a request states none.
const int _defaultTopK = 10;

void main(List<String> arguments) {
  final library = DynamicLibrary.open(arguments[0]);
  final jobs = (jsonDecode(File(arguments[1]).readAsStringSync()) as List<Object?>).cast<Args>();
  final handles = <String, SearchSimpli>{};
  for (final job in jobs) {
    final id = job['id']! as String;
    final op = job['op']! as String;
    final dir = job['dir']! as String;
    final args = job['args']! as Args;
    var ok = true;
    String text;
    try {
      final Object? value;
      switch (op) {
        case 'version':
          value = {'version': SearchSimpli.contractsVersion};
        case 'apply_changes':
          value = SearchSimpli.applyChanges(dir, args, library: library).json;
        case 'index_folder':
          value = SearchSimpli.indexFolder(
            dir,
            args['folder']! as String,
            options: IndexFolderOptions(
              analyzer: args['analyzer'] as String? ?? 'analyzer-v2',
              maxChars: args['max_chars'] as int?,
              overlapLines: args['overlap_lines'] as int?,
              update: args['update'] as bool? ?? false,
              maxFileBytes: args['max_file_bytes'] as int?,
              maxTotalBytes: args['max_total_bytes'] as int?,
              keepGenerations: args['keep_generations'] as int?,
              filenameIndex: args['filename_index'] as bool?,
            ),
            library: library,
          ).toJson();
        case 'import_json':
          value = {'generation': importSnapshotJson(dir, jsonEncode(args['payload']), library: library)};
        case 'open':
          _open(handles, library, dir);
          value = null;
        case 'close':
          _open(handles, library, dir).close();
          handles.remove(dir);
          value = null;
        default:
          value = _ask(op, args, _open(handles, library, dir));
      }
      text = jsonEncode(value);
    } on SearchSimpliException catch (e) {
      ok = false;
      text = e.message;
    } catch (e) {
      ok = false;
      text = 'Dart ${e.runtimeType}: $e';
    }
    stdout.writeln(jsonEncode({'id': id, 'ok': ok, 'text': text}));
  }
  for (final engine in handles.values) {
    engine.close();
  }
}
