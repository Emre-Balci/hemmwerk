"""Merge gate: the unit tests and a short simulation pass (FS-26, S-09, N-07, M-12).

Runs them in the product build, in the Clang build and in one build per sanitizer, because the sanitizers cannot
be combined: ASan with UBSan, TSan, MSan, and RTSan with the counting allocator. A test with the CTest label
no-<preset> does not run in that preset.

  check_tests.py            all presets of [builds] tests
  check_tests.py asan tsan  only these
"""

import re
import sys
from concurrent.futures import ThreadPoolExecutor

import lib


def run_preset(preset: str, environment: dict[str, str]) -> tuple[list[lib.Finding], int]:
    built = lib.build(preset, "all")
    if not built.ok:
        errors = lib.diagnostics(built) or [lib.Finding("CMakeLists.txt", 0, "error", built.log[-1500:])]
        return [lib.Finding(e.path, e.line, e.rule, f"{preset}: {e.text}") for e in errors], 0
    ctest = ["ctest", "--test-dir", str(built.folder)]
    left_out = re.findall(r"Test\s+#\d+: (\S+)", lib.run([*ctest, "-N", "-L", f"^no-{preset}$"]).stdout)
    if left_out:
        lib.notice(f"not in the {preset} build: {', '.join(left_out)}")
    command = [*ctest, "-LE", f"^no-{preset}$", "--output-on-failure", "--no-tests=error", "--timeout", "120"]
    done = lib.run(command, env=environment)
    names = re.findall(r"^\s*\d+/\d+ Test\s+#\d+: (\S+) \.*\s*(\S+)", done.stdout, re.MULTILINE)
    failed = [name for name, verdict in names if verdict != "Passed"]
    if done.returncode != 0:
        print(f"--- {preset}\n{done.stdout}")
        failed = failed or ["ctest"]
    findings = [lib.Finding("tests", 0, "FS-26", f"{name} fails in the {preset} build") for name in failed]
    return findings + lib.banned_flags(built), len(names)


def main() -> None:
    known = lib.SETTINGS["builds"]["tests"]
    presets = sys.argv[1:] or known
    if unknown := set(presets) - set(known):
        lib.cannot_run(f"not in [builds] tests of gate/gate.toml: {', '.join(sorted(unknown))}")
    lib.BUILD_ROOT.mkdir(parents=True, exist_ok=True)
    for entry in lib.SETTINGS["sanitizer"]["ignore"]:
        lib.notice(f"the {entry['sanitizer']} sanitizer ignores {entry['file']}: {entry['reason']}")
    lanes = max(1, min(len(presets), lib.CPUS // 2))
    lib.CPUS = max(1, lib.CPUS // lanes)
    environment = lib.sanitizer_environment()
    with ThreadPoolExecutor(lanes) as pool:
        results = list(pool.map(lambda preset: run_preset(preset, environment), presets))
    findings = [finding for found, _ in results for finding in found]
    passed = ", ".join(f"{count} tests in {preset}" for preset, (_, count) in zip(presets, results))
    lib.finish(findings, passed)


main()
