"""S6-T50 validation 1: cases the builder's test lets a changed script pass."""

from __future__ import annotations

import os
import subprocess
import unittest

import tests.test_ci_install_zig as base

CURL_FLAGS = (
    "--fail --show-error --location --silent "
    "--connect-timeout 20 --max-time 180 "
    "--retry 3 --retry-delay 2 --retry-max-time 240 "
    "https://ziglang.org/download/0.16.0/zig-x86_64-linux-0.16.0.tar.xz"
)
# A curl that exits 0 but writes nothing, and one that leaves a partial file then fails.
EMPTY_CURL = '#!/bin/sh\necho "curl $*" >> "$CALLS"\nwhile [ $# -gt 0 ]; do [ "$1" = --output ] && : > "$2"; shift; done\nexit 0\n'
PARTIAL_CURL = '#!/bin/sh\necho "curl $*" >> "$CALLS"\nwhile [ $# -gt 0 ]; do [ "$1" = --output ] && echo partial > "$2"; shift; done\nexit 28\n'
BAD_TAR = '#!/bin/sh\necho "tar $*" >> "$CALLS"\nexit 2\n'


class InstallZigV1Tests(base.InstallZigTests):
    # Reuse setUp and run_script only: drop the inherited test methods.
    pass


for _name in [n for n in dir(base.InstallZigTests) if n.startswith("test_")]:
    setattr(InstallZigV1Tests, _name, None)


def _put(case: base.InstallZigTests, name: str, body: str) -> None:
    f = case.bin / name
    f.write_text(body)
    f.chmod(0o755)


class Cases(InstallZigV1Tests):
    def test_curl_flags_and_limits_are_exactly_todays(self) -> None:
        self.run_script()
        line = [c for c in self.calls_text().splitlines() if c.startswith("curl ")][0]
        self.assertTrue(line.startswith("curl " + CURL_FLAGS.rsplit(" ", 1)[0] + " "), line)
        self.assertIn(CURL_FLAGS.rsplit(" ", 1)[1], line)
        self.assertIn(f"--output {self.runner}/zig-x86_64-linux-0.16.0.tar.xz", line)

    def test_curl_zero_with_empty_file_fails_and_never_pip(self) -> None:
        _put(self, "curl", EMPTY_CURL)
        r = self.run_script(SHA_OK="0")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("source=direct", r.stdout)
        self.assertNotIn("python3", self.calls_text())
        self.assert_exports_empty()

    def test_partial_archive_after_curl_failure_is_not_used(self) -> None:
        _put(self, "curl", PARTIAL_CURL)
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stderr)
        calls = self.calls_text()
        self.assertIn("source=pip (curl exit 28)", r.stdout)
        self.assertNotIn("sha256sum", calls)
        self.assertNotIn("tar ", calls)
        self.assert_exports(self.runner / "zig-pip" / "ziglang")

    def test_tar_failure_fails(self) -> None:
        _put(self, "tar", BAD_TAR)
        r = self.run_script()
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("python3", self.calls_text())
        self.assert_exports_empty()

    def test_unset_runner_variables_fail(self) -> None:
        for var in ("RUNNER_TEMP", "GITHUB_PATH", "GITHUB_ENV"):
            with self.subTest(var=var):
                self.calls.write_text("")
                env = {
                    "PATH": f"{self.bin}{os.pathsep}/usr/bin{os.pathsep}/bin",
                    "RUNNER_TEMP": str(self.runner),
                    "GITHUB_PATH": str(self.path_file),
                    "GITHUB_ENV": str(self.env_file),
                    "CALLS": str(self.calls),
                    "ZIG_VERSION": "0.16.0",
                }
                del env[var]
                r = subprocess.run(
                    ["/bin/bash", str(base.SCRIPT)], env=env, capture_output=True,
                    text=True, timeout=60,
                )
                self.assertNotEqual(r.returncode, 0)

    def test_pip_source_exports_nothing_when_zig_not_executable(self) -> None:
        _put(self, "python3", base.PYTHON3.replace('chmod +x "$target/ziglang/zig"', ":"))
        r = self.run_script(CURL_EXIT="28")
        self.assertNotEqual(r.returncode, 0)
        self.assert_exports_empty()


if __name__ == "__main__":
    unittest.main()
