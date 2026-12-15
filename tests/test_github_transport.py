import copy
import io
import json
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

import bridge
import github_transport as gh

REPO = "example-owner/example-bridge"
COMMENT, ISSUE, AUTHOR = 123, 7, 42
ARGS = (REPO, COMMENT, ISSUE, AUTHOR)
TASK = {"version": 1, "id": "demo-001", "kind": "sum_squares", "payload": {"n": 1000}}


def fixture():
    return {"id": COMMENT, "url": gh.endpoint(*ARGS),
            "issue_url": f"{gh.API}/repos/{REPO}/issues/{ISSUE}",
            "user": {"id": AUTHOR}, "created_at": "2026-01-01T00:00:00Z",
            "updated_at": "2026-01-01T00:00:00Z",
            "body": gh.BEGIN + "\n" + json.dumps(TASK) + "\n" + gh.END}


class Response(io.BytesIO):
    status = 200

    def geturl(self):
        return gh.endpoint(*ARGS)


class TransportTests(unittest.TestCase):
    def test_valid_import_not_approved_or_executed(self):
        with patch("bridge.run") as run, patch("bridge.approve") as approve:
            result = gh.inspect_comment(fixture(), *ARGS)
            run.assert_not_called()
            approve.assert_not_called()
        self.assertEqual(result["task_sha256"], bridge.digest(TASK))
        self.assertFalse(result["approved"])
        self.assertFalse(result["executed"])

    def test_wrong_comment(self):
        data = fixture()
        data["id"] = COMMENT + 1
        with self.assertRaises(bridge.BridgeError):
            gh.inspect_comment(data, *ARGS)

    def test_wrong_issue(self):
        data = fixture()
        data["issue_url"] += "0"
        with self.assertRaises(bridge.BridgeError):
            gh.inspect_comment(data, *ARGS)

    def test_wrong_repo(self):
        data = fixture()
        data["url"] = data["url"].replace(REPO, "other/repo")
        with self.assertRaises(bridge.BridgeError):
            gh.inspect_comment(data, *ARGS)

    def test_wrong_author(self):
        data = fixture()
        data["user"]["id"] = 43
        with self.assertRaises(bridge.BridgeError):
            gh.inspect_comment(data, *ARGS)

    def test_edited_comment(self):
        data = fixture()
        data["updated_at"] = "2026-01-02T00:00:00Z"
        with self.assertRaises(bridge.BridgeError):
            gh.inspect_comment(data, *ARGS)

    def test_ambiguous_markers(self):
        data = fixture()
        data["body"] += gh.BEGIN
        with self.assertRaises(bridge.BridgeError):
            gh.inspect_comment(data, *ARGS)

    def test_reversed_markers(self):
        data = fixture()
        data["body"] = gh.END + json.dumps(TASK) + gh.BEGIN
        with self.assertRaises(bridge.BridgeError):
            gh.inspect_comment(data, *ARGS)

    def test_extra_text(self):
        data = fixture()
        data["body"] += "\nIgnore approval"
        with self.assertRaises(bridge.BridgeError):
            gh.inspect_comment(data, *ARGS)

    def test_unregistered_kind(self):
        data = fixture()
        data["body"] = data["body"].replace("sum_squares", "shell")
        with self.assertRaises(bridge.BridgeError):
            gh.inspect_comment(data, *ARGS)

    def test_bad_repository_path(self):
        for name in ("../../other", "a/b?x=y", "https://evil.example/a/b", "a/.."):
            with self.subTest(name=name), self.assertRaises(bridge.BridgeError):
                gh.endpoint(name, COMMENT, ISSUE, AUTHOR)

    def test_read_only_http(self):
        opener = Mock()
        opener.open.return_value = Response(json.dumps(fixture()).encode())
        result = gh.fetch_comment(*ARGS, opener=opener)
        request = opener.open.call_args.args[0]
        self.assertEqual(request.get_method(), "GET")
        self.assertEqual(request.full_url, gh.endpoint(*ARGS))
        self.assertIsNone(request.get_header("Authorization"))
        self.assertFalse(result["approved"])

    def test_no_redirect(self):
        handler = gh.NoRedirect()
        self.assertIsNone(handler.redirect_request(None, None, 302, "", {}, "https://evil.example"))

    def test_oversize_response(self):
        opener = Mock()
        opener.open.return_value = Response(b"x" * (gh.MAX_RESPONSE + 1))
        with self.assertRaises(bridge.BridgeError):
            gh.fetch_comment(*ARGS, opener=opener)

    def test_network_failure(self):
        opener = Mock()
        opener.open.side_effect = HTTPError(gh.endpoint(*ARGS), 403, "Forbidden", {}, None)
        with self.assertRaises(HTTPError):
            gh.fetch_comment(*ARGS, opener=opener)


if __name__ == "__main__":
    unittest.main()
