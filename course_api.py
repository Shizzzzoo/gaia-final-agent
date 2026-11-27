"""Course API transport. POST submission is deliberately never retried."""
from pathlib import Path
import os
import shutil
from urllib.parse import quote

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

API_URL = "https://agents-course-unit4-scoring.hf.space"
MAX_FILE_BYTES = 30 * 1024 * 1024


class CourseAPI:
    def __init__(self, base_url=API_URL, session=None):
        self.base_url = base_url.rstrip("/")
        self.session = session or requests.Session()
        if session is None:
            retry = Retry(total=3, backoff_factor=1, status_forcelist=[429, 502, 503, 504],
                          allowed_methods=frozenset(["GET"]))
            self.session.mount("https://", HTTPAdapter(max_retries=retry))

    def _get(self, route):
        response = self.session.get(self.base_url + route, timeout=(10, 90))
        response.raise_for_status()
        return response.json()

    def questions(self):
        items = self._get("/questions")
        if not isinstance(items, list) or not items:
            raise ValueError("Course API returned an empty or invalid question list")
        seen = set()
        for item in items:
            if (not isinstance(item, dict) or not isinstance(item.get("task_id"), str)
                    or not item["task_id"] or not isinstance(item.get("question"), str)
                    or not item["question"].strip() or item["task_id"] in seen):
                raise ValueError("Course API returned an invalid or duplicate question")
            seen.add(item["task_id"])
        return items

    def random_question(self):
        return self._get("/random-question")

    def download(self, question, directory):
        """Use the task endpoint, never an arbitrary URL supplied in file_name."""
        name = question.get("file_name")
        if not name:
            return None
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        # Ignore all remote directory components, including Windows separators.
        filename = str(name).replace("\\", "/").rsplit("/", 1)[-1]
        if filename in {"", ".", ".."}:
            raise ValueError("Invalid attachment filename")
        destination = directory / filename
        try:
            with self.session.get(self.base_url + "/files/" + quote(question["task_id"], safe=""),
                                  timeout=(10, 90), stream=True) as response:
                response.raise_for_status()
                size = 0
                with destination.open("wb") as output:
                    for chunk in response.iter_content(chunk_size=65536):
                        size += len(chunk)
                        if size > MAX_FILE_BYTES:
                            raise ValueError("Attachment exceeds the 30 MiB limit")
                        output.write(chunk)
        except requests.HTTPError as error:
            destination.unlink(missing_ok=True)
            if error.response is None or error.response.status_code != 404:
                raise
            # The course endpoint has a known missing-file-path bug (#624).
            # Fetch only the named attachment from the original gated GAIA dataset.
            # Never load metadata/answer files or silently use third-party mirrors.
            from huggingface_hub import hf_hub_download
            try:
                original = hf_hub_download(
                    repo_id="gaia-benchmark/GAIA", repo_type="dataset",
                    filename="2023/validation/" + filename,
                    token=os.getenv("HF_TOKEN") or None,
                )
            except Exception as fallback_error:
                raise ValueError(
                    "The course attachment endpoint returned 404. To use the original GAIA files, "
                    "accept access conditions at https://huggingface.co/datasets/gaia-benchmark/GAIA "
                    "and configure HF_TOKEN with read access. "
                    f"Dataset download error: {type(fallback_error).__name__}"
                ) from fallback_error
            if Path(original).stat().st_size > MAX_FILE_BYTES:
                raise ValueError("Attachment exceeds the 30 MiB limit")
            shutil.copyfile(original, destination)
        except Exception:
            destination.unlink(missing_ok=True)
            raise
        return destination

    def submit(self, payload):
        # Official template: https://huggingface.co/spaces/agents-course/Final_Assignment_Template
        response = self.session.post(self.base_url + "/submit", json=payload, timeout=(10, 120))
        response.raise_for_status()
        return response.json()
