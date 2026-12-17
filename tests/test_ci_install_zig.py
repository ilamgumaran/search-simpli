"""S6-T50: scripts/ci_install_zig.sh, run with stand-ins and no network.

The script is run with curl, sha256sum, tar, python3 (for `-m pip`) and zig
replaced by small shell scripts first on PATH in a temporary folder; the
stand-ins record how they were called and act on environment switches."""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "ci_install_zig.sh"
SHA256 = "70e49664a74374b48b51e6f3fdfbf437f6395d42509050588bd49abe52ba3d00"
REQUIREMENT = (
    "ziglang==0.16.0 "
    "--hash=sha256:9fcda73f62b851dd72a54b710ad40a209896db14cfb13649e62191243556342b"
)

# Each stand-in appends its arguments to $CALLS.
CURL = """#!/bin/sh
echo "curl $*" >> "$CALLS"
out=
while [ $# -gt 0 ]; do
  if [ "$1" = "--output" ]; then out="$2"; fi
  shift
done
if [ "${CURL_EXIT:-0}" != 0 ]; then exit "$CURL_EXIT"; fi
echo archive > "$out"
"""
SHA256SUM = """#!/bin/sh
echo "sha256sum $*" >> "$CALLS"
cat >> "$CALLS"
if [ "${SHA_OK:-1}" = 1 ]; then exit 0; else exit 1; fi
"""
TAR = """#!/bin/sh
echo "tar $*" >> "$CALLS"
mkdir -p "$RUNNER_TEMP/zig-x86_64-linux-0.16.0"
printf '#!/bin/sh\\necho "%s"\\n' "$ZIG_VERSION" > "$RUNNER_TEMP/zig-x86_64-linux-0.16.0/zig"
chmod +x "$RUNNER_TEMP/zig-x86_64-linux-0.16.0/zig"
"""
# python3 -m pip install --target DIR ... -r FILE
PYTHON3 = """#!/bin/sh
echo "python3 $*" >> "$CALLS"
target=
req=
while [ $# -gt 0 ]; do
  if [ "$1" = "--target" ]; then target="$2"; fi
  if [ "$1" = "-r" ]; then req="$2"; fi
  shift
done
echo "pip-requirements: $(cat "$req")" >> "$CALLS"
if [ "${PIP_OK:-1}" != 1 ]; then exit 1; fi
mkdir -p "$target/ziglang"
printf '#!/bin/sh\\necho "%s"\\n' "$ZIG_VERSION" > "$target/ziglang/zig"
chmod +x "$target/ziglang/zig"
"""


class InstallZigTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.runner = self.root / "runner"
        self.runner.mkdir()
        self.calls = self.root / "calls.txt"
        self.calls.write_text("")
        self.path_file = self.root / "github_path"
        self.env_file = self.root / "github_env"
        self.path_file.write_text("")
        self.env_file.write_text("")
        for name, body in (
            ("curl", CURL),
            ("sha256sum", SHA256SUM),
            ("tar", TAR),
            ("python3", PYTHON3),
        ):
            f = self.bin / name
            f.write_text(body)
            f.chmod(f.stat().st_mode | stat.S_IXUSR)

    def run_script(self, **switches: str) -> subprocess.CompletedProcess:
        env = {
            "PATH": f"{self.bin}{os.pathsep}/usr/bin{os.pathsep}/bin",
            "RUNNER_TEMP": str(self.runner),
            "GITHUB_PATH": str(self.path_file),
            "GITHUB_ENV": str(self.env_file),
            "CALLS": str(self.calls),
            "ZIG_VERSION": "0.16.0",
        }
        env.update(switches)
        bash = shutil.which("bash") or "/bin/bash"
        return subprocess.run(
            [bash, str(SCRIPT)], env=env, capture_output=True, text=True, timeout=60
        )

    def calls_text(self) -> str:
        return self.calls.read_text()

    def assert_exports(self, zig_dir: Path) -> None:
        self.assertEqual(self.path_file.read_text(), f"{zig_dir}\n")
        self.assertEqual(
            self.env_file.read_text(),
            f"ZIG_GLOBAL_CACHE_DIR={self.runner}/zig-cache\n",
        )

    def assert_exports_empty(self) -> None:
        self.assertEqual(self.path_file.read_text(), "")
        self.assertEqual(self.env_file.read_text(), "")

    def test_download_succeeds_uses_direct_and_never_pip(self) -> None:
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ci_install_zig: source=direct", r.stdout)
        calls = self.calls_text()
        self.assertIn("curl --fail", calls)
        self.assertIn(f"{SHA256}  {self.runner}/zig-x86_64-linux-0.16.0.tar.xz", calls)
        self.assertNotIn("python3", calls)
        self.assert_exports(self.runner / "zig-x86_64-linux-0.16.0")

    def test_curl_timeout_falls_back_to_pip(self) -> None:
        r = self.run_script(CURL_EXIT="28")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ci_install_zig: source=pip (curl exit 28)", r.stdout)
        calls = self.calls_text()
        self.assertIn(f"pip-requirements: {REQUIREMENT}", calls)
        self.assertIn("-m pip install", calls)
        self.assertIn("--require-hashes", calls)
        self.assertIn("--only-binary :all:", calls)
        self.assertIn("--no-deps", calls)
        self.assertIn(f"--target {self.runner}/zig-pip", calls)
        self.assertNotIn("sha256sum", calls)
        self.assert_exports(self.runner / "zig-pip" / "ziglang")

    def test_curl_http_error_falls_back_to_pip(self) -> None:
        r = self.run_script(CURL_EXIT="22")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ci_install_zig: source=pip (curl exit 22)", r.stdout)
        self.assertIn("--require-hashes", self.calls_text())
        self.assert_exports(self.runner / "zig-pip" / "ziglang")

    def test_wrong_sha256_fails_without_pip(self) -> None:
        r = self.run_script(SHA_OK="0")
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("python3", self.calls_text())
        self.assertNotIn("source=pip", r.stdout)
        self.assert_exports_empty()

    def test_pip_failure_fails(self) -> None:
        r = self.run_script(CURL_EXIT="28", PIP_OK="0")
        self.assertNotEqual(r.returncode, 0)
        self.assert_exports_empty()

    def test_other_version_from_direct_fails(self) -> None:
        r = self.run_script(ZIG_VERSION="0.15.2")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("source=direct", r.stdout)
        self.assert_exports_empty()

    def test_other_version_from_pip_fails(self) -> None:
        r = self.run_script(CURL_EXIT="28", ZIG_VERSION="0.15.2")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("source=pip", r.stdout)
        self.assert_exports_empty()


if __name__ == "__main__":
    unittest.main()
