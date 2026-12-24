"""Merge gate: every stack stays below its limit (M-10).

The compiler limits each function (-Wstack-usage=, -Wframe-larger-than=, -Wvla, -Walloca). This script adds up the
deepest call chain of every thread from GCC's call graph and compares it with the limit in gate.toml. A thread that
gate.toml does not list is a finding too.
"""

import re

import callgraph
import lib

FLAGS = {"-Wstack-usage=", "-Wframe-larger-than=", "-Wframe-larger-than", "-Wvla", "-Walloca", "-Wvla-extension"}


def deepest(functions, start) -> tuple[int, list[str], list[lib.Finding]]:
    """Bytes and names of the deepest chain, and what stops it from being a real bound."""
    library = lib.SETTINGS["stack"]["library"]
    known: dict[str, tuple[int, list[str]]] = {}
    findings: list[lib.Finding] = []

    def visit(function, path, line, active) -> tuple[int, list[str]]:
        if function.key in active:
            findings.append(lib.Finding(path, line, "S-01", f"{function.name} is called again before it returns: no bound"))
            return 0, []
        if function.key in known:
            return known[function.key]
        if function.key == callgraph.INDIRECT:
            text = "call through a pointer or virtual function: list its targets in [stack.indirect]"
            findings.append(lib.Finding(path, line, "M-10", text))
            return 0, []
        if function.stack is None:
            if function.name not in library:
                text = f"the stack use of {function.name} is unknown: measure it and add it to [stack.library]"
                findings.append(lib.Finding(path, line, "M-10", text))
            return library.get(function.name, 0), [f"{function.name} {library.get(function.name, 0)}"]
        if function.dynamic:
            text = f"{function.name} has a stack frame without a fixed size"
            findings.append(lib.Finding(function.path, function.line, "M-10", text))
        below = (0, [])
        for target, at, number in callgraph.targets(functions, function):
            place = (at, number) if at and not at.startswith("/") else (function.path, function.line)
            below = max(below, visit(target, *place, active | {function.key}), key=lambda result: result[0])
        known[function.key] = (function.stack + below[0], [f"{function.name} {function.stack}", *below[1]])
        return known[function.key]

    total, chain = visit(start, start.path, start.line, frozenset())
    return total, chain, findings


def arguments_of(code: str, start: int) -> list[str]:
    """The arguments of a call, from the position after its opening parenthesis."""
    parts, depth = [""], 0
    for letter in code[start:]:
        if letter in ")]}" and depth == 0:
            break
        depth += (letter in "([{") - (letter in ")]}")
        if letter == "," and depth == 0:
            parts.append("")
        else:
            parts[-1] += letter
    return [part.strip() for part in parts]


def threads_without_limit(functions) -> list[lib.Finding]:
    """Threads whose function gate.toml does not list, or which cannot have a stack of a known size."""
    settings = lib.SETTINGS["stack"]
    listed = {thread["entry"] for thread in settings["thread"]}
    compiled = {function.name for function in functions.values() if function.stack is not None}
    findings = []
    for path in lib.product_files():
        code = lib.code_only(lib.read(path))
        for create, position in settings["create"].items():
            for match in re.finditer(rf"\b{re.escape(create)}\s*\(", code):
                entry = "".join(arguments_of(code, match.end())[position - 1 : position])
                name = entry.lstrip("& ").removeprefix("::")
                meant = {function for function in compiled if function.endswith(f"::{name}")}
                if name not in listed and (not meant or not meant <= listed):
                    text = f"starts {entry}, which [[stack.thread]] in gate/gate.toml does not list"
                    findings.append(lib.Finding(path, lib.line_of(code, match.start()), "M-10", text))
        for match in re.finditer(r"\bstd::(?:j?thread\b(?!\s*::)|async\b)", code):
            text = f"{match[0]} cannot set the stack size of its thread"
            findings.append(lib.Finding(path, lib.line_of(code, match.start()), "M-10", text))
    return findings


def main() -> None:
    built = lib.product_build()
    findings = [f for logged in (built, lib.analysis_build()) for f in lib.diagnostics(logged) if f.rule in FLAGS]
    used = []
    if built.ok or not findings:
        functions = callgraph.load(lib.require(built))
        findings += threads_without_limit(functions)
        for thread in lib.SETTINGS["stack"]["thread"]:
            start = callgraph.find(functions, thread["entry"])
            total, chain, problems = deepest(functions, start)
            findings += problems
            used.append(f"{thread['entry']} {total} of {thread['limit']} bytes")
            if not lib.LISTING:
                print(f"{used[-1]}: {' + '.join(chain)}")
            if total > thread["limit"]:
                text = f"the deepest call chain needs {total} bytes, the limit is {thread['limit']}: {' + '.join(chain)}"
                findings.append(lib.Finding(start.path, start.line, "M-10", text))
    lib.finish(findings, ", ".join(used))


main()
