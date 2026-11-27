#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

repo='Shizzzzoo/gaia-final-agent'
description='AI research agent using smolagents, Gemini and Gradio for web search, multimodal reasoning and document analysis. Hugging Face Agents Course: 40% (8/20), above the 30% target.'
homepage='https://huggingface.co/spaces/shizzzzoo/gaia-final-agent'
topics='ai-agents,agentic-ai,smolagents,huggingface,huggingface-spaces,gaia-benchmark,gemini,gradio,python,llm,tool-calling,multimodal,web-search,document-analysis,agents-course'

gh auth status --hostname github.com
if [[ "$(gh api user --jq .login | tr '[:upper:]' '[:lower:]')" != 'shizzzzoo' ]]; then
  echo 'Sign in to GitHub as Shizzzzoo before publishing.' >&2
  exit 1
fi

if gh repo view "$repo" --json name >/dev/null 2>&1; then
  echo "Repository $repo already exists; stopping without changing it." >&2
  exit 1
fi

gh repo create "$repo" --public --source . --remote origin --description "$description" --homepage "$homepage" --push
gh repo edit "$repo" --add-topic "$topics"
gh repo view "$repo" --json url,description,homepageUrl,repositoryTopics
git ls-remote origin refs/heads/main
