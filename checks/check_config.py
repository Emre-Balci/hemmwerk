"""Merge gate: parameter and configuration files load and pass their range checks (V-20).

Runs the product with every file, so its own loader decides. It takes milliseconds, so all files run on every merge.
A loader that prints file:line: reason gets its message shown at that line.
"""

import re

import lib


def main() -> None:
    settings = lib.SETTINGS["config"]
    files = lib.project_files()
    lib.require_files("config", settings["files"], files)
    files = [path for path in files if lib.matches(path, settings["files"])]
    built = lib.require(lib.product_build())
    loader = [part.replace("{build}", str(built.folder)) for part in settings["loader"]]
    findings = []
    for path in files:
        done = lib.run([*loader, path], timeout=60)
        if done.returncode != 0:
            output = done.stdout.strip() or f"the loader ends with {done.returncode}"
            place = re.match(r"\S+?:(\d+): (.*)", output)
            line, text = (int(place[1]), place[2]) if place else (0, output)
            findings.append(lib.Finding(path, line, "V-20", text))
    lib.finish(findings, f"the product loads {', '.join(files)}")


main()
