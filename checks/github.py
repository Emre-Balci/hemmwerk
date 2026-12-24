"""What the scripts for GitHub ask its REST API. Needs the variables that GitHub sets in a workflow, and GH_TOKEN."""

import json
import os
import urllib.error
import urllib.request

import lib


def ask(path: str, method: str = "GET", refused: tuple[int, ...] = (404,)):
    """The answer to a request about this repository, or None if GitHub refuses it with one of these codes."""
    if "GITHUB_REPOSITORY" not in os.environ:
        lib.cannot_run("this script only works in a GitHub workflow")
    url = f"{os.environ.get('GITHUB_API_URL', 'https://api.github.com')}/repos/{os.environ['GITHUB_REPOSITORY']}/{path}"
    request = urllib.request.Request(url, method=method, headers={"Accept": "application/vnd.github+json"})
    if token := os.environ.get("GH_TOKEN"):
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=30) as answer:
            return json.loads(answer.read() or b"{}")
    except urllib.error.HTTPError as error:
        if error.code in refused:
            return None
        lib.cannot_run(f"GitHub answers {error.code} to {method} {url}")
    except (OSError, ValueError) as error:
        lib.cannot_run(f"no usable answer from {url}: {error}")
