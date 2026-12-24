"""Tests the gate: puts it as a real submodule into a copy of selftest/project and runs the checks there.

  run.py              all parts
  run.py minimal      the smallest project, with the files of templates/: every check, and the planted violations
  run.py submodule    what is special about a submodule: settings, versions, changes of the gate (seconds)
  run.py merge        every check of a merge, on the complete project
  run.py nightly      the simulation, and every planted violation
  run.py --prepare    only builds the project and prints where it is

The project is below SELFTEST_DIR, or in build/selftest. In WSL, use a folder on the Linux disk: that is much faster.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import NoReturn

GATE = Path(__file__).resolve().parent.parent
FOLDER = Path(os.environ.get("SELFTEST_DIR", GATE / "build/selftest")).resolve()
ORIGIN, PROJECT = FOLDER / "hemmwerk", FOLDER / "project"
GIT = ["git", "-c", "user.name=gate", "-c", "user.email=gate@localhost", "-c", "commit.gpgsign=false",
       "-c", "core.autocrlf=false", "-c", "protocol.file.allow=always", "-c", "init.defaultBranch=main"]
MARK = ".hemmwerk-selftest"  # only a folder with this file is ever deleted


def git(folder: Path, *arguments: str) -> str:
    return subprocess.run([*GIT, *arguments], cwd=folder, check=True, text=True, stdout=subprocess.PIPE).stdout.strip()


def commit(folder: Path, message: str) -> str:
    git(folder, "add", "-A")
    git(folder, "commit", "-q", "--allow-empty", "-m", message)
    return git(folder, "rev-parse", "HEAD")


def pin(version: str) -> None:
    """Writes the version of the gate into the workflows of the project."""
    for template in (GATE / "templates/.github/workflows").glob("*.yml"):
        text = template.read_text(encoding="utf-8").replace("COMMIT", version)
        (PROJECT / ".github/workflows" / template.name).write_text(text, encoding="utf-8")


def prepare(name: str) -> str:
    """The project selftest/<name> with the gate as a submodule, both as git repositories. Returns the commit of the gate."""
    if FOLDER.exists() and any(FOLDER.iterdir()):
        if not (FOLDER / MARK).exists():
            sys.exit(f"{FOLDER} is not empty and not from this script")
        shutil.rmtree(FOLDER)
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / MARK).touch()
    shutil.copytree(GATE, ORIGIN, ignore=lambda folder, names: {".git", "__pycache__", "build"} & set(names))
    git(ORIGIN, "init", "-q")
    version = commit(ORIGIN, "gate")
    shutil.copytree(GATE / "selftest" / name, PROJECT, ignore=shutil.ignore_patterns("build", "__pycache__"))
    if name == "minimal":
        shutil.copytree(GATE / "templates", PROJECT, dirs_exist_ok=True)
    (PROJECT / ".github/workflows").mkdir(parents=True, exist_ok=True)
    pin(version)
    (PROJECT / ".gitignore").write_text("/build/\n", encoding="utf-8")
    git(PROJECT, "init", "-q")
    git(PROJECT, "submodule", "--quiet", "add", str(ORIGIN), "hemmwerk")
    commit(PROJECT, "project")
    return version


def script(name: str, *arguments: str, **environment: str) -> subprocess.CompletedProcess[str]:
    """Runs a script of the gate as the project does. Nothing of a GitHub workflow around it may reach it."""
    clean = {key: value for key, value in os.environ.items() if not key.startswith(("GITHUB_", "GATE_"))}
    command = [sys.executable, str(PROJECT / "hemmwerk/checks" / name), *arguments]
    return subprocess.run(command, cwd=PROJECT, env=clean | environment, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT)


def test_submodule(version: str) -> list[str]:
    """What happens when settings are wrong or the gate changes. Every case names the text that it must print."""
    failed = []
    settings = PROJECT / "gate/gate.toml"
    clean = settings.read_text(encoding="utf-8")

    def expect(what: str, done: subprocess.CompletedProcess[str], code: int, text: str) -> None:
        good = done.returncode == code and text in done.stdout
        print(f"{'passed' if good else 'FAILED'} {what}")
        if not good:
            failed.append(what)
            print(f"    expected {code} and {text!r}, but it ends with {done.returncode}:\n{done.stdout[-3000:]}")

    def with_settings(what: str, text: str, name: str, code: int, output: str) -> None:
        assert text != clean, what
        settings.write_text(text, encoding="utf-8")
        try:
            expect(what, script(name), code, output)
        finally:
            settings.write_text(clean, encoding="utf-8")

    with_settings("misspelt setting", clean + "\n[fuz]\nseconds = 1\n", "check_config.py", 2, "sets fuz, which the gate does not know")
    with_settings("misspelt key", clean + "\n[builds]\nproducts = \"x\"\n", "check_config.py", 2, "sets builds.products")
    with_settings("missing setting", clean.replace("[simulation]\ncommand = [", "[simulation]\ncommand = []\n[off]\nstack = \"x\"\n#"),
                  "check_config.py", 2, "does not set [simulation] command (or switch simulation off in [off])")
    with_settings("check switched off", clean + "\n[off]\nfuzz = \"no parser\"\n", "check_fuzz.py", 0, "fuzz is switched off in gate/gate.toml: no parser")
    with_settings("check switched off without a reason", clean + "\n[off]\nfuzz = \"\"\n", "check_fuzz.py", 2, "fuzz needs a reason")
    with_settings("check that cannot be switched off", clean + "\n[off]\nflags = \"no\"\n", "check_flags.py", 2, "flags cannot be switched off")
    with_settings("shared list that the project replaces", clean + "\n[pipeline]\nfiles = [\"nothing/*.yml\"]\n",
                  "check_planted.py", 1, "calls check_flags.py")

    changed = "import lib; print('changed', lib.tools_changed(lib.changed_lines('HEAD') or {}))"

    def tools_changed(what: str, answer: bool) -> None:
        done = subprocess.run([sys.executable, "-c", changed], cwd=PROJECT, text=True, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, env=os.environ | {"PYTHONPATH": str(PROJECT / "hemmwerk/checks")})
        expect(what, done, 0, f"changed {answer}")

    tools_changed("nothing has changed", False)
    source = PROJECT / "src/rt/telegram.cpp"
    before = source.read_text(encoding="utf-8")
    source.write_text(before + "// a comment\n", encoding="utf-8")
    tools_changed("only the product has changed", False)
    source.write_text(before, encoding="utf-8")
    expect("workflows and submodule have the same version", script("check_planted.py", "--if-tools-changed", "--base", "HEAD"),
           0, "the gate has not changed")

    (ORIGIN / "new_file").write_text("a new version\n", encoding="utf-8")
    newer = commit(ORIGIN, "newer")
    git(PROJECT / "hemmwerk", "fetch", "-q", "origin")
    git(PROJECT / "hemmwerk", "checkout", "-q", newer)
    tools_changed("new version of the submodule", True)
    git(PROJECT, "add", "hemmwerk")
    listing = script("check_planted.py", "hil")
    expect("new submodule, old workflows", listing, 1, f"at {version}, but the submodule hemmwerk is at {newer}")
    pin(newer)
    expect("new submodule, new workflows", script("check_planted.py", "hil"), 0, "planted violations found")
    git(PROJECT, "reset", "-q", "--hard")
    git(PROJECT / "hemmwerk", "checkout", "-q", version)

    baseline = PROJECT / "gate/baseline.txt"
    kept = baseline.read_text(encoding="utf-8")
    baseline.unlink()
    commit(PROJECT, "no baseline")
    baseline.write_text("findings | rule | src/rt/telegram.cpp | int a;\n", encoding="utf-8")
    expect("first baseline of a project that already has the gate", script("check_findings.py", "--base", "HEAD"),
           1, "the baseline may only shrink")
    baseline.write_text(kept, encoding="utf-8")
    commit(PROJECT, "baseline")

    settings.unlink()
    expect("project without settings", script("check_flags.py"), 2, "contains gate/gate.toml")
    settings.write_text(clean, encoding="utf-8")
    expect("settings are restored", script("check_config.py"), 0, "passed config")
    return failed


def finish(failed: list[str]) -> NoReturn:
    print(f"FAILED: {', '.join(failed)}" if failed else "The self-test has passed")
    sys.exit(1 if failed else 0)


def main() -> None:
    parts = sys.argv[1:] or ["minimal", "submodule", "merge", "nightly"]
    if unknown := set(parts) - {"minimal", "submodule", "merge", "nightly", "--prepare"}:
        sys.exit(f"no such part: {', '.join(unknown)}\n{__doc__}")
    failed = []

    def run_all(part: str, *checks: str) -> None:
        # Without a commit to compare with, everything counts as changed, so every check does its full work.
        done = script("run.py", *checks, GATE_BASE="")
        print(f"--- {part}\n{done.stdout}")
        if done.returncode != 0:
            failed.append(part)

    if "minimal" in parts:
        prepare("minimal")
        run_all("minimal")
    if parts == ["minimal"]:
        finish(failed)
    version = prepare("project")
    if "--prepare" in parts:
        print(PROJECT)
        return
    if "submodule" in parts:
        failed += test_submodule(version)
    if "merge" in parts:
        run_all("merge")
    if "nightly" in parts:
        # The merge part has already planted every violation, because everything counts as changed there.
        run_all("nightly", "simulation", *([] if "merge" in parts else ["planted"]))
    finish(failed)


main()
