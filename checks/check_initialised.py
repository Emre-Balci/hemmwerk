"""Merge gate: everything is initialised (S-27)."""

import lib

CHECKS = ["cppcoreguidelines-init-variables", "cppcoreguidelines-pro-type-member-init"]


def main() -> None:
    lib.require_checks(CHECKS)
    lib.finish(lib.tidy(CHECKS), f"{len(CHECKS)} checks of clang-tidy")


main()
