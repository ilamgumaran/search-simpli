#!/bin/bash
# S6-T29 Part 1, ruling 3 (candidate M): which optimize mode the standard library's code takes when modules differ.
# A root module and a dependency module, each calling std.mem.sort; Zig 0.16.0 compiles them (aarch64-macos) with
# the root ReleaseFast and the dependency ReleaseSmall, then the other way round, and prints each function of the
# optimized LLVM IR with whether it carries `minsize` (the attribute ReleaseSmall gives, which LLVM's machine
# outliner works on). Not part of any library.
#   std_mode_probe.sh WORKDIR        (WORKDIR must not exist; Zig on PATH)
set -u
W="$1"
[ -e "$W" ] && { echo "$W exists"; exit 3; }
mkdir -p "$W" && cd "$W" || exit 4
cat > root.zig <<'EOF'
const std = @import("std");
const dep = @import("dep");
export fn rootSort(a: [*]u32, n: usize) void {
    std.mem.sort(u32, a[0..n], {}, std.sort.asc(u32));
}
export fn rootCallsDep(a: [*]u32, n: usize) u32 {
    return dep.depWork(a[0..n]);
}
EOF
cat > dep.zig <<'EOF'
const std = @import("std");
pub fn depWork(s: []u32) u32 {
    std.mem.sort(u32, s, {}, std.sort.desc(u32));
    var t: u32 = 0;
    for (s) |x| t +%= x;
    return t;
}
EOF
G=(--cache-dir "$W/c" --global-cache-dir "$W/g" -target aarch64-macos -fno-emit-bin)
show() {
  python3 -I - "$1" <<'PY'
import re, sys
s = open(sys.argv[1]).read()
groups = dict(re.findall(r'^attributes (#\d+) = \{([^}]*)\}', s, re.M))
rows = []
for m in re.finditer(r'^define [^@]*@"?([^"(]+)"?\(.*\)[^#{]*(#\d+)', s, re.M):
    rows.append((re.sub(r"__anon_\d+", "", m.group(1)), "minsize" in groups.get(m.group(2), "")))
for name, small in sorted(set(rows)):
    print(f"  {name:50} {'minsize' if small else 'no minsize'}")
PY
}
echo "--- root ReleaseFast, dependency ReleaseSmall"
zig build-obj "${G[@]}" -femit-llvm-ir=fast-root.ll -OReleaseFast --dep dep -Mroot=root.zig -OReleaseSmall -Mdep=dep.zig
show fast-root.ll
echo "--- root ReleaseSmall, dependency ReleaseFast"
zig build-obj "${G[@]}" -femit-llvm-ir=small-root.ll -OReleaseSmall --dep dep -Mroot=root.zig -OReleaseFast -Mdep=dep.zig
show small-root.ll
