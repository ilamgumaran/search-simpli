// S6-T28 verifier: what the Dart package does with the record of a separator-only pipe table (F1), whose `rows`
// the ReleaseSmall library writes as 18446744073709551615. Run from bindings/dart/search_simpli of a scratch copy:
//   dart run <this file> INDEX_DIR ROOT_ID PATH
import 'package:search_simpli/search_simpli.dart';

void main(List<String> args) {
  final engine = SearchSimpli.open(args[0]);
  try {
    final folder = engine.folderProfile();
    print('folderProfile: files ${folder.files}, kinds ${folder.kinds}');
    final result = engine.profile(args[1], args[2]);
    print('profile: table ${result.profile?.table?.rows}');
  } catch (e) {
    print('profile(${args[2]}) throws ${e.runtimeType}: $e');
  } finally {
    engine.close();
  }
}
