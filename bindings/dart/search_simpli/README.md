# search_simpli (Dart)

Dart FFI bindings for [Search Simpli](../../../README.md)'s C ABI
(`zig/include/search_simpli.h`, [ADR 0002](../../../docs/decisions/0002-standalone-portable-platform.md)):
open a published snapshot directory, run a hybrid/lexical/vector query, read
cited evidence by chunk id, and check status — all in-process, with no
daemon and no network call. This package is not published to pub.dev; use
it as a path dependency.

## What's in here

```
bindings/dart/search_simpli/
  lib/
    search_simpli.dart          # public API (import this)
    src/
      bindings_generated.dart   # ffigen output over search_simpli.h — do not edit by hand
      search_simpli_base.dart   # SearchSimpli: the class you actually use
      contracts.dart            # typed result classes (SearchKnowledgeResult, SnapshotStatus, ...)
      contracts_version.dart    # the CONTRACTS_VERSION this package expects
      snapshot_interchange.dart # SnapshotInterchangeV1: the JSON importSnapshotJson publishes
      library_loader.dart       # finds/opens the right native library for the platform
  native/
    macos-arm64/libsearch_simpli.dylib
    android-arm64/libsearch_simpli.so
    ios-arm64/search_simpli.framework/   # unsigned; the app signs it
  tool/build_native.sh          # rebuilds native/ from the pinned Zig toolchain
  ffigen.yaml                   # regenerate bindings_generated.dart from the header
  test/                         # dart test — conformance + unit tests
  example/                      # a minimal Flutter app (Android smoke test)
```

## Install

Not on pub.dev. Add it as a path dependency from another package in this
checkout, or vendor the whole `bindings/dart/search_simpli/` directory:

```yaml
dependencies:
  search_simpli:
    path: ../../search-simpli/bindings/dart/search_simpli
```

## Quick start

```dart
import 'package:search_simpli/search_simpli.dart';

void main() {
  final engine = SearchSimpli.open('/path/to/a/published/snapshot');
  try {
    final result = engine.query(
      'how does hybrid ranking work',
      topK: 3,
      mode: RetrievalMode.lexical, // or .hybrid / .vector, with queryVector
    );
    for (final hit in result.results) {
      print('${hit.citation.path}:${hit.citation.startLine} ${hit.content}');
    }

    final evidence = engine.evidence([result.results.first.chunkId]);
    print(evidence.first);

    print(engine.status());
  } finally {
    engine.close();
  }
}
```

A "published snapshot directory" is whatever `searchd index <folder> --out
<dir>`, `searchd import-json`, or this package's own `importSnapshotJson`
wrote — see the [root README](../../../README.md) and
[docs/zig-engine-api.md](../../../docs/zig-engine-api.md).

## `SearchSimpli` API

- `SearchSimpli.open(String snapshotDir, {DynamicLibrary? library})` — opens
  a snapshot. Asserts the native library's `ss_version()` equals this
  package's `CONTRACTS_VERSION` (`2.13.0`) and that it exports every 2.0.0
  function, `ss_scan`, `ss_profile` and `ss_folder_profile` before touching `snapshotDir` at
  all; throws `ContractsVersionMismatchException` on a mismatch (an older
  library) and
  `SearchSimpliException` if `ss_open` itself fails (missing/corrupt
  snapshot, I/O error — see the thrown exception's `message`, which is
  `ss_last_error()`).
- `engine.status()` → `SnapshotStatus` (generation, analyzer, document/term/
  posting counts, vector dimensions).
- `engine.query(String queryText, {queryVector, topK, mode, candidateK,
  pathPrefix, principalLabels, profile})` → `SearchKnowledgeResult` — exactly the
  `search_knowledge` JSON-RPC result shape (`tool`, `query`, `index`,
  `retrieval`, `results`, `answerPolicy`), because `ss_query` shares its
  JSON-writing code with the JSON-RPC service (see
  `zig/include/search_simpli.h`'s "JSON shapes" section) — a client already
  written against `search-tool.schema.json` needs no new parsing logic.
  Since contract 1.2.0 the result also carries `warnings` (why a list is empty
  or poor: `queryTermUnmatched` with the missing word in `term`,
  `queryEmptyAfterAnalysis`, `vectorIgnored`, `candidateDepthCut`), `request`
  (the options as used, defaults filled in) and, only with `profile: true`,
  `profile` (`tokenizeUs`, `scoreUs`, `rankUs`, `serializeUs`,
  `matchedChunks`). Query-term warnings are produced in lexical and hybrid
  mode only. Since contract 2.8.0 they are also produced under
  `searchField: both` (the `content` warnings, except that a word a visible
  file name holds is not unmatched) and `searchField: filename`
  (`queryTermUnmatched` only, for a word no visible file name holds).
- `engine.evidence(List<String> ids, {pathPrefix, principalLabels, roots})` →
  `List<EvidenceChunk>`, one entry per id, in order; an unknown or
  unauthorized id comes back as `EvidenceChunk(found: false)` rather than
  failing the whole call. Since 2.0.0 a found chunk carries `rootId`,
  `sectionPath` and `neighbours` (`prev`/`next` chunk of the same file).
- Contract 2.0.0, folder knowledge (`docs/folder-knowledge-implementation.md`
  §8): `engine.find(query, {mode, roots, principalLabels, pathPrefix,
  pageSize, cursor})` → `FindResult` (hits with root, path, section, lines,
  snippet and offsets; per-file counts; `exactMatch`, `pendingFiles`,
  `truncated`, `nextCursor`); `engine.outline(rootId, path)` →
  `OutlineResult`; `engine.readSpan(rootId, path, startLine, endLine,
  {contextLines})` → `SpanResult` (byte exact, `sha256`); `engine.listFiles({rootId,
  pathPrefix, status, pageSize, cursor})` → `FileListResult`;
  `engine.roots()` → `RootsResult`; and the static
  `SearchSimpli.applyChanges(dirPath, changes, {options})` →
  `ApplyChangesReport` (host-fed changes, §6). Every result keeps the
  engine's JSON as `json`: the same bytes `searchd serve` and
  `searchd <command> --json` return. `query` also takes `roots`.
- Contract 2.10.0: `engine.scan(pattern, {mode, caseMode, wholeWord, roots,
  principalLabels, pathPrefix, nameGlob, contextLines, maxHitsPerFile,
  pageSize, cursor, timeBudgetMs})` → `ScanResult`: every line holding an
  exact string (`ScanMode.literal`) or matching a pattern of the regex
  subset (`ScanMode.regex`), with `matchOffsets` in code points and
  `before`/`after` lines; `stopped` is `ScanStopped.time` when the budget ran
  out (pass `nextCursor` back). Read-only. The rules and the subset:
  [`docs/scan.md`](../../../docs/scan.md).
- Contract 2.11.0: `engine.profile(rootId, path, {roots, principalLabels})`
  → `ProfileResult`, whose `profile` is a `FileProfile` (`kind`, `bytes`,
  `lines`, `scripts`, `title`, `headings`, `terms`, `dates`, `plainNumbers`,
  `amounts`, `table`, `modifiedMs`, `contentHash`, `sameAs`) or null with a
  `not_profiled` warning; and `engine.folderProfile({roots, pathPrefix,
  principalLabels})` → `FolderProfileResult` (`files`, `notProfiled`,
  `kinds`, `scripts`, `folders`, `datedFiles`, `earliest`, `latest`,
  `terms`, `copyFiles`, `copyGroups`). Read-only. The record and its rules:
  [`docs/profile.md`](../../../docs/profile.md).
- Contract 2.13.0: `engine.query(..., {perFile, collapse})`. `perFile` (1 to
  5, default 1): under `SearchField.both` a file gives up to that many
  passages, each at least half its best passage's body score, after its first
  result, each with `sameFileRank`; no effect under the other fields.
  `collapse: Collapse.exact`: results whose passages are equal once runs of
  whitespace are one space collapse into the best-ranked one, whose `alsoIn`
  (`AlsoInEntry`: `rootId`, `path`, `startLine`, `endLine`; at most 20, in
  scope only) and `alsoInMore` name the copies; only passages whose text
  matched the query take part (no effect under `SearchField.filename`; a
  result found by its name or title alone is never collapsed; with a query
  vector a result the vector channel ranked takes part too, and its copies
  need not match either channel). Unset, the
  answer is the one before. [CAP-26](../../../docs/requirements/cap-26-passages.md).
- `engine.close()` — frees the native handle. Safe to call once; a second
  call throws `StateError`. Not safe to race with any other call on the
  same `SearchSimpli` instance (matches `ss_close`'s contract).
- `importSnapshotJson(String dirPath, String bytesJson, {DynamicLibrary?
  library})` — a free function (it takes a directory, not an open handle),
  publishes neutral interchange JSON as a new generation, exactly what
  `searchd import-json` / `ss_import_json` do. Returns the published
  generation number. Build the JSON with `SnapshotInterchangeV1`
  (`jsonEncode(snapshot.toJson())`); its `analyzer` is
  `InterchangeAnalyzer.asciiAlnumV1` (`"ascii-alnum-v1"`, ASCII only: no
  terms for Tamil or other non-ASCII scripts) or, since contract 1.1.0,
  `InterchangeAnalyzer.analyzerV2` (`"analyzer-v2"`, Unicode; the same index
  `indexFolder` builds from the same chunks).
- `SearchSimpli.indexFolder(String dirPath, String folderPath, {IndexFolderOptions
  options, DynamicLibrary? library})` →
  `IndexFolderReport` (docs/tasks/S1-T4.md criterion 1) — indexes `folderPath` and atomically publishes (or
  re-publishes/updates) a lexical-only snapshot into `dirPath`, exactly what
  `searchd index` does; `ss_index_folder` under the hood. A static method,
  not an instance method, for the same reason as `importSnapshotJson`: it
  takes a directory, not an open handle. `options.update: true` selects an
  incremental update (content-hash reuse, tombstoned deletions) instead of a
  full rebuild — see [docs/incremental-indexing.md](../../../docs/incremental-indexing.md).
  An empty folder, or a folder whose last indexable file was just deleted,
  publishes an empty generation instead of throwing. Since contract 2.9.0 a
  file is read when its bytes are text, with any extension or none, and
  `IndexFolderReport.notRead` counts the files not read by kind (`bad_name`,
  `binary`, `image`, `document`, ...), without paths; see
  [incremental indexing](../../../docs/incremental-indexing.md#which-files-are-read-contract-290-s6-t23).

Every `ss_*` failure surfaces as `SearchSimpliException` with the
human-readable `ss_last_error()` message; since 2.0.0 its `code` getter gives
the `SS_ERR_*` name the message carries (`SS_ERR_INVALID_ARGUMENT`,
`SS_ERR_NOT_FOUND`, `SS_ERR_CAPACITY`, …).

## What the host must do

The index folder (`dirPath` of `indexFolder`, `applyChanges`, `importSnapshotJson`) is the engine's. These are the duties; the full reasons and measured figures are in [`docs/generation-lifecycle.md`](../../../docs/generation-lifecycle.md) ("The rule for a host", "Names that belong to no generation") and `CHANGELOG.md` 0.13.8, 0.13.9 and 0.13.10.

- **Nothing else writes in it.** While a write may run (also while a handle is open, which maps the generation's files read-only) nothing may write, delete, move, replace or sync a file in the folder. A write maps the previous generation's files, and a read error of the storage on a mapped file ends the process.
- **Names of the shape `ss-tmp-<16 lower-case hex digits>.part` are the engine's.** Never give a file of your own such a name, and never delete or replace one while a write may run. Since 0.13.10 every temporary the publish renames (a section's, the manifest's, the other files') is checked by identity, before and after its rename, and each file renamed into place is looked at again before the manifest is written: a file put there by anyone else is not published (the engine publishes its own bytes, written again from memory; a second mismatch fails the write cleanly). The engine checks a file's identity, not its bytes, and a host that replaces files is still breaking the rule.
- **Free space for one generation.** A write over an existing index needs room in the folder for the new generation's sections once. On a full disk it fails with `NoSpaceLeft` (`SS_ERR_INTERNAL`), nothing is published and the previous generation is whole.
- **A killed write leaves temporaries.** Up to two `ss-tmp-*.part` files, each up to a section's size, plus perhaps the canonical names of a generation that was never published. No reader reads them; the next write that takes the writer lease removes up to 64 such names. Names of exactly 16 hex digits left by 0.13.7 and earlier are not removed; delete them while no write runs.
- **Not in a synced folder.** Keep the folder out of iCloud Drive and any folder a tool syncs or backs up while a write runs: a named file of up to a section's size exists for the length of a write.
- **A failed open means a changed or damaged file.** A checksum, size or bad-magic error at `open` means a file of the current generation differs from what the engine published (changed in place or replaced afterwards, or damaged by the disk). The engine serves no answer from it, and a write onto it fails the same way (the write may have reported success when the file was changed after the publish). Treat the index as lost: delete the folder and rebuild it.

## Native library packaging

This package ships prebuilt libraries for exactly three targets (ADR 0002):
**macOS arm64** (`native/macos-arm64/libsearch_simpli.dylib`), **Android
arm64** (`native/android-arm64/libsearch_simpli.so`) and **iOS arm64**
(`native/ios-arm64/search_simpli.framework`, unsigned, minimum iOS 17.0). `lib/src/
library_loader.dart` resolves which one to load:

1. `SEARCH_SIMPLI_LIBRARY_PATH` environment variable, if set — an absolute
   path to a `.dylib`/`.so`, on any platform. Always wins.
2. **Android:** `DynamicLibrary.open('libsearch_simpli.so')` — the app
   embedding this package must package `native/android-arm64/
   libsearch_simpli.so` as a jniLib for `arm64-v8a` (see
   `example/android/app/src/main/jniLibs/arm64-v8a/` and the `ndk {
   abiFilters += listOf("arm64-v8a") }` block in `example/android/app/
   build.gradle.kts` for a worked Flutter example). Once packaged, Android's
   own dynamic linker finds it by name.
2b. **iOS:** `DynamicLibrary.open('search_simpli.framework/search_simpli')`.
   The framework's install name is `@rpath/search_simpli.framework/
   search_simpli`; the app embeds the framework in its `Frameworks/` folder and
   signs it (how is the app's task, simpli-helper M8-T5; docs/tasks/S1-T21.md).
   The iOS library cannot be loaded on a Mac, so the Dart suite checks only the
   path handed to the opener. Since S1-T22 the framework binary is 16 KiB
   page-aligned as built (Apple's linker from the iPhoneOS SDK links it over the
   Zig static library; `tool/check_native.sh` checks every segment), so the
   app's rounding step (`tools/ios/bundle_native_libs.sh`) is retired by its
   own task.
3. **macOS, inside a built app (`Platform.resolvedExecutable` sits directly in
   `*.app/Contents/MacOS/`; docs/tasks/S1-T12.md):** only the override and the
   exact path `<executable dir>/../Frameworks/libsearch_simpli.dylib`. No bare
   name: everything it can reach from inside an app (the working directory,
   the engine's rpaths, `/usr/local/lib`, `/usr/lib`) is outside what the app
   ships. If the file is missing, a `StateError` says the app did not ship the
   library and names the path it looked at. Inside an app only the shipped
   copy is ever loaded.
   **An app must ship the `.dylib` in `Contents/Frameworks`, signed with the
   app**; a sandboxed app has no `.dart_tool/` and cannot see the checkout,
   so nothing below can help it. `tool/bundle_probe.sh` builds a throwaway
   macOS app and proves this (sandbox on and off,
   `SEARCH_SIMPLI_LIBRARY_PATH` unset, launched from cwd `/`; a sandboxed
   process starts in its container, `~/Library/Containers/<bundle id>/Data`).
4. **macOS/Linux, a development checkout (not inside an app):** the override;
   then the package's own `native/<macos-arm64|linux-x64>/libsearch_simpli.*`,
   resolved **package-relatively** (docs/tasks/S1-T4.md criterion 2), so a plain
   `path:` dependency on this package works unaided, from any working
   directory — no environment variable needed. This is done by locating and
   parsing the nearest `.dart_tool/package_config.json` (the same file
   `Isolate.resolvePackageUri` resolves against) and reading this package's
   own `rootUri` out of it directly, since `openSearchSimpliLibrary` must
   stay synchronous and `resolvePackageUri` is `Future`-returning. Falls
   back to the current working directory and the running script's directory
   only if no `package_config.json` can be found (e.g. `pub get` was never
   run) — this package's own dev workflow (`dart test` from inside
   `bindings/dart/search_simpli/`) still works either way. **Only then**, as
   the last fallback for a system-installed library, the bare name
   `libsearch_simpli.dylib` (`.so` on Linux), so a stray copy in the working
   directory or `/usr/local/lib` does not beat the package's own copy. (On Linux the order is exact: first
   `<executable dir>/lib/libsearch_simpli.so`, then the package's own copy,
   then the working-directory and script candidates, then the bare name.) The
   exact claim: inside an app only the shipped copy is ever loaded; in a
   checkout the package's own copy is preferred, and the bare name is the last
   fallback.

A candidate that fails to open never masks a later one; if none opens,
`StateError` lists every path tried, in order.

Every other platform throws `UnsupportedError` from `SearchSimpli.open`
(pass your own library via `SEARCH_SIMPLI_LIBRARY_PATH` or the `library`
parameter if you've built one yourself for another target, e.g. following
ADR 0002's Linux x86_64 target).

### Rebuilding the native libraries

```sh
export SS_ANDROID_NDK=/path/to/android-sdk/ndk/28.2.13676358   # for the Android build
tool/build_native.sh
```

Requires the pinned Zig 0.16.0 toolchain on `PATH` (or `ZIG=/path/to/zig`).
This runs `zig build lib -Doptimize=ReleaseFast` (the shipped mode from 0.13.1,
[ADR 0008](../../../docs/decisions/0008-how-the-library-is-built.md); `ReleaseSmall` before) in `../../../zig/` and
copies the artifacts into `native/` (the iOS binary is linked by
`xcrun --sdk iphoneos clang` from the Zig static library and wrapped as
`native/ios-arm64/search_simpli.framework`; the iOS build needs macOS with
Xcode, and `tool/check_native.sh` verifies the three shipped binaries'
architectures, the framework's 16 KiB segment alignment and its `Info.plist`
keys), plus (if `example/` exists) into
`example/android/app/src/main/jniLibs/arm64-v8a/` so the example app's
copy stays in sync. Without `SS_ANDROID_NDK` set, the macOS library still
rebuilds but the script exits 1 rather than silently leaving a stale
Android library in place. The script also writes `native/SOURCE-SHA256`, a digest of the Zig sources, C header, `contracts/CONTRACTS_VERSION` and `tool/build_native.sh` itself (its link flags shape the iOS binary, since S1-T22) the libraries were built from (computed by `tool/source_digest.py`); the Python test `tests/test_native_freshness.py` recomputes it and fails when the libraries are older than the source.

**`memcpy` in the natives (S4-T18).** Zig 0.16 links its own `compiler_rt`
into every shared library and executable it builds. In `ReleaseSmall`, that
`compiler_rt`'s `memcpy`, `memmove` and `memset` are byte-at-a-time loops,
and they were the library's on every target up to 0.3.11. The build now adds
one more object to every library, `searchd` and the test binaries:
`zig/src/core/fastmem.zig`, compiled with `-fno-builtin` so its loops cannot
become calls to `memcpy`. A `ReleaseSmall` build compiles this one object
`ReleaseFast`, stripped as `ReleaseSmall` would strip it: `ReleaseSmall`'s
machine outliner gave `memcpy` a stack frame and turned its short-length
paths into calls, and most of the library's copies are short. It defines those three functions as strong and
hidden, so each binary binds its own word-wise copy (16-byte vectors,
overlapping windows for short lengths, `memmove` exact in both directions)
and exports nothing new. Zig's Mach-O and ELF linkers prefer the strong
definitions over `compiler_rt`'s and drop `compiler_rt`'s. Apple's linker
refuses two definitions of a name, so before the iOS link `build_native.sh`
localizes `compiler_rt.o`'s three with `xcrun nmedit -R`. On macOS and iOS,
zeroing still calls `libSystem`'s `bzero`; Android has no `bzero`, so the
same zeroing goes through the library's `memset`. `tool/check_native.sh`
checks the result in all three binaries: the most-called function (`memcpy`)
moves 16-byte registers and has no byte loop, Apple's `_memcpy` is that
function and nothing exports it, and the Android library imports no
`memcpy`, `memmove` or `memset`.

## Regenerating the FFI bindings

`lib/src/bindings_generated.dart` is machine-generated from
`../../../zig/include/search_simpli.h` by [`ffigen`](https://pub.dev/packages/ffigen)
— never edit it by hand. Regenerate it whenever the header's shape changes:

```sh
dart pub get
dart run ffigen --config ffigen.yaml
```

`ffigen` needs `libclang`. On a Mac with only Xcode Command Line Tools (no
Homebrew LLVM), `ffigen.yaml`'s `llvm-path` already points at
`/Library/Developer/CommandLineTools/usr` — adjust it if your machine keeps
`libclang` elsewhere. If no `libclang` is available at all (a from-scratch
CI image, for instance), bindings would need to be written by hand from the
header instead; that has not been necessary on this project's dev machine.

## Testing

```sh
dart pub get
dart test
```

`test/conformance_test.dart` (docs/tasks/S1-T2.md criterion 2) needs the
pinned Zig 0.16.0 toolchain on `PATH` — it runs `zig build` in `../../../zig/`
itself (in `setUpAll`) to get a fresh `searchd` binary, then checks:

- The exact [S1-T0](../../../docs/tasks/S1-T0.md) ABI conformance harness
  golden (`zig/tests/abi_test.c`) — `ss_import_json`/`ss_open`/`ss_status`/
  `ss_query`/`ss_evidence` reproduce that golden JSON byte for byte through
  this Dart binding too, not only from C.
- Every query in `fixtures/bm25-golden.json` (generated directly from the
  Python reference, `scripts/gen_bm25_golden.py`) — the FFI binding's top-1
  result matches Python's top-1 path, **and** matches the `searchd query
  --json` CLI's top-1 result for the same published snapshot (chunk id,
  path, and score).

`test/contracts_version_pin_test.dart` fails if `lib/src/
contracts_version.dart`'s `expectedContractsVersion` drifts from the real
`../../../contracts/CONTRACTS_VERSION` file.

## Example app / Android instrumentation smoke test

`example/` is a minimal Flutter app (`docs/tasks/S1-T2.md` criterion 3): it
bundles a tiny, already-published three-document demo snapshot as an asset
(`example/assets/demo_snapshot/`, exactly what `searchd init-demo` writes —
invented content only), copies it into the app's own storage at startup,
opens it with `SearchSimpli.open`, and shows one query's top result on
screen.

```sh
cd example
flutter pub get
flutter test integration_test/app_test.dart -d <device-or-emulator-id>
```

Only one agent should use the emulator at a time; if you share one, take a
lock of your own (a file or a script) before the run and release it after.

**Why the example publishes nothing on-device.** An earlier version of this
example called `importSnapshotJson` (`ss_import_json`) directly on the
device and failed with `ss_import_json: AccessDenied` on a fresh API 34
(Android 14) emulator. The cause is in Zig 0.16's standard library, not this binding:
`Dir.createFileAtomic` (used by the engine's atomic-publication path,
`zig/src/core/publication.zig`) opens an `O_TMPFILE` descriptor before renaming
it into place on Linux targets, and this device's SELinux policy denies
`O_TMPFILE` inside an app's private `files/` directory — confirmed by
reading `lib/std/Io/Threaded.zig`'s `dirCreateFileAtomic`, which turns that
specific `EACCES` into `error.AccessDenied` with no fallback to a
non-`O_TMPFILE` path. `ss_open`/`ss_query` never write, so shipping an
already-published snapshot as an asset sidesteps the issue entirely; the
`ss_import_json`-on-Android gap itself is an engine/std-library question for
a future `docs/tasks/S1-T0.md`-style task, not something this package works
around silently — it's recorded here and in `example/lib/main.dart`'s
header comment.

## Known limitations

- Only macOS arm64, Android arm64 and iOS arm64 have prebuilt libraries (ADR
  0002's current target set). Other platforms need `SEARCH_SIMPLI_LIBRARY_PATH`
  pointed at a library you build yourself.
- `ss_import_json` (`importSnapshotJson`)'s original `O_TMPFILE`/`AccessDenied`
  failure on Android private storage (see "Why the example publishes nothing
  on-device" above) was root-caused and fixed at the engine level by S1-T3's
  portable atomic publish, and confirmed working on-device by the S1-T2/S1-T3
  testers using the rebuilt library directly. This package's own example
  still ships a pre-published asset rather than calling `importSnapshotJson`
  on-device (a separate, still-valid smoke test of `ss_open`/`ss_query`
  alone), so it is not exercised by this package's own instrumentation test.
- `ss_index_folder` is bound as `SearchSimpli.indexFolder` (docs/tasks/S1-T4.md
  criterion 1), with a Mac `dart test` suite and an Android instrumentation
  test against the app's own private storage — see
  `example/integration_test/app_test.dart`.
