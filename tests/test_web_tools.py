import json
import subprocess
import unittest
from unittest.mock import Mock, patch

from web_tools import bounded_request, search_web, visit_page, relevant_results


class WebToolTests(unittest.TestCase):
    def test_search_times_out_and_tries_second_engine(self):
        with patch("web_tools.bounded_request", side_effect=[
            {"ok": False, "error": "timeout"}, {"ok": True, "text": "source evidence"}
        ]) as request:
            self.assertEqual(search_web("example"), "source evidence")
            self.assertEqual(request.call_args_list[0].args[1]["engine"], "google")
            self.assertEqual(request.call_args_list[1].args[1]["engine"], "brave")
            self.assertTrue(all(call.kwargs["timeout"] == 12 for call in request.call_args_list))

    def test_timeout_returns_explicit_failure(self):
        with patch("web_tools.subprocess.run", side_effect=subprocess.TimeoutExpired("worker", 12)):
            result = bounded_request("search", {"query": "example"}, 12)
            self.assertFalse(result["ok"])
            self.assertIn("12-second", result["error"])

    def test_worker_response_and_timeout_are_checked(self):
        process = Mock(returncode=0, stdout=json.dumps({"ok": True, "text": "evidence"}))
        with patch("web_tools.subprocess.run", return_value=process) as run:
            self.assertTrue(bounded_request("visit", {"url": "https://example.com"}, 20)["ok"])
            self.assertEqual(run.call_args.kwargs["timeout"], 20)

    def test_local_files_cannot_be_requested(self):
        with patch("web_tools.bounded_request") as request:
            self.assertIn("Only HTTP", visit_page("file:///etc/passwd"))
            request.assert_not_called()

    def test_first_word_only_results_are_rejected(self):
        results = [{"title": "1977 history", "href": "https://example.com/1977", "body": "History of the year"},
                   {"title": "1977 New York Yankees statistics", "href": "https://example.com/team", "body": "Batting and walks"}]
        accepted = relevant_results("1977 New York Yankees batting statistics", results)
        self.assertEqual(len(accepted), 1)
        self.assertTrue(accepted[0]["link"].endswith("/team"))

    def test_site_restrictions_are_enforced(self):
        results = [{"title": "Python pathlib docs", "href": "https://unrelated.example/python", "body": "Path read_text"},
                   {"title": "Python pathlib docs", "href": "https://docs.python.org/3/library/pathlib.html", "body": "Path read_text"}]
        accepted = relevant_results("site:docs.python.org Python pathlib read_text", results)
        self.assertEqual(len(accepted), 1)
        self.assertIn("docs.python.org", accepted[0]["link"])


if __name__ == "__main__":
    unittest.main()
