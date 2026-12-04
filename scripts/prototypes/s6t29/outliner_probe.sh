#!/bin/bash
# S6-T29 Part 1, ruling 3 (the fourth group): what Zig 0.16.0 accepts, and refuses, to keep ReleaseSmall and turn
# LLVM's machine outliner off. A probe of three functions sharing one loop body (the outliner's food), compiled for
# aarch64-macos in a fresh folder with its own caches; each way prints its own result or Zig's refusal, and the
# count of OUTLINED_FUNCTION_* symbols where an object is made. Not part of any library.
#   outliner_probe.sh WORKDIR        (WORKDIR must not exist; Zig on PATH)
set -u
W="$1"
[ -e "$W" ] && { echo "$W exists"; exit 3; }
mkdir -p "$W" && cd "$W" || exit 4
G=(--cache-dir "$W/c" --global-cache-dir "$W/g")
T=(-target aarch64-macos)
for k in 1 2 3; do
  cat >> p.zig <<EOF
export fn f$k(a: [*]u64, n: usize) u64 {
    var s: u64 = $((5 + 2 * k));
    var i: usize = 0;
    while (i < n) : (i += 1) {
        s = (s *% 2654435761) ^ (a[i] << 3) +% a[(i + 1) % n];
        a[i] = (s -% 1) & s;
    }
    return s +% $k;
}
EOF
done
cat > q.zig <<'EOF'
export fn g(x: u32) u32 {
    @setOptimizeMode(.ReleaseFast);
    return x +% 1;
}
EOF
outl() { if [ -s "$1" ]; then echo "  -> $1 made, OUTLINED_FUNCTION_* symbols: $(nm "$1" | grep -c OUTLINED_FUNCTION)"; else echo "  -> no object"; fi; }
text() { size -m "$1" | awk -F': ' '/__text/ {print $2}'; }
say() { echo "--- $1"; }
say "1. ReleaseSmall, nothing else (the baseline)"
zig build-obj p.zig -O ReleaseSmall "${T[@]}" "${G[@]}" -femit-bin=p-s.o 2>&1 | head -3; outl p-s.o
say "2. ReleaseFast (no minsize, so no outliner)"
zig build-obj p.zig -O ReleaseFast "${T[@]}" "${G[@]}" -femit-bin=p-f.o 2>&1 | head -3; outl p-f.o
say "3. -mllvm -enable-machine-outliner=never"
zig build-obj p.zig -O ReleaseSmall "${T[@]}" "${G[@]}" -mllvm -enable-machine-outliner=never -femit-bin=p-3.o 2>&1 | head -3; outl p-3.o
say "4. -mno-outline (clang's switch)"
zig build-obj p.zig -O ReleaseSmall "${T[@]}" "${G[@]}" -mno-outline -femit-bin=p-4.o 2>&1 | head -3; outl p-4.o
say "5. -fno-outline"
zig build-obj p.zig -O ReleaseSmall "${T[@]}" "${G[@]}" -fno-outline -femit-bin=p-5.o 2>&1 | head -3; outl p-5.o
say "6. a CPU feature: -mcpu=apple_m1-outline (no such feature is expected)"
zig build-obj p.zig -O ReleaseSmall -target aarch64-macos -mcpu=apple_m1-outline "${G[@]}" -femit-bin=p-6.o 2>&1 | head -3; outl p-6.o
say "7. a per-function builtin: @setOptimizeMode"
zig build-obj q.zig -O ReleaseSmall "${T[@]}" "${G[@]}" -femit-bin=q-7.o 2>&1 | head -3; outl q-7.o
say "8. link-time optimization: zig build-lib -dynamic -flto (Mach-O)"
zig build-lib p.zig -dynamic -O ReleaseSmall "${T[@]}" "${G[@]}" -flto -femit-bin=p-8.dylib 2>&1 | head -3; outl p-8.dylib
say "9. the LLVM bitcode Zig writes (-femit-llvm-bc; its help says optimized, 9d shows it is not), compiled again by zig build-obj"
zig build-obj p.zig -O ReleaseSmall "${T[@]}" "${G[@]}" -fno-emit-bin -femit-llvm-bc=p.bc 2>&1 | head -3
[ -f p.bc ] && echo "  -> p.bc made ($(stat -f %z p.bc) B)"
say "9a. the bitcode compiled again, no flag (does it give back the baseline?)"
zig build-obj p.bc -O ReleaseSmall "${T[@]}" "${G[@]}" -femit-bin=p-9a.o 2>&1 | head -3; outl p-9a.o
say "9b. the bitcode compiled again with -cflags -mno-outline --"
zig build-obj -cflags -mno-outline -- p.bc -O ReleaseSmall "${T[@]}" "${G[@]}" -femit-bin=p-9b.o 2>&1 | head -3; outl p-9b.o
say "9c. the bitcode compiled again with -cflags -mllvm -enable-machine-outliner=never --"
zig build-obj -cflags -mllvm -enable-machine-outliner=never -- p.bc -O ReleaseSmall "${T[@]}" "${G[@]}" -femit-bin=p-9c.o 2>&1 | head -3; outl p-9c.o
for o in p-9a.o p-9b.o p-9c.o; do
  [ -s "$o" ] && echo "  $o __text $(text "$o") B; baseline p-s.o $(text p-s.o) B"
done
[ -f p-9a.o ] && { otool -tv p-s.o | tail -n +2 > s.txt; otool -tv p-9a.o | tail -n +2 > 9a.txt; cmp -s s.txt 9a.txt && echo "  9a's instructions are the baseline's" || echo "  9a's instructions differ from the baseline's"; }
say "9d. is -femit-llvm-bc's file the unoptimized module (--verbose-llvm-bc, which Zig's help calls unoptimized)?"
zig build-obj p.zig -O ReleaseSmall "${T[@]}" --cache-dir "$W/c9d" --global-cache-dir "$W/g" -fno-emit-bin --verbose-llvm-bc=p-pre.bc 2>&1 | head -3
cmp -s p.bc p-pre.bc && echo "  p.bc is byte for byte the unoptimized bitcode" || echo "  p.bc differs from the unoptimized bitcode"
