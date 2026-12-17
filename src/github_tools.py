import base64
import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

from agent_framework import tool

MAX_RESPONSE_BYTES = 200_000
MAX_FILE_BYTES = 30_000


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _repository(repository: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9_.-]{1,100}", repository):
        raise ValueError("Use a GitHub owner/repository name.")
    owner, name = repository.split("/")
    if name in {".", ".."}:
        raise ValueError("Invalid repository name.")
    return f"{owner}/{name}"


def _get(path: str):
    request = Request(
        "https://api.github.com" + path,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "foundry-github-review-example"},
    )
    try:
        with build_opener(NoRedirect()).open(request, timeout=15) as response:
            data = response.read(MAX_RESPONSE_BYTES + 1)
        if len(data) > MAX_RESPONSE_BYTES:
            return {"error": "GitHub response is too large to inspect."}
        return json.loads(data)
    except HTTPError as exc:
        return {"error": f"GitHub returned HTTP {exc.code}; check the repository, path, or rate limit."}
    except (URLError, TimeoutError, ValueError):
        return {"error": "Could not read the GitHub API response."}


@tool
def repository_details(repository: str) -> str:
    """Get public repository metadata. Supply repository as owner/repository."""
    try:
        repository = _repository(repository)
    except ValueError as exc:
        return str(exc)
    result = _get(f"/repos/{repository}")
    if "error" in result:
        return json.dumps(result)
    fields = ("full_name", "description", "default_branch", "language", "license", "archived", "html_url")
    return json.dumps({key: result.get(key) for key in fields})


@tool
def repository_contents(repository: str, path: str = "") -> str:
    """List a directory or read a UTF-8 file from a public repository's default branch.

    Supply repository as owner/repository and path relative to the repository root.
    """
    try:
        repository = _repository(repository)
        if len(path) > 500 or path.startswith("/") or any(part in {".", ".."} for part in path.split("/")):
            raise ValueError("Use a relative repository path without dot segments.")
    except ValueError as exc:
        return str(exc)
    result = _get(f"/repos/{repository}/contents/{quote(path, safe='/')}")
    if isinstance(result, list):
        entries = [{"name": item["name"], "path": item["path"], "type": item["type"]} for item in result[:100]]
        return json.dumps({"entries": entries, "truncated": len(result) > 100})
    if "error" in result:
        return json.dumps(result)
    if result.get("type") != "file" or result.get("encoding") != "base64":
        return json.dumps({"error": "Only ordinary files and directories can be inspected."})
    if result.get("size", 0) > MAX_FILE_BYTES:
        return json.dumps({"error": "File exceeds the 30,000 byte limit.", "path": path})
    try:
        content = base64.b64decode(result["content"]).decode("utf-8")
    except (KeyError, ValueError, UnicodeDecodeError):
        return json.dumps({"error": "File is not a readable UTF-8 file.", "path": path})
    return json.dumps({"path": path, "content": content})
