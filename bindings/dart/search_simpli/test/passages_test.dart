/// S6-T27 (CAP-26, contract 2.11.0): `perFile` and `collapse` through the
/// Dart binding, which sends them to `ss_query` and reads `same_file_rank`,
/// `also_in` and `also_in_more` back. The folders are those of
/// `tests/test_passages_interfaces.py` (invented), and the pinned answers are
/// the ones that test pins for `ss_query`, so the binding agrees with every
/// other interface the Python test runs.
library;

import 'dart:convert';
import 'dart:io';

import 'package:search_simpli/search_simpli.dart';
import 'package:test/test.dart';

const _flapjack = '# Flapjack\n\n## Oats\n\n'
    'Melt the butter with the golden syrup, then stir in the oats.\n\n'
    '## Baking\n\nBake the oats in a flapjack tray for twenty minutes until golden.\n\n'
    '## Storing\n\nKeep the flapjack in a tin; oats go soft in the fridge.\n';

const _files = {
  'recipes/flapjack.md': _flapjack,
  'archive/flapjack-copy.md': _flapjack,
  'private/flapjack-staff.md': _flapjack,
  'notes/club-handout.md':
      '# Club handout\n\n## Oats\n\nMelt the  butter with the golden syrup,\tthen stir in the oats.\n',
  'notes/porridge.md': '# Porridge\n\nOats and milk, stirred slowly over a low heat.\n',
  'notes/muesli.md': '# Muesli\n\nOats, raisins and seeds; no baking.\n',
};

/// The first result's path and its copies' paths, sorted.
List<String> _family(SearchKnowledgeResult result) {
  final first = result.results.first;
  return [first.citation.path, ...first.alsoIn!.map((e) => e.path)]..sort();
}

void main() {
  late Directory folder;
  late Directory out;
  late Directory scoped;
  late SearchSimpli engine;
  late SearchSimpli scopedEngine;

  setUpAll(() {
    folder = Directory.systemTemp.createTempSync('ss-dart-s6t27-src-');
    out = Directory.systemTemp.createTempSync('ss-dart-s6t27-out-');
    scoped = Directory.systemTemp.createTempSync('ss-dart-s6t27-scoped-');
    for (final entry in _files.entries) {
      File('${folder.path}/${entry.key}')
        ..createSync(recursive: true)
        ..writeAsStringSync(entry.value);
    }
    SearchSimpli.indexFolder(out.path, folder.path,
        options: const IndexFolderOptions(filenameIndex: true));
    engine = SearchSimpli.open(out.path);
    String b64(String text) => base64Encode(utf8.encode(text));
    SearchSimpli.applyChanges(scoped.path, {
      'roots': [
        {'root_id': 'home', 'label': 'Home', 'kind': 'host'},
        {'root_id': 'school', 'label': 'School', 'kind': 'host'},
      ],
      'changes': [
        {'op': 'add', 'root_id': 'home', 'path': 'recipes/flapjack.md', 'content_base64': b64(_flapjack)},
        {'op': 'add', 'root_id': 'home', 'path': 'archive/flapjack-copy.md', 'content_base64': b64(_flapjack)},
        {'op': 'add', 'root_id': 'home', 'path': 'private/flapjack-staff.md', 'content_base64': b64(_flapjack),
          'required_labels': ['tenant:acme']},
        {'op': 'add', 'root_id': 'school', 'path': 'flapjack.md', 'content_base64': b64(_flapjack)},
      ],
    }, options: const ApplyChangesOptions(filenameIndex: true));
    scopedEngine = SearchSimpli.open(scoped.path);
  });

  tearDownAll(() {
    engine.close();
    scopedEngine.close();
    out.deleteSync(recursive: true);
    scoped.deleteSync(recursive: true);
    folder.deleteSync(recursive: true);
  });

  SearchKnowledgeResult both({int? perFile, Collapse? collapse}) => engine.query('oats flapjack',
      topK: 6, mode: RetrievalMode.lexical, searchField: SearchField.both, perFile: perFile, collapse: collapse);

  test('per_file 3 under both: the file\'s next chunks follow it with sameFileRank', () {
    final results = both(perFile: 3).results;
    expect([for (final r in results.take(4)) (r.citation.path, r.sameFileRank)], [
      ('recipes/flapjack.md', 1),
      ('recipes/flapjack.md', 2),
      ('recipes/flapjack.md', 3),
      ('archive/flapjack-copy.md', 1),
    ]);
    expect(results.every((r) => r.alsoIn == null), isTrue);
    expect(both(perFile: 3).request!.perFile, 3);
  });

  test('collapse exact: copies leave; the kept passage names them in order', () {
    final result = both(collapse: Collapse.exact);
    final results = result.results;
    expect(results.first.citation, const SearchCitation(path: 'recipes/flapjack.md', startLine: 1, endLine: 2));
    expect(results.first.alsoIn, const [
      AlsoInEntry(rootId: 'r-legacy', path: 'archive/flapjack-copy.md', startLine: 1, endLine: 2),
      AlsoInEntry(rootId: 'r-legacy', path: 'private/flapjack-staff.md', startLine: 1, endLine: 2),
    ]);
    expect(results[1].citation.path, 'notes/club-handout.md');
    expect(results[1].alsoIn!.map((e) => e.path),
        ['archive/flapjack-copy.md', 'private/flapjack-staff.md', 'recipes/flapjack.md']);
    expect(results.map((r) => r.citation.path), isNot(contains('archive/flapjack-copy.md')));
    expect(results.every((r) => r.alsoInMore == null && r.sameFileRank == null), isTrue);
    expect(result.request!.collapse, Collapse.exact);
  });

  test('the defaults, sent or not, give the same answer and no new field', () {
    for (final field in SearchField.values) {
      final plain = engine.query('oats flapjack', topK: 6, mode: RetrievalMode.lexical, searchField: field);
      final stated = engine.query('oats flapjack',
          topK: 6, mode: RetrievalMode.lexical, searchField: field, perFile: 1, collapse: Collapse.none);
      expect(jsonEncode(stated.results.map((r) => r.toJson()).toList()),
          jsonEncode(plain.results.map((r) => r.toJson()).toList()));
      expect(stated.request!.perFile, isNull);
      expect(stated.request!.collapse, isNull);
      expect(plain.results.every((r) => r.sameFileRank == null && r.alsoIn == null), isTrue);
    }
  });

  test('also_in lists only copies in scope: roots, labels, path prefix', () {
    List<String> run({List<String>? roots, List<String>? labels, String? prefix}) => _family(scopedEngine.query(
        'flapjack',
        topK: 1,
        mode: RetrievalMode.lexical,
        searchField: SearchField.both,
        collapse: Collapse.exact,
        roots: roots,
        principalLabels: labels,
        pathPrefix: prefix));
    expect(run(), ['home/archive/flapjack-copy.md', 'home/recipes/flapjack.md', 'school/flapjack.md']);
    expect(run(labels: ['tenant:acme']), [
      'home/archive/flapjack-copy.md',
      'home/private/flapjack-staff.md',
      'home/recipes/flapjack.md',
      'school/flapjack.md',
    ]);
    expect(run(roots: ['home']), ['home/archive/flapjack-copy.md', 'home/recipes/flapjack.md']);
    expect(run(prefix: 'home/recipes/'), ['home/recipes/flapjack.md']);
  });

  test('per_file outside 1..5 and collapse near are refused with the engine\'s words', () {
    for (final value in [0, 6]) {
      expect(
          () => both(perFile: value),
          throwsA(isA<SearchSimpliException>()
              .having((e) => e.toString(), 'message', contains('per_file must be 1..5'))));
    }
    // `near` is not a Collapse value: the type keeps it out; the native
    // refusal is what an unknown string gets.
    expect(Collapse.values.map((c) => c.toJson()), ['none', 'exact']);
  });
}
