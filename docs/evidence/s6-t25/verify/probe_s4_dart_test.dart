// S6-T25 verifier, S4 through the Dart binding. Copied into a scratch copy of
// the package's test/ folder (git archive of the head) and run with
// `dart test test/probe_s4_dart_test.dart --reporter expanded`; it prints what
// it sees and asserts only that the probe itself ran.
import 'dart:io';

import 'package:path/path.dart' as p;
import 'package:search_simpli/search_simpli.dart';
import 'package:test/test.dart';

String raw(String generation) =>
    '{"format_version":1,"generation":$generation,"analyzer_id":"ascii-alnum-v1",'
    '"embedding_model_id":"none","documents":[{"id":"one","path":"a.md",'
    '"start_line":1,"end_line":1,"text":"alpha beta","vector":[]}]}';

Map<String, String> files(Directory d) => {
  for (final f in d.listSync().whereType<File>())
    p.basename(f.path): f.readAsBytesSync().fold<int>(0, (a, b) => (a * 31 + b) & 0xffffffff).toRadixString(16),
};

String attempt(Object? Function() f) {
  try {
    return 'ok: ${f()}';
  } catch (e) {
    return 'threw ${e.runtimeType}: $e';
  }
}

void main() {
  test('S6-T25 verifier: importSnapshotJson, then the next free number', () {
    final dir = Directory.systemTemp.createTempSync('ss-verify-s6t25-');
    addTearDown(() => dir.deleteSync(recursive: true));
    final imp = Directory(p.join(dir.path, 'imp'))..createSync();
    print('import 1: ${attempt(() => importSnapshotJson(imp.path, raw('1')))}');
    final before = files(imp);
    for (final g in [
      '9223372036854775808', '18446744073709551615', '18446744073709551616', '1e19',
      '"9223372036854775808"', '9223372036854775808.0', '1${'0' * 400}',
    ]) {
      final r = attempt(() => importSnapshotJson(imp.path, raw(g)));
      print('import ${g.length > 30 ? '${g.substring(0, 30)}...' : g}: $r; files unchanged: ${files(imp).toString() == before.toString()}');
    }
    final fresh = p.join(dir.path, 'fresh');
    print('import 2^63 into a new directory: ${attempt(() => importSnapshotJson(fresh, raw('9223372036854775808')))}; '
        'left: ${Directory(fresh).existsSync() ? Directory(fresh).listSync().length : 'no directory'} entries');
    print('import 2^63-1: ${attempt(() => importSnapshotJson(imp.path, raw('9223372036854775807')))}');
    final opened = SearchSimpli.open(imp.path);
    print('status at 2^63-1: ${attempt(() => opened.status().generation)}');
    opened.close();
    // The next free number after the largest accepted one.
    final folder = Directory(p.join(dir.path, 'docs'))..createSync();
    File(p.join(folder.path, 'c.md')).writeAsStringSync('gamma delta\n');
    print('indexFolder on it: ${attempt(() => SearchSimpli.indexFolder(imp.path, folder.path).generation)}');
    print('files now: ${files(imp).keys.toList()..sort()}');
    print('open + status after: ${attempt(() {
      final s = SearchSimpli.open(imp.path);
      try {
        return s.status().generation;
      } finally {
        s.close();
      }
    })}');
    print('applyChanges on it: ${attempt(() => SearchSimpli.applyChanges(imp.path, {
      'changes': [
        {'op': 'remove', 'root_id': 'r-legacy', 'path': 'c.md'},
      ],
    }).generation)}');
    expect(true, isTrue);
  });
}
