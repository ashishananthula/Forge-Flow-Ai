import json
import sys
import unittest
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import _isolate  # noqa: E402,F401  (must precede app imports)

from app.github_service import GitHubIntegrationError, GitHubService  # noqa: E402


def client_for(handler):
    return httpx.Client(base_url="https://api.github.test", transport=httpx.MockTransport(handler))


class EmptyRepositoryBootstrapTests(unittest.TestCase):
    def test_first_commit_uses_contents_api_not_git_data_api(self):
        calls = []

        def handler(request):
            calls.append((request.method, request.url.path))
            if request.method == "PUT":
                self.assertTrue(json.loads(request.content)["content"])
                return httpx.Response(201, json={"commit": {"sha": "abc"}})
            if "/git/" in request.url.path:
                return httpx.Response(200, json={"object": {"sha": "abc123"}})
            return httpx.Response(500)

        sha = GitHubService()._bootstrap_empty_repository(client_for(handler), "/repos/o/r", "main")
        self.assertEqual(sha, "abc123")
        self.assertEqual(calls[0], ("PUT", "/repos/o/r/contents/.gitkeep"))
        self.assertFalse([c for c in calls if c[0] == "POST"])

    def test_error_from_github_is_reported(self):
        handler = lambda request: httpx.Response(403, json={"message": "Resource not accessible"})  # noqa: E731
        with self.assertRaises(GitHubIntegrationError):
            GitHubService()._bootstrap_empty_repository(client_for(handler), "/repos/o/r", "main")


if __name__ == "__main__":
    unittest.main()
