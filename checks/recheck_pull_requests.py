"""After every nightly run, only on GitHub: brings the result into the open pull requests.

GitHub does not repeat a check by itself. So a pull request that was green before a failed night could still merge,
and one that was blocked would stay red after the repair. This script starts the last job of the merge gate again
where the result can change. That job asks for the last nightly run and takes about a minute.
"""

import os
import sys

import github
import lib


def job_to_repeat(pull_request: dict, gate: dict, wanted: str) -> int | None:
    """The last job of the newest merge gate of a pull request, if it ended with the wanted conclusion."""
    query = f"event=pull_request&head_sha={pull_request['head']['sha']}&per_page=1"
    runs = (github.ask(f"actions/workflows/{gate['workflow']}/runs?{query}") or {}).get("workflow_runs", [])
    if not runs or runs[0]["status"] != "completed":  # a gate that is still running asks at its end
        return None
    jobs = (github.ask(f"actions/runs/{runs[0]['id']}/jobs?per_page=100") or {}).get("jobs", [])
    return next((job["id"] for job in jobs if job["name"] == gate["last_job"] and job["conclusion"] == wanted), None)


def main() -> None:
    settings = lib.SETTINGS["nightly"]
    wanted = "failure" if os.environ.get("NIGHTLY_CONCLUSION") == "success" else "success"
    started, refused = [], []
    page = 1
    while pull_requests := github.ask(f"pulls?state=open&base={settings['branch']}&per_page=100&page={page}"):
        for pull_request in pull_requests:
            job = job_to_repeat(pull_request, lib.SETTINGS["merge_gate"], wanted)
            if job is not None:
                answer = github.ask(f"actions/jobs/{job}/rerun", "POST", refused=(403, 404))
                (refused if answer is None else started).append(f"#{pull_request['number']}")
        page += 1
    print(f"started the last job of the merge gate again for {', '.join(started) or 'no pull request'}")
    if refused:  # GitHub repeats a run for 30 days only
        print(f"GitHub does not repeat the gate of {', '.join(refused)}: update the branch to start a new one")
    if refused and wanted == "success":
        print("::error::a pull request that was green before the failed night can still merge")
        sys.exit(1)


main()
