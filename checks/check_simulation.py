"""Nightly: the full simulation suite passes (FS-26, V-11). The short one is a test in check_tests.py."""

import lib


def main() -> None:
    built = lib.require(lib.build(lib.SETTINGS["builds"]["product"], "all"))
    command = [part.replace("{build}", str(built.folder)) for part in lib.SETTINGS["simulation"]["command"]]
    done = lib.run(command)
    lines = done.stdout.strip().splitlines() or ["no output"]
    failed = [line for line in lines if line.startswith("FAILED")][:20]
    if done.returncode != 0 and not failed:
        failed = lines[-5:]
    lib.finish([lib.Finding("sim", 0, "FS-26", line) for line in failed], lines[-1])


main()
