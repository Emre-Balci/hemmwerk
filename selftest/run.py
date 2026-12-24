"""Tests the gate: puts it as a real submodule into a copy of selftest/project and runs the checks there.

  run.py              all parts
  run.py minimal      the smallest project, with the files of templates/: every check, and the planted violations
  run.py library      a project that ships only a library, with a generated header, and a false alarm of a sanitizer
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
from functools import partial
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


def expect_in(failed: list[str], what: str, done: subprocess.CompletedProcess[str], code: int, text: str) -> None:
    good = done.returncode == code and text in done.stdout
    print(f"{'passed' if good else 'FAILED'} {what}", flush=True)
    if not good:
        failed.append(what)
        print(f"    expected {code} and {text!r}, but it ends with {done.returncode}:\n{done.stdout[-3000:]}")


def replace(path: str, old: str, new: str) -> None:
    text = (PROJECT / path).read_text(encoding="utf-8")
    assert text.count(old) == 1, f"{path} does not contain this once: {old}"
    (PROJECT / path).write_text(text.replace(old, new), encoding="utf-8")


def test_library() -> list[str]:
    """The minimal project without its program: only a library, which includes a generated header."""
    failed: list[str] = []
    expect = partial(expect_in, failed)
    replace("CMakeLists.txt", "add_executable(app app/main.cpp)\ntarget_link_libraries(app PRIVATE control product_flags Threads::Threads)\n",
            "file(WRITE ${CMAKE_BINARY_DIR}/include/version.hpp \"#define VERSION_MAJOR 1\\n\")\n"
            "target_include_directories(control PRIVATE ${CMAKE_BINARY_DIR}/include)\n")
    replace("CMakeLists.txt", "DEPENDS control app)", "DEPENDS control)")
    replace("src/control.cpp", "#include <algorithm>\n", "#include <algorithm>\n\n#include \"version.hpp\"\n")
    replace("gate/gate.toml", 'product = ["src", "app"]', 'product = ["src"]')
    replace("gate/gate.toml", '[[stack.thread]]\nentry = "control_thread"\nlimit = 2048\n', "")
    replace("gate/gate.toml", "[off]\n", "[off]\nstack = \"a library has no thread\"\n")
    expect("generated header that no setting names", script("check_findings.py"), 1, "build/include/version.hpp: is part of the product")
    replace("gate/gate.toml", 'product = ["src"]', 'product = ["src", "build/include"]')
    expect("generated header that ships", script("check_findings.py"), 1, "build/include/version.hpp:1: macro 'VERSION_MAJOR'")
    replace("gate/gate.toml", 'product = ["src", "build/include"]', 'exempt = ["build/include"]\nproduct = ["src"]')
    expect("generated header that is exempt", script("check_findings.py"), 0, "passed findings")
    outside = script("check_findings.py", GATE_BUILD_DIR=str(FOLDER / "elsewhere"))
    expect("the same with the build files in another place", outside, 0, "passed findings")
    expect("library without a program", script("check_flags.py"), 0, "the product has no program")
    for name in ("realtime", "atomics", "control_flow", "conversions", "initialised", "results"):
        expect(f"library: {name}", script(f"check_{name}.py"), 0, f"passed {name}")

    replace("tests/test_control.cpp", "int main() {\n", "int main() {\n    volatile float zero{0.0F};\n    zero = 1.0F / zero;\n")
    expect("false alarm of a sanitizer", script("check_tests.py", "gate-asan"), 1, "division by zero")
    ignore = '\n[[sanitizer.ignore]]\nsanitizer = "float-divide-by-zero"\nfile = "{}"\nreason = "{}"\n'
    settings = PROJECT / "gate/gate.toml"
    clean = settings.read_text(encoding="utf-8")
    for what, file, reason, name, code, text in (
        ("false alarm that a test file may ignore", "tests/test_control.cpp", "divides on purpose", "check_tests.py", 0, "divides on purpose"),
        ("sanitizer that ignores code that ships", "src/control.cpp", "x", "check_flags.py", 2, "src/control.cpp ships"),
        ("the same by a detour", "tests/../src/control.cpp", "x", "check_flags.py", 2, "src/control.cpp ships"),
        ("sanitizer that ignores without a reason", "tests/test_control.cpp", "", "check_flags.py", 2, "needs sanitizer, file and reason"),
        ("sanitizer that ignores a missing file", "tests/old.cpp", "x", "check_flags.py", 2, "there is no file tests/old.cpp"),
    ):
        settings.write_text(clean + ignore.format(file, reason), encoding="utf-8")
        expect(what, script(name, *(["gate-asan"] if name == "check_tests.py" else [])), code, text)
    # std::map gives a false alarm in the build for MemorySanitizer. An error in a header of the product must still show.
    replace("tests/test_control.cpp", "#include <cstdlib>\n", "#include <cstdlib>\n#include <map>\n")
    replace("tests/test_control.cpp", "    zero = 1.0F / zero;\n", "    std::map<int, int> squares{};\n    for (int i = 0; i < 20; ++i) {\n"
            "        squares[i * 7 % 20] = i * i;\n    }\n    squares.erase(3);\n    int sum{0};\n    for (const auto& entry : squares) {\n"
            "        sum += entry.second;\n    }\n    if (sum < 0) {\n        return EXIT_FAILURE;\n    }\n    static_cast<void>(zero);\n")
    settings.write_text(clean, encoding="utf-8")
    expect("false alarm of MemorySanitizer", script("check_tests.py", "gate-msan"), 1, "use-of-uninitialized-value")
    allowed = clean + ignore.replace("float-divide-by-zero", "memory").format("tests/test_control.cpp", "std::map")
    settings.write_text(allowed, encoding="utf-8")
    expect("the same, ignored in this file", script("check_tests.py", "gate-msan"), 0, "ignores tests/test_control.cpp: std::map")
    replace("src/control.hpp", "private:\n", "    template <class T>\n    [[nodiscard]] bool planted(const T& value) const noexcept {\n"
            "        return value > T{};\n    }\n\nprivate:\n")
    replace("tests/test_control.cpp", "    if (sum < 0) {", "    const int* const unset = ::new int;  // NOLINT\n    if (loop.planted(*unset) && (sum < 0)) {")
    replace("tests/test_control.cpp", "    control::Loop loop{};\n", "")
    replace("tests/test_control.cpp", "    volatile float zero{0.0F};\n", "    control::Loop loop{};\n    volatile float zero{0.0F};\n")
    expect("real error in a header of the product, in that file", script("check_tests.py", "gate-msan"), 1, "use-of-uninitialized-value")
    settings.write_text(clean + '\n[builds.variables]\nRT_SANITIZER = "thread"\n', encoding="utf-8")
    expect("CMake variable for all builds", script("check_flags.py"), 1, "built with -fsanitize=thread, which is not in")
    settings.write_text(clean, encoding="utf-8")
    return failed


def test_submodule(version: str) -> list[str]:
    """What happens when settings are wrong or the gate changes. Every case names the text that it must print."""
    failed: list[str] = []
    expect = partial(expect_in, failed)
    settings = PROJECT / "gate/gate.toml"
    clean = settings.read_text(encoding="utf-8")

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
    presets = subprocess.run(["cmake", "--list-presets"], cwd=PROJECT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    expect("shared presets that the project includes, to use them by hand", presets, 0, '"gate-asan"')
    expect("project without settings", script("check_flags.py"), 2, "contains gate/gate.toml")
    settings.write_text(clean, encoding="utf-8")
    expect("settings are restored", script("check_config.py"), 0, "passed config")
    return failed


def finish(failed: list[str]) -> NoReturn:
    print(f"FAILED: {', '.join(failed)}" if failed else "The self-test has passed")
    sys.exit(1 if failed else 0)


def main() -> None:
    parts = sys.argv[1:] or ["minimal", "library", "submodule", "merge", "nightly"]
    if unknown := set(parts) - {"minimal", "library", "submodule", "merge", "nightly", "--prepare"}:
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
    if "library" in parts:
        prepare("minimal")
        failed += test_library()
    if not set(parts) - {"minimal", "library"}:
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
