"""Merge gate: changed parsers survive fuzzing (FS-26).

Runs libFuzzer with ASan and UBSan on every parser whose files changed: 15 minutes each, as many at the same time as
there are processors.

  check_fuzz.py                             parsers changed since the merge base
  check_fuzz.py --all --total-seconds 7200  the nightly run: two hours, shared by all parsers
"""

import argparse
import math
import re
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import lib


def fuzz(target: dict, folder: Path, seconds: int, environment: dict[str, str]) -> tuple[str, list[lib.Finding], int]:
    name = target["name"]
    corpus = lib.BUILD_ROOT / "corpus" / name  # inputs that reach new code or have crashed the parser, for the next run
    crashes = lib.BUILD_ROOT / "crashes" / name
    corpus.mkdir(parents=True, exist_ok=True)
    crashes.mkdir(parents=True, exist_ok=True)
    program = folder / lib.SETTINGS["fuzz"]["program"].replace("{name}", name)
    command = [str(program), f"-max_total_time={seconds}", "-timeout=10", "-rss_limit_mb=2048", "-max_len=4096",
               "-print_final_stats=1", f"-artifact_prefix={crashes}/", str(corpus)]
    command += [str(lib.ROOT / seed) for seed in target.get("seeds", [])]
    if "dictionary" in target:
        command.append(f"-dict={lib.ROOT / target['dictionary']}")
    done = lib.run(command, env=environment)
    runs = re.search(r"stat::number_of_executed_units:\s*(\d+)", done.stdout)
    count = int(runs[1]) if runs else 0
    place = next((path for path in target["files"] if path.startswith("fuzz/")), target["files"][0])
    if done.returncode != 0:
        print(f"--- {name}\n{done.stdout[-6000:]}")
        summary = re.search(r"^SUMMARY: (.*)$", done.stdout, re.MULTILINE)
        saved = re.search(r"Test unit written to (\S+)", done.stdout)
        if saved:  # every later run tries this input first, so the check fails until the parser is repaired
            shutil.copy(saved[1], corpus)
        text = f"{summary[1] if summary else 'the fuzzer stopped'}; repeat it with {program.name} {saved[1] if saved else ''}"
        return name, [lib.Finding(place, 0, "FS-26", text)], count
    if count == 0:
        return name, [lib.Finding(place, 0, "FS-26", f"{program.name} ran no input")], count
    return name, [], count


def main() -> None:
    settings = lib.SETTINGS["fuzz"]
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", default=lib.default_base(), help="branch or commit to compare with")
    parser.add_argument("--all", action="store_true", help="also parsers that did not change")
    parser.add_argument("--seconds", type=int, default=settings["seconds"], help="for each parser")
    parser.add_argument("--total-seconds", type=int, help="for all parsers together, instead of --seconds")
    options = parser.parse_args()

    targets = settings["target"]
    lib.require_files("fuzz", [pattern for target in targets for pattern in target["files"]], lib.project_files())
    changed = None if options.all else lib.changed_lines(options.base)
    if changed is not None:
        targets = [target for target in targets if any(lib.matches(path, target["files"]) for path in changed)]
        if not targets:
            lib.finish([], "no parser has changed")
    lanes = max(1, min(len(targets), lib.CPUS))
    seconds = options.seconds
    if options.total_seconds:
        seconds = max(1, options.total_seconds // math.ceil(len(targets) / lanes))
    built = lib.require(lib.build(lib.SETTINGS["builds"]["fuzz"], "all"))
    environment = lib.sanitizer_environment()
    with ThreadPoolExecutor(lanes) as pool:
        results = list(pool.map(lambda target: fuzz(target, built.folder, seconds, environment), targets))
    findings = [finding for _, found, _ in results for finding in found]
    lib.finish(findings + lib.banned_flags(built), ", ".join(f"{name} with {count:,} inputs" for name, _, count in results))


main()
