"""Merge gate: no allocation, lock, sleep, exception or banned call in real-time functions.

Rules M-01, C-03, API-01, L-01 and S-31. Four checks that cover each other's gaps:
  1. Clang's -Wfunction-effects follows every call below a [[clang::nonblocking]] function.
  2. Every entry point in gate.toml must have that attribute, otherwise 1 checks nothing.
  3. The files of [realtime] do not contain a banned name.
  4. No entry point reaches a banned library function in the call graph of the product build.
"""

import fnmatch
import re

import callgraph
import lib

EFFECTS = {"-Wfunction-effects", "-Wperf-constraint-implies-noexcept"}

# Converting a function to a nonblocking one is a warning unless it already is nonblocking.
PROBE = """\
template <class C, class R, class... A> void require(R (C::*)(A...) noexcept [[clang::nonblocking]]) noexcept;
template <class C, class R, class... A> void require(R (C::*)(A...) const noexcept [[clang::nonblocking]]) noexcept;
template <class R, class... A> void require(R (*)(A...) noexcept [[clang::nonblocking]]) noexcept;
"""


def banned() -> list[tuple[str, str, str]]:
    """Pattern, rule and reason of every banned name."""
    listed = []
    for reason, names in lib.SETTINGS["realtime"]["banned"].items():
        rule, _, text = reason.partition(", ")
        listed += [(name, rule, text) for name in names]
    return listed


def check_entry_points() -> list[lib.Finding]:
    entries = lib.SETTINGS["realtime"]["entry_points"]
    if not entries:
        lib.cannot_run("gate/gate.toml names no real-time entry point")
    source = "".join(f'#include "{entry["header"]}"\n' for entry in entries) + PROBE + "void probe() noexcept {\n"
    first = source.count("\n") + 1
    source += "".join(f"    require(&{entry['function']});\n" for entry in entries) + "}\n"
    probe = lib.BUILD_ROOT / "entry_points.cpp"
    probe.parent.mkdir(parents=True, exist_ok=True)
    probe.write_text(source, encoding="utf-8")
    folders = [f"-I{lib.ROOT / folder}" for folder in lib.SETTINGS["code"]["product"]]
    command = [lib.tool("clang++"), "-std=c++17", "-fsyntax-only", "-Werror=function-effects", *folders, str(probe)]
    output = lib.run(command).stdout
    findings = []
    for line, text in re.findall(rf"{re.escape(str(probe))}:(\d+):\d+: error: (.*)", output):
        if int(line) < first or "function-effects" not in text:
            lib.cannot_run(f"cannot check the entry points in gate/gate.toml\n{output}")
        entry = entries[int(line) - first]
        path = next((p for p in lib.product_files() if p.endswith(f"/{entry['header']}")), entry["header"])
        text = f"{entry['function']} is a real-time entry point without [[clang::nonblocking]]"
        findings.append(lib.Finding(path, 0, "V-01", text))
    if " error: " in output and not findings:
        lib.cannot_run(f"cannot check the entry points in gate/gate.toml\n{output}")
    return findings


def check_names() -> list[lib.Finding]:
    settings = lib.SETTINGS["realtime"]
    files = lib.product_files()
    lib.require_files("realtime", [*settings["files"], *settings["except"]], files)
    findings = []
    for path in files:
        if not lib.matches(path, settings["files"]) or lib.matches(path, settings["except"]):
            continue
        code = lib.code_only(lib.read(path))
        code = re.sub(r"^[ \t]*#[ \t]*include\b.*$", lambda line: " " * len(line[0]), code, flags=re.MULTILINE)
        for name, rule, reason in banned():
            pattern = rf"(?<![\w:.>])(?:::\s*)?{re.escape(name)}(?!\w)".replace(r"\*", r"\w*")
            if name == "new":  # new (place) T allocates nothing, new (std::nothrow) T does
                pattern += r"(?!\s*\((?!\s*std::nothrow))"
            for match in re.finditer(pattern, code):
                text = f"{match[0]} is banned here: it {reason}"
                findings.append(lib.Finding(path, lib.line_of(code, match.start()), rule, text))
    return findings


def check_calls(built: lib.Build) -> list[lib.Finding]:
    functions = callgraph.load(lib.require(built))
    findings = []
    for entry in lib.SETTINGS["realtime"]["entry_points"]:
        compiled = callgraph.named(functions, entry["function"])
        if not compiled:
            print(f"{entry['function']} is not in the call graph: inlined or not used, so only Clang checks its calls")
        for start in compiled:
            for key, chain in callgraph.reachable(functions, start).items():
                target = functions[key]
                for name, rule, reason in banned() if target.stack is None else []:
                    if fnmatch.fnmatchcase(target.name, name):
                        route = " -> ".join([entry["function"], *(function.name for function, _, _ in chain)])
                        own = [(path, line) for _, path, line in chain if not path.startswith("/")]
                        findings.append(lib.Finding(*(own or [("", 0)])[-1], rule, f"{route}: it {reason}"))
    return findings


def main() -> None:
    lib.require_checks(["cppcoreguidelines-no-malloc"])
    findings = [finding for finding in lib.diagnostics(lib.analysis_build()) if finding.rule in EFFECTS]
    findings += check_entry_points() + check_names() + lib.tidy(["cppcoreguidelines-no-malloc"])
    built = lib.product_build()
    if built.ok or not findings:
        findings += check_calls(built)
    count = len(lib.SETTINGS["realtime"]["entry_points"])
    lib.finish(findings, f"{count} entry points, {len(banned())} banned names")


main()
