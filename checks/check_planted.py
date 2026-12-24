"""Nightly and after every tool update: every check still finds its planted violation (TO-08).

Plants violations into copies of the project and runs the checks there: the shared ones of defaults/violations.toml, which
go into the file [planted] source, and the project's own ones of gate/violations.toml. Also makes sure that the pipeline
calls every check.

  check_planted.py                     all violations
  check_planted.py --if-tools-changed  if this branch does not change the gate or its tools, only makes sure that every
                                       violation can still be planted, which takes no build
  check_planted.py stack flags         only the violations of these checks
"""

import argparse
import os
import re
import shutil
import tempfile
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import lib

FILE = "gate/violations.toml"
SHARED = lib.GATE / "defaults/violations.toml"
WORKFLOW = re.compile(r"^\s*(?:-\s*)?uses:\s*[\"']?[^\s\"'@]+/\.github/workflows/([\w.-]+)@([^\s\"']+)")
IDENTITY = ["-c", "user.name=gate", "-c", "user.email=gate@localhost", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false"]


def groups_of(violations: list[dict]) -> list[list[dict]]:
    """The violations that share one copy and one run of their check."""
    groups: list[list[dict]] = []
    for violation in violations:
        if not violation.get("with_previous"):
            groups.append([violation])
        elif groups and groups[-1][0]["check"] == violation["check"]:
            groups[-1].append(violation)
        else:
            lib.cannot_run(f"{FILE}: \"{violation['what']}\" follows a violation of another check")
    return groups


def plant(group: list[dict]) -> tuple[dict[str, str], str]:
    """The new texts of the files that a group changes, and what cannot be planted, normally an empty text."""
    texts: dict[str, str] = {}
    for violation in group:
        for prefix in ("", "and_"):
            code = violation.get(f"{prefix}code", "")
            if name := violation.get(f"{prefix}create"):
                texts[name] = code
            for change in ("append", "replace"):
                name = violation.get(f"{prefix}{change}")
                if name is None:
                    continue
                if name not in texts:
                    file = lib.setting_file(name)
                    if file.is_file():
                        texts[name] = file.read_text(encoding="utf-8")
                    elif name == "gate/baseline.txt":
                        texts[name] = ""
                    else:
                        return texts, f"\"{violation['what']}\" cannot be planted: there is no file {name}"
                if change == "append":
                    texts[name] += "\n" + code
                    continue
                find = violation[f"{prefix}find"]
                if texts[name].count(find) != 1:
                    return texts, f"\"{violation['what']}\" cannot be planted: {name} does not contain this text once: {find!r}"
                texts[name] = texts[name].replace(find, code)
    return texts, ""


def judge(group: list[dict], folder: Path, cpus: int) -> tuple[list[str], str]:
    """What is wrong with the result for each violation, empty if the check finds it, and the output of the check."""
    first = group[0]
    texts, problem = plant(group)
    if problem:
        return [problem] * len(group), ""
    copy = folder / "part" if first.get("subfolder") else folder  # a project does not have to be a whole repository
    lib.copy_project(copy)
    arguments = list(first.get("arguments", []))
    if first.get("commit"):
        for command in (["init", "-q"], ["add", "-A"], [*IDENTITY, "commit", "-q", "-m", "before"]):
            done = lib.run(["git", *command], cwd=folder)
            if done.returncode != 0:
                return ["cannot be planted: git fails in the copy"] * len(group), done.stdout
        arguments += ["--base", "HEAD"]
    for name, text in texts.items():
        (copy / name).parent.mkdir(parents=True, exist_ok=True)
        (copy / name).write_text(text, encoding="utf-8")
    environment = {name: value for name, value in os.environ.items() if not name.startswith(("GITHUB_", "GATE_"))}
    environment |= {"GATE_CPUS": str(cpus)} | first.get("environment", {})
    done = lib.run(["python3", str(copy / lib.GATE_PATH / "checks" / f"check_{first['check']}.py"), *arguments], cwd=copy, env=environment)
    expected = first.get("exit", 1)
    if done.returncode != expected:
        return [f"is missed: the check ends with {done.returncode} instead of {expected}"] * len(group), done.stdout
    missed = "is missed: the check fails, but not because of it"
    return ["" if re.search(violation["expect"], done.stdout) else missed for violation in group], done.stdout


def load() -> list[dict]:
    """The shared violations and the project's own ones, without those of checks that are switched off."""
    source = lib.SETTINGS["planted"]["source"]
    if source not in lib.product_files():
        lib.cannot_run(f"[planted] source in gate/gate.toml: {source} is no source file of the product")

    def fill(value, name: str):
        if not isinstance(value, str):
            return value
        path, last = (re.escape(source), re.escape(Path(source).name)) if name == "expect" else (source, Path(source).name)
        return value.replace("{source}", path).replace("{name}", last)

    shared = tomllib.loads(SHARED.read_text(encoding="utf-8"))["violation"]
    violations = [{name: fill(value, name) for name, value in violation.items()} for violation in shared]
    if (lib.ROOT / FILE).is_file():
        violations += tomllib.loads(lib.read(FILE)).get("violation", [])
    return [violation for violation in violations if violation["check"] not in lib.SETTINGS["off"]]


def pipeline() -> tuple[str, list[lib.Finding]]:
    """The text of the project's workflows and of the shared ones that they call, and calls of another version."""
    texts, findings = [], []
    chosen = lib.gate_commit()
    files = [path for pattern in lib.SETTINGS["pipeline"]["files"] for path in sorted(lib.ROOT.glob(pattern))]
    for path in files:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            texts.append(line.partition("#")[0])
            call = WORKFLOW.match(line)
            shared = lib.GATE / ".github/workflows" / call[1] if call else None
            if shared is None or not shared.is_file():
                continue
            texts += [text.partition("#")[0] for text in shared.read_text(encoding="utf-8").splitlines()]
            if chosen and call[2] != chosen:
                text = f"calls {call[1]} of the gate at {call[2]}, but the submodule {lib.GATE_PATH} is at {chosen}"
                findings.append(lib.Finding(lib.relative(path), number, "TO-08", text))
    return "\n".join(texts), findings


def unused_checks(violations: list[dict]) -> list[lib.Finding]:
    """A check that is never called, or that nothing proves to work, protects nobody."""
    names = {path.stem.removeprefix("check_") for path in lib.SCRIPTS.glob("check_*.py")}
    text, findings = pipeline()
    called = set(re.findall(r"\bcheck_(\w+)\.py\b", text))
    proven = {violation["check"] for violation in violations} | set(lib.SETTINGS["off"])
    proven |= {"planted", "last_nightly"}  # the last needs GitHub
    if not lib.SETTINGS["hil"]["command"]:
        proven.add("hil")  # there is no bench yet
    texts = [f"no file of [pipeline] in gate/gate.toml calls check_{name}.py" for name in sorted(names - called)]
    texts += [f"there is no violation for check_{name}.py" for name in sorted(names - proven)]
    return findings + [lib.Finding(FILE, 0, "TO-08", text) for text in texts]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", default=lib.default_base(), help="branch or commit to compare with")
    parser.add_argument("--if-tools-changed", action="store_true")
    parser.add_argument("checks", nargs="*")
    options = parser.parse_args()

    violations = load()
    findings = unused_checks(violations)
    if options.checks:
        violations = [violation for violation in violations if violation["check"] in options.checks]
        if not violations:
            lib.cannot_run(f"{FILE} has no violation for {', '.join(options.checks)}")
    groups = groups_of(violations)

    changed = lib.changed_lines(options.base) if options.if_tools_changed else None
    if changed is not None and not lib.tools_changed(changed):
        problems = [problem for _, problem in map(plant, groups) if problem]
        findings += [lib.Finding(FILE, 0, "TO-08", problem) for problem in problems]
        lib.finish(findings, f"the gate has not changed, and all {len(violations)} violations can still be planted")

    lanes = max(1, min(len(groups), lib.CPUS))
    with tempfile.TemporaryDirectory(prefix="gate_planted_") as scratch, ThreadPoolExecutor(lanes) as pool:

        def judge_copy(number: int) -> tuple[list[str], str]:
            folder = Path(scratch, str(number))
            try:
                return judge(groups[number], folder, max(1, lib.CPUS // lanes))
            finally:
                shutil.rmtree(folder, ignore_errors=True)

        results = list(pool.map(judge_copy, range(len(groups))))
    for group, (problems, output) in zip(groups, results):
        for violation, problem in zip(group, problems):
            print(f"{'MISSED' if problem else 'found '} {violation['check']}: {violation['what']}")
            if problem:
                text = f"check_{violation['check']}.py: \"{violation['what']}\" {problem}"
                findings.append(lib.Finding(FILE, 0, "TO-08", text))
        if any(problems):
            print("    " + "\n    ".join(output.splitlines()[-25:]))
    lib.finish(findings, f"{len(violations)} planted violations found")


main()
