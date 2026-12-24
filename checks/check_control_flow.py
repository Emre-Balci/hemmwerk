"""Merge gate: no recursion, goto or setjmp (S-01).

clang-tidy finds goto, setjmp and recursion inside one file. Recursion across files shows only in the call graph.
"""

import callgraph
import lib


def main() -> None:
    checks = lib.SETTINGS["control_flow"]["checks"]
    lib.require_checks(checks)
    findings = lib.tidy(checks)
    built = lib.product_build()
    compiled = 0
    if built.ok or not findings:
        functions = callgraph.load(lib.require(built))
        compiled = sum(function.stack is not None for function in functions.values())
        for group in callgraph.cycles(functions):
            route = " -> ".join(function.name for function in [*group, group[0]])
            findings.append(lib.Finding(group[0].path, group[0].line, "S-01", f"recursion: {route}"))
    lib.finish(findings, f"no cycle in the call graph of {compiled} functions")


main()
