"""Local CLI: generation and submission are separate commands."""
import argparse
import json
import os
from pathlib import Path

from course_api import CourseAPI
from evaluation import build_payload, evaluate, fingerprint, save_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    generate = commands.add_parser("evaluate")
    generate.add_argument("--limit", type=int, help="Smoke-test the first N questions")
    generate.add_argument("--checkpoint", default="runs/local/results.json")
    submit = commands.add_parser("submit")
    submit.add_argument("--checkpoint", default="runs/local/results.json")
    submit.add_argument("--username", default=os.getenv("HF_USERNAME", "shizzzzoo"))
    submit.add_argument("--space", default=os.getenv("SPACE_ID", "shizzzzoo/gaia-final-agent"))
    submit.add_argument("--allow-partial", action="store_true",
                        help="Submit completed answers only; leave failed tasks unanswered")
    args = parser.parse_args()
    api = CourseAPI()
    if args.command == "evaluate":
        print("Initializing the configured model...", flush=True)
        from agent import GaiaSolver
        solver = GaiaSolver()
        for rows, total in evaluate(api, solver, args.checkpoint, args.limit,
                                    on_progress=lambda message: print(message, flush=True)):
            print(f"{len(rows)}/{total}: {rows[-1]['task_id']} — {rows[-1]['status']}", flush=True)
        print(f"Review {args.checkpoint} before submitting.")
    else:
        rows = json.loads(Path(args.checkpoint).read_text(encoding="utf-8"))
        questions = api.questions()
        expected = {q["task_id"]: fingerprint(q) for q in questions}
        if set(expected) != {row["task_id"] for row in rows}:
            raise ValueError("Submission must cover every course question")
        if any(row.get("fingerprint") != expected[row["task_id"]] for row in rows):
            raise ValueError("Question set changed; rerun the evaluation")
        payload = build_payload(args.username, args.space, rows, allow_partial=args.allow_partial)
        print(f"Submitting {len(payload['answers'])} completed answers; {len(rows) - len(payload['answers'])} unresolved tasks omitted.", flush=True)
        result = api.submit(payload)
        save_json(Path(args.checkpoint).with_name("score.json"), result)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
