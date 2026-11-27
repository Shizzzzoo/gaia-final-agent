import json
import tempfile
import unittest
from pathlib import Path

from evaluation import build_payload, evaluate, normalize_answer


class FakeAPI:
    def __init__(self):
        self.items = [{"task_id": "a", "question": "First?", "file_name": ""},
                      {"task_id": "b", "question": "Second?", "file_name": ""}]

    def questions(self):
        return self.items

    def download(self, question, directory):
        return None


class EvaluationTests(unittest.TestCase):
    def test_normalization_preserves_meaningful_formatting(self):
        self.assertEqual(normalize_answer(" FINAL ANSWER: 4.50 "), "4.50")
        self.assertEqual(normalize_answer("```text\nSt. John's, Antigua\n```"), "St. John's, Antigua")
        self.assertEqual(normalize_answer("B, A, C"), "B, A, C")
        self.assertEqual(normalize_answer(0), "0")
        for value in [None, "", "FINAL ANSWER:", ["a", "b"]]:
            with self.assertRaises(ValueError):
                normalize_answer(value)

    def test_payload_contract(self):
        rows = [{"task_id": "a", "status": "ok", "submitted_answer": "42"}]
        self.assertEqual(build_payload("shizzzzoo", "shizzzzoo/gaia-final-agent", rows), {
            "username": "shizzzzoo",
            "agent_code": "https://huggingface.co/spaces/shizzzzoo/gaia-final-agent/tree/main",
            "answers": [{"task_id": "a", "submitted_answer": "42"}],
        })
        for invalid in [[], [{"task_id": "a", "status": "error"}], rows * 2]:
            with self.assertRaises(ValueError):
                build_payload("shizzzzoo", "shizzzzoo/gaia-final-agent", invalid)
        with self.assertRaises(ValueError):
            build_payload("shizzzzoo", "bad/url/tree/main", rows)

    def test_partial_submission_omits_failed_tasks(self):
        rows = [{"task_id": "a", "status": "ok", "submitted_answer": "42"},
                {"task_id": "b", "status": "error", "submitted_answer": "", "error": "HTTPError"}]
        payload = build_payload("shizzzzoo", "shizzzzoo/gaia-final-agent", rows, allow_partial=True)
        self.assertEqual(payload["answers"], [{"task_id": "a", "submitted_answer": "42"}])
        with self.assertRaises(ValueError):
            build_payload("shizzzzoo", "shizzzzoo/gaia-final-agent", rows[1:], allow_partial=True)

    def test_resume_retries_only_errors_and_changed_questions(self):
        calls = []
        fail_second = True

        def solver(question, attachment):
            calls.append(question)
            if question == "Second?" and fail_second:
                raise RuntimeError("private provider detail")
            return "FINAL ANSWER: 42", [{"tool": "search", "result": "evidence"}]

        api = FakeAPI()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "results.json"
            rows, total = list(evaluate(api, solver, path))[-1]
            self.assertEqual(total, 2)
            self.assertEqual([r["status"] for r in rows], ["ok", "error"])
            self.assertIn("private provider detail", rows[1]["error_details"])
            self.assertEqual(rows[1]["submitted_answer"], "")
            fail_second = False
            calls.clear()
            rows, _ = list(evaluate(api, solver, path))[-1]
            self.assertEqual(calls, ["Second?"])
            self.assertTrue(all(r["status"] == "ok" for r in rows))
            api.items[0]["question"] = "Changed?"
            calls.clear()
            list(evaluate(api, solver, path))
            self.assertEqual(calls, ["Changed?"])
            self.assertEqual(len(json.loads(path.read_text())), 2)

    def test_code_and_explanations_are_rejected(self):
        invalid = ["```python\nprint(42)\n```", "To answer this question, let's research it.",
                   "Player X led the team.\n\nHe had 557 at-bats.", "import urllib.request"]
        for answer in invalid:
            with self.assertRaises(ValueError):
                normalize_answer(answer)

    def test_old_malformed_cached_answer_is_retried(self):
        api = FakeAPI()
        calls = []
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "results.json"
            list(evaluate(api, lambda q, a: ("42", []), path))
            rows = json.loads(path.read_text())
            rows[0]["submitted_answer"] = "```python\nprint(42)\n```"
            path.write_text(json.dumps(rows))
            def solver(question, attachment):
                calls.append(question)
                return "42", []
            list(evaluate(api, solver, path))
            self.assertEqual(calls, ["First?"])

    def test_diagnostics_redact_provider_keys(self):
        from unittest.mock import patch
        from evaluation import error_details
        with patch.dict("os.environ", {"GEMINI_API_KEY": "private-key-123456"}):
            message = error_details(RuntimeError("429 quota exceeded: private-key-123456"))
        self.assertIn("429 quota exceeded", message)
        self.assertNotIn("private-key-123456", message)

    def test_interruption_preserves_unreached_cached_results(self):
        api = FakeAPI()
        solver = lambda question, attachment: ("42", [])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "results.json"
            list(evaluate(api, solver, path))
            resumed = evaluate(api, solver, path)
            next(resumed)
            resumed.close()
            self.assertEqual(len(json.loads(path.read_text())), 2)


if __name__ == "__main__":
    unittest.main()
