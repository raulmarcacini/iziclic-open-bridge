"""Read-only public GitHub comment transport. Imported tasks are NOT approved."""
import argparse
import json
import re
import sys
from urllib.error import URLError
from urllib.request import Request, HTTPRedirectHandler, build_opener

import bridge

BEGIN = "OPEN_BRIDGE_TASK_V1_BEGIN"
END = "OPEN_BRIDGE_TASK_V1_END"
API = "https://api.github.com"
MAX_RESPONSE = 131072
SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}", re.ASCII)
STAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", re.ASCII)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def endpoint(repo, comment, issue, author):
    if type(repo) is not str or not SLUG.fullmatch(repo):
        raise bridge.BridgeError("Invalid repository")
    if any(type(x) is not int or not 1 <= x < 2**63 for x in (comment, issue, author)):
        raise bridge.BridgeError("Invalid source identifiers")
    return f"{API}/repos/{repo}/issues/comments/{comment}"


def decode_json(raw):
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=bridge.unique_pairs)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise bridge.BridgeError("Invalid response") from exc


def inspect_comment(data, repo, comment, issue, author):
    url = endpoint(repo, comment, issue, author)
    if type(data) is not dict or type(data.get("id")) is not int or data["id"] != comment:
        raise bridge.BridgeError("Comment ID mismatch")
    if data.get("url") != url or data.get("issue_url") != f"{API}/repos/{repo}/issues/{issue}":
        raise bridge.BridgeError("Repository or issue mismatch")
    user = data.get("user")
    if type(user) is not dict or type(user.get("id")) is not int or user["id"] != author:
        raise bridge.BridgeError("Author mismatch")
    stamp = data.get("created_at")
    if type(stamp) is not str or not STAMP.fullmatch(stamp) or data.get("updated_at") != stamp:
        raise bridge.BridgeError("Edited or undated comment")
    body = data.get("body")
    if type(body) is not str or len(body.encode("utf-8")) > bridge.MAX_BYTES:
        raise bridge.BridgeError("Invalid body")
    if body.count(BEGIN) != 1 or body.count(END) != 1:
        raise bridge.BridgeError("Missing or ambiguous task block")
    prefix, rest = body.split(BEGIN, 1)
    raw, suffix = rest.split(END, 1) if END in rest else ("", "invalid")
    if prefix.strip() or suffix.strip():
        raise bridge.BridgeError("Unexpected comment text")
    task = bridge.validate(decode_json(raw.strip().encode("utf-8")))
    return {"source": {"repository": repo, "comment_id": comment, "issue_number": issue,
                       "author_id": author, "created_at": stamp, "body_sha256": bridge.digest(body)},
            **bridge.preview(task), "approved": False}


def fetch_comment(repo, comment, issue, author, opener=None):
    url = endpoint(repo, comment, issue, author)
    request = Request(url, headers={"Accept": "application/vnd.github+json",
                                    "User-Agent": "open-bridge-development",
                                    "X-GitHub-Api-Version": "2026-03-10"}, method="GET")
    # No authentication, no redirect, no writes to GitHub. Public comments only.
    opener = opener or build_opener(NoRedirect())
    with opener.open(request, timeout=10) as response:
        if response.status != 200 or response.geturl() != url:
            raise bridge.BridgeError("Unexpected HTTP response")
        raw = response.read(MAX_RESPONSE + 1)
    if len(raw) > MAX_RESPONSE:
        raise bridge.BridgeError("Response too large")
    return inspect_comment(decode_json(raw), repo, comment, issue, author)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo")
    parser.add_argument("comment", type=int)
    parser.add_argument("issue", type=int)
    parser.add_argument("author", type=int)
    parser.add_argument("--fixture", help="Offline synthetic response, not verified provenance")
    args = parser.parse_args(argv)
    try:
        if args.fixture:
            with open(args.fixture, "rb") as f:
                raw = f.read(MAX_RESPONSE + 1)
            if len(raw) > MAX_RESPONSE:
                raise bridge.BridgeError("Fixture too large")
            result = inspect_comment(decode_json(raw), args.repo, args.comment, args.issue, args.author)
            result["transport"] = "offline_fixture_unverified"
        else:
            result = fetch_comment(args.repo, args.comment, args.issue, args.author)
            result["transport"] = "public_github_https"
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except (bridge.BridgeError, OSError, URLError, ValueError, TypeError, UnicodeError):
        print("Import refused or unavailable; no task was approved or executed.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
