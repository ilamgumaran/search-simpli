#!/usr/bin/env bash
# S6-T50: install the pinned Zig 0.16.0 for the two Linux jobs of
# .github/workflows/checks.yml.
#
# First source: the archive from ziglang.org, checked against its sha256.
# Second source, only when that download itself fails (curl exits non-zero):
# the ziglang package from the Python package index, with its hash pinned.
# An archive that downloads but does not match its sha256 is never worked
# around: the script fails there.
#
# Reads RUNNER_TEMP, GITHUB_PATH and GITHUB_ENV (set by GitHub's runner).
# Prints one line, `ci_install_zig: source=direct` or
# `ci_install_zig: source=pip (curl exit N)`.
set -euo pipefail

archive="$RUNNER_TEMP/zig-x86_64-linux-0.16.0.tar.xz"
archive_url="https://ziglang.org/download/0.16.0/zig-x86_64-linux-0.16.0.tar.xz"
expected_sha256="70e49664a74374b48b51e6f3fdfbf437f6395d42509050588bd49abe52ba3d00"
pip_requirement="ziglang==0.16.0 --hash=sha256:9fcda73f62b851dd72a54b710ad40a209896db14cfb13649e62191243556342b"

curl_status=0
curl --fail --show-error --location --silent \
  --connect-timeout 20 --max-time 180 \
  --retry 3 --retry-delay 2 --retry-max-time 240 \
  "$archive_url" --output "$archive" || curl_status=$?

if [ "$curl_status" -eq 0 ]; then
  echo "ci_install_zig: source=direct"
  printf '%s  %s\n' "$expected_sha256" "$archive" | sha256sum --check --status
  tar -xf "$archive" -C "$RUNNER_TEMP"
  zig_dir="$RUNNER_TEMP/zig-x86_64-linux-0.16.0"
else
  echo "ci_install_zig: source=pip (curl exit $curl_status)"
  requirements="$RUNNER_TEMP/zig-pip-requirements.txt"
  printf '%s\n' "$pip_requirement" > "$requirements"
  python3 -m pip install --target "$RUNNER_TEMP/zig-pip" \
    --require-hashes --only-binary :all: --no-deps -r "$requirements"
  zig_dir="$RUNNER_TEMP/zig-pip/ziglang"
fi

test -x "$zig_dir/zig"
test "$("$zig_dir/zig" version)" = "0.16.0"
echo "$zig_dir" >> "$GITHUB_PATH"
echo "ZIG_GLOBAL_CACHE_DIR=$RUNNER_TEMP/zig-cache" >> "$GITHUB_ENV"
