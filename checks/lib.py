"""Shared parts of the gate scripts. Needs Python 3.13 and the tools in frozen_build.txt, nothing else.

This folder is part of a repository that a project contains as a submodule. GATE is that submodule, ROOT the project.
What a project does not set in its own folder gate/ comes from defaults/.

Exit codes of every script: 0 passed, 1 findings, 2 the check could not run. The pipeline treats 1 and 2 alike.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import threading
import tomllib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path, PurePath
from typing import Iterable, NoReturn

GATE = Path(__file__).resolve().parent.parent
SCRIPTS = GATE / "checks"


def _stop(reason: str) -> NoReturn:
    """Like cannot_run(), for problems with the settings, without which no script can start."""
    print(f"FAILED {Path(sys.argv[0]).stem.removeprefix('check_')}: could not run: {reason}")
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::error::could not run: {reason.splitlines()[0]}")
    sys.exit(2)


def _project() -> Path:
    """The nearest folder above this repository that has settings for the gate."""
    for folder in GATE.parents:
        if (folder / "gate/gate.toml").is_file():
            return folder
    _stop(f"no folder above {GATE} contains gate/gate.toml. The gate checks the project that contains it as a submodule")


ROOT = _project()
GATE_PATH = GATE.relative_to(ROOT).as_posix()  # hemmwerk, for example

# Checks that a project may switch off in [off], with a reason. The others work for every project.
OPTIONAL = {"config", "fuzz", "mutation", "realtime", "simulation", "stack"}
# Settings without a default: section.key, and the check that needs it ("" for all).
REQUIRED = {
    "code.product": "", "planted.source": "", "config.files": "config", "config.loader": "config",
    "fuzz.target": "fuzz", "mutation.files": "mutation", "realtime.entry_points": "realtime",
    "realtime.files": "realtime", "simulation.command": "simulation", "stack.thread": "stack",
}
# Tables whose keys the project chooses.
_FREE = {"builds.variables", "mutation.files", "realtime.banned", "stack.create", "stack.indirect", "stack.library"}


def _merge(shared: dict, own: dict, path: str = "") -> dict:
    """The project's settings over the shared ones. Tables are merged; everything else is replaced."""
    merged = dict(shared)
    for key, value in own.items():
        name = f"{path}{key}"
        if key not in shared and name not in REQUIRED and path.rstrip(".") not in _FREE:
            _stop(f"gate/gate.toml sets {name}, which the gate does not know: a typing error?")
        if key in shared and isinstance(shared[key], dict) != isinstance(value, dict):
            _stop(f"gate/gate.toml: {name} must {'' if isinstance(shared[key], dict) else 'not '}be a table")
        merged[key] = _merge(shared[key], value, f"{name}.") if isinstance(shared.get(key), dict) else value
    return merged


def _settings() -> dict:
    try:
        shared = tomllib.loads((GATE / "defaults/gate.toml").read_text(encoding="utf-8"))
        own = tomllib.loads((ROOT / "gate/gate.toml").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        _stop(f"cannot read the settings: {error}")
    off = own.pop("off", {})
    for name, reason in off.items():
        if name not in OPTIONAL:
            _stop(f"[off] in gate/gate.toml: {name} cannot be switched off, only {', '.join(sorted(OPTIONAL))}")
        if not isinstance(reason, str) or not reason.strip():
            _stop(f"[off] in gate/gate.toml: {name} needs a reason")
    merged = _merge(shared, own)
    missing = []
    for name, check in REQUIRED.items():
        section, _, key = name.partition(".")
        if check not in off and not merged.get(section, {}).get(key):
            missing.append(f"[{section}] {key}" + (f" (or switch {check} off in [off])" if check else ""))
    if missing:
        _stop(f"gate/gate.toml does not set {', '.join(missing)}")
    for entry in merged["sanitizer"]["ignore"]:
        if not isinstance(entry, dict) or set(entry) != {"sanitizer", "file", "reason"} or not all(entry.values()):
            _stop("[[sanitizer.ignore]] in gate/gate.toml needs sanitizer, file and reason, and nothing else")
        file, product = PurePath(os.path.normpath(entry["file"])), merged["code"]["product"]
        if any(file.is_relative_to(folder) for folder in product):
            _stop(f"[[sanitizer.ignore]] in gate/gate.toml: {file} ships, so no sanitizer may ignore it")
        if not (ROOT / file).is_file():
            _stop(f"[[sanitizer.ignore]] in gate/gate.toml: there is no file {file}")
    return merged | {"off": off}


SETTINGS = _settings()
CPUS = int(os.environ.get("GATE_CPUS", os.cpu_count() or 2))
ON_GITHUB = os.environ.get("GITHUB_ACTIONS") == "true"
LISTING = "GATE_LIST" in os.environ  # baseline.py wants all findings, also the old ones


def _build_root() -> Path:
    """build/gate, or below GATE_BUILD_DIR a folder for each copy of the project."""
    if "GATE_BUILD_DIR" not in os.environ:
        return ROOT / "build/gate"
    number = hashlib.sha256(str(ROOT).encode()).hexdigest()[:8]
    return Path(os.environ["GATE_BUILD_DIR"]).resolve() / f"{ROOT.name}-{number}"


BUILD_ROOT = _build_root()


@dataclass(frozen=True, order=True)
class Finding:
    path: str  # relative to the project
    line: int
    rule: str  # compiler flag, clang-tidy check or rule of the guide
    text: str


def run(command: list[str], **options) -> subprocess.CompletedProcess[str]:
    """Runs a program in the project folder. Its messages are always English, whatever the language of the computer."""
    defaults = {"cwd": ROOT, "text": True, "errors": "replace", "stdout": subprocess.PIPE, "stderr": subprocess.STDOUT}
    environment = dict(options.pop("env", os.environ)) | {"LC_ALL": "C"}
    return subprocess.run(command, env=environment, **(defaults | options))


# --- Results ---------------------------------------------------------------------------------------------------


def check_name() -> str:
    return Path(sys.argv[0]).stem.removeprefix("check_")


def notice(text: str) -> None:
    """Something the reader must know although the check may pass."""
    print(f"note: {text}")
    if ON_GITHUB:
        print(f"::warning title={check_name()}::{text}")


def _summary(line: str) -> None:
    print(line)
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as file:
            file.write(f"- {line}\n")


def finish(findings: Iterable[Finding], passed: str) -> NoReturn:
    """Ends the script. Prints the findings that gate/baseline.txt does not allow, on GitHub also at their lines."""
    found = sorted(set(findings))
    if LISTING:
        print(json.dumps([asdict(finding) for finding in found]))
        sys.exit(0)
    new, unneeded = _split_by_baseline(found)
    if not new:  # with new findings the check may have stopped before it came to the old ones
        text = f"this entry is fixed or its line has changed, so run {GATE_PATH}/checks/baseline.py shrink"
        new = [Finding("gate/baseline.txt", 0, "V-07", f"{text}: {entry}") for entry in unneeded]
    prefix = (git("rev-parse", "--show-prefix") or "").strip() if ON_GITHUB else ""
    for finding in new:
        place = f"{finding.path}:{finding.line}" if finding.line else finding.path
        print(f"{place}: {finding.text} [{finding.rule}]")
        if ON_GITHUB:
            text = f"{finding.text} [{finding.rule}]".replace("%", "%25").replace("\n", "%0A")
            print(f"::error file={prefix}{finding.path},line={max(finding.line, 1)},title={check_name()}::{text}")
    if new:
        _summary(f"FAILED {check_name()}: {len(new)} finding{'s' if len(new) > 1 else ''}")
        sys.exit(1)
    old = f" ({len(found)} old in the baseline)" if found else ""
    _summary(f"passed {check_name()}: {passed}{old}")
    sys.exit(0)


def cannot_run(reason: str) -> NoReturn:
    """A check that did not run proves nothing, so it fails."""
    _summary(f"FAILED {check_name()}: could not run: {reason}")
    if ON_GITHUB:
        print(f"::error title={check_name()}::could not run: {reason.splitlines()[0]}")
    sys.exit(2)


# --- Baseline --------------------------------------------------------------------------------------------------

BASELINE = ROOT / "gate/baseline.txt"  # the project may have none


def baseline_entries(text: str) -> Counter[str]:
    return Counter(line for line in text.splitlines() if line.strip() and not line.startswith("#"))


def baseline_entry(finding: Finding) -> str:
    """Does not contain the line number, so that code above can move."""
    source = ""
    if finding.line and (ROOT / finding.path).is_file():
        lines = read(finding.path).splitlines()
        source = " ".join(lines[finding.line - 1].split()) if finding.line <= len(lines) else ""
    return f"{finding.rule} | {finding.path} | {source}"


def _split_by_baseline(findings: list[Finding]) -> tuple[list[Finding], list[str]]:
    """The findings that the baseline does not allow, and the entries of this check that nothing needs."""
    allowed = baseline_entries(BASELINE.read_text(encoding="utf-8")) if BASELINE.exists() else Counter()
    own = f"{check_name()} | "
    new = []
    for finding in findings:
        entry = baseline_entry(finding)
        # What check_findings.py may ignore, the scripts for single rules may ignore too.
        for line in (own + entry, f"findings | {entry}"):
            if allowed[line] > 0:
                allowed[line] -= 1
                break
        else:
            new.append(finding)
    return new, [line for line in (+allowed).elements() if line.startswith(own)]


# --- Files -----------------------------------------------------------------------------------------------------

_SOURCES = {".c", ".cc", ".cpp", ".cxx", ".c++", ".C", ".cppm", ".ixx"}
_HEADERS = {".h", ".hh", ".hpp", ".hxx", ".h++", ".H", ".inc", ".inl", ".ipp", ".tpp", ".txx"}


def relative(path: str | Path, folder: Path = ROOT) -> str:
    """Path relative to the project; a path outside of it stays absolute."""
    full = Path(os.path.normpath(folder / path))
    return str(full.relative_to(ROOT)) if full.is_relative_to(ROOT) else str(full)


def _files_below(top: Path, skip_at_top: set[str]) -> list[str]:
    found = []
    for folder, folders, files in os.walk(top):
        skip = {".git", "__pycache__"} | (skip_at_top if Path(folder) == top else set())
        folders[:] = sorted(name for name in folders if name not in skip and Path(folder, name) != GATE)
        found += [relative(name, Path(folder)) for name in sorted(files) if name != ".git"]  # a file in a submodule
    return found


def place(path: str | Path, build: Path) -> str:
    """Path relative to the project. A generated file starts with build/, wherever the build folder is."""
    full = Path(os.path.normpath(build / path))
    return f"build/{full.relative_to(build).as_posix()}" if full.is_relative_to(build) else relative(full)


def project_files() -> list[str]:
    """Every file of the project except build results and the gate itself."""
    return _files_below(ROOT, {"build"})


def gate_files() -> list[str]:
    """Every file of the gate that a project uses. The names are relative to the project."""
    return _files_below(GATE, {"build", "docs", "selftest"})


def copy_project(folder: Path) -> None:
    """A copy with the gate and without build results, for checks that change something."""
    for path in project_files() + gate_files():
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / path, folder / path)


def in_folder(path: str, setting: str) -> bool:
    """True if the file is in one of the folders of [code] product or [code] exempt."""
    return any(PurePath(path).is_relative_to(folder) for folder in SETTINGS["code"].get(setting, []))


def product_files() -> list[str]:
    """The source files and headers in the folders with code that ships."""
    files = [path for path in project_files() if in_folder(path, "product") and PurePath(path).suffix in _SOURCES | _HEADERS]
    if not files:
        cannot_run("no source file in the folders of [code] in gate/gate.toml")
    return files


def matches(path: str, patterns: Iterable[str]) -> bool:
    """As in a shell: * stands for a part of one name, ** for any number of folders."""
    return any(PurePath(path).full_match(pattern) for pattern in patterns)


def require_files(section: str, patterns: Iterable[str], files: list[str]) -> None:
    """A pattern without a file protects nothing: somebody renamed the file, or the pattern has a typing error."""
    for pattern in patterns:
        if not any(matches(path, [pattern]) for path in files):
            cannot_run(f"[{section}] in gate/gate.toml: {pattern} matches no file")


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


# Files of the project that replace a shared one: name in the project, shared file.
_REPLACEABLE = {
    "gate/frozen_build.txt": GATE / "defaults/frozen_build.txt",
    "gate/.clang-tidy": GATE / "defaults/.clang-tidy",
}


def setting_file(path: str) -> Path:
    """The project's own file, or the shared one if it has none."""
    own = ROOT / path
    return own if own.is_file() or path not in _REPLACEABLE else _REPLACEABLE[path]


def own_setting_files() -> list[str]:
    return [path for path in _REPLACEABLE if (ROOT / path).is_file()]


def line_of(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1


# --- Source text -----------------------------------------------------------------------------------------------

# A quote after a digit is a separator (1'000), not the start of a character.
_NOT_CODE = re.compile(
    r"""//[^\n]*|/\*.*?\*/|R"(?P<mark>[^(\s]*)\(.*?\)(?P=mark)"|"(?:\\.|[^"\\\n])*"|(?<![0-9a-fA-F])'(?:\\.|[^'\\\n])+'""",
    re.DOTALL,
)


def code_only(text: str) -> str:
    """The text with comments and the contents of strings blanked. Every position stays the same."""

    def blank(match: re.Match[str]) -> str:
        found = match.group()
        if found[0] in "\"'":
            return found[0] + re.sub(r"[^\n]", " ", found[1:-1]) + found[-1]
        return re.sub(r"[^\n]", " ", found)

    return _NOT_CODE.sub(blank, text)


def pragmas(text: str) -> list[tuple[int, str]]:
    """Line and content of every #pragma and _Pragma that is not in a comment."""
    code = code_only(text)
    lines = re.finditer(r"^[ \t]*#[ \t]*pragma\b(.*)", code, re.MULTILINE)
    found = [(line_of(code, match.start(1)), match[1]) for match in lines]
    for match in re.finditer(r"\b_Pragma\s*\(", code):  # the content is a string, so take it from the complete text
        found.append((line_of(code, match.start()), text[match.end() : code.find(")", match.end())]))
    return found


# --- Frozen build ----------------------------------------------------------------------------------------------


def frozen(section: str) -> list[str]:
    """The words of one section of frozen_build.txt, in order."""
    words: list[str] = []
    inside = False
    for raw in setting_file("gate/frozen_build.txt").read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if line.startswith("[") and line.endswith("]"):
            inside = line == f"[{section}]"
        elif inside:
            words += line.split()
    if not words:
        cannot_run(f"gate/frozen_build.txt has no section [{section}]")
    return words


def tool(kind: str) -> str:
    """The name of a frozen tool, for example clang-tidy-21 for "clang-tidy"."""
    for name in frozen("tools")[::2]:
        if name == kind or re.fullmatch(re.escape(kind) + r"-\d+", name):
            if shutil.which(name) is None:
                cannot_run(f"{name} is not installed (checks/install_tools.sh of the gate installs the shared ones)")
            return name
    cannot_run(f"gate/frozen_build.txt lists no {kind} in [tools]")


# --- Builds ----------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Build:
    preset: str
    folder: Path
    log: str
    ok: bool


def _fingerprint() -> str:
    """Changes when a file that can influence a build or a variable that CMake reads changes."""
    digest = hashlib.sha256()
    for path in project_files() + gate_files():
        if not path.startswith(".github/") and path != "gate/violations.toml" and not path.endswith(".md"):
            digest.update(path.encode())
            digest.update((ROOT / path).read_bytes())
    for name in ("CXX", "CXXFLAGS", "CPPFLAGS", "LDFLAGS"):
        digest.update(f"{name}={os.environ.get(name)}".encode())
    return digest.hexdigest()


def _shared_variables(preset: str) -> dict[str, str] | None:
    """The CMake variables of a preset in cmake/presets.json, or None if it is one of the project."""
    presets = {entry["name"]: entry for entry in json.loads((GATE / "cmake/presets.json").read_text())["configurePresets"]}
    if preset not in presets:
        return None
    parent = presets[preset].get("inherits")
    return (_shared_variables(parent) or {} if parent else {}) | presets[preset].get("cacheVariables", {})


def _sanitizer_ignorelists() -> Path:
    """A folder with one list for each file of [[sanitizer.ignore]]. FrozenBuild.cmake gives it to that file only."""
    lists: dict[Path, str] = {}
    for entry in SETTINGS["sanitizer"]["ignore"]:
        file = ROOT / os.path.normpath(entry["file"])
        lists.setdefault(file, f"# {file}\n")
        lists[file] += f"[{entry['sanitizer']}]\nsrc:{file}\n"
        if entry["sanitizer"] == "memory":  # templates count as part of their header. Those of the project stay checked
            lists[file] += "src:*/include/c++/*\n"
    texts = list(lists.values())
    folder = BUILD_ROOT / f"sanitizer_ignore_{hashlib.sha256(''.join(texts).encode()).hexdigest()[:8]}"
    folder.mkdir(parents=True, exist_ok=True)
    for number, text in enumerate(texts):  # several scripts, and threads of one, may do this at once
        own = folder / f"{number}.{os.getpid()}.{threading.get_ident()}"
        own.write_text(text, encoding="utf-8")
        own.replace(folder / f"{number}.txt")
    return folder


def configure(preset: str, folder: Path | str, project: Path = ROOT) -> subprocess.CompletedProcess[str]:
    """Configures a build from scratch. The project does not need the shared presets in its own CMakePresets.json."""
    shared = _shared_variables(preset)
    variables = (shared or {}) | SETTINGS["builds"]["variables"]
    if SETTINGS["sanitizer"]["ignore"]:
        variables["RT_SANITIZER_IGNORE"] = str(_sanitizer_ignorelists())
    command = ["cmake", "--fresh", "-B", str(folder)]
    command += ["--preset", preset] if shared is None else ["-S", str(project), "-G", "Ninja"]
    return run(command + [f"-D{name}={value}" for name, value in variables.items()], cwd=project)


def build(preset: str, target: str = "product") -> Build:
    """Builds a preset for the gate, in a folder of its own. Scripts that need the same build share it.

    The product is always built from scratch, so that its log contains every command.
    """
    folder = BUILD_ROOT / f"{preset}.{target}"
    folder.mkdir(parents=True, exist_ok=True)
    result = BUILD_ROOT / f"{preset}.{target}.json"
    with open(BUILD_ROOT / f"{preset}.{target}.lock", "w", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        key = _fingerprint()
        if result.exists():
            old = json.loads(result.read_text(encoding="utf-8"))
            if old["key"] == key:
                return Build(preset, folder, old["log"], old["ok"])
            result.unlink()
        if target == "product":
            shutil.rmtree(folder)
        configured = configure(preset, folder)
        log, ok = configured.stdout, configured.returncode == 0
        if ok:
            # -k 0: go on after an error, so that one run shows everything.
            make = run(["cmake", "--build", str(folder), "--target", target, "-j", str(CPUS), "--", "-v", "-k", "0"])
            log, ok = log + make.stdout, make.returncode == 0
        result.write_text(json.dumps({"key": key, "log": log, "ok": ok}), encoding="utf-8")
    return Build(preset, folder, log, ok)


_DIAGNOSTIC = re.compile(
    r"^(?P<path>[^\s:][^:\n]*):(?P<line>\d+):(?:\d+:)? (?P<kind>warning|error|fatal error): (?P<text>.*?)"
    r"(?: \[(?P<rule>[^\[\]]+)\])?$",
    re.MULTILINE,
)


def diagnostics(built: Build) -> list[Finding]:
    """The warnings and errors in a build log. The rule is the flag, for example -Wconversion, or "error"."""
    found = []
    for match in _DIAGNOSTIC.finditer(built.log):
        rule = "error"
        if match["rule"]:  # GCC writes -Werror=name, Clang -Werror,-Wname
            rule = match["rule"].split(",")[-1].replace("-Werror=", "-W")
        found.append(Finding(place(match["path"], built.folder), int(match["line"]), rule, match["text"]))
    return found


def require(built: Build) -> Build:
    if not built.ok:
        errors = [f"{f.path}:{f.line}: {f.text}" for f in diagnostics(built)] or built.log.splitlines()[-15:]
        cannot_run(f"the {built.preset} build fails\n  " + "\n  ".join(errors[:15]))
    return built


def product_build() -> Build:
    return build(SETTINGS["builds"]["product"])


def analysis_build() -> Build:
    return build(SETTINGS["builds"]["analysis"])


def _commands(built: Build) -> list[dict]:
    """The compiler commands of all targets, also of those that were not built."""
    database = built.folder / "compile_commands.json"
    if not database.exists():
        require(built)
    return json.loads(database.read_text(encoding="utf-8"))


def product_sources(built: Build) -> list[str]:
    """The source files in the folders with code that ships, as CMake sees them."""
    sources = sorted({path for entry in _commands(built) if in_folder(path := relative(entry["file"]), "product")})
    if not sources:
        cannot_run("CMake compiles no file in the folders of [code] in gate/gate.toml")
    return sources


def shipped_files(built: Build) -> list[str]:
    """Every file of the project that the compiler or the linker has read for the product, without system files.

    The names of generated files start with build/.
    """
    listing = run(["ninja", "-C", str(built.folder), "-t", "deps"]).stdout
    found = set()
    compiles = False
    for line in listing.splitlines():
        if not line.startswith(" "):
            compiles = line.partition(":")[0].endswith(".o")
            continue
        path = Path(os.path.normpath(built.folder / line.strip()))
        if path.is_relative_to(built.folder):
            if compiles:  # the linker reads only what has been compiled there
                found.add(f"build/{path.relative_to(built.folder)}")
        elif path.is_relative_to(ROOT):
            found.add(relative(path))
    if built.ok and not found:
        cannot_run(f"ninja lists no files for the {built.preset} build")
    return sorted(found)


def programs(built: Build) -> list[str]:
    """The programs and shared libraries that the target "product" links. A project that ships a library has none."""
    listing = run(["ninja", "-C", str(built.folder), "-t", "targets", "all"]).stdout
    linked = set(re.findall(r"^(.+?): \w+_(?:EXECUTABLE|SHARED_LIBRARY|SHARED_MODULE)_LINKER_", listing, re.MULTILINE))
    needed = run(["ninja", "-C", str(built.folder), "-t", "inputs", "product"])
    if needed.returncode != 0:
        cannot_run(f"ninja cannot list what the target product needs\n{needed.stdout[-1000:]}")
    return sorted(linked & {line.strip() for line in needed.stdout.splitlines()})


def banned_flags(built: Build) -> list[Finding]:
    """Flags of [never] in the compiler commands of a build, tests and simulation included."""
    never = set(frozen("never"))
    return [
        Finding(relative(entry["file"]), 0, "B-02", f"built with the banned flag {flag} in {built.preset}")
        for entry in _commands(built)
        for flag in never & set(shlex.split(entry["command"]))
    ]


_SANITIZER_OPTIONS = {
    "ASAN_OPTIONS": "detect_stack_use_after_return=1:check_initialization_order=1:strict_init_order=1",
    "UBSAN_OPTIONS": "print_stacktrace=1:halt_on_error=1",
    "TSAN_OPTIONS": "halt_on_error=1:second_deadlock_stack=1",
    "MSAN_OPTIONS": "halt_on_error=1",
    "RTSAN_OPTIONS": "halt_on_error=1",
}


def sanitizer_environment() -> dict[str, str]:
    """For programs with a sanitizer: a report ends the program, so that it counts as a failure, and names source lines."""
    folder = Path(shutil.which(tool("clang++")) or "").resolve().parent
    symbolizer = shutil.which("llvm-symbolizer", path=str(folder)) or shutil.which("llvm-symbolizer")
    if symbolizer is None:
        notice("llvm-symbolizer is missing, so sanitizer reports name no source lines (checks/install_tools.sh of the gate installs it)")
        return os.environ | _SANITIZER_OPTIONS
    where = f":external_symbolizer_path={symbolizer}"
    return os.environ | {name: options + where for name, options in _SANITIZER_OPTIONS.items()}


# --- clang-tidy ------------------------------------------------------------------------------------------------


def clang_tidy(*arguments: str) -> subprocess.CompletedProcess[str]:
    """Always with the same settings: a .clang-tidy in a folder of the project must not switch checks off."""
    return run([tool("clang-tidy"), f"--config-file={setting_file('gate/.clang-tidy')}", *arguments])


def tidy(checks: Iterable[str] = ()) -> list[Finding]:
    """What clang-tidy finds in the product: all checks of .clang-tidy, or only the named ones.

    A run with all checks is kept, and the scripts for single checks then take their findings from it.
    """
    checks = sorted(checks)
    built = analysis_build()
    sources = product_sources(built)
    result = BUILD_ROOT / "tidy.json"
    with open(BUILD_ROOT / "tidy.lock", "w", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        key = _fingerprint()
        old = json.loads(result.read_text(encoding="utf-8")) if result.exists() else {}
        if old.get("key") != key:
            arguments = ["-p", str(built.folder), "--quiet", f"--header-filter=^({re.escape(str(ROOT))}|{re.escape(str(built.folder))})/"]
            if checks:
                arguments.append(f"--checks=-*,{','.join(checks)}")
            with ThreadPoolExecutor(CPUS) as pool:
                outputs = list(pool.map(lambda path: clang_tidy(*arguments, str(ROOT / path)), sources))
            findings: set[Finding] = set()
            for path, output in zip(sources, outputs):
                parsed = [
                    Finding(place(match["path"], built.folder), int(match["line"]), match["rule"].split(",")[0], match["text"])
                    for match in _DIAGNOSTIC.finditer(output.stdout)
                    if match["rule"]
                ]
                if output.returncode != 0 and not parsed:
                    cannot_run(f"clang-tidy fails on {path}\n{output.stdout[-2000:]}")
                for found in parsed:
                    if found.rule == "clang-diagnostic-error":  # does not compile, so clang-tidy has not seen everything
                        findings.add(Finding(found.path, found.line, "error", found.text))
                    elif not found.rule.startswith("clang-diagnostic-") and not in_folder(found.path, "exempt"):
                        findings.add(found)
            old = {"key": key, "findings": [asdict(finding) for finding in sorted(findings)]}
            if not checks:
                result.write_text(json.dumps(old), encoding="utf-8")
    everything = [Finding(**entry) for entry in old["findings"]]
    return [finding for finding in everything if not checks or finding.rule in {*checks, "error"}]


def require_checks(names: Iterable[str]) -> None:
    """clang-tidy ignores a check name it does not know, so make sure that every check is really on."""
    missing = sorted(set(names) - set(clang_tidy("--list-checks").stdout.split()))
    if missing:
        cannot_run(f"clang-tidy does not run {', '.join(missing)}: check the settings of clang-tidy and its version")


# --- git -------------------------------------------------------------------------------------------------------


def git(*arguments: str) -> str | None:
    """Output of a git command, or None if it fails, for example because this is no repository."""
    if shutil.which("git") is None:
        return None
    done = run(["git", *arguments], stderr=subprocess.DEVNULL)
    return done.stdout if done.returncode == 0 else None


def default_base() -> str | None:
    """The pipeline sets GATE_BASE. On a desk the gate compares with origin/main."""
    if "GATE_BASE" in os.environ:
        return os.environ["GATE_BASE"]
    return "origin/main" if git("rev-parse", "--verify", "--quiet", "origin/main") else None


def merge_base(base: str | None) -> str | None:
    """The commit to compare with. None means that there is none, so everything counts as changed."""
    if not base or set(base) == {"0"}:  # GitHub sends zeros for a new branch
        return None
    found = git("merge-base", base, "HEAD")
    if found is None:
        cannot_run(f"git cannot compare with {base}: fetch the complete history, or name another commit with --base")
    return found.strip()


def changed_lines(base: str | None) -> dict[str, set[int]] | None:
    """New and changed lines of every file since the merge base; None if there is nothing to compare with."""
    start = merge_base(base)
    if start is None:
        return None
    options = ["--unified=0", "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames", "--relative", "--text"]
    options += ["--submodule=short", "--ignore-submodules=untracked"]  # whatever the settings of git or .gitmodules say
    done = subprocess.run(["git", "-c", "core.quotePath=false", "diff", *options, start], cwd=ROOT, capture_output=True)
    if done.returncode != 0:
        cannot_run(f"git diff fails: {done.stderr.decode(errors='replace')}")
    changed: dict[str, set[int]] = {}
    path = ""
    lines = iter(done.stdout.split(b"\n"))
    for line in lines:
        if line.startswith((b"--- a/", b"+++ b/")):  # a deleted file has only the first one, a new file only the second
            path = os.fsdecode(line[6:]).rstrip("\t")
            changed.setdefault(path, set())
        elif line.startswith((b'--- "', b'+++ "')):
            cannot_run(f"cannot read this file name: {os.fsdecode(line)}")
        elif hunk := re.match(rb"@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line):
            removed, first, added = (1 if number is None else int(number) for number in hunk.groups())
            changed[path].update(range(first, first + added))
            left = removed + added  # skip the changed lines themselves: one of them can look like a header
            while left > 0:
                left -= not next(lines).startswith(b"\\")
    for new in (git("ls-files", "-z", "--others", "--exclude-standard") or "").split("\0"):
        if new and (ROOT / new).is_file():
            changed[new] = set(range(1, len((ROOT / new).read_bytes().splitlines()) + 1))
    return changed


def gate_commit() -> str | None:
    """The commit of the gate that the project has chosen, or None if the gate is not a submodule here."""
    entry = re.match(r"160000 ([0-9a-f]{40,64}) ", git("ls-files", "--stage", "--", GATE_PATH) or "")
    return entry[1] if entry else None


# What decides how the checks work. A change of the submodule shows as a change of its folder.
_TOOLS = ["gate/**", "CMakePresets.json", ".github/workflows/*", GATE_PATH, f"{GATE_PATH}/**"]
_LISTS = ["gate/baseline.txt", "gate/accepted_mutants.toml"]  # change often and cannot break a check


def tools_changed(changed: dict[str, set[int]]) -> bool:
    return any(matches(path, _TOOLS) and path not in _LISTS for path in changed)


# --- Checks that are switched off --------------------------------------------------------------------------------

if check_name() in SETTINGS["off"]:
    notice(f"{check_name()} is switched off in gate/gate.toml: {SETTINGS['off'][check_name()]}")
    finish([], "switched off")
