"""Runs the checks of a merge on your own computer, several at a time. Works from any folder.

  run.py                     every check that the pipeline runs before a merge, with one minute of fuzzing
  run.py stack tests         only these checks
  run.py simulation planted  checks of the nightly run

Compares with origin/main if there is one.
"""

import argparse
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import lib

# As in .github/workflows/merge-gate.yml, except for the time of the fuzzing. The slow ones start first.
MERGE = {
    "tests": [],
    "planted": ["--if-tools-changed"],
    "mutation": [],
    "findings": [],
    "fuzz": ["--seconds", "60"],
    "flags": [],
    "realtime": [],
    "atomics": [],
    "control_flow": [],
    "stack": [],
    "conversions": [],
    "initialised": [],
    "results": [],
    "config": [],
}
LOGS = lib.BUILD_ROOT / "logs"


def run(name: str, arguments: list[str], cpus: int) -> tuple[str, bool]:
    """Name of a check, and whether it has passed."""
    start = time.monotonic()
    script = lib.SCRIPTS / f"check_{name}.py"
    done = lib.run([sys.executable, str(script), *arguments], env=os.environ | {"GATE_CPUS": str(cpus)})
    (LOGS / f"{name}.log").write_text(done.stdout, encoding="utf-8")
    last = done.stdout.strip().splitlines()[-1] if done.stdout.strip() else f"{name} ends with {done.returncode}"
    print(f"{time.monotonic() - start:6.0f} s  {last}", flush=True)
    return name, done.returncode == 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("checks", nargs="*", help="names without check_ and .py")
    options = parser.parse_args()
    known = {path.stem.removeprefix("check_") for path in lib.SCRIPTS.glob("check_*.py")}
    if unknown := set(options.checks) - known:
        parser.error(f"no such check: {', '.join(sorted(unknown))}")
    chosen = {name: [] if name == "planted" else MERGE.get(name, []) for name in options.checks} or MERGE

    LOGS.mkdir(parents=True, exist_ok=True)
    lanes = max(1, min(len(chosen), lib.CPUS // 2, 4))
    with ThreadPoolExecutor(lanes) as pool:
        jobs = [pool.submit(run, name, arguments, max(1, lib.CPUS // lanes)) for name, arguments in chosen.items()]
        failed = [name for name, passed in (job.result() for job in as_completed(jobs)) if not passed]
    for name in failed:
        print(f"\n--- {name}\n" + "\n".join((LOGS / f"{name}.log").read_text(encoding="utf-8").splitlines()[-40:]))
    print(f"\nFAILED: {', '.join(failed)}" if failed else f"\nAll checks passed ({len(chosen)})")
    print(f"Complete output: {LOGS}")
    sys.exit(1 if failed else 0)


main()
