#!/bin/bash
# S6-T28 verifier, fourth pass (V1): is check_layers' rule for the new `profile` module right, and not a loosening?
# Each case is one edit in its own scratch `git archive 280976d`; check_layers is run there and its exit and the
# lines naming the edited file are shown.
#   bash layers_probe.sh SCRATCH REPO
set -u
S=$1
REPO=$2
O=$S/v4/layers
mkdir -p "$O"
case_run() {  # name, file, line to append
  local d=$O/$1
  mkdir -p "$d"
  (cd "$REPO" && git archive 280976d | tar -x -C "$d")
  printf '%s\n' "$3" >> "$d/zig/src/$2"
  (cd "$d" && python3 -I scripts/check_layers.py > "$d.out" 2>&1)
  local rc=$?
  echo "== $1: append to $2: $3"
  echo "   check_layers exit $rc"
  grep -F "$(basename "$2")" "$d.out" | head -3 | cut -c1-260 | sed 's/^/   /'
}
d=$O/unchanged; mkdir -p "$d"; (cd "$REPO" && git archive 280976d | tar -x -C "$d"); (cd "$d" && python3 -I scripts/check_layers.py > "$d.out" 2>&1); echo "== unchanged: check_layers exit $?"
case_run profile-imports-operations core/profile.zig 'const forbidden_ops = @import("operations");'
case_run profile-imports-interfaces core/profile.zig 'const forbidden_if = @import("interfaces");'
case_run profile-imports-build-options core/profile.zig 'const forbidden_bo = @import("build_options");'
case_run profile-imports-ops-file core/profile.zig 'const forbidden_file = @import("../ops/ops.zig");'
case_run other-core-file-imports-core core/chunker.zig 'const forbidden_core = @import("core");'
case_run ops-file-imports-profile ops/ops.zig 'const forbidden_profile = @import("profile");'
case_run interfaces-file-imports-profile interfaces/cli.zig 'const forbidden_profile = @import("profile");'
case_run profile-imports-core-again core/profile.zig 'const allowed_core = @import("core");'
