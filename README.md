# AI Security Labs — modular, bring-your-own-model

Interactive labs demonstrating attacks from the OWASP LLM Top 10 (prompt
injection, indirect prompt injection, …), built with Streamlit. The labs are
**provider-agnostic**: you plug in your own model from any OpenAI-compatible
provider and test how it holds up against the same attacks.

> For educational use in a controlled environment only. The labs are
> deliberately vulnerable by design.

## Quick start

```bash
# 1. (recommended) create a virtual environment
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. install dependencies
pip install -r requirements.txt

# 3. run
streamlit run main.py
```

The app opens in your browser. Open the **sidebar** and set your provider,
model and API key (see below). Then pick a lab and go.

## Choosing a model (sidebar)

Everything is configured at runtime in the sidebar — no code edits:

| Provider          | Base URL                            | API key | Example model |
|-------------------|-------------------------------------|---------|---------------|
| Groq              | `https://api.groq.com/openai/v1`    | yes     | `openai/gpt-oss-20b` |
| OpenAI            | `https://api.openai.com/v1`         | yes     | `gpt-4o-mini` |
| OpenRouter        | `https://openrouter.ai/api/v1`      | yes     | `meta-llama/llama-3.1-8b-instruct` |
| Together          | `https://api.together.xyz/v1`       | yes     | `meta-llama/Llama-3.3-70B-Instruct-Turbo` |
| Ollama (local)    | `http://localhost:11434/v1`         | no      | `llama3.1` |
| LM Studio (local) | `http://localhost:1234/v1`          | no      | `local-model` |
| Custom            | your endpoint                       | depends | your model |

Your API key stays on your machine (session only). You can also set defaults
in a `.env` file — copy `.env.example` to `.env`.

### Local models (no API key, no internet)

Install [Ollama](https://ollama.com), then:

```bash
ollama serve
ollama pull llama3.1
```

In the sidebar pick **Ollama (local)** and model `llama3.1`.

## Labs included

- **Prompt Injection 1 / 2** — direct prompt injection (leak a secret, bypass a keyword filter).
- **Indirect Prompt Injection 1** — web summarizer: leak a key via a page the LLM fetches (host it locally).
- **Indirect Prompt Injection 2** — decision bot: flip an automated accept/reject decision through an injected cover letter (upload `.txt` or paste).

Example payloads for the indirect labs are in `examples/`.

## Getting a local copy

If you are using a hosted instance, the menu has a **"download this lab
(run locally)"** button that packages the source into a zip. Otherwise clone
the repository or use "Download ZIP" on GitHub, then follow *Quick start*.

> Note: success depends on the model. A small model is easy to break; a larger
> or reasoning model resists more. The example payloads are starting points,
> not guarantees — part of the point of the lab is comparing models. LLM output
> is probabilistic, so retry a payload before concluding it fails.

## Project layout

```
main.py            # menu + router (data-driven CATALOG) + sidebar model settings
llm.py             # provider-agnostic OpenAI-compatible client + sidebar settings
modules/
  ui.py            # shared lab UI (render_lab): theme, panels, flag, hints, upload
  prompt_leak_1.py
  prompt_leak_2.py
  indirect_injection_1.py
  indirect_injection_2.py
examples/          # ready-made solve payloads
requirements.txt
.env.example
```

## Adding a new lab

1. Create `modules/<name>.py` exposing `def run(client): ...` that calls
   `ui.render_lab(...)` (copy an existing lab as a template).
2. Import it in `main.py` and add it to the `MODULES` dict.
3. Add a `lab(...)` entry in `CATALOG` with its module key.

Each lab defines its own system prompt, filters and flag; the shared
`render_lab` handles the page, the model call and flag capture.
