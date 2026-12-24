"""Merge gate: every atomic is lock-free (C-06).

Each file asserts it for every type that it uses in std::atomic. As a second net, no object file may call the
__atomic_ functions of the compiler library: those are what an atomic with a hidden lock uses.
"""

import re

import lib


def atomics(code: str, before: str = "", after: str = "") -> list[tuple[str, int]]:
    """Type and position of every std::atomic<type> between these two patterns."""
    found = []
    for match in re.finditer(before + r"\bstd::atomic(?:_ref)?\s*<", code):
        depth, end = 1, match.end()
        while end < len(code) and depth > 0:
            depth += (code[end] == "<") - (code[end] == ">")
            end += 1
        if re.match(after, code[end:]):
            found.append(("".join(code[match.end() : end - 1].split()), match.start()))
    return found


def main() -> None:
    findings = []
    used = 0
    for path in lib.product_files():
        code = lib.code_only(lib.read(path))
        asserted = {kind for kind, _ in atomics(code, r"static_assert\s*\(\s*", r"\s*::\s*is_always_lock_free\b")}
        for kind, position in atomics(code):
            used += 1
            if kind not in asserted:
                text = f"add static_assert(std::atomic<{kind}>::is_always_lock_free) to this file"
                findings.append(lib.Finding(path, lib.line_of(code, position), "C-06", text))
    built = lib.product_build()
    findings += [f for f in lib.diagnostics(built) if "static assertion" in f.text and "lock_free" in f.text]
    objects = sorted(built.folder.rglob("*.o"))
    if built.ok or not findings:
        lib.require(built)
        for line in lib.run(["nm", "--undefined-only", "--print-file-name", *map(str, objects)]).stdout.splitlines():
            if symbol := re.search(r"/([^/]+)\.o:\s+U (__atomic_\w+)", line):
                text = f"calls {symbol[2]}, so an atomic in this file uses a hidden lock"
                findings.append(lib.Finding(symbol[1], 0, "C-06", text))
    lib.finish(findings, f"{used} uses of std::atomic, {len(objects)} object files without a hidden lock")


main()
