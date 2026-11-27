"""Resumable evaluation and exact-match submission payloads, independent of the UI."""
import hashlib
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def normalize_answer(value):
    """Remove presentation wrappers only. Preserve answer spelling and punctuation."""
    if value is None or isinstance(value, (dict, list, tuple, set)):
        raise ValueError("The agent must return a single answer string or number")
    answer = str(value).strip()
    if "```python" in answer.lower() or re.search(r"(?m)^\s*(?:import \w|from \w+ import |def \w+\()", answer):
        raise ValueError("The agent returned Python code instead of an answer")
    fenced = re.fullmatch(r"```(?:text)?\s*\n(.*?)\n```", answer, re.DOTALL)
    if fenced:
        answer = fenced.group(1).strip()
    answer = re.sub(r"^FINAL ANSWER\s*:\s*", "", answer, flags=re.IGNORECASE).strip()
    if not answer or "FINAL ANSWER" in answer.upper():
        raise ValueError("Empty answer or forbidden FINAL ANSWER label")
    if "```" in answer or "\n" in answer or len(answer) > 400:
        raise ValueError("Return a short answer on one line without code or explanation")
    if re.match(r"(?i)^(?:to answer (?:this|the) question|let['’]s |the answer is\b|i (?:cannot|could not|need to)\b)", answer):
        raise ValueError("The agent returned an explanation instead of the requested answer")
    return answer


def error_details(error):
    """Keep actionable diagnostics without saving configured credentials."""
    details = f"{type(error).__name__}: {error}"
    for name, value in os.environ.items():
        if value and len(value) >= 8 and any(part in name.upper() for part in ("API_KEY", "TOKEN", "SECRET")):
            details = details.replace(value, "[REDACTED]")
    details = re.sub(r"AIza[A-Za-z0-9_-]{20,}", "[REDACTED]", details)
    details = re.sub(r"(?i)([?&](?:key|api_key|token)=)[^&\s]+", r"\1[REDACTED]", details)
    return details[:1500]


def fingerprint(question):
    source = json.dumps({k: question.get(k) for k in ("task_id", "question", "file_name")},
                        sort_keys=True)
    return hashlib.sha256(source.encode()).hexdigest()


def save_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")
    temporary.replace(path)


def evaluate(api, solver, checkpoint, limit=None, on_progress=None):
    """Yield progress after each task. Failed tasks are retried on the next run."""
    def progress(message):
        if on_progress is not None:
            on_progress(message)

    progress("Fetching questions from the course API...")
    questions = api.questions()
    progress(f"Received {len(questions)} questions.")
    if limit is not None:
        if limit < 1:
            raise ValueError("limit must be positive")
        questions = questions[:limit]
    path = Path(checkpoint)
    previous = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    cached = {row["task_id"]: row for row in previous}
    rows = []
    for index, question in enumerate(questions):
        task_id = question["task_id"]
        old = cached.get(task_id)
        if old and old.get("status") == "ok":
            try:
                normalize_answer(old.get("submitted_answer"))
            except ValueError:
                old = None  # Retry malformed answers previously accepted by older versions.
        row = {"task_id": task_id, "question": question["question"],
               "fingerprint": fingerprint(question)}
        if old and old.get("status") == "ok" and old.get("fingerprint") == row["fingerprint"]:
            progress(f"[{index + 1}/{len(questions)}] Reusing saved answer for {task_id}.")
            row = old
        else:
            progress(f"[{index + 1}/{len(questions)}] Starting {task_id}.")
            try:
                with tempfile.TemporaryDirectory(prefix="gaia-task-") as directory:
                    if question.get("file_name"):
                        progress("Downloading task attachment...")
                    attachment = api.download(question, directory)
                    progress("Running the agent; model and tool steps follow when verbosity is enabled.")
                    answer, trace = solver(question["question"], attachment)
                row.update(status="ok", submitted_answer=normalize_answer(answer), trace=trace)
            except Exception as error:
                # Never turn an exception into a submitted answer.
                row.update(status="error", submitted_answer="", error=type(error).__name__,
                           error_details=error_details(error))
                response = getattr(error, "response", None)
                if response is not None:
                    row["http_status"] = response.status_code
                progress(row["error_details"])
            row["completed_at"] = datetime.now(timezone.utc).isoformat()
        rows.append(row)
        # Preserve unreached results if a resumed run is interrupted.
        remaining = [cached[q["task_id"]] for q in questions[index + 1:]
                     if q["task_id"] in cached]
        save_json(path, rows + remaining)
        yield rows.copy(), len(questions)


def build_payload(username, space_id, rows, allow_partial=False):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", username or ""):
        raise ValueError("A valid Hugging Face username is required")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*/[A-Za-z0-9][A-Za-z0-9_.-]*", space_id or ""):
        raise ValueError("SPACE_ID must be owner/space-name")
    if not rows or (not allow_partial and any(row.get("status") != "ok" for row in rows)):
        raise ValueError("Resolve failed questions before submitting")
    if len({row["task_id"] for row in rows}) != len(rows):
        raise ValueError("Duplicate task IDs")
    selected = [row for row in rows if row.get("status") == "ok"]
    if not selected:
        raise ValueError("No completed answers to submit")
    return {"username": username, "agent_code": f"https://huggingface.co/spaces/{space_id}/tree/main",
            "answers": [{"task_id": row["task_id"],
                         "submitted_answer": normalize_answer(row["submitted_answer"])} for row in selected]}
