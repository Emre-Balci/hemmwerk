"""Nightly: the tests on the bench pass (V-11). Runs the command in [hil] of gate.toml on the bench computer."""

import lib


def main() -> None:
    command = lib.SETTINGS["hil"]["command"]
    if not command:
        lib.cannot_run("[hil] command in gate/gate.toml is empty")
    done = lib.run(command)
    print(done.stdout)
    problem = lib.Finding("gate/gate.toml", 0, "V-11", f"the bench tests end with {done.returncode}")
    lib.finish([problem] if done.returncode != 0 else [], "the bench tests")


main()
