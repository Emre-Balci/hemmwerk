"""Merge gate: compiler, language version and flags match the frozen list (B-01, B-02, B-08).

Compares the commands in the build log with frozen_build.txt: the product must be built by the frozen compilers with
exactly these flags in exactly this order. No target may use a flag of [never], and no source file may change flags
on its own.
"""

import re
import shlex
from pathlib import Path

import lib

COMPILER = re.compile(r"(?:.*[-/])?(?:g\+\+|gcc|clang\+\+|clang|c\+\+|cc|icpx|icx)(?:-\d+)?")
PRAGMAS = [
    (r"\b(?:GCC|clang)\s+(?:optimize|target|fp|attribute)\b", "B-01", "changes the code generation inside the file"),
    (r"\bSTDC\s+(?:FP_CONTRACT|CX_LIMITED_RANGE)\s+ON\b|^\s*float_control\b", "B-02",
     "changes the floating-point rules inside the file"),
    (r"\b(?:GCC|clang)\s+system_header\b", "V-07", "hides all warnings of the file"),
    (r"^\s*#", "B-01", "is made from a macro argument, so that no script can read it"),
]
ATTRIBUTES = re.compile(r"__attribute(?:__)?\s*\(\(.*?\)\)|\[\[.*?\]\]", re.DOTALL)
FLAG_ATTRIBUTE = re.compile(r"\b_*(?:optimize|target|target_clones|no_stack_protector)_*\b")
HARDENING = re.compile(r"#\s*(?:undef|define)\s+_(?:GLIBCXX|LIBCPP|FORTIFY)\w*")


def check_versions() -> list[lib.Finding]:
    listed = lib.frozen("tools")
    findings = []
    for name, version in zip(listed[::2], listed[1::2]):
        lib.tool(re.sub(r"-\d+$", "", name))
        found = re.search(r"\d+\.\d+\.\d+", lib.run([name, "--version"]).stdout)
        if not found or found[0] != version:
            text = f"{name} is version {found[0] if found else 'unknown'}, frozen is {version}"
            findings.append(lib.Finding("gate/frozen_build.txt", 0, "B-01", text))
    return findings


def commands(log: str) -> list[list[str]]:
    """Every call of a compiler in the log of ninja -v."""
    found = []
    for line in log.splitlines():
        step = re.match(r"\[\d+/\d+\] (.*)", line)
        for part in step[1].split(" && ") if step else []:
            try:
                words = shlex.split(part)
            except ValueError:
                words = part.split()
            if words and COMPILER.fullmatch(words[0]):
                found.append(words)
    return found


def flags_of(words: list[str]) -> tuple[list[str], str, list[str]]:
    """The flags of a command that can change the product, its source file ("" when it links) and its system folders."""
    flags, source, system = [], "", []
    arguments = iter(words[1:])
    for word in arguments:
        if word in {"-o", "-MF", "-MT", "-MQ", "-I"}:
            next(arguments, "")
        elif word == "-isystem":
            system.append(next(arguments, ""))
        elif word == "-Xlinker":
            option = next(arguments, "")
            if not option.startswith("--dependency-file="):
                flags.append(f"-Wl,{option}")
        elif word == "-c":
            source = next(arguments, "")
        elif word.startswith(("-I", "-L", "-l", "-Wl,--dependency-file=")) or word in {"-MD", "-MMD"}:
            continue
        elif word.startswith(("-", "@")):
            flags.append(word)
    return flags, source, system


def compare(place: str, actual: list[str], expected: list[str]) -> list[lib.Finding]:
    if lib.in_folder(place, "exempt"):  # foreign code: the same code generation, but its own warnings
        actual, expected = ([flag for flag in flags if not flag.lower().startswith("-w")] for flags in (actual, expected))
    if actual == expected:
        return []
    extra = [f"built with {flag}, which is not in gate/frozen_build.txt" for flag in actual if flag not in expected]
    missing = [f"built without the frozen flag {flag}" for flag in expected if flag not in actual]
    texts = extra + missing or ["the frozen flags are in another order, or one appears twice"]
    return [lib.Finding(place, 0, "B-01", text) for text in texts]


def check_build(built: lib.Build, kind: str, compiler: str) -> tuple[list[lib.Finding], int]:
    """The findings of one build, and how many source files it has compiled."""
    expected = lib.frozen("both compilers") + lib.frozen(kind)
    findings = lib.banned_flags(built)
    compiled, linked = set(), 0
    for words in commands(built.log):
        flags, source, system = flags_of(words)
        place = lib.place(source, built.folder) if source else f"{built.preset} link command"
        if Path(words[0]).name != compiler:
            findings.append(lib.Finding(place, 0, "B-01", f"built with {words[0]} instead of {compiler}"))
        findings += compare(place, flags, expected if source else lib.frozen("link"))
        for folder in (lib.relative(name, built.folder) for name in system):
            if not folder.startswith(("/", "build/")) and not lib.in_folder(folder, "exempt"):
                findings.append(lib.Finding(place, 0, "V-07", f"-isystem {folder} hides the warnings of the headers there"))
        if source:
            compiled.add(place)
        else:
            linked += 1
    for path in set(lib.product_sources(built)) - compiled:
        text = f"the {built.preset} log shows no compiler command for this file: is it called through another program?"
        findings.append(lib.Finding(path, 0, "B-01", text))
    if not linked and built.ok:
        if names := lib.programs(built):
            lib.cannot_run(f"the log of the {built.preset} build does not show how {', '.join(names)} is linked")
        print(f"note: the product has no program, so there are no link flags to check in {built.preset}")
    return findings, len(compiled)


def check_sources() -> list[lib.Finding]:
    findings = []
    for path in lib.product_files():
        text = lib.read(path)
        code = lib.code_only(text)
        for line, content in lib.pragmas(text):
            for pattern, rule, what in PRAGMAS:
                if re.search(pattern, content):
                    findings.append(lib.Finding(path, line, rule, f"this pragma {what}"))
        for match in ATTRIBUTES.finditer(code):
            if FLAG_ATTRIBUTE.search(match[0]):
                findings.append(lib.Finding(path, lib.line_of(code, match.start()), "B-01", "gives one function other flags"))
        for match in HARDENING.finditer(code):
            text = "changes the library hardening inside the file"
            findings.append(lib.Finding(path, lib.line_of(code, match.start()), "B-08", text))
    return findings


def main() -> None:
    product, count = check_build(lib.product_build(), "gcc", lib.tool("g++"))
    analysis, again = check_build(lib.analysis_build(), "clang", lib.tool("clang++"))
    tools = len(lib.frozen("tools")) // 2
    passed = f"{count + again} compiler runs with exactly the frozen flags, {tools} tool versions"
    lib.finish(check_versions() + product + analysis + check_sources(), passed)


main()
