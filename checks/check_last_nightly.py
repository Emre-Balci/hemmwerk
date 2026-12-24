"""Merge gate, only on GitHub: the last nightly run passed. A failed one blocks all merges until it is repaired.

The pull request that repairs it needs the label in [nightly] of gate.toml: add the label, then run the failed job
again. After the merge, start the nightly workflow by hand or wait for the next night.
"""

import os
import re
from datetime import datetime, timedelta, timezone

import github
import lib


def repairs_nightly(label: str) -> bool:
    """True if the pull request, or the last one of a merge queue group, has this label now."""
    reference = os.environ.get("GITHUB_REF", "")
    number = re.search(r"^refs/pull/(\d+)/|/gh-readonly-queue/.*/pr-(\d+)-", reference)
    if not number:
        return False
    labels = github.ask(f"issues/{number[1] or number[2]}/labels") or []
    return label in {entry["name"] for entry in labels}


def main() -> None:
    settings = lib.SETTINGS["nightly"]
    files = [path for pattern in lib.SETTINGS["pipeline"]["files"] for path in lib.ROOT.glob(pattern)]
    if settings["workflow"] not in {path.name for path in files}:
        lib.cannot_run(f"[nightly] in gate/gate.toml names {settings['workflow']}, but there is no such workflow")
    if os.environ.get("GITHUB_EVENT_NAME") == "push":
        lib.finish([], "nothing to block, this commit is already merged")
    query = f"branch={settings['branch']}&status=completed&per_page=1"
    answer = github.ask(f"actions/workflows/{settings['workflow']}/runs?{query}")
    if not answer or not answer["workflow_runs"]:
        lib.notice(f"{settings['workflow']} has never run on {settings['branch']}: start it once by hand")
        lib.finish([], "there is no nightly run yet")
    run = answer["workflow_runs"][0]
    age = datetime.now(timezone.utc) - datetime.fromisoformat(run["updated_at"])
    if run["conclusion"] != "success":
        problem = f"the last nightly run ended with \"{run['conclusion']}\": {run['html_url']}"
    elif age > timedelta(hours=settings["max_age_hours"]):
        problem = f"the last nightly run is {age.days} days old: {run['html_url']}"
    else:
        lib.finish([], f"the last nightly run has passed: {run['html_url']}")
    if repairs_nightly(settings["repair_label"]):
        lib.notice(f"{problem}. This change may merge because it has the label {settings['repair_label']}")
        lib.finish([], "this change repairs the nightly run")
    lib.finish([lib.Finding(f".github/workflows/{settings['workflow']}", 0, "V-11", problem)], "")


main()
