"""Merge gate: the tests notice deliberate faults in changed safety-critical lines (V-16).

Plants one small fault at a time into a copy of the project, builds it and runs the unit tests. A fault that no test
notices needs a test, or an entry with the reason in accepted_mutants.toml.

  check_mutation.py                 lines changed since the merge base
  check_mutation.py --all [file]... every line of the files in [mutation.files], or of these files

The faults are the usual ones for changed-line mutation testing: other operators and deleted statements. For larger
projects use a tool that works on compiled code, such as Mull.
"""

import argparse
import queue
import re
import subprocess
import tempfile
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import lib

ACCEPTED = "gate/accepted_mutants.toml"

OPERATORS = {
    "<": "<=", "<=": "<", ">": ">=", ">=": ">", "==": "!=", "!=": "==", "&&": "||", "||": "&&",
    "+": "-", "-": "+", "*": "/", "/": "*", "%": "*", "&": "|", "|": "&", "^": "|", "<<": ">>", ">>": "<<",
    "+=": "-=", "-=": "+=", "*=": "/=", "/=": "*=", "^=": "|=", "|=": "&=", "&=": "|=", "<<=": ">>=", ">>=": "<<=",
}
# clang-format puts blanks around binary operators and none around templates, pointers and references.
_ANY_OPERATOR = "|".join(re.escape(operator) for operator in sorted(OPERATORS, key=len, reverse=True))
BINARY = re.compile(r"(?<=[\w)\]}] )(" + _ANY_OPERATOR + r")(?= [\w(!~{\-+*&:.])")
AT_LINE_END = re.compile(r"(?<=[\w)\]}] )(&&|\|\||[+\-*/])$")
WORDS = {"true": "false", "false": "true", "std::min": "std::max", "std::max": "std::min", "++": "--", "--": "++"}
STATEMENT = re.compile(r"^\s*(?:(?:\+\+|--)[\w.\[\]]+|[\w.\[\]>-]+ (?:[-+*/%&|^]|<<|>>)?= [^;]*|[\w:.>-]+\([^;]*\));\s*$")
NOT_AT_RUN_TIME = ("#", "static_assert", "template")
NO_STATEMENT = re.compile(r"^\s*(?:return|using|static_assert|break|continue|case|default|throw|goto)\b")


@dataclass(frozen=True, order=True)
class Mutant:
    path: str
    line: int
    before: str
    after: str

    def key(self) -> tuple[str, str, str]:
        return self.path, " ".join(self.before.split()), " ".join(self.after.split())


def mutants_of(path: str, lines: set[int] | None) -> list[Mutant]:
    text = lib.read(path)
    source = text.splitlines()
    found = []
    for number, code in enumerate(lib.code_only(text).splitlines(), start=1):
        code = code.rstrip()
        if (lines is not None and number not in lines) or not code or code.lstrip().startswith(NOT_AT_RUN_TIME):
            continue
        original = source[number - 1]

        def add(start: int, end: int, replacement: str) -> None:
            found.append(Mutant(path, number, original, original[:start] + replacement + original[end:]))

        for pattern in (BINARY, AT_LINE_END):
            for match in pattern.finditer(code):
                add(*match.span(1), OPERATORS[match[1]])
        for match in re.finditer(r"\b(?:true|false|std::min|std::max)\b|(?:\+\+|--)(?=\w)", code):
            add(*match.span(), WORDS[match[0]])
        for match in re.finditer(r"!(?=[\w(])", code):
            add(*match.span(), "")
        if STATEMENT.match(code) and not NO_STATEMENT.match(code):
            start = len(code) - len(code.lstrip())
            add(start, len(code), ";")
    return found


def accepted() -> dict[tuple[str, str, str], str]:
    """Key and reason of every fault that is known to change nothing."""
    if not (lib.ROOT / ACCEPTED).exists():
        return {}
    entries = tomllib.loads(lib.read(ACCEPTED)).get("accepted", [])
    return {(entry["file"], entry["line"], entry["fault"]): entry.get("reason", "") for entry in entries}


def as_entry(mutant: Mutant) -> str:
    """The entry for accepted_mutants.toml."""
    path, line, fault = mutant.key()
    return f"[[accepted]]\nfile = \"{path}\"\nline = '''{line}'''\nfault = '''{fault}'''\nreason = \"\"\n"


def tests_of(path: str) -> list[str]:
    """The tests that must notice a fault in this file; none if the file is not safety-critical."""
    return next((tests for pattern, tests in lib.SETTINGS["mutation"]["files"].items() if lib.matches(path, [pattern])), [])


class Copy:
    """A copy of the project, for one fault after the other."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        lib.copy_project(folder)
        done = lib.run(["cmake", "--preset", lib.SETTINGS["mutation"]["build"], "-B", "build/mutant"], cwd=folder)
        if done.returncode != 0:
            lib.cannot_run(f"cannot configure the build\n{done.stdout[-1500:]}")

    def passes(self, test: str, cpus: int, timeout: float) -> bool:
        program = lib.SETTINGS["mutation"]["program"].replace("{test}", test)
        make = ["cmake", "--build", "build/mutant", "-j", str(cpus), "--target", Path(program).name]
        if lib.run(make, cwd=self.folder).returncode != 0:
            return False  # the compiler notices the fault
        try:
            return lib.run([str(self.folder / "build/mutant" / program)], cwd=self.folder, timeout=timeout).returncode == 0
        except subprocess.TimeoutExpired:
            return False  # an endless loop would not get past ctest either

    def survives(self, mutant: Mutant, timeouts: dict[str, float]) -> bool:
        path = self.folder / mutant.path
        clean = path.read_text(encoding="utf-8")
        lines = clean.split("\n")
        lines[mutant.line - 1] = mutant.after
        path.write_text("\n".join(lines), encoding="utf-8")
        try:
            return all(self.passes(test, 1, timeouts[test]) for test in tests_of(mutant.path))
        finally:
            path.write_text(clean, encoding="utf-8")


def time_limits(copy: Copy, tests: set[str]) -> dict[str, float]:
    """The tests must pass without a fault. Ten times as long means that a fault made one hang."""
    limits = {}
    for test in sorted(tests):
        if not copy.passes(test, lib.CPUS, 120.0):
            lib.cannot_run(f"the test {test} must pass before faults are planted")
        start = time.monotonic()
        copy.passes(test, lib.CPUS, 120.0)
        limits[test] = 2.0 + 10.0 * (time.monotonic() - start)
    return limits


def main() -> None:
    settings = lib.SETTINGS["mutation"]
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", default=lib.default_base(), help="branch or commit to compare with")
    parser.add_argument("--all", action="store_true", help="every line, not only changed ones")
    parser.add_argument("files", nargs="*", help="only these files")
    options = parser.parse_args()

    lib.require_files("mutation.files", settings["files"], lib.product_files())
    files = [path for path in lib.product_files() if tests_of(path) and (not options.files or path in options.files)]
    if not files:
        lib.cannot_run("[mutation.files] in gate/gate.toml match no file")
    changed = None if options.all else lib.changed_lines(options.base)
    mutants = [m for path in files if changed is None or path in changed for m in mutants_of(path, changed and changed[path])]
    reasons = accepted()
    present = {(path, " ".join(line.split())) for path in lib.product_files() for line in lib.read(path).splitlines()}
    findings = []
    for (path, line, _), reason in reasons.items():
        if (path, line) not in present:
            findings.append(lib.Finding(ACCEPTED, 0, "V-16", f"{path} no longer contains this line, so remove the entry: {line}"))
        elif not reason:
            findings.append(lib.Finding(ACCEPTED, 0, "V-16", f"the entry for this line needs a reason: {line}"))
    mutants = [mutant for mutant in mutants if mutant.key() not in reasons]
    if not mutants:
        lib.finish(findings, "no safety-critical line has changed" if changed is not None else "no line to plant a fault in")
    if len(mutants) > settings["most"]:
        lib.notice(f"{settings['most']} of {len(mutants)} possible faults are planted ([mutation] most in gate/gate.toml)")
        mutants = [mutants[i * len(mutants) // settings["most"]] for i in range(settings["most"])]

    lanes = max(1, min(lib.CPUS, len(mutants)))
    with tempfile.TemporaryDirectory(prefix="gate_mutation_") as scratch, ThreadPoolExecutor(lanes) as pool:
        first = Copy(Path(scratch, "0"))
        timeouts = time_limits(first, {test for mutant in mutants for test in tests_of(mutant.path)})
        copies: queue.Queue[Copy] = queue.Queue()
        copies.put(first)
        for copy in pool.map(lambda i: Copy(Path(scratch, str(i))), range(1, lanes)):
            copies.put(copy)

        def judge(mutant: Mutant) -> bool:
            copy = copies.get()
            try:
                return copy.survives(mutant, timeouts)
            finally:
                copies.put(copy)

        survived = [mutant for mutant, alive in zip(mutants, pool.map(judge, mutants)) if alive]
    for mutant in survived:
        print(f"To accept it, add this to {ACCEPTED}:\n{as_entry(mutant)}")
        after = " ".join(mutant.after.split())
        findings.append(lib.Finding(mutant.path, mutant.line, "V-16", f"no test notices when this line becomes: {after}"))
    lib.finish(findings, f"the tests notice all {len(mutants)} planted faults, {len(reasons)} more are accepted with a reason")


main()
