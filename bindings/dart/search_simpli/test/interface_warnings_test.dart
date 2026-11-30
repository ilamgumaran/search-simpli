/// S6-T26 (CAP-22 FR-42): the lexical table of
/// `tests/test_query_warnings_interfaces.py` through the Dart binding, which
/// reads `ss_query`'s `warnings`. The same invented folder, the same queries
/// and the same warnings, in full and in order, under each search field: so
/// the binding agrees with every other interface the Python test runs.
library;

import 'dart:io';

import 'package:search_simpli/search_simpli.dart';
import 'package:test/test.dart';

const _unmatched = 'the term was not found in the searched files';

Map<String, Object?> _u(String term) =>
    {'code': 'query_term_unmatched', 'message': _unmatched, 'term': term};

Map<String, Object?> _e(String term, List<String> expansions) => {
      'code': 'query_term_expanded',
      'message': 'also searched: ${expansions.join(', ')}',
      'term': term,
      'expansions': expansions,
    };

Map<String, Object?> _g(String term, List<String> members) => {
      'code': 'query_term_grouped',
      'message': 'also searched as: ${members.join(', ')}',
      'term': term,
      'members': members,
    };

const _empty = {
  'code': 'query_empty_after_analysis',
  'message': 'the query has no searchable terms after analysis',
};

/// {case: (query, {field: warnings})}, as the Python test's `LEXICAL`.
final _table = <String, (String, Map<SearchField, List<Map<String, Object?>>>)>{
  'unmatched': ('museum qqzzxx', {
    SearchField.content: [_u('qqzzxx')],
    SearchField.both: [_u('qqzzxx')],
    SearchField.filename: [_u('museum'), _u('qqzzxx')],
  }),
  'expanded': ('dinosuar bones', {
    SearchField.content: [_u('dinosuar'), _e('dinosuar', ['dinosaur'])],
    SearchField.both: [_u('dinosuar'), _e('dinosuar', ['dinosaur'])],
    SearchField.filename: [_u('dinosuar'), _u('bones')],
  }),
  'grouped': ('tomato', {
    SearchField.content: [_u('tomato'), _g('tomato', ['tomatoes'])],
    SearchField.both: [_u('tomato'), _g('tomato', ['tomatoes'])],
    SearchField.filename: [_u('tomato')],
  }),
  'grouped held': ('walks', {
    SearchField.content: [_g('walks', ['walked', 'walking'])],
    SearchField.both: [_g('walks', ['walked', 'walking'])],
    SearchField.filename: [_u('walks')],
  }),
  'empty': ('!!! ...', {for (final f in SearchField.values) f: [_empty]}),
  'none': ('trip dinosaur', {for (final f in SearchField.values) f: []}),
};

void main() {
  late Directory folder;
  late Directory out;
  late SearchSimpli engine;

  setUpAll(() {
    folder = Directory.systemTemp.createTempSync('ss-dart-s6t26-src-');
    out = Directory.systemTemp.createTempSync('ss-dart-s6t26-out-');
    for (final entry in {
      'dinosaur-trip.md': '# Trip\n\nThe dinosaur museum had bones.\n',
      'garden/bean-diary.md': '# Beans\n\nTomatoes and beans grew tall.\n',
      'studio/kiln-log.md':
          '# Kiln\n\nWe walked to the kiln. Walking there walks us past the pond.\n',
    }.entries) {
      File('${folder.path}/${entry.key}')
        ..createSync(recursive: true)
        ..writeAsStringSync(entry.value);
    }
    SearchSimpli.indexFolder(out.path, folder.path,
        options: const IndexFolderOptions(filenameIndex: true));
    engine = SearchSimpli.open(out.path);
  });

  tearDownAll(() {
    engine.close();
    out.deleteSync(recursive: true);
    folder.deleteSync(recursive: true);
  });

  for (final entry in _table.entries) {
    final (query, byField) = entry.value;
    for (final field in SearchField.values) {
      test('${entry.key} under ${field.toJson()}', () {
        final result = engine.query(query,
            topK: 5, mode: RetrievalMode.lexical, searchField: field);
        expect(result.warnings!.map((w) => w.toJson()).toList(), byField[field]);
      });
    }
  }
}
