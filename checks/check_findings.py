"""Merge gate: no new warning or finding in new or changed code (V-07).

Compiler warnings from both builds, every shared clang-tidy check, and the MISRA checker if one is configured.
Old findings can stay in gate/baseline.txt until somebody changes their line; baseline.py writes that file. It may
only shrink.
"""

import argparse
import re

import lib


def suppressions() -> list[lib.Finding]:
    """A suppression must name its check and give a reason. Otherwise it is a way around the gate."""
    findings = []
    for path in lib.product_files():
        text = lib.read(path)
        lines = text.splitlines()
        for number, line in enumerate(lines, start=1):
            mark = re.search(r"\bNOLINT(?!END)\w*(?:\((?P<checks>[^)]*)\))?(?P<rest>.*)", line)
            if mark and (not mark["checks"] or "*" in mark["checks"] or not re.match(r":\s*\S", mark["rest"])):
                findings.append(lib.Finding(path, number, "V-07", "write NOLINT(<check>): <reason>"))
        for number, content in lib.pragmas(text):
            if re.search(r"\b(?:GCC|clang)\s+diagnostic\s+(?:ignored|warning)\b", content) and "//" not in lines[number - 1]:
                findings.append(lib.Finding(path, number, "V-07", "a disabled warning needs a comment with the reason"))
    return findings


def unlisted_files(built: lib.Build) -> list[lib.Finding]:
    """Most checks look only at the folders in gate.toml, so no other file may be part of the product."""
    known = set(lib.product_files())
    unknown = [path for path in lib.shipped_files(built) if path not in known and not lib.in_folder(path, "exempt")]
    text = "is part of the product, but in no folder of [code] in gate/gate.toml, or has an unknown ending"
    return [lib.Finding(path, 0, "V-07", text) for path in unknown]


def misra() -> list[lib.Finding]:
    command = lib.SETTINGS["misra"]["command"]
    if not command:
        lib.notice("no MISRA checker is configured ([misra] in gate/gate.toml), so MISRA C++:2023 is not checked")
        return []
    done = lib.run(command)
    lines = re.findall(r"^(\S+?):(\d+)(?::\d+)?: (.*) \[([^\]]+)\]$", done.stdout, re.MULTILINE)
    if done.returncode != 0 and not lines:
        lib.cannot_run(f"the MISRA checker fails\n{done.stdout[-2000:]}")
    return [lib.Finding(lib.relative(path), int(line), rule, text) for path, line, text, rule in lines]


def longer_baseline(base: str | None) -> list[lib.Finding]:
    start = lib.merge_base(base)
    # A project that already had the gate cannot add a baseline later. When it adopts the gate, it can.
    if not start or lib.git("show", f"{start}:./gate/gate.toml") is None or not lib.BASELINE.exists():
        return []
    before = lib.git("show", f"{start}:./gate/baseline.txt") or ""
    added = lib.baseline_entries(lib.BASELINE.read_text(encoding="utf-8")) - lib.baseline_entries(before)
    text = "the baseline may only shrink"
    return [lib.Finding("gate/baseline.txt", 0, "V-07", f"{text}: {entry}") for entry in added.elements()]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", default=lib.default_base(), help="branch or commit to compare the baseline with")
    options = parser.parse_args()

    configuration = lib.clang_tidy("--verify-config")
    if configuration.returncode != 0 or "warning:" in configuration.stdout:
        lib.cannot_run(f"clang-tidy --verify-config complains about its settings\n{configuration.stdout}")

    if (own := lib.own_setting_files()) and not lib.LISTING:
        print(f"note: the project replaces shared settings: {', '.join(own)}")

    builds = [lib.product_build(), lib.analysis_build()]
    findings = [f for built in builds for f in lib.diagnostics(built) if not lib.in_folder(f.path, "exempt")]
    errors = [finding for finding in findings if finding.rule == "error"]
    if errors and not lib.LISTING:
        lib.finish(errors, "")
    for built in builds:
        if errors or not (built.ok or findings):
            lib.require(built)
    findings += lib.tidy() + suppressions() + unlisted_files(builds[0]) + misra()
    if not lib.LISTING:
        findings += longer_baseline(options.base)
    lib.finish(findings, "no new finding")


main()
