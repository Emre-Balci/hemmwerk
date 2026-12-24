"""Merge gate: no result or error is ignored (S-11).

[[nodiscard]] on a function or on its result type makes the compilers report an ignored result. A result that is
ignored on purpose needs a cast to void and a comment, which no compiler asks for, so this script does.
"""

import re

import lib

FLAGS = {"-Wunused-result", "-Wunused-value", "-Wunused-comparison"}
CHECKS = ["bugprone-unused-return-value"]
IGNORED = re.compile(r"\(\s*void\s*\)\s*[\w:.>\-]+\s*\(|\bstatic_cast\s*<\s*void\s*>\s*\(|\bstd::ignore\s*=(?!=)")


def main() -> None:
    lib.require_checks(CHECKS)
    builds = [lib.product_build(), lib.analysis_build()]
    findings = [finding for built in builds for finding in lib.diagnostics(built) if finding.rule in FLAGS]
    for path in lib.product_files():
        text = lib.read(path)
        lines = text.splitlines()
        code = lib.code_only(text)
        for match in IGNORED.finditer(code):
            number = lib.line_of(code, match.start())
            above = lines[number - 2].strip() if number > 1 else ""
            if "//" not in lines[number - 1] and not above.startswith("//"):
                findings.append(lib.Finding(path, number, "S-11", "say in a comment why this result is ignored"))
    findings += lib.tidy(CHECKS)
    lib.finish(findings, "every result is used, or ignored with a reason")


main()
