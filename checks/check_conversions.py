"""Merge gate: no narrowing conversion and no mixed signs (L-08, N-05).

Collects these warnings from both builds, because GCC and Clang do not report the same cases.
"""

import lib

FLAGS = {
    "-Wconversion", "-Wsign-conversion", "-Wsign-compare", "-Wfloat-conversion", "-Warith-conversion",
    "-Wshorten-64-to-32", "-Wimplicit-int-conversion", "-Wimplicit-float-conversion",
    "-Wimplicit-int-float-conversion", "-Wimplicit-const-int-float-conversion", "-Wconstant-conversion",
    "-Wliteral-conversion", "-Wnarrowing", "-Wc++11-narrowing", "-Woverflow", "-Wenum-conversion",
}


def main() -> None:
    needed = {"-Wconversion", "-Wsign-conversion", "-Wall", "-Wextra"}  # -Wall and -Wextra: sign-compare
    if missing := needed - set(lib.frozen("both compilers")):
        lib.cannot_run(f"gate/frozen_build.txt lacks {', '.join(sorted(missing))}")
    builds = [lib.product_build(), lib.analysis_build()]
    findings = [finding for built in builds for finding in lib.diagnostics(built) if finding.rule in FLAGS]
    if not findings:
        for built in builds:
            lib.require(built)
    lib.finish(findings, "none in the GCC and Clang builds")


main()
