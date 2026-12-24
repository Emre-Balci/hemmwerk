"""Writes gate/baseline.txt: the old findings that may stay until somebody changes their line.

  baseline.py freeze   all present findings of the static checks: once, when a project adopts the gate
  baseline.py shrink   without the entries that nothing needs any more
"""

import argparse
import json
import os
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import lib

CHECKS = ["findings", "realtime", "atomics", "control_flow", "stack", "conversions", "initialised", "results"]
HEADER = """\
# Old findings, one per line: check | rule | file | source line. An entry stops working when its line changes, so
# whoever touches the line fixes the finding. checks/baseline.py of the gate writes this file. The gate refuses new entries.
"""


def present(check: str) -> Counter[str]:
    """Entries for all findings that a check has now, whether they are in the baseline or not."""
    script = str(lib.SCRIPTS / f"check_{check}.py")
    done = lib.run([sys.executable, script], env=os.environ | {"GATE_LIST": "1"})
    if done.returncode != 0:
        lib.cannot_run(f"check_{check}.py does not run\n{done.stdout[-3000:]}")
    findings = [lib.Finding(**found) for found in json.loads(done.stdout.splitlines()[-1])]
    if broken := [f"{finding.path}:{finding.line}: {finding.text}" for finding in findings if finding.rule == "error"]:
        lib.cannot_run("this does not compile:\n" + "\n".join(broken))
    return Counter(map(lib.baseline_entry, findings))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["freeze", "shrink"])
    options = parser.parse_args()

    if not lib.product_build().ok and "-Werror" in lib.frozen("both compilers"):
        lib.cannot_run("the product build fails. If only warnings are left, use a gate/frozen_build.txt without -Werror first")
    with ThreadPoolExecutor(4) as pool:
        found = dict(zip(CHECKS, pool.map(present, CHECKS)))
    entries = Counter({f"findings | {entry}": count for entry, count in found["findings"].items()})
    for check in CHECKS[1:]:  # what the first one lists counts for all
        own = found[check] - found["findings"]
        entries.update({f"{check} | {entry}": count for entry, count in own.items()})
    before = lib.baseline_entries(lib.BASELINE.read_text(encoding="utf-8")) if lib.BASELINE.exists() else Counter()
    if options.action == "shrink":
        entries &= before
    lib.BASELINE.write_text(HEADER + "".join(f"{line}\n" for line in sorted(entries.elements())), encoding="utf-8")
    print(f"gate/baseline.txt: {before.total()} entries before, {entries.total()} now")


main()
