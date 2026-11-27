# GAIA Final Agent

[![Course score: 40%](https://img.shields.io/badge/Agents_Course-40%25_(8%2F20)-success)](docs/VERIFICATION.md)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Hugging Face Space](https://img.shields.io/badge/Hugging_Face-Space-yellow)](https://huggingface.co/spaces/shizzzzoo/gaia-final-agent)

**An AI research agent that combines web search, document analysis, multimodal inputs, and Python calculations to solve multi-step questions.** Built by [shizzzzoo](https://huggingface.co/shizzzzoo) with smolagents, Gemini, and Gradio for the Hugging Face Agents Course final assignment.

The recorded course submission earned **40%: 8 of 20 questions correct**, exceeding the course's **30% target**. It submitted 13 valid task answers. See the [submission receipt](docs/submission-receipt.json) and [verification details](docs/VERIFICATION.md) for the evidence and scope.

[Space and public source](https://huggingface.co/spaces/shizzzzoo/gaia-final-agent/tree/main) · [Course assignment](https://huggingface.co/learn/agents-course/en/unit4/hands-on) · [Student leaderboard](https://huggingface.co/spaces/agents-course/Students_leaderboard)

## What it does

The agent retrieves questions at runtime, decides which tools to call, gathers evidence, and returns the precise answer requested. Each question starts with a fresh agent context. Source files do not embed benchmark answers or an answer lookup table.

- **Web research:** Search Google, Brave, and DuckDuckGo; open source pages; reject obviously unrelated results and enforce `site:` restrictions.
- **Document and spreadsheet analysis:** Read PDF text, DOCX, XLSX/XLSM cached values, CSV, JSON, Python source, and plain text through a task-specific attachment reader.
- **Multimodal evidence:** Pass images to a vision-capable model and transcribe audio through Gemini or optional Hugging Face speech recognition.
- **Calculations:** Use a restricted Python interpreter for counting, sorting, arithmetic, dates, and other computations.
- **Reviewable evaluation:** Save answers, tool traces, and individual failures; resume interrupted runs and retry failed tasks.
- **Controlled submission:** Review results before submitting. Exceptions are recorded as failures rather than sent as answers.
- **Provider flexibility:** Use Gemini by default, or configure Hugging Face inference or OpenAI.

## Use cases

| Use case | Example workflow |
| --- | --- |
| Multi-step factual research | Identify an entity, read original sources, and calculate a requested value. |
| Spreadsheet questions | Inspect sheet names and cached cell values, then count, sort, or aggregate records. |
| Document questions | Extract text from an attached PDF or DOCX and reason over the relevant sections. |
| Image and audio questions | Inspect an attached image or transcribe an audio recording before answering. |
| Agent experimentation | Compare model backends using fresh checkpoints and review the resulting tool traces. |
| Course evaluation | Fetch the assignment questions, review answers, and submit to the official scoring API. |

These describe supported workflows; the measured result is the course submission documented below. This is a learning and research project, with limitations described explicitly.

## Architecture

```mermaid
flowchart TD
    UI[Gradio UI or CLI] --> Eval[Evaluation and checkpoint manager]
    API[Course API: questions and attachments] --> Eval
    Eval --> Agent[Fresh smolagents ToolCallingAgent per task]
    Agent <--> Model[Gemini / HF Inference / OpenAI]
    Agent <--> Search[Bounded web search and webpage tools]
    Agent <--> Files[Attachment reader and multimodal inputs]
    Agent <--> Python[Restricted Python calculation tool]
    Agent --> Results[Normalized answers and tool traces]
    Results --> Review[Owner review]
    Review --> Submit[Explicit course API submission]
```

Search engines have 12-second process limits, webpage reads have a 20-second limit, and Python calculations have a 5-second limit. A normal run allows up to 20 agent steps per question. Search and page tools run in disposable processes so stalled workers can be terminated.

## Course result and evidence

| Field | Recorded value |
| --- | --- |
| Hugging Face account | `shizzzzoo` |
| Score | **40.0%** |
| Correct answers / full course question set | **8 / 20** |
| Valid tasks attempted | **13** |
| Course target | **30% (6 / 20)** |
| Submission timestamp | `2026-11-26T16:46:28.003223+00:00` |
| API message | Score calculated successfully; high score updated on leaderboard. |

The denominator is 20, including questions without a valid submitted answer. This is the Agents Course's selected GAIA Level 1 evaluation, not a score on the full GAIA benchmark. The receipt was recovered from the owner's saved submission response; no new evaluation was run when preparing this GitHub project. A certificate has not been independently verified. See [VERIFICATION.md](docs/VERIFICATION.md).

The public Space was confirmed on November 27, 2026. Its runtime reported `PAUSED` with a `cpu-basic` quota error, so the hosted interface may be unavailable until the owner's quota is restored. Public code remains the course verification reference.

## Quick start

Requires Python 3.11 and a provider API key. Model availability and provider quotas may change.

```bash
git clone https://github.com/Shizzzzoo/gaia-final-agent.git
cd gaia-final-agent
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export MODEL_BACKEND=gemini
export GEMINI_API_KEY='your-private-key'
python run.py evaluate --limit 1 --checkpoint runs/smoke/results.json
```

Keep credentials in your shell or Space Secrets. `.env.example` documents configuration; the application reads environment variables and does not automatically load a `.env` file.

Run the full question set and resume using the same checkpoint:

```bash
python run.py evaluate
```

Review `runs/local/results.json` before explicitly submitting:

```bash
python run.py submit --username shizzzzoo --space shizzzzoo/gaia-final-agent
# Submit completed answers while omitting unresolved tasks:
python run.py submit --allow-partial --username shizzzzoo --space shizzzzoo/gaia-final-agent
```

For your own fork, replace the username and Space ID. Use a fresh checkpoint when comparing models; resume intentionally reuses completed answers.

### Gradio and Hugging Face Spaces

Run `python app.py` to start the interface on port 7860. For local evaluation, use the CLI: owner authentication relies on Hugging Face Space OAuth, while local Gradio OAuth uses a mock profile.

For a new Space, follow the [Space deployment guide](docs/SPACE_GUIDE.md). Its YAML metadata block belongs at the top of the Space's root `README.md`. The included `publish.py` uploads only an explicit source-file allowlist. Set `GEMINI_API_KEY` in Space Secrets and sign in as the owner before running or submitting. Space disks are ephemeral; download results before a restart.

### Configuration

| Environment variable | Default | Purpose |
| --- | --- | --- |
| `MODEL_BACKEND` | `gemini` | `gemini`, `hf`, or `openai` |
| `MODEL_ID` | `gemini/gemini-3.5-flash-lite` for Gemini | Override the provider model; HF uses its library default, OpenAI defaults to `gpt-4.1` |
| `GEMINI_API_KEY` | unset | Gemini credential |
| `HF_TOKEN` | unset | HF inference, optional transcription, or gated attachment access |
| `OPENAI_API_KEY` | unset | OpenAI credential |
| `HF_PROVIDER` | `auto` | HF inference provider |
| `MAX_STEPS` | `20` | Agent steps per question |
| `MODEL_TIMEOUT` | `90` | Gemini model request timeout in seconds |
| `MODEL_RETRIES` | `1` | Gemini model request retry setting |
| `AGENT_VERBOSITY` | `0` | smolagents verbosity |
| `HF_USERNAME` | Space owner | Account allowed to evaluate and submit from the UI |
| `SPACE_ID` | Set by Spaces | Public source repository used for course submission |
| `ASR_MODEL` | `openai/whisper-large-v3` | Optional HF audio transcription model |

## Repository layout

```text
agent.py          Model adapters, tool orchestration, final-answer handling
web_tools.py      Search filtering and bounded subprocess workers
attachments.py    Document and spreadsheet text extraction
course_api.py     Questions, attachment downloads, and explicit submission
evaluation.py     Checkpoints, resume, normalization, and submission payloads
app.py            Gradio interface with owner-only evaluation/submission
run.py            Evaluation and submission CLI
publish.py        Source allowlist uploader for Hugging Face Spaces
tests/            Local fixture and mocked transport tests
docs/             Deployment guide, verification notes, submission receipt
```

## Validation

```bash
python -m unittest discover -s tests -v
python -m compileall -q app.py agent.py attachments.py course_api.py evaluation.py run.py publish.py web_tools.py
```

All **25 existing tests passed** during project preparation on November 27, 2026. Tests cover API contracts, attachment handling, resume behavior, partial submissions, normalization, diagnostic redaction, search filters, and timeouts. They use local fixtures and mocked transports; they do not reproduce the benchmark score or test live model quality. GitHub Actions runs these checks on pushes and pull requests.

## Limitations and data handling

- Scanned PDFs need OCR, which is not implemented. Legacy XLS, archives, local video, and direct arbitrary YouTube video inspection are unsupported.
- Spreadsheet extraction reads cached values; it does not recalculate formulas. Image tasks require a vision-capable backend.
- Web availability, model behavior, and quotas affect results. A successful historical run does not guarantee a future score.
- If the course attachment endpoint returns 404, the downloader requests only the named original GAIA validation attachment. This requires accepting the dataset's access conditions and setting a read-access `HF_TOKEN`. Do not redistribute gated attachments.
- Prompts treat retrieved content as untrusted evidence and prohibit searching for benchmark answer keys. This is an instruction to the agent, not a guarantee against every prompt-injection attack.
- Review downloaded traces before sharing: retrieved content and task data may appear in them. Credentials, local runs, and downloaded attachments are excluded from version control.

## References and license

- [Official final assignment and scoring rules](https://huggingface.co/learn/agents-course/en/unit4/hands-on)
- [smolagents agent interfaces](https://huggingface.co/docs/smolagents/reference/agents)
- [smolagents model adapters](https://huggingface.co/docs/smolagents/reference/models)
- [Hugging Face Space OAuth](https://huggingface.co/docs/hub/spaces-oauth)
- [Original GAIA dataset](https://huggingface.co/datasets/gaia-benchmark/GAIA)

Project source is available under the [MIT License](LICENSE). Provider services, model access, and the GAIA dataset have their own terms.
