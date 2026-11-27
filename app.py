"""Hugging Face Gradio entrypoint with owner-only inference and submission."""
import json
import os
import uuid
from pathlib import Path

import gradio as gr

from course_api import CourseAPI
from evaluation import build_payload, evaluate, fingerprint

RUNS = Path("runs")


def require_owner(profile):
    if profile is None:
        raise gr.Error("Sign in with Hugging Face first.")
    owner = os.getenv("HF_USERNAME") or os.getenv("SPACE_ID", "shizzzzoo/gaia-final-agent").split("/")[0]
    if profile.username != owner:
        raise gr.Error("Only the Space owner can run this course submission.")
    return profile.username


def run_evaluation(state, profile: gr.OAuthProfile | None):
    require_owner(profile)
    from agent import GaiaSolver
    try:
        solver = GaiaSolver()  # Fail once, before fetching all tasks, if the secret is missing.
        run_id = state.get("run_id") or uuid.uuid4().hex
        checkpoint = RUNS / run_id / "results.json"
        for rows, total in evaluate(CourseAPI(), solver, checkpoint):
            current = {"run_id": run_id, "rows": rows}
            errors = sum(row["status"] == "error" for row in rows)
            status = f"Processed {len(rows)}/{total}; {errors} errors. Answers saved."
            table = [[r["task_id"], r["question"], r["submitted_answer"],
                      r["status"], r.get("error", "")] for r in rows]
            yield current, status, table, str(checkpoint)
    except Exception as error:
        # Provider exceptions may contain request details: do not publish them to the UI.
        if isinstance(error, ValueError):
            raise gr.Error(str(error)) from None
        raise gr.Error(f"Run failed ({type(error).__name__}). Saved answers can be resumed.") from None


def submit_answers(state, profile: gr.OAuthProfile | None):
    username = require_owner(profile)
    rows = state.get("rows", [])
    api = CourseAPI()
    try:
        questions = api.questions()
        if {q["task_id"] for q in questions} != {r["task_id"] for r in rows}:
            raise ValueError("Run all evaluation questions before submitting")
        expected = {q["task_id"]: fingerprint(q) for q in questions}
        if any(row.get("fingerprint") != expected[row["task_id"]] for row in rows):
            raise ValueError("The course questions changed. Start a fresh run")
        payload = build_payload(username, os.getenv("SPACE_ID", "shizzzzoo/gaia-final-agent"), rows)
        result = api.submit(payload)
        return json.dumps(result, indent=2)
    except ValueError as error:
        raise gr.Error(str(error)) from None
    except Exception as error:
        raise gr.Error(f"Submission failed ({type(error).__name__}). Check the leaderboard before retrying.") from None


def build_app():
    # OAuth injection: https://huggingface.co/docs/hub/spaces-oauth
    with gr.Blocks(title="GAIA Final Agent") as demo:
        gr.Markdown("# GAIA Final Agent\nResearch, inspect attachments, and solve the Agents Course evaluation.")
        gr.LoginButton()
        gr.Markdown("1. Sign in as the Space owner.\n2. Run the evaluation and review the answers.\n"
                    "3. Submit to the course leaderboard. Errors are retried when you resume.")
        state = gr.State({})
        with gr.Row():
            run = gr.Button("Run / resume all questions", variant="primary")
            fresh = gr.Button("Start a fresh run")
            submit = gr.Button("Submit reviewed answers")
        status = gr.Textbox(label="Progress", interactive=False)
        results = gr.Dataframe(headers=["Task ID", "Question", "Answer", "Status", "Error"],
                               datatype=["str"] * 5, interactive=False, wrap=True)
        artifact = gr.File(label="Download answers and tool traces")
        score = gr.Code(label="Leaderboard response", language="json")
        gr.Markdown("Gemini is the default provider. Configure GEMINI_API_KEY in Space Secrets. "
                    "Free-tier limits can interrupt a run; resume later to reuse completed answers. "
                    "A score of 30% is the goal, not a guaranteed result.")
        run.click(run_evaluation, inputs=[state], outputs=[state, status, results, artifact],
                  api_name=False, concurrency_limit=1, concurrency_id="evaluation")
        fresh.click(lambda: ({}, "Ready for a fresh run.", [], None, ""),
                    outputs=[state, status, results, artifact, score], api_name=False, queue=False)
        submit.click(submit_answers, inputs=[state], outputs=[score], api_name=False,
                     concurrency_limit=1, concurrency_id="evaluation")
    return demo


if __name__ == "__main__":
    build_app().queue(max_size=4).launch(server_name="0.0.0.0", server_port=7860,
                                       show_error=False)
