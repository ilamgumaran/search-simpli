#!/usr/bin/env python3
"""S6-T29 Part 1, ruling 3, candidate M (mixed): the files of the read path ReleaseFast, the rest ReleaseSmall, by a
change to zig/build.zig and to import lines only. Applied to a copy of a tree (never to the repository); the patch
files m-<tree>.patch in this folder are this script's output against `git archive` copies, and are what
mkbuild.sh applies.

    python3 -I make_m.py COPY_ROOT

The read path (scripts/prototypes/s6t28/rework5/readpath.py from the seven calls the bench makes; readpath_files.py
by file) is the same set of engine files in 1046936, bf54bd3 and 28592b6: the 23 core files in READ_PATH_CORE, the
ops module's four files (all of it but its root operations.zig, which only names them), and the library's root
abi.zig. Zig sets the optimize mode per module, and a file belongs to exactly one module, so:

- each of the 23 core files becomes a module of its own (as S6-T28 rework 4 made profile.zig), compiled ReleaseFast
  in a ReleaseSmall build, importing `core` and every other one of the 23 by name; `core` imports each by name;
- every `@import("<f>.zig")` of one of the 23, in any core file (tests included), becomes `@import("<f>")`;
- in the 23, every `@import("<g>.zig")` of another core file becomes `@import("core").<g>` (core.zig names every
  core file);
- the `operations` module is compiled ReleaseFast in a ReleaseSmall build;
- the library's root module (abi.zig) and searchd's (main.zig) are compiled ReleaseFast in a ReleaseSmall build,
  stripped as ReleaseSmall is. The standard library takes its mode from the root module (a probe: a ReleaseSmall
  root gives std's functions `minsize` even when a ReleaseFast module calls them), and 389-393 of the read path's
  627-632 functions are std's, so a mixed build that leaves the root ReleaseSmall leaves most of the read path to
  the outliner.

Not done here (a Part 2 would): the test steps' module graph (`zig build test` does not build with this copy; only
`zig build lib` and `zig build`), check_layers.py's tables for the 23 modules, docs/layers.md.
"""
import re
import sys
from pathlib import Path

READ_PATH_CORE = ["analysis", "analyzer_v2", "apply", "checksum", "chunker", "engine", "filename_field", "find",
                  "fold", "fuzzy", "hybrid", "lexical_build", "lexical_segment", "manifest", "nfc", "postings",
                  "scope", "scoring", "segment", "segment_v5", "snapshot_open", "title_field", "verb_forms"]


def sub(path: Path, old: str, new: str, count: int = 1) -> None:
    s = path.read_text()
    assert s.count(old) == count, (path, old, s.count(old))
    path.write_text(s.replace(old, new))


def main(argv):
    root = Path(argv[1])
    core = root / "zig" / "src" / "core"
    names = {f.stem for f in core.glob("*.zig")}
    assert set(READ_PATH_CORE) <= names
    fast = set(READ_PATH_CORE)
    changed = 0
    for f in sorted(core.glob("*.zig")):
        s = f.read_text()
        def repl(m):
            target = m.group(1)
            if target in fast:
                return f'@import("{target}")'
            if f.stem in fast and target in names:
                return f'@import("core").{target}'
            return m.group(0)
        t = re.sub(r'@import\("([a-z_0-9]+)\.zig"\)', repl, s)
        if t != s:
            f.write_text(t)
            changed += 1
    build = root / "zig" / "build.zig"
    listed = ", ".join(f'"{n}"' for n in READ_PATH_CORE)
    sub(build, '''    return .{ .core = core, .operations = operations };
}''', f'''    // S6-T29 candidate M (a measurement in Part 1, not shipped): the read path's 23 core files, each a module of
    // its own, ReleaseFast in a ReleaseSmall build; `core` and each of them import every one of them by name.
    const read_path_files = [_][]const u8{{ {listed} }};
    var read_path_modules: [read_path_files.len]*std.Build.Module = undefined;
    for (read_path_files, 0..) |name, i| {{
        read_path_modules[i] = b.createModule(.{{
            .root_source_file = b.path(b.fmt("src/core/{{s}}.zig", .{{name}})),
            .target = target,
            .optimize = if (optimize == .ReleaseSmall) .ReleaseFast else optimize,
        }});
    }}
    for (read_path_files, read_path_modules) |name, module| {{
        core.addImport(name, module);
        module.addImport("core", core);
        if (core.import_table.get("profile")) |profile| module.addImport("profile", profile);
        for (read_path_files, read_path_modules) |other, other_module| {{
            if (!std.mem.eql(u8, other, name)) module.addImport(other, other_module);
        }}
    }}
    return .{{ .core = core, .operations = operations }};
}}''')
    sub(build, '''        .root_source_file = b.path("src/ops/operations.zig"),
        .target = target,
        .optimize = optimize,''', '''        .root_source_file = b.path("src/ops/operations.zig"),
        .target = target,
        // S6-T29 candidate M: the ops module ReleaseFast in a ReleaseSmall build.
        .optimize = if (optimize == .ReleaseSmall) .ReleaseFast else optimize,''')
    sub(build, '''        .root_source_file = b.path("src/interfaces/main.zig"),
        .target = target,
        .optimize = optimize,''', '''        .root_source_file = b.path("src/interfaces/main.zig"),
        .target = target,
        // S6-T29 candidate M: the root (and so the standard library) ReleaseFast, stripped as ReleaseSmall is.
        .optimize = if (optimize == .ReleaseSmall) .ReleaseFast else optimize,
        .strip = if (optimize == .ReleaseSmall) true else null,''')
    sub(build, '''                .root_source_file = b.path("src/interfaces/abi.zig"),
                .target = resolved_target,
                .optimize = optimize,''', '''                .root_source_file = b.path("src/interfaces/abi.zig"),
                .target = resolved_target,
                // S6-T29 candidate M: the root (and so the standard library) ReleaseFast, stripped as ReleaseSmall is.
                .optimize = if (optimize == .ReleaseSmall) .ReleaseFast else optimize,
                .strip = if (optimize == .ReleaseSmall) true else null,''')
    print(f"M: {changed} core files with import lines changed; build.zig: 23 modules, ops and roots ReleaseFast")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
