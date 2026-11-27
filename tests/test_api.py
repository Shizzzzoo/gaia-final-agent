import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch
import requests

from course_api import CourseAPI


class APITests(unittest.TestCase):
    def test_questions_validate_duplicates(self):
        session = Mock()
        session.get.return_value.json.return_value = [
            {"task_id": "a", "question": "Hi?"}, {"task_id": "a", "question": "Hi?"}]
        with self.assertRaises(ValueError):
            CourseAPI(session=session).questions()

    def test_download_uses_task_id_and_strips_remote_path(self):
        session = MagicMock()
        response = session.get.return_value.__enter__.return_value
        response.iter_content.return_value = [b"hello", b" world"]
        with tempfile.TemporaryDirectory() as directory:
            path = CourseAPI(session=session).download(
                {"task_id": "abc/def", "file_name": "../../windows\\sample.txt"}, directory)
            self.assertEqual(path, Path(directory) / "sample.txt")
            self.assertEqual(path.read_bytes(), b"hello world")
        self.assertTrue(session.get.call_args.args[0].endswith("/files/abc%2Fdef"))

    def test_oversized_download_removes_partial_file(self):
        session = MagicMock()
        session.get.return_value.__enter__.return_value.iter_content.return_value = [b"12345"]
        with tempfile.TemporaryDirectory() as directory, patch("course_api.MAX_FILE_BYTES", 4):
            with self.assertRaises(ValueError):
                CourseAPI(session=session).download({"task_id": "a", "file_name": "a.txt"}, directory)
            self.assertFalse((Path(directory) / "a.txt").exists())

    def test_no_attachment_means_no_download(self):
        session = Mock()
        self.assertIsNone(CourseAPI(session=session).download({"file_name": ""}, "."))
        session.get.assert_not_called()

    def test_submission_posts_once_and_checks_http_status(self):
        session = Mock()
        session.post.return_value.json.return_value = {"score": 30}
        payload = {"username": "shizzzzoo", "answers": []}
        self.assertEqual(CourseAPI(session=session).submit(payload), {"score": 30})
        session.post.assert_called_once()
        self.assertEqual(session.post.call_args.kwargs["json"], payload)
        session.post.return_value.raise_for_status.assert_called_once()

    def test_retry_policy_does_not_retry_posts(self):
        api = CourseAPI()
        self.assertEqual(api.session.get_adapter("https://").max_retries.allowed_methods,
                         frozenset(["GET"]))

    def test_missing_course_attachment_uses_original_dataset_only(self):
        session = MagicMock()
        response = session.get.return_value.__enter__.return_value
        response.status_code = 404
        response.raise_for_status.side_effect = requests.HTTPError("404", response=response)
        with tempfile.TemporaryDirectory() as directory:
            original = Path(directory) / "original.txt"
            original.write_text("attachment evidence")
            target = Path(directory) / "task"
            with patch("huggingface_hub.hf_hub_download", return_value=str(original)) as download:
                result = CourseAPI(session=session).download(
                    {"task_id": "abc", "file_name": "abc.txt"}, target)
            self.assertEqual(result.read_text(), "attachment evidence")
            self.assertEqual(download.call_args.kwargs["repo_id"], "gaia-benchmark/GAIA")
            self.assertEqual(download.call_args.kwargs["filename"], "2023/validation/abc.txt")

    def test_server_failure_does_not_trigger_dataset_fallback(self):
        session = MagicMock()
        response = session.get.return_value.__enter__.return_value
        response.status_code = 503
        response.raise_for_status.side_effect = requests.HTTPError("503", response=response)
        with tempfile.TemporaryDirectory() as directory:
            with patch("huggingface_hub.hf_hub_download") as download:
                with self.assertRaises(requests.HTTPError):
                    CourseAPI(session=session).download({"task_id": "abc", "file_name": "abc.txt"}, directory)
                download.assert_not_called()


if __name__ == "__main__":
    unittest.main()
