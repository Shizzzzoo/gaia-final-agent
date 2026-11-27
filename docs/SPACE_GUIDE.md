---
title: GAIA Final Agent
emoji: 🔎
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 6.20.0
python_version: '3.11'
app_file: app.py
pinned: false
hf_oauth: true
license: mit
---

# GAIA Final Agent

A Hugging Face Agents Course final project for **shizzzzoo**. A real smolagents
agent plans, searches, reads sources, inspects attachments, and calculates answers.
It retrieves the evaluation questions at runtime; there are no embedded answers.

## Publish your Space

A Space is a hosted app on Hugging Face. The existing public address is
`https://huggingface.co/spaces/shizzzzoo/gaia-final-agent`.

1. Create a Gemini API key at <https://aistudio.google.com/apikey>. Use an account
   eligible for the free tier and leave billing disabled if you want no paid usage.
   Free availability and quotas depend on your region, account, and model. See
   <https://ai.google.dev/gemini-api/docs/pricing>. ChatGPT subscriptions do not
   include OpenAI API usage.
2. Create a **public Gradio Space** named `gaia-final-agent` under `shizzzzoo` at
   <https://huggingface.co/new-space>. Choose the free CPU hardware.
3. Upload this project's files in the Space's **Files** tab. Include `README.md`,
   `requirements.txt`, and all Python modules. Do not upload `.env`, tokens, or `runs/`.
4. In **Settings → Variables and secrets**, create the secret **GEMINI_API_KEY**.
   The app defaults to Gemini; no HF token is needed for this backend. The Space
   metadata enables Hugging Face sign-in automatically.
5. Open **App**, sign in as `shizzzzoo`, and select **Run / resume all questions**.
   Review the answer table and download the results before selecting **Submit reviewed
   answers**. The leaderboard response contains your actual score.

Alternatively, publish from a connected terminal:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
hf auth login
python publish.py --space shizzzzoo/gaia-final-agent
```

Your HF login needs write access to your Space. Your Gemini key belongs in the
Space's Secrets UI, never in public source code or a chat message.

## Local evaluation

```bash
export GEMINI_API_KEY='your-private-key'
python run.py evaluate --limit 1 --checkpoint runs/smoke/results.json
python run.py evaluate
# Review runs/local/results.json, then submit when your public Space exists:
python run.py submit --username shizzzzoo --space shizzzzoo/gaia-final-agent
# To score completed answers while leaving failed tasks unanswered:
python run.py submit --allow-partial --username shizzzzoo --space shizzzzoo/gaia-final-agent
```

`python app.py` starts the Gradio UI. For local evaluation, the CLI is preferable:
Hugging Face OAuth requires a Space, and Gradio's local OAuth profile is a mock.

## Agent design

- A fresh ToolCallingAgent per question prevents evidence from leaking between tasks
  and uses structured calls rather than generated code-tag formatting.
- Search and webpage reads run in disposable processes: DDGS searches Google,
  Brave, then DuckDuckGo with 12 seconds per engine; page reads have a 20-second limit.
  Search filters reject obvious first-word-only matches and enforce site restrictions.
  The restricted Python calculation tool has a 5-second execution limit.
- A task-specific reader handles PDF text, XLSX/XLSM cached cell values, DOCX, CSV,
  JSON, Python source, and plain text. Images are provided as visual input. Gemini
  transcribes audio; other backends can use HF speech recognition with `HF_TOKEN`
  and `ASR_MODEL`. Scanned PDFs require OCR, which is not implemented. Legacy XLS,
  archives, and local video attachments are not currently supported. Reading
  arbitrary YouTube videos is not implemented; the agent can research their content
  through accessible web sources.
- The final-answer prompt requests the exact answer only. Normalization removes
  a leading label or code fence, preserving punctuation, spelling, and ordering.
- Tool traces and per-question failures are recorded locally. Exceptions never
  become submitted answers. Failed questions are retried on resume.
  The CLI's explicit `--allow-partial` submission option omits unresolved tasks.
- Checkpoints match task text and filenames. To compare a different model, use a
  fresh checkpoint or **Start a fresh run**. Space disks are ephemeral: download
  the results before a restart. UI resume works within the current browser session;
  CLI resume reads the checkpoint from disk.
- If the course attachment endpoint returns 404, the downloader uses the original
  `gaia-benchmark/GAIA` validation attachment. Accept that dataset's access conditions
  in your HF account and supply a read-access `HF_TOKEN`. Only the named attachment
  is downloaded, never answer metadata. Keep downloaded dataset files private;
  do not upload them to your public Space.
- Only the signed-in Space owner may spend the configured inference quota or submit.
  The public repository remains visible for course verification.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `MODEL_BACKEND` | `gemini` | `gemini`, `hf`, or `openai` |
| `GEMINI_API_KEY` | none | Secret for Gemini |
| `MODEL_ID` | `gemini/gemini-3.5-flash-lite` | Backend-specific model ID; HF uses library default |
| `HF_TOKEN` | none | HF inference token for the HF backend or audio transcription |
| `HF_PROVIDER` | `auto` | HF inference provider |
| `OPENAI_API_KEY` | none | Secret for paid OpenAI API; default model `gpt-4.1` |
| `MAX_STEPS` | `20` | Agent step limit for each question |
| `HF_USERNAME` | Space owner | Optional owner override, e.g. for an organization Space |
| `SPACE_ID` | set by Spaces | Repository ID for the public code link |
| `ASR_MODEL` | `openai/whisper-large-v3` | HF speech recognition model for non-Gemini backends |

Gemini's free tier may exhaust its quota before 20 questions finish. Resume when
the quota resets; completed answers are reused. HF inference credits are also
limited. Model/provider availability can change; use `MODEL_ID` to select another
supported model. HF image input requires a vision-capable model.

## Verification

```bash
python -m unittest discover -s tests -v
python -m compileall -q app.py agent.py attachments.py course_api.py evaluation.py run.py publish.py
```

The unit tests exercise downloads, payload formatting, partial failures, resuming,
and attachment parsing with local fixtures. They do not establish a benchmark score.
The recorded November 26, 2026 course submission scored 40% (8 out of 20), above
the 30% target. See the GitHub project docs/VERIFICATION.md and saved submission
receipt for its scope and provenance. Future runs may obtain different scores.

## Official references

- [Course assignment and exact-match requirements](https://huggingface.co/learn/agents-course/en/unit4/hands-on)
- [Original submission template and API payload](https://huggingface.co/spaces/agents-course/Final_Assignment_Template/tree/main)
- [smolagents agent interfaces](https://huggingface.co/docs/smolagents/reference/agents)
- [smolagents model adapters](https://huggingface.co/docs/smolagents/reference/models)
- [Gemini adapter and multimodal inputs](https://docs.litellm.ai/docs/providers/gemini)
- [HF Space OAuth configuration](https://huggingface.co/docs/hub/spaces-oauth)
