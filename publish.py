"""Publish only project source files to the user's public Hugging Face Space."""
import argparse
from pathlib import Path
import shutil
import tempfile

from huggingface_hub import HfApi

FILES = ["README.md", "requirements.txt", "app.py", "agent.py", "attachments.py", "web_tools.py",
         "course_api.py", "evaluation.py", "run.py", "publish.py", ".gitignore",
         ".env.example", "tests/test_evaluation.py", "tests/test_api.py", "tests/test_attachments.py",
         "tests/test_web_tools.py", "LICENSE", "docs/SPACE_GUIDE.md",
         "docs/VERIFICATION.md", "docs/submission-receipt.json"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--space", default="shizzzzoo/gaia-final-agent")
    args = parser.parse_args()
    api = HfApi()
    identity = api.whoami()
    if identity["name"] != args.space.split("/")[0]:
        raise ValueError("Log in with the Space owner's Hugging Face account")
    # Source: https://huggingface.co/docs/huggingface_hub/guides/manage-spaces
    api.create_repo(args.space, repo_type="space", space_sdk="gradio", private=False, exist_ok=True)
    if api.repo_info(args.space, repo_type="space").private:
        raise ValueError("Make the Space public before publishing for course verification")
    root = Path(__file__).parent
    # GitHub has a project README; Spaces need the metadata in the deployment guide.
    with tempfile.TemporaryDirectory() as staging:
        for name in FILES:
            source = root / name
            target = Path(staging) / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        shutil.copy2(root / "docs" / "SPACE_GUIDE.md", Path(staging) / "README.md")
        api.upload_folder(repo_id=args.space, repo_type="space", folder_path=staging,
                          allow_patterns=FILES, commit_message="Publish GAIA course final agent")
    print(f"https://huggingface.co/spaces/{args.space}")
    print("Add GEMINI_API_KEY under Settings → Variables and secrets, then open the App tab.")


if __name__ == "__main__":
    main()
